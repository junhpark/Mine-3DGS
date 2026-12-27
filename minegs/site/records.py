"""Phase 10 record models of stages M1a and M1b (docs/PHASE10_CONTRACT.md §6.0, §6.2–§6.4,
§6.8–§6.10).

Every record is a ``VersionedModel`` with ``extra="forbid"`` and the §6.0 common fields. Rules
that hold for every model here:

* **Finite numbers only.** Every float is :data:`Finite` (strict, no NaN or infinity, no
  boolean), xyz triples and matrices included: a NaN fails loudly at construction instead of
  being written as ``null`` (pydantic's ``model_dump_json`` would) or ``NaN``.
* **Every null has a reason.** A field that holds ``None`` must be named in its object's
  ``null_reasons`` with a reason code, and ``null_reasons`` names nothing else (M1a reading of
  §6.0 "null 과 사유", recorded in §12.2). ``null_reasons`` is left out of the JSON when empty.
  A key that exists only when it applies (``provenance.cv2``) is left out instead of ``null``.
* **Write-once.** Records are serialised with :func:`record_bytes` and published with
  ``minegs.core.publish.publish_set``; ``VersionedModel.save`` (which overwrites) is refused.
  :func:`record_bytes` validates again, refuses a NaN token (``allow_nan=False``) and runs the
  AD-25 guard over minegs' own strings (the keys in ``VERBATIM_KEYS`` are the input's words).
* **Consumers refuse an incomplete set.** :func:`load_set` refuses a directory without its record
  ("미완료", AD-14), a record whose id is not its directory's, a member whose sha256 differs, a
  file that is not a member, and any record these models refuse.

The TLS_GLOBAL variant of TagSetRecord and the ReferenceCloudRecord are the model and the
consumer check only in M1a; their producers are M1b (§1.5).
"""

from __future__ import annotations

import json
import math
import platform
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, ClassVar, Generic, Literal, TypeVar, get_args

import numpy as np
from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    ValidationError,
    model_serializer,
    model_validator,
)

from minegs.core.config import VersionedModel
from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.site import ids
from minegs.site.guard import minegs_strings, require_clean

# ---------------------------------------------------------------- value types


def _not_a_boolean(v: Any) -> Any:
    """Strict float refuses Python's ``bool`` but reads numpy's ``bool_``: refuse both."""
    if isinstance(v, (bool, np.bool_)):
        raise ValueError(f"a boolean is not a number, got {v!r}")
    return v


#: Every float of a Phase 10 record (§6.0): finite, strict (no string), never a boolean.
Finite = Annotated[float, BeforeValidator(_not_a_boolean), Field(strict=True, allow_inf_nan=False)]
NonNegative = Annotated[
    float, BeforeValidator(_not_a_boolean), Field(strict=True, allow_inf_nan=False, ge=0)
]
Positive = Annotated[
    float, BeforeValidator(_not_a_boolean), Field(strict=True, allow_inf_nan=False, gt=0)
]
Count = Annotated[int, Field(strict=True, ge=0)]
PositiveInt = Annotated[int, Field(strict=True, gt=0)]
Text = Annotated[str, Field(strict=True, min_length=1)]
Sha256 = Annotated[str, Field(strict=True, pattern=r"^[0-9a-f]{64}$")]
OutputId = Annotated[str, Field(strict=True, pattern=r"^[0-9a-f]{16}$")]
#: A reason or status code minegs writes: lower-case snake case.
Code = Annotated[str, Field(strict=True, pattern=r"^[a-z][a-z0-9_]*$")]
#: A file name inside an output set directory.
FileName = Annotated[str, Field(strict=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")]

XYZ = tuple[Finite, Finite, Finite]
UV = tuple[Finite, Finite]
Quad = tuple[UV, UV, UV, UV]
Row4 = tuple[Finite, Finite, Finite, Finite]
Mat4 = tuple[Row4, Row4, Row4, Row4]

Frame = Literal["SFM_INTERNAL", "TLS_GLOBAL"]
PublishMethod = Literal["link", "exclusive_create"]
CornerName = Literal["c0", "c1", "c2", "c3"]
Diagonal = Literal["c0c2", "c1c3"]


def _in_dictionary(v: str, what: str = "tag id") -> int:
    """``ids.tag_number`` inside a validator: its refusal as the ``ValueError`` pydantic wraps."""
    try:
        return ids.tag_number(v, what)
    except ContractError as e:
        raise ValueError(str(e)) from None


def _tag_id(v: str) -> str:
    _in_dictionary(v)
    return v


def _tag_shape(v: str) -> str:
    """``T<n>`` without the dictionary range (another family's id in a rejected detection)."""
    if ids.TAG_ID.fullmatch(v) is None:
        raise ValueError(f"{v!r} is not a tag id T<n>")
    return v


def _iso_time(v: str) -> str:
    t = datetime.fromisoformat(v)
    if t.tzinfo is None:
        raise ValueError(f"created_at {v!r} has no time zone")
    return v


def _json_value(v: Any, where: str = "value") -> Any:
    """A JSON value with finite numbers only (verbatim blocks, OpenCV's parameter dump)."""
    if v is None or isinstance(v, (bool, str, int)):
        return v
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError(f"{where} is not finite")
        return v
    if isinstance(v, list):
        return [_json_value(x, where) for x in v]
    if isinstance(v, dict):
        for k, x in v.items():
            if not isinstance(k, str):
                raise ValueError(f"{where} has a key that is not a string")
            _json_value(x, f"{where}.{k}")
        return v
    raise ValueError(f"{where} holds a {type(v).__name__}, not a JSON value")


TagId = Annotated[str, Field(strict=True), AfterValidator(_tag_id)]
TagShape = Annotated[str, Field(strict=True), AfterValidator(_tag_shape)]
Timestamp = Annotated[str, Field(strict=True), AfterValidator(_iso_time)]
JsonObject = Annotated[dict[str, Any], AfterValidator(_json_value)]


# ---------------------------------------------------------------- base blocks


class Block(BaseModel):
    """Every object of a Phase 10 record: no unknown key, and every null with a reason."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        serialize_by_alias=True,
        validate_by_name=True,
        validate_by_alias=True,
    )

    #: Keys written only when they apply: left out of the JSON when ``None``, never ``null``.
    OMIT_WHEN_NONE: ClassVar[frozenset[str]] = frozenset()

    null_reasons: dict[str, Code] = Field(default_factory=dict)

    @classmethod
    def _json_name(cls, name: str) -> str:
        return cls.model_fields[name].alias or name

    @model_validator(mode="after")
    def _every_null_has_a_reason(self) -> Block:
        cls = type(self)
        nulls = {
            cls._json_name(name)
            for name in cls.model_fields
            if name != "null_reasons"
            and name not in cls.OMIT_WHEN_NONE
            and getattr(self, name) is None
        }
        given = set(self.null_reasons)
        if nulls - given:
            raise ValueError(
                f"{cls.__name__}: null without a reason code in null_reasons: "
                f"{sorted(nulls - given)} (docs/PHASE10_CONTRACT.md §6.0)"
            )
        if given - nulls:
            raise ValueError(
                f"{cls.__name__}: null_reasons names fields that are not null: "
                f"{sorted(given - nulls)}"
            )
        return self

    @model_serializer(mode="wrap")
    def _leave_out(self, handler: Any) -> Any:
        data = handler(self)
        if isinstance(data, dict):
            reasons = data.pop("null_reasons", None)
            if reasons:
                data["null_reasons"] = reasons  # last, after the values it explains
            for name in type(self).OMIT_WHEN_NONE:
                if getattr(self, name) is None:
                    data.pop(type(self)._json_name(name), None)
        return data


class ContractRef(Block):
    """§6.0 / AD-28: the contract and threshold set; no maturity wording."""

    document: Literal["docs/PHASE10_CONTRACT.md"] = "docs/PHASE10_CONTRACT.md"
    thresholds_id: Literal["phase10-m0"] = "phase10-m0"


class InputRef(Block):
    """§6.0: an input, with the path exactly as the user gave it."""

    role: Code
    path_as_given: Text
    sha256: Sha256


class Member(Block):
    name: FileName
    sha256: Sha256


class Phase10Provenance(Block):
    """§6.0 provenance. ``cv2`` is there only when the command used OpenCV (D25: a block of its
    own; ``minegs.core.provenance.tool_versions`` is unchanged)."""

    OMIT_WHEN_NONE = frozenset({"cv2"})

    minegs_version: Text
    git_commit: Text
    python: Text
    numpy: Text
    cv2: Text | None = None
    platform: Text


def current_provenance(cv2_version: str | None = None) -> Phase10Provenance:
    """The provenance of this process; *cv2_version* when the command used OpenCV."""
    import minegs
    from minegs.core.provenance import git_commit

    return Phase10Provenance(
        minegs_version=minegs.__version__,
        git_commit=git_commit(),
        python=platform.python_version(),
        numpy=np.__version__,
        cv2=cv2_version,
        platform=platform.platform(),
    )


class Phase10Record(VersionedModel, Block):
    """§6.0 common fields. Subclasses name their file, prefix and id field."""

    SCHEMA_VERSION: ClassVar[str] = "1.0"
    RECORD_FILE: ClassVar[str] = ""
    PREFIX: ClassVar[str] = ""
    ID_FIELD: ClassVar[str] = ""
    #: Keys whose values are the input's words (skipped by the AD-25 guard).
    VERBATIM_KEYS: ClassVar[frozenset[str]] = frozenset({"path_as_given"})

    schema_version: Literal["1.0"] = "1.0"
    created_at: Timestamp
    contract: ContractRef = Field(default_factory=ContractRef)
    inputs: list[InputRef]
    members: list[Member]
    publish_method: PublishMethod
    provenance: Phase10Provenance

    def save(self, path: str | Path) -> Path:
        raise TypeError(
            "a Phase 10 record is published once with minegs.core.publish.publish_set, never "
            "saved over a path (docs/PHASE10_CONTRACT.md AD-14)"
        )

    @property
    def output_id(self) -> str:
        return str(getattr(self, self.ID_FIELD))

    @model_validator(mode="after")
    def _members_are_distinct(self) -> Phase10Record:
        names = [m.name for m in self.members]
        if len(set(names)) != len(names):
            raise ValueError("members[] names a file twice")
        if self.RECORD_FILE in names:
            raise ValueError(f"members[] cannot name the record file {self.RECORD_FILE}")
        return self

    def member_shas(self) -> dict[str, str]:
        return {m.name: m.sha256 for m in self.members}


def _check_thresholds(block: BaseModel, expected: dict[str, Any]) -> None:
    for name, value in expected.items():
        if getattr(block, name) != value:
            raise ValueError(
                f"thresholds.{name} is {getattr(block, name)!r}, not the M0 value {value!r} "
                "(docs/PHASE10_CONTRACT.md §5.1; no threshold override exists)"
            )


def _rigid(m: Mat4, what: str) -> None:
    a = np.asarray(m, dtype=float)
    r = a[:3, :3]
    if not (
        np.array_equal(a[3], [0.0, 0.0, 0.0, 1.0]) and np.allclose(r.T @ r, np.eye(3), atol=1e-9)
    ):
        raise ValueError(f"{what} is not a rigid transform")
    if np.linalg.det(r) <= 0:
        raise ValueError(f"{what} is a reflection, not a rotation")


# ---------------------------------------------------------------- §6.2 TagDetectionRecord

DetectionReason = Literal[
    "duplicate_in_image",
    "other_family",
    "mirrored",
    "below_min_side",
    "undeclared_id",
    "out_of_dictionary",
]
DETECTION_REASONS: tuple[str, ...] = get_args(DetectionReason)


class DetectionSource(Block):
    kind: Literal["frameset", "e57_dataset"]
    id: Text
    record_sha256: Sha256
    images_sha256: Sha256


class DetectorConfig(Block):
    """TH5/TH6: the detector constants, fixed; ``params_dump`` is OpenCV's full parameter set."""

    cv2_version: Text
    numpy_version: Text
    family: Literal["tag36h11"]
    dictionary: Literal["DICT_APRILTAG_36h11"]
    dictionary_size: Literal[587]
    max_correction_bits: Literal[5]
    error_correction_rate: Finite
    corner_refinement: Literal["CORNER_REFINE_SUBPIX"]
    min_side_px: Literal[20]
    #: ``"<W>x<H>"`` → minMarkerPerimeterRate = 80 / max(W, H) for each image size.
    perimeter_rate_by_size: dict[
        Annotated[str, Field(pattern=r"^[1-9][0-9]*x[1-9][0-9]*$")], Positive
    ]
    detect_inverted: Literal[False]
    params_dump: JsonObject

    @model_validator(mode="after")
    def _constants(self) -> DetectorConfig:
        if self.error_correction_rate != 0.6:
            raise ValueError("detector.error_correction_rate is 0.6 (TH6)")
        for size, rate in self.perimeter_rate_by_size.items():
            w, h = (int(x) for x in size.split("x"))
            if rate != 80 / max(w, h):
                raise ValueError(
                    f"detector.perimeter_rate_by_size[{size}] is not 80/max(W, H) (TH5)"
                )
        return self


class PixelConvention(Block):
    """AD-6: corners are stored in the continuous convention, ``u = x_cv + 0.5`` once."""

    stored: Literal["continuous"] = "continuous"
    converted_from: Literal["opencv_integer_centre"] = "opencv_integer_centre"
    offset_px: Finite = 0.5

    @model_validator(mode="after")
    def _half(self) -> PixelConvention:
        if self.offset_px != 0.5:
            raise ValueError("pixel_convention.offset_px is 0.5 (AD-6)")
        return self


class DetectionImage(Block):
    name: Text
    sha256: Sha256
    width: PositiveInt
    height: PositiveInt
    centre_group: Text
    n_accepted: Count
    n_rejected: Count


class Detection(Block):
    """One quadrilateral; ``reason`` is null (with reason ``accepted``) for an accepted one."""

    image: Text
    tag_id: TagShape
    corners_cv: Quad
    corners_uv: Quad
    side_px_min: NonNegative
    status: Literal["accepted", "rejected"]
    reason: DetectionReason | None

    @model_validator(mode="after")
    def _consistent(self) -> Detection:
        if (self.status == "accepted") != (self.reason is None):
            raise ValueError("an accepted detection has no reason; a rejected one has one")
        if self.status == "accepted":
            _in_dictionary(self.tag_id, "an accepted detection's tag_id")
        small = self.side_px_min < TAGSET_THRESHOLDS["min_side_px"]
        if (self.status == "accepted" and small) or (self.reason == "below_min_side" and not small):
            raise ValueError(
                "an accepted detection has a side of 20 px or more and below_min_side one under "
                "20 px (TH5)"
            )
        for cv, uv in zip(self.corners_cv, self.corners_uv, strict=True):
            if (uv[0], uv[1]) != (cv[0] + 0.5, cv[1] + 0.5):
                raise ValueError("corners_uv is corners_cv + 0.5 px (AD-6)")
        return self


class ReasonCounts(Block):
    duplicate_in_image: Count
    other_family: Count
    mirrored: Count
    below_min_side: Count
    undeclared_id: Count
    out_of_dictionary: Count


class MirroredCheck(Block):
    """AD-16: ``n_mirrored`` = detections on the left-right flipped images; ``n_normal`` = the
    tag36h11 detections on the images as given (accepted or rejected for any reason but
    ``mirrored`` and ``other_family``); ``by_id`` = mirrored detections per tag id."""

    n_mirrored: Count
    n_normal: Count
    by_id: dict[TagShape, PositiveInt]


class TagDetectionRecord(Phase10Record):
    RECORD_FILE: ClassVar[str] = "tag_detections.json"
    PREFIX: ClassVar[str] = "det"
    ID_FIELD: ClassVar[str] = "detection_id"
    #: ``source.id`` is the source's own id (a 0C ``dataset_id`` is the user's word).
    VERBATIM_KEYS: ClassVar[frozenset[str]] = frozenset(
        {"path_as_given", "image", "name", "centre_group", "id"}
    )

    detection_id: OutputId
    source: DetectionSource
    detector: DetectorConfig
    pixel_convention: PixelConvention = Field(default_factory=PixelConvention)
    images: list[DetectionImage]
    detections: list[Detection]
    reason_counts: ReasonCounts
    mirrored_check: MirroredCheck

    @model_validator(mode="after")
    def _counts(self) -> TagDetectionRecord:
        if self.members:
            raise ValueError("a detection set holds its record only (members [])")
        names = [im.name for im in self.images]
        if len(set(names)) != len(names):
            raise ValueError("images[] names an image twice")
        per_image = {n: [0, 0] for n in names}
        reasons = dict.fromkeys(DETECTION_REASONS, 0)
        accepted: set[tuple[str, str]] = set()
        for d in self.detections:
            if d.image not in per_image:
                raise ValueError(f"a detection names an image that is not in images[]: {d.image}")
            per_image[d.image][0 if d.status == "accepted" else 1] += 1
            if d.reason is not None:
                reasons[d.reason] += 1
            elif (d.image, d.tag_id) in accepted:
                raise ValueError(f"{d.tag_id} is accepted twice in {d.image} (duplicate_in_image)")
            else:
                accepted.add((d.image, d.tag_id))
        for im in self.images:
            if per_image[im.name] != [im.n_accepted, im.n_rejected]:
                raise ValueError(f"images[{im.name}] counts differ from its detections")
            if f"{im.width}x{im.height}" not in self.detector.perimeter_rate_by_size:
                raise ValueError(f"no perimeter rate for the size of {im.name}")
        if reasons != self.reason_counts.model_dump(exclude={"null_reasons"}):
            raise ValueError("reason_counts differ from the rejected detections")
        mc = self.mirrored_check
        n_normal = sum(1 for d in self.detections if d.reason not in ("mirrored", "other_family"))
        if mc.n_mirrored != reasons["mirrored"] or mc.n_normal != n_normal:
            raise ValueError("mirrored_check differs from the detections")
        if sum(mc.by_id.values()) != mc.n_mirrored:
            raise ValueError("mirrored_check.by_id does not add up to n_mirrored")
        if mc.n_mirrored >= 1 and mc.n_mirrored >= mc.n_normal:
            raise ValueError(
                "mirrored_input: mirrored detections >= 1 and >= normal ones; such a set is "
                "refused and has no record (AD-16)"
            )
        return self


# ---------------------------------------------------------------- §6.3 TagSheetRecord


class SheetPage(Block):
    file: Annotated[str, Field(strict=True, pattern=r"^page_[1-9][0-9]*\.svg$")]
    sha256: Sha256
    ids: list[TagId] = Field(min_length=1)


class TagSheetRecord(Phase10Record):
    RECORD_FILE: ClassVar[str] = "tag_sheet.json"
    PREFIX: ClassVar[str] = "sheet"
    ID_FIELD: ClassVar[str] = "sheet_id"

    sheet_id: OutputId
    family: Literal["tag36h11"]
    ids: list[TagId] = Field(min_length=1)
    side_mm: Positive
    page: Literal["A4", "A3", "fit"]
    cv2_version: Text
    quiet_zone_cells: Annotated[int, Field(strict=True, ge=2)]
    labels_outside_margin: Literal[True]
    scale_bar_mm: Literal[100]
    pages: list[SheetPage] = Field(min_length=1)
    notes: list[Text]

    @model_validator(mode="after")
    def _pages(self) -> TagSheetRecord:
        if len(set(self.ids)) != len(self.ids):
            raise ValueError("ids names a tag twice")
        on_pages = [t for p in self.pages for t in p.ids]
        if sorted(on_pages) != sorted(self.ids):
            raise ValueError("every id is printed on exactly one page")
        if {p.file: p.sha256 for p in self.pages} != self.member_shas():
            raise ValueError("pages[] and members[] name different files or digests")
        return self


# ---------------------------------------------------------------- §6.4 TagSetRecord

TagReason = Literal["too_few_centres", "intersection_angle_below_min", "reprojection_rms_exceeded"]


class ColmapPoseSource(Block):
    kind: Literal["colmap_sfm"]
    sfm_id: Text
    model_sha256: Sha256
    frameset_id: Text


class E57PoseSource(Block):
    kind: Literal["e57_dataset"]
    dataset_id: Text
    manifest_sha256: Sha256
    build_config_sha256: Sha256
    camera_mode: Literal["e57_pinhole"]
    T_tls_from_local: Mat4

    @model_validator(mode="after")
    def _rigid(self) -> E57PoseSource:
        _rigid(self.T_tls_from_local, "pose_source.T_tls_from_local")
        return self


PoseSource = Annotated[ColmapPoseSource | E57PoseSource, Field(discriminator="kind")]


class DetectionRef(Block):
    detection_id: OutputId
    record_sha256: Sha256


#: The M0 values the TagSetRecord names (TH2–TH5, TH7–TH11; §5.1).
TAGSET_THRESHOLDS: dict[str, Any] = {
    "min_centres": 3,
    "min_angle_deg": 20.0,
    "max_rms_mrad": 4.0,
    "min_side_px": 20,
    "max_k_deviation": 1e-6,
    "min_view_completeness": 0.90,
    "max_parent_spread": 0.05,
    "max_rot_disagreement_deg": 0.5,
    "max_source_abs_m": 4096.0,
}


class TagSetThresholds(Block):
    thresholds_id: Literal["phase10-m0"] = "phase10-m0"
    min_centres: Count = TAGSET_THRESHOLDS["min_centres"]
    min_angle_deg: Finite = TAGSET_THRESHOLDS["min_angle_deg"]
    max_rms_mrad: Finite = TAGSET_THRESHOLDS["max_rms_mrad"]
    min_side_px: Count = TAGSET_THRESHOLDS["min_side_px"]
    max_k_deviation: Finite = TAGSET_THRESHOLDS["max_k_deviation"]
    min_view_completeness: Finite = TAGSET_THRESHOLDS["min_view_completeness"]
    max_parent_spread: Finite = TAGSET_THRESHOLDS["max_parent_spread"]
    max_rot_disagreement_deg: Finite = TAGSET_THRESHOLDS["max_rot_disagreement_deg"]
    max_source_abs_m: Finite = TAGSET_THRESHOLDS["max_source_abs_m"]

    @model_validator(mode="after")
    def _m0(self) -> TagSetThresholds:
        _check_thresholds(self, TAGSET_THRESHOLDS)
        return self


class CameraModelCheck(Block):
    models: list[Literal["PINHOLE", "SIMPLE_PINHOLE"]] = Field(min_length=1)
    verdict: Literal["pass"]


class ImageSizeCheck(Block):
    n_images: Count
    verdict: Literal["pass"]


class KCheck(Block):
    """TH7: ``|K_model / K_crop − 1|`` of one registered crop."""

    image: Text
    fx: NonNegative
    fy: NonNegative
    cx: NonNegative
    cy: NonNegative


class Spread(Block):
    """TH9 over parents; null (with a reason) where fewer than two parents are registered."""

    p50: NonNegative | None
    p95: NonNegative | None
    max: NonNegative | None
    median_step: Positive | None


class RotDisagreement(Block):
    """TH10 (2026-12-20 formula): the distribution over parents of each parent's disagreement."""

    p50: NonNegative
    p95: NonNegative
    max: NonNegative


class Preconditions360(Block):
    """§6.4 ``preconditions.360``: a record holds a passing judgement only (else exit 2)."""

    k_check: list[KCheck] = Field(min_length=1)
    completeness: dict[Text, tuple[Count, PositiveInt]] = Field(min_length=1)
    spread: Spread
    rot_disagreement_deg: RotDisagreement
    #: Diagnostic only (§13.6 records row): per parent, the largest pairwise disagreement.
    rot_pairwise_max_deg: dict[Text, NonNegative]
    pano_convention: JsonObject
    unregistered_parents: list[Text]
    verdict: Literal["pass"]

    @model_validator(mode="after")
    def _passes(self) -> Preconditions360:
        th = TAGSET_THRESHOLDS
        if max(max(k.fx, k.fy, k.cx, k.cy) for k in self.k_check) > th["max_k_deviation"]:
            raise ValueError("crop_intrinsics_drift: a passing record has K within 1e-6 (TH7)")
        n_max = max(n for n, _ in self.completeness.values())
        for view, (n_reg, top) in self.completeness.items():
            if top != n_max or n_reg / top < th["min_view_completeness"]:
                raise ValueError(f"view_stream_incomplete: completeness[{view}] (TH8)")
        s = self.spread
        if s.max is None or s.max > th["max_parent_spread"]:
            raise ValueError("rig_inconsistent: a passing record has a spread within 0.05 (TH9)")
        if self.rot_disagreement_deg.max > th["max_rot_disagreement_deg"]:
            raise ValueError("rig_inconsistent: a passing record has rotations within 0.5° (TH10)")
        return self


class PreconditionsE57(Block):
    max_source_abs_m: NonNegative
    verdict: Literal["pass"]

    @model_validator(mode="after")
    def _passes(self) -> PreconditionsE57:
        if self.max_source_abs_m >= TAGSET_THRESHOLDS["max_source_abs_m"]:
            raise ValueError("a passing record has SOURCE coordinates below 4096 m (TH11)")
        return self


class Preconditions(Block):
    camera_model: CameraModelCheck
    image_size: ImageSizeCheck
    pre360: Preconditions360 | None = Field(alias="360")
    e57: PreconditionsE57 | None


class TagCorners(Block):
    c0: XYZ
    c1: XYZ
    c2: XYZ
    c3: XYZ


class SideLengths(Block):
    c0c1: NonNegative
    c1c2: NonNegative
    c2c3: NonNegative
    c3c0: NonNegative


#: The values every accepted tag has (``elevation_range_deg`` exists for 360 tag sets only;
#: ``loo_ratio_max`` is a diagnostic, null with its reason where no leave-one-out fit exists).
_ACCEPTED_HAS = (
    "max_angle_deg",
    "rms_mrad",
    "rms_px",
    "max_obs_residual_mrad",
    "corners",
    "ctr",
    "side_lengths_m",
    "ctr_sigma_pred_mm",
)


class TriangulatedTag(Block):
    """§6.4 ``tags[]``: an accepted tag has every value; a rejected one names each failed gate."""

    tag_id: TagId
    status: Literal["accepted", "rejected"]
    reasons: list[TagReason]
    n_centres: Count
    n_observations: Count
    max_angle_deg: NonNegative | None
    rms_mrad: NonNegative | None
    rms_px: NonNegative | None
    max_obs_residual_mrad: NonNegative | None
    loo_ratio_max: NonNegative | None
    corners: TagCorners | None
    ctr: XYZ | None
    side_lengths_m: SideLengths | None
    ctr_sigma_pred_mm: NonNegative | None
    elevation_range_deg: NonNegative | None

    @model_validator(mode="after")
    def _gates(self) -> TriangulatedTag:
        th = TAGSET_THRESHOLDS
        if len(set(self.reasons)) != len(self.reasons):
            raise ValueError(f"{self.tag_id}: a reason is listed twice")
        failed = set()
        if self.n_centres < th["min_centres"]:
            failed.add("too_few_centres")
        if self.max_angle_deg is not None and self.max_angle_deg < th["min_angle_deg"]:
            failed.add("intersection_angle_below_min")
        if self.rms_mrad is not None and self.rms_mrad > th["max_rms_mrad"]:
            failed.add("reprojection_rms_exceeded")
        if self.status == "accepted":
            missing = [k for k in _ACCEPTED_HAS if getattr(self, k) is None]
            if self.reasons or failed or missing:
                raise ValueError(f"{self.tag_id}: accepted, but {sorted(failed) or missing}")
            pts = np.array([getattr(self.corners, c) for c in ids.CORNERS])
            if not np.allclose(
                pts.mean(axis=0), self.ctr, rtol=0, atol=1e-9 * max(1.0, float(np.abs(pts).max()))
            ):
                raise ValueError(f"{self.tag_id}: ctr is the mean of the four corners (AD-4)")
        elif not self.reasons or set(self.reasons) != failed:
            raise ValueError(
                f"{self.tag_id}: rejected for {sorted(self.reasons)}, but its values fail "
                f"{sorted(failed)}"
            )
        return self


class TagOutput(Block):
    file: FileName
    sha256: Sha256
    frame: Frame
    point_kind: Literal["ctr", "corner"]
    n_rows: PositiveInt

    @model_validator(mode="after")
    def _name(self) -> TagOutput:
        stem = "targets" if self.point_kind == "ctr" else "corners"
        if self.file != f"{stem}_{self.frame}.csv":
            raise ValueError(f"outputs[] file {self.file} is not {stem}_{self.frame}.csv (§6.5)")
        return self


class TagSetRecord(Phase10Record):
    RECORD_FILE: ClassVar[str] = "tags.json"
    PREFIX: ClassVar[str] = "tags"
    ID_FIELD: ClassVar[str] = "tagset_id"
    #: ``pose_source.dataset_id`` (TLS_GLOBAL) is the 0C dataset's own id, a word of its user.
    VERBATIM_KEYS: ClassVar[frozenset[str]] = frozenset(
        {
            "path_as_given",
            "pano_convention",
            "image",
            "unregistered_parents",
            "rot_pairwise_max_deg",
            "dataset_id",
        }
    )

    tagset_id: OutputId
    frame: Frame
    pose_source: PoseSource
    detection: DetectionRef
    thresholds: TagSetThresholds = Field(default_factory=TagSetThresholds)
    preconditions: Preconditions
    tags: list[TriangulatedTag]
    outputs: list[TagOutput]

    @model_validator(mode="after")
    def _binding(self) -> TagSetRecord:
        sfm = self.pose_source.kind == "colmap_sfm"
        if self.frame != ("SFM_INTERNAL" if sfm else "TLS_GLOBAL"):
            raise ValueError(
                "frame comes from pose_source only (colmap_sfm → SFM_INTERNAL, "
                "e57_dataset → TLS_GLOBAL; §6.4)"
            )
        pre = self.preconditions
        if sfm and pre.e57 is not None:
            raise ValueError("an SfM tag set has no e57 precondition")
        if not sfm and (pre.e57 is None or pre.pre360 is not None):
            raise ValueError("an E57 tag set has the e57 precondition and no 360 one")
        tag_ids = [t.tag_id for t in self.tags]
        if len(set(tag_ids)) != len(tag_ids):
            raise ValueError("tags[] names a tag twice")
        n_acc = sum(t.status == "accepted" for t in self.tags)
        want = (
            {
                (f"targets_{self.frame}.csv", "ctr", n_acc),
                (f"corners_{self.frame}.csv", "corner", 4 * n_acc),
            }
            if n_acc
            else set()
        )
        if {(o.file, o.point_kind, o.n_rows) for o in self.outputs} != want or len(
            self.outputs
        ) != len(want):
            raise ValueError(
                "outputs[] are the targets and corners CSVs of the accepted tags (§7.1)"
            )
        if {o.file: o.sha256 for o in self.outputs} != self.member_shas():
            raise ValueError("outputs[] and members[] name different files or digests")
        return self


# ---------------------------------------------------------------- §6.8 ReferenceCloudRecord


class PerScan(Block):
    scan_id: Text
    n_points: Count


class BBox(Block):
    min: XYZ
    max: XYZ

    @model_validator(mode="after")
    def _ordered(self) -> BBox:
        if any(a > b for a, b in zip(self.min, self.max, strict=True)):
            raise ValueError("bbox_m.min exceeds bbox_m.max")
        return self


class FullCloud(Block):
    file: Literal["reference_TLS_GLOBAL.ply"]
    sha256: Sha256
    n_points: PositiveInt


REG_SUBSAMPLE_CAP = 2_000_000


class RegSubsample(Block):
    file: Literal["reference_TLS_GLOBAL_reg.ply"]
    sha256: Sha256
    n_points: PositiveInt
    method: Literal["default_rng(0).choice sorted"]
    cap: Literal[2000000]


class ReferenceCloudRecord(Phase10Record):
    RECORD_FILE: ClassVar[str] = "reference.json"
    PREFIX: ClassVar[str] = "ref"
    ID_FIELD: ClassVar[str] = "ref_id"
    #: ``dataset_id`` is the 0C dataset's own id, a word of its user (as in DatumRecord).
    VERBATIM_KEYS: ClassVar[frozenset[str]] = frozenset({"path_as_given", "scan_id", "dataset_id"})

    ref_id: OutputId
    dataset_id: Text
    manifest_sha256: Sha256
    build_config_sha256: Sha256
    staging_sha256: Sha256
    T_tls_from_source: Mat4
    per_scan: list[PerScan] = Field(min_length=1)
    n_points: PositiveInt
    bbox_m: BBox
    full: FullCloud
    reg_subsample: RegSubsample

    @model_validator(mode="after")
    def _consistent(self) -> ReferenceCloudRecord:
        _rigid(self.T_tls_from_source, "T_tls_from_source")
        scans = [s.scan_id for s in self.per_scan]
        if len(set(scans)) != len(scans):
            raise ValueError("per_scan[] names a scan twice")
        if not (sum(s.n_points for s in self.per_scan) == self.n_points == self.full.n_points):
            raise ValueError("n_points, per_scan[] and full.n_points disagree")
        if self.reg_subsample.n_points != min(REG_SUBSAMPLE_CAP, self.n_points):
            raise ValueError("reg_subsample.n_points is min(cap, n_points) (AD-32)")
        files = {
            self.full.file: self.full.sha256,
            self.reg_subsample.file: self.reg_subsample.sha256,
        }
        if files != self.member_shas():
            raise ValueError("full/reg_subsample and members[] name different files or digests")
        return self


# ---------------------------------------------------------------- §6.9 DatumRecord

#: The M0 values the DatumRecord names (TH12–TH16, TH18, TH19, TH24; §5.1).
DATUM_THRESHOLDS: dict[str, Any] = {
    "max_side_err_mm": 20.0,
    "survey_max_diag_err_m": 0.015,
    "survey_max_midpoint_m": 0.010,
    "picked_max_diag_err_m": 0.040,
    "picked_max_midpoint_m": 0.040,
    "min_control": 5,
    "min_check": 4,
    "min_coverage": 0.80,
    "min_s2_s1": 0.03,
    "min_s3_s1": 0.005,
    "min_sigma3_m": 0.10,
    "max_loo_m": 0.10,
    "max_scale_deviation": 0.01,
    "grid_k_open_interval": (0.99, 1.01),
    "target_half_width_m": 0.5,
    "max_centerline_distance_m": 10.0,
}


class DatumThresholds(Block):
    thresholds_id: Literal["phase10-m0"] = "phase10-m0"
    max_side_err_mm: Finite = DATUM_THRESHOLDS["max_side_err_mm"]
    survey_max_diag_err_m: Finite = DATUM_THRESHOLDS["survey_max_diag_err_m"]
    survey_max_midpoint_m: Finite = DATUM_THRESHOLDS["survey_max_midpoint_m"]
    picked_max_diag_err_m: Finite = DATUM_THRESHOLDS["picked_max_diag_err_m"]
    picked_max_midpoint_m: Finite = DATUM_THRESHOLDS["picked_max_midpoint_m"]
    min_control: Count = DATUM_THRESHOLDS["min_control"]
    min_check: Count = DATUM_THRESHOLDS["min_check"]
    min_coverage: Finite = DATUM_THRESHOLDS["min_coverage"]
    min_s2_s1: Finite = DATUM_THRESHOLDS["min_s2_s1"]
    min_s3_s1: Finite = DATUM_THRESHOLDS["min_s3_s1"]
    min_sigma3_m: Finite = DATUM_THRESHOLDS["min_sigma3_m"]
    max_loo_m: Finite = DATUM_THRESHOLDS["max_loo_m"]
    max_scale_deviation: Finite = DATUM_THRESHOLDS["max_scale_deviation"]
    grid_k_open_interval: tuple[Finite, Finite] = DATUM_THRESHOLDS["grid_k_open_interval"]
    target_half_width_m: Finite = DATUM_THRESHOLDS["target_half_width_m"]
    max_centerline_distance_m: Finite = DATUM_THRESHOLDS["max_centerline_distance_m"]

    @model_validator(mode="after")
    def _m0(self) -> DatumThresholds:
        _check_thresholds(self, DATUM_THRESHOLDS)
        return self


class Split(Block):
    control: list[TagId]
    check: list[TagId]
    photo: list[TagId]

    def as_dict(self) -> dict[str, list[str]]:
        return {"control": list(self.control), "check": list(self.check), "photo": list(self.photo)}


class TagSpec(Block):
    family: Literal["tag36h11"]
    side_m: dict[TagId, Positive]
    ids: list[TagId] = Field(min_length=1)


class TlsGlobalDefinition(Block):
    dataset_id: Text
    manifest_sha256: Sha256
    build_config_sha256: Sha256
    camera_mode: Literal["e57_pinhole"]
    source_frame_mode: Text
    T_tls_from_source: Mat4

    @model_validator(mode="after")
    def _rigid(self) -> TlsGlobalDefinition:
        _rigid(self.T_tls_from_source, "tls_global_definition.T_tls_from_source")
        return self


class PickedRef(Block):
    sha256: Sha256
    picked_in_sha256: Sha256


class E57Tags(Block):
    origin: Literal["triangulated", "picked_by_human"]
    tags_json_sha256: Sha256 | None
    picked: PickedRef | None
    side_err_mm: dict[TagId, Finite]

    @model_validator(mode="after")
    def _origin(self) -> E57Tags:
        tri = self.origin == "triangulated"
        if tri != (self.tags_json_sha256 is not None) or tri == (self.picked is not None):
            raise ValueError(
                "e57_tags: triangulated binds tags_json_sha256, picked_by_human binds picked"
            )
        if tri and any(
            abs(e) > DATUM_THRESHOLDS["max_side_err_mm"] for e in self.side_err_mm.values()
        ):
            raise ValueError("e57_tags: a passing record has every E57 side within 20 mm (TH12)")
        return self


class SurveyTag(Block):
    diagonals_used: list[Diagonal] = Field(min_length=1, max_length=2)
    diag_length_err_m: dict[Diagonal, Finite]
    midpoint_disagreement_m: NonNegative | None

    @model_validator(mode="after")
    def _diagonals(self) -> SurveyTag:
        th = DATUM_THRESHOLDS
        if len(set(self.diagonals_used)) != len(self.diagonals_used):
            raise ValueError("survey per_tag: a diagonal is listed twice")
        if set(self.diag_length_err_m) != set(self.diagonals_used):
            raise ValueError("survey per_tag: diag_length_err_m names the diagonals used")
        if (self.midpoint_disagreement_m is None) != (len(self.diagonals_used) == 1):
            raise ValueError("survey per_tag: the midpoint disagreement exists with two diagonals")
        if any(abs(e) > th["survey_max_diag_err_m"] for e in self.diag_length_err_m.values()):
            raise ValueError("diagonal_length_mismatch: a passing record is within 15 mm (TH13)")
        m = self.midpoint_disagreement_m
        if m is not None and m > th["survey_max_midpoint_m"]:
            raise ValueError(
                "diagonal_length_mismatch: a passing record has midpoints within 10 mm (TH13)"
            )
        return self


class SurveyBlock(Block):
    file: Text
    sha256: Sha256
    n_rows: PositiveInt
    axis_order: Literal["ENU", "NEU"]
    coordinate_kind: Literal["local_ground", "projected_grid"]
    k: Finite | None
    #: site.yaml's ``datum.survey.frame_label`` verbatim; null (reason ``not_declared``) when absent.
    frame_label: str | None
    per_tag: dict[TagId, SurveyTag] = Field(min_length=1)

    @model_validator(mode="after")
    def _grid(self) -> SurveyBlock:
        lo, hi = DATUM_THRESHOLDS["grid_k_open_interval"]
        if self.coordinate_kind == "projected_grid" and not (
            self.k is not None and lo < self.k < hi
        ):
            raise ValueError("projected_grid needs a declared 0.99 < k < 1.01 (TH16)")
        if self.coordinate_kind == "local_ground" and self.k is not None:
            raise ValueError("a grid scale k is applied to projected_grid coordinates only")
        return self


class Sim3Diag(Block):
    scale: Positive
    rms_m: NonNegative


class ReflectionTest(Block):
    rms_proper: NonNegative
    rms_reflect: NonNegative
    verdict: Literal["proper"]

    @model_validator(mode="after")
    def _not_better(self) -> ReflectionTest:
        if self.rms_reflect < self.rms_proper:
            raise ValueError(
                "a passing record's reflection fit is not better than the proper one (TH16)"
            )
        return self


class DatumFit(Block):
    model: Literal["SE3"]
    T_tls_from_survey: Mat4
    control_residual_m: dict[TagId, NonNegative]
    loo_residual_m: dict[TagId, NonNegative]
    rms_m: NonNegative
    max_m: NonNegative
    check_residual_m: dict[TagId, NonNegative]
    sim3_diag: Sim3Diag
    reflection_test: ReflectionTest

    @model_validator(mode="after")
    def _gate(self) -> DatumFit:
        th = DATUM_THRESHOLDS
        _rigid(self.T_tls_from_survey, "fit.T_tls_from_survey")
        if set(self.loo_residual_m) != set(self.control_residual_m):
            raise ValueError("fit: loo_residual_m and control_residual_m name the same tags")
        if any(v >= th["max_loo_m"] for v in self.loo_residual_m.values()):
            raise ValueError("a passing record has every control LOO residual below 0.10 m (TH16)")
        if abs(self.sim3_diag.scale - 1.0) > th["max_scale_deviation"]:
            raise ValueError("a passing record has |s_sim3 - 1| <= 0.01 (TH16)")
        return self


def _require_th15(n_control: int, layout: Layout | SupportLayout) -> None:
    th = DATUM_THRESHOLDS
    s1, s2, s3 = layout.sigma_m
    if not s1 >= s2 >= s3:
        raise ValueError("layout.sigma_m is in descending order")
    if (
        n_control < th["min_control"]
        or layout.coverage < th["min_coverage"]
        or layout.s2_s1 < th["min_s2_s1"]
        or layout.s3_s1 < th["min_s3_s1"]
        or s3 < th["min_sigma3_m"]
    ):
        raise ValueError("a passing record's layout meets every TH15 rule")


class Layout(Block):
    n_control: Count
    sigma_m: tuple[NonNegative, NonNegative, NonNegative]
    s2_s1: NonNegative
    s3_s1: NonNegative
    coverage: NonNegative
    chainage_m: dict[TagId, Finite]
    lateral_m: dict[TagId, Finite]
    verdict: Literal["pass"]
    reasons: list[Code]

    @model_validator(mode="after")
    def _passes(self) -> Layout:
        _require_th15(self.n_control, self)
        if self.reasons:
            raise ValueError("a passing record's layout meets every TH15 rule")
        if set(self.chainage_m) != set(self.lateral_m) or len(self.chainage_m) != self.n_control:
            raise ValueError("layout: chainage_m and lateral_m name the control tags")
        return self


class CenterlineRef(Block):
    sha256: Sha256


class ReferenceCloudRef(Block):
    reference_json_sha256: Sha256
    full_sha256: Sha256
    reg_sha256: Sha256


class PnpTag(Block):
    """AD-22: the corners of one tag in the PnP CSV: one diagonal (2) or both (4), never invented."""

    corners: list[CornerName]
    origin: Literal["survey", "e57_triangulated", "picked_by_human"]

    @model_validator(mode="after")
    def _diagonals(self) -> PnpTag:
        if sorted(self.corners) not in (["c0", "c2"], ["c1", "c3"], ["c0", "c1", "c2", "c3"]):
            raise ValueError("pnp_points corners are one complete diagonal or all four (AD-22)")
        return self


class PnpPoints(Block):
    per_tag: dict[TagId, PnpTag]


class DatumOutputs(Block):
    control_csv_sha256: Sha256
    check_csv_sha256: Sha256
    pnp_points_csv_sha256: Sha256


_RANGE_NUMBER = r"-?[0-9]+(?:\.[0-9]+)?(?:e[-+]?[0-9]+)?"
_RANGES = rf"^{_RANGE_NUMBER}:{_RANGE_NUMBER}(,{_RANGE_NUMBER}:{_RANGE_NUMBER})*$"


def _target_ranges(v: str) -> str:
    """AD-8/TH18: ``lo:hi`` pairs joined by ``,``, each ``lo < hi``, ascending, disjoint."""
    import re

    if re.fullmatch(_RANGES, v) is None:
        raise ValueError(f"target_ranges_m {v!r} is not lo:hi[,lo:hi...]")
    pairs = [tuple(float(x) for x in p.split(":")) for p in v.split(",")]
    prev = -math.inf
    for lo, hi in pairs:
        if not (math.isfinite(lo) and math.isfinite(hi) and prev < lo < hi):
            raise ValueError(f"target_ranges_m {v!r} is not ascending, disjoint lo < hi pairs")
        prev = hi
    return v


class DatumRecord(Phase10Record):
    """§6.9, written only when every check passes; bound to no ``site_yaml_sha256`` (P10-T47)."""

    RECORD_FILE: ClassVar[str] = "datum.json"
    PREFIX: ClassVar[str] = "datum"
    ID_FIELD: ClassVar[str] = "datum_id"
    CONTROL_CSV: ClassVar[str] = "targets_TLS_GLOBAL_control.csv"
    CHECK_CSV: ClassVar[str] = "targets_TLS_GLOBAL_check.csv"
    PNP_CSV: ClassVar[str] = "pnp_points_TLS_GLOBAL.csv"
    #: ``dataset_id`` is the 0C dataset's own id, a word of its user (as in TagDetectionRecord).
    VERBATIM_KEYS: ClassVar[frozenset[str]] = frozenset(
        {"path_as_given", "file", "frame_label", "dataset_id"}
    )

    datum_id: OutputId
    basis: Literal["survey", "e57"]
    frame: Literal["TLS_GLOBAL"]
    split: Split
    split_sha256: Sha256
    tag_spec: TagSpec
    tag_spec_sha256: Sha256
    tls_global_definition: TlsGlobalDefinition
    e57_tags: E57Tags
    survey: SurveyBlock | None
    fit: DatumFit | None
    layout: Layout
    target_ranges_m: Annotated[str, AfterValidator(_target_ranges)] | None
    centerline: CenterlineRef
    reference_cloud: ReferenceCloudRef
    pnp_points: PnpPoints
    outputs: DatumOutputs
    register_command_template: Text
    thresholds: DatumThresholds = Field(default_factory=DatumThresholds)

    @model_validator(mode="after")
    def _consistent(self) -> DatumRecord:
        th = DATUM_THRESHOLDS
        sp = self.split
        ts = self.tag_spec
        try:
            split_digest = ids.split_sha256(sp.as_dict())
            spec_digest = ids.tag_spec_sha256(ts.family, ts.side_m, ts.ids)
        except ContractError as e:  # a list naming a tag twice, side_m not naming the ids
            raise ValueError(str(e)) from None
        if self.split_sha256 != split_digest:
            raise ValueError("split_sha256 is not the AD-13 digest of split")
        if self.tag_spec_sha256 != spec_digest:
            raise ValueError("tag_spec_sha256 is not the digest of tag_spec")
        everyone = [*sp.control, *sp.check, *sp.photo]
        if len(set(everyone)) != len(everyone):
            raise ValueError("split lists overlap")
        if not set(everyone) <= set(ts.ids):
            raise ValueError("split names tags outside tag_spec.ids")
        if len(sp.control) < th["min_control"] or len(sp.check) < th["min_check"]:
            raise ValueError("a split has control >= 5 and check >= 4 (TH24)")
        if self.basis == "survey":
            if self.survey is None or self.fit is None or self.target_ranges_m is not None:
                raise ValueError("basis survey has survey and fit blocks and no target_ranges_m")
            if set(self.survey.per_tag) != set(everyone):
                raise ValueError("survey.per_tag names every split tag")
            if set(self.fit.control_residual_m) != set(sp.control):
                raise ValueError("fit residuals name the control tags")
            if set(self.fit.check_residual_m) != set(sp.check):
                raise ValueError("fit.check_residual_m names the check tags")
        elif self.survey is not None or self.fit is not None or self.target_ranges_m is None:
            raise ValueError("basis e57 has target_ranges_m and no survey or fit block")
        if self.e57_tags.origin == "triangulated" and set(self.e57_tags.side_err_mm) != set(
            everyone
        ):
            raise ValueError("e57_tags.side_err_mm names every split tag")
        if set(self.layout.chainage_m) != set(sp.control):
            raise ValueError("layout names the control tags")
        if set(self.pnp_points.per_tag) != set(everyone):
            raise ValueError("pnp_points.per_tag names every split tag")
        o = self.outputs
        want = {
            self.CONTROL_CSV: o.control_csv_sha256,
            self.CHECK_CSV: o.check_csv_sha256,
            self.PNP_CSV: o.pnp_points_csv_sha256,
        }
        if want != self.member_shas():
            raise ValueError("outputs and members[] name different files or digests")
        return self


# ---------------------------------------------------------------- §6.10 TagRegistrationCheckRecord

#: TH17: the one tolerance of register-check, on every tag point (AD-9).
MAX_REDERIVE_DIFF_M = 1e-9


def _ctr_id(v: str) -> str:
    try:
        _, suffix = ids.point_parts(v)
    except ContractError as e:
        raise ValueError(str(e)) from None
    if suffix != ids.CTR:
        raise ValueError(f"{v!r} is not a tag centre T<n>.ctr")
    return v


CtrId = Annotated[str, Field(strict=True), AfterValidator(_ctr_id)]
#: The side of the centerline a tag is on, seen towards increasing chainage (PO 확인).
WallSide = Literal["left", "right"]


class InitialSupport(Block):
    sha256: Sha256
    n_points: Count
    ranges_m: list[tuple[Finite, Finite]] | None


class CheckedRegistration(Block):
    """What ``registration.json`` says. The claim fields are copied and never required (AD-17)."""

    record_sha256: Sha256
    registration_id: Text
    basis: Literal["known_target", "sim3_to_tls"]
    sfm_id: Text
    sfm_model_sha256: Sha256
    initial_support: InitialSupport
    icp_used: Literal[False]
    ransac_fallback_used: Literal[False]
    reference_sha256: Sha256
    claim_allowed: bool
    claim_refusals: list[str]


class RegisterBindings(Block):
    datum_record_sha256: Sha256
    split_sha256: Sha256
    tags_json_sha256: Sha256
    sfm_csv_sha256: Sha256
    control_csv_sha256: Sha256


class Rederive(Block):
    max_point_diff_m: Annotated[NonNegative, Field(le=MAX_REDERIVE_DIFF_M)]
    inlier_mask: dict[CtrId, bool]
    fell_back: Literal[False]


class ExcludedTag(Block):
    id: CtrId
    residual_m: NonNegative
    chainage_m: Finite
    wall_side: WallSide


class SupportLayout(Block):
    sigma_m: tuple[NonNegative, NonNegative, NonNegative]
    s2_s1: NonNegative
    s3_s1: NonNegative
    coverage: NonNegative
    verdict: Literal["pass"]


class RegisterSupport(Block):
    """The control tags of the split, those the fit used and those RANSAC dropped (P10-18). A tag
    in neither list was not in the sensor's tag set."""

    declared: list[CtrId]
    used: list[CtrId]
    excluded_by_ransac: list[ExcludedTag]
    layout: SupportLayout

    @model_validator(mode="after")
    def _passes(self) -> RegisterSupport:
        _require_th15(len(self.used), self.layout)
        return self


class ControlResidual(Block):
    id: CtrId
    residual_m: NonNegative
    xyz: XYZ
    chainage_m: Finite
    wall_side: WallSide


class CheckResidual(Block):
    id: CtrId
    error_m: NonNegative
    error_xyz_m: XYZ
    xyz: XYZ
    chainage_m: Finite
    wall_side: WallSide


class RegisterResiduals(Block):
    control: list[ControlResidual]
    control_loo_m: dict[CtrId, NonNegative]
    check: list[CheckResidual]


class RegisterCheck(Block):
    """§6.10: a registration that passed register-check. M3 and M4 put the same block into their
    records (AD-9)."""

    sensor_id: Text
    registration: CheckedRegistration
    bindings: RegisterBindings
    rederive: Rederive
    support: RegisterSupport
    reflection_test: ReflectionTest
    residuals: RegisterResiduals
    scale: Positive
    status: Literal["ok"]

    @model_validator(mode="after")
    def _one_support(self) -> RegisterCheck:
        used = self.support.used
        excluded = [t.id for t in self.support.excluded_by_ransac]
        mask = self.rederive.inlier_mask
        if mask != {**dict.fromkeys(used, True), **dict.fromkeys(excluded, False)} or len(
            mask
        ) != len(used) + len(excluded):
            raise ValueError("inlier_mask names each used and each excluded tag once")
        if not set(mask) <= set(self.support.declared):
            raise ValueError("the support is made of declared control tags")
        res = self.residuals
        if [t.id for t in res.control] != used or set(res.control_loo_m) != set(used):
            raise ValueError("residuals.control and control_loo_m name the used tags")
        if {t.id for t in res.check} & set(self.support.declared):
            raise ValueError("a control tag, used or excluded, is never a check tag (P10-18)")
        return self


class TagRegistrationCheckRecord(RegisterCheck, Phase10Record):
    """§6.10. It binds the datum record, the tag set, the registration and the two CSVs the fit was
    made from, never ``site_yaml_sha256`` (§6.1 pin order)."""

    RECORD_FILE: ClassVar[str] = "register_check.json"
    PREFIX: ClassVar[str] = "regchk"
    ID_FIELD: ClassVar[str] = "regchk_id"
    #: The ids and the claim sentences are registration.json's words.
    VERBATIM_KEYS: ClassVar[frozenset[str]] = frozenset(
        {"path_as_given", "registration_id", "sfm_id", "claim_refusals"}
    )

    regchk_id: OutputId


# ---------------------------------------------------------------- write and read

R = TypeVar("R", bound=Phase10Record)


def record_bytes(record: Phase10Record) -> bytes:
    """The record JSON to publish: validated again, no NaN token, minegs' strings guarded."""
    cls = type(record)
    data = record.model_dump(mode="json")
    try:
        cls.model_validate(data)
    except ValidationError as e:
        raise AssertionError(f"{cls.__name__} does not validate before it is written: {e}") from e
    require_clean(minegs_strings(data, cls.VERBATIM_KEYS), cls.RECORD_FILE)
    text = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)
    return (text + "\n").encode("utf-8")


def _no_constant(token: str) -> Any:
    raise ValueError(f"the JSON holds {token}, which no Phase 10 record writes")


@dataclass(frozen=True)
class LoadedSet(Generic[R]):
    record: R
    record_sha256: str
    directory: Path


def record_path(directory: str | Path, cls: type[Phase10Record]) -> Path:
    """The record file of the output set *directory* of *cls*, refused when it is not there.

    A set without its record is incomplete ("미완료", AD-14) and is never read. A consumer that
    hashes the record before parsing it (the output id of §8.1) calls this first.
    """
    d = Path(directory)
    what = f"{cls.__name__} output {d}"
    if not d.is_dir():
        raise ContractError(f"{what}: not a directory (an output is {cls.PREFIX}_<id>/)")
    rec_path = d / cls.RECORD_FILE
    if not rec_path.is_file() or rec_path.is_symlink():
        raise ContractError(
            f"{what}: incomplete (미완료): it has no {cls.RECORD_FILE}, so the run that made it "
            "never finished; it is not read (docs/PHASE10_CONTRACT.md AD-14)"
        )
    return rec_path


def load_set(directory: str | Path, cls: type[R]) -> LoadedSet[R]:
    """Read a complete output set of *cls*; refuse an incomplete or altered one (AD-14)."""
    d = Path(directory)
    what = f"{cls.__name__} output {d}"
    rec_path = record_path(d, cls)
    data = rec_path.read_bytes()
    record_sha = ids.sha256_hex(data)
    try:
        raw = json.loads(data.decode("utf-8"), parse_constant=_no_constant)
    except (UnicodeDecodeError, ValueError) as e:
        raise ContractError(f"{rec_path}: not a readable {cls.__name__} ({e})") from None
    if not isinstance(raw, dict):
        raise ContractError(f"{rec_path}: not a readable {cls.__name__} (not a JSON object)")
    try:
        record = cls.from_dict(raw)
    except ContractError as e:
        raise ContractError(f"{rec_path}: {e}") from None
    except ValidationError as e:
        raise ContractError(f"{rec_path}: not a valid {cls.__name__}: {e}") from None
    if d.name != f"{cls.PREFIX}_{record.output_id}":
        raise ContractError(
            f"{rec_path}: its {cls.ID_FIELD} {record.output_id} is not the one its directory "
            f"{d.name} names"
        )
    members = record.member_shas()
    for name, sha in members.items():
        p = d / name
        if not p.is_file() or p.is_symlink():
            raise ContractError(f"{what}: member {name} is missing")
        if sha256_file(p) != sha:
            raise ContractError(
                f"{what}: member {name} changed after it was published (sha256 mismatch)"
            )
    extra = sorted(set(p.name for p in d.iterdir()) - set(members) - {cls.RECORD_FILE})
    if extra:
        raise ContractError(f"{what}: holds files its record does not name: {extra}")
    return LoadedSet(record=record, record_sha256=record_sha, directory=d)


def load_detections(directory: str | Path) -> LoadedSet[TagDetectionRecord]:
    return load_set(directory, TagDetectionRecord)


def load_tag_sheet(directory: str | Path) -> LoadedSet[TagSheetRecord]:
    return load_set(directory, TagSheetRecord)


def load_tagset(directory: str | Path) -> LoadedSet[TagSetRecord]:
    return load_set(directory, TagSetRecord)


def load_reference_cloud(directory: str | Path) -> LoadedSet[ReferenceCloudRecord]:
    return load_set(directory, ReferenceCloudRecord)


def load_datum(directory: str | Path) -> LoadedSet[DatumRecord]:
    return load_set(directory, DatumRecord)


def load_register_check(directory: str | Path) -> LoadedSet[TagRegistrationCheckRecord]:
    return load_set(directory, TagRegistrationCheckRecord)


#: Every Phase 10 record model of M1a (the T122/T123 tests walk them all).
RECORD_MODELS: tuple[type[Phase10Record], ...] = (
    TagDetectionRecord,
    TagSheetRecord,
    TagSetRecord,
    ReferenceCloudRecord,
    DatumRecord,
)

__all__ = [
    "DATUM_THRESHOLDS",
    "DETECTION_REASONS",
    "MAX_REDERIVE_DIFF_M",
    "RECORD_MODELS",
    "TAGSET_THRESHOLDS",
    "Block",
    "ContractRef",
    "DatumRecord",
    "Finite",
    "InputRef",
    "LoadedSet",
    "Member",
    "Phase10Provenance",
    "Phase10Record",
    "ReferenceCloudRecord",
    "RegisterCheck",
    "TagDetectionRecord",
    "TagRegistrationCheckRecord",
    "TagSetRecord",
    "TagSheetRecord",
    "current_provenance",
    "load_datum",
    "load_detections",
    "load_reference_cloud",
    "load_register_check",
    "load_set",
    "load_tag_sheet",
    "load_tagset",
    "record_bytes",
    "record_path",
]
