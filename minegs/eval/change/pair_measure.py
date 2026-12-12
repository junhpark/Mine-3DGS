"""Measurements of the Phase 7 epoch pair (docs/PHASE7_CONTRACT.md §5.5, §5.6, §5.2).

Pure functions over in-memory inputs: two section series, the spec's ranges, two init clouds.
They produce the C1 record blocks (:class:`StationDelta`, :class:`RangeResult`,
:class:`StabilityEvidence`, :class:`DatumCheck`, :class:`Diagnostics`) and judge nothing; the
verdicts come from :func:`minegs.eval.change.pair.judge_change` over these blocks.

**One gap rule, one integrator (§5.5, §8.3-8).** Which station is an observation is decided by
``_stations`` of :mod:`minegs.eval.volume.coverage` (a section that is not ``valid``, or whose area
is not a finite number, is no observation), and every chainage integral goes through
``plan_integration`` (each epoch's own coverage and volume over a declared range) or
``segmented_integral`` with ``max_step=interval_m`` (the difference), which cut at exactly the
stations ``finite_runs`` cuts at. ``diff_sections`` (the diagnostic ``eval change``) uses the same
helpers; no integration code lives here.

* ΔA = A_B − A_A per station, only where both epochs observed it; ``None`` otherwise.
* ΔV = ∫ΔA ds over the spans of the declared range that were differenced (both epochs observed
  both ends of a grid step). No differenced span is no volume: ``None``, never 0.0.
* Coverage is each epoch's ``CoverageReport`` against the **declared** range, not the envelope of
  what happens to be observed.
* The stations only one epoch observed (``a_only``/``b_only``, runs of consecutive grid stations)
  and the spans ΔV says nothing about (``missing``) are reported, never integrated or filled
  with 0.

**Datum identity check (§5.2).** Each epoch's ``init_points.ply`` (LOCAL_METRIC, float32 on disk,
float64 here) is conditioned into epoch A's LOCAL_METRIC with ``x_A = x_B + (t_B − t_A)``, each
epoch selects its points whose chainage on the common TLS_GLOBAL axis lies in a declared support
range, and nearest-neighbour distances are measured both ways among those support points:
unsigned, no clip, no inlier threshold (``eval/geometry/metrics.py`` clips at ``max_dist`` and is
not used). The frame gate verdict is :func:`~minegs.eval.change.pair.frame_gate_of` over the
measured block and the supplied thresholds, never a caller's verdict.

**Statistics.** Every median and percentile here is ``numpy.percentile(..., method="linear")``
(:data:`PERCENTILE_METHOD`, numpy's default, Hyndman & Fan type 7) in float64; rmse is
``sqrt(mean(d²))``; max is the largest distance. Nothing is clipped or trimmed.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy.spatial import cKDTree

from minegs.core.centerline import Centerline
from minegs.core.errors import ContractError
from minegs.core.pointcloud import read_ply

# the module, not its names: whichever of pair/pair_measure is imported first, the other's
# names are looked up at call time (check_change_record re-runs these measurements)
from minegs.eval.change import pair as _judge
from minegs.eval.change.pair_records import (
    ChangePairSpec,
    ChangeThresholds,
    DatumCheck,
    DatumDeclaration,
    DatumSampling,
    DeclaredRange,
    Diagnostics,
    GateVerdict,
    NearestNeighbourStats,
    RadialDelta,
    RangeResult,
    ReferenceChange,
    StabilityEvidence,
    StationDelta,
    declaration_sha256,
    observed_sign_of,
    sign_consistent_of,
    stability_summary,
)
from minegs.eval.sections.sections import Section, SectionSeries
from minegs.eval.volume.coverage import (
    EPS_M,
    Interval,
    _stations,
    _stations_in_intervals,
    finite_runs,
    plan_integration,
    segmented_integral,
    subtract_intervals,
    total_length,
)

__all__ = [
    "PERCENTILE_METHOD",
    "RADIAL_PER_STATION_KEYS",
    "PairMeasurements",
    "measure_datum_check",
    "measure_diagnostics",
    "measure_pair",
    "nn_stats",
    "read_init_points",
    "require_common_grid",
    "self_spacing_median_m",
    "support_mask",
]

#: The quantile definition of every median/p90/p95 this module reports (numpy's default).
PERCENTILE_METHOD = "linear"

#: Keys of one ``RadialDelta.per_station`` entry. ``delta_r_m`` has one entry per angle bin:
#: ``r_B − r_A`` where both epochs observed the bin (non-``None`` radius), ``None`` where either
#: epoch's radius was interpolated. ``bins_compared + bins_excluded_interpolated == angle_bins``.
RADIAL_PER_STATION_KEYS: tuple[str, ...] = (
    "chainage_m",
    "delta_r_m",
    "bins_compared",
    "bins_excluded_interpolated",
)


# --------------------------------------------------------------------------------------------
# The paired series (one gap rule)
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Paired:
    """Two grid-identical series read station by station with coverage's own reading.

    ``area_*`` is NaN wherever ``_stations`` says the section is no observation. ``s`` is the
    mean of the two epochs' station chainages, as ``diff_sections`` pairs them: symmetric in the
    epochs, and exactly the grid value when both series were cut on one grid.
    """

    s: np.ndarray
    area_a: np.ndarray
    area_b: np.ndarray
    sections_a: tuple[Section, ...]
    sections_b: tuple[Section, ...]
    interval_m: float

    @property
    def delta(self) -> np.ndarray:
        """B − A, NaN unless both epochs observed the station."""
        return self.area_b - self.area_a


def _in_station_order(series: SectionSeries) -> tuple[Section, ...]:
    # the same stable sort ``_stations`` and coverage's ``_interpolated_fraction`` use
    order = np.argsort(np.asarray(series.chainages(), dtype=np.float64), kind="stable")
    return tuple(series.sections[int(i)] for i in order)


def _require_same_grid(a: SectionSeries, b: SectionSeries, what: str) -> None:
    """Step 7's rule (exact interval/thickness/bins, frame TLS_GLOBAL, stations within EPS_M).

    The loader and ``judge_change`` enforce it before a pair is judged; restated here because
    pairing two series station by station is meaningless without it, and a measurement over a
    mismatched grid must not exist even transiently.
    """
    fails = []
    for field in ("interval_m", "thickness_m", "angle_bins"):
        va, vb = getattr(a, field), getattr(b, field)
        if va != vb:
            fails.append(f"{field} differs ({va!r} vs {vb!r})")
    for role, x in (("a", a), ("b", b)):
        if x.frame != "TLS_GLOBAL":
            fails.append(f"series {role} frame is {x.frame!r}, not 'TLS_GLOBAL'")
    sa = np.sort(np.asarray(a.chainages(), dtype=np.float64))
    sb = np.sort(np.asarray(b.chainages(), dtype=np.float64))
    if len(sa) != len(sb):
        fails.append(f"station count differs ({len(sa)} vs {len(sb)})")
    elif len(sa) and not float(np.max(np.abs(sa - sb))) <= EPS_M:
        fails.append(f"station lists differ (max |Δs| {float(np.max(np.abs(sa - sb))):.6g} m)")
    elif not len(sa):
        fails.append("the series have no stations")
    if fails:
        raise _judge.u_refusal("grid_identical", f"{what}: " + "; ".join(fails))


def _pair(a: SectionSeries, b: SectionSeries, what: str = "section series") -> _Paired:
    _require_same_grid(a, b, what)
    sa, area_a = _stations(a)
    sb, area_b = _stations(b)
    return _Paired(
        s=(sa + sb) / 2.0,
        area_a=area_a,
        area_b=area_b,
        sections_a=_in_station_order(a),
        sections_b=_in_station_order(b),
        interval_m=float(a.interval_m),
    )


def _range_difference(p: _Paired, d: np.ndarray, rng: Interval) -> tuple[float | None, list]:
    """∫d ds over the differenced spans inside *rng* (coverage's inclusion rule), null-not-zero."""
    inside = _stations_in_intervals(p.s, [rng])
    dv, spans = segmented_integral(p.s[inside], d[inside], max_step=p.interval_m)
    return (dv if spans else None), spans


def _one_epoch_only(p: _Paired, rng: Interval, valid: np.ndarray, other: np.ndarray) -> list:
    """§5.5: the grid stations inside *rng* (coverage's inclusion rule) that one epoch observed
    (*valid*) and the other did not (*other*), as maximal runs of consecutive grid stations.

    A run is ``(first chainage, last chainage)``; a lone station is ``(s, s)``. Consecutive means
    one grid step apart (``finite_runs`` with ``max_step=interval_m``, the one gap rule), so a
    station missing from both series splits a run as it splits an integral. Reported, never
    integrated: these are station intervals, not spans with a length to fill.
    """
    one = _stations_in_intervals(p.s, [rng]) & valid & ~other
    runs = finite_runs(np.where(one, 1.0, np.nan), at=p.s, max_step=p.interval_m)
    return [(float(p.s[run[0]]), float(p.s[run[-1]])) for run in runs]


def _volume(segments) -> float | None:
    """An epoch's own volume over a range: its integrated segments, or null when there are none."""
    return sum(g.volume_m3 for g in segments) if segments else None


def _interval(r: Sequence[float]) -> Interval:
    return (float(r[0]), float(r[1]))


# --------------------------------------------------------------------------------------------
# §5.5 stations and change ranges, §5.6 stability evidence
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class PairMeasurements:
    """The claim measurements of one pair: every grid station, every change range, stability."""

    stations: tuple[StationDelta, ...]
    change_ranges: tuple[RangeResult, ...]
    stability: StabilityEvidence | None


def _roles(
    p: _Paired, change_ranges: Sequence[DeclaredRange], stability: Sequence[Interval]
) -> list[tuple[str, str | None]]:
    """Each station's role and range id (§4.3), with coverage's inclusion rule.

    §5.4-3 forbids two ranges sharing a station and ``judge_change`` refuses it at step 8 (U); a
    station claimed by two ranges here keeps the first change range in spec order, else the first
    stability range, so that the §6 order alone decides which U check names the refusal.
    """
    out: list[tuple[str, str | None]] = [("other", None)] * len(p.s)
    claimed = np.zeros(len(p.s), dtype=bool)
    for role, range_id, rng in [
        *(("change", r.range_id, _interval(r.range_m)) for r in change_ranges),
        *(("stability", None, rng) for rng in stability),
    ]:
        inside = _stations_in_intervals(p.s, [rng]) & ~claimed
        for i in np.flatnonzero(inside):
            out[int(i)] = (role, range_id)
        claimed |= inside
    return out


def _station_deltas(
    p: _Paired, change_ranges: Sequence[DeclaredRange], stability: Sequence[Interval]
) -> tuple[StationDelta, ...]:
    out = []
    roles = _roles(p, change_ranges, stability)
    for i, (role, range_id) in enumerate(roles):
        va, vb = bool(np.isfinite(p.area_a[i])), bool(np.isfinite(p.area_b[i]))
        area_a = float(p.area_a[i]) if va else None
        area_b = float(p.area_b[i]) if vb else None
        # ΔA only where both epochs observed the station; null is not 0
        delta = area_b - area_a if area_a is not None and area_b is not None else None
        out.append(
            StationDelta(
                chainage_m=float(p.s[i]),
                area_a_m2=area_a,
                area_b_m2=area_b,
                delta_area_m2=delta,
                valid_a=va,
                valid_b=vb,
                empty_bins_a=int(p.sections_a[i].empty_bins),
                empty_bins_b=int(p.sections_b[i].empty_bins),
                role=role,  # type: ignore[arg-type]
                range_id=range_id,
            )
        )
    return tuple(out)


def _range_result(
    p: _Paired, series_a: SectionSeries, series_b: SectionSeries, r: DeclaredRange
) -> RangeResult:
    rng = _interval(r.range_m)
    seg_a, cov_a = plan_integration(series_a, [rng])
    seg_b, cov_b = plan_integration(series_b, [rng])
    dv, spans = _range_difference(p, p.delta, rng)
    sign = observed_sign_of(dv)
    valid_a, valid_b = np.isfinite(p.area_a), np.isfinite(p.area_b)
    return RangeResult(
        range_id=r.range_id,
        range_m=rng,
        intent=r.intent,
        expected_direction=r.expected_direction,
        coverage_a=cov_a,
        coverage_b=cov_b,
        volume_a_m3=_volume(seg_a),
        volume_b_m3=_volume(seg_b),
        delta_volume_m3=dv,
        differenced_intervals_m=spans,
        # what ΔV says nothing about, against the declared range (as CoverageReport's missing is
        # against the requested range)
        missing_intervals_m=subtract_intervals([rng], spans),
        # §5.5: the stations valid in exactly one epoch. Reported, never integrated.
        a_only_intervals_m=_one_epoch_only(p, rng, valid_a, valid_b),
        b_only_intervals_m=_one_epoch_only(p, rng, valid_b, valid_a),
        interpolated_bin_fraction_a=cov_a.interpolated_bin_fraction,
        interpolated_bin_fraction_b=cov_b.interpolated_bin_fraction,
        observed_sign=sign,
        sign_consistent=sign_consistent_of(r.expected_direction, sign),
        significance_verdict=None,
    )


def _stability(
    p: _Paired,
    series_a: SectionSeries,
    series_b: SectionSeries,
    ranges: Sequence[Interval],
    stations: Sequence[StationDelta],
) -> StabilityEvidence | None:
    if not ranges:
        return None
    deltas = [
        st.delta_area_m2
        for st in stations
        if st.role == "stability" and st.delta_area_m2 is not None
    ]
    n, mean, std, max_abs = stability_summary(deltas)
    per_range: list[float | None] = []
    per_m: list[float | None] = []
    for rng in ranges:
        dv, spans = _range_difference(p, p.delta, rng)
        per_range.append(dv)
        # per metre of what was differenced: dividing by the declared length would read the
        # unobserved part as ΔA = 0
        per_m.append(None if dv is None else dv / total_length(spans))
    return StabilityEvidence(
        ranges_m=list(ranges),
        coverage_a=[plan_integration(series_a, [rng])[1] for rng in ranges],
        coverage_b=[plan_integration(series_b, [rng])[1] for rng in ranges],
        n_stations=n,
        delta_area_m2=deltas,
        mean_m2=mean,
        std_m2=std,
        max_abs_m2=max_abs,
        delta_volume_m3_per_range=per_range,
        delta_volume_per_m_m2=per_m,
    )


def measure_pair(
    series_a: SectionSeries, series_b: SectionSeries, spec: ChangePairSpec
) -> PairMeasurements:
    """§5.5 stations and change ranges and §5.6 stability evidence of one pair.

    *series_a*/*series_b* are the two epochs' section series on the common grid (step 7; a
    mismatched grid is refused as ``grid_identical``). Sign: Δ = B − A.
    """
    p = _pair(series_a, series_b)
    # Step 8's empty-range rule, named before plan_integration's unnamed refusal can run
    # (the measurements are judge_change's inputs, so they are computed first).
    empty = [
        f"change range {r.range_id!r} {_judge._fmt(r.range_m)}"
        for r in spec.change_ranges
        if _judge.empty_on_the_grid(r.range_m)
    ] + [
        f"stability range {_judge._fmt(r)}"
        for r in spec.stability_ranges_m
        if _judge.empty_on_the_grid(r)
    ]
    if empty:
        raise _judge.u_refusal(
            "spec_ranges",
            "; ".join(
                f"{x}: lo and hi are within EPS_M of each other, so on the common grid it is "
                "one station and not lo < hi (§4.1)"
                for x in empty
            ),
        )
    stability = [_interval(r) for r in spec.stability_ranges_m]
    stations = _station_deltas(p, spec.change_ranges, stability)
    ranges = tuple(_range_result(p, series_a, series_b, r) for r in spec.change_ranges)
    return PairMeasurements(
        stations=stations,
        change_ranges=ranges,
        stability=_stability(p, series_a, series_b, stability, stations),
    )


# --------------------------------------------------------------------------------------------
# §5.5 (a)(b) diagnostics
# --------------------------------------------------------------------------------------------


def _reference_change(
    series_a: SectionSeries,
    ref_a: SectionSeries,
    ref_b: SectionSeries,
    change_ranges: Sequence[RangeResult],
) -> list[ReferenceChange]:
    # "같은 격자" (§5.5 (a)): the reference series pair station by station with each other and
    # with the claim sections, or ΔV_GS − ΔV_ref compares two different sets of stations.
    _require_same_grid(series_a, ref_a, "reference_sections of epoch a vs the sections")
    q = _pair(ref_a, ref_b, "reference_sections a vs b")
    out = []
    for r in change_ranges:
        rng = _interval(r.range_m)
        dv_ref, _ = _range_difference(q, q.delta, rng)
        gs = r.delta_volume_m3
        out.append(
            ReferenceChange(
                range_id=r.range_id,
                delta_volume_ref_m3=dv_ref,
                gs_minus_ref_m3=None if gs is None or dv_ref is None else gs - dv_ref,
                coverage_ref_a=plan_integration(ref_a, [rng])[1],
                coverage_ref_b=plan_integration(ref_b, [rng])[1],
            )
        )
    return out


def _radial_delta(p: _Paired) -> RadialDelta:
    """Bin-wise r_B − r_A at stations both epochs observed; interpolated bins counted, not used.

    A section that is an observation (``_stations``) has every empty bin's radius interpolated
    for its area (``extract_sections``); those bins are ``None`` in ``radii_m``. Only bins with
    a radius in both epochs are differenced.
    """
    compared = excluded = 0
    per_station: list[dict[str, Any]] = []
    both = np.isfinite(p.area_a) & np.isfinite(p.area_b)
    for i in np.flatnonzero(both):
        ra, rb = p.sections_a[int(i)].radii_m, p.sections_b[int(i)].radii_m
        dr = [
            None if xa is None or xb is None else float(xb) - float(xa)
            for xa, xb in zip(ra, rb, strict=True)
        ]
        n_cmp = sum(v is not None for v in dr)
        compared += n_cmp
        excluded += len(dr) - n_cmp
        per_station.append(
            {
                "chainage_m": float(p.s[int(i)]),
                "delta_r_m": dr,
                "bins_compared": n_cmp,
                "bins_excluded_interpolated": len(dr) - n_cmp,
            }
        )
    return RadialDelta(
        bins_compared=compared, bins_excluded_interpolated=excluded, per_station=per_station
    )


def require_common_grid(
    series_a: SectionSeries,
    series_b: SectionSeries,
    reference_a: SectionSeries | None = None,
    reference_b: SectionSeries | None = None,
) -> None:
    """§6 step 7 (``grid_identical``, U) for every series the pair measures, at once.

    The claim sections pair with each other and, when both epochs have reference series, those
    pair with the claim sections and with each other (§5.5 (a) "같은 격자"). Run before
    :func:`measure_pair`, so a later step's refusal there (step 8's empty range) cannot decide
    ahead of an earlier one (§6 order: the first failing U check decides).
    """
    _require_same_grid(series_a, series_b, "section series")
    if reference_a is not None and reference_b is not None:
        _require_same_grid(series_a, reference_a, "reference_sections of epoch a vs the sections")
        _require_same_grid(reference_a, reference_b, "reference_sections a vs b")


def measure_diagnostics(
    series_a: SectionSeries,
    series_b: SectionSeries,
    change_ranges: Sequence[RangeResult],
    reference_a: SectionSeries | None = None,
    reference_b: SectionSeries | None = None,
) -> Diagnostics:
    """§5.5 (a) TLS reference change and (b) radial Δr. Not claim or gate evidence.

    ``reference_change`` exists only when both epochs have reference series; ΔV_ref uses the
    same kernel and ``gs_minus_ref_m3`` is null when either ΔV is null. *change_ranges* are the
    pair's measured ranges (``measure_pair``), whose ΔV is the ΔV_GS of the comparison.
    """
    p = _pair(series_a, series_b)
    reference = None
    if reference_a is not None and reference_b is not None:
        reference = _reference_change(series_a, reference_a, reference_b, change_ranges)
    return Diagnostics(reference_change=reference, radial_delta=_radial_delta(p))


# --------------------------------------------------------------------------------------------
# §5.2 DatumCheck
# --------------------------------------------------------------------------------------------


def read_init_points(path: str | Path) -> np.ndarray:
    """An epoch's ``init_points.ply`` as float64 LOCAL_METRIC coordinates (f4 on disk, exact)."""
    pc = read_ply(path)
    if pc.frame != "LOCAL_METRIC":
        raise ContractError(f"{path}: frame is {pc.frame}, expected LOCAL_METRIC")
    return np.asarray(pc.xyz, dtype=np.float64)


def _xyz(points: Any, role: str) -> np.ndarray:
    p = np.asarray(points, dtype=np.float64)
    if p.ndim != 2 or p.shape[1] != 3:
        raise ContractError(f"init points of epoch {role} must be an (N, 3) array, got {p.shape}")
    if not np.isfinite(p).all():
        raise ContractError(f"init points of epoch {role} hold non-finite coordinates")
    return p


def _translation(T: Any, role: str) -> np.ndarray:
    """``t`` of a translation-only ``T_tls_from_local`` (the builder's ``allclose(R, I, 1e-12)``)."""
    m = np.asarray(T, dtype=np.float64)
    if m.shape != (4, 4) or not np.isfinite(m).all():
        raise ContractError(f"T_tls_from_local of epoch {role} must be a finite 4x4 matrix")
    if not np.allclose(m[:3, :3], np.eye(3), atol=1e-12):
        raise _judge.u_refusal(
            "source_admissible",
            f"epoch {role} T_tls_from_local has a rotation (translation-only required)",
        )
    return m[:3, 3].copy()


def support_mask(
    axis: Centerline, points_tls: np.ndarray, support_ranges_m: Sequence[Sequence[float]]
) -> np.ndarray:
    """Points whose chainage on *axis* lies in a support range (closed, as ``holdout_mask``)."""
    keep = np.zeros(len(points_tls), dtype=bool)
    if not len(points_tls) or not support_ranges_m:
        return keep
    s, _ = axis.project(points_tls)
    for lo, hi in support_ranges_m:
        keep |= (s >= float(lo)) & (s <= float(hi))
    return keep


def _quantiles(d: np.ndarray, q: Sequence[float]) -> list[float]:
    return [float(v) for v in np.percentile(d, q, method=PERCENTILE_METHOD)]


def nn_stats(query: np.ndarray, reference: np.ndarray) -> NearestNeighbourStats:
    """Distance from each *query* point to its nearest *reference* point: no clip, no threshold.

    ``n`` is the number of query points that have a reference to be near; with no reference
    point or no query point there are no distances, ``n = 0`` and every statistic is null.
    """
    if not len(query) or not len(reference):
        return NearestNeighbourStats(n=0)
    d, _ = cKDTree(reference).query(query, k=1)
    d = np.asarray(d, dtype=np.float64)
    median, p90, p95 = _quantiles(d, (50.0, 90.0, 95.0))
    return NearestNeighbourStats(
        n=len(d),
        median_m=median,
        p90_m=p90,
        p95_m=p95,
        max_m=float(d.max()),
        rmse_m=float(np.sqrt(np.mean(d * d))),
    )


def self_spacing_median_m(points: np.ndarray) -> float | None:
    """Median distance from each point to its nearest *other* point; null for fewer than 2."""
    if len(points) < 2:
        return None
    d, _ = cKDTree(points).query(points, k=2)
    return _quantiles(np.asarray(d[:, 1], dtype=np.float64), (50.0,))[0]


def measure_datum_check(
    points_a: Any,
    points_b: Any,
    *,
    T_tls_from_local_a: Any,
    T_tls_from_local_b: Any,
    axis: Centerline,
    support_ranges_m: Sequence[Sequence[float]],
    declaration: DatumDeclaration,
    sampling: DatumSampling,
    thresholds: ChangeThresholds | None,
) -> DatumCheck:
    """§5.2 measured identity check of the declared common datum, with its frame gate filled.

    *points_a*/*points_b* are each epoch's init points in its own LOCAL_METRIC
    (:func:`read_init_points`); *axis* is the common axis in TLS_GLOBAL. B is conditioned into
    A's LOCAL_METRIC as ``x_B + (t_B − t_A)`` in float64; each epoch's support points are those
    whose TLS_GLOBAL position (``x + t`` with its own ``t``) projects into a support range. The
    gate is ``frame_gate_of(block, thresholds.frame_gate)`` — empty support or an epoch with no
    support point is refused whatever the thresholds, no thresholds is undecidable.
    """
    if axis.frame != "TLS_GLOBAL":
        raise _judge.u_refusal(
            "axis_common", f"the datum support axis is in {axis.frame!r}, not 'TLS_GLOBAL'"
        )
    pa, pb = _xyz(points_a, "a"), _xyz(points_b, "b")
    ta, tb = _translation(T_tls_from_local_a, "a"), _translation(T_tls_from_local_b, "b")
    t_ab = tb - ta
    pb_in_a = pb + t_ab
    support = [_interval(r) for r in support_ranges_m]
    qa = pa[support_mask(axis, pa + ta, support)]
    qb = pb_in_a[support_mask(axis, pb + tb, support)]
    fields: dict[str, Any] = {
        "declaration": declaration,
        "declaration_sha256": declaration_sha256(declaration),
        "support_ranges_m": support,
        "t_localA_from_localB_m": (float(t_ab[0]), float(t_ab[1]), float(t_ab[2])),
        "sampling": sampling,
        "n_support_points_a": len(qa),
        "n_support_points_b": len(qb),
        "b_to_a": nn_stats(qb, qa),
        "a_to_b": nn_stats(qa, qb),
        "self_spacing_median_m_a": self_spacing_median_m(qa),
        "self_spacing_median_m_b": self_spacing_median_m(qb),
    }
    # frame_gate_of reads the block's statistics and never its gate; the placeholder below is
    # replaced before anything returns
    ungated = DatumCheck(
        **fields, gate=GateVerdict(frozen=False, passed=False, reasons=["not yet derived"])
    )
    gate = _judge.frame_gate_of(ungated, thresholds.frame_gate if thresholds is not None else None)
    return DatumCheck(**fields, gate=gate)
