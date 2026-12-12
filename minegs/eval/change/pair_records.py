"""Records of the Phase 7 epoch-pair evaluator (docs/PHASE7_CONTRACT.md §4.1-§4.3).

The public home of these models is :mod:`minegs.eval.change.pair`, which re-exports every name
here; this module only keeps the schema apart from the judgement so neither file is a wall.

Three files, three ``VersionedModel`` records: the operator's :class:`ChangePairSpec` (written
before the result), the PO's :class:`ChangeThresholds` (never stored in the repository) and the
result :class:`ChangePairRecord` (``DIR/change_pair.json``, write-once). Every block nested in
them is a strict model (``extra="forbid"``), and every value a record states *about itself* —
a summary of numbers it also stores, the claim that follows from its checks, its maturity line —
is checked against what it is derived from when the record is built or read back. A field that
can disagree with its own evidence is a label, and the evaluator does not write labels.

What this module does not do is judge. The checks, the gate verdicts and the claim are worked
out by :func:`minegs.eval.change.pair.judge_change` and re-derived by
:func:`minegs.eval.change.pair.check_change_record`; the validators here only refuse a record
whose conclusions do not follow from the conclusions' own inputs (claim ⇔ checks, maturity ⇔
thresholds, statistics ⇔ the raw values beside them).
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Annotated, Any, ClassVar, Literal, get_args

import numpy as np
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

from minegs.core.config import VersionedModel, config_hash
from minegs.core.errors import ContractError
from minegs.core.provenance import ProvenanceRecord
from minegs.dataset.build_config import SourceFrameMode
from minegs.eval.protocol import Claim, Judgement, Protocol
from minegs.eval.sections.models import SectionSource
from minegs.eval.volume.coverage import CoverageReport, Interval

__all__ = [
    "CHANGE_PAIR_FILE",
    "CHECK_CLASS",
    "CHUNK_NYI_PHASE",
    "CHUNK_NYI_WHAT",
    "CONDITIONING_FRAME",
    "DATUM_MODE",
    "FRAME_GATE_NAMES",
    "IO_CHECKS",
    "PAIR_CHECKS",
    "PAIR_CHECK_ORDER",
    "RADIAL_DELTA_LABEL",
    "REFERENCE_CHANGE_LABEL",
    "RUN_DEPENDENT_CHECKS",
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
    "EpochInput",
    "EpochSide",
    "FrameGateThresholds",
    "GateVerdict",
    "NearestNeighbourStats",
    "PairAxis",
    "PairClaim",
    "PairExecution",
    "PairGrid",
    "PerEpochJudgements",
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
    "canonical_capture",
    "capture_order",
    "declaration_sha256",
    "derive_maturity",
    "derive_order_basis",
    "observed_sign_of",
    "parse_capture_date",
    "refusal_line",
    "sign_consistent_of",
    "stability_summary",
]

# --------------------------------------------------------------------------------------------
# Closed vocabularies (§4.3, §6, §7)
# --------------------------------------------------------------------------------------------

#: Every check name docs/PHASE7_CONTRACT.md §6/§7 uses. The first seven are owned by the I/O
#: steps 1-3 (write-once output, spec/threshold file, per-epoch load) and are raised as
#: ``ContractError`` before :func:`~minegs.eval.change.pair.judge_change` runs; they never appear
#: in a stored :class:`Check`. The rest are the steps 4-21 ``judge_change`` evaluates.
CheckName = Literal[
    "output_write_once",
    "spec_file",
    "thresholds_file",
    "build_config_verified",
    "section_record",
    "run_binding",
    "e2e_report_binding",
    "epoch_declared",
    "epoch_ids_distinct",
    "dataset_distinct",
    "raw_assets_disjoint",
    "spec_expectations",
    "capture_order",
    "source_admissible",
    "axis_common",
    "axis_input_witness",
    "grid_identical",
    "spec_ranges",
    "distinct_runs",
    "chunked",
    "epoch_protocol",
    "slab_containment",
    "section_evidence",
    "coverage_complete",
    "stability_declared",
    "frame_gate",
    "significance_gate",
    "calibration_excluded",
    "method_identity",
    "real_execution",
]
#: ``undecidable`` counts as refused (§4.3): undecidable is not pass.
CheckStatus = Literal["pass", "refused", "undecidable"]
#: The exception class a refused check maps to (§6 table): U/E ``ContractError``,
#: P ``ProtocolViolation``, N ``NotYetImplementedError``.
CheckClass = Literal["U", "E", "P", "N"]
PairClaim = Literal["change_volume", "geometry_diagnostic"]

#: Steps 1-3 of §6 and the check each owns (I/O, C2/C3). Listed so callers name refusals with
#: the same closed vocabulary; ``judge_change`` never evaluates them.
IO_CHECKS: tuple[tuple[int, CheckName], ...] = (
    (1, "output_write_once"),
    (2, "spec_file"),
    (2, "thresholds_file"),
    (3, "build_config_verified"),
    (3, "section_record"),
    (3, "run_binding"),
    (3, "e2e_report_binding"),
)

#: Steps 4-21 of §6, in the order ``judge_change`` evaluates them and a record stores them,
#: with each check's class. ``capture_order`` has two parts: a reversed date is a U refusal at
#: step 4 (raised there, never stored); the stored check is the step-11 P part (order
#: undecidable). ``chunked`` is N, except that a refusal caused only by a run-less epoch is P and
#: does not decide the exception class (§6 "run 이 없는 epoch").
PAIR_CHECKS: tuple[tuple[int, CheckName, CheckClass], ...] = (
    (4, "epoch_declared", "U"),
    (4, "epoch_ids_distinct", "U"),
    (4, "dataset_distinct", "U"),
    (4, "raw_assets_disjoint", "U"),
    (4, "spec_expectations", "U"),
    (5, "source_admissible", "U"),
    (6, "axis_common", "U"),
    (6, "axis_input_witness", "E"),
    (7, "grid_identical", "U"),
    (8, "spec_ranges", "U"),
    (9, "distinct_runs", "U"),
    (10, "chunked", "N"),
    (11, "capture_order", "P"),
    (12, "epoch_protocol", "P"),
    (13, "slab_containment", "P"),
    (14, "section_evidence", "E"),
    (15, "coverage_complete", "E"),
    (16, "stability_declared", "P"),
    (17, "frame_gate", "P"),
    (18, "significance_gate", "P"),
    (19, "calibration_excluded", "P"),
    (20, "method_identity", "P"),
    (21, "real_execution", "P"),
)
PAIR_CHECK_ORDER: tuple[CheckName, ...] = tuple(name for _, name, _ in PAIR_CHECKS)
CHECK_CLASS: dict[str, CheckClass] = {name: cls for _, name, cls in PAIR_CHECKS}
#: The checks that need a run; refused (P) when either epoch could not reach one (§5.4-6).
RUN_DEPENDENT_CHECKS: tuple[CheckName, ...] = ("chunked", "method_identity", "real_execution")

_ALL_NAMES = {n for _, n in IO_CHECKS} | set(PAIR_CHECK_ORDER)
if set(get_args(CheckName)) != _ALL_NAMES or len(PAIR_CHECK_ORDER) != len(set(PAIR_CHECK_ORDER)):
    raise ImportError(
        "PAIR_CHECKS/IO_CHECKS do not cover CheckName exactly once"
    )  # pragma: no cover

CHANGE_PAIR_FILE = "change_pair.json"
SIGN_CONVENTION = "delta = epoch_b - epoch_a; positive = epoch_b encloses more"
DATUM_MODE = "declared_shared_datum_identity_check"
CONDITIONING_FRAME = "LOCAL_METRIC of epoch_a"
STABILITY_ESTIMATOR = "stable_range_empirical_v1"
#: §4.3 / §5.2: what the datum identity check cannot see. Constants, not findings.
UNOBSERVABLE: tuple[str, ...] = (
    "translation along a uniform tunnel axis",
    "rotation about the axis",
)
#: §5.6: uncertainty terms with no model in Phase 7, named so none of them is read as 0.
UNDEFINED_TERMS: tuple[str, ...] = (
    "frame_error_propagation",
    "tls_instrument_model",
    "inter_station_correlation",
)
#: §4.2: the frame gate's three names. All required; the names and formula are a proposal the
#: PO confirms (§13 #1).
FRAME_GATE_NAMES: tuple[str, ...] = (
    "datum_max_p90_m",
    "datum_max_rmse_m",
    "datum_min_points_per_epoch",
)
REFERENCE_CHANGE_LABEL = "unbound reference"
RADIAL_DELTA_LABEL = "radial about the axis, not wall-normal"
#: §5.7: the fixed ``NotYetImplementedError`` arguments for a chunk-bound epoch.
CHUNK_NYI_WHAT = "chunked change epochs"
CHUNK_NYI_PHASE = "TBD; excluded from Phase 7 (docs/PHASE7_CONTRACT.md §13 #9)"

IntentLiteral = Literal["excavation", "convergence", "support_installation", "unknown"]
DirectionLiteral = Literal["increase", "decrease", "none", "unknown"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _not_a_boolean(v: Any) -> Any:
    """Strict float refuses Python's ``bool`` but reads any object with ``__float__``, numpy's
    ``bool_`` included: a boolean is not a range bound whatever type carries it."""
    if isinstance(v, (bool, np.bool_)):
        raise ValueError(f"a boolean is not a range bound, got {v!r}")
    return v


#: A range bound of the spec (§4.1, PO decision 2026-12-13): a finite number only. A boolean
#: (``true`` would read as 1.0), a string (``"24"`` as 24.0) and an infinite bound are refused at
#: ``spec_file`` (U) by the model, before any grid is known. An integer is a number and is kept.
_FiniteBound = Annotated[
    float, BeforeValidator(_not_a_boolean), Field(strict=True, allow_inf_nan=False)
]


def _check_interval(r: tuple[float, float], what: str) -> None:
    lo, hi = float(r[0]), float(r[1])
    if not lo < hi:
        raise ValueError(f"{what} must be [lo, hi] with lo < hi, got [{lo:g}, {hi:g}]")


# --------------------------------------------------------------------------------------------
# Capture dates (§5.1-6)
# --------------------------------------------------------------------------------------------

_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
# Extended-format ISO 8601 datetime: ``YYYY-MM-DD`` then ``T`` or a space, then ``HH``, ``HH:MM``,
# ``HH:MM:SS`` or ``HH:MM:SS.f`` with 1-6 fraction digits, then optionally ``Z`` or ``±HH:MM``.
# The match is rebuilt into the one full form (``HH:MM:SS.ffffff``) before
# ``datetime.fromisoformat`` sees it, so every interpreter from Python 3.10 to 3.12 reads it the
# same way; right-padding the fraction to 6 digits is exact. Anything else (more than 6
# fraction digits, a basic-format offset such as ``+0900``, a comma decimal sign, basic-format,
# ordinal or week dates) is "unparseable" on every interpreter rather than parseable on some.
_DATETIME_RE = re.compile(
    r"(\d{4}-\d{2}-\d{2})[T ](\d{2})(?::(\d{2})(?::(\d{2})(?:\.(\d{1,6}))?)?)?(Z|[+-]\d{2}:\d{2})?"
)


def parse_capture_date(text: str | None) -> date | datetime | None:
    """An ISO 8601 date (``YYYY-MM-DD``) or datetime, or ``None`` when absent or unparseable.

    Not stripped, not guessed: ``"yesterday"`` and ``" 2026-01-01"`` are unparseable, and an
    unparseable date makes the order undecidable (a P refusal), never a default. The accepted
    datetime grammar is the one in ``_DATETIME_RE``'s comment.
    """
    if text is None:
        return None
    try:
        if _DATE_RE.fullmatch(text):
            return date.fromisoformat(text)
        m = _DATETIME_RE.fullmatch(text)
        if m:
            day, hh, mm, ss, frac, tz = m.groups()
            tz = "+00:00" if tz == "Z" else (tz or "")
            clock = f"{hh}:{mm or '00'}:{ss or '00'}.{(frac or '').ljust(6, '0')}"
            return datetime.fromisoformat(f"{day}T{clock}{tz}")
    except ValueError:
        return None
    return None


def canonical_capture(text: str | None) -> str | None:
    """``EpochSide.capture_parsed``: the parsed date's ISO form, or ``None``."""
    v = parse_capture_date(text)
    return None if v is None else v.isoformat()


def capture_order(
    date_a: str | None, date_b: str | None
) -> tuple[Literal["ordered", "reversed", "undecidable"], str]:
    """§5.1-6. ``ordered`` only when A is strictly earlier than B.

    Date-only on either side compares calendar dates (a datetime contributes its own date);
    two datetimes compare only naive with naive or aware with aware. Missing, unparseable,
    equal and naive/aware-mixed are ``undecidable``; a later A is ``reversed`` (a U refusal,
    never swapped).
    """
    pa, pb = parse_capture_date(date_a), parse_capture_date(date_b)
    missing = [r for r, raw in (("a", date_a), ("b", date_b)) if raw is None]
    if missing:
        return "undecidable", f"capture_epoch.date missing for epoch {', '.join(missing)}"
    bad = [r for r, v in (("a", pa), ("b", pb)) if v is None]
    if bad:
        return "undecidable", (
            f"capture_epoch.date of epoch {', '.join(bad)} is not an ISO 8601 date or datetime "
            f"(a={date_a!r}, b={date_b!r})"
        )
    assert pa is not None and pb is not None
    if not isinstance(pa, datetime) or not isinstance(pb, datetime):
        ka = pa.date() if isinstance(pa, datetime) else pa
        kb = pb.date() if isinstance(pb, datetime) else pb
        unit = "calendar date (at least one side is date-only)"
    else:
        if (pa.tzinfo is None) != (pb.tzinfo is None):
            return "undecidable", (
                f"one capture datetime is naive and the other is aware ({date_a!r}, {date_b!r}); "
                "they cannot be ordered"
            )
        ka, kb = pa, pb
        unit = "datetime"
    if ka == kb:
        return "undecidable", f"capture dates tie by {unit} ({date_a!r}, {date_b!r})"
    if ka > kb:
        return "reversed", (
            f"epoch_a ({date_a!r}) is later than epoch_b ({date_b!r}) by {unit}; the pair is "
            "not swapped silently, declare A as the earlier epoch"
        )
    return "ordered", f"epoch_a ({date_a!r}) precedes epoch_b ({date_b!r}) by {unit}"


# --------------------------------------------------------------------------------------------
# §4.1 ChangePairSpec
# --------------------------------------------------------------------------------------------


class EpochInput(_Strict):
    """One epoch as the spec names it. Relative paths resolve against the spec file's directory."""

    dataset_dir: str
    expected_dataset_id: str
    expected_epoch_id: str
    sections: str
    reference_sections: str | None = None
    e2e_report: str | None = None


class DeclaredRange(_Strict):
    range_id: str
    range_m: tuple[_FiniteBound, _FiniteBound]
    #: Report only (§13 #7).
    intent: IntentLiteral
    #: Report only.
    expected_direction: DirectionLiteral

    @model_validator(mode="after")
    def _ordered(self) -> DeclaredRange:
        _check_interval(self.range_m, f"change range {self.range_id!r}")
        return self


class DatumDeclaration(_Strict):
    """The operator's statement that both epochs share a datum. Recorded, digested, not evidence."""

    statement: str = Field(min_length=1)
    reference: str | None = None


class ChangePairSpec(VersionedModel):
    """§4.1: the pair, declared before the result."""

    SCHEMA_VERSION: ClassVar[str] = "1.0"

    spec_id: str = Field(min_length=1)
    declared_at: str
    epoch_a: EpochInput
    epoch_b: EpochInput
    change_ranges: list[DeclaredRange] = Field(min_length=1)
    stability_ranges_m: list[tuple[_FiniteBound, _FiniteBound]] = Field(default_factory=list)
    datum_support_ranges_m: list[tuple[_FiniteBound, _FiniteBound]] = Field(default_factory=list)
    datum_declaration: DatumDeclaration
    thresholds: str | None = None

    @model_validator(mode="after")
    def _ranges_ordered(self) -> ChangePairSpec:
        # PO decision 2026-12-12 (contract §4.1): a repeated change range_id is a spec_file
        # refusal (U).
        ids = [r.range_id for r in self.change_ranges]
        dup = sorted({i for i in ids if ids.count(i) > 1})
        if dup:
            raise ValueError(
                f"change range ids must be unique; repeated: {', '.join(map(repr, dup))}"
            )
        for r in self.stability_ranges_m:
            _check_interval(r, "stability range")
        for r in self.datum_support_ranges_m:
            _check_interval(r, "datum support range")
        return self


# --------------------------------------------------------------------------------------------
# §4.2 ChangeThresholds
# --------------------------------------------------------------------------------------------


class FrameGateThresholds(_Strict):
    """Strict numbers: a boolean or a string is not a limit, and ``inf`` admits everything."""

    datum_max_p90_m: float = Field(gt=0, strict=True, allow_inf_nan=False)
    datum_max_rmse_m: float = Field(gt=0, strict=True, allow_inf_nan=False)
    datum_min_points_per_epoch: int = Field(gt=0, strict=True)


class Calibration(_Strict):
    """The pilot pair the values were frozen on. Its epochs are not claim data (§5.6)."""

    change_ids: list[str] = Field(min_length=1)
    dataset_hashes: list[str]
    raw_asset_sha256: list[str] = Field(min_length=1)


class ChangeThresholds(VersionedModel):
    """§4.2: the PO freeze's input form. No file of this kind lives in the repository.

    The frame gate needs all three names: ``{}``, a partial set and a misspelt name are refused
    by name as ``ContractError`` (stricter than the registration precedent, which records them
    as a failed gate). ``significance`` is reserved: the rule's shape is not defined in Phase 7
    (§5.6, §13 #2), so a non-null value is a ``ContractError``.
    """

    SCHEMA_VERSION: ClassVar[str] = "1.0"

    thresholds_id: str
    frame_gate: FrameGateThresholds
    significance: None = None
    calibration: Calibration
    decision_ref: str
    frozen_at: str

    @model_validator(mode="before")
    @classmethod
    def _refuse_by_name(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        if data.get("significance") is not None:
            raise ContractError(
                "ChangeThresholds.significance must be null in Phase 7: the significance rule's "
                "shape is not defined (docs/PHASE7_CONTRACT.md §4.2, §5.6, §13 #2), so no value "
                "can be frozen for it"
            )
        fg = data.get("frame_gate")
        if isinstance(fg, FrameGateThresholds):
            return data
        if not isinstance(fg, dict):
            raise ContractError(
                f"ChangeThresholds.frame_gate must name all of {', '.join(FRAME_GATE_NAMES)}; "
                f"got {type(fg).__name__}"
            )
        missing = [k for k in FRAME_GATE_NAMES if k not in fg]
        # A YAML key need not be a string (``5: 1``, ``~: 1``): name it by its repr rather than
        # sort or join it as one, which would be a TypeError instead of this refusal.
        unknown = sorted(
            (k if isinstance(k, str) else repr(k)) for k in fg if k not in FRAME_GATE_NAMES
        )
        if missing or unknown:
            parts = []
            if missing:
                parts.append(f"missing {', '.join(missing)}")
            if unknown:
                parts.append(f"unknown {', '.join(unknown)}")
            raise ContractError(
                f"ChangeThresholds.frame_gate is not the complete named set ({'; '.join(parts)}). "
                f"A frame gate needs exactly {', '.join(FRAME_GATE_NAMES)}: a limit under a name "
                "no check reads never runs, and a missing one admits everything"
            )
        return data


# --------------------------------------------------------------------------------------------
# §4.3 blocks
# --------------------------------------------------------------------------------------------


class GateVerdict(_Strict):
    """``frozen`` = a threshold with values was supplied; code cannot verify a PO freeze (§4.2)."""

    frozen: bool
    passed: bool
    reasons: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _passing_needs_values(self) -> GateVerdict:
        if self.passed and not self.frozen:
            raise ValueError("a gate with no frozen values cannot have passed (undecidable)")
        return self


class CaptureEpochSide(_Strict):
    id: str
    date: str | None = None


class SharedInputs(_Strict):
    """The two named shared inputs (§5.1-4), excluded from the disjointness comparison."""

    centerline_input_sha256: str | None = None
    camera_convention_sha256: str | None = None


class RendererInfo(_Strict):
    name: str
    version: str | None = None


class ComputeIdentity(_Strict):
    """What ``run.json`` (and, for the two info fields, the surface's DepthManifest) says.

    ``depth_manifest_id`` and ``renderer`` are informational and not part of method identity.
    """

    run_id: str = Field(min_length=1)
    run_dir: str
    runner: str
    image: str | None = None
    docker_digest: str | None = None
    git_commit: str
    status: str
    backend: dict[str, Any] = Field(default_factory=dict)
    profile: dict[str, Any] = Field(default_factory=dict)
    expected_trainer_config_sha256: str
    max_steps: int | None = None
    depth_supervision_used: bool
    chunk: dict[str, Any] | None = None
    chunk_id: str | None = None
    remote_provider_execution: bool | None = None
    artifact_sync_verified_reported: bool | None = None
    depth_manifest_id: str | None = None
    renderer: RendererInfo | None = None

    @property
    def chunk_bound(self) -> bool:
        """§5.7: ``chunk`` *or* legacy ``chunk_id``. Present means present: an empty value still names a chunk binding."""
        return self.chunk is not None or self.chunk_id is not None


class EpochExecution(_Strict):
    real_gpu_training: bool
    real_renderer_execution: bool
    e2e_report_sha256: str | None = None


class EpochSide(_Strict):
    """§4.3: the facts ``load_epoch`` verified for one epoch, as stored.

    The epoch's ``Judgement`` lives only in ``ChangeJudgement.per_epoch`` (no copy here).
    ``source``/``scale_basis`` are closed to the one admissible pair (§5.2, AD-5), so a side
    that is not ``tls``/``tls_pose`` cannot be constructed at all. ``capture_epoch`` may be
    ``None`` so that step 4 can refuse it by name (``epoch_declared``).
    """

    role: Literal["a", "b"]
    dataset_dir: str
    dataset_id: str
    dataset_hash: str
    capture_epoch: CaptureEpochSide | None
    capture_parsed: str | None = None
    source: Literal["tls"]
    scale_basis: Literal["tls_pose"]
    scale_factor: float
    config_hash: str
    source_frame_mode: SourceFrameMode
    T_tls_from_source: list[list[float]] | None = None
    T_tls_from_local: list[list[float]]
    raw_asset_sha256: list[str]
    shared_inputs: SharedInputs
    holdout_ranges_m: list[tuple[float, float]] = Field(default_factory=list)
    section_id: str
    section_source: SectionSource
    reference_axis: str
    reference_axis_sha256: str
    claim_evidence_refusal: str | None = None
    max_point_gap_m: float | None = None
    reference_section_id: str | None = None
    reference_point_sha256: str | None = None
    compute: ComputeIdentity | None = None
    execution: EpochExecution

    @model_validator(mode="after")
    def _consistent(self) -> EpochSide:
        raw_date = self.capture_epoch.date if self.capture_epoch is not None else None
        if self.capture_parsed != canonical_capture(raw_date):
            raise ValueError(
                f"capture_parsed {self.capture_parsed!r} is not the parse of capture_epoch.date "
                f"{raw_date!r} ({canonical_capture(raw_date)!r})"
            )
        m = np.asarray(self.T_tls_from_local, dtype=np.float64)
        if m.shape != (4, 4) or not np.isfinite(m).all():
            raise ValueError("T_tls_from_local must be a finite 4x4 matrix")
        if (self.reference_section_id is None) != (self.reference_point_sha256 is None):
            raise ValueError("reference_section_id and reference_point_sha256 come together")
        # §5.4-6: a run is reached only through a surface, and a run-less epoch's section
        # evidence is necessarily refused; §4.3: a run-less epoch has no execution flags.
        if self.compute is None:
            ex = self.execution
            if ex.real_gpu_training or ex.real_renderer_execution or ex.e2e_report_sha256:
                raise ValueError(
                    "an epoch that reaches no run (compute=null) has real_gpu_training=false, "
                    "real_renderer_execution=false and no e2e report digest (§4.3)"
                )
            if self.claim_evidence_refusal is None:
                raise ValueError(
                    "an epoch that reaches no run (compute=null) cannot have passed the claim "
                    "evidence check: raw_cloud, a missing surface and a missing run_dir all "
                    "refuse it (§5.4-6)"
                )
        else:
            if self.section_source.kind != "surface":
                raise ValueError("a run is reached only through a surface section record (§5.4-6)")
            if self.compute.run_id != self.section_source.run_id:
                raise ValueError(
                    f"compute.run_id {self.compute.run_id!r} is not the surface's run_id "
                    f"{self.section_source.run_id!r} (§5.4-6)"
                )
        return self


class NearestNeighbourStats(_Strict):
    """One direction of the datum check: no clip, no inlier threshold. ``n = 0`` ⇔ all null."""

    n: int = Field(ge=0)
    median_m: float | None = None
    p90_m: float | None = None
    p95_m: float | None = None
    max_m: float | None = None
    rmse_m: float | None = None

    @model_validator(mode="after")
    def _null_iff_empty(self) -> NearestNeighbourStats:
        stats = (self.median_m, self.p90_m, self.p95_m, self.max_m, self.rmse_m)
        if self.n == 0 and any(v is not None for v in stats):
            raise ValueError("no nearest-neighbour distances (n = 0) means every statistic is null")
        if self.n > 0 and any(v is None for v in stats):
            raise ValueError("n > 0 distances define every statistic; a null is not a 0")
        return self


class SamplingSide(_Strict):
    """Sampling lower bound, recorded only (never a threshold). ``voxel_m`` null = no voxel thinning."""

    voxel_m: float | None = None
    max_points: int
    n_points: int
    init_points_sha256: str


class DatumSampling(_Strict):
    a: SamplingSide
    b: SamplingSide


def declaration_sha256(declaration: DatumDeclaration) -> str:
    """Digest of the datum declaration: ``config_hash`` of its JSON form."""
    return config_hash(declaration.model_dump(mode="json"))


class DatumCheck(_Strict):
    """§5.2 measured identity check of the declared common datum (``init_points.ply`` both ways)."""

    mode: Literal["declared_shared_datum_identity_check"] = DATUM_MODE
    declaration: DatumDeclaration
    declaration_sha256: str
    support_ranges_m: list[tuple[float, float]] = Field(default_factory=list)
    conditioning_frame: Literal["LOCAL_METRIC of epoch_a"] = CONDITIONING_FRAME
    t_localA_from_localB_m: tuple[float, float, float]
    sampling: DatumSampling
    n_support_points_a: int = Field(ge=0)
    n_support_points_b: int = Field(ge=0)
    b_to_a: NearestNeighbourStats
    a_to_b: NearestNeighbourStats
    self_spacing_median_m_a: float | None = None
    self_spacing_median_m_b: float | None = None
    unobservable: list[str] = Field(default_factory=lambda: list(UNOBSERVABLE))
    gate: GateVerdict

    @model_validator(mode="after")
    def _consistent(self) -> DatumCheck:
        if self.declaration_sha256 != declaration_sha256(self.declaration):
            raise ValueError("declaration_sha256 is not the digest of the stored declaration")
        if list(self.unobservable) != list(UNOBSERVABLE):
            raise ValueError(f"unobservable is the constant {list(UNOBSERVABLE)}")
        if not self.support_ranges_m and (
            self.n_support_points_a or self.n_support_points_b or self.b_to_a.n or self.a_to_b.n
        ):
            raise ValueError("an empty datum support has no support points and no distances (§5.2)")
        return self


class StationDelta(_Strict):
    """One common-grid station. ``valid_x`` ⇔ ``area_x`` non-null; ΔA only where both are valid."""

    chainage_m: float
    area_a_m2: float | None = None
    area_b_m2: float | None = None
    delta_area_m2: float | None = None
    valid_a: bool
    valid_b: bool
    empty_bins_a: int
    empty_bins_b: int
    role: Literal["change", "stability", "other"]
    range_id: str | None = None

    @model_validator(mode="after")
    def _consistent(self) -> StationDelta:
        if self.valid_a != (self.area_a_m2 is not None) or self.valid_b != (
            self.area_b_m2 is not None
        ):
            raise ValueError(f"station {self.chainage_m:g}: an area is recorded iff it is valid")
        if self.area_a_m2 is None or self.area_b_m2 is None:
            if self.delta_area_m2 is not None:
                raise ValueError(
                    f"station {self.chainage_m:g}: ΔA needs both epochs valid; null is not 0"
                )
        elif self.delta_area_m2 != self.area_b_m2 - self.area_a_m2:
            raise ValueError(f"station {self.chainage_m:g}: delta_area_m2 is not area_b - area_a")
        if (self.range_id is not None) != (self.role == "change"):
            raise ValueError(f"station {self.chainage_m:g}: range_id names change stations only")
        return self


def observed_sign_of(delta: float | None) -> Literal["+", "-", "0"] | None:
    if delta is None:
        return None
    return "+" if delta > 0 else "-" if delta < 0 else "0"


_EXPECTED_SIGN: dict[str, str] = {"increase": "+", "decrease": "-"}


def sign_consistent_of(direction: str, sign: str | None) -> bool | None:
    """Report only. ``none``/``unknown`` and a null ΔV are not judged: telling "no change" from a
    small ΔV needs a magnitude rule, and that is the significance rule Phase 7 does not have."""
    want = _EXPECTED_SIGN.get(direction)
    if want is None or sign is None:
        return None
    return sign == want


class RangeResult(_Strict):
    """One declared change range (§4.3). Coverage is against the declared range, not an envelope."""

    range_id: str
    range_m: tuple[float, float]
    intent: IntentLiteral
    expected_direction: DirectionLiteral
    coverage_a: CoverageReport
    coverage_b: CoverageReport
    volume_a_m3: float | None = None
    volume_b_m3: float | None = None
    #: Null when no span was differenced; never 0.0 for "nothing measured" (§5.5).
    delta_volume_m3: float | None = None
    differenced_intervals_m: list[Interval] = Field(default_factory=list)
    missing_intervals_m: list[Interval] = Field(default_factory=list)
    a_only_intervals_m: list[Interval] = Field(default_factory=list)
    b_only_intervals_m: list[Interval] = Field(default_factory=list)
    interpolated_bin_fraction_a: float
    interpolated_bin_fraction_b: float
    observed_sign: Literal["+", "-", "0"] | None = None
    sign_consistent: bool | None = None
    #: Always null until a significance rule is frozen (§4.3, §5.6).
    significance_verdict: None = None

    @model_validator(mode="after")
    def _consistent(self) -> RangeResult:
        if (self.delta_volume_m3 is None) != (not self.differenced_intervals_m):
            raise ValueError(
                f"range {self.range_id!r}: delta_volume_m3 is null exactly when no span was "
                "differenced (null-not-zero, §5.5)"
            )
        if self.observed_sign != observed_sign_of(self.delta_volume_m3):
            raise ValueError(f"range {self.range_id!r}: observed_sign does not follow from ΔV")
        if self.sign_consistent != sign_consistent_of(self.expected_direction, self.observed_sign):
            raise ValueError(
                f"range {self.range_id!r}: sign_consistent does not follow from "
                "expected_direction and observed_sign"
            )
        return self


def stability_summary(
    delta_area_m2: list[float],
) -> tuple[int, float | None, float | None, float | None]:
    """``(n, mean, std (ddof=1), max|ΔA|)`` of the raw stability ΔA (§4.3, §5.6).

    ``mean``/``max`` are null for n = 0, ``std`` for n < 2. One function, so the builder and the
    reader of a record compute the same float64 values.
    """
    n = len(delta_area_m2)
    if n == 0:
        return 0, None, None, None
    arr = np.asarray(delta_area_m2, dtype=np.float64)
    std = float(arr.std(ddof=1)) if n >= 2 else None
    return n, float(arr.mean()), std, float(np.abs(arr).max())


class StabilityEvidence(_Strict):
    """§4.3/§5.6 ``stable_range_empirical_v1``: the raw stability ΔA and its summary."""

    estimator: Literal["stable_range_empirical_v1"] = STABILITY_ESTIMATOR
    ranges_m: list[tuple[float, float]]
    coverage_a: list[CoverageReport]
    coverage_b: list[CoverageReport]
    n_stations: int
    delta_area_m2: list[float]
    mean_m2: float | None = None
    std_m2: float | None = None
    max_abs_m2: float | None = None
    delta_volume_m3_per_range: list[float | None]
    delta_volume_per_m_m2: list[float | None]

    @model_validator(mode="after")
    def _consistent(self) -> StabilityEvidence:
        k = len(self.ranges_m)
        lengths = {
            len(self.coverage_a),
            len(self.coverage_b),
            len(self.delta_volume_m3_per_range),
            len(self.delta_volume_per_m_m2),
        }
        if lengths != {k}:
            raise ValueError("stability carries one coverage and one ΔV entry per stability range")
        derived = stability_summary(self.delta_area_m2)
        stored = (self.n_stations, self.mean_m2, self.std_m2, self.max_abs_m2)
        if stored != derived:
            raise ValueError(
                f"stability summary {stored} does not follow from delta_area_m2 ({derived})"
            )
        return self


class Check(_Strict):
    name: CheckName
    status: CheckStatus
    reason: str
    evidence: dict[str, Any] = Field(default_factory=dict)


def refusal_line(check: Check) -> str:
    """The ``judgement.refusals`` entry for a check that did not pass."""
    return f"{check.name} ({check.status}): {check.reason}"


class PerEpochJudgements(_Strict):
    """Each epoch's unchanged ``judge(manifest)`` output (§5.4-1)."""

    a: Judgement
    b: Judgement


class ChangeJudgement(_Strict):
    """§4.3. ``Protocol.CHANGE``/``Claim.CHANGE_VOLUME`` only when every check passes.

    The check list must be the complete §6 step-4..21 sequence: "every check passes" over a
    shortened list would be a pass by omission.
    """

    per_epoch: PerEpochJudgements
    checks: list[Check]
    protocols: list[Protocol]
    claims: list[Claim]
    refusals: list[str]

    @property
    def all_pass(self) -> bool:
        return all(c.status == "pass" for c in self.checks)

    def check(self, name: CheckName) -> Check:
        for c in self.checks:
            if c.name == name:
                return c
        raise KeyError(name)

    @model_validator(mode="after")
    def _consistent(self) -> ChangeJudgement:
        names = tuple(c.name for c in self.checks)
        if names != PAIR_CHECK_ORDER:
            raise ValueError(
                f"judgement checks must be exactly the §6 sequence {list(PAIR_CHECK_ORDER)}, "
                f"got {list(names)}"
            )
        u_failed = [
            c.name for c in self.checks if CHECK_CLASS[c.name] == "U" and c.status != "pass"
        ]
        if u_failed:
            raise ValueError(
                f"a judgement exists only when every U check passed; {u_failed} did not"
            )
        granted = self.all_pass
        if self.protocols != ([Protocol.CHANGE] if granted else []):
            raise ValueError("protocols is [change] exactly when every check passes, else []")
        want = [Claim.CHANGE_VOLUME] if granted else [Claim.GEOMETRY_DIAGNOSTIC]
        if self.claims != want:
            raise ValueError(
                "claims is [change_volume] exactly when every check passes, else "
                "[geometry_diagnostic]"
            )
        if self.refusals != [refusal_line(c) for c in self.checks if c.status != "pass"]:
            raise ValueError("refusals must list every check that did not pass, in order")
        return self


class PairAxis(_Strict):
    reference_axis_sha256: str
    #: Non-null only when both epochs carry the same supplied-centerline digest (§4.3).
    centerline_input_sha256: str | None = None
    reference_axis_a: str
    reference_axis_b: str
    frame: Literal["TLS_GLOBAL"] = "TLS_GLOBAL"


class ValidityRule(_Strict):
    """Recorded with the code commit; never a threshold (§5.3)."""

    min_points: int
    max_missing_bins: int
    code_commit: str


class PairGrid(_Strict):
    interval_m: float
    thickness_m: float
    angle_bins: int
    station_count: int
    first_station_m: float
    last_station_m: float
    validity_rule: ValidityRule


class SignificanceRecord(_Strict):
    estimator: Literal["stable_range_empirical_v1"] = STABILITY_ESTIMATOR
    undefined_terms: list[str] = Field(default_factory=lambda: list(UNDEFINED_TERMS))
    rule: str | None = None
    gate: GateVerdict

    @model_validator(mode="after")
    def _terms(self) -> SignificanceRecord:
        if list(self.undefined_terms) != list(UNDEFINED_TERMS):
            raise ValueError(f"undefined_terms is the constant {list(UNDEFINED_TERMS)}")
        if self.gate.frozen and self.rule is None:
            raise ValueError(
                "a frozen significance gate needs the rule it was frozen for, and rule is null"
            )
        return self


class ReferenceChange(_Strict):
    range_id: str
    delta_volume_ref_m3: float | None = None
    gs_minus_ref_m3: float | None = None
    coverage_ref_a: CoverageReport
    coverage_ref_b: CoverageReport


class RadialDelta(_Strict):
    bins_compared: int
    bins_excluded_interpolated: int
    per_station: list[dict[str, Any]] = Field(default_factory=list)


class Diagnostics(_Strict):
    """Not claim or gate evidence (AD-8); ``check_change_record`` does not recompute them."""

    reference_change: list[ReferenceChange] | None = None
    reference_change_label: Literal["unbound reference"] = REFERENCE_CHANGE_LABEL
    radial_delta: RadialDelta | None = None
    radial_delta_label: Literal["radial about the axis, not wall-normal"] = RADIAL_DELTA_LABEL


class PairExecution(_Strict):
    """§4.3 ``execution``. A run-less epoch makes the comparisons undecidable (null), not equal."""

    real_execution: bool
    method_identity_equal: bool | None = None
    method_differences: list[str] = Field(default_factory=list)
    runner_equal: bool | None = None


def derive_maturity(thresholds_id: str | None) -> str:
    """§4.3 ``maturity``, from the record: whether frame thresholds were supplied, and nothing else."""
    frame = (
        "NOT SUPPLIED"
        if thresholds_id is None
        else f"SUPPLIED {thresholds_id} (freeze not verifiable by code)"
    )
    return (
        f"Phase 7 G1 only; frame thresholds {frame}; significance NOT DETERMINED; "
        "change_volume NOT GRANTABLE in Phase 7; G2/G3 PENDING; NOT VALIDATED"
    )


def derive_order_basis(judgement: ChangeJudgement) -> Literal["capture_time", "caller"]:
    """``capture_time`` when the dates order the pair; ``caller`` (spec order) otherwise (§5.1-6)."""
    return "capture_time" if judgement.check("capture_order").status == "pass" else "caller"


class ChangePairRecord(VersionedModel):
    """§4.3 ``DIR/change_pair.json``."""

    SCHEMA_VERSION: ClassVar[str] = "1.0"

    change_id: str = Field(min_length=1)
    spec: ChangePairSpec
    spec_sha256: str
    thresholds: ChangeThresholds | None = None
    thresholds_sha256: str | None = None
    epoch_a: EpochSide
    epoch_b: EpochSide
    order_basis: Literal["capture_time", "caller"]
    sign_convention: Literal["delta = epoch_b - epoch_a; positive = epoch_b encloses more"] = (
        SIGN_CONVENTION
    )
    axis: PairAxis
    grid: PairGrid
    stations: list[StationDelta]
    change_ranges: list[RangeResult]
    stability: StabilityEvidence | None = None
    datum_check: DatumCheck
    significance: SignificanceRecord
    diagnostics: Diagnostics = Field(default_factory=Diagnostics)
    judgement: ChangeJudgement
    claim: PairClaim
    execution: PairExecution
    maturity: str
    notes: list[str] = Field(default_factory=list)
    provenance: ProvenanceRecord

    @model_validator(mode="after")
    def _consistent(self) -> ChangePairRecord:
        if self.epoch_a.role != "a" or self.epoch_b.role != "b":
            raise ValueError("epoch_a must have role 'a' and epoch_b role 'b'")
        # Self-consistency of the stored gates, so that a record cannot be read as granting what
        # its own fields rule out (same reason as ChangeReport.claim, §8.3-1):
        # ``frozen`` says frame thresholds with values were supplied (§4.3 GateVerdict), ...
        if self.datum_check.gate.frozen != (self.thresholds is not None):
            raise ValueError(
                "datum_check.gate.frozen is True exactly when thresholds are supplied "
                f"(frozen={self.datum_check.gate.frozen}, thresholds "
                f"{'set' if self.thresholds is not None else 'null'})"
            )
        # ... and Phase 7 defines no significance rule or name (§5.6, §13 #2), so there is no
        # rule a significance gate could have been frozen for: with SignificanceRecord's own
        # "frozen needs a rule", no Phase 7 record can hold a frozen significance gate.
        if self.significance.rule is not None:
            raise ValueError(
                "significance.rule is null in Phase 7: the contract defines no significance rule "
                "(docs/PHASE7_CONTRACT.md §5.6, §13 #2)"
            )
        # claim == "change_volume" ⇔ CHANGE_VOLUME ∈ judgement.claims ⇔ every check passes, and a
        # granted claim needs both stored gate verdicts frozen and passed (§4.3, AD-1).
        granted = self.claim == "change_volume"
        in_claims = Claim.CHANGE_VOLUME in self.judgement.claims
        all_pass = self.judgement.all_pass
        if not (granted == in_claims == all_pass):
            raise ValueError(
                f"claim {self.claim!r} does not follow from the judgement (change_volume in "
                f"claims: {in_claims}, every check passes: {all_pass})"
            )
        if granted and not all(
            g.frozen and g.passed for g in (self.datum_check.gate, self.significance.gate)
        ):
            raise ValueError(
                "change_volume needs the frame and significance gates frozen and passed"
            )
        if self.maturity != derive_maturity(
            self.thresholds.thresholds_id if self.thresholds else None
        ):
            raise ValueError("maturity is not the line derived from this record (§4.3)")
        if self.order_basis != derive_order_basis(self.judgement):
            raise ValueError(
                "order_basis is 'capture_time' exactly when capture_order passes, else 'caller'"
            )
        pairing = {
            self.spec.thresholds is None,
            self.thresholds is None,
            self.thresholds_sha256 is None,
        }
        if len(pairing) != 1:
            raise ValueError(
                "spec.thresholds, thresholds and thresholds_sha256 are all set or all null"
            )
        return self
