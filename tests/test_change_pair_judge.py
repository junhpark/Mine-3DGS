"""Phase 7 C1: the pure ``judge_change`` table, the §6 outcome classes and the re-derivation.

docs/PHASE7_CONTRACT.md §6 (21-step order, U/E/P/N, "run 이 없는 epoch"), §7, §9 (표 테스트), §10.

How the cases are built: every case starts from the baseline pair of
``tests/change_pair_scene.py`` and changes one input. For a U check the call must raise
``ContractError`` naming the check — and, being a raise, returns no judgement. For an E/P/N check
the judgement must show the target check with the expected status while *every other check
keeps its baseline status* (§9 판정 단언 규칙), and only then is the exception class asserted.

The baseline here is ``granting_pair()``: frame and significance gates injected frozen and
passed. That injection is the only route to the ``change_volume`` branch, it exists only in this
file (AD-1, §5.6, §9), and none of its judgements is ever assembled into a ``ChangePairRecord``.
Records are built by ``make_record``, which goes through ``JudgeInputs.judge_product`` — the
product path, where no caller supplies a verdict.
"""

from __future__ import annotations

import pytest
from minegs.core.errors import ContractError, NotYetImplementedError, ProtocolViolation
from minegs.eval.change.pair import (
    NO_FROZEN_FRAME_THRESHOLDS,
    PAIR_CHECK_ORDER,
    Calibration,
    ChangePairRecord,
    FrameGateThresholds,
    GateVerdict,
    canonical_capture,
    derive_claim,
    derive_execution,
    enforce_outcome,
    frame_gate_of,
    frame_gate_verdict,
    recorded_judge_inputs,
    rederive_record,
    significance_gate_verdict,
)
from minegs.eval.protocol import Claim, Protocol
from pydantic import ValidationError

import change_pair_scene
from change_pair_scene import (
    CODE,
    FROZEN_PASS,
    SUPPORT,
    granting_pair,
    grid,
    holdout_judgement,
    make_datum,
    make_range,
    make_record,
    make_side,
    make_spec,
    make_stability,
    make_stations,
    make_thresholds,
    nn,
    product_pair,
    raw_cloud_overrides,
    reconstruction_judgement,
)

NYI_MESSAGE = (
    "chunked change epochs is scheduled for Phase TBD; excluded from Phase 7 "
    "(docs/PHASE7_CONTRACT.md §13 #9) (docs/ROADMAP.md §3)."
)


def rederive(rec):
    """The conclusions stage of ``check_change_record`` over the record's own stored inputs.

    ``check_change_record`` re-opens every artifact a record rests on first (§4.3, C2) and the
    in-memory records of ``change_pair_scene`` have none, so it refuses them at that step
    (``tests/test_change_pair_record.py``). What these C1 tests pin is the re-derivation of the
    verdicts, claim and outcome, which ``check_change_record`` runs on the re-opened inputs.
    """
    return rederive_record(rec, recorded_judge_inputs(rec))


def dated(role: str, value: str | None):
    return make_side(
        role, **{"capture_epoch.date": value, "capture_parsed": canonical_capture(value)}
    )


def statuses(judgement) -> dict[str, str]:
    return {c.name: c.status for c in judgement.checks}


def assert_only(judgement, expected: dict[str, str]) -> None:
    """The named checks have the given status; every other check passes (the baseline)."""
    got = statuses(judgement)
    want = {n: expected.get(n, "pass") for n in PAIR_CHECK_ORDER}
    assert got == want


def with_spec(pair, spec, **extra):
    """Swap the spec and rebuild every input that is derived from its ranges."""
    stations = make_stations(spec)
    ranges = tuple(make_range(r.range_id, r.range_m) for r in spec.change_ranges)
    stability = (
        make_stability(stations, [tuple(r) for r in spec.stability_ranges_m])
        if spec.stability_ranges_m
        else None
    )
    datum = make_datum([tuple(r) for r in spec.datum_support_ranges_m], gate=pair.datum_check.gate)
    return pair.but(
        spec=spec,
        stations=tuple(stations),
        change_ranges=ranges,
        stability=stability,
        datum_check=datum,
        **extra,
    )


def with_holdout(pair, holdout):
    return pair.but(
        side_a=make_side("a", holdout_ranges_m=[list(h) for h in holdout]),
        side_b=make_side("b", holdout_ranges_m=[list(h) for h in holdout]),
        judgement_a=holdout_judgement(holdout),
        judgement_b=holdout_judgement(holdout),
    )


# ============================================================================ granting branch


def test_granting_branch_only_with_injected_frozen_gates():
    """§6 first row: every check passes ⇒ Protocol.CHANGE + Claim.CHANGE_VOLUME, exit 0.

    Reached only here, with test-injected frozen ``GateVerdict``s; never through
    ``ChangeThresholds`` or ``check_change_record`` (AD-1, §9).
    """
    j = granting_pair().judge()
    assert_only(j, {})
    assert j.protocols == [Protocol.CHANGE]
    assert j.claims == [Claim.CHANGE_VOLUME]
    assert j.refusals == []
    assert derive_claim(j) == "change_volume"
    enforce_outcome(j, diagnostic=False)  # returns: nothing refused
    enforce_outcome(j, diagnostic=True)


def test_product_path_never_grants():
    """§5.6: the product path builds the significance verdict itself; it is never frozen."""
    assert significance_gate_verdict().frozen is False
    for thresholds in (None, make_thresholds()):
        p = granting_pair()
        product = p.inputs().judge_product(thresholds)
        assert product.significance.gate.frozen is False
        assert product.judgement.check("significance_gate").status == "undecidable"
        assert product.judgement.claims == [Claim.GEOMETRY_DIAGNOSTIC]
        assert derive_claim(product.judgement) == "geometry_diagnostic"
    # With test-only frame thresholds the frame gate passes and significance alone refuses.
    product = granting_pair().inputs().judge_product(make_thresholds())
    assert_only(product.judgement, {"significance_gate": "undecidable"})
    assert product.frame_gate == GateVerdict(frozen=True, passed=True, reasons=[])


def test_product_pair_without_thresholds_is_protocol_violation():
    j = product_pair().judge()
    assert_only(
        j,
        {
            "frame_gate": "undecidable",
            "significance_gate": "undecidable",
            "calibration_excluded": "undecidable",
        },
    )
    with pytest.raises(ProtocolViolation, match=NO_FROZEN_FRAME_THRESHOLDS) as e:
        enforce_outcome(j, diagnostic=False)
    assert "check frame_gate (P)" in str(e.value)
    for line in j.refusals:  # every refusal is listed
        assert line in str(e.value)
    enforce_outcome(j, diagnostic=True)


# ============================================================================ U checks (steps 4-9)


def _p(**changes):
    return granting_pair().but(**changes)


U_CASES = {
    "epoch_declared: b has no capture_epoch": (
        "epoch_declared",
        lambda: _p(side_b=make_side("b", capture_epoch=None, capture_parsed=None)),
    ),
    "epoch_ids_distinct: same id": (
        "epoch_ids_distinct",
        lambda: _p(side_b=make_side("b", **{"capture_epoch.id": "ep1"})),
    ),
    "epoch_ids_distinct: blank id": (
        "epoch_ids_distinct",
        lambda: _p(side_b=make_side("b", **{"capture_epoch.id": "  "})),
    ),
    "epoch_ids_distinct: empty id": (
        "epoch_ids_distinct",
        lambda: _p(side_a=make_side("a", **{"capture_epoch.id": ""})),
    ),
    "dataset_distinct: same dataset_id": (
        "dataset_distinct",
        lambda: _p(side_b=make_side("b", dataset_id="tunnel_ep1")),
    ),
    "dataset_distinct: same hash": (
        "dataset_distinct",
        lambda: _p(side_b=make_side("b", dataset_hash="a" * 64)),
    ),
    "raw_assets_disjoint: shared digest": (
        "raw_assets_disjoint",
        lambda: _p(side_b=make_side("b", raw_asset_sha256=["raw_b_scan", "raw_a_e57"])),
    ),
    "raw_assets_disjoint: empty comparison set": (
        "raw_assets_disjoint",
        lambda: _p(side_b=make_side("b", raw_asset_sha256=[])),
    ),
    "spec_expectations: epoch id": (
        "spec_expectations",
        lambda: _p(spec=make_spec(**{"epoch_b.expected_epoch_id": "ep3"})),
    ),
    "spec_expectations: dataset id": (
        "spec_expectations",
        lambda: _p(spec=make_spec(**{"epoch_a.expected_dataset_id": "tunnel_ep2_rebuild"})),
    ),
    "capture_order: reversed dates (no swap)": (
        "capture_order",
        lambda: _p(side_a=dated("a", "2026-03-01"), side_b=dated("b", "2026-01-01")),
    ),
    "source_admissible: rotation in T_tls_from_local": (
        "source_admissible",
        lambda: _p(
            side_b=make_side(
                "b",
                T_tls_from_local=[
                    [1.0, -1e-6, 0.0, 4012300.5],
                    [1e-6, 1.0, 0.0, 300100.0],
                    [0.0, 0.0, 1.0, 120.0],
                    [0.0, 0.0, 0.0, 1.0],
                ],
            )
        ),
    ),
    "axis_common: different axis bytes": (
        "axis_common",
        lambda: _p(side_b=make_side("b", reference_axis_sha256="bx" * 32)),
    ),
    "grid_identical: interval": ("grid_identical", lambda: _p(grid_b=grid(interval_m=2.0))),
    "grid_identical: thickness": ("grid_identical", lambda: _p(grid_b=grid(thickness_m=3.0))),
    "grid_identical: angle bins": ("grid_identical", lambda: _p(grid_b=grid(angle_bins=8))),
    "grid_identical: frame": ("grid_identical", lambda: _p(grid_b=grid(frame="LOCAL_METRIC"))),
    "grid_identical: stations shifted 0.25 m": (
        "grid_identical",
        lambda: _p(grid_b=grid(chainages_m=tuple(s + 0.25 for s in range(41)))),
    ),
    "grid_identical: different end": (
        "grid_identical",
        lambda: _p(grid_b=grid(chainages_m=tuple(float(s) for s in range(36)))),
    ),
    # hostile review C4 A3: |Δs| = nan is not within EPS_M (``nan > EPS_M`` would pass it)
    "grid_identical: a NaN station in b": (
        "grid_identical",
        lambda: _p(grid_b=grid(chainages_m=(*(float(s) for s in range(40)), float("nan")))),
    ),
    "spec_ranges: boundary off the grid (no snap)": (
        "spec_ranges",
        lambda: _p(spec=make_spec(**{"change_ranges.0.range_m": [10.5, 14.0]})),
    ),
    "spec_ranges: change range one station wide (hi - lo <= EPS_M)": (
        "spec_ranges",
        lambda: _p(spec=make_spec(**{"change_ranges.0.range_m": [10.0, 10.0 + 5e-10]})),
    ),
    "spec_ranges: stability range one station wide": (
        "spec_ranges",
        lambda: _p(spec=make_spec(stability_ranges_m=[[20.0, 20.0 + 5e-10]])),
    ),
    "spec_ranges: boundary outside the axis": (
        "spec_ranges",
        lambda: _p(spec=make_spec(**{"stability_ranges_m": [[20.0, 45.0]]})),
    ),
    "spec_ranges: change overlaps stability": (
        "spec_ranges",
        lambda: _p(spec=make_spec(stability_ranges_m=[[13.0, 18.0]])),
    ),
    "spec_ranges: change touches stability at a station": (
        "spec_ranges",
        lambda: _p(spec=make_spec(stability_ranges_m=[[14.0, 18.0]])),
    ),
    "spec_ranges: change ranges touch": (
        "spec_ranges",
        lambda: _p(
            spec=make_spec(
                change_ranges=[
                    {
                        "range_id": "R1",
                        "range_m": [10.0, 14.0],
                        "intent": "excavation",
                        "expected_direction": "increase",
                    },
                    {
                        "range_id": "R2",
                        "range_m": [14.0, 16.0],
                        "intent": "unknown",
                        "expected_direction": "unknown",
                    },
                ]
            )
        ),
    ),
    "spec_ranges: support overlaps holdout": (
        "spec_ranges",
        lambda: _p(spec=make_spec(datum_support_ranges_m=[[24.0, 30.0]])),
    ),
    "spec_ranges: support touches holdout": (
        "spec_ranges",
        lambda: _p(spec=make_spec(datum_support_ranges_m=[[26.0, 30.0]])),
    ),
    "spec_ranges: support overlaps b's holdout only": (
        "spec_ranges",
        lambda: _p(
            side_b=make_side("b", holdout_ranges_m=[[8.0, 26.0], [33.0, 34.0]]),
        ),
    ),
    "distinct_runs: same points": (
        "distinct_runs",
        lambda: _p(side_b=make_side("b", **{"section_source.point_sha256": "pts_a"})),
    ),
    "distinct_runs: same run": (
        "distinct_runs",
        lambda: _p(
            side_b=make_side("b", **{"section_source.run_id": "run_a", "compute.run_id": "run_a"})
        ),
    ),
    "distinct_runs: same surface": (
        "distinct_runs",
        lambda: _p(side_b=make_side("b", **{"section_source.surface_id": "surf_a"})),
    ),
    "distinct_runs: same reference points": (
        "distinct_runs",
        lambda: _p(
            side_a=make_side("a", reference_section_id="ref_a", reference_point_sha256="rp"),
            side_b=make_side("b", reference_section_id="ref_b", reference_point_sha256="rp"),
        ),
    ),
}


@pytest.mark.parametrize("case", list(U_CASES), ids=list(U_CASES))
def test_u_check_raises_contract_error_with_no_judgement(case):
    name, build = U_CASES[case]
    pair = build()
    with pytest.raises(ContractError, match=rf"check {name} \(U\)"):
        pair.judge()


def test_u_checks_stop_at_the_first_failure_in_step_order():
    # step 4 (ids) and step 5 (rotation) both fail: step 4 is reported
    rotated = [
        [0.0, -1.0, 0.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
    pair = _p(side_b=make_side("b", **{"capture_epoch.id": "ep1", "T_tls_from_local": rotated}))
    with pytest.raises(ContractError, match=r"check epoch_ids_distinct \(U\)"):
        pair.judge()
    # step 6 E (witness) does not pre-empt the later U steps 7-9 (§6)
    pair = _p(
        side_b=make_side("b", **{"shared_inputs.centerline_input_sha256": "c2" * 32}),
        grid_b=grid(angle_bins=8),
    )
    with pytest.raises(ContractError, match=r"check grid_identical \(U\)"):
        pair.judge()


def test_distinct_runs_never_equates_two_nulls():
    """§5.4-7: two raw_cloud sections name no run or surface; null is not equal to null."""
    pair = _p(
        side_a=make_side("a", **raw_cloud_overrides("a")),
        side_b=make_side("b", **raw_cloud_overrides("b")),
    )
    j = pair.judge()
    assert j.check("distinct_runs").status == "pass"
    same = _p(
        side_a=make_side("a", **raw_cloud_overrides("a")),
        side_b=make_side(
            "b", **raw_cloud_overrides("b"), **{"section_source.point_sha256": "raw_pts_a"}
        ),
    )
    with pytest.raises(ContractError, match=r"check distinct_runs \(U\)"):
        same.judge()


def test_inputs_that_do_not_belong_to_the_spec_are_refused():
    p = granting_pair()
    with pytest.raises(ContractError, match="do not belong together"):
        p.but(change_ranges=(make_range("R9"),)).judge()
    with pytest.raises(ContractError, match="do not belong together"):
        p.but(change_ranges=(make_range(rng=(10.0, 13.0)),)).judge()
    with pytest.raises(ContractError, match="do not belong together"):
        p.but(stability=None).judge()
    with pytest.raises(ContractError, match="do not belong together"):
        p.but(stations=p.stations[:-1]).judge()
    with pytest.raises(ContractError, match="do not belong together"):
        p.but(datum_check=make_datum([(30.0, 38.0)], gate=FROZEN_PASS)).judge()
    with pytest.raises(ContractError, match="declaration is not the spec's datum_declaration"):
        p.but(datum_check=make_datum(gate=FROZEN_PASS, statement="another datum")).judge()
    with pytest.raises(ContractError, match="do not belong together"):
        p.but(judgement_b=holdout_judgement([(8.0, 30.0)])).judge()
    with pytest.raises(ContractError, match="role 'a' first"):
        p.but(side_a=p.side_b, side_b=p.side_a).judge()


def test_a_nan_station_is_not_the_common_grid_station_list():
    """Hostile review C4 A3: the stations must be the grid's station list within EPS_M, and a NaN
    chainage is within EPS_M of nothing. Written ``max|Δs| > EPS_M`` the precondition passed it
    (``nan > EPS_M`` is False); every other station here is exactly on the grid."""
    p = granting_pair()
    last = p.stations[-1].model_copy(update={"chainage_m": float("nan")})
    with pytest.raises(ContractError, match="stations are not the common grid's station list"):
        p.but(stations=(*p.stations[:-1], last)).judge()


# ============================================================================ E/P/N checks


def _method(**over):
    return lambda: _p(side_b=make_side("b", **{f"compute.{k}": v for k, v in over.items()}))


def _method_both(**over):
    sub = {f"compute.{k}": v for k, v in over.items()}
    return lambda: _p(side_a=make_side("a", **sub), side_b=make_side("b", **sub))


#: A raw digest as minegs writes it (lower-case hex SHA-256), for the calibration spelling cases.
HEX_B = "0712561b" + "c3" * 28

EPN_CASES = {
    # name: (check, status, class, builder, fragment of the reason)
    "witness: different supplied centerline": (
        "axis_input_witness",
        "refused",
        ContractError,
        lambda: _p(side_b=make_side("b", **{"shared_inputs.centerline_input_sha256": "c2" * 32})),
        "axis not common",
    ),
    "witness: extracted axis (no input digest)": (
        "axis_input_witness",
        "refused",
        ContractError,
        lambda: _p(
            side_a=make_side("a", **{"shared_inputs.centerline_input_sha256": None}),
            side_b=make_side("b", **{"shared_inputs.centerline_input_sha256": None}),
        ),
        "axis not common",
    ),
    "chunked: RunRecord.chunk": (
        "chunked",
        "refused",
        NotYetImplementedError,
        lambda: _p(
            side_a=make_side("a", **{"compute.chunk": {"plan_digest": "p", "chunk_id": "c0"}})
        ),
        "chunk of a plan",
    ),
    "chunked: legacy chunk_id only": (
        "chunked",
        "refused",
        NotYetImplementedError,
        lambda: _p(side_b=make_side("b", **{"compute.chunk_id": "chunk_000"})),
        "legacy chunk_id",
    ),
    "capture_order: date missing": (
        "capture_order",
        "undecidable",
        ProtocolViolation,
        lambda: _p(side_b=dated("b", None)),
        "missing",
    ),
    "capture_order: not ISO": (
        "capture_order",
        "undecidable",
        ProtocolViolation,
        lambda: _p(side_a=dated("a", "yesterday")),
        "not an ISO 8601",
    ),
    "capture_order: same day, date-only": (
        "capture_order",
        "undecidable",
        ProtocolViolation,
        lambda: _p(side_b=dated("b", "2026-01-01")),
        "tie",
    ),
    "capture_order: naive vs aware": (
        "capture_order",
        "undecidable",
        ProtocolViolation,
        lambda: _p(
            side_a=dated("a", "2026-01-01T08:00:00"), side_b=dated("b", "2026-03-01T08:00:00+09:00")
        ),
        "naive",
    ),
    "epoch_protocol: b is reconstruction": (
        "epoch_protocol",
        "refused",
        ProtocolViolation,
        lambda: _p(judgement_b=reconstruction_judgement()),
        "geometry_holdout",
    ),
    "slab_containment: boundary slab leaves the holdout": (
        "slab_containment",
        "refused",
        ProtocolViolation,
        # judge()'s range-end containment passes ([10, 14] ⊂ [10, 26]); station 10's slab
        # [9.75, 10.25] reads training chainage (§5.4-2)
        lambda: with_holdout(granting_pair(), [(10.0, 26.0)]),
        "evaluated over training chainage",
    ),
    "section_evidence: re-cut mismatch": (
        "section_evidence",
        "refused",
        ContractError,
        lambda: _p(
            side_a=make_side("a", claim_evidence_refusal="re-cut areas differ from the record")
        ),
        "re-cut areas differ",
    ),
    "coverage_complete: change range gap in A": (
        "coverage_complete",
        "refused",
        ContractError,
        lambda: _p(
            change_ranges=(
                make_range(missing_a=[(12.0, 13.0)], differenced=[(10.0, 12.0), (13.0, 14.0)]),
            )
        ),
        "missing 12-13 m",
    ),
    "coverage_complete: stability gap in B": (
        "coverage_complete",
        "refused",
        ContractError,
        lambda: _p(
            stability=make_stability(list(granting_pair().stations), missing_b=[(21.0, 22.0)])
        ),
        "stability range [20, 24] epoch b",
    ),
    # hostile review C4 B-M40/B-M41: the mirror cases, so a check that reads one epoch's
    # coverage only cannot pass (§1, §5.5, §5.6: both epochs cover every declared range)
    "coverage_complete: change range gap in B": (
        "coverage_complete",
        "refused",
        ContractError,
        lambda: _p(
            change_ranges=(
                make_range(missing_b=[(12.0, 13.0)], differenced=[(10.0, 12.0), (13.0, 14.0)]),
            )
        ),
        "change range 'R1' epoch b missing 12-13 m",
    ),
    "coverage_complete: stability gap in A": (
        "coverage_complete",
        "refused",
        ContractError,
        lambda: _p(
            stability=make_stability(list(granting_pair().stations), missing_a=[(21.0, 22.0)])
        ),
        "stability range [20, 24] epoch a",
    ),
    "stability_declared: none declared": (
        "stability_declared",
        "refused",
        ProtocolViolation,
        lambda: with_spec(granting_pair(), make_spec(stability_ranges_m=[])),
        "no noise floor",
    ),
    "frame_gate: no frozen thresholds": (
        "frame_gate",
        "undecidable",
        ProtocolViolation,
        lambda: _p(
            frame_gate=GateVerdict(frozen=False, passed=False, reasons=[NO_FROZEN_FRAME_THRESHOLDS])
        ),
        NO_FROZEN_FRAME_THRESHOLDS,
    ),
    "frame_gate: frozen gate failed": (
        "frame_gate",
        "refused",
        ProtocolViolation,
        lambda: _p(
            frame_gate=GateVerdict(frozen=True, passed=False, reasons=["max p90 0.2 m > 0.05 m"])
        ),
        "max p90",
    ),
    "frame_gate: empty support beats a frozen pass": (
        "frame_gate",
        "refused",
        ProtocolViolation,
        lambda: with_spec(granting_pair(), make_spec(datum_support_ranges_m=[])),
        "datum_support_ranges_m is empty",
    ),
    "frame_gate: no init points in a beats a frozen pass": (
        "frame_gate",
        "refused",
        ProtocolViolation,
        lambda: _p(datum_check=make_datum(n_a=0, gate=FROZEN_PASS)),
        "epoch a has 0 init points",
    ),
    "significance_gate: not frozen (Phase 7)": (
        "significance_gate",
        "undecidable",
        ProtocolViolation,
        lambda: _p(significance_gate=significance_gate_verdict()),
        "NOT DETERMINED",
    ),
    "significance_gate: frozen gate failed": (
        "significance_gate",
        "refused",
        ProtocolViolation,
        lambda: _p(
            significance_gate=GateVerdict(frozen=True, passed=False, reasons=["test-only fail"])
        ),
        "test-only fail",
    ),
    "calibration_excluded: no thresholds, no list": (
        "calibration_excluded",
        "undecidable",
        ProtocolViolation,
        lambda: _p(calibration=None),
        "no calibration list",
    ),
    "calibration_excluded: raw digest named": (
        "calibration_excluded",
        "refused",
        ProtocolViolation,
        lambda: _p(
            calibration=Calibration(
                change_ids=["pilot"], dataset_hashes=[], raw_asset_sha256=["raw_b_e57"]
            )
        ),
        "calibration pair",
    ),
    "calibration_excluded: rebuilt hash named": (
        "calibration_excluded",
        "refused",
        ProtocolViolation,
        lambda: _p(
            calibration=Calibration(
                change_ids=["pilot"], dataset_hashes=["a" * 64], raw_asset_sha256=["x"]
            )
        ),
        "calibration pair",
    ),
    # hostile review C4 A1: a digest is a value, not a spelling. Upper-case hex (PowerShell's
    # Get-FileHash prints SHA-256 so) or stray whitespace names the same epoch.
    "calibration_excluded: raw digest named in upper case": (
        "calibration_excluded",
        "refused",
        ProtocolViolation,
        lambda: _p(
            side_b=make_side("b", raw_asset_sha256=[HEX_B, "raw_b_scan"]),
            calibration=Calibration(
                change_ids=["pilot"], dataset_hashes=[], raw_asset_sha256=[HEX_B.upper()]
            ),
        ),
        "calibration pair",
    ),
    "calibration_excluded: raw digest named with surrounding whitespace": (
        "calibration_excluded",
        "refused",
        ProtocolViolation,
        lambda: _p(
            side_b=make_side("b", raw_asset_sha256=[HEX_B, "raw_b_scan"]),
            calibration=Calibration(
                change_ids=["pilot"], dataset_hashes=[], raw_asset_sha256=[f" {HEX_B}\n"]
            ),
        ),
        "calibration pair",
    ),
    "calibration_excluded: rebuilt hash named in upper case": (
        "calibration_excluded",
        "refused",
        ProtocolViolation,
        lambda: _p(
            calibration=Calibration(
                change_ids=["pilot"], dataset_hashes=["A" * 64], raw_asset_sha256=["x"]
            )
        ),
        "calibration pair",
    ),
    "method_identity: git commit differs": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method(git_commit="f" * 40),
        "code differs",
    ),
    "method_identity: dirty code": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method_both(git_commit=CODE + "-dirty"),
        "which code ran cannot be shown",
    ),
    "method_identity: unknown code": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method_both(git_commit="unknown"),
        "'unknown'",
    ),
    "method_identity: no image digest": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method_both(docker_digest=None, image=None),
        "no image digest",
    ),
    "method_identity: digest differs": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method(docker_digest="sha256:" + "2" * 64),
        "docker_digest differs",
    ),
    "method_identity: profile differs": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method(profile={"name": "full", "max_steps": 1000}),
        "profile differs",
    ),
    "method_identity: backend differs": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method(backend={"name": "gsplat", "version": "1.4.0"}),
        "backend differs",
    ),
    "method_identity: trainer config differs": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method(expected_trainer_config_sha256="9" * 64),
        "expected_trainer_config differs",
    ),
    "method_identity: step budget differs": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method(max_steps=2000),
        "max_steps differs",
    ),
    "method_identity: runner local vs runpod": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method(runner="runpod"),
        "runner differs",
    ),
    "method_identity: depth supervision on one side": (
        "method_identity",
        "refused",
        ProtocolViolation,
        _method(depth_supervision_used=True),
        "depth supervision used on one epoch only",
    ),
    "real_execution: no real GPU on a": (
        "real_execution",
        "refused",
        ProtocolViolation,
        lambda: _p(side_a=make_side("a", **{"execution.real_gpu_training": False})),
        "epoch a real_gpu_training",
    ),
    "real_execution: renderer replaced on b": (
        "real_execution",
        "refused",
        ProtocolViolation,
        lambda: _p(side_b=make_side("b", **{"execution.real_renderer_execution": False})),
        "epoch b real_renderer_execution",
    ),
}


@pytest.mark.parametrize("case", list(EPN_CASES), ids=list(EPN_CASES))
def test_epn_check_refuses_alone_and_maps_to_its_class(case):
    name, status, exc, build, fragment = EPN_CASES[case]
    j = build().judge()
    # 1. the target check and nothing else moved off the baseline
    assert_only(j, {name: status})
    assert fragment in j.check(name).reason
    assert j.claims == [Claim.GEOMETRY_DIAGNOSTIC] and j.protocols == []
    # 2. then the class
    with pytest.raises(exc) as e:
        enforce_outcome(j, diagnostic=False)
    if exc is NotYetImplementedError:
        assert str(e.value) == NYI_MESSAGE  # fixed §5.7 wording; refusals live in the record
    else:
        assert f"check {name} (" in str(e.value)
        assert all(line in str(e.value) for line in j.refusals)
    # 3. --diagnostic writes a record for every E/P/N refusal
    enforce_outcome(j, diagnostic=True)


def test_section_evidence_reads_an_empty_refusal_as_a_refusal():
    """Hostile review C4 A4: step 14 reads ``claim_evidence_refusal is not None``, as the EpochSide
    validator does. A run-less side (compute null) with an empty refusal string is still refused
    at section_evidence (E), so §6 "run 이 없는 epoch" keeps its exit 2 instead of falling
    through to the first P check."""
    raw_a = make_side("a", **{**raw_cloud_overrides("a"), "claim_evidence_refusal": ""})
    raw_b = make_side("b", **{**raw_cloud_overrides("b"), "claim_evidence_refusal": ""})
    j = product_pair().but(side_a=raw_a, side_b=raw_b).judge()
    assert j.check("section_evidence").status == "refused"
    assert j.check("section_evidence").evidence == {"refused_roles": ["a", "b"]}
    with pytest.raises(ContractError, match=r"check section_evidence \(E\)"):
        enforce_outcome(j, diagnostic=False)


def test_capture_order_same_day_different_times_passes():
    j = _p(
        side_a=dated("a", "2026-01-01T08:00:00+09:00"),
        side_b=dated("b", "2026-01-01T14:00:00+09:00"),
    ).judge()
    assert_only(j, {})


def test_touching_holdout_ranges_merge_for_slab_containment():
    """§5.4-2: the union of two touching holdout ranges has no gap, so a slab across the seam is inside one interval."""
    j = with_holdout(granting_pair(), [(8.0, 12.0), (12.0, 26.0)]).judge()
    assert j.check("slab_containment").status == "pass"
    gap = with_holdout(granting_pair(), [(8.0, 11.9), (12.1, 26.0)]).judge()
    assert gap.check("slab_containment").status == "refused"


def test_epoch_protocol_also_needs_volume_accuracy():
    from minegs.eval.protocol import Judgement

    no_volume = Judgement(
        protocols=[Protocol.GEOMETRY_HOLDOUT],
        claims=[Claim.GEOMETRY_DIAGNOSTIC, Claim.GEOMETRY_ACCURACY],
        holdout_ranges_m=[(8.0, 26.0)],
    )
    j = _p(judgement_a=no_volume).judge()
    assert_only(j, {"epoch_protocol": "refused"})
    assert j.check("epoch_protocol").evidence["lacking"] == {"a": ["volume_accuracy"]}


# ============================================================================ run-less epochs (§6)


def test_run_less_epoch_refusals_do_not_decide_the_class():
    """§6 "run 이 없는 epoch": chunked/method_identity/real_execution are refused (P) for the
    raw_cloud epoch but the exception is section_evidence's (E), although chunked comes first."""
    pair = _p(side_b=make_side("b", **raw_cloud_overrides("b")))
    j = pair.judge()
    assert_only(
        j,
        {
            "chunked": "refused",
            "section_evidence": "refused",
            "method_identity": "refused",
            "real_execution": "refused",
        },
    )
    for name in ("chunked", "method_identity", "real_execution"):
        assert j.check(name).evidence["compute_null_roles"] == ["b"]
    with pytest.raises(ContractError, match=r"check section_evidence \(E\)") as e:
        enforce_outcome(j, diagnostic=False)
    assert "chunked (refused)" in str(e.value)  # still listed, just not deciding
    enforce_outcome(j, diagnostic=True)
    ex = derive_execution(pair.side_a, pair.side_b)
    assert (
        ex.real_execution,
        ex.method_identity_equal,
        ex.method_differences,
        ex.runner_equal,
    ) == (
        False,
        None,
        [],
        None,
    )


def test_run_less_pair_with_an_earlier_refusal_takes_that_class():
    """'14 단계 앞에 다른 거부가 없으면 ContractError': capture_order (step 11, P) is earlier."""
    j = _p(side_a=dated("a", None), side_b=make_side("b", **raw_cloud_overrides("b"))).judge()
    with pytest.raises(ProtocolViolation, match=r"check capture_order \(P\)"):
        enforce_outcome(j, diagnostic=False)


def test_chunk_on_the_reached_run_is_still_n_when_the_other_epoch_is_run_less():
    j = _p(
        side_a=make_side("a", **{"compute.chunk_id": "chunk_001"}),
        side_b=make_side("b", **raw_cloud_overrides("b")),
    ).judge()
    assert j.check("chunked").evidence == {"chunk_bound_roles": ["a"], "compute_null_roles": ["b"]}
    with pytest.raises(NotYetImplementedError) as e:
        enforce_outcome(j, diagnostic=False)
    assert str(e.value) == NYI_MESSAGE


def test_surface_without_run_is_run_less_too():
    side = make_side(
        "b",
        compute=None,
        claim_evidence_refusal="surface artifact not on disk; the claim is not taken on the record's word",
        execution={
            "real_gpu_training": False,
            "real_renderer_execution": False,
            "e2e_report_sha256": None,
        },
    )
    assert side.section_source.kind == "surface"
    j = _p(side_b=side).judge()
    with pytest.raises(ContractError, match=r"check section_evidence \(E\)"):
        enforce_outcome(j, diagnostic=False)


# ============================================================================ order of classes


@pytest.mark.parametrize(
    "build, exc, first",
    [
        (
            lambda: _p(
                judgement_b=reconstruction_judgement(),
                side_a=make_side("a", claim_evidence_refusal="x"),
            ),
            ProtocolViolation,
            "epoch_protocol",
        ),
        (
            lambda: _p(
                side_a=make_side("a", claim_evidence_refusal="x"),
                frame_gate=significance_gate_verdict(),
            ),
            ContractError,
            "section_evidence",
        ),
        (
            lambda: _p(
                side_a=make_side(
                    "a", **{"compute.chunk_id": "c", "shared_inputs.centerline_input_sha256": None}
                )
            ),
            ContractError,
            "axis_input_witness",
        ),
    ],
    ids=["P12-before-E14", "E14-before-P17", "E6-before-N10"],
)
def test_first_refused_check_in_step_order_decides(build, exc, first):
    j = build().judge()
    with pytest.raises(exc, match=rf"check {first} \("):
        enforce_outcome(j, diagnostic=False)


def test_n10_before_p11():
    j = _p(side_a=make_side("a", **{"compute.chunk_id": "c"}), side_b=dated("b", None)).judge()
    with pytest.raises(NotYetImplementedError):
        enforce_outcome(j, diagnostic=False)


# ============================================================================ coverage / diagnostic (§5.5)


def test_diagnostic_writes_no_record_without_any_differenced_segment():
    p = _p(change_ranges=(make_range(missing_a=[(10.0, 14.0)], differenced=[]),))
    j = p.judge()
    assert_only(j, {"coverage_complete": "refused"})
    assert j.check("coverage_complete").evidence["any_change_range_differenced"] is False
    for diagnostic in (False, True):
        with pytest.raises(ContractError, match=r"check coverage_complete \(E\)"):
            enforce_outcome(j, diagnostic=diagnostic)


def test_diagnostic_record_keeps_null_delta_for_a_range_with_no_span():
    """Two change ranges, one differenced: --diagnostic writes a record (§5.5), not the plain run.

    What is shown is the write decision and that the re-derivation accepts a record whose
    second range carries a null ΔV beside a differenced one. That a range with no differenced
    span gets ΔV null rather than 0.0 is the C2 Δ kernel's to show; here R2 is built null.
    """
    spec = make_spec(
        change_ranges=[
            {
                "range_id": "R1",
                "range_m": [10.0, 14.0],
                "intent": "excavation",
                "expected_direction": "increase",
            },
            {
                "range_id": "R2",
                "range_m": [16.0, 18.0],
                "intent": "convergence",
                "expected_direction": "decrease",
            },
        ]
    )
    p = with_spec(granting_pair(), spec)
    r2 = make_range(
        "R2",
        (16.0, 18.0),
        missing_a=[(16.0, 18.0)],
        differenced=[],
        intent="convergence",
        direction="decrease",
    )
    p = p.but(change_ranges=(p.change_ranges[0], r2))
    j = p.judge()
    assert_only(j, {"coverage_complete": "refused"})
    with pytest.raises(ContractError, match="coverage_complete"):
        enforce_outcome(j, diagnostic=False)
    enforce_outcome(j, diagnostic=True)
    rec = make_record(p)  # the product-path assembly, through enforce_outcome(diagnostic=True)
    assert rec.change_ranges[1].delta_volume_m3 is None
    rederive(rec)  # a null ΔV beside a differenced range re-derives (§5.5)


# ============================================================================ frame gate verdict (§4.2, §5.2)


@pytest.mark.parametrize("worse", ["b_to_a", "a_to_b"])
@pytest.mark.parametrize("stat", ["p90", "rmse"])
def test_frame_gate_takes_the_worse_of_the_two_directions(stat, worse):
    """§4.2 판정식: max(b_to_a, a_to_b) of p90 and of rmse against its limit. Hostile review C4
    B-M22: one direction within the limit (p90 0.009 m, rmse 0.006 m) and the other over it
    (0.02 m) is refused, whichever direction is the worse one; a ``min`` would pass it."""
    limits = FrameGateThresholds(
        datum_max_p90_m=0.01, datum_max_rmse_m=0.01, datum_min_points_per_epoch=100
    )
    good = {"p90": 0.009, "rmse": 0.006}
    dirs = {"b_to_a": nn(480, **good), "a_to_b": nn(500, **good)}
    dirs[worse] = nn(dirs[worse].n, **{**good, stat: 0.02})
    v = frame_gate_verdict(
        support_ranges_m=[SUPPORT],
        n_support_points_a=500,
        n_support_points_b=480,
        **dirs,
        thresholds=limits,
    )
    assert v.frozen and not v.passed
    assert v.reasons == [f"max {stat} 0.02 m > datum_max_{stat}_m 0.01 m"]


def test_frame_gate_verdict_formula_and_priority():
    dc = make_datum()
    kw = {
        "support_ranges_m": dc.support_ranges_m,
        "n_support_points_a": dc.n_support_points_a,
        "n_support_points_b": dc.n_support_points_b,
        "b_to_a": dc.b_to_a,
        "a_to_b": dc.a_to_b,
    }
    ok = FrameGateThresholds(
        datum_max_p90_m=0.05, datum_max_rmse_m=0.05, datum_min_points_per_epoch=100
    )
    assert frame_gate_verdict(**kw, thresholds=None) == GateVerdict(
        frozen=False, passed=False, reasons=[NO_FROZEN_FRAME_THRESHOLDS]
    )
    assert frame_gate_verdict(**kw, thresholds=ok) == GateVerdict(
        frozen=True, passed=True, reasons=[]
    )
    # each limit on its own; the stats are p90 0.009 m, rmse 0.006 m, n 500/480
    v = frame_gate_verdict(
        **kw,
        thresholds=FrameGateThresholds(
            datum_max_p90_m=0.008, datum_max_rmse_m=0.05, datum_min_points_per_epoch=100
        ),
    )
    assert not v.passed and "datum_max_p90_m" in v.reasons[0]
    v = frame_gate_verdict(
        **kw,
        thresholds=FrameGateThresholds(
            datum_max_p90_m=0.05, datum_max_rmse_m=0.005, datum_min_points_per_epoch=100
        ),
    )
    assert not v.passed and "datum_max_rmse_m" in v.reasons[0]
    v = frame_gate_verdict(
        **kw,
        thresholds=FrameGateThresholds(
            datum_max_p90_m=0.05, datum_max_rmse_m=0.05, datum_min_points_per_epoch=481
        ),
    )
    assert not v.passed and v.reasons == ["min support points 480 < datum_min_points_per_epoch 481"]
    # boundary: equal to the limit passes (≤ / ≥)
    v = frame_gate_verdict(
        **kw,
        thresholds=FrameGateThresholds(
            datum_max_p90_m=0.009, datum_max_rmse_m=0.006, datum_min_points_per_epoch=480
        ),
    )
    assert v.passed
    # empty support / zero points refuse even with values that would pass
    empty = make_datum([])
    v = frame_gate_verdict(
        support_ranges_m=[],
        n_support_points_a=0,
        n_support_points_b=0,
        b_to_a=empty.b_to_a,
        a_to_b=empty.a_to_b,
        thresholds=ok,
    )
    assert v.frozen and not v.passed and "empty" in v.reasons[0]
    zero = make_datum(n_b=0)
    v = frame_gate_verdict(
        support_ranges_m=zero.support_ranges_m,
        n_support_points_a=zero.n_support_points_a,
        n_support_points_b=0,
        b_to_a=zero.b_to_a,
        a_to_b=zero.a_to_b,
        thresholds=ok,
    )
    assert v.frozen and not v.passed and "epoch b has 0 init points" in v.reasons[0]


# ============================================================================ re-derivation
# The conclusions stage of check_change_record (rederive_record over the record's own inputs,
# see rederive). check_change_record itself, which re-opens the artifacts first, is tested on
# materialized epochs in tests/test_change_pair_record.py (§9 record).


def _record(thresholds=None):
    return make_record(product_pair(), thresholds)


def test_rederivation_accepts_the_product_record():
    for t in (None, make_thresholds()):
        rec = _record(t)
        rederive(rec)
        rederive(ChangePairRecord.model_validate_json(rec.model_dump_json()))


def test_rederivation_accepts_a_diagnostic_run_less_record():
    rec = make_record(product_pair().but(side_b=make_side("b", **raw_cloud_overrides("b"))))
    assert rec.execution.real_execution is False and rec.execution.method_identity_equal is None
    rederive(rec)


def _tampered(rec, edit):
    d = rec.model_dump(mode="json")
    edit(d)
    return ChangePairRecord.model_validate(d)


def test_rederivation_refuses_a_forged_significance_gate():
    """§9 제품 경로 회귀: a record whose significance gate was edited.

    Edited to frozen+passed it no longer loads (PO review of PR #21: a frozen significance gate
    needs a rule and Phase 7 has none). An edit the model cannot see — the gate's reasons — is
    refused by the re-derivation, which re-derives the whole block."""
    rec = _record(make_thresholds())
    assert rec.significance.gate.frozen is False
    assert rec.judgement.check("significance_gate").status == "undecidable"

    def frozen_pass(d):
        d["significance"]["gate"] = {"frozen": True, "passed": True, "reasons": []}

    with pytest.raises(ValidationError, match="frozen significance gate needs the rule"):
        _tampered(rec, frozen_pass)

    def reasons(d):
        d["significance"]["gate"]["reasons"] = ["edited"]

    forged = _tampered(rec, reasons)  # still a valid record: its claim is geometry_diagnostic
    with pytest.raises(ContractError, match="stored significance does not follow"):
        rederive(forged)


def test_rederivation_refuses_a_forged_frame_gate():
    rec = _record(make_thresholds())

    def edit(d):
        d["datum_check"]["gate"] = {"frozen": True, "passed": False, "reasons": ["edited"]}

    with pytest.raises(ContractError, match=r"stored datum_check\.gate"):
        rederive(_tampered(rec, edit))


@pytest.mark.parametrize(
    "build",
    [
        lambda: with_spec(product_pair(), make_spec(datum_support_ranges_m=[])),
        lambda: product_pair().but(datum_check=make_datum(n_a=0)),
        lambda: product_pair().but(datum_check=make_datum(n_b=0)),
    ],
    ids=["empty support", "no init points in a", "no init points in b"],
)
def test_frame_gate_structural_refusal_comes_before_undecidable_without_thresholds(build):
    """§4.3 GateVerdict, §5.2, §7 frame_gate row, §9 frame: with no thresholds — the case every
    Phase 7 product record is in — an empty support or an epoch with 0 support points makes
    ``frame_gate`` refused, never undecidable, in ``judge_change`` and in the re-derivation.
    """
    p = build()
    p = p.but(frame_gate=frame_gate_of(p.datum_check, None))  # the product-path verdict
    assert p.frame_gate.frozen is False
    assert p.judge().check("frame_gate").status == "refused"
    rec = make_record(p)
    assert rec.datum_check.gate.frozen is False
    assert rec.judgement.check("frame_gate").status == "refused"
    rederive(rec)

    def undecidable(d):
        for c in d["judgement"]["checks"]:
            if c["name"] == "frame_gate":
                c["status"] = "undecidable"
                c["reason"] = NO_FROZEN_FRAME_THRESHOLDS
        d["judgement"]["refusals"] = [
            f"{c['name']} ({c['status']}): {c['reason']}"
            for c in d["judgement"]["checks"]
            if c["status"] != "pass"
        ]

    with pytest.raises(ContractError, match="stored judgement does not follow"):
        rederive(_tampered(rec, undecidable))


def test_rederivation_refuses_a_record_the_evaluator_would_not_write(monkeypatch):
    """§5.5, §7 ``coverage_complete`` (no differenced segment in any change range: no record,
    even under --diagnostic) and §4.3/§7 last row: ``rederive_record`` re-derives the §6
    outcome too, so a record that a library caller assembled while skipping
    ``enforce_outcome`` is refused although every stored block is self-consistent.
    """
    p = product_pair()
    p = p.but(
        stations=tuple(make_stations(p.spec, invalid_a=tuple(float(s) for s in range(10, 15)))),
        change_ranges=(make_range(missing_a=[(10.0, 14.0)], differenced=[]),),
    )
    with pytest.raises(ContractError, match=r"check coverage_complete \(E\)"):
        make_record(p)  # the product path writes no record for this pair
    # The bypass: assemble the same record with the §6 outcome step skipped.
    monkeypatch.setattr(change_pair_scene, "enforce_outcome", lambda *a, **k: None)
    forged = make_record(p)
    assert forged.claim == "geometry_diagnostic"
    assert [r.delta_volume_m3 for r in forged.change_ranges] == [None]
    for rec in (forged, ChangePairRecord.model_validate_json(forged.model_dump_json())):
        with pytest.raises(ContractError, match="could not have been written"):
            rederive(rec)


def test_rederivation_refuses_thresholds_edited_to_change_the_verdict():
    """§4.3, §9 record, at the re-derivation stage; ``check_change_record`` itself on a written
    record is ``test_thresholds_edited_to_change_the_frame_verdict_are_refused``
    (``tests/test_change_pair_record.py``)."""
    rec = _record(make_thresholds())

    def tighter(d):
        d["thresholds"]["frame_gate"]["datum_max_p90_m"] = 0.001  # below the stored p90 0.009 m

    with pytest.raises(ContractError, match=r"datum_check\.gate"):
        rederive(_tampered(rec, tighter))

    def unchanged_verdict(d):
        d["thresholds"]["frame_gate"]["datum_max_p90_m"] = 0.04  # still above 0.009 m

    # §4.3 limit, stated by the contract: an edit that changes no re-derived verdict is not caught.
    rederive(_tampered(rec, unchanged_verdict))


def test_rederivation_refuses_edited_checks_and_blocks():
    rec = _record()

    def order_undecidable(d):
        for c in d["judgement"]["checks"]:
            if c["name"] == "capture_order":
                c["status"] = "undecidable"
        lines = []
        for c in d["judgement"]["checks"]:
            if c["status"] != "pass":
                lines.append(f"{c['name']} ({c['status']}): {c['reason']}")
        d["judgement"]["refusals"] = lines
        d["order_basis"] = "caller"

    with pytest.raises(ContractError, match="stored judgement"):
        rederive(_tampered(rec, order_undecidable))

    def per_epoch(d):
        d["judgement"]["per_epoch"]["b"] = reconstruction_judgement().model_dump(mode="json")

    with pytest.raises(ContractError, match="stored judgement"):
        rederive(_tampered(rec, per_epoch))

    def execution(d):
        d["execution"]["method_differences"] = ["nothing to see"]

    with pytest.raises(ContractError, match="stored execution"):
        rederive(_tampered(rec, execution))

    def axis(d):
        d["axis"]["centerline_input_sha256"] = None

    with pytest.raises(ContractError, match="stored axis"):
        rederive(_tampered(rec, axis))

    def evidence(d):
        d["epoch_b"]["claim_evidence_refusal"] = "edited in"

    with pytest.raises(ContractError, match="stored judgement"):
        rederive(_tampered(rec, evidence))


def test_rederivation_refuses_evidence_that_fails_a_u_check():
    rec = _record()

    def same_epoch(d):
        d["epoch_b"]["capture_epoch"]["id"] = "ep1"

    with pytest.raises(ContractError, match=r"does not pass judge_change.*epoch_ids_distinct"):
        rederive(_tampered(rec, same_epoch))

    def grid(d):
        d["grid"]["station_count"] = 40

    with pytest.raises(ContractError, match="is not its stations' grid"):
        rederive(_tampered(rec, grid))


def test_edited_claim_or_maturity_does_not_even_load():
    d = _record().model_dump(mode="json")
    with pytest.raises(ValidationError, match="claim"):
        ChangePairRecord.model_validate(d | {"claim": "change_volume"})
    with pytest.raises(ValidationError, match="maturity"):
        ChangePairRecord.model_validate(d | {"maturity": "an edited maturity line"})
