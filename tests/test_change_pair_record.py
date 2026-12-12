"""Phase 7 C2: the library pipeline and ``check_change_record`` on materialized epochs.

docs/PHASE7_CONTRACT.md §4.3 (the record and its re-check), §6 (steps 2-21, the class table, "run
이 없는 epoch"), §7, §9 (측정·누수·계산·record), §12.1 C2 완료 조건: ``evaluate_change_pair`` →
``check_change_record`` as a library, and a record copy with one measurement edited, one with a
verdict edited and one with a stale hash each refused.

The epochs are real (``tests/change_pair_epochs.py``): two synthetic staging trees with different
seeds, materialized by the builder with the explicit Matterport-like ``R_e57cam_from_cam`` and one
shared supplied ``TLS_GLOBAL`` axis file, and for the surface base an e2e chain (stand-in trainer,
z-buffering ``TunnelDepthRenderer``). Both trees share the generator's SOURCE frame and both builds
declare it ``TLS_GLOBAL``: a synthetic-only assumption (§10), not frame evidence; the spec's datum
declaration says so and the record's notes carry it.

Assertion order (§9 판정 단언 규칙, instruction §5.1). For an E or P target the ``--diagnostic``
record comes first: the target check has the expected status and every other check keeps the
base fixture's status; the exception class of the non-diagnostic run is asserted after that.
Two bases:

* the surface base (G1c-shaped): steps 6 and 10-15 pass, so a P target's non-diagnostic run is a
  ``ProtocolViolation`` (the frame and significance gates are undecidable and ``real_execution``
  is refused there too, so exit 3 alone names nothing);
* the raw_cloud base: step 14 ``section_evidence`` is always refused (§5.4-6), so the
  non-diagnostic run of a target after step 14 is a ``ContractError`` and the target is seen in
  the record only; a P target before step 14 (12, 13) still decides the class itself.

No ΔV here is recovery evidence (the trainer and renderer are stand-ins). Tampering is the kind §9
itself describes — a stored record value edited, ``run.json``, ``surface.json`` or a report
rewritten, a surface or run directory deleted, a dataset rebuilt — always on a copy or a chain made
for the test.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from minegs.core.errors import ContractError, NotYetImplementedError, ProtocolViolation
from minegs.core.provenance import sha256_file
from minegs.e2e.models import Phase2Report
from minegs.eval.change import pair as pair_mod
from minegs.eval.change.pair import (
    PAIR_CHECK_ORDER,
    ChangePairRecord,
    check_change_record,
    frame_gate_of,
    recorded_judge_inputs,
    rederive_record,
    stability_summary,
)
from minegs.eval.change.pair_eval import evaluate_change_pair
from minegs.eval.protocol import Claim, Protocol
from minegs.eval.sections.models import SectionRecord
from minegs.eval.volume.coverage import segmented_integral
from pydantic import ValidationError

import change_pair_epochs as ep

NYI_MESSAGE = (
    "chunked change epochs is scheduled for Phase TBD; excluded from Phase 7 "
    "(docs/PHASE7_CONTRACT.md §13 #9) (docs/ROADMAP.md §3)."
)
#: Where the holed and face-advanced clouds lose their wall. Station 26's slab is
#: [25.75, 26.25] m (t = 0.5 m); the dropped range is wider so no point is left in it.
HOLE_M = (25.6, 26.4)


# ============================================================================ helpers


def evaluate(tmp_path: Path, a: dict, b: dict, *, diagnostic: bool = True, **kw):
    """Write the spec (paths relative to it, §4.1) and run the library pipeline."""
    path = ep.write_spec(tmp_path / "spec" / "pair.json", ep.spec_dict(a, b, **kw))
    return evaluate_change_pair(path, diagnostic=diagnostic)


def change_range(
    range_id: str, lo: float, hi: float, intent: str = "unknown", direction: str = "unknown"
) -> dict:
    return {
        "range_id": range_id,
        "range_m": [lo, hi],
        "intent": intent,
        "expected_direction": direction,
    }


def statuses(rec: ChangePairRecord) -> dict[str, str]:
    return {c.name: c.status for c in rec.judgement.checks}


def assert_target(rec: ChangePairRecord, base: ChangePairRecord, **target: str) -> None:
    """The target checks have the given status; every other check has the base's status."""
    want = {**statuses(base), **target}
    assert statuses(rec) == want


def round_trip(rec: ChangePairRecord, path: Path) -> ChangePairRecord:
    """Write the record as the CLI will (JSON) and read it back."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(rec.model_dump_json(indent=2), encoding="utf-8")
    return ChangePairRecord.model_validate_json(path.read_text(encoding="utf-8"))


def tampered(rec: ChangePairRecord, edit) -> ChangePairRecord:
    d = rec.model_dump(mode="json")
    edit(d)
    return ChangePairRecord.model_validate(d)


def surface(epoch: ep.EpochBuild, **over) -> dict:
    return ep.epoch_input(epoch, "surface", **over)


def raw(epoch: ep.EpochBuild, **over) -> dict:
    return ep.epoch_input(epoch, "raw", **over)


def chain_input(epoch: ep.EpochBuild, chain: ep.SurfaceChain) -> dict:
    """*epoch*'s dataset with a fresh chain's surface sections; the cached e2e report names the
    cached run, not this one, so none is named."""
    return ep.epoch_input(epoch, "surface", e2e_report=False, sections=str(chain.sections))


# ============================================================================ fixtures


@pytest.fixture(scope="module")
def pair(tmp_path_factory) -> ep.EpochPair:
    return ep.epoch_pair(tmp_path_factory)


@pytest.fixture(scope="module")
def surface_base(pair, tmp_path_factory) -> ChangePairRecord:
    """The surface base's diagnostic record (reference sections named, so diagnostics exist)."""
    root = tmp_path_factory.mktemp("rec_surface_base")
    return evaluate(
        root, surface(pair.a, reference=True), surface(pair.b, reference=True), diagnostic=True
    )


@pytest.fixture(scope="module")
def raw_base(pair, tmp_path_factory) -> ChangePairRecord:
    return evaluate(tmp_path_factory.mktemp("rec_raw_base"), raw(pair.a), raw(pair.b))


@pytest.fixture(scope="module")
def written(pair, tmp_path_factory) -> Path:
    """One written record of the surface pair with test-only frame thresholds (§9 record)."""
    root = tmp_path_factory.mktemp("rec_written")
    thresholds = ep.write_thresholds(root / "thresholds" / "test_only.json")
    rec = evaluate(root, surface(pair.a), surface(pair.b), thresholds=str(thresholds))
    out = root / "out" / "change_pair.json"
    round_trip(rec, out)
    return out


def load_written(path: Path) -> ChangePairRecord:
    return ChangePairRecord.model_validate_json(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def holed_a(pair, tmp_path_factory) -> ep.SurfaceChain:
    """Epoch A's dataset with a fresh run whose rendered cloud has no wall in ``HOLE_M``."""
    root = tmp_path_factory.mktemp("rec_holed_a")
    _, xyz = ep.masked_tls_cloud(pair.a, root / "holed.ply", [HOLE_M])
    return ep.fresh_surface_chain(pair.a, root / "chain", "run_holed_a", tls_xyz=xyz)


# ============================================================================ the pipeline


def test_the_raw_cloud_pair_writes_a_diagnostic_record_and_refuses_at_section_evidence(
    pair, raw_base, tmp_path
):
    """§5.4-6, §6 "run 이 없는 epoch", §9 측정 first item: a raw_cloud pair reaches no run."""
    rec = raw_base
    st = statuses(rec)
    assert st["section_evidence"] == "refused"
    for name in ("chunked", "method_identity", "real_execution"):
        check = rec.judgement.check(name)
        assert check.status == "refused"
        assert check.evidence["compute_null_roles"] == ["a", "b"]
    assert st["coverage_complete"] == "pass" and st["slab_containment"] == "pass"
    assert rec.claim == "geometry_diagnostic"
    assert rec.epoch_a.compute is None and rec.epoch_b.compute is None
    assert rec.execution.real_execution is False
    assert rec.execution.method_identity_equal is None and rec.execution.runner_equal is None
    for side in (rec.epoch_a, rec.epoch_b):
        assert side.execution.e2e_report_sha256 is None
        assert "raw_cloud" in side.claim_evidence_refusal
    assert sum("reaches no run" in n for n in rec.notes) == 2
    # provenance parents: no run or surface named by a raw_cloud section
    assert rec.provenance.parent_ids == [
        rec.epoch_a.dataset_id,
        rec.epoch_a.section_id,
        rec.epoch_b.dataset_id,
        rec.epoch_b.section_id,
    ]
    check_change_record(round_trip(rec, tmp_path / "rec.json"))
    with pytest.raises(ContractError, match=r"refused at check section_evidence \(E\)") as e:
        evaluate(tmp_path, raw(pair.a), raw(pair.b), diagnostic=False)
    for name in ("chunked", "method_identity", "real_execution", "frame_gate"):
        assert f"{name} (" in str(e.value)  # every refusal is listed (§6)


def test_the_surface_pair_passes_steps_6_and_10_to_15_and_is_a_protocol_violation(
    pair, surface_base, tmp_path
):
    """§9 기준 fixture: steps 6 and 10-15 pass in the diagnostic record; non-diagnostic is
    exit 3 with frame_gate and significance_gate undecidable and real_execution refused (§10 G1c).
    """
    rec = surface_base
    st = statuses(rec)
    step_6_and_10_15 = (
        "axis_common",
        "axis_input_witness",
        "chunked",
        "capture_order",
        "epoch_protocol",
        "slab_containment",
        "section_evidence",
        "coverage_complete",
    )
    assert {n: st[n] for n in step_6_and_10_15} == dict.fromkeys(step_6_and_10_15, "pass")
    assert st["frame_gate"] == "undecidable" and st["significance_gate"] == "undecidable"
    assert st["real_execution"] == "refused"
    assert rec.claim == "geometry_diagnostic"
    with pytest.raises(ProtocolViolation, match=r"refused at check frame_gate \(P\)") as e:
        evaluate(
            tmp_path,
            surface(pair.a, reference=True),
            surface(pair.b, reference=True),
            diagnostic=False,
        )
    for line in ("frame_gate (undecidable)", "significance_gate (undecidable)", "real_execution"):
        assert line in str(e.value)


def test_the_surface_record_carries_every_section_4_3_field(pair, surface_base, tmp_path):
    """§4.3 field by field, each from what it is derived from."""
    rec = surface_base
    assert rec.change_id.startswith("change_")
    # the spec is stored with its paths resolved (§4.1), the digest is of the file's bytes
    assert rec.spec.epoch_a.dataset_dir == str(pair.a.dataset_dir.resolve())
    assert Path(rec.spec.epoch_b.sections).is_absolute()
    assert rec.thresholds is None and rec.thresholds_sha256 is None
    assert rec.order_basis == "capture_time"
    assert rec.sign_convention == "delta = epoch_b - epoch_a; positive = epoch_b encloses more"
    assert rec.axis.centerline_input_sha256 == sha256_file(pair.centerline_file)
    assert rec.axis.reference_axis_sha256 == sha256_file(pair.a.dataset_dir / "centerline.csv")
    # grid (§5.3): the common grid and the validity rule the sections were cut under
    assert (rec.grid.interval_m, rec.grid.thickness_m, rec.grid.angle_bins) == (1.0, 0.5, 72)
    assert rec.grid.station_count == len(rec.stations) == 61
    assert (rec.grid.first_station_m, rec.grid.last_station_m) == (0.0, 60.0)
    rule = rec.grid.validity_rule
    assert (rule.min_points, rule.max_missing_bins) == (20, 72 // 10)
    assert rule.code_commit == rec.provenance.git_commit
    # stations: one role each, ΔA = B - A where both are valid
    roles = {s.chainage_m: (s.role, s.range_id) for s in rec.stations}
    assert roles[24.0] == roles[28.0] == ("change", "patch")
    assert roles[32.0] == roles[36.0] == ("stability", None) and roles[29.0] == ("other", None)
    # the change range: integrated with the one gap rule, against the declared range
    (r,) = rec.change_ranges
    assert r.differenced_intervals_m == [(24.0, 28.0)] and r.missing_intervals_m == []
    assert r.coverage_a.complete and r.coverage_b.complete
    s = np.array([x.chainage_m for x in rec.stations if x.range_id == "patch"])
    d = np.array([x.delta_area_m2 for x in rec.stations if x.range_id == "patch"])
    assert r.delta_volume_m3 == segmented_integral(s, d, max_step=1.0)[0]
    assert r.significance_verdict is None
    # stability: the raw ΔA of the stability stations and its summary
    stab = rec.stability
    raw_da = [x.delta_area_m2 for x in rec.stations if x.role == "stability"]
    assert stab.delta_area_m2 == raw_da and stab.n_stations == 5
    assert (stab.n_stations, stab.mean_m2, stab.std_m2, stab.max_abs_m2) == stability_summary(
        raw_da
    )
    # datum check: measured, its gate the product path's frame verdict (no thresholds)
    dc = rec.datum_check
    assert dc.n_support_points_a > 0 and dc.n_support_points_b > 0
    assert dc.gate == frame_gate_of(dc, None) and dc.gate.frozen is False
    assert dc.sampling.a.init_points_sha256 == sha256_file(pair.a.dataset_dir / "init_points.ply")
    assert dc.t_localA_from_localB_m == tuple(
        float(v)
        for v in np.asarray(rec.epoch_b.T_tls_from_local)[:3, 3]
        - np.asarray(rec.epoch_a.T_tls_from_local)[:3, 3]
    )
    # significance: never frozen on the product path (§5.6)
    assert rec.significance.gate.frozen is False and rec.significance.rule is None
    # diagnostics: reference change on the same grid, radial Δr over both-observed stations
    (ref,) = rec.diagnostics.reference_change
    assert ref.range_id == "patch" and ref.delta_volume_ref_m3 is not None
    assert ref.gs_minus_ref_m3 == r.delta_volume_m3 - ref.delta_volume_ref_m3
    radial = rec.diagnostics.radial_delta
    both = sum(x.valid_a and x.valid_b for x in rec.stations)
    assert len(radial.per_station) == both
    assert radial.bins_compared + radial.bins_excluded_interpolated == 72 * both
    # compute and execution
    for side, epoch in ((rec.epoch_a, pair.a), (rec.epoch_b, pair.b)):
        assert side.compute is not None and side.compute.run_dir == str(epoch.run_dir)
        assert side.execution.e2e_report_sha256 == sha256_file(epoch.e2e_report)
    assert rec.execution.real_execution is False and rec.execution.runner_equal is True
    assert rec.maturity.startswith("Phase 7 G1 only; frame thresholds NOT SUPPLIED")
    # notes: the fixed phrase of the undecidable frame gate and the datum declaration
    assert "frame_gate (undecidable): no frozen frame thresholds" in rec.notes
    assert any("synthetic only" in n and "not evidence" in n for n in rec.notes)
    assert rec.provenance.parent_ids == [
        rec.epoch_a.dataset_id,
        rec.epoch_a.section_source.run_id,
        rec.epoch_a.section_source.surface_id,
        rec.epoch_a.section_id,
        rec.epoch_b.dataset_id,
        rec.epoch_b.section_source.run_id,
        rec.epoch_b.section_source.surface_id,
        rec.epoch_b.section_id,
    ]
    check_change_record(round_trip(rec, tmp_path / "rec.json"))


def test_the_product_path_gives_judge_change_no_frozen_significance_gate(
    pair, tmp_path, monkeypatch
):
    """§5.6 / AD-1: the pipeline reaches ``judge_change`` only through ``judge_product``; even with
    frame thresholds supplied, the significance verdict it passes is never frozen."""
    seen = []
    real = pair_mod.judge_change

    def spy(*args, **kw):
        seen.append((kw["frame_gate"], kw["significance_gate"]))
        return real(*args, **kw)

    monkeypatch.setattr(pair_mod, "judge_change", spy)
    thresholds = ep.write_thresholds(tmp_path / "thresholds.json")
    rec = evaluate(tmp_path, raw(pair.a), raw(pair.b), thresholds=str(thresholds))
    assert len(seen) == 1
    frame, significance = seen[0]
    assert frame.frozen is True and significance.frozen is False
    assert rec.judgement.check("frame_gate").status == "pass"
    assert rec.judgement.check("significance_gate").status == "undecidable"
    check_change_record(rec)
    assert len(seen) == 2 and seen[1][1].frozen is False


# ============================================================================ check_change_record


def test_the_written_record_is_accepted_and_is_the_product_path_regression(written):
    """§9 제품 경로 회귀: test-only frame thresholds; the record's significance gate is not frozen
    and significance_gate is undecidable; the claim is geometry_diagnostic."""
    rec = load_written(written)
    assert rec.thresholds is not None and rec.thresholds_sha256 is not None
    assert rec.datum_check.gate.frozen and rec.datum_check.gate.passed
    assert rec.judgement.check("frame_gate").status == "pass"
    assert rec.significance.gate.frozen is False
    assert rec.judgement.check("significance_gate").status == "undecidable"
    assert rec.judgement.check("calibration_excluded").status == "pass"
    assert rec.claim == "geometry_diagnostic"
    assert "SUPPLIED test_only_thresholds (freeze not verifiable by code)" in rec.maturity
    check_change_record(rec)


def test_an_edited_stability_delta_area_is_refused(written):
    """§4.3/§9: one stored ΔA edited, its summary made consistent so the record still loads. The
    conclusions re-derive from the edited record (no verdict reads ΔA); only recomputing the
    measurement from the re-read section records catches it."""
    rec = load_written(written)

    def edit(d):
        da = d["stability"]["delta_area_m2"]
        da[0] += 1e-3
        n, mean, std, mx = stability_summary(da)
        d["stability"].update(n_stations=n, mean_m2=mean, std_m2=std, max_abs_m2=mx)

    forged = tampered(rec, edit)
    rederive_record(forged, recorded_judge_inputs(forged))  # the C1 stage alone accepts it
    with pytest.raises(
        ContractError,
        match=r"stored stability is not what the re-opened artifacts give "
        r"\(first difference at stability\.delta_area_m2\.0\)",
    ):
        check_change_record(forged)


@pytest.mark.parametrize("verdict_changes", [False, True], ids=["same verdict", "verdict changes"])
def test_an_edited_datum_p90_is_refused_whether_or_not_the_verdict_changes(
    written, verdict_changes
):
    """§9 record: ``datum_check.b_to_a.p90_m`` edited in a record with test-only thresholds.

    Unchanged verdict: p90 stays under the test-only limit. Changed verdict: p90 goes over it, and
    the frame gate and judgement are re-derived from the edited statistic and stored too, so the
    forged record is self-consistent — the conclusions stage accepts it. Both are refused by
    recomputing the DatumCheck from the re-hashed ``init_points.ply``.
    """
    rec = load_written(written)
    limit = rec.thresholds.frame_gate.datum_max_p90_m
    p90 = rec.datum_check.b_to_a.p90_m
    assert max(p90, rec.datum_check.a_to_b.p90_m) < limit / 2  # precondition of both cases
    edited = 2 * limit if verdict_changes else limit / 2

    def edit(d):
        d["datum_check"]["b_to_a"]["p90_m"] = edited

    forged = tampered(rec, edit)
    if verdict_changes:
        product = recorded_judge_inputs(forged).judge_product(forged.thresholds)
        assert product.frame_gate.passed is False  # the verdict really changes

        def consistent(d):
            d["datum_check"]["b_to_a"]["p90_m"] = edited
            d["datum_check"]["gate"] = product.frame_gate.model_dump(mode="json")
            d["judgement"] = product.judgement.model_dump(mode="json")

        forged = tampered(rec, consistent)
        assert forged.judgement.check("frame_gate").status == "refused"
    rederive_record(forged, recorded_judge_inputs(forged))  # the conclusions follow from it
    with pytest.raises(
        ContractError,
        match=r"stored datum_check is not what the re-opened artifacts give "
        r"\(first difference at datum_check\.b_to_a\.p90_m\)",
    ):
        check_change_record(forged)


def test_an_edited_change_volume_is_refused(written):
    rec = load_written(written)

    def edit(d):
        r = d["change_ranges"][0]
        r["delta_volume_m3"] = r["delta_volume_m3"] + 0.5  # same sign: no verdict reads it

    with pytest.raises(ContractError, match=r"first difference at change_ranges\.0\.delta_volume"):
        check_change_record(tampered(rec, edit))


def test_an_edited_significance_gate_is_refused(written):
    """§9 제품 경로 회귀: the written record's significance gate edited.

    Edited to frozen and passed, the record no longer loads (PO review of PR #21: a frozen
    significance gate needs a rule, and Phase 7 has none). An edit the model cannot see — the
    gate's reasons — still loads and is refused by ``check_change_record``'s re-derivation."""
    rec = load_written(written)

    def frozen_pass(d):
        d["significance"]["gate"] = {"frozen": True, "passed": True, "reasons": []}

    with pytest.raises(ValidationError, match="frozen significance gate needs the rule"):
        tampered(rec, frozen_pass)

    def reasons(d):
        d["significance"]["gate"]["reasons"] = ["edited"]

    with pytest.raises(ContractError, match="stored significance does not follow"):
        check_change_record(tampered(rec, reasons))


@pytest.mark.parametrize(
    "rule, fragment",
    [(None, "frozen significance gate needs the rule"), ("z-test", "significance.rule is null")],
    ids=["no-rule", "with-rule"],
)
def test_a_record_forged_to_claim_change_volume_is_refused(written, tmp_path, rule, fragment):
    """§9 record: ``claim`` edited to ``change_volume`` on a written record. Every check is set
    to pass and the significance gate to frozen and passed (the frame gate already is, with the
    test-only thresholds), so the judgement and claim are self-consistent. The record does not
    load (PO review of PR #21): a frozen significance gate needs a rule, and Phase 7 records carry
    none (§5.6), so nothing that reads the file — ``VersionedModel.load`` included, which turns it
    into a ``ContractError`` — can take the claim from it."""
    rec = load_written(written)
    assert rec.datum_check.gate.frozen and rec.datum_check.gate.passed

    def edit(d):
        for c in d["judgement"]["checks"]:
            c["status"] = "pass"
        d["judgement"].update(
            refusals=[], protocols=[Protocol.CHANGE.value], claims=[Claim.CHANGE_VOLUME.value]
        )
        d["claim"] = "change_volume"
        d["significance"]["gate"] = {"frozen": True, "passed": True, "reasons": []}
        d["significance"]["rule"] = rule

    with pytest.raises(ValidationError, match=fragment):
        tampered(rec, edit)
    d = rec.model_dump(mode="json")
    edit(d)
    forged = ep.write_json(tmp_path / "change_pair.json", d)
    with pytest.raises(ContractError, match=fragment):
        ChangePairRecord.load(forged)


def test_thresholds_edited_to_change_the_frame_verdict_are_refused(written):
    """§9 record: the stored frame threshold lowered below both stored p90s, so the re-derived
    frame gate fails where the stored one passed."""
    rec = load_written(written)
    p90 = max(rec.datum_check.a_to_b.p90_m, rec.datum_check.b_to_a.p90_m)
    forged = tampered(rec, lambda d: d["thresholds"]["frame_gate"].update(datum_max_p90_m=p90 / 2))
    assert rec.datum_check.gate.passed  # the stored verdict, under the stored thresholds
    assert not frame_gate_of(forged.datum_check, forged.thresholds.frame_gate).passed
    with pytest.raises(ContractError, match=r"stored datum_check\.gate does not follow"):
        check_change_record(forged)


def test_edited_lines_beside_the_conclusions_are_refused(written):
    rec = load_written(written)
    with pytest.raises(ContractError, match="stored notes"):
        check_change_record(tampered(rec, lambda d: d["notes"].append("an edited note")))
    with pytest.raises(ContractError, match="parent_ids"):
        check_change_record(tampered(rec, lambda d: d["provenance"]["parent_ids"].pop()))
    with pytest.raises(ContractError, match="config_hash"):
        check_change_record(tampered(rec, lambda d: d["provenance"].update(config_hash="0" * 64)))
    with pytest.raises(ContractError, match=r"first difference at grid\.validity_rule\.min_points"):
        check_change_record(
            tampered(rec, lambda d: d["grid"]["validity_rule"].update(min_points=5))
        )
    with pytest.raises(ContractError, match=r"first difference at epoch_b\.max_point_gap_m"):
        check_change_record(tampered(rec, lambda d: d["epoch_b"].update(max_point_gap_m=0.0)))


def test_a_dataset_rebuilt_after_the_record_is_a_stale_hash(pair, tmp_path_factory, tmp_path):
    """§5.1-8, §9 record: an epoch rebuilt in place after the record (a new hash) is refused."""
    a = ep.build_raw_epoch(tmp_path_factory, tmp_path / "a", ep.PLAN_A)
    # the section record the record names stays as it was cut (the rebuild cuts a new one)
    sections = Path(shutil.copy2(a.raw_sections, tmp_path / "sections_at_record.json"))
    a_in = raw(a, sections=str(sections))
    rec = round_trip(evaluate(tmp_path, a_in, raw(pair.b)), tmp_path / "rec.json")
    check_change_record(rec)
    ep.build_raw_epoch(
        tmp_path_factory,
        tmp_path / "a",
        ep.PLAN_A,
        overwrite=True,
        initialization={"voxel_m": 0.06, "max_points": 120_000, "sparse_max_points": 20_000},
    )
    with pytest.raises(
        ContractError, match=r"do not re-open as recorded.*check section_record \(U\)"
    ) as e:
        check_change_record(rec)
    assert "dataset_hash" in str(e.value)


def test_the_spec_and_thresholds_files_are_never_reopened(pair, tmp_path):
    """§4.3: the record's spec and thresholds are the inputs; the files are digested, not read."""
    thresholds = ep.write_thresholds(tmp_path / "thresholds.json")
    rec = evaluate(tmp_path, raw(pair.a), raw(pair.b), thresholds=str(thresholds))
    assert rec.thresholds_sha256 == sha256_file(thresholds)
    assert rec.spec_sha256 == sha256_file(tmp_path / "spec" / "pair.json")
    thresholds.unlink()
    (tmp_path / "spec" / "pair.json").unlink()
    check_change_record(rec)


def test_a_record_whose_artifacts_do_not_exist_is_refused():
    """§4.3 "다시 열 수 없는 artifact": an in-memory record (C1's fixture) names no real dataset."""
    from change_pair_scene import make_record, product_pair

    rec = make_record(product_pair())
    rederive_record(rec, recorded_judge_inputs(rec))  # its conclusions follow from its contents
    with pytest.raises(ContractError, match="do not re-open as recorded"):
        check_change_record(rec)


def _finalise_like(report: Path) -> None:
    """Rewrite the report the way finalise does: same identities, new times and stage rows."""
    rep = Phase2Report.load(report)
    stages = [dict(row) for row in rep.stages]
    stages[-1] = {**stages[-1], "status": "succeeded", "rewritten": True}
    rep.model_copy(
        update={
            "generated_at": "2026-12-31T23:59:59+00:00",
            "stages": stages,
            "provenance": rep.provenance.model_copy(
                update={"created_at": "2026-12-31T23:59:59+00:00"}
            ),
        }
    ).save(report)


def test_a_report_rewritten_like_finalise_still_passes_and_an_edited_one_does_not(pair, tmp_path):
    """§4.4: the e2e report is bound by content and its digest is never compared."""
    report = tmp_path / "report" / "phase2_report.json"
    report.parent.mkdir()
    shutil.copy2(pair.b.e2e_report, report)
    rec = evaluate(tmp_path, surface(pair.a), surface(pair.b, e2e_report=report))
    rec = round_trip(rec, tmp_path / "rec.json")
    stored = rec.epoch_b.execution.e2e_report_sha256
    assert stored == sha256_file(report)
    _finalise_like(report)
    assert sha256_file(report) != stored
    check_change_record(rec)
    ep.edit_json(report, lambda d: d["training"].update(run_id="someone_elses_run"))
    with pytest.raises(ContractError, match=r"check e2e_report_binding \(U\)"):
        check_change_record(rec)
    report.unlink()
    with pytest.raises(ContractError, match="no e2e report there"):
        check_change_record(rec)


def _drop_surface(chain: ep.SurfaceChain) -> None:
    shutil.rmtree(chain.surface_dir)


def _drop_run_dir(chain: ep.SurfaceChain) -> None:
    shutil.rmtree(chain.run_dir)


def _fail_run(chain: ep.SurfaceChain) -> None:
    ep.edit_json(chain.run_dir / "run.json", lambda d: d.update(status="failed"))


def _gpu_in_run(chain: ep.SurfaceChain) -> None:
    """``run.json``'s runtime edited to what a GPU run of the pinned upstream records: the record
    stored ``real_gpu_training`` false, and ``check_change_record`` re-derives it (§4.3)."""
    ep.edit_json(chain.run_dir / "run.json", lambda d: d.update(runtime=ep.gpu_runtime()))


def _drop_sections(chain: ep.SurfaceChain) -> None:
    chain.sections.unlink()


def _edit_area(chain: ep.SurfaceChain) -> None:
    def edit(d):
        for sec in d["series"]["sections"]:
            if sec["chainage_m"] == 30.0:
                sec["area_m2"] += 0.25

    ep.edit_json(chain.sections, edit)


@pytest.mark.parametrize(
    "tamper, match",
    [
        (_drop_surface, r"stored epoch_b is not what the re-opened artifacts give"),
        (_drop_run_dir, r"stored epoch_b is not what the re-opened artifacts give"),
        (_fail_run, r"check run_binding \(U\)"),
        (_drop_sections, r"check section_record \(U\)"),
        (_edit_area, r"stored epoch_b is not what the re-opened artifacts give"),
        (_gpu_in_run, r"first difference at epoch_b\.execution\.real_gpu_training"),
    ],
    ids=[
        "surface deleted",
        "run_dir deleted",
        "run.json failed",
        "sections deleted",
        "area",
        "run.json runtime",
    ],
)
def test_a_deleted_or_edited_reopened_artifact_is_refused(pair, tmp_path, tamper, match):
    """§4.3, §9 record: each artifact ``check_change_record`` re-opens, deleted or edited."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    rec = round_trip(
        evaluate(tmp_path, surface(pair.a), chain_input(pair.b, chain)), tmp_path / "rec.json"
    )
    check_change_record(rec)
    tamper(chain)
    with pytest.raises(ContractError, match=match):
        check_change_record(rec)


def _drop_one_init_point(ds: Path) -> None:
    """``init_points.ply`` rewritten without its last point: still a valid cloud, a new hash."""
    from minegs.core.pointcloud import PointCloud, read_ply, write_ply

    pc = read_ply(ds / "init_points.ply")
    rgb = None if pc.rgb is None else pc.rgb[:-1]
    write_ply(PointCloud(pc.xyz[:-1], rgb=rgb, frame=pc.frame), ds / "init_points.ply")


@pytest.mark.parametrize(
    "tamper, match",
    [
        (
            lambda ds: ep.edit_json(
                ds / "build_config.json",
                lambda d: d["config"]["initialization"].update(voxel_m=0.07),
            ),
            r"check build_config_verified \(U\)",
        ),
        (_drop_one_init_point, r"check section_record \(U\).*dataset_hash"),
        (lambda ds: (ds / "init_points.ply").unlink(), r"missing init_points\.ply"),
        (lambda ds: (ds / "manifest.json").unlink(), r"check build_config_verified \(U\)"),
    ],
    ids=["build_config edited", "init_points edited", "init_points deleted", "manifest deleted"],
)
def test_a_dataset_artifact_deleted_or_edited_after_the_record_is_refused(
    pair, tmp_path, tamper, match
):
    ds = ep.copy_dataset(pair.a.dataset_dir, tmp_path / "dataset")
    sections = ep.cut_sections(ds, pair.a.tls_ply, tmp_path / "sections_raw.json")
    a = raw(pair.a, dataset_dir=str(ds), sections=str(sections))
    rec = round_trip(evaluate(tmp_path, a, raw(pair.b)), tmp_path / "rec.json")
    check_change_record(rec)
    tamper(ds)
    with pytest.raises(ContractError, match=match):
        check_change_record(rec)


# ============================================================================ §9 측정


def test_an_invalid_station_in_a_change_range_refuses_coverage(
    pair, surface_base, holed_a, tmp_path
):
    """§9 측정: A has an invalid station inside the change range (its rendered wall has a hole).

    Diagnostic: coverage_complete refused, every other check as the surface base, ΔV over the
    differenced spans only with the gap reported. Non-diagnostic: ``ContractError`` at
    coverage_complete (step 15, E), the first class-deciding refusal.
    """
    a = chain_input(pair.a, holed_a)
    rec = evaluate(tmp_path, a, surface(pair.b))
    assert_target(rec, surface_base, coverage_complete="refused")
    st26 = next(s for s in rec.stations if s.chainage_m == 26.0)
    assert st26.valid_a is False and st26.valid_b is True and st26.delta_area_m2 is None
    (r,) = rec.change_ranges
    assert r.differenced_intervals_m == [(24.0, 25.0), (27.0, 28.0)]
    assert r.missing_intervals_m == [(25.0, 27.0)]
    # §5.5: the stations valid in exactly one epoch — station 26, not the span around it
    assert r.b_only_intervals_m == [(26.0, 26.0)] and r.a_only_intervals_m == []
    assert not r.coverage_a.complete and r.coverage_b.complete
    s = np.array([x.chainage_m for x in rec.stations if x.range_id == "patch"])
    d = np.array([np.nan if x.delta_area_m2 is None else x.delta_area_m2 for x in rec.stations])[
        [i for i, x in enumerate(rec.stations) if x.range_id == "patch"]
    ]
    assert r.delta_volume_m3 == segmented_integral(s, d, max_step=1.0)[0]
    check_change_record(rec)
    with pytest.raises(ContractError, match=r"refused at check coverage_complete \(E\)"):
        evaluate(tmp_path, a, surface(pair.b), diagnostic=False)


def test_a_change_range_without_a_differenced_span_has_a_null_volume(
    pair, surface_base, holed_a, tmp_path
):
    """§5.5 null-not-zero, §9: two change ranges, one differenced and one not."""
    ranges = [change_range("seen", 22.0, 24.0), change_range("hole", 25.0, 27.0)]
    rec = evaluate(tmp_path, chain_input(pair.a, holed_a), surface(pair.b), change_ranges=ranges)
    assert_target(rec, surface_base, coverage_complete="refused")
    seen, hole = rec.change_ranges
    assert seen.delta_volume_m3 is not None and seen.differenced_intervals_m == [(22.0, 24.0)]
    assert hole.delta_volume_m3 is None and hole.differenced_intervals_m == []
    assert hole.observed_sign is None and hole.missing_intervals_m == [(25.0, 27.0)]
    check_change_record(rec)


def test_no_differenced_span_in_any_change_range_writes_no_record(pair, holed_a, tmp_path):
    """§5.5, §7 coverage_complete: even --diagnostic writes no record; the refusal list names it."""
    ranges = [change_range("hole", 25.0, 27.0)]
    with pytest.raises(
        ContractError, match=r"refused at check coverage_complete \(E\): no declared change range"
    ) as e:
        evaluate(tmp_path, chain_input(pair.a, holed_a), surface(pair.b), change_ranges=ranges)
    assert "coverage_complete (refused)" in str(e.value)


def test_a_face_advance_is_reported_as_b_only_and_not_integrated(pair, raw_base, tmp_path):
    """§5.5, §9: same grid; A's stations beyond its face (26.4 m) are invalid. ΔV integrates the
    differenced span only; the stations B alone observed (27 and 28: 26 is still valid in A) are
    reported as ``b_only_intervals_m``."""
    cloud, _ = ep.masked_tls_cloud(pair.a, tmp_path / "face.ply", [(26.4, 1e9)])
    sections = ep.cut_sections(pair.a.dataset_dir, cloud, tmp_path / "sections_face.json")
    a = raw(pair.a, sections=str(sections))
    rec = evaluate(tmp_path, a, raw(pair.b))
    assert_target(rec, raw_base, coverage_complete="refused")
    assert [s.chainage_m for s in rec.stations if s.valid_a][-1] == 26.0
    assert rec.grid.station_count == raw_base.grid.station_count  # the same grid, not shorter
    (r,) = rec.change_ranges
    assert r.differenced_intervals_m == [(24.0, 26.0)]
    assert r.b_only_intervals_m == [(27.0, 28.0)] and r.a_only_intervals_m == []
    s = np.array([24.0, 25.0, 26.0])
    d = np.array([x.delta_area_m2 for x in rec.stations if x.chainage_m in s])
    assert r.delta_volume_m3 == segmented_integral(s, d, max_step=1.0)[0]
    assert r.volume_b_m3 is not None and r.volume_a_m3 is not None
    with pytest.raises(ContractError, match=r"refused at check section_evidence \(E\)"):
        evaluate(tmp_path, a, raw(pair.b), diagnostic=False)


def test_an_edited_area_refuses_section_evidence(pair, surface_base, tmp_path):
    """§9 측정: ``area_m2`` edited in a surface section record → the re-cut differs (E)."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    _edit_area(chain)
    b = chain_input(pair.b, chain)
    rec = evaluate(tmp_path, surface(pair.a), b)
    assert_target(rec, surface_base, section_evidence="refused")
    assert "epoch b" in rec.judgement.check("section_evidence").reason
    with pytest.raises(ContractError, match=r"refused at check section_evidence \(E\)"):
        evaluate(tmp_path, surface(pair.a), b, diagnostic=False)


def test_a_surface_json_with_only_its_depth_source_edited_is_refused(pair, surface_base, tmp_path):
    """§9 측정: ``surface.json``'s ``depth_source`` edited, nothing else. The section record cut
    before the edit no longer matches its surface: step 3 ``check_section_record`` (U), no record
    even in --diagnostic. Cut again from the edited surface (§9's re-cut pattern), the record
    passes step 3 and the depth source is re-derived instead: a non-claim-capable source is
    claim evidence refused (E, step 14), every other check as the surface base."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    ep.edit_json(
        chain.surface_dir / "surface.json", lambda d: d.update(depth_source="external_unverified")
    )
    with pytest.raises(ContractError, match=r"refused at check section_record \(U\)") as e:
        evaluate(tmp_path, surface(pair.a), chain_input(pair.b, chain))
    assert "is 'external_unverified'" in str(e.value)
    recut = ep.cut_sections(
        pair.b.dataset_dir, chain.surface_dir, tmp_path / "sections_recut.json", surface=True
    )
    b = ep.epoch_input(pair.b, "surface", e2e_report=False, sections=str(recut))
    rec = evaluate(tmp_path, surface(pair.a), b)
    assert_target(rec, surface_base, section_evidence="refused")
    assert "external_unverified" in rec.judgement.check("section_evidence").reason
    with pytest.raises(ContractError, match=r"refused at check section_evidence \(E\)"):
        evaluate(tmp_path, surface(pair.a), b, diagnostic=False)


def test_a_surface_whose_depth_source_cannot_be_rederived_refuses_section_evidence(
    pair, surface_base, tmp_path
):
    """§5.5, §7 section_evidence "재도출 불가 depth_source": the depth directory the surface was
    fused from is gone, so its ``minegs_render`` promotion cannot be re-run. The run is still
    reached (surface and run directory are there), so nothing but the evidence changes."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    shutil.rmtree(chain.depth_dir)
    b = chain_input(pair.b, chain)
    rec = evaluate(tmp_path, surface(pair.a), b)
    assert_target(rec, surface_base, section_evidence="refused")
    assert rec.epoch_b.compute is not None and rec.epoch_b.compute.depth_manifest_id is None
    assert "depth_source cannot be re-derived" in rec.judgement.check("section_evidence").reason
    with pytest.raises(ContractError, match=r"refused at check section_evidence \(E\)"):
        evaluate(tmp_path, surface(pair.a), b, diagnostic=False)


@pytest.mark.parametrize("base", ["surface", "raw"])
def test_no_stability_range_refuses_stability_declared(
    pair, surface_base, raw_base, tmp_path, base
):
    """§5.6, §9: ``stability_ranges_m: []`` → stability_declared refused (P). Surface base:
    ``ProtocolViolation`` at that check; raw_cloud base: ``ContractError`` (section_evidence)."""
    pick = surface if base == "surface" else raw
    a, b = pick(pair.a), pick(pair.b)
    rec = evaluate(tmp_path, a, b, stability_ranges_m=[])
    assert_target(
        rec, surface_base if base == "surface" else raw_base, stability_declared="refused"
    )
    assert rec.stability is None
    if base == "surface":
        with pytest.raises(ProtocolViolation, match=r"refused at check stability_declared \(P\)"):
            evaluate(tmp_path, a, b, diagnostic=False, stability_ranges_m=[])
    else:
        with pytest.raises(ContractError, match=r"refused at check section_evidence \(E\)"):
            evaluate(tmp_path, a, b, diagnostic=False, stability_ranges_m=[])


# ============================================================================ §9 누수


def test_the_slab_of_a_range_end_station_leaving_the_holdout_is_refused(
    pair, surface_base, tmp_path
):
    """§5.4-2, §9: the range [37, 40] ends inside the holdout [20, 40], but station 40's slab
    [39.75, 40.25] reads training chainage."""
    ranges = [change_range("edge", 37.0, 40.0, "convergence", "decrease")]
    a, b = surface(pair.a), surface(pair.b)
    rec = evaluate(tmp_path, a, b, change_ranges=ranges)
    assert_target(rec, surface_base, slab_containment="refused")
    check = rec.judgement.check("slab_containment")
    assert check.evidence["outside"] == {"a": [40.0], "b": [40.0]}
    assert check.reason.startswith("evaluated over training chainage")
    assert any(
        n.startswith("slab_containment (refused): evaluated over training") for n in rec.notes
    )
    check_change_record(rec)
    with pytest.raises(ProtocolViolation, match=r"refused at check slab_containment \(P\)"):
        evaluate(tmp_path, a, b, diagnostic=False, change_ranges=ranges)


def _holdout_30_40(d):
    d["split"]["geometry_holdout"]["chainage_ranges_m"] = [[30.0, 40.0]]


def test_a_change_range_outside_b_holdout_is_evaluated_over_training_chainage(
    pair, raw_base, tmp_path
):
    """§5.4 remedy, §9: B's holdout [30, 40] does not hold the change range [24, 28] (A's does).
    The diagnostic record computes it and says "evaluated over training chainage".

    B's manifest is edited and its section cut again against the edited dataset (§9's fixture
    pattern); the holdout stays inside B's init exclusion, so B's own judge() still gives
    geometry_holdout and volume_accuracy.
    """
    b = ep.tampered_epoch(pair.b, tmp_path / "b", manifest=_holdout_30_40)
    rec = evaluate(tmp_path, raw(pair.a), b)
    assert_target(rec, raw_base, slab_containment="refused")
    assert rec.judgement.check("epoch_protocol").status == "pass"
    outside = rec.judgement.check("slab_containment").evidence["outside"]
    assert outside == {"b": [24.0, 25.0, 26.0, 27.0, 28.0]}
    assert any("evaluated over training chainage" in n for n in rec.notes)
    assert rec.change_ranges[0].delta_volume_m3 is not None
    # step 13 comes before the raw base's step-14 refusal, so it decides the class
    with pytest.raises(ProtocolViolation, match=r"refused at check slab_containment \(P\)"):
        evaluate(tmp_path, raw(pair.a), b, diagnostic=False)


def _reconstruction(d):
    """No held-out group and the holdout geometry declared present in init: judge() gives the
    reconstruction protocol, while the holdout range itself is still listed."""
    split = d["split"]
    split["train_groups"] = sorted(split["train_groups"] + split["test_groups"])
    split["test_groups"] = []
    split["geometry_holdout"]["points_excluded"] = False


def test_epoch_b_on_the_reconstruction_protocol_refuses_epoch_protocol(pair, raw_base, tmp_path):
    """§5.4-1, §9 누수 first item."""
    from minegs.core.manifest import Manifest
    from minegs.eval.protocol import Protocol, judge

    b = ep.tampered_epoch(pair.b, tmp_path / "b", manifest=_reconstruction)
    assert judge(Manifest.load_dataset(b["dataset_dir"])).protocols == [Protocol.RECONSTRUCTION]
    rec = evaluate(tmp_path, raw(pair.a), b)
    assert_target(rec, raw_base, epoch_protocol="refused")
    lacking = rec.judgement.check("epoch_protocol").evidence["lacking"]
    assert lacking == {"b": ["geometry_holdout", "volume_accuracy"]}
    assert rec.judgement.per_epoch.b.protocols == [Protocol.RECONSTRUCTION]
    # step 12 comes before the raw base's step-14 refusal, so it decides the class
    with pytest.raises(ProtocolViolation, match=r"refused at check epoch_protocol \(P\)"):
        evaluate(tmp_path, raw(pair.a), b, diagnostic=False)


SHARED_STATION_RANGES = {
    "change ∩ stability": dict(stability_ranges_m=[(26.0, 30.0)]),
    "change touches stability": dict(stability_ranges_m=[(28.0, 32.0)]),
    "change ranges touch": dict(
        change_ranges=[change_range("r1", 22.0, 24.0), change_range("r2", 24.0, 26.0)]
    ),
    "support ∩ holdout": dict(datum_support_ranges_m=[(14.0, 21.0)]),
    "boundary off the grid": dict(stability_ranges_m=[(32.5, 36.0)]),
}


@pytest.mark.parametrize("kw", SHARED_STATION_RANGES.values(), ids=SHARED_STATION_RANGES.keys())
def test_spec_ranges_that_share_stations_or_leave_the_grid_are_refused(pair, tmp_path, kw):
    """§5.3, §5.4-3/4, §9: U, so no record even in --diagnostic."""
    with pytest.raises(ContractError, match=r"refused at check spec_ranges \(U\)"):
        evaluate(tmp_path, raw(pair.a), raw(pair.b), **kw)


def test_a_deleted_surface_reaches_no_run_and_refuses_section_evidence(
    pair, surface_base, tmp_path
):
    """§5.4-6, §9 누수 last item: the surface of B's surface record deleted. The pipeline loads
    without ``check_run``, ``compute`` is null, and the diagnostic record has ``chunked``,
    ``method_identity`` and ``real_execution`` refused for want of B's run (the surface base
    already refuses the last two) and ``section_evidence`` refused (E); without --diagnostic
    step 14 decides the class."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    shutil.rmtree(chain.surface_dir)
    b = chain_input(pair.b, chain)
    rec = evaluate(tmp_path, surface(pair.a), b)
    assert_target(rec, surface_base, chunked="refused", section_evidence="refused")
    assert rec.epoch_b.compute is None and rec.epoch_a.compute is not None
    for name in ("chunked", "method_identity", "real_execution"):
        check = rec.judgement.check(name)
        assert check.status == "refused" and check.evidence["compute_null_roles"] == ["b"]
    assert rec.execution.method_identity_equal is None and rec.execution.runner_equal is None
    check_change_record(round_trip(rec, tmp_path / "rec.json"))
    with pytest.raises(ContractError, match=r"refused at check section_evidence \(E\)"):
        evaluate(tmp_path, surface(pair.a), b, diagnostic=False)


def test_both_raw_records_cut_from_one_raw_cloud_are_refused_at_distinct_runs(pair, tmp_path):
    """§5.4-7, §9 누수: one raw cloud cut against each dataset (reachable through the loader);
    the reference sections likewise."""
    one = ep.cut_sections(pair.b.dataset_dir, pair.a.tls_ply, tmp_path / "b_from_a.json")
    with pytest.raises(ContractError, match=r"refused at check distinct_runs \(U\)") as e:
        evaluate(tmp_path / "s", raw(pair.a), raw(pair.b, sections=str(one)))
    assert "cut from the same points" in str(e.value)
    with pytest.raises(ContractError, match=r"refused at check distinct_runs \(U\)") as e:
        evaluate(
            tmp_path / "r",
            raw(pair.a, reference=True),
            raw(pair.b, reference_sections=str(one)),
        )
    assert "both reference sections were cut from the same points" in str(e.value)


# ============================================================================ §9 계산


def test_a_missing_report_leaves_real_renderer_execution_false(pair, surface_base, tmp_path):
    """§5.8, §9 계산: no report → ``real_renderer_execution`` false → real_execution refused (the
    base's report already says false: the renderer was substituted)."""
    a, b = surface(pair.a, e2e_report=False), surface(pair.b, e2e_report=False)
    rec = evaluate(tmp_path, a, b)
    assert_target(rec, surface_base, real_execution="refused")
    flags = rec.judgement.check("real_execution").evidence["false_flags"]
    assert "epoch a real_renderer_execution" in flags and "epoch b real_renderer_execution" in flags
    for side in (rec.epoch_a, rec.epoch_b):
        assert side.compute is not None and side.execution.e2e_report_sha256 is None
        assert side.execution.real_renderer_execution is False
    with pytest.raises(ProtocolViolation):
        evaluate(tmp_path, a, b, diagnostic=False)


def test_a_bound_report_whose_renderer_ran_sets_the_flag_and_is_read_again(
    pair, surface_base, tmp_path
):
    """§5.8, §4.3 ``EpochSide.execution``: ``real_renderer_execution`` is the content-bound e2e
    report's flag. B's report (a copy, bound by run, dataset hash and surface) is edited to say
    the renderer ran: B's flag is true and B's renderer is gone from the false flags (A's report
    and both stand-in runs still keep ``real_execution`` refused). ``check_change_record`` reads
    the flag from the report again: the record is accepted, and once the report says false again
    it is refused."""
    report = tmp_path / "report" / "phase2_report.json"
    report.parent.mkdir()
    shutil.copy2(pair.b.e2e_report, report)
    ep.edit_json(report, lambda d: d["reconstruction"].update(real_renderer_execution=True))
    rec = evaluate(tmp_path, surface(pair.a), surface(pair.b, e2e_report=report))
    assert_target(rec, surface_base)
    assert rec.epoch_b.execution.real_renderer_execution is True
    check = rec.judgement.check("real_execution")
    assert "epoch b real_renderer_execution" not in check.evidence["false_flags"]
    assert "epoch b real_renderer_execution" not in check.reason
    assert "epoch a real_renderer_execution" in check.evidence["false_flags"]
    rec = round_trip(rec, tmp_path / "rec.json")
    check_change_record(rec)
    ep.edit_json(report, lambda d: d["reconstruction"].update(real_renderer_execution=False))
    with pytest.raises(
        ContractError, match=r"first difference at epoch_b\.execution\.real_renderer_execution"
    ):
        check_change_record(rec)


def _chunk(d):
    d["chunk"] = {
        "plan_id": "plan_x",
        "plan_digest": "d" * 64,
        "plan_path": "/absent/chunk_plan.json",
        "chunk_id": "c000",
    }
    d["chunk_id"] = "c000"


def _legacy_chunk(d):
    d["schema_version"] = "1.2"
    for key in ("chunk", "remote_execution", "remote_sync"):
        d.pop(key, None)
    d["chunk_id"] = "legacy_c0"


@pytest.mark.parametrize("edit", [_chunk, _legacy_chunk], ids=["chunk", "legacy chunk_id"])
def test_a_chunk_bound_reached_run_is_not_yet_implemented(pair, surface_base, tmp_path, edit):
    """§5.7, §9 계산: the diagnostic record is written and names chunked refused (N); without
    --diagnostic the fixed §5.7 ``NotYetImplementedError`` — step 10 comes before every other
    refusal, including the claim evidence a chunk's views make undecidable."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    ep.edit_json(chain.run_dir / "run.json", edit)
    b = chain_input(pair.b, chain)
    rec = evaluate(tmp_path, surface(pair.a), b)
    assert rec.judgement.check("chunked").evidence["chunk_bound_roles"] == ["b"]
    # the chunk's views cannot be decided without its plan, so the re-cut that checks B's claim
    # evidence is refused as well (E, step 14); step 10 comes first
    assert_target(rec, surface_base, chunked="refused", section_evidence="refused")
    reason = rec.judgement.check("section_evidence").reason
    assert reason.startswith("epoch b: claim evidence could not be re-derived")
    assert rec.claim == "geometry_diagnostic"
    with pytest.raises(NotYetImplementedError) as e:
        evaluate(tmp_path, surface(pair.a), b, diagnostic=False)
    assert str(e.value) == NYI_MESSAGE


def test_an_epoch_of_the_calibration_pair_rebuilt_with_a_new_hash_is_excluded(
    pair, tmp_path_factory, tmp_path
):
    """§4.2, §5.6, §9 record: calibration names epoch A's raw digests and dataset hash; A is
    rebuilt from the same staging tree (same E57 digest, new dataset hash). The raw digest still
    names it: calibration_excluded refused. The base uses the same test-only frame thresholds with
    a calibration that names no epoch here, so only the target check differs."""
    rebuilt = ep.raw_epoch(tmp_path_factory, "a_rebuilt", ep.PLAN_A)
    original = evaluate(tmp_path / "orig", raw(pair.a), raw(pair.b))
    base_t = ep.write_thresholds(tmp_path / "t_base.json")
    base = evaluate(tmp_path / "base", raw(rebuilt), raw(pair.b), thresholds=str(base_t))
    assert base.epoch_a.dataset_hash != original.epoch_a.dataset_hash
    assert set(base.epoch_a.raw_asset_sha256) & set(original.epoch_a.raw_asset_sha256)
    named = ep.write_thresholds(
        tmp_path / "t_cal.json",
        calibration_raw=list(original.epoch_a.raw_asset_sha256),
        calibration_hashes=[original.epoch_a.dataset_hash],
    )
    rec = evaluate(tmp_path / "cal", raw(rebuilt), raw(pair.b), thresholds=str(named))
    assert_target(rec, base, calibration_excluded="refused")
    ev = rec.judgement.check("calibration_excluded").evidence
    assert list(ev["raw_hits"]) == ["a"] and ev["dataset_hash_hits"] == []
    check_change_record(rec)
    with pytest.raises(ContractError, match=r"refused at check section_evidence \(E\)"):
        evaluate(
            tmp_path / "cal", raw(rebuilt), raw(pair.b), thresholds=str(named), diagnostic=False
        )


def test_every_record_check_list_is_the_section_6_sequence(surface_base, raw_base):
    for rec in (surface_base, raw_base):
        assert tuple(c.name for c in rec.judgement.checks) == PAIR_CHECK_ORDER
        assert rec.claim == "geometry_diagnostic"  # the product path never grants (AD-1)
        assert json.loads(rec.model_dump_json())["claim"] == "geometry_diagnostic"


# ============================================================================ §9 epoch·frame·축·격자


def _dated(value: str | None):
    return lambda d: d["capture_epoch"].update(date=value)


@pytest.mark.parametrize(
    "date_a, date_b",
    [
        (None, None),  # B's date removed; A keeps its own
        (None, "yesterday"),
        (None, "2026-01-01"),  # the same day as A, date-only: a tie
        ("2026-01-01T08:00:00", "2026-01-01T17:00:00+09:00"),  # naive vs aware
    ],
    ids=["missing", "yesterday", "same day", "naive-aware"],
)
def test_an_undecidable_capture_order_is_p_and_records_the_caller_order(
    pair, raw_base, tmp_path, date_a, date_b
):
    """§5.1-6, §9 epoch: capture_order undecidable (P, step 11); ``order_basis="caller"``."""
    a = raw(pair.a)
    if date_a is not None:
        a = ep.tampered_epoch(pair.a, tmp_path / "a", manifest=_dated(date_a))
    b = ep.tampered_epoch(pair.b, tmp_path / "b", manifest=_dated(date_b))
    rec = evaluate(tmp_path, a, b)
    assert_target(rec, raw_base, capture_order="undecidable")
    assert rec.order_basis == "caller"
    check_change_record(rec)
    # step 11 comes before the raw base's step-14 refusal, so it decides the class
    with pytest.raises(ProtocolViolation, match=r"refused at check capture_order \(P\)"):
        evaluate(tmp_path, a, b, diagnostic=False)


def test_the_same_day_at_two_aware_times_is_ordered(pair, raw_base, tmp_path):
    a = ep.tampered_epoch(pair.a, tmp_path / "a", manifest=_dated("2026-01-01T08:00:00+09:00"))
    b = ep.tampered_epoch(pair.b, tmp_path / "b", manifest=_dated("2026-01-01T17:00:00+09:00"))
    rec = evaluate(tmp_path, a, b)
    assert_target(rec, raw_base)
    assert rec.order_basis == "capture_time"
    assert rec.epoch_b.capture_parsed == "2026-01-01T17:00:00+09:00"


def test_an_empty_datum_support_refuses_the_frame_gate_whatever_the_thresholds(
    pair, raw_base, tmp_path
):
    """§5.2, §9 frame: ``datum_support_ranges_m: []`` → frame_gate refused (P), before
    undecidable and with thresholds too; the statistics are null, not 0."""
    rec = evaluate(tmp_path / "none", raw(pair.a), raw(pair.b), datum_support_ranges_m=[])
    assert_target(rec, raw_base, frame_gate="refused")
    thresholds = ep.write_thresholds(tmp_path / "thresholds.json")
    with_t = evaluate(
        tmp_path / "t",
        raw(pair.a),
        raw(pair.b),
        datum_support_ranges_m=[],
        thresholds=str(thresholds),
    )
    assert with_t.judgement.check("frame_gate").status == "refused"
    for r in (rec, with_t):
        dc = r.datum_check
        assert dc.n_support_points_a == dc.n_support_points_b == 0
        for direction in (dc.b_to_a, dc.a_to_b):
            assert direction.n == 0 and direction.p90_m is None and direction.rmse_m is None
        assert dc.self_spacing_median_m_a is None
        assert r.datum_check.gate.passed is False
        assert "datum_support_ranges_m is empty" in r.judgement.check("frame_gate").reason
        check_change_record(r)


def test_both_epochs_declaring_explicit_identity_is_no_frame_evidence(
    pair, raw_base, tmp_factory, tmp_path
):
    """§5.2 증거가 아닌 것, §9 frame: both builds ``explicit_identity`` and no thresholds → no
    claim, frame_gate undecidable — the declarations change nothing."""
    plan = ep.EpochPlan(1, "chg_tunnel_ep2", "ep2", "2026-03-01", ep.PLAN_A.source_frame)
    b = tmp_factory.raw("b_identity", plan)
    rec = evaluate(tmp_path, raw(pair.a), raw(b))
    assert rec.epoch_a.source_frame_mode == rec.epoch_b.source_frame_mode == "explicit_identity"
    assert_target(rec, raw_base)
    assert rec.judgement.check("frame_gate").reason == "no frozen frame thresholds"
    assert rec.claim == "geometry_diagnostic"


@pytest.fixture(scope="module")
def tmp_factory(tmp_path_factory):
    class _F:
        @staticmethod
        def raw(key: str, plan: ep.EpochPlan, **kw) -> ep.EpochBuild:
            return ep.raw_epoch(tmp_path_factory, key, plan, **kw)

    return _F()


def test_a_dataset_centerline_csv_as_the_other_input_is_axis_not_common(
    pair, raw_base, tmp_factory, tmp_path
):
    """§5.3 작업 흐름, §9 축: B built from A's dataset ``centerline.csv`` passes every U check
    (same axis bytes) and is refused at the input witness (E). The diagnostic record says "axis
    not common" and stores no common input digest; without --diagnostic step 6's E decides."""
    c_a = pair.a.dataset_dir / "centerline.csv"
    plan = ep.EpochPlan(1, "chg_from_ca_ep2", "ep2", "2026-03-01", ep.PLAN_A.source_frame)
    b = tmp_factory.raw("from_ca", plan, centerline={"file": str(c_a), "frame": "TLS_GLOBAL"})
    rec = evaluate(tmp_path, raw(pair.a), raw(b))
    assert_target(rec, raw_base, axis_input_witness="refused")
    assert rec.axis.centerline_input_sha256 is None
    assert rec.epoch_b.shared_inputs.centerline_input_sha256 == sha256_file(c_a)
    assert any(n.startswith("axis_input_witness (refused): axis not common") for n in rec.notes)
    check_change_record(rec)
    with pytest.raises(ContractError, match=r"refused at check axis_input_witness \(E\)"):
        evaluate(tmp_path, raw(pair.a), raw(b), diagnostic=False)


GRIDS = {
    "thickness": {"thickness_m": 0.25},
    "bins": {"angle_bins": 36},
    "interval": {"interval_m": 2.0},
    "stations shifted 0.25 m": {"start_m": 0.25},
    "another end_m": {"end_m": 50.0},
}


@pytest.mark.parametrize("grid", GRIDS.values(), ids=GRIDS.keys())
def test_a_section_record_on_another_grid_is_refused_at_grid_identical(pair, tmp_path, grid):
    """§5.3, §9 축·격자: U at step 7, no record even in --diagnostic."""
    other = ep.cut_sections(pair.b.dataset_dir, pair.b.tls_ply, tmp_path / "b.json", grid=grid)
    with pytest.raises(ContractError, match=r"refused at check grid_identical \(U\)"):
        evaluate(tmp_path, raw(pair.a), raw(pair.b, sections=str(other)))


def test_a_reference_section_on_another_grid_is_refused_at_grid_identical(pair, tmp_path):
    """§5.5 (a) "같은 격자": a reference series off the pair's grid has no ΔV_GS − ΔV_ref to
    give; it is refused under step 7's name rather than dropped silently (C2 decision)."""
    other = ep.cut_sections(
        pair.b.dataset_dir, pair.b.tls_ply, tmp_path / "ref_b.json", grid={"thickness_m": 0.25}
    )
    with pytest.raises(ContractError, match=r"check grid_identical \(U\).*reference_sections"):
        evaluate(tmp_path, raw(pair.a, reference=True), raw(pair.b, reference_sections=str(other)))


# ============================================================================ hostile review (C2)


@pytest.mark.parametrize("diagnostic", [True, False], ids=["diagnostic", "claim"])
@pytest.mark.parametrize(
    "over",
    [
        {"change_ranges": [change_range("p", 24.0, 24.0 + 5e-10)]},
        {"stability_ranges_m": [(32.0, 32.0 + 5e-10)]},
    ],
    ids=["change", "stability"],
)
def test_a_range_one_station_wide_is_refused_at_spec_ranges(pair, tmp_path, over, diagnostic):
    """§4.1 "lo < hi, 공통 격자 station" (step 8): ``lo < hi`` in float but within ``EPS_M``, so one
    station on the grid. The pipeline measures before ``judge_change`` runs; the refusal is still
    the step-8 name, not ``plan_integration``'s unnamed one (hostile review H-2)."""
    with pytest.raises(ContractError, match=r"refused at check spec_ranges \(U\)") as e:
        evaluate(tmp_path, raw(pair.a), raw(pair.b), diagnostic=diagnostic, **over)
    assert "within EPS_M" in str(e.value)


def test_a_yaml_section_record_that_does_not_parse_is_refused_at_section_record(pair, tmp_path):
    """§6 step 3 / §4.3: a section record saved as YAML is a record (the library saves it so); one
    that no longer parses is refused as ``section_record`` (U), by the pipeline and, after the
    record was written, by ``check_change_record`` (hostile review H-1). Position only, not
    content, as for the spec and thresholds files."""
    y = SectionRecord.load(pair.b.raw_sections).save(tmp_path / "in" / "sections_b.yaml")
    rec = evaluate(tmp_path / "ok", raw(pair.a), raw(pair.b, sections=str(y)))
    check_change_record(rec)
    y.write_text(y.read_text(encoding="utf-8") + "\nbroken: [\n", encoding="utf-8")
    with pytest.raises(ContractError, match=r"section_record \(U\).*not valid YAML \(line"):
        evaluate(tmp_path / "broken", raw(pair.a), raw(pair.b, sections=str(y)))
    with pytest.raises(ContractError, match="do not re-open as recorded") as e:
        check_change_record(rec)
    assert "not valid YAML" in str(e.value) and "broken" not in str(e.value).split("YAML")[-1]


# ============================================================================ hostile review (C4)


def test_a_calibration_digest_is_matched_by_value_whatever_its_spelling(pair, tmp_path):
    """§4.2 calibration, §5.6: an epoch whose raw digest or dataset hash the calibration list
    names is refused at calibration_excluded. A hex SHA-256 is one value in either case and
    with stray whitespace around it: PowerShell's ``Get-FileHash`` prints it in upper case.
    Hostile review C4 A1: the list was matched as exact strings, so those spellings passed an
    epoch that is calibration data. The base uses the same test-only frame thresholds with a
    calibration that names no epoch here, so only the target check differs; the record's
    evidence names the epoch's own (lower-case) digests and ``check_change_record`` accepts it."""
    base_t = ep.write_thresholds(tmp_path / "t_base.json")
    base = evaluate(tmp_path / "base", raw(pair.a), raw(pair.b), thresholds=str(base_t))
    digests = list(base.epoch_a.raw_asset_sha256)
    assert digests and all(d == d.lower() for d in digests)
    cases = {
        "raw upper": ({"calibration_raw": [d.upper() for d in digests]}, {"a": sorted(digests)}),
        "raw padded": ({"calibration_raw": [f" {digests[0]}\n"]}, {"a": [digests[0]]}),
        "hash upper": ({"calibration_hashes": [base.epoch_a.dataset_hash.upper()]}, {}),
    }
    for name, (kw, raw_hits) in cases.items():
        t = ep.write_thresholds(tmp_path / f"t_{name.replace(' ', '_')}.json", **kw)
        rec = evaluate(
            tmp_path / name.replace(" ", "_"), raw(pair.a), raw(pair.b), thresholds=str(t)
        )
        assert_target(rec, base, calibration_excluded="refused")
        ev = rec.judgement.check("calibration_excluded").evidence
        assert ev["raw_hits"] == raw_hits, name
        assert ev["dataset_hash_hits"] == ([] if raw_hits else ["a"]), name
        check_change_record(rec)


@pytest.mark.parametrize("diagnostic", [True, False], ids=["diagnostic", "claim"])
def test_a_reference_grid_off_the_pair_is_refused_at_step_7_before_a_step_8_range(
    pair, tmp_path, diagnostic
):
    """§6 order: the first failing U check decides. A's reference sections cut at interval 2 m
    (step 7 ``grid_identical``, C2 decision) together with a change range one station wide (step 8
    ``spec_ranges``) is refused at step 7. Hostile review C4 A5: ``measure_pair`` raised its
    step-8 refusal before the reference grid was compared, so the pair was refused at step 8."""
    ref_a = ep.cut_sections(
        pair.a.dataset_dir, pair.a.tls_ply, tmp_path / "ref_a.json", grid={"interval_m": 2.0}
    )
    with pytest.raises(ContractError, match=r"refused at check grid_identical \(U\)") as e:
        evaluate(
            tmp_path,
            raw(pair.a, reference_sections=str(ref_a)),
            raw(pair.b, reference=True),
            diagnostic=diagnostic,
            change_ranges=[change_range("tiny", 26.0, 26.0 + 5e-10)],
        )
    assert "reference_sections of epoch a vs the sections: interval_m differs" in str(e.value)


def _edited_compute(field: str, value):
    """Another valid value for one stored ``ComputeIdentity`` field."""
    if isinstance(value, bool):
        return not value
    if field in ("remote_provider_execution", "artifact_sync_verified_reported"):
        return True  # was null
    if field == "renderer":
        if value is None:
            return {"name": "forged", "version": "0"}
        return {**value, "name": f"{value['name']}_edited"}
    if field == "status":
        return "failed" if value != "failed" else "succeeded"
    return f"{value or field}_edited"


@pytest.mark.parametrize(
    "field",
    [
        "run_dir",
        "image",
        "status",
        "remote_provider_execution",
        "artifact_sync_verified_reported",
        "depth_manifest_id",
        "renderer",
    ],
)
def test_an_edited_informational_compute_field_is_refused(written, field):
    """§4.3: an EpochSide is the stored form of what ``load_epoch`` verified, and the whole side is
    compared with what the re-opened artifacts give (C2: "EpochSide 둘은 전체를 대조한다"). The
    fields no verdict reads (where the run was, its image and status, the remote and sync
    reports, the depth manifest and renderer) are compared too. Hostile review C4 B-M10: no test
    edited one, so dropping them from the comparison broke nothing."""
    rec = load_written(written)
    stored = rec.epoch_a.compute.model_dump(mode="json")[field]

    def edit(d):
        d["epoch_a"]["compute"][field] = _edited_compute(field, stored)

    with pytest.raises(ContractError, match=rf"first difference at epoch_a\.compute\.{field}"):
        check_change_record(tampered(rec, edit))
