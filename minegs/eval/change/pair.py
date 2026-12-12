"""Phase 7 epoch-pair evaluator: the pure judgement and its re-derivation (docs/PHASE7_CONTRACT.md).

A change volume ΔV = V_B − V_A is only a statement about the tunnel if the two epochs are two
captures of the same stretch, on one datum, along one axis, on one station grid, each measured
from a leak-free holdout surface, by the same method, actually executed. ``judge(manifest)``
cannot see any of that — a manifest has no frame evidence — so the pair is judged here, from the
facts each epoch's loader verified (:class:`EpochSide`), each epoch's unchanged ``judge()``
output, the operator's spec and the pair's measurements (AD-2).

:func:`judge_change` is pure. It runs the §6 steps 4-21 in order: a U check that fails raises
``ContractError`` at once and no judgement exists; once every U check passed, every E/P/N check
is computed and stored, whatever the earlier ones said. Deciding what a refused judgement *does*
— which exception, or a diagnostic record — is :func:`enforce_outcome`, from the §6 class table.

Steps 4-6 have one implementation, :func:`admission_checks` over :class:`PairFacts`. The loader
(:mod:`minegs.eval.change.pair_load`) runs it on facts read from the manifests before it builds
any :class:`EpochSide`, because ``registration is None`` (§5.2) and ``CenterlineRef.frame ==
"TLS_GLOBAL"`` (§5.3) have no ``EpochSide`` field and ``source``/``scale_basis`` are closed
Literals there; :func:`judge_change` runs it again on the facts its sides restate.

``Claim.CHANGE_VOLUME`` follows only from every check passing, and two of the checks are gates
fed as :class:`GateVerdict` inputs. The product path builds the significance verdict with
:func:`significance_gate_verdict`, which is never frozen in Phase 7 (the rule's shape is not
defined, §5.6), and the frame verdict with :func:`frame_gate_verdict` from supplied thresholds.
So no product path grants the claim; only a test that injects frozen verdicts into
``judge_change`` itself reaches that branch (AD-1, §9), and such a judgement is never a record.

Steps 1-3 (write-once output, spec/threshold files, per-epoch load) are I/O and live with the
loader (:mod:`minegs.eval.change.pair_load`) and the CLI; the checks they own are listed in
:data:`IO_CHECKS` and are raised with :func:`u_refusal` so every refusal speaks the same closed
vocabulary.

The whole evaluation as one library call — spec file, load, measurements
(:mod:`minegs.eval.change.pair_measure`), :meth:`JudgeInputs.judge_product`, :func:`enforce_outcome`,
the assembled record — is :func:`minegs.eval.change.pair_eval.evaluate_change_pair`;
:func:`check_change_record` re-opens a record's artifacts with the same code
(:func:`minegs.eval.change.pair_eval.reopen_record`) before re-deriving its conclusions.

Records and their self-consistency rules live in :mod:`minegs.eval.change.pair_records`; every
name there is re-exported here.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from pydantic import BaseModel, ValidationError

from minegs.core.config import canonical_json
from minegs.core.errors import ContractError, NotYetImplementedError, ProtocolViolation
from minegs.eval.change.pair_records import (
    CHANGE_PAIR_FILE,
    CHECK_CLASS,
    CHUNK_NYI_PHASE,
    CHUNK_NYI_WHAT,
    CONDITIONING_FRAME,
    DATUM_MODE,
    FRAME_GATE_NAMES,
    IO_CHECKS,
    PAIR_CHECK_ORDER,
    PAIR_CHECKS,
    RADIAL_DELTA_LABEL,
    REFERENCE_CHANGE_LABEL,
    RUN_DEPENDENT_CHECKS,
    SIGN_CONVENTION,
    STABILITY_ESTIMATOR,
    UNDEFINED_TERMS,
    UNOBSERVABLE,
    Calibration,
    CaptureEpochSide,
    ChangeJudgement,
    ChangePairRecord,
    ChangePairSpec,
    ChangeThresholds,
    Check,
    CheckClass,
    CheckName,
    CheckStatus,
    ComputeIdentity,
    DatumCheck,
    DatumDeclaration,
    DatumSampling,
    DeclaredRange,
    Diagnostics,
    EpochExecution,
    EpochInput,
    EpochSide,
    FrameGateThresholds,
    GateVerdict,
    NearestNeighbourStats,
    PairAxis,
    PairClaim,
    PairExecution,
    PairGrid,
    PerEpochJudgements,
    RadialDelta,
    RangeResult,
    ReferenceChange,
    RendererInfo,
    SamplingSide,
    SharedInputs,
    SignificanceRecord,
    StabilityEvidence,
    StationDelta,
    ValidityRule,
    canonical_capture,
    capture_order,
    declaration_sha256,
    derive_maturity,
    derive_order_basis,
    observed_sign_of,
    parse_capture_date,
    refusal_line,
    sign_consistent_of,
    stability_summary,
)
from minegs.eval.protocol import Claim, Judgement, Protocol
from minegs.eval.volume.coverage import EPS_M, merge_intervals

__all__ = [
    "CHANGE_PAIR_FILE",
    "CHECK_CLASS",
    "CHUNK_NYI_PHASE",
    "CHUNK_NYI_WHAT",
    "CONDITIONING_FRAME",
    "DATUM_MODE",
    "FRAME_GATE_NAMES",
    "IO_CHECKS",
    "NO_FROZEN_FRAME_THRESHOLDS",
    "PAIR_CHECKS",
    "PAIR_CHECK_ORDER",
    "RADIAL_DELTA_LABEL",
    "REFERENCE_CHANGE_LABEL",
    "RUN_DEPENDENT_CHECKS",
    "SIGNIFICANCE_NOT_DETERMINED",
    "SIGN_CONVENTION",
    "STABILITY_ESTIMATOR",
    "UNDEFINED_TERMS",
    "UNOBSERVABLE",
    "Calibration",
    "CaptureEpochSide",
    "ChangeJudgement",
    "ChangePairRecord",
    "ChangePairSpec",
    "ChangeThresholds",
    "Check",
    "CheckClass",
    "CheckName",
    "CheckStatus",
    "ComputeIdentity",
    "DatumCheck",
    "DatumDeclaration",
    "DatumSampling",
    "DeclaredRange",
    "Diagnostics",
    "EpochExecution",
    "EpochGrid",
    "EpochInput",
    "EpochSide",
    "FrameGateThresholds",
    "GateVerdict",
    "JudgeInputs",
    "NearestNeighbourStats",
    "PairAxis",
    "PairClaim",
    "PairExecution",
    "PairFacts",
    "PairGrid",
    "PerEpochJudgements",
    "ProductJudgement",
    "RadialDelta",
    "RangeResult",
    "ReferenceChange",
    "RendererInfo",
    "SamplingSide",
    "SharedInputs",
    "SignificanceRecord",
    "StabilityEvidence",
    "StationDelta",
    "ValidityRule",
    "admission_checks",
    "canonical_capture",
    "capture_order",
    "check_change_record",
    "check_class",
    "decides_class",
    "declaration_sha256",
    "derive_axis",
    "derive_claim",
    "derive_execution",
    "derive_maturity",
    "derive_order_basis",
    "empty_on_the_grid",
    "enforce_outcome",
    "frame_gate_of",
    "frame_gate_verdict",
    "judge_change",
    "method_differences",
    "observed_sign_of",
    "parse_capture_date",
    "parse_spec",
    "parse_thresholds",
    "recorded_judge_inputs",
    "rederive_record",
    "refusal_line",
    "sign_consistent_of",
    "significance_gate_verdict",
    "significance_record",
    "stability_summary",
    "u_refusal",
]

#: The frame gate's reason when no thresholds were supplied (§7: "no frozen frame thresholds").
NO_FROZEN_FRAME_THRESHOLDS = "no frozen frame thresholds"
#: The significance gate's only reason in Phase 7.
SIGNIFICANCE_NOT_DETERMINED = (
    "significance rule NOT DETERMINED in Phase 7: ChangeThresholds.significance is reserved "
    "null and no rule shape is defined (docs/PHASE7_CONTRACT.md §4.2, §5.6, §13 #2)"
)


# --------------------------------------------------------------------------------------------
# Inputs and named refusals
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class EpochGrid:
    """One epoch's section grid as step 7 compares it: series fields and the derived stations.

    Built from the series (``SectionSeries`` fields), never from ``SectionRecord.parameters``:
    a missing parameter key would be skipped (§5.3). ``start_m=None`` and ``start_m=s_start``
    are the same grid because the station list is what is compared.
    """

    interval_m: float
    thickness_m: float
    angle_bins: int
    frame: str
    chainages_m: tuple[float, ...]

    @classmethod
    def from_series(cls, series: Any) -> EpochGrid:
        return cls(
            interval_m=float(series.interval_m),
            thickness_m=float(series.thickness_m),
            angle_bins=int(series.angle_bins),
            frame=str(series.frame),
            chainages_m=tuple(sorted(float(s) for s in series.chainages())),
        )


@dataclass(frozen=True)
class PairFacts:
    """What §6 steps 4-6 (U) judge about one epoch, wherever the facts were read.

    The loader (:func:`minegs.eval.change.pair_load.load_pair`) builds these from each manifest
    and its verified ``build_config.json`` before any :class:`EpochSide` exists, because a side is
    built only once steps 4-6 passed (C1, §12.2): ``registration`` and ``CenterlineRef.frame``
    have no ``EpochSide`` field and ``source``/``scale_basis`` are closed Literals there.
    :func:`judge_change` restates them from its sides with :meth:`of_side`. Both run
    :func:`admission_checks`, so the loader and the pure judgement cannot disagree about a
    step 4-6 refusal.
    """

    role: str
    capture_epoch: CaptureEpochSide | None
    dataset_id: str
    dataset_hash: str
    #: The disjointness comparison set: raw digests minus the two named shared inputs (§5.1-4).
    raw_asset_sha256: tuple[str, ...]
    source: str | None
    scale_basis: str | None
    has_registration: bool
    T_tls_from_local: Any
    reference_axis_sha256: str
    #: ``CenterlineRef.frame`` of the manifest; ``None`` when it declares no centerline.
    centerline_frame: str | None

    @classmethod
    def of_side(cls, side: EpochSide) -> PairFacts:
        """The facts of a built side. A side exists only after the loader admitted its
        registration (none) and its centerline frame (``TLS_GLOBAL``), so those two are restated
        as admitted here (§4.3 carries no field for either)."""
        return cls(
            role=side.role,
            capture_epoch=side.capture_epoch,
            dataset_id=side.dataset_id,
            dataset_hash=side.dataset_hash,
            raw_asset_sha256=tuple(side.raw_asset_sha256),
            source=side.source,
            scale_basis=side.scale_basis,
            has_registration=False,
            T_tls_from_local=side.T_tls_from_local,
            reference_axis_sha256=side.reference_axis_sha256,
            centerline_frame="TLS_GLOBAL",
        )


def u_refusal(name: CheckName, reason: str) -> ContractError:
    """The ``ContractError`` for a failed U check (and for the step 1-3 checks in IO_CHECKS)."""
    return ContractError(f"change pair refused at check {name} (U): {reason}")


def _wrap_file_error(name: CheckName, where: str, e: Exception) -> ContractError:
    return u_refusal(name, f"{where}: {e}")


def parse_spec(data: Any, *, where: str = "change pair spec") -> ChangePairSpec:
    """Step 2, ``spec_file``: unknown keys, missing fields, ``lo ≥ hi``, values outside the
    closed vocabularies and a repeated change ``range_id`` are refused (U). The file is read by
    :func:`minegs.eval.change.pair_load.load_spec_file`."""
    if not isinstance(data, dict):
        raise u_refusal("spec_file", f"{where}: expected a mapping at top level")
    try:
        return ChangePairSpec.from_dict(data)
    except (ContractError, ValidationError) as e:
        raise _wrap_file_error("spec_file", where, e) from e


def parse_thresholds(data: Any, *, where: str = "change thresholds") -> ChangeThresholds:
    """Step 2, ``thresholds_file``: ``{}``/partial/misspelt frame gate and non-null
    ``significance`` are refused by name (U)."""
    if not isinstance(data, dict):
        raise u_refusal("thresholds_file", f"{where}: expected a mapping at top level")
    try:
        return ChangeThresholds.from_dict(data)
    except (ContractError, ValidationError) as e:
        raise _wrap_file_error("thresholds_file", where, e) from e


# --------------------------------------------------------------------------------------------
# Gates (§5.2 frame, §5.6 significance)
# --------------------------------------------------------------------------------------------


def _frame_structural_refusals(
    support_ranges_m: Sequence[tuple[float, float]],
    n_support_points_a: int,
    n_support_points_b: int,
    b_to_a: NearestNeighbourStats,
    a_to_b: NearestNeighbourStats,
) -> list[str]:
    """The two refusals that come before any threshold (§4.3, §5.2): no support, no points."""
    if not support_ranges_m:
        return [
            "datum_support_ranges_m is empty: there is nowhere to measure the declared datum, "
            "so frame_gate is refused whatever thresholds say (§5.2)"
        ]
    out = []
    zero = [r for r, n in (("a", n_support_points_a), ("b", n_support_points_b)) if n == 0]
    if zero:
        out.append(
            f"epoch {', '.join(zero)} has 0 init points in the datum support: the identity check "
            "measured nothing there, so frame_gate is refused whatever thresholds say (§5.2)"
        )
    empty_dir = [d for d, s in (("b_to_a", b_to_a), ("a_to_b", a_to_b)) if s.n == 0]
    if empty_dir:
        out.append(f"no nearest-neighbour distances in direction {', '.join(empty_dir)} (n = 0)")
    return out


def frame_gate_verdict(
    *,
    support_ranges_m: Sequence[tuple[float, float]],
    n_support_points_a: int,
    n_support_points_b: int,
    b_to_a: NearestNeighbourStats,
    a_to_b: NearestNeighbourStats,
    thresholds: FrameGateThresholds | None,
) -> GateVerdict:
    """§4.2 frame gate verdict from the measured statistics and the supplied thresholds.

    ``frozen`` only says thresholds with values were supplied. The formula is the contract's
    proposal (§13 #1): the larger p90 and rmse of the two directions against their limits, and
    the smaller support count against the minimum.
    """
    reasons = _frame_structural_refusals(
        support_ranges_m, n_support_points_a, n_support_points_b, b_to_a, a_to_b
    )
    if thresholds is None:
        return GateVerdict(
            frozen=False, passed=False, reasons=[*reasons, NO_FROZEN_FRAME_THRESHOLDS]
        )
    if not reasons:
        # Structural refusals guarantee n > 0 in both directions here, so no statistic is null.
        p90 = max(float(b_to_a.p90_m), float(a_to_b.p90_m))  # type: ignore[arg-type]
        rmse = max(float(b_to_a.rmse_m), float(a_to_b.rmse_m))  # type: ignore[arg-type]
        n_min = min(n_support_points_a, n_support_points_b)
        if not p90 <= thresholds.datum_max_p90_m:
            reasons.append(
                f"max p90 {p90:.6g} m > datum_max_p90_m {thresholds.datum_max_p90_m:g} m"
            )
        if not rmse <= thresholds.datum_max_rmse_m:
            reasons.append(
                f"max rmse {rmse:.6g} m > datum_max_rmse_m {thresholds.datum_max_rmse_m:g} m"
            )
        if not n_min >= thresholds.datum_min_points_per_epoch:
            reasons.append(
                f"min support points {n_min} < datum_min_points_per_epoch "
                f"{thresholds.datum_min_points_per_epoch}"
            )
    return GateVerdict(frozen=True, passed=not reasons, reasons=reasons)


def frame_gate_of(datum_check: DatumCheck, thresholds: FrameGateThresholds | None) -> GateVerdict:
    """:func:`frame_gate_verdict` over a stored ``DatumCheck``'s statistics (its ``gate`` unread)."""
    return frame_gate_verdict(
        support_ranges_m=datum_check.support_ranges_m,
        n_support_points_a=datum_check.n_support_points_a,
        n_support_points_b=datum_check.n_support_points_b,
        b_to_a=datum_check.b_to_a,
        a_to_b=datum_check.a_to_b,
        thresholds=thresholds,
    )


def significance_gate_verdict() -> GateVerdict:
    """The only significance verdict a product path builds in Phase 7: never frozen (§5.6)."""
    return GateVerdict(frozen=False, passed=False, reasons=[SIGNIFICANCE_NOT_DETERMINED])


def significance_record() -> SignificanceRecord:
    """§4.3 ``significance`` as Phase 7 writes it: named estimator, undefined terms, no rule."""
    return SignificanceRecord(rule=None, gate=significance_gate_verdict())


# --------------------------------------------------------------------------------------------
# Derived record blocks
# --------------------------------------------------------------------------------------------

#: ``compare_execution.fingerprint`` minus its dataset-specific entries (dataset hash, depth
#: supervision artifact sha, chunk), keyed by the fingerprint's own names (§5.8).
_METHOD_FIELDS: tuple[tuple[str, str], ...] = (
    ("code", "git_commit"),
    ("docker_digest", "docker_digest"),
    ("backend", "backend"),
    ("profile", "profile"),
    ("expected_trainer_config", "expected_trainer_config_sha256"),
    ("max_steps", "max_steps"),
)


def method_differences(a: ComputeIdentity, b: ComputeIdentity) -> list[str]:
    """§5.8 method identity: every way the two runs are not shown to be the same method."""
    out: list[str] = []
    for key, field in _METHOD_FIELDS:
        va, vb = getattr(a, field), getattr(b, field)
        if canonical_json(va) != canonical_json(vb):
            out.append(f"{key} differs ({va!r} vs {vb!r})")
    for role, c in (("a", a), ("b", b)):
        if c.git_commit == "unknown" or c.git_commit.endswith("-dirty"):
            out.append(f"code of epoch {role} is {c.git_commit!r}: which code ran cannot be shown")
        if c.docker_digest is None:
            out.append(f"epoch {role} records no image digest (a --native run)")
    if a.runner != b.runner:
        out.append(
            f"runner differs ({a.runner!r} vs {b.runner!r}); Local↔RunPod equivalence is not established"
        )
    if a.depth_supervision_used != b.depth_supervision_used:
        out.append(
            "depth supervision used on one epoch only "
            f"(a={a.depth_supervision_used}, b={b.depth_supervision_used})"
        )
    return out


def derive_execution(side_a: EpochSide, side_b: EpochSide) -> PairExecution:
    """§4.3 ``execution``. A run-less epoch: not executed, comparisons undecidable (null)."""
    if side_a.compute is None or side_b.compute is None:
        return PairExecution(
            real_execution=False,
            method_identity_equal=None,
            method_differences=[],
            runner_equal=None,
        )
    diffs = method_differences(side_a.compute, side_b.compute)
    real = all(
        flag
        for s in (side_a, side_b)
        for flag in (s.execution.real_gpu_training, s.execution.real_renderer_execution)
    )
    return PairExecution(
        real_execution=real,
        method_identity_equal=not diffs,
        method_differences=diffs,
        runner_equal=side_a.compute.runner == side_b.compute.runner,
    )


def derive_axis(side_a: EpochSide, side_b: EpochSide) -> PairAxis:
    """§4.3 ``axis``: the common digest, and the supplied-centerline digest only when shared."""
    ca = side_a.shared_inputs.centerline_input_sha256
    cb = side_b.shared_inputs.centerline_input_sha256
    return PairAxis(
        reference_axis_sha256=side_a.reference_axis_sha256,
        centerline_input_sha256=ca if ca is not None and ca == cb else None,
        reference_axis_a=side_a.reference_axis,
        reference_axis_b=side_b.reference_axis,
        frame="TLS_GLOBAL",
    )


def derive_claim(judgement: ChangeJudgement) -> PairClaim:
    return "change_volume" if Claim.CHANGE_VOLUME in judgement.claims else "geometry_diagnostic"


# --------------------------------------------------------------------------------------------
# judge_change
# --------------------------------------------------------------------------------------------


def _passed(name: CheckName, reason: str, evidence: dict[str, Any]) -> Check:
    return Check(name=name, status="pass", reason=reason, evidence=evidence)


def _u(name: CheckName, failures: list[str], ok: str, evidence: dict[str, Any]) -> Check:
    if failures:
        raise u_refusal(name, "; ".join(failures))
    return _passed(name, ok, evidence)


def _check(
    name: CheckName,
    status: CheckStatus,
    reason: str,
    evidence: dict[str, Any] | None = None,
) -> Check:
    return Check(name=name, status=status, reason=reason, evidence=evidence or {})


def _epoch_id(side: EpochSide | PairFacts) -> str:
    assert side.capture_epoch is not None  # epoch_declared ran first
    return side.capture_epoch.id


def _station_index(chainages: np.ndarray, lo: float, hi: float) -> list[int]:
    """Stations inside ``[lo, hi]``, both ends included, ``EPS_M`` slack (coverage's rule)."""
    return [int(i) for i in np.flatnonzero((chainages >= lo - EPS_M) & (chainages <= hi + EPS_M))]


def _closed_overlap(a: tuple[float, float], b: tuple[float, float]) -> bool:
    """Two closed chainage intervals share a point (touching included), ``EPS_M`` slack."""
    return a[0] <= b[1] + EPS_M and b[0] <= a[1] + EPS_M


def _fmt(r: Sequence[float]) -> str:
    return f"[{float(r[0]):g}, {float(r[1]):g}]"


def _digest_value(digest: str) -> str:
    """A hex digest as a value for step 19's membership test: case and surrounding whitespace
    are spelling, not content (``0712AB`` and ``0712ab`` name the same SHA-256)."""
    return digest.strip().lower()


def empty_on_the_grid(r: Sequence[float]) -> bool:
    """``lo`` and ``hi`` within ``EPS_M`` of each other: one station on the grid, not ``lo < hi``.

    The step-8 reading of §4.1 "lo < hi, 공통 격자 station" for a range that passed the float
    ``lo < hi`` of step 2; the same condition ``plan_integration`` refuses (unnamed) as a range
    with nothing to integrate. Step 8 and the measurement layer (which integrates before
    ``judge_change`` runs) share this one predicate.
    """
    return not (float(r[1]) - float(r[0]) > EPS_M)


def admission_checks(a: PairFacts, b: PairFacts, spec: ChangePairSpec) -> list[Check]:
    """§6 steps 4-6 (U): pair identity, admissibility, common axis digest and frame.

    The first failing check raises ``ContractError`` (a reversed capture date too, as
    ``capture_order``); otherwise the passed checks come back in §6 order. The one
    implementation the loader (before it builds the sides) and :func:`judge_change` share.
    """
    sides = (a, b)
    out: list[Check] = []

    # ---- step 4: pair identity
    out.append(
        _u(
            "epoch_declared",
            [
                f"epoch {s.role}'s manifest declares no capture_epoch"
                for s in sides
                if s.capture_epoch is None
            ],
            "both manifests declare capture_epoch",
            {},
        )
    )
    ia, ib = _epoch_id(a), _epoch_id(b)
    fails = [
        f"epoch {s.role} id {_epoch_id(s)!r} is empty or blank"
        for s in sides
        if not _epoch_id(s).strip()
    ]
    if ia == ib:
        fails.append(f"both epochs have capture_epoch.id {ia!r}")
    out.append(
        _u(
            "epoch_ids_distinct",
            fails,
            "capture_epoch ids are non-blank and differ (a label check only)",
            {"epoch_id_a": ia, "epoch_id_b": ib},
        )
    )
    fails = []
    if a.dataset_id == b.dataset_id:
        fails.append(f"both epochs are dataset {a.dataset_id!r}")
    if a.dataset_hash == b.dataset_hash:
        fails.append(f"both epochs have dataset_hash {a.dataset_hash[:12]}")
    out.append(
        _u(
            "dataset_distinct",
            fails,
            "dataset ids and re-derived hashes differ (not evidence of different captures)",
            {"dataset_id_a": a.dataset_id, "dataset_id_b": b.dataset_id},
        )
    )
    raw_a, raw_b = set(a.raw_asset_sha256), set(b.raw_asset_sha256)
    fails = [
        f"epoch {s.role} has no raw digest outside the named shared inputs, so disjointness "
        "would hold vacuously"
        for s, raw in ((a, raw_a), (b, raw_b))
        if not raw
    ]
    shared = sorted(raw_a & raw_b)
    if shared:
        fails.append(
            f"the epochs share raw digest(s) {[d[:12] for d in shared]} outside the named shared "
            "inputs (supplied centerline, camera convention); one capture cannot be two epochs"
        )
    out.append(
        _u(
            "raw_assets_disjoint",
            fails,
            "raw digests are disjoint (a necessary condition, not proof of distinct captures)",
            {"n_raw_a": len(raw_a), "n_raw_b": len(raw_b)},
        )
    )
    fails = []
    for s, inp in ((a, spec.epoch_a), (b, spec.epoch_b)):
        if inp.expected_dataset_id != s.dataset_id:
            fails.append(
                f"spec expects dataset {inp.expected_dataset_id!r} for epoch {s.role}, manifest is "
                f"{s.dataset_id!r}"
            )
        if inp.expected_epoch_id != _epoch_id(s):
            fails.append(
                f"spec expects capture_epoch.id {inp.expected_epoch_id!r} for epoch {s.role}, "
                f"manifest says {_epoch_id(s)!r}"
            )
    out.append(_u("spec_expectations", fails, "spec expectations match both manifests", {}))
    order, why = capture_order(a.capture_epoch.date, b.capture_epoch.date)  # type: ignore[union-attr]
    if order == "reversed":
        raise u_refusal("capture_order", why)

    # ---- step 5: source, scale basis (the AD-5 table admits tls_pose↔tls_pose only), no
    # registration, translation-only T_tls_from_local. From an EpochSide (PairFacts.of_side) the
    # source, scale and registration branches cannot fire: the loader refused them before the
    # side was built, and EpochSide's closed Literals restate it.
    fails = []
    for s in sides:
        if s.source != "tls":
            fails.append(f"epoch {s.role} source is {s.source!r}, not 'tls'")
        if s.scale_basis != "tls_pose":
            fails.append(f"epoch {s.role} scale basis is {s.scale_basis!r}; only tls_pose↔tls_pose")
        if s.has_registration:
            fails.append(
                f"epoch {s.role} carries a registration; registration must be None (an epoch "
                "registered to TLS borrows its scale and pose, §5.2)"
            )
        rot = np.asarray(s.T_tls_from_local, dtype=np.float64)[:3, :3]
        if not np.allclose(rot, np.eye(3), atol=1e-12):
            fails.append(
                f"epoch {s.role} T_tls_from_local has a rotation (translation-only required)"
            )
    out.append(
        _u(
            "source_admissible",
            fails,
            "both epochs are TLS-built, tls_pose, translation-only T_tls_from_local",
            {},
        )
    )

    # ---- step 6 (U part): common axis digest, and CenterlineRef.frame == TLS_GLOBAL on both
    # manifests (from an EpochSide the frame is restated as admitted, PairFacts.of_side)
    fails = []
    if a.reference_axis_sha256 != b.reference_axis_sha256:
        fails.append(
            f"reference_axis_sha256 differs ({a.reference_axis_sha256[:12]} vs "
            f"{b.reference_axis_sha256[:12]}): the sections were cut along different axis files"
        )
    for s in sides:
        if s.centerline_frame != "TLS_GLOBAL":
            fails.append(
                f"epoch {s.role} CenterlineRef.frame is {s.centerline_frame!r}, not 'TLS_GLOBAL'"
            )
    out.append(
        _u(
            "axis_common",
            fails,
            "both section records were cut along the same axis bytes",
            {"reference_axis_sha256": a.reference_axis_sha256},
        )
    )
    return out


def _u_checks(
    a: EpochSide, b: EpochSide, spec: ChangePairSpec, grid_a: EpochGrid, grid_b: EpochGrid
) -> list[Check]:
    """§6 steps 4-9. The first failing U check raises ``ContractError``; nothing is returned."""
    out = admission_checks(PairFacts.of_side(a), PairFacts.of_side(b), spec)

    # ---- step 7: grid identity
    fails = []
    for field in ("interval_m", "thickness_m", "angle_bins"):
        va, vb = getattr(grid_a, field), getattr(grid_b, field)
        if va != vb:
            fails.append(f"{field} differs ({va!r} vs {vb!r})")
    for role, g in (("a", grid_a), ("b", grid_b)):
        if g.frame != "TLS_GLOBAL":
            fails.append(f"epoch {role} series frame is {g.frame!r}, not 'TLS_GLOBAL'")
    ca, cb = np.asarray(grid_a.chainages_m, float), np.asarray(grid_b.chainages_m, float)
    if len(ca) != len(cb):
        fails.append(f"station count differs ({len(ca)} vs {len(cb)})")
    elif len(ca) and not float(np.max(np.abs(ca - cb))) <= EPS_M:
        # ``not ... <=``: a NaN station is not within EPS_M of anything (``nan > EPS_M`` is
        # False and would pass it)
        fails.append(f"station lists differ (max |Δs| {float(np.max(np.abs(ca - cb))):.6g} m)")
    out.append(
        _u(
            "grid_identical",
            fails,
            "interval, thickness, angle bins, frame and station list are identical",
            {
                "interval_m": grid_a.interval_m,
                "thickness_m": grid_a.thickness_m,
                "angle_bins": grid_a.angle_bins,
                "station_count": len(ca),
            },
        )
    )

    # ---- step 8: spec ranges on the common grid
    fails = []
    stations = ca
    extent = f"{stations[0]:g}..{stations[-1]:g} m" if len(stations) else "no stations"
    change = [
        (f"change range {r.range_id!r} {_fmt(r.range_m)}", r.range_m) for r in spec.change_ranges
    ]
    stability = [(f"stability range {_fmt(r)}", r) for r in spec.stability_ranges_m]
    for label, (lo, hi) in [*change, *stability]:
        if empty_on_the_grid((lo, hi)):
            fails.append(
                f"{label}: lo and hi are within EPS_M of each other, so on the common grid it is "
                "one station and not lo < hi (§4.1)"
            )
        off = [
            float(v)
            for v in (lo, hi)
            if not (len(stations) and float(np.min(np.abs(stations - v))) <= EPS_M)
        ]
        if off:
            fails.append(
                f"{label}: boundary {off} is not a station of the common grid ({extent}, every "
                f"{grid_a.interval_m:g} m); boundaries are not snapped"
            )
    members = {
        label: set(_station_index(stations, lo, hi)) for label, (lo, hi) in [*change, *stability]
    }
    pairs = [(change[i], change[j]) for i in range(len(change)) for j in range(i + 1, len(change))]
    pairs += [(c, s) for c in change for s in stability]
    for (la, _), (lb, _) in pairs:
        common = sorted(members[la] & members[lb])
        if common:
            fails.append(
                f"{la} and {lb} share station(s) {[float(stations[i]) for i in common]} (overlap or "
                "touching): a shared station would be integrated into ΔV and enter the noise floor"
            )
    others = [
        *[(f"holdout {_fmt(r)} of epoch a", r) for r in a.holdout_ranges_m],
        *[(f"holdout {_fmt(r)} of epoch b", r) for r in b.holdout_ranges_m],
        *change,
        *stability,
    ]
    for sup in spec.datum_support_ranges_m:
        for label, r in others:
            if _closed_overlap(sup, r):
                fails.append(f"datum support {_fmt(sup)} meets {label} (support must be disjoint)")
    out.append(
        _u(
            "spec_ranges",
            fails,
            "range boundaries are common-grid stations, no station is shared, support is disjoint",
            {
                "n_change_ranges": len(change),
                "n_stability_ranges": len(stability),
                "n_support_ranges": len(spec.datum_support_ranges_m),
            },
        )
    )

    # ---- step 9: distinct points, runs, surfaces
    fails = []
    sa, sb = a.section_source, b.section_source
    if sa.point_sha256 == sb.point_sha256:
        fails.append(f"both sections were cut from the same points ({str(sa.point_sha256)[:12]})")
    for field in ("run_id", "surface_id"):
        va, vb = getattr(sa, field), getattr(sb, field)
        if va is not None and vb is not None and va == vb:
            fails.append(f"both epochs name {field} {va!r}")
    ra, rb = a.reference_point_sha256, b.reference_point_sha256
    if ra is not None and rb is not None and ra == rb:
        fails.append(f"both reference sections were cut from the same points ({ra[:12]})")
    out.append(
        _u(
            "distinct_runs",
            fails,
            "points differ; run and surface ids differ where both are named",
            {},
        )
    )
    return out


def _require_inputs_belong(
    a: EpochSide,
    b: EpochSide,
    judgement_a: Judgement,
    judgement_b: Judgement,
    spec: ChangePairSpec,
    grid: EpochGrid,
    stations: Sequence[StationDelta],
    change_ranges: Sequence[RangeResult],
    stability: StabilityEvidence | None,
    datum_check: DatumCheck,
) -> None:
    """Preconditions, not checks: the measurements must be of this spec's ranges on this grid.

    A judgement over measurements of some other range would be a verdict about the wrong
    tunnel; mismatched inputs are a programming or tampering error and raise ``ContractError``.
    """
    bad: list[str] = []
    for s, j in ((a, judgement_a), (b, judgement_b)):
        mine = [(float(lo), float(hi)) for lo, hi in s.holdout_ranges_m]
        theirs = [(float(lo), float(hi)) for lo, hi in j.holdout_ranges_m]
        if mine != theirs:
            bad.append(f"epoch {s.role} holdout ranges differ from its judgement's")
    st = np.asarray([x.chainage_m for x in stations], float)
    grid_s = np.asarray(grid.chainages_m, float)
    if len(st) != len(grid_s) or (len(st) and not float(np.max(np.abs(st - grid_s))) <= EPS_M):
        bad.append("stations are not the common grid's station list")
    if len(change_ranges) != len(spec.change_ranges):
        bad.append("change range results do not correspond one-to-one to the spec's change ranges")
    else:
        for r, d in zip(change_ranges, spec.change_ranges, strict=True):
            same = (
                r.range_id == d.range_id
                and tuple(map(float, r.range_m)) == tuple(map(float, d.range_m))
                and r.intent == d.intent
                and r.expected_direction == d.expected_direction
            )
            want = [tuple(map(float, d.range_m))]
            for cov in (r.coverage_a, r.coverage_b):
                same = same and [tuple(map(float, x)) for x in cov.requested_intervals_m] == want
            if not same:
                bad.append(
                    f"change range result {r.range_id!r} is not the spec's range {d.range_id!r}"
                )
    spec_stab = [tuple(map(float, r)) for r in spec.stability_ranges_m]
    if stability is None:
        if spec_stab:
            bad.append("the spec declares stability ranges but no stability evidence was given")
    else:
        if [tuple(map(float, r)) for r in stability.ranges_m] != spec_stab:
            bad.append("stability evidence is not over the spec's stability ranges")
        else:
            for r, ca_, cb_ in zip(
                spec_stab, stability.coverage_a, stability.coverage_b, strict=True
            ):
                for cov in (ca_, cb_):
                    if [tuple(map(float, x)) for x in cov.requested_intervals_m] != [r]:
                        bad.append(f"stability coverage is not over {_fmt(r)}")
    if [tuple(map(float, r)) for r in datum_check.support_ranges_m] != [
        tuple(map(float, r)) for r in spec.datum_support_ranges_m
    ]:
        bad.append("datum check support ranges are not the spec's datum_support_ranges_m")
    if datum_check.declaration != spec.datum_declaration:
        bad.append("datum check declaration is not the spec's datum_declaration")
    if bad:
        raise ContractError("judge_change inputs do not belong together: " + "; ".join(bad))


def judge_change(
    side_a: EpochSide,
    side_b: EpochSide,
    *,
    judgement_a: Judgement,
    judgement_b: Judgement,
    spec: ChangePairSpec,
    grid_a: EpochGrid,
    grid_b: EpochGrid,
    stations: Sequence[StationDelta],
    change_ranges: Sequence[RangeResult],
    stability: StabilityEvidence | None,
    datum_check: DatumCheck,
    calibration: Calibration | None,
    frame_gate: GateVerdict,
    significance_gate: GateVerdict,
) -> ChangeJudgement:
    """Judge one epoch pair, purely (AD-2, §6 steps 4-21). No I/O.

    ``judgement_a``/``judgement_b`` are each epoch's unchanged ``judge(manifest)`` output.
    ``calibration`` is ``ChangeThresholds.calibration``, ``None`` when no thresholds were
    supplied. ``frame_gate`` comes from :func:`frame_gate_verdict` and ``significance_gate``
    from :func:`significance_gate_verdict` on every product path.

    U checks raise ``ContractError`` at the first failure (no judgement). Once they all pass,
    every E/P/N check is computed and returned; :func:`enforce_outcome` decides what follows.

    ``registration is None`` (§5.2) and ``CenterlineRef.frame == "TLS_GLOBAL"`` (§5.3) have no
    ``EpochSide`` field (§4.3): the loader enforces them with the same :func:`admission_checks`
    under ``source_admissible`` and ``axis_common`` before it builds the sides, and here they are
    restated as admitted (:meth:`PairFacts.of_side`).
    """
    a, b = side_a, side_b
    if a.role != "a" or b.role != "b":
        raise ContractError("judge_change takes the side with role 'a' first and role 'b' second")
    checks = _u_checks(a, b, spec, grid_a, grid_b)
    _require_inputs_belong(
        a,
        b,
        judgement_a,
        judgement_b,
        spec,
        grid_a,
        stations,
        change_ranges,
        stability,
        datum_check,
    )
    null_roles = [s.role for s in (a, b) if s.compute is None]
    no_run = (
        f"epoch {', '.join(null_roles)} reaches no run (compute=null: raw_cloud section, missing "
        "surface or missing run_dir, §5.4-6)"
    )
    eps: list[Check] = []

    # ---- step 6 (E part): supplied-centerline input witness
    wa = a.shared_inputs.centerline_input_sha256
    wb = b.shared_inputs.centerline_input_sha256
    ev = {"centerline_input_sha256_a": wa, "centerline_input_sha256_b": wb}
    if wa is not None and wa == wb:
        eps.append(
            _check("axis_input_witness", "pass", "the same supplied centerline built both axes", ev)
        )
    else:
        eps.append(
            _check(
                "axis_input_witness",
                "refused",
                "axis not common: the supplied-centerline input digest is not the same on both "
                "epochs; one TLS_GLOBAL axis file must be supplied to both builds (§5.3)",
                ev,
            )
        )

    # ---- step 10: chunk epochs (N), or unknown because run-less (P, non-deciding)
    chunked = [s.role for s in (a, b) if s.compute is not None and s.compute.chunk_bound]
    ev = {"chunk_bound_roles": chunked, "compute_null_roles": null_roles}
    if chunked:
        eps.append(
            _check(
                "chunked",
                "refused",
                f"epoch {', '.join(chunked)} trained as a chunk of a plan (RunRecord.chunk or "
                "legacy chunk_id); chunked change epochs are excluded from Phase 7 (§5.7)",
                ev,
            )
        )
    elif null_roles:
        eps.append(
            _check("chunked", "refused", f"{no_run}; whether it is chunk-bound is unknown", ev)
        )
    else:
        eps.append(_check("chunked", "pass", "neither run is bound to a chunk", ev))

    # ---- step 11: capture order decidable
    order, why = capture_order(a.capture_epoch.date, b.capture_epoch.date)  # type: ignore[union-attr]
    ev = {"capture_parsed_a": a.capture_parsed, "capture_parsed_b": b.capture_parsed}
    eps.append(_check("capture_order", "pass" if order == "ordered" else "undecidable", why, ev))

    # ---- step 12: each epoch's own protocol
    lacking: dict[str, list[str]] = {}
    for s, j in ((a, judgement_a), (b, judgement_b)):
        miss = []
        if Protocol.GEOMETRY_HOLDOUT not in j.protocols:
            miss.append(Protocol.GEOMETRY_HOLDOUT.value)
        if not j.allows(Claim.VOLUME_ACCURACY):
            miss.append(Claim.VOLUME_ACCURACY.value)
        if miss:
            lacking[s.role] = miss
    if lacking:
        eps.append(
            _check(
                "epoch_protocol",
                "refused",
                "judge() of "
                + "; ".join(f"epoch {r} does not give {m}" for r, m in lacking.items())
                + " (each epoch must give geometry_holdout and volume_accuracy, §5.4-1)",
                {"lacking": lacking},
            )
        )
    else:
        eps.append(
            _check(
                "epoch_protocol",
                "pass",
                "both epochs give geometry_holdout and volume_accuracy",
                {},
            )
        )

    # ---- step 13: slab containment in one merged holdout interval per epoch
    s_all = np.asarray(grid_a.chainages_m, float)
    half = grid_a.thickness_m / 2.0
    judged = sorted(
        {
            i
            for lo, hi in [*(r.range_m for r in spec.change_ranges), *spec.stability_ranges_m]
            for i in _station_index(s_all, lo, hi)
        }
    )
    outside: dict[str, list[float]] = {}
    for s in (a, b):
        merged = merge_intervals([(float(lo), float(hi)) for lo, hi in s.holdout_ranges_m])
        bad = [
            float(s_all[i])
            for i in judged
            if not any(
                h0 - EPS_M <= s_all[i] - half and s_all[i] + half <= h1 + EPS_M for h0, h1 in merged
            )
        ]
        if bad:
            outside[s.role] = bad
    ev = {"thickness_m": grid_a.thickness_m, "outside": outside}
    if outside:
        eps.append(
            _check(
                "slab_containment",
                "refused",
                "evaluated over training chainage: the slab [s - t/2, s + t/2] of "
                + "; ".join(f"epoch {r} station(s) {v}" for r, v in outside.items())
                + " is not inside one holdout interval of that epoch (§5.4-2)",
                ev,
            )
        )
    else:
        eps.append(
            _check(
                "slab_containment",
                "pass",
                "every range station's slab lies inside one holdout interval of each epoch",
                ev,
            )
        )

    # ---- step 14: claim evidence of each section record
    # ``is not None``, as the EpochSide validator reads it: an empty refusal is still a refusal
    refusals = {
        s.role: s.claim_evidence_refusal for s in (a, b) if s.claim_evidence_refusal is not None
    }
    if refusals:
        eps.append(
            _check(
                "section_evidence",
                "refused",
                "; ".join(f"epoch {r}: {why}" for r, why in refusals.items()),
                {"refused_roles": sorted(refusals)},
            )
        )
    else:
        eps.append(
            _check("section_evidence", "pass", "both section records carry claim evidence", {})
        )

    # ---- step 15: complete coverage of every declared range in both epochs
    incomplete: list[str] = []
    for r in change_ranges:
        for role, cov in (("a", r.coverage_a), ("b", r.coverage_b)):
            if not cov.complete:
                incomplete.append(
                    f"change range {r.range_id!r} epoch {role} missing {cov.describe_gaps()}"
                )
    if stability is not None:
        for rng, ca_, cb_ in zip(
            stability.ranges_m, stability.coverage_a, stability.coverage_b, strict=True
        ):
            for role, cov in (("a", ca_), ("b", cb_)):
                if not cov.complete:
                    incomplete.append(
                        f"stability range {_fmt(rng)} epoch {role} missing {cov.describe_gaps()}"
                    )
    differenced = any(r.differenced_intervals_m for r in change_ranges)
    ev = {"incomplete": incomplete, "any_change_range_differenced": differenced}
    if incomplete:
        eps.append(
            _check(
                "coverage_complete",
                "refused",
                "coverage incomplete: " + "; ".join(incomplete) + " (no coverage threshold; §5.5)",
                ev,
            )
        )
    else:
        eps.append(_check("coverage_complete", "pass", "every declared range is fully covered", ev))

    # ---- step 16: stability ranges declared
    if spec.stability_ranges_m:
        eps.append(_check("stability_declared", "pass", "stability ranges are declared", {}))
    else:
        eps.append(
            _check(
                "stability_declared",
                "refused",
                "no stability range is declared, so there is no noise floor (§5.6)",
                {},
            )
        )

    # ---- step 17: frame gate (no support / no points first, then frozen, then verdict)
    structural = _frame_structural_refusals(
        spec.datum_support_ranges_m,
        datum_check.n_support_points_a,
        datum_check.n_support_points_b,
        datum_check.b_to_a,
        datum_check.a_to_b,
    )
    ev = {"frozen": frame_gate.frozen, "passed": frame_gate.passed}
    if structural:
        eps.append(_check("frame_gate", "refused", "; ".join(structural), ev))
    elif not frame_gate.frozen:
        eps.append(_check("frame_gate", "undecidable", NO_FROZEN_FRAME_THRESHOLDS, ev))
    elif frame_gate.passed:
        eps.append(_check("frame_gate", "pass", "the frozen frame gate passed", ev))
    else:
        eps.append(
            _check(
                "frame_gate",
                "refused",
                "; ".join(frame_gate.reasons) or "the frozen frame gate did not pass",
                ev,
            )
        )

    # ---- step 18: significance gate
    ev = {"frozen": significance_gate.frozen, "passed": significance_gate.passed}
    if not significance_gate.frozen:
        eps.append(
            _check(
                "significance_gate",
                "undecidable",
                "; ".join(significance_gate.reasons) or SIGNIFICANCE_NOT_DETERMINED,
                ev,
            )
        )
    elif significance_gate.passed:
        eps.append(_check("significance_gate", "pass", "the frozen significance gate passed", ev))
    else:
        eps.append(
            _check(
                "significance_gate",
                "refused",
                "; ".join(significance_gate.reasons) or "the frozen significance gate did not pass",
                ev,
            )
        )

    # ---- step 19: calibration epochs are not claim data
    if calibration is None:
        eps.append(
            _check(
                "calibration_excluded",
                "undecidable",
                "no thresholds were supplied, so there is no calibration list to exclude this "
                "pair's epochs from (§4.2)",
                {"calibration_supplied": False},
            )
        )
    else:
        # Digests are compared as values, not spellings: hex SHA-256 is the same digest in upper
        # case (PowerShell's Get-FileHash prints it so) or with stray whitespace, and an
        # exact-string match would pass an epoch the calibration list names (fail open).
        cal_raw = {_digest_value(d) for d in calibration.raw_asset_sha256}
        cal_hash = {_digest_value(d) for d in calibration.dataset_hashes}
        raw_hits = {}
        for s in (a, b):
            hit = sorted(d for d in set(s.raw_asset_sha256) if _digest_value(d) in cal_raw)
            if hit:
                raw_hits[s.role] = hit
        hash_hits = [s.role for s in (a, b) if _digest_value(s.dataset_hash) in cal_hash]
        ev = {"calibration_supplied": True, "raw_hits": raw_hits, "dataset_hash_hits": hash_hits}
        if raw_hits or hash_hits:
            named = sorted(set(raw_hits) | set(hash_hits))
            eps.append(
                _check(
                    "calibration_excluded",
                    "refused",
                    f"epoch {', '.join(named)} belongs to the calibration pair the thresholds "
                    "were frozen on (raw digest or dataset hash); calibration data is not claim "
                    "data (§5.6)",
                    ev,
                )
            )
        else:
            eps.append(
                _check(
                    "calibration_excluded", "pass", "neither epoch is in the calibration pair", ev
                )
            )

    # ---- step 20: method identity and runner
    if null_roles:
        eps.append(
            _check(
                "method_identity",
                "refused",
                f"{no_run}; method identity cannot be judged",
                {"compute_null_roles": null_roles, "differences": []},
            )
        )
    else:
        diffs = method_differences(a.compute, b.compute)  # type: ignore[arg-type]
        ev = {"compute_null_roles": [], "differences": diffs}
        if diffs:
            eps.append(_check("method_identity", "refused", "; ".join(diffs), ev))
        else:
            eps.append(
                _check("method_identity", "pass", "same method, clean code, same pinned image", ev)
            )

    # ---- step 21: real execution flags on both epochs
    if null_roles:
        eps.append(
            _check(
                "real_execution",
                "refused",
                f"{no_run}; there is no execution to show",
                {"compute_null_roles": null_roles, "false_flags": []},
            )
        )
    else:
        false_flags = [
            f"epoch {s.role} {flag}"
            for s in (a, b)
            for flag, value in (
                ("real_gpu_training", s.execution.real_gpu_training),
                ("real_renderer_execution", s.execution.real_renderer_execution),
            )
            if not value
        ]
        ev = {"compute_null_roles": [], "false_flags": false_flags}
        if false_flags:
            eps.append(
                _check(
                    "real_execution",
                    "refused",
                    "not shown to have executed for real: " + ", ".join(false_flags) + " is false",
                    ev,
                )
            )
        else:
            eps.append(
                _check("real_execution", "pass", "both epochs trained and rendered for real", ev)
            )

    by_name = {c.name: c for c in [*checks, *eps]}
    ordered = [by_name[n] for n in PAIR_CHECK_ORDER]
    granted = all(c.status == "pass" for c in ordered)
    return ChangeJudgement(
        per_epoch=PerEpochJudgements(a=judgement_a, b=judgement_b),
        checks=ordered,
        protocols=[Protocol.CHANGE] if granted else [],
        claims=[Claim.CHANGE_VOLUME] if granted else [Claim.GEOMETRY_DIAGNOSTIC],
        refusals=[refusal_line(c) for c in ordered if c.status != "pass"],
    )


# --------------------------------------------------------------------------------------------
# Outcome (§6 class table)
# --------------------------------------------------------------------------------------------


def check_class(check: Check) -> CheckClass:
    """The §6 class of a check; ``chunked`` is N only when a reached run is chunk-bound."""
    if check.name == "chunked":
        return "N" if check.evidence.get("chunk_bound_roles") else "P"
    return CHECK_CLASS[check.name]


def decides_class(check: Check) -> bool:
    """Whether a refused check may decide the exception class (§6 "run 이 없는 epoch").

    A run-dependent check refused only because an epoch reaches no run does not; a chunk-bound
    reached run still does (N).
    """
    if check.name not in RUN_DEPENDENT_CHECKS:
        return True
    if check.name == "chunked" and check.evidence.get("chunk_bound_roles"):
        return True
    return not check.evidence.get("compute_null_roles")


def _listing(judgement: ChangeJudgement, head: str) -> str:
    return f"{head}. Refusals: " + " | ".join(judgement.refusals)


def enforce_outcome(judgement: ChangeJudgement, *, diagnostic: bool) -> None:
    """Raise what the §6 class table says, or return when a record may be written.

    * Every check passes: return (claim ``change_volume``; unreachable on a product path).
    * ``diagnostic``: return (a ``geometry_diagnostic`` record), except when no declared change
      range has a single differenced segment — then ``ContractError`` and no record (§5.5).
    * Otherwise the first refused check in §6 order that decides the class — run-dependent
      checks refused only for a run-less epoch are skipped — raises ``ContractError`` (E),
      ``ProtocolViolation`` (P) or the fixed §5.7 ``NotYetImplementedError`` (N). E and P
      messages list every refusal; the N message is fixed, so the refusals are seen in a
      ``--diagnostic`` record.
    """
    refused = [c for c in judgement.checks if c.status != "pass"]
    if not refused:
        return
    if diagnostic:
        cov = judgement.check("coverage_complete")
        if not cov.evidence.get("any_change_range_differenced", False):
            raise ContractError(
                _listing(
                    judgement,
                    "change pair refused at check coverage_complete (E): no declared change range "
                    "has a single differenced segment, so even a diagnostic record would carry no "
                    "difference (docs/PHASE7_CONTRACT.md §5.5)",
                )
            )
        return
    deciding = [c for c in refused if decides_class(c)]
    if not deciding:
        # Unreachable while EpochSide keeps its invariant (a run-less epoch's section evidence is
        # refused, which is E). Fail closed with the class those refusals carry.
        raise ProtocolViolation(_listing(judgement, "change pair: no claim (P)"))
    first = deciding[0]
    cls = check_class(first)
    if cls == "N":
        raise NotYetImplementedError(CHUNK_NYI_WHAT, CHUNK_NYI_PHASE)
    head = f"change pair refused at check {first.name} ({cls})"
    if cls == "P":
        raise ProtocolViolation(_listing(judgement, head + ": no change_volume claim"))
    raise ContractError(_listing(judgement, head))


# --------------------------------------------------------------------------------------------
# check_change_record (§4.3)
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class JudgeInputs:
    """Everything :func:`judge_change` takes except the calibration list and the gate verdicts.

    :meth:`judge_product` is the one place a product path (``evaluate_change_pair`` and the CLI
    over it, ``check_change_record``) turns these into a judgement: the calibration list and the
    frame verdict come from the supplied thresholds, the significance verdict from
    :func:`significance_gate_verdict`. It accepts no verdict from its caller, so nothing on that
    path can inject a frozen gate.
    """

    side_a: EpochSide
    side_b: EpochSide
    judgement_a: Judgement
    judgement_b: Judgement
    spec: ChangePairSpec
    grid_a: EpochGrid
    grid_b: EpochGrid
    stations: tuple[StationDelta, ...]
    change_ranges: tuple[RangeResult, ...]
    stability: StabilityEvidence | None
    datum_check: DatumCheck

    def judge(
        self,
        *,
        calibration: Calibration | None,
        frame_gate: GateVerdict,
        significance_gate: GateVerdict,
    ) -> ChangeJudgement:
        return judge_change(
            self.side_a,
            self.side_b,
            judgement_a=self.judgement_a,
            judgement_b=self.judgement_b,
            spec=self.spec,
            grid_a=self.grid_a,
            grid_b=self.grid_b,
            stations=self.stations,
            change_ranges=self.change_ranges,
            stability=self.stability,
            datum_check=self.datum_check,
            calibration=calibration,
            frame_gate=frame_gate,
            significance_gate=significance_gate,
        )

    def judge_product(self, thresholds: ChangeThresholds | None) -> ProductJudgement:
        """The product-path judgement: verdicts derived here, never supplied (§5.6)."""
        frame = frame_gate_of(self.datum_check, thresholds.frame_gate if thresholds else None)
        significance = significance_record()
        judgement = self.judge(
            calibration=thresholds.calibration if thresholds else None,
            frame_gate=frame,
            significance_gate=significance.gate,
        )
        return ProductJudgement(judgement=judgement, frame_gate=frame, significance=significance)


@dataclass(frozen=True)
class ProductJudgement:
    """A product-path judgement and the two derived blocks a record stores beside it."""

    judgement: ChangeJudgement
    #: Goes into ``DatumCheck.gate``.
    frame_gate: GateVerdict
    #: Goes into ``ChangePairRecord.significance``.
    significance: SignificanceRecord


def recorded_judge_inputs(record: ChangePairRecord) -> JudgeInputs:
    """The ``judge_change`` inputs exactly as the record itself stores them.

    Both epochs' grids are the record's one ``grid`` with its stations' chainages, so the record's
    grid must be its stations' grid. This is what a record *says*; :func:`check_change_record`
    does not judge it, it judges what re-opening the artifacts gives
    (:func:`minegs.eval.change.pair_eval.reopen_record`) after refusing any stored value that
    differs from it. On its own it serves :func:`rederive_record` over in-memory records (the
    pure tests), which have no artifacts to re-open.
    """
    if not record.stations:
        raise ContractError(f"change record {record.change_id} stores no stations")
    g = record.grid
    chain = tuple(float(s.chainage_m) for s in record.stations)
    if (g.station_count, g.first_station_m, g.last_station_m) != (len(chain), chain[0], chain[-1]):
        raise ContractError(
            f"change record {record.change_id}: grid (station_count {g.station_count}, "
            f"{g.first_station_m:g}..{g.last_station_m:g} m) is not its stations' grid"
        )
    grid = EpochGrid(
        interval_m=g.interval_m,
        thickness_m=g.thickness_m,
        angle_bins=g.angle_bins,
        frame=record.axis.frame,
        chainages_m=chain,
    )
    return JudgeInputs(
        side_a=record.epoch_a,
        side_b=record.epoch_b,
        judgement_a=record.judgement.per_epoch.a,
        judgement_b=record.judgement.per_epoch.b,
        spec=record.spec,
        grid_a=grid,
        grid_b=grid,
        stations=tuple(record.stations),
        change_ranges=tuple(record.change_ranges),
        stability=record.stability,
        datum_check=record.datum_check,
    )


def _dump(v: Any) -> Any:
    return v.model_dump(mode="json") if isinstance(v, BaseModel) else v


def _same(record: ChangePairRecord, what: str, derived: Any, stored: Any) -> None:
    if _dump(derived) != _dump(stored):
        raise ContractError(
            f"change record {record.change_id}: stored {what} does not follow from its evidence "
            f"and thresholds (re-derived {_dump(derived)!r}, stored {_dump(stored)!r})"
        )


def rederive_record(record: ChangePairRecord, inputs: JudgeInputs) -> ProductJudgement:
    """Re-derive a record's conclusions from *inputs* and the stored thresholds (§4.3, last bullet).

    The frame gate verdict (no support or no points refused before anything, then unfrozen
    undecidable, then the formula), the significance block (never frozen in Phase 7), then
    ``judge_change`` through :meth:`JudgeInputs.judge_product` — the product path's one verdict
    path; the checks, protocols, claims, refusals, claim, ``order_basis``, ``execution``,
    ``axis`` and ``maturity`` must all come back exactly (JSON form). A stored threshold edit
    that changes no re-derived verdict is not caught (§4.3).

    Last, the §6 outcome is re-derived too: the judgement goes through :func:`enforce_outcome` in
    ``--diagnostic`` mode (every Phase 7 record is a diagnostic one; an all-pass judgement
    returns). A judgement for which the evaluator would write no record — no declared change
    range has a single differenced segment (§5.5, §7 ``coverage_complete``) — means the record
    could not have been written, and it is refused.

    This is the second half of :func:`check_change_record`, which calls it with the inputs
    re-opened from the artifacts. Called with :func:`recorded_judge_inputs` it re-derives the
    conclusions from what the record itself stores and opens no file: that is not a check of
    the record (C1's scope, kept for the pure tests).
    """
    thresholds = record.thresholds
    try:
        product = inputs.judge_product(thresholds)
    except ContractError as e:
        raise ContractError(
            f"change record {record.change_id}: its stored evidence does not pass judge_change: {e}"
        ) from e
    _same(record, "datum_check.gate", product.frame_gate, record.datum_check.gate)
    _same(record, "significance", product.significance, record.significance)
    _same(record, "judgement", product.judgement, record.judgement)
    _same(record, "claim", derive_claim(product.judgement), record.claim)
    _same(record, "order_basis", derive_order_basis(product.judgement), record.order_basis)
    _same(record, "execution", derive_execution(inputs.side_a, inputs.side_b), record.execution)
    _same(record, "axis", derive_axis(inputs.side_a, inputs.side_b), record.axis)
    _same(
        record,
        "maturity",
        derive_maturity(thresholds.thresholds_id if thresholds else None),
        record.maturity,
    )
    try:
        enforce_outcome(product.judgement, diagnostic=True)
    except ContractError as e:
        raise ContractError(
            f"change record {record.change_id} could not have been written: {e}"
        ) from e
    return product


def check_change_record(record: ChangePairRecord) -> None:
    """Refuse a change record unless its artifacts, measurements and conclusions re-derive (§4.3).

    1. The record's grid must be its stations' grid (:func:`recorded_judge_inputs`).
    2. Every artifact it rests on is re-opened from the record alone — ``record.spec`` stores the
       spec's paths resolved to absolute ones (§4.1) — and every measurement is recomputed:
       :func:`minegs.eval.change.pair_eval.reopen_record`. Both dataset hashes are re-derived and
       both manifests re-read (``judge()``, identity, frame checks), each ``build_config.json``'s
       ``config_hash`` re-derived, both section records re-read from the record's paths and
       checked against their datasets with the surface re-cut for the claim evidence; an epoch
       that reaches its run has ``run.json`` re-read (``check_run``, the compute identity,
       ``real_gpu_evidence``) and its e2e report bound again by content (its digest is not
       compared, §4.4). The spec and thresholds files are not re-opened. Stations, change ranges,
       stability and the DatumCheck statistics are recomputed from the re-read section records and
       the re-hashed ``init_points.ply`` and must equal the stored values exactly, so an edited
       ΔA, ΔV or DatumCheck statistic is refused whether or not it would change a verdict.
    3. On those re-opened inputs the conclusions are re-derived (:func:`rederive_record`): gates,
       judgement, claim, ``order_basis``, ``execution``, ``axis``, ``maturity`` and the §6 outcome.
    4. The notes and the provenance's config digest and parents are derived again.

    An artifact that cannot be re-opened, or any difference, is a ``ContractError``. Not
    recomputed (the limits): ``diagnostics`` (reference change, radial Δr — not claim or gate
    evidence), the e2e report digest, the writing commit and time.
    """
    from minegs.eval.change import pair_eval  # imports this module; resolved at call time

    recorded_judge_inputs(record)
    reopened = pair_eval.reopen_record(record)
    product = rederive_record(record, reopened.inputs)
    pair_eval.check_derived_lines(record, reopened, product)
