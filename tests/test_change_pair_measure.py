"""Phase 7 C2 — the pair measurements (docs/PHASE7_CONTRACT.md §5.5, §5.6, §5.2).

Every input here is in memory: hand-made ``SectionSeries`` (one area or one radius list per
station, ``None`` where nothing was observed) and point arrays on a small lattice. No dataset is
materialized; the measurement functions are pure and are tested as such.

Where a value is asserted exactly, the inputs are chosen so that every floating-point operation
on the way is exact (dyadic values of small magnitude: 0.5, 0.25, 0.125, 12.0, 12.5 ...), and the
docstring says why. There is no numeric tolerance in this file.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from minegs.core.centerline import Centerline
from minegs.core.errors import ContractError
from minegs.core.pointcloud import PointCloud, write_ply
from minegs.eval.change import change as change_mod
from minegs.eval.change import pair_measure as pm
from minegs.eval.change.change import diff_sections
from minegs.eval.change.pair import (
    ChangePairSpec,
    DatumDeclaration,
    DatumSampling,
    SamplingSide,
    declaration_sha256,
    enforce_outcome,
    frame_gate_of,
    stability_summary,
)
from minegs.eval.change.pair_measure import (
    PERCENTILE_METHOD,
    RADIAL_PER_STATION_KEYS,
    measure_datum_check,
    measure_diagnostics,
    measure_pair,
    nn_stats,
    read_init_points,
    self_spacing_median_m,
)
from minegs.eval.protocol import Claim
from minegs.eval.sections.sections import Section, SectionSeries, polygon_area
from minegs.eval.volume import coverage
from minegs.eval.volume.coverage import plan_integration, segmented_integral

import change_pair_scene
from change_pair_scene import make_spec, make_thresholds, product_pair

BINS = 8
#: ``extract_sections``'s bin centres for BINS bins.
CENTRES = (np.arange(BINS) + 0.5) * (2.0 * np.pi / BINS)


# ---------------------------------------------------------------- in-memory series


def _sec(
    s: float, area: float | None, radii: list[float | None] | None = None, bins: int = BINS, **over
) -> Section:
    """A station: ``area=None`` is nothing observed (all bins empty); radii default to 1.0."""
    if radii is None:
        radii = [None] * bins if area is None else [1.0] * bins
    fields = {
        "chainage_m": float(s),
        "area_m2": area,
        "valid": area is not None,
        "n_points": 0 if area is None else 100,
        "empty_bins": sum(r is None for r in radii),
        "radii_m": radii,
        "center": [float(s), 0.0, 0.0],
        "tangent": [1.0, 0.0, 0.0],
    }
    fields.update(over)
    return Section(**fields)


def _series(
    areas: list[float | None],
    *,
    radii: list[list[float | None] | None] | None = None,
    thickness_m: float = 0.5,
    angle_bins: int = BINS,
) -> SectionSeries:
    """Stations at 0, 1, 2, … m (interval 1 m), one area per station."""
    radii = radii or [None] * len(areas)
    return SectionSeries(
        frame="TLS_GLOBAL",
        interval_m=1.0,
        thickness_m=thickness_m,
        angle_bins=angle_bins,
        start_chainage_m=0.0,
        end_chainage_m=float(len(areas) - 1),
        sections=[
            _sec(k, a, r, angle_bins) for k, (a, r) in enumerate(zip(areas, radii, strict=True))
        ],
    )


def _rng(range_id: str, lo: float, hi: float, direction: str = "increase") -> dict:
    return {
        "range_id": range_id,
        "range_m": [lo, hi],
        "intent": "excavation",
        "expected_direction": direction,
    }


def _spec(change: list[dict], stability: list[list[float]] | None = None) -> ChangePairSpec:
    return make_spec(change_ranges=change, stability_ranges_m=stability or [])


def _only(m, range_id: str):
    (r,) = [r for r in m.change_ranges if r.range_id == range_id]
    return r


# ---------------------------------------------------------------- §5.5 stations


def test_station_validity_is_the_gap_rule_coverage_uses():
    """A station is an observation exactly when coverage's ``_stations`` says so.

    ``valid=True`` with an infinite area and ``valid=False`` with an area are both "no
    observation" to the gap rule (``plan_integration`` lists them missing); the kernel must not
    read ``Section.valid`` or ``area_m2`` on its own.
    """
    a = _series([12.0] * 6)
    a.sections[2] = _sec(2, math.inf)  # says valid, area not finite
    a.sections[4] = _sec(4, 13.0, valid=False)  # has an area, says invalid
    b = _series([12.5] * 6)
    m = measure_pair(a, b, _spec([_rng("R", 0.0, 5.0)]))

    (_, cov_a) = plan_integration(a, [(0.0, 5.0)])
    assert cov_a.missing_chainages_m == [2.0, 4.0]
    assert [st.chainage_m for st in m.stations if not st.valid_a] == [2.0, 4.0]
    for st in m.stations:
        assert (st.area_a_m2 is None) == (st.chainage_m in (2.0, 4.0))
        assert (st.delta_area_m2 is None) == (st.chainage_m in (2.0, 4.0))


def test_every_grid_station_carries_role_range_id_empty_bins_and_b_minus_a():
    """Every grid station is reported once; ΔA = B − A exactly, only where both observed."""
    radii_b = [[1.0] * BINS for _ in range(9)]
    radii_b[3] = [1.0] * (BINS - 1) + [None]  # one empty (interpolated) bin at station 3 in B
    a = _series([12.0, 12.0, 12.0, 12.0, None, 12.0, 12.0, 12.0, 12.0])
    b = _series([12.5] * 9, radii=radii_b)
    spec = _spec([_rng("R1", 1.0, 3.0), _rng("R2", 4.0, 5.0)], [[7.0, 8.0]])
    m = measure_pair(a, b, spec)

    assert [st.chainage_m for st in m.stations] == [float(k) for k in range(9)]
    assert [(st.role, st.range_id) for st in m.stations] == [
        ("other", None),
        ("change", "R1"),
        ("change", "R1"),
        ("change", "R1"),
        ("change", "R2"),
        ("change", "R2"),
        ("other", None),
        ("stability", None),
        ("stability", None),
    ]
    assert [st.empty_bins_b for st in m.stations] == [0, 0, 0, 1, 0, 0, 0, 0, 0]
    assert [st.empty_bins_a for st in m.stations] == [0, 0, 0, 0, BINS, 0, 0, 0, 0]
    # 12.5 − 12.0 is exact; the sign is B − A
    assert [st.delta_area_m2 for st in m.stations] == [0.5] * 4 + [None] + [0.5] * 4
    assert (m.stations[4].valid_a, m.stations[4].valid_b) == (False, True)


def test_a_series_stored_out_of_order_is_read_in_station_order():
    """Areas, empty bins and radii stay with their own station whatever order the list has.

    ``_stations`` sorts chainages and areas; the per-station section fields must follow the same
    sort, or station k would carry station j's empty bins and radii.
    """
    radii_a = [[1.0] * BINS for _ in range(6)]
    radii_a[1] = [None] + [1.0] * (BINS - 1)
    radii_a[4] = [None, None] + [1.0] * (BINS - 2)
    a = _series([12.0, 12.25, 12.0, 12.0, 12.5, 12.0], radii=radii_a)
    b = _series([12.5] * 6, radii=[[1.125] * BINS for _ in range(6)])
    shuffled = a.model_copy(update={"sections": [a.sections[k] for k in (3, 0, 5, 1, 4, 2)]})
    spec = _spec([_rng("R", 0.0, 5.0)])

    assert measure_pair(shuffled, b, spec) == measure_pair(a, b, spec)
    assert measure_diagnostics(shuffled, b, []) == measure_diagnostics(a, b, [])
    m = measure_pair(shuffled, b, spec)
    assert [st.empty_bins_a for st in m.stations] == [0, 1, 0, 0, 2, 0]
    assert [st.area_a_m2 for st in m.stations] == [12.0, 12.25, 12.0, 12.0, 12.5, 12.0]


# ---------------------------------------------------------------- §5.5 change ranges


def test_coverage_is_against_the_declared_range_not_the_observed_envelope():
    """Coverage of each epoch is ``plan_integration`` over the *declared* range.

    Both epochs stop observing after station 8, inside the declared range [5, 10]. Coverage
    against the envelope of what was observed would call [5, 8] complete; against the declared
    range it is 3 m of 5 m, with [8, 10] missing, in both epochs.
    """
    areas_a = [12.0] * 9 + [None] * 12
    areas_b = [12.5] * 9 + [None] * 12
    a, b = _series(areas_a), _series(areas_b)
    r = _only(measure_pair(a, b, _spec([_rng("R", 5.0, 10.0)])), "R")

    for cov, series in ((r.coverage_a, a), (r.coverage_b, b)):
        assert cov == plan_integration(series, [(5.0, 10.0)])[1]
        assert cov.requested_intervals_m == [(5.0, 10.0)]
        assert cov.missing_intervals_m == [(8.0, 10.0)]
        assert cov.coverage_fraction == 3.0 / 5.0
        assert not cov.complete
        # the observed envelope (the series' own extent) is a different request
        assert cov != plan_integration(series)[1]
    assert r.differenced_intervals_m == [(5.0, 8.0)]
    assert r.missing_intervals_m == [(8.0, 10.0)]
    assert r.delta_volume_m3 == 0.5 * 3.0  # constant ΔA 0.5 over 3 m, exact


def test_a_station_invalid_in_a_inside_a_change_range_is_a_gap():
    """§9 측정: A invalid at 12 inside [10, 14] → ΔV only over the differenced spans.

    ΔA = 12.5 − 12.0 = 0.5 everywhere both observed. The spans [10, 11] and [13, 14] are
    differenced (0.5 m³ each, exact); [11, 13] is ``missing`` and contributes nothing — a
    trapezoid across it would add 1 m³ of tunnel A never measured. Station 12, valid in B only, is
    ``b_only`` (§5.5: the stations valid in exactly one epoch, not the span around them).
    """
    areas_a: list[float | None] = [12.0] * 21
    areas_a[12] = None
    a, b = _series(areas_a), _series([12.5] * 21)
    r = _only(measure_pair(a, b, _spec([_rng("R1", 10.0, 14.0)])), "R1")

    assert r.differenced_intervals_m == [(10.0, 11.0), (13.0, 14.0)]
    assert r.delta_volume_m3 == 1.0
    assert r.missing_intervals_m == [(11.0, 13.0)]
    assert (r.a_only_intervals_m, r.b_only_intervals_m) == ([], [(12.0, 12.0)])
    assert r.coverage_a.missing_intervals_m == [(11.0, 13.0)] and not r.coverage_a.complete
    assert r.coverage_b.complete
    assert (r.volume_a_m3, r.volume_b_m3) == (12.0 + 12.0, 12.5 * 4.0)
    assert (r.observed_sign, r.sign_consistent, r.significance_verdict) == ("+", True, None)


def test_a_change_range_without_a_differenced_span_has_a_null_volume_not_zero():
    """§9 측정: two change ranges, one with a differenced span and one without.

    In R2 the epochs are both observed only at station 12, which has no neighbour observed in
    both: nothing is differenced, so ΔV is null — not 0.0, which would read as "no change was
    measured" where nothing was measured. A observes no two adjacent stations there, so V_A is
    null as well; B observes [11, 13], so V_B is a number (12.5 m² × 2 m).

    ``a_only``/``b_only`` are the stations valid in exactly one epoch (§5.5): 10 and 14 in A only,
    11 and 13 in B only — each a run of one station — and not station 12, which both observed.
    """
    areas_a: list[float | None] = [12.0] * 21
    areas_b: list[float | None] = [12.5] * 21
    for s in (11, 13):
        areas_a[s] = None
    for s in (10, 14):
        areas_b[s] = None
    a, b = _series(areas_a), _series(areas_b)
    m = measure_pair(a, b, _spec([_rng("R1", 2.0, 6.0), _rng("R2", 10.0, 14.0)]))

    r1, r2 = _only(m, "R1"), _only(m, "R2")
    assert r1.delta_volume_m3 == 0.5 * 4.0
    assert r2.differenced_intervals_m == []
    assert r2.delta_volume_m3 is None
    assert r2.volume_a_m3 is None
    assert r2.volume_b_m3 == 25.0
    assert (r2.observed_sign, r2.sign_consistent) == (None, None)
    assert r2.missing_intervals_m == [(10.0, 14.0)]
    assert r2.a_only_intervals_m == [(10.0, 10.0), (14.0, 14.0)]
    assert r2.b_only_intervals_m == [(11.0, 11.0), (13.0, 13.0)]


def test_face_advance_is_reported_as_b_only_and_not_integrated():
    """§9 측정: on the same grid, A's stations beyond the face (s > 12) are invalid.

    Stations 13 and 14 of the change range are valid in B only. They are reported as
    ``b_only_intervals_m`` (one run of consecutive grid stations, [13, 14]) and [12, 14] is not in
    ΔV: ΔV = 0.5 m² × 2 m = 1.0 m³, not the 2.0 m³ of the whole range.
    """
    a = _series([12.0] * 13 + [None] * 8)
    b = _series([12.5] * 21)
    r = _only(measure_pair(a, b, _spec([_rng("R1", 10.0, 14.0)])), "R1")

    assert r.b_only_intervals_m == [(13.0, 14.0)]
    assert r.a_only_intervals_m == []
    assert r.differenced_intervals_m == [(10.0, 12.0)]
    assert r.delta_volume_m3 == 1.0
    assert r.coverage_a.missing_intervals_m == [(12.0, 14.0)]


def test_one_epoch_runs_are_consecutive_grid_stations_and_both_valid_stations_stay_out():
    """§5.5 "한 epoch 만 valid 인 station 구간": the stations, nothing else.

    In [10, 16], A is invalid at 11, 13, 14 and 16; B at 10. Station 12 is valid in both and
    splits B's stations into runs; 13 and 14 are one run. Station 15 is missing from both series
    (the row is gone from both, so the grids still agree): the two stations either side of it are
    two grid steps apart and are two runs, as ``finite_runs`` cuts an integral there.
    """
    areas_a: list[float | None] = [12.0] * 21
    for s in (11, 13, 14, 16):
        areas_a[s] = None
    areas_b: list[float | None] = [12.5] * 21
    areas_b[10] = None
    a, b = _series(areas_a), _series(areas_b)
    a = a.model_copy(update={"sections": [x for x in a.sections if x.chainage_m != 15.0]})
    b = b.model_copy(update={"sections": [x for x in b.sections if x.chainage_m != 15.0]})
    r = _only(measure_pair(a, b, _spec([_rng("R", 10.0, 16.0)])), "R")

    assert r.a_only_intervals_m == [(10.0, 10.0)]
    assert r.b_only_intervals_m == [(11.0, 11.0), (13.0, 14.0), (16.0, 16.0)]


def test_excavation_in_the_later_epoch_is_a_positive_volume():
    """§9 측정: the wall moves out (Δr > 0) in the later epoch B → ΔV > 0, sign "+".

    Areas are the polygon areas of the bin radii, as ``extract_sections`` computes them, so a
    larger radius is a larger area by construction.
    """
    n = 21
    ra = [[2.5] * BINS for _ in range(n)]
    rb = [[2.625 if 10 <= k <= 14 else 2.5] * BINS for k in range(n)]
    area = [polygon_area(np.asarray(r), CENTRES) for r in ra]
    area_b = [polygon_area(np.asarray(r), CENTRES) for r in rb]
    a = _series(area, radii=ra)
    b = _series(area_b, radii=rb)
    m = measure_pair(
        a, b, _spec([_rng("dig", 10.0, 14.0), _rng("dig_said_down", 10.0, 14.0, "decrease")])
    )

    dig = _only(m, "dig")
    assert dig.delta_volume_m3 is not None and dig.delta_volume_m3 > 0.0
    assert (dig.observed_sign, dig.sign_consistent) == ("+", True)
    assert _only(m, "dig_said_down").sign_consistent is False
    radial = measure_diagnostics(a, b, m.change_ranges).radial_delta
    assert radial is not None
    moved = [e for e in radial.per_station if 10.0 <= e["chainage_m"] <= 14.0]
    assert moved and all(dr == 0.125 for e in moved for dr in e["delta_r_m"])


# ---------------------------------------------------------------- §5.6 stability


def test_stability_evidence_is_bitwise_the_validators_summary():
    """The raw stability ΔA are the role-``stability`` stations with a ΔA, in station order,
    and the summary is ``stability_summary`` of them, bit for bit (one function for the writer
    and the reader of a record). A station not observed by B is left out of the raw list (it
    stays in ``stations``), and a stability range with no differenced span has null ΔV and null
    ΔV per metre — not 0.0.
    """
    areas_a: list[float | None] = [12.0 + 0.001 * k for k in range(21)]
    areas_b: list[float | None] = [12.0 + 0.0013 * k - 0.002 * (k % 3) for k in range(21)]
    areas_b[17] = None
    areas_a[19] = None  # [19, 20] has only station 20 observed in both
    a, b = _series(areas_a), _series(areas_b)
    spec = _spec([_rng("R1", 2.0, 6.0)], [[14.0, 18.0], [19.0, 20.0]])
    m = measure_pair(a, b, spec)
    st = m.stability
    assert st is not None and st.estimator == "stable_range_empirical_v1"

    want = [
        float(areas_b[k]) - float(areas_a[k])  # type: ignore[arg-type]
        for k in (14, 15, 16, 18, 20)
    ]
    assert st.delta_area_m2 == want
    assert (st.n_stations, st.mean_m2, st.std_m2, st.max_abs_m2) == stability_summary(want)
    assert [s.chainage_m for s in m.stations if s.role == "stability"] == [
        14.0,
        15.0,
        16.0,
        17.0,
        18.0,
        19.0,
        20.0,
    ]
    assert st.ranges_m == [(14.0, 18.0), (19.0, 20.0)]
    assert st.coverage_a == [plan_integration(a, [r])[1] for r in st.ranges_m]
    assert st.coverage_b == [plan_integration(b, [r])[1] for r in st.ranges_m]

    s = np.arange(21, dtype=np.float64)
    d = np.array([np.nan if x.delta_area_m2 is None else x.delta_area_m2 for x in m.stations])
    inside = (s >= 14.0) & (s <= 18.0)
    dv, spans = segmented_integral(s[inside], d[inside], max_step=1.0)
    assert spans == [(14.0, 16.0)]  # station 17 is a gap; 18 is a lone station
    assert st.delta_volume_m3_per_range == [dv, None]
    assert st.delta_volume_per_m_m2 == [dv / 2.0, None]


def test_no_stability_range_declared_means_no_stability_evidence():
    a, b = _series([12.0] * 11), _series([12.5] * 11)
    assert measure_pair(a, b, _spec([_rng("R1", 2.0, 6.0)])).stability is None


# ---------------------------------------------------------------- grid and the judgement


def test_the_kernel_refuses_a_grid_that_is_not_identical():
    """Pairing station by station needs step 7's grid; anything else is refused by that name."""
    a = _series([12.0] * 11)
    spec = _spec([_rng("R1", 2.0, 6.0)])
    for b in (
        _series([12.5] * 12),  # one more station
        _series([12.5] * 11, thickness_m=0.25),
        _series([12.5] * 11, angle_bins=4, radii=[[1.0] * 4] * 11),
    ):
        with pytest.raises(ContractError, match="grid_identical"):
            measure_pair(a, b, spec)
    shifted = _series([12.5] * 11)
    for k, sec in enumerate(shifted.sections):
        sec.chainage_m = k + 0.25
    with pytest.raises(ContractError, match="grid_identical"):
        measure_pair(a, shifted, spec)


def test_the_kernel_refuses_a_nan_station():
    """Hostile review C4 A3: a NaN chainage is within EPS_M of no station. The kernel's grid rule
    reads ``not max|Δs| <= EPS_M``; written ``max|Δs| > EPS_M`` it passes a NaN (``nan > x`` is
    False) and the pair is differenced on a station list that is not the grid. The same series
    are refused by ``require_common_grid`` (the evaluation's step-7 call) and the diagnostics."""
    a = _series([12.0] * 11)
    spec = _spec([_rng("R1", 2.0, 6.0)])
    for k in (10, 0):
        b = _series([12.5] * 11)
        b.sections[k].chainage_m = float("nan")
        for call, args in (
            (measure_pair, (a, b, spec)),
            (pm.require_common_grid, (a, b)),
            (pm.require_common_grid, (a, a, a, b)),
            (measure_diagnostics, (a, b, [])),
        ):
            with pytest.raises(ContractError, match=r"grid_identical.*max \|Δs\| nan m"):
                call(*args)


def _c1_series(invalid_a: tuple[int, ...] = ()) -> tuple[SectionSeries, SectionSeries]:
    """Series on the C1 fixture grid (0..40 m, 72 bins, t = 0.5 m); B is 0.5 m² larger in R1."""
    bins = change_pair_scene.ANGLE_BINS
    n = len(change_pair_scene.CHAINAGES)
    lo, hi = change_pair_scene.CHANGE
    areas_a = [None if k in invalid_a else 12.0 for k in range(n)]
    areas_b = [12.5 if lo <= k <= hi else 12.0 for k in range(n)]
    return _series(areas_a, angle_bins=bins), _series(areas_b, angle_bins=bins)


def test_the_measurements_are_the_inputs_judge_change_takes():
    """Kernel output satisfies ``judge_change``'s input preconditions and feeds the product path.

    A complete pair passes ``coverage_complete``; a station invalid in A inside the change range
    refuses it while some span is still differenced, so a diagnostic record may be written.
    """
    spec = make_spec()
    a, b = _c1_series()
    m = measure_pair(a, b, spec)
    pair = product_pair().but(
        spec=spec, stations=m.stations, change_ranges=m.change_ranges, stability=m.stability
    )
    product = pair.inputs().judge_product(None)
    assert product.judgement.check("coverage_complete").status == "pass"
    assert product.judgement.claims == [Claim.GEOMETRY_DIAGNOSTIC]

    a, b = _c1_series(invalid_a=(12,))
    m = measure_pair(a, b, spec)
    pair = pair.but(stations=m.stations, change_ranges=m.change_ranges, stability=m.stability)
    judgement = pair.inputs().judge_product(None).judgement
    cov = judgement.check("coverage_complete")
    assert cov.status == "refused"
    assert cov.evidence["any_change_range_differenced"] is True
    enforce_outcome(judgement, diagnostic=True)  # a diagnostic record may be written


# ---------------------------------------------------------------- one gap rule (§8.3-8)


def test_diff_sections_and_the_pair_kernel_share_the_gap_rule_and_the_integrator(monkeypatch):
    """§8.3-8: ``diff_sections`` and the pair kernel are bound to the same coverage helpers.

    The names both modules call are the coverage functions themselves, and the kernel calls
    them (``segmented_integral`` with ``max_step=interval_m``, ``plan_integration`` per declared
    range, ``_stations`` per epoch). On one shared case — a change range that is the whole grid,
    one station unobserved in A and one infinite area — both give the same ΔA, the same
    differenced spans and the same ΔV, bit for bit.
    """
    for name in ("segmented_integral", "_stations"):
        assert getattr(pm, name) is getattr(coverage, name) is getattr(change_mod, name)
    assert pm.plan_integration is coverage.plan_integration

    areas_a: list[float | None] = [12.0, 12.25, 12.0, 12.5, None, 12.0, 12.0, math.inf, 12.0, 12.0]
    areas_b: list[float | None] = [12.5, 12.5, 12.75, 12.5, 12.5, 12.0, 12.5, 12.5, 12.5, 12.25]
    a, b = _series(areas_a), _series(areas_b)
    rep = diff_sections(a, b, "ep1", "ep2", "centerline")

    calls: dict[str, list] = {"segmented_integral": [], "plan_integration": [], "_stations": []}

    def spy(name):
        real = getattr(coverage, name)

        def wrapped(*args, **kwargs):
            calls[name].append((args, kwargs))
            return real(*args, **kwargs)

        return wrapped

    for name in calls:
        monkeypatch.setattr(pm, name, spy(name))
    m = measure_pair(a, b, _spec([_rng("all", 0.0, 9.0)]))
    r = _only(m, "all")

    assert [kw.get("max_step") for _, kw in calls["segmented_integral"]] == [1.0]
    assert [args[1] for args, _ in calls["plan_integration"]] == [[(0.0, 9.0)], [(0.0, 9.0)]]
    assert [len(args) for args, _ in calls["_stations"]] == [1, 1]
    assert calls["_stations"][0][0][0] is a and calls["_stations"][1][0][0] is b
    assert [st.chainage_m for st in m.stations] == rep.chainage_m
    assert [st.delta_area_m2 for st in m.stations] == rep.delta_area_m2
    assert (
        r.differenced_intervals_m
        == rep.differenced_intervals_m
        == [(0.0, 3.0), (5.0, 6.0), (8.0, 9.0)]
    )
    assert r.delta_volume_m3 == rep.delta_volume_m3


# ---------------------------------------------------------------- §5.5 (a)(b) diagnostics


def test_reference_change_uses_the_same_kernel_and_is_null_without_both_references():
    """(a) ΔV_ref and ΔV_GS − ΔV_ref per range, labelled "unbound reference".

    GS ΔA = 0.5 and reference ΔA = 0.25 over [10, 14]: ΔV_GS = 2.0, ΔV_ref = 1.0, difference
    1.0 (all exact). A range whose GS ΔV is null has a null difference, not a number.
    """
    areas_a: list[float | None] = [12.0] * 21
    for s in (17, 19):
        areas_a[s] = None
    a, b = _series(areas_a), _series([12.5] * 21)
    ref_a, ref_b = _series([12.0] * 21), _series([12.25] * 21)
    m = measure_pair(a, b, _spec([_rng("R1", 10.0, 14.0), _rng("R2", 17.0, 19.0)]))
    diag = measure_diagnostics(a, b, m.change_ranges, ref_a, ref_b)

    assert diag.reference_change_label == "unbound reference"
    r1, r2 = diag.reference_change  # type: ignore[misc]
    assert (r1.range_id, r1.delta_volume_ref_m3, r1.gs_minus_ref_m3) == ("R1", 1.0, 1.0)
    assert r1.coverage_ref_a == plan_integration(ref_a, [(10.0, 14.0)])[1]
    assert r1.coverage_ref_b == plan_integration(ref_b, [(10.0, 14.0)])[1]
    assert _only(m, "R2").delta_volume_m3 is None
    assert (r2.delta_volume_ref_m3, r2.gs_minus_ref_m3) == (0.25 * 2.0, None)

    assert measure_diagnostics(a, b, m.change_ranges, ref_a, None).reference_change is None
    assert measure_diagnostics(a, b, m.change_ranges).reference_change is None
    off_grid = _series([12.25] * 21, thickness_m=0.25)
    with pytest.raises(ContractError, match="grid_identical"):
        measure_diagnostics(a, b, m.change_ranges, ref_a, off_grid)


def test_radial_delta_uses_only_bins_observed_in_both_epochs():
    """(b) Δr per bin only where both epochs have a radius; interpolated bins are counted.

    Station 0: A's bin 2 and B's bin 5 are empty (interpolated) → 6 bins compared, 2 excluded.
    Station 1: all 8 compared. Station 2 is not observed by A at all and is not a radial
    comparison. Δr = 2.625 − 2.5 = 0.125 exactly, B − A.
    """
    ra: list[list[float | None]] = [[2.5] * BINS for _ in range(3)]
    rb: list[list[float | None]] = [[2.625] * BINS for _ in range(3)]
    ra[0][2] = None
    rb[0][5] = None
    a = _series([19.0, 19.0, None], radii=[ra[0], ra[1], None])
    b = _series([20.0, 20.0, 20.0], radii=rb)
    diag = measure_diagnostics(a, b, [])
    rd = diag.radial_delta
    assert rd is not None
    assert diag.radial_delta_label == "radial about the axis, not wall-normal"
    assert (rd.bins_compared, rd.bins_excluded_interpolated) == (6 + 8, 2)
    assert [e["chainage_m"] for e in rd.per_station] == [0.0, 1.0]
    assert all(tuple(e) == RADIAL_PER_STATION_KEYS for e in rd.per_station)
    first = rd.per_station[0]
    assert first["delta_r_m"] == [0.125, 0.125, None, 0.125, 0.125, None, 0.125, 0.125]
    assert (first["bins_compared"], first["bins_excluded_interpolated"]) == (6, 2)


# ---------------------------------------------------------------- §5.2 DatumCheck

#: The common axis: straight along +x at the TLS position of epoch A's LOCAL origin, so the
#: chainage of a point is its LOCAL x in A's frame.
T_A = (1000.0, 2000.0, 10.0)
AXIS = Centerline(np.array([T_A, (T_A[0] + 40.0, T_A[1], T_A[2])]), frame="TLS_GLOBAL")
SUPPORT = [change_pair_scene.SUPPORT]  # [32, 38] m, disjoint from the C1 fixture's ranges
DECLARATION = DatumDeclaration(**change_pair_scene.DECLARATION)
SAMPLING = DatumSampling(
    a=SamplingSide(voxel_m=None, max_points=1000, n_points=160, init_points_sha256="a" * 64),
    b=SamplingSide(voxel_m=None, max_points=1000, n_points=160, init_points_sha256="b" * 64),
)


def _lattice() -> np.ndarray:
    """LOCAL points at x = 0.5 … 39.5 (1 m apart), y, z ∈ {−1, 1}: 160 points, 24 in support."""
    x = np.arange(40, dtype=np.float64) + 0.5
    return np.array([(xi, y, z) for xi in x for y in (-1.0, 1.0) for z in (-1.0, 1.0)])


def _translation(t) -> list[list[float]]:
    return change_pair_scene.translation(tuple(float(v) for v in t))


def _datum(pa, pb, t_b=T_A, *, t_a=T_A, support=None, thresholds=None):
    return measure_datum_check(
        pa,
        pb,
        T_tls_from_local_a=_translation(t_a),
        T_tls_from_local_b=_translation(t_b),
        axis=AXIS,
        support_ranges_m=SUPPORT if support is None else support,
        declaration=DECLARATION,
        sampling=SAMPLING,
        thresholds=thresholds,
    )


def test_identical_clouds_have_zero_distances():
    p = _lattice()
    dc = _datum(p, p.copy())
    assert (dc.n_support_points_a, dc.n_support_points_b) == (24, 24)
    for nn in (dc.b_to_a, dc.a_to_b):
        assert nn.n == 24
        assert (nn.median_m, nn.p90_m, nn.p95_m, nn.max_m, nn.rmse_m) == (0.0,) * 5
    assert dc.t_localA_from_localB_m == (0.0, 0.0, 0.0)
    assert dc.declaration_sha256 == declaration_sha256(DECLARATION)
    assert (dc.mode, dc.conditioning_frame) == (
        "declared_shared_datum_identity_check",
        "LOCAL_METRIC of epoch_a",
    )
    assert dc.unobservable == ["translation along a uniform tunnel axis", "rotation about the axis"]


def test_a_known_translation_inconsistency_gives_its_exact_distance():
    """B's declared ``T_tls_from_local`` is off by δ = (0, 0.25, 0) m from where B really is.

    Analytically: B's points are A's points P re-expressed in B's true LOCAL (P − (0.5, 0, 0));
    conditioning with the declared t_B gives P − (0.5, 0, 0) + (t_B − t_A) = P + δ. |δ| = 0.25 m
    is less than half of every lattice spacing (1 m in x, 2 m in y and z), so each point's
    nearest neighbour in the other epoch is its own counterpart, at exactly |δ|: every distance
    in both directions is 0.25 m, and so are median, p90, p95, max and rmse. All values are
    dyadic with |x| < 2¹², so every addition, square, mean and square root is exact.
    """
    p = _lattice()
    t_b_true = (T_A[0] + 0.5, T_A[1], T_A[2])
    pb = p - (np.asarray(t_b_true) - np.asarray(T_A))
    t_b_declared = (t_b_true[0], t_b_true[1] + 0.25, t_b_true[2])
    dc = _datum(p, pb, t_b_declared)

    assert dc.t_localA_from_localB_m == (0.5, 0.25, 0.0)
    for nn in (dc.b_to_a, dc.a_to_b):
        assert nn.n == 24
        assert (nn.median_m, nn.p90_m, nn.p95_m, nn.max_m, nn.rmse_m) == (0.25,) * 5
    # the declared truth gives back the identity
    exact = _datum(p, pb, t_b_true)
    assert exact.b_to_a.max_m == exact.a_to_b.max_m == 0.0


def test_conditioning_is_x_b_plus_t_b_minus_t_a_in_float64():
    """``t_localA_from_localB_m`` is the float64 ``t_B − t_A``, and B is moved by exactly that.

    Survey-sized translations are not exact decimals; the stored vector is the float64
    difference of the two stored translations, nothing re-rounded. With dyadic translations the
    same points expressed in the two LOCAL frames coincide exactly under ``x_B + (t_B − t_A)``,
    and the opposite sign would leave them 2 × (0.25, 0.125, 0) apart.
    """
    t_a = (4012300.123, 300100.456, 120.789)
    t_b = (4012300.623, 300100.256, 121.089)
    p = _lattice()
    axis = Centerline(np.array([t_a, (t_a[0] + 40.0, t_a[1], t_a[2])]), frame="TLS_GLOBAL")
    dc = measure_datum_check(
        p,
        p,
        T_tls_from_local_a=_translation(t_a),
        T_tls_from_local_b=_translation(t_b),
        axis=axis,
        support_ranges_m=SUPPORT,
        declaration=DECLARATION,
        sampling=SAMPLING,
        thresholds=None,
    )
    want = np.asarray(t_b, dtype=np.float64) - np.asarray(t_a, dtype=np.float64)
    assert dc.t_localA_from_localB_m == tuple(float(v) for v in want)

    offset = np.array([0.25, 0.125, 0.0])
    same_points_in_b = p - offset  # x_B = x_A − (t_B − t_A)
    dc = _datum(p, same_points_in_b, np.asarray(T_A) + offset)
    assert dc.b_to_a.max_m == dc.a_to_b.max_m == 0.0


def test_conditioning_keeps_coordinates_a_float32_sum_would_round():
    """§5.2: B is conditioned into A's LOCAL in float64. Hostile review C4 B-M01: the existing
    conditioning test uses lattice values that float32 holds exactly, so it cannot tell the two.

    Here every A point has x = k + 0.5 + 2⁻³⁰ (k = 0 … 39): exact in float64 (at most 36
    significant bits for x < 64), not representable in float32 (24 bits, ulp 2⁻¹⁸ at x ≥ 32).
    B is the same points in a LOCAL frame moved by t = (2⁻¹⁰, 2⁻¹¹, 0): x_B = x_A − t is exact in
    float64 (both terms are multiples of 2⁻³⁰ and the result stays below 2⁶), and so is
    x_B + t = x_A. Every nearest-neighbour distance is therefore exactly 0 in both directions. A
    float32 sum rounds x_B to the float32 grid first and lands 2⁻³⁰ m off A's x (≈ 9.3e-10 m), so
    max would not be 0. (init_points.ply stores f4, which float64 holds exactly; this pins the
    arithmetic, not a resolution the product's inputs have.)
    """
    tiny = 2.0**-30
    pa = _lattice() + np.array([tiny, 0.0, 0.0])
    t = np.array([2.0**-10, 2.0**-11, 0.0])
    pb = pa - t
    assert np.array_equal(pb + t, pa)  # the float64 identity the conditioning relies on
    assert not np.array_equal(pa.astype(np.float32).astype(np.float64), pa)  # off float32's grid
    dc = _datum(pa, pb, tuple(np.asarray(T_A) + t))
    assert dc.t_localA_from_localB_m == (2.0**-10, 2.0**-11, 0.0)
    assert dc.n_support_points_a == dc.n_support_points_b == 24
    assert dc.b_to_a.max_m == dc.a_to_b.max_m == 0.0


def test_empty_support_or_no_support_points_is_refused_by_the_frame_gate():
    """§5.2: an empty support, or an epoch with no init point in it, has n = 0 and null
    statistics, and ``frame_gate_of`` refuses it whatever the thresholds — before undecidable."""
    p = _lattice()
    thresholds = make_thresholds()
    for support, pb in (([], p), (SUPPORT, p[p[:, 0] < 30.0])):
        for thr in (None, thresholds):
            dc = _datum(p, pb, support=support, thresholds=thr)
            assert dc.b_to_a.n == dc.a_to_b.n == 0
            assert dc.b_to_a.median_m is None and dc.a_to_b.rmse_m is None
            assert dc.n_support_points_b == 0
            assert dc.gate == frame_gate_of(dc, thr.frame_gate if thr else None)
            assert dc.gate.frozen is (thr is not None) and dc.gate.passed is False
            assert "frame_gate is refused whatever thresholds say" in " ".join(dc.gate.reasons)
            assert dc.self_spacing_median_m_b is None

    dc = _datum(p, p, support=[])
    pair = product_pair().but(spec=make_spec(datum_support_ranges_m=[]), datum_check=dc)
    assert pair.inputs().judge_product(None).judgement.check("frame_gate").status == "refused"


def test_the_stored_gate_is_the_one_the_product_path_derives():
    """``measure_datum_check`` fills the gate exactly as ``judge_product`` re-derives it."""
    p = _lattice()
    for thr in (None, make_thresholds(), make_thresholds(datum_min_points_per_epoch=10)):
        dc = _datum(p, p.copy(), thresholds=thr)
        product = product_pair().but(datum_check=dc).inputs().judge_product(thr)
        assert product.frame_gate == dc.gate
    assert _datum(
        p, p.copy(), thresholds=make_thresholds(datum_min_points_per_epoch=10)
    ).gate.passed


def test_points_outside_the_support_are_not_measured():
    """B points far from A but outside every support range change nothing."""
    p = _lattice()
    stray = np.array([[20.5, 7.0, 7.0], [5.5, -30.0, 2.0], [39.0, 9.0, 0.0]])
    base = _datum(p, p.copy())
    dc = _datum(p, np.vstack([p, stray]))
    assert dc.n_support_points_b == base.n_support_points_b == 24
    assert (dc.b_to_a, dc.a_to_b) == (base.b_to_a, base.a_to_b)


def test_a_far_outlier_is_not_clipped():
    """One B point 40 m from the nearest A point, inside the support, counts at 40 m.

    B = A's 24 support points plus (35.5, 41, 1), whose nearest A point is (35.5, 1, 1): 40 m.
    B→A has 24 zeros and one 40: max = 40 m and rmse = sqrt(40² / 25) = 8 m (exact: 1600 and
    1600/25 = 64 are exact). With a clip at ``max_dist`` (``eval/geometry/metrics.py``, 1 m by
    default) max would be 1 m and rmse 0.2 m. A→B is unaffected (every A point is in B).
    """
    p = _lattice()
    dc = _datum(p, np.vstack([p, [[35.5, 41.0, 1.0]]]))
    assert dc.b_to_a.n == 25
    assert (dc.b_to_a.max_m, dc.b_to_a.rmse_m) == (40.0, 8.0)
    assert (dc.b_to_a.median_m, dc.b_to_a.p90_m, dc.b_to_a.p95_m) == (0.0, 0.0, 0.0)
    assert (dc.a_to_b.n, dc.a_to_b.max_m) == (24, 0.0)


def test_statistics_use_the_linear_percentile_and_the_self_spacing_of_the_support():
    """Quantiles are numpy's ``linear`` method; self spacing is over each epoch's support points.

    Distances 0, 1, 2, 3 (query points on a line, one reference point): linear quantiles are
    median 1.5, p90 2.7, p95 2.85 (= the numpy computation itself); rmse sqrt(14/4). The lattice
    support points are 1 m apart in x and 2 m in y and z, so their self spacing is 1 m, whatever
    lies outside the support.
    """
    q = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 0.0, 0.0], [3.0, 0.0, 0.0]])
    st = nn_stats(q, np.zeros((1, 3)))
    d = np.array([0.0, 1.0, 2.0, 3.0])
    assert PERCENTILE_METHOD == "linear"
    assert [st.median_m, st.p90_m, st.p95_m] == [
        float(v) for v in np.percentile(d, [50, 90, 95], method="linear")
    ]
    assert (st.max_m, st.rmse_m) == (3.0, math.sqrt(14.0 / 4.0))
    assert nn_stats(q, np.zeros((0, 3))).n == 0 and nn_stats(np.zeros((0, 3)), q).n == 0

    # A also has 400 points 0.25 m apart outside the support (x = 2 … 101.75 on y = z = 0): over
    # all its points the median spacing would be 0.25 m; over its support points it is 1 m
    dense = np.column_stack([2.0 + 0.25 * np.arange(400), np.zeros(400), np.zeros(400)])
    dense = dense[(dense[:, 0] < 32.0) | (dense[:, 0] > 38.0)]
    dc = _datum(np.vstack([_lattice(), dense]), _lattice())
    assert dc.self_spacing_median_m_a == dc.self_spacing_median_m_b == 1.0
    assert self_spacing_median_m(np.zeros((1, 3))) is None
    assert self_spacing_median_m(np.zeros((2, 3))) == 0.0  # duplicates are 0 apart, not skipped


def test_init_points_are_read_as_float64_local_metric(tmp_path):
    xyz = _lattice() + np.array([0.1, 0.2, 0.3])
    path = write_ply(PointCloud(xyz, frame="LOCAL_METRIC"), tmp_path / "init_points.ply")
    got = read_init_points(path)
    assert got.dtype == np.float64
    assert np.array_equal(got, xyz.astype(np.float32).astype(np.float64))
    other = write_ply(PointCloud(xyz, frame="SOURCE"), tmp_path / "source.ply")
    with pytest.raises(ContractError, match="expected LOCAL_METRIC"):
        read_init_points(other)


def test_the_datum_check_refuses_a_rotation_and_an_axis_not_in_tls_global():
    p = _lattice()
    rotated = _translation(T_A)
    rotated[0][1], rotated[1][0] = 1e-6, -1e-6
    with pytest.raises(ContractError, match="source_admissible"):
        measure_datum_check(
            p,
            p,
            T_tls_from_local_a=_translation(T_A),
            T_tls_from_local_b=rotated,
            axis=AXIS,
            support_ranges_m=SUPPORT,
            declaration=DECLARATION,
            sampling=SAMPLING,
            thresholds=None,
        )
    local_axis = Centerline(AXIS.vertices, frame="LOCAL_METRIC")
    with pytest.raises(ContractError, match="axis_common"):
        measure_datum_check(
            p,
            p,
            T_tls_from_local_a=_translation(T_A),
            T_tls_from_local_b=_translation(T_A),
            axis=local_axis,
            support_ranges_m=SUPPORT,
            declaration=DECLARATION,
            sampling=SAMPLING,
            thresholds=None,
        )
