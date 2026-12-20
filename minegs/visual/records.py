"""``VisualRunRecord`` (docs/PHASE9_CONTRACT.md §4.2) and ``check_visual``, the reader every
consumer of a visual run goes through.

A visual run is ``<out_root>/<visual_id>/``: ``visual.json`` (this record), the labelled model
``model/<visual_id>.ply``, ``trainer_input/``, ``trainer/`` and ``log/``. It is written in
``<visual_id>.partial/`` and renamed when complete (AD-10), so a ``.partial`` directory is never a
result.

The record is strict at every depth (``extra="forbid"``) and carries ``metric: false``,
``frame: "SFM_INTERNAL"`` and ``unit: "arbitrary"`` as Literals that are always written, so the
file cannot be read as a manifest, an e2e config or a section record (§5.1 3), and an edited
copy that says otherwise does not load. Loading is strict as well: the file must carry every
top-level key itself (a default never stands in for ``metric``), and a boolean or integer value
must have its own JSON type (``"metric": 0`` is not ``false``). It records no path outside its
own directory (§4.2): inputs are named by id and digest, its own files by paths relative to the
run directory.
"""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Annotated, Any, ClassVar, Literal

import numpy as np
from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from minegs.core.config import VersionedModel
from minegs.core.errors import ContractError
from minegs.core.provenance import ProvenanceRecord, sha256_file
from minegs.ingest.video.models import ExtractionMethod, FrameSetKind
from minegs.train.backends.gsplat import PINNED_GSPLAT, UPSTREAM_TRAINER_SHA256
from minegs.visual.model_ply import is_ply_file, require_sfm_internal_ply
from minegs.visual.profiles import DATA_FACTORS
from minegs.viz.gaussians import load_gaussians
from minegs.viz.wording import VISUAL_RUN_PURPOSE

VISUAL_FILE = "visual.json"
PARTIAL_SUFFIX = ".partial"
#: ``make_id("visual")`` (``core/provenance.py``): ``visual_<YYYYMMDD>_<hex6>``.
VISUAL_ID_RE = re.compile(r"visual_\d{8}_[0-9a-f]{6}")
#: The trainer input's binary model, relative to the run directory (§5.3 4).
SPARSE_BIN_DIR = "trainer_input/sparse/0"
SPARSE_BIN_FILES = ("cameras.bin", "images.bin", "points3D.bin")
#: ``trainer.argv`` placeholders (§4.2): no absolute path enters the record.
ARGV_PYTHON = "<python>"
ARGV_TRAINER = "<upstream_trainer>"
ARGV_DATA_DIR = "trainer_input"
ARGV_RESULT_DIR = "trainer"


def _is_absolute_anywhere(p: str) -> bool:
    return PurePosixPath(p).is_absolute() or PureWindowsPath(p).is_absolute()


def _relative_inside(p: str) -> bool:
    """A path relative to the run directory that does not climb out of it (either separator)."""
    norm = p.replace("\\", "/")
    return bool(norm) and not _is_absolute_anywhere(p) and ".." not in PurePosixPath(norm).parts


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _exact_type(*types: type, what: str) -> BeforeValidator:
    """A value of exactly one of *types*, as the file wrote it.

    pydantic compares a ``Literal`` by equality and coerces a ``bool`` in lax mode, and in Python
    ``0 == False``, ``1 == True`` and ``4.0 == 4``: a file saying ``"metric": 0``,
    ``"exit_code": 0.0`` or ``"real_training_execution": "false"`` would load as the constant.
    ``strict=True`` does not reach a ``Literal`` (pydantic 2.14 refuses the constraint there), so
    the type is checked before the value (§5.1 3: the record is read strictly).
    """

    def check(v: Any) -> Any:
        if type(v) not in types:
            raise ValueError(f"must be {what} as written, not {type(v).__name__} {v!r}")
        return v

    return BeforeValidator(check)


_JSON_BOOL = _exact_type(bool, what="JSON true or false")
_JSON_BOOL_OR_NULL = _exact_type(bool, type(None), what="JSON true, false or null")
_JSON_INT = _exact_type(int, what="a JSON integer")


# ---------------------------------------------------------------- source


class ExtractionBlock(_Strict):
    """``FrameSetRecord.extraction`` without ``argv`` (it holds absolute input paths, §4.2)."""

    method: ExtractionMethod
    real_execution: Annotated[bool, _JSON_BOOL]
    fps: float | None


class PanoConventionBlock(_Strict):
    """``FrameSetRecord.pano_convention``, copied (``source`` and ``vendor`` are input words)."""

    az_sign: int
    el_flip: Annotated[bool, _JSON_BOOL]
    az_offset_deg: float
    source: str
    vendor: str | None


class SourceBlock(_Strict):
    frameset_id: str = Field(min_length=1)
    kind: FrameSetKind
    source_name: str | None
    source_sha256: str | None
    images_sha256: str = Field(min_length=1)
    source_type: Literal["file", "directory"]
    #: The SOURCE directory's tree digest; only ``visual run`` (which sees SOURCE) writes one.
    source_tree_sha256: str | None
    extraction: ExtractionBlock
    #: First line of ``ffmpeg -version`` at training time, ``"unknown"``, or null (§5.9).
    ffmpeg_version_probe: str | None
    pano_convention: PanoConventionBlock | None
    camera_preset: Literal["theta"] | None
    preset_status: Literal["unverified"] | None
    projection_evidence: (
        Literal[
            "spherical_v1_equirectangular",
            "ricoh_image_type_equirectangular",
            "gpano_equirectangular",
            "absent",
        ]
        | None
    )

    @model_validator(mode="after")
    def _consistent(self) -> SourceBlock:
        if (self.camera_preset is None) != (self.preset_status is None):
            raise ValueError("camera_preset and preset_status are both set or both null")
        if self.camera_preset is not None and (
            self.kind != "video360" or self.pano_convention is None
        ):
            raise ValueError("camera_preset 'theta' needs kind video360 and a pano_convention")
        if self.projection_evidence is not None and self.camera_preset is None:
            raise ValueError("projection_evidence is read only for camera_preset 'theta'")
        if self.source_type == "file" and self.source_tree_sha256 is not None:
            raise ValueError("source_tree_sha256 is for a directory SOURCE only")
        return self


# ---------------------------------------------------------------- sfm


class SfmOptionsBlock(_Strict):
    camera_model: str
    fix_intrinsics: Annotated[bool, _JSON_BOOL]
    #: Copied from the SfM record (COLMAP option names and values, input words).
    extra: dict[str, str]


class RigFramesBlock(_Strict):
    """From the SfM model's ``frames.txt`` (360 only; recorded, never judged, #13)."""

    frame_count: int = Field(ge=0)
    max_frame_size: int = Field(ge=0)


class SfmBlock(_Strict):
    sfm_id: str = Field(min_length=1)
    backend: str = Field(min_length=1)
    backend_version: str | None
    mapper: str = Field(min_length=1)
    model_sha256: str = Field(min_length=1)
    registered_images: int = Field(gt=0)
    points: int = Field(gt=0)
    real_sfm_execution: Annotated[bool, _JSON_BOOL]
    options: SfmOptionsBlock
    rig_frames: RigFramesBlock | None


# ---------------------------------------------------------------- trainer input


class DownscaleBlock(_Strict):
    """``stage_downscaled``'s dict kept whole; ``mode "none"`` for data_factor 1 (§5.3 5)."""

    mode: Literal["minegs_png", "upstream_resize_from_jpg", "none"]
    rule: str | None
    folder: str | None
    factor: int | None = None
    pillow: str | None = None

    @model_validator(mode="after")
    def _none_is_empty(self) -> DownscaleBlock:
        if self.mode == "none" and (self.rule, self.folder, self.factor) != (None, None, None):
            raise ValueError("downscale mode 'none' has no rule, folder or factor")
        if self.mode != "none" and (self.rule is None or self.folder is None):
            raise ValueError(f"downscale mode {self.mode!r} names its rule and folder")
        return self


class CameraAsRead(_Strict):
    """A camera of the trainer input's ``cameras.bin`` as read back (what the trainer reads)."""

    camera_id: int
    model: str
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    params: list[float]


class CropIntrinsicsDrift(_Strict):
    """A 360 crop camera: the frame set's crop intrinsics next to the model's (record only).

    Both as COLMAP ``PINHOLE``-style parameter lists (``[fx, fy, cx, cy]`` for a crop).
    """

    camera_id: int
    record_K: list[float]
    model_K: list[float]


class TrainerInputBlock(_Strict):
    images: int = Field(gt=0)
    link_mode: Literal["hardlink", "copy", "mixed"]
    #: Within the source kind's allowed set (§5.7), checked by ``VisualRunRecord``.
    data_factor: Annotated[Literal[1, 2, 4], _JSON_INT]
    downscale: DownscaleBlock
    sparse_source: Literal["converted_from_txt"]
    sparse_txt_model_sha256: str = Field(min_length=1)
    #: ``{"cameras.bin": sha, "images.bin": sha, "points3D.bin": sha}``.
    sparse_bin_sha256: dict[str, str]
    cameras_as_read: list[CameraAsRead] = Field(min_length=1)
    crop_intrinsics_drift: list[CropIntrinsicsDrift] | None

    @field_validator("sparse_bin_sha256")
    @classmethod
    def _three_bins(cls, v: dict[str, str]) -> dict[str, str]:
        if sorted(v) != sorted(SPARSE_BIN_FILES) or not all(v.values()):
            raise ValueError(f"sparse_bin_sha256 names exactly {list(SPARSE_BIN_FILES)}")
        return v

    @model_validator(mode="after")
    def _downscale_matches_factor(self) -> TrainerInputBlock:
        if (self.downscale.mode == "none") != (self.data_factor == 1):
            raise ValueError("downscale mode is 'none' exactly when data_factor is 1")
        if self.data_factor != 1 and self.downscale.factor != self.data_factor:
            raise ValueError("downscale.factor differs from data_factor")
        return self


# ---------------------------------------------------------------- trainer


class ProfileBlock(_Strict):
    name: Literal["preview", "full"]
    max_steps: int = Field(gt=0)
    data_factor: Annotated[Literal[1, 2, 4], _JSON_INT]
    #: One upstream locator per value (§5.7); no number of minegs' own.
    sources: list[str] = Field(min_length=1)


class InterpreterBlock(_Strict):
    route: Literal["same_interpreter"]
    python_version: str = Field(min_length=1)


class TrainerEnvBlock(_Strict):
    CUDA_VISIBLE_DEVICES: str = Field(min_length=1)


class TrainerBlock(_Strict):
    upstream: Literal["gsplat examples/simple_trainer.py"]
    gsplat_version: str | None
    upstream_trainer_sha256: str | None
    preset: Literal["default"]
    profile: ProfileBlock
    #: The argv that ran, with ``<python>``, ``<upstream_trainer>``, ``trainer_input`` and
    #: ``trainer`` in place of the interpreter, the trainer file, ``--data_dir`` and
    #: ``--result_dir`` (§4.2).
    argv: list[str] = Field(min_length=2)
    interpreter: InterpreterBlock
    env: TrainerEnvBlock
    cfg_yml_sha256: str = Field(min_length=1)
    config_matches_request: Annotated[Literal[True], _JSON_BOOL]
    normalize_world_space: Annotated[Literal[False], _JSON_BOOL]
    viewer_disabled: Annotated[Literal[True], _JSON_BOOL]
    masks_used_by_trainer: Annotated[Literal[False], _JSON_BOOL]

    @field_validator("argv")
    @classmethod
    def _placeholders(cls, v: list[str]) -> list[str]:
        if v[:2] != [ARGV_PYTHON, ARGV_TRAINER]:
            raise ValueError(f"argv starts with {ARGV_PYTHON!r}, {ARGV_TRAINER!r}")
        for flag, value in (("--data_dir", ARGV_DATA_DIR), ("--result_dir", ARGV_RESULT_DIR)):
            at = [i for i, a in enumerate(v) if a == flag]
            if len(at) != 1 or at[0] + 1 >= len(v) or v[at[0] + 1] != value:
                raise ValueError(f"argv has {flag} {value!r} exactly once")
        absolute = [a for a in v if _is_absolute_anywhere(a)]
        if absolute:
            raise ValueError(f"argv holds absolute paths {absolute}; the record names none")
        return v


# ---------------------------------------------------------------- execution, model, display


class ExecutionBlock(_Strict):
    real_training_execution: Annotated[bool, _JSON_BOOL]
    runner: str = Field(pattern=r"^(native|substituted_[A-Za-z0-9_]+)$")
    gpu_model: str | None
    #: The real ``torch.cuda.is_available()`` probe (null when torch is absent), also when the
    #: trainer was substituted.
    torch_cuda_available: Annotated[bool | None, _JSON_BOOL_OR_NULL]
    #: A record is written only for a trainer that exited 0 (§4.2).
    exit_code: Annotated[Literal[0], _JSON_INT]
    started_at: str = Field(min_length=1)
    finished_at: str = Field(min_length=1)


class ModelBlock(_Strict):
    #: ``model/<visual_id>.ply``, relative to the run directory.
    path: str
    sha256: str = Field(min_length=1)
    size_bytes: int = Field(gt=0)
    gaussian_count: int = Field(gt=0)
    sh_degree: Annotated[Literal[0, 1, 2, 3], _JSON_INT]
    frame_comment: Literal["SFM_INTERNAL"]


class DisplayInputs(_Strict):
    camera_count: int = Field(gt=0)
    #: The unweighted mean of the cameras' unit up vectors, not normalised (§5.6).
    mean_up: list[float] = Field(min_length=3, max_length=3)


class DisplayBlock(_Strict):
    """The display up axis (AD-7, §5.6): a rotation only, recorded; the model file is not turned."""

    up_axis_rotation: list[list[float]]
    method: str = Field(min_length=1)
    inputs: DisplayInputs
    applied_to_model_file: Annotated[Literal[False], _JSON_BOOL]

    @field_validator("up_axis_rotation")
    @classmethod
    def _proper_rotation(cls, v: list[list[float]]) -> list[list[float]]:
        R = np.asarray(v, dtype=np.float64)
        if R.shape != (3, 3) or not np.all(np.isfinite(R)):
            raise ValueError("up_axis_rotation is a finite 3x3 matrix")
        if not np.allclose(R @ R.T, np.eye(3), atol=1e-6):
            raise ValueError("up_axis_rotation is not orthonormal")
        if abs(float(np.linalg.det(R)) - 1.0) > 1e-6:
            raise ValueError("up_axis_rotation has det != +1 (a reflection is not a rotation)")
        return v

    @model_validator(mode="after")
    def _rotation_takes_mean_up_to_z(self) -> DisplayBlock:
        """§5.6: R takes the normalised mean up to +z, and a mean of unit vectors has a norm in
        (0, 1]."""
        m = np.asarray(self.inputs.mean_up, dtype=np.float64)
        norm = float(np.linalg.norm(m))
        if not (np.all(np.isfinite(m)) and 0.0 < norm <= 1.0 + 1e-9):
            raise ValueError(
                f"inputs.mean_up {self.inputs.mean_up} has norm {norm}: the mean of the cameras' "
                "unit up vectors has a norm in (0, 1]"
            )
        R = np.asarray(self.up_axis_rotation, dtype=np.float64)
        if not np.allclose(R @ (m / norm), [0.0, 0.0, 1.0], atol=1e-6):
            raise ValueError("up_axis_rotation does not take inputs.mean_up to +z (§5.6)")
        return self


# ---------------------------------------------------------------- the record


class VisualRunRecord(VersionedModel):
    """``<out_root>/<visual_id>/visual.json`` — one visual run, NOT METRIC (§4.2)."""

    SCHEMA_VERSION: ClassVar[str] = "1.0"

    visual_id: str
    created_at: str = Field(min_length=1)
    purpose: Literal[VISUAL_RUN_PURPOSE] = VISUAL_RUN_PURPOSE
    #: Always written (a default is dumped like any value), always false. The defaults of the
    #: constants below serve keyword construction only: ``from_dict`` (the file) needs every key.
    metric: Annotated[Literal[False], _JSON_BOOL] = False
    frame: Literal["SFM_INTERNAL"] = "SFM_INTERNAL"
    unit: Literal["arbitrary"] = "arbitrary"
    source: SourceBlock
    sfm: SfmBlock
    trainer_input: TrainerInputBlock
    trainer: TrainerBlock
    execution: ExecutionBlock
    model: ModelBlock
    display: DisplayBlock
    claims: list[str] = Field(default_factory=list)
    provenance: ProvenanceRecord

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> VisualRunRecord:
        """The record a file holds: every top-level key must be in the file itself.

        Keyword construction fills ``schema_version``, ``purpose``, ``metric``, ``frame``,
        ``unit`` and ``claims`` from their defaults, so the training gate need not name them and
        the dump always holds them. A file is read strictly (§5.1 3): a default never stands in
        for a key the file does not carry, so a ``visual.json`` that has lost ``metric`` does not
        load (AD-2, V-T21).
        """
        missing = [k for k in cls.model_fields if k not in data]
        if missing:
            raise ContractError(
                f"{cls.__name__}: the record does not carry {', '.join(missing)}; a "
                f"{VISUAL_FILE} states every key itself (docs/PHASE9_CONTRACT.md §4.2)"
            )
        return super().from_dict(data)

    @field_validator("visual_id")
    @classmethod
    def _id(cls, v: str) -> str:
        if not VISUAL_ID_RE.fullmatch(v):
            raise ValueError(f"visual_id {v!r} is not visual_<YYYYMMDD>_<hex6>")
        return v

    @field_validator("claims")
    @classmethod
    def _no_claims(cls, v: list[str]) -> list[str]:
        if v:
            raise ValueError("a visual run makes no claims; claims stays []")
        return v

    @model_validator(mode="after")
    def _consistent(self) -> VisualRunRecord:
        if self.model.path != f"model/{self.visual_id}.ply":
            raise ValueError(f"model.path is model/{self.visual_id}.ply")
        if self.provenance.parent_ids != [self.source.frameset_id, self.sfm.sfm_id]:
            raise ValueError("provenance.parent_ids is [source.frameset_id, sfm.sfm_id]")
        outside = [a.path for a in self.provenance.source_assets if not _relative_inside(a.path)]
        if outside:
            raise ValueError(f"provenance assets {outside} are not inside the run directory")
        if self.trainer.profile.data_factor != self.trainer_input.data_factor:
            raise ValueError("trainer.profile.data_factor differs from trainer_input.data_factor")
        allowed = DATA_FACTORS[self.source.kind]
        if self.trainer_input.data_factor not in allowed:
            raise ValueError(
                f"data_factor {self.trainer_input.data_factor} is not allowed for kind "
                f"{self.source.kind} (allowed: {', '.join(map(str, allowed))}; §5.7)"
            )
        if self.trainer_input.sparse_txt_model_sha256 != self.sfm.model_sha256:
            raise ValueError("trainer_input.sparse_txt_model_sha256 differs from sfm.model_sha256")
        if self.source.kind != "video360" and (
            self.sfm.rig_frames is not None or self.trainer_input.crop_intrinsics_drift is not None
        ):
            raise ValueError("rig_frames and crop_intrinsics_drift are recorded for video360 only")
        ex = self.execution
        if ex.real_training_execution and not (
            ex.runner == "native"
            and ex.torch_cuda_available is True
            and self.trainer.gsplat_version == PINNED_GSPLAT
            and self.trainer.upstream_trainer_sha256 == UPSTREAM_TRAINER_SHA256
        ):
            raise ValueError(
                "real_training_execution is true only for the native runner with the pinned "
                "trainer file and gsplat on a CUDA device (AD-9)"
            )
        return self


# ---------------------------------------------------------------- the wording guard's view

#: Record paths whose values are copied from inputs or are identifiers, digests, times or
#: versions: the §5.2 guard does not read them (contract §5.2 "verbatim"). Segments are keys;
#: ``[]`` is any list element; ``*`` is any key. The key that leads to a verbatim value is still a
#: record key; the keys *inside* a verbatim value are not.
VERBATIM_PATHS: tuple[str, ...] = (
    "visual_id",
    "created_at",
    "source.frameset_id",
    "source.source_name",
    "source.source_sha256",
    "source.images_sha256",
    "source.source_tree_sha256",
    "source.ffmpeg_version_probe",
    "source.pano_convention.source",
    "source.pano_convention.vendor",
    "sfm.sfm_id",
    "sfm.backend_version",
    "sfm.model_sha256",
    "sfm.options.extra",
    "trainer_input.sparse_txt_model_sha256",
    "trainer_input.sparse_bin_sha256.*",
    "trainer_input.cameras_as_read[].model",
    "trainer_input.downscale.pillow",
    "trainer.gsplat_version",
    "trainer.upstream_trainer_sha256",
    "trainer.cfg_yml_sha256",
    "trainer.interpreter.python_version",
    "execution.gpu_model",
    "execution.started_at",
    "execution.finished_at",
    "model.sha256",
    "provenance",
)


def _segments(path: str) -> tuple[str, ...]:
    out: list[str] = []
    for part in path.split("."):
        out += [part[:-2], "[]"] if part.endswith("[]") else [part]
    return tuple(out)


_VERBATIM_SEGMENTS = tuple(_segments(p) for p in VERBATIM_PATHS)


def _is_verbatim(at: tuple[str, ...]) -> bool:
    return any(
        len(p) == len(at)
        and all(s == a or (s == "*" and a != "[]") for s, a in zip(p, at, strict=True))
        for p in _VERBATIM_SEGMENTS
    )


def _walk(node: Any, at: tuple[str, ...], keys: list[str], strings: list[str]) -> None:
    if _is_verbatim(at):
        return
    if isinstance(node, dict):
        for k, v in node.items():
            keys.append(str(k))
            _walk(v, (*at, str(k)), keys, strings)
    elif isinstance(node, list):
        for v in node:
            _walk(v, (*at, "[]"), keys, strings)
    elif isinstance(node, str):
        strings.append(node)


def _as_json(rec: VisualRunRecord | dict) -> dict:
    return rec.model_dump(mode="json") if isinstance(rec, BaseModel) else rec


def record_keys(rec: VisualRunRecord | dict) -> list[str]:
    """Every key of the record at every depth, except keys inside a verbatim value."""
    keys: list[str] = []
    _walk(_as_json(rec), (), keys, [])
    return keys


def minegs_strings(rec: VisualRunRecord | dict) -> list[str]:
    """Every string value of the record that minegs wrote (verbatim values left out)."""
    strings: list[str] = []
    _walk(_as_json(rec), (), [], strings)
    return strings


# ---------------------------------------------------------------- check_visual


def _sha_size(path: Path) -> tuple[str, int]:
    return sha256_file(path), path.stat().st_size


def _raise(e: OSError) -> None:
    raise e


def _walk_tree(directory: Path) -> list[Path]:
    """Every file under *directory*; a directory symlink or a non-regular file is refused.

    ``os.walk`` skips a directory it cannot list unless ``onerror`` says otherwise; a directory
    that was not read is one that was not checked, so its ``OSError`` is raised (and becomes
    ``ContractError`` in ``check_visual_tree``).
    """
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(directory, onerror=_raise, followlinks=False):
        here = Path(dirpath)
        for d in dirnames:
            if (here / d).is_symlink():
                raise ContractError(
                    f"{here / d}: a directory symlink in a visual tree; the visual path writes "
                    "none and its contents are outside what check_visual reads"
                )
        for name in filenames:
            p = here / name
            if not stat.S_ISREG(os.stat(p).st_mode):
                raise ContractError(f"{p}: not a regular file; a visual tree holds files only")
            files.append(p)
    return sorted(files)


def check_visual_tree(directory: str | Path, rec: VisualRunRecord) -> None:
    """Every check of ``check_visual`` except the ``.partial`` name and the record load.

    The training gate runs this on ``<visual_id>.partial/`` before it writes ``visual.json``:
    the model file against the record (sha256, size, the SFM_INTERNAL label as ``read_ply``
    reads it, the Gaussian property contract, count and SH degree), the trainer input's ``.bin``
    files against their digests, then every file of the tree, by content: any file ``read_ply``
    would read as a PLY must carry the SFM_INTERNAL label (§4.2, §5.1 2).
    """
    d = Path(directory)
    try:
        model = d / rec.model.path
        if not model.is_file():
            raise ContractError(f"{model}: the model file the record names is missing")
        sha, size = _sha_size(model)
        if (sha, size) != (rec.model.sha256, rec.model.size_bytes):
            raise ContractError(
                f"{model}: sha256 {sha} / {size} bytes, but the record says "
                f"{rec.model.sha256} / {rec.model.size_bytes} bytes"
            )
        require_sfm_internal_ply(model)
        gs = load_gaussians(model)
        if gs.frame != "SFM_INTERNAL":
            raise ContractError(f"{model}: the model reads as frame {gs.frame}, not SFM_INTERNAL")
        if (len(gs), gs.sh_degree) != (rec.model.gaussian_count, rec.model.sh_degree):
            raise ContractError(
                f"{model}: {len(gs)} Gaussians of SH degree {gs.sh_degree}, but the record says "
                f"{rec.model.gaussian_count} of degree {rec.model.sh_degree}"
            )
        for name in SPARSE_BIN_FILES:
            p = d / SPARSE_BIN_DIR / name
            if not p.is_file():
                raise ContractError(f"{p}: missing; the record names it")
            got = sha256_file(p)
            if got != rec.trainer_input.sparse_bin_sha256[name]:
                raise ContractError(
                    f"{p}: sha256 {got}, but the record says "
                    f"{rec.trainer_input.sparse_bin_sha256[name]}"
                )
        # §5.3 4 and AD-5: the trainer input's model is these three files in sparse/0 and
        # nothing else (no rigs.bin, frames.bin or *.txt, no second model directory).
        bin_dir = d / SPARSE_BIN_DIR
        for where, expected in (
            (bin_dir.parent, [bin_dir.name]),
            (bin_dir, sorted(SPARSE_BIN_FILES)),
        ):
            held = sorted(p.name for p in where.iterdir())
            if held != expected:
                raise ContractError(
                    f"{where}: holds {held}, where the trainer input holds exactly {expected} "
                    "(docs/PHASE9_CONTRACT.md §5.3 4)"
                )
        for p in _walk_tree(d):
            if is_ply_file(p):
                require_sfm_internal_ply(p)
    except OSError as e:
        raise ContractError(f"{d}: cannot read the visual tree ({e})") from e


def check_visual(directory: str | Path) -> VisualRunRecord:
    """Load and check one visual run (§4.2): what the viewer, export and launcher read.

    Refused: a ``.partial`` directory (an unfinished write), a directory without
    ``visual.json`` or with one that cannot be read or does not load strictly, and everything
    ``check_visual_tree`` refuses.
    """
    try:
        # Resolved first: ".", "<id>.partial/model/.." or a symlink name a .partial directory
        # just as its own name does (AD-10: every consumer refuses a .partial).
        d = Path(directory).resolve()
    except (OSError, RuntimeError) as e:  # RuntimeError: a symlink loop before Python 3.13
        raise ContractError(f"{directory}: cannot resolve the path ({e})") from e
    if d.name.endswith(PARTIAL_SUFFIX):
        raise ContractError(
            f"{d}: a {PARTIAL_SUFFIX} directory is an unfinished write, not a visual run"
        )
    try:
        if not d.is_dir():
            raise ContractError(f"{d}: not a visual run (not a directory)")
        path = d / VISUAL_FILE
        if not path.is_file():
            raise ContractError(f"{d}: not a visual run (no {VISUAL_FILE})")
        rec = VisualRunRecord.load(path)
    except (OSError, RecursionError) as e:
        # The record load maps only parse errors: a visual.json this process may not read
        # (EACCES) or one nested too deeply for the JSON decoder is a damaged run too, refused
        # like any other (exit 2), never a traceback (exit 1).
        raise ContractError(f"{d}: cannot read {VISUAL_FILE} ({type(e).__name__}: {e})") from e
    check_visual_tree(d, rec)
    return rec


def find_visual_runs(out_root: str | Path) -> list[tuple[VisualRunRecord, Path]]:
    """The visual runs directly under *out_root*: child directories that pass ``check_visual``.

    Files (``<visual_id>.failed.log``, the lock file) and ``.partial`` directories are never
    listed, nor is a directory that fails the check.
    """
    root = Path(out_root)
    if not root.is_dir():
        return []
    runs: list[tuple[VisualRunRecord, Path]] = []
    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.is_symlink() or child.name.endswith(PARTIAL_SUFFIX):
            continue
        try:
            runs.append((check_visual(child), child))
        except ContractError:
            continue
    return runs


__all__ = [
    "ARGV_DATA_DIR",
    "ARGV_PYTHON",
    "ARGV_RESULT_DIR",
    "ARGV_TRAINER",
    "PARTIAL_SUFFIX",
    "SPARSE_BIN_DIR",
    "SPARSE_BIN_FILES",
    "VERBATIM_PATHS",
    "VISUAL_FILE",
    "VISUAL_ID_RE",
    "CameraAsRead",
    "CropIntrinsicsDrift",
    "DisplayBlock",
    "DisplayInputs",
    "DownscaleBlock",
    "ExecutionBlock",
    "ExtractionBlock",
    "InterpreterBlock",
    "ModelBlock",
    "PanoConventionBlock",
    "ProfileBlock",
    "RigFramesBlock",
    "SfmBlock",
    "SfmOptionsBlock",
    "SourceBlock",
    "TrainerBlock",
    "TrainerEnvBlock",
    "TrainerInputBlock",
    "VisualRunRecord",
    "check_visual",
    "check_visual_tree",
    "find_visual_runs",
    "minegs_strings",
    "record_keys",
]
