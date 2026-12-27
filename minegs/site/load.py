"""The site.yaml loader (docs/PHASE10_CONTRACT.md §6.1, AD-13, AD-25, AD-26, AD-27, §8.3).

:func:`load_site` reads ``site.yaml`` into a :class:`SiteRecord` in the order AD-27 fixes:

1. the suffix is exactly ``.yaml`` or ``.yml`` (``site.YAML`` would be read as JSON by
   ``load_structured``; P10-T32);
2. ``read_user_text`` (UTF-8, BOM accepted; cp949 is refused with a sentence, P10-T31);
3. a PyYAML ``SafeLoader`` subclass that refuses a key stated twice at any depth (P10-T28) and the
   merge key ``<<`` (which would let one mapping override another silently); a YAML error is
   reported by position, never by content;
4. the model, ``extra="forbid"`` at every depth: ids are strings YAML did not convert (``07``,
   ``010``, ``no`` → "tag id must be a quoted string", P10-T29), pins are lower-case 64 hex, the
   split/sensor/combined/artifact rules of §6.1 and §13.6, and every path by AD-27 (relative to
   the site.yaml folder or absolute POSIX; P10-T33) and outside a Phase 8/9 tree (AD-26, P10-T27).

:func:`verify_pins` then reads the digest of every pin: a file pin is the file's sha256, a
directory pin the sha256 of the record JSON in it (P10-T34 "sha256 mismatch"). A Phase 10 record
directory is read with ``load_set``, which refuses a directory without its record as incomplete
(미완료, AD-14) and re-hashes its members.

**Free text never reaches a console.** ``description``, ``exclude.reason``, ``survey.frame_label``
and ``picked.tool``/``picked.operator`` are verbatim fields (AD-25, §11): no message here quotes
them, and a validation error is reported as location + rule only (pydantic's ``input_value`` is
never shown).
"""

from __future__ import annotations

import math
import os
import re
from collections.abc import Collection, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, ClassVar, Literal

import yaml
from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Discriminator,
    Field,
    Tag,
    ValidationError,
    ValidationInfo,
    model_validator,
)

from minegs.core.config import VersionedModel
from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.core.textio import read_user_text
from minegs.site import ids
from minegs.site.paths import refuse_phase9_workdir, refuse_visual_tree, resolve_site_path
from minegs.viz.wording import ranking_violations

SITE_SUFFIXES: tuple[str, ...] = (".yaml", ".yml")
SITE_SCHEMA_VERSIONS: tuple[str, ...] = ("1.0", "1.1")
#: ``site_id``, ``sensor_id``, ``combined_id`` and ``row_id`` (§6.1, AD-25).
SITE_ID_PATTERN = r"^[a-z0-9][a-z0-9_-]{0,31}$"
#: The two steps whose surfaces a ``minegs_surface`` sensor pins (P10-35, §13.6).
SURFACE_STEPS: tuple[str, ...] = ("15000", "30000")
#: The record JSON a directory pin names, by artifact (constants pinned by a test to the
#: modules that write them: FRAMESET_FILE, SFM_FILE, REGISTRATION_FILE, MANIFEST_FILE,
#: SURFACE_FILE, the run record and the Phase 10 records' RECORD_FILE).
RECORD_FILES: dict[str, str] = {
    "frameset": "frameset.json",
    "sfm": "sfm.json",
    "detections": "tag_detections.json",
    "tags": "tags.json",
    "registration": "registration.json",
    "dataset": "manifest.json",
    "run": "run.json",
    "surface": "surface.json",
    "e57_dataset": "manifest.json",
    "reference_cloud": "reference.json",
    "e57_tags": "tags.json",
    "datum": "datum.json",
}
#: The same for the pins only an ``xgrids_k2`` sensor has (``minegs.site.k2_records``).
K2_RECORD_FILES: dict[str, str] = {
    "k2_import": "k2_import.json",
    "k2_registration": "metric_registration.json",
}

_YAML_MERGE = "tag:yaml.org,2002:merge"


# ---------------------------------------------------------------- YAML


class _DuplicateKey(yaml.constructor.ConstructorError):
    def __init__(self, key: str, mark: yaml.Mark) -> None:
        super().__init__(None, None, f"duplicate key {key}", mark)
        self.key = key


class _MergeKey(yaml.constructor.ConstructorError):
    pass


class _SiteLoader(yaml.SafeLoader):
    """SafeLoader that refuses a key stated twice in one mapping, at every depth (AD-27)."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        seen: set[str] = set()
        for k, _ in node.value:
            if k.tag == _YAML_MERGE:
                raise _MergeKey(None, None, "merge key", k.start_mark)
            key = repr(self.construct_object(k, deep=True))
            if key in seen:
                raise _DuplicateKey(key, k.start_mark)
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def _where(e: yaml.YAMLError) -> str:
    mark = getattr(e, "problem_mark", None)
    pos = getattr(e, "position", None)
    if mark is not None:
        return f"line {mark.line + 1}, column {mark.column + 1}"
    if isinstance(pos, int):
        return f"character {pos + 1} (a character YAML does not allow)"
    return "unknown position"


def _parse_yaml(text: str, path: Path) -> Any:
    try:
        return yaml.load(text, Loader=_SiteLoader)
    except _DuplicateKey as e:
        raise ContractError(
            f"{path}: the key {e.key} is stated twice in one mapping ({_where(e)}); YAML would "
            "silently keep the last one. Write every key once (docs/PHASE10_CONTRACT.md AD-27)"
        ) from None
    except _MergeKey as e:
        raise ContractError(
            f"{path}: a YAML merge key '<<' ({_where(e)}) lets one mapping override another "
            "silently; write every key out (docs/PHASE10_CONTRACT.md AD-27)"
        ) from None
    except yaml.YAMLError as e:
        # The offending line may hold free text: say where, not what (VersionedModel.load).
        raise ContractError(
            f"{path}: not readable as site.yaml (YAML error at {_where(e)}; content not shown)"
        ) from None


# ---------------------------------------------------------------- value types


def _quoted(what: str, hint: str = "", *, show: bool = True):
    """A string YAML did not convert: ``07`` → 7, ``010`` → 8, ``no`` → False (AD-27).

    ``show=False`` (free text) names the type YAML read and never the value.
    """

    def check(v: Any) -> Any:
        if not isinstance(v, str):
            seen = f"{type(v).__name__} {v!r}" if show else type(v).__name__
            raise ValueError(
                f"{what} must be a quoted string; YAML read the unquoted value as {seen}{hint}"
            )
        return v

    return check


def _tag_id(v: str) -> str:
    try:
        ids.tag_number(v)
    except ContractError as e:
        raise ValueError(str(e)) from None
    return v


def _pin(v: str) -> str:
    if len(v) != 64 or any(c not in "0123456789abcdef" for c in v):
        raise ValueError("a pin is a sha256: 64 lower-case hex digits")
    return v


def _number(v: Any) -> Any:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(f"a number is expected; YAML read {type(v).__name__}")
    if isinstance(v, float) and not math.isfinite(v):
        raise ValueError("the number is not finite (NaN or infinity)")
    return v


def _ident(what: str):
    pattern = re.compile(SITE_ID_PATTERN)

    def check(v: str) -> str:
        if pattern.fullmatch(v) is None:
            raise ValueError(
                f"{what} {v!r} is not ^[a-z0-9][a-z0-9_-]{{0,31}}$ (lower case, digits, '_', '-'; "
                "at most 32 characters)"
            )
        if ranking_violations([v]):
            raise ValueError(
                f"{what} {v!r} holds an ordering word (docs/PHASE10_CONTRACT.md AD-25); an id "
                "names a sensor or a site, never a judgement"
            )
        return v

    return check


def _site_path(v: str, info: ValidationInfo) -> str:
    """AD-27 and AD-26/P10-T27 for one path value; the raw string is kept as written."""
    base = (info.context or {}).get("base_dir")
    if base is None:
        raise ValueError("a site path is read only by load_site (relative to the site.yaml folder)")
    try:
        p = resolve_site_path(v, base, "path")
        refuse_visual_tree(p, "the path")
        refuse_phase9_workdir(p, "the path")
    except ContractError as e:
        raise ValueError(str(e)) from None
    return v


TagId = Annotated[
    Any,
    BeforeValidator(_quoted("tag id", ' (write it in quotes, e.g. "T7")')),
    AfterValidator(_tag_id),
]
Pin = Annotated[Any, BeforeValidator(_quoted("a pin")), AfterValidator(_pin)]
SitePath = Annotated[Any, BeforeValidator(_quoted("a path")), AfterValidator(_site_path)]
#: A free sentence (verbatim only; never printed, never scanned).
FreeText = Annotated[Any, BeforeValidator(_quoted("the text", show=False))]
Minutes = Annotated[Any, BeforeValidator(_number), Field(ge=0)]
PositiveNumber = Annotated[Any, BeforeValidator(_number), Field(gt=0)]
SiteId = Annotated[Any, BeforeValidator(_quoted("site_id")), AfterValidator(_ident("site_id"))]
SensorId = Annotated[
    Any, BeforeValidator(_quoted("sensor_id")), AfterValidator(_ident("sensor_id"))
]
CombinedId = Annotated[
    Any, BeforeValidator(_quoted("combined_id")), AfterValidator(_ident("combined_id"))
]
RowId = Annotated[Any, BeforeValidator(_quoted("row_id")), AfterValidator(_ident("row_id"))]
SensorRef = Annotated[Any, BeforeValidator(_quoted("a sensor id"))]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# ---------------------------------------------------------------- pins


class DirPin(_Model):
    """A directory artifact, pinned by the sha256 of the record JSON in it (AD-27)."""

    path: SitePath
    record_sha256: Pin


class FilePin(_Model):
    """A file artifact, pinned by its own sha256."""

    file: SitePath
    sha256: Pin


class Picked(_Model):
    """§6.7: a CSV of tag corners a person picked in the M1b reference cloud or in a K2 import
    cloud (``picked_in_sha256`` is that cloud's)."""

    file: SitePath
    sha256: Pin
    picked_in_sha256: Pin
    tool: FreeText
    operator: FreeText


class PickedPin(_Model):
    picked: Picked


def _tags_form(v: Any) -> str | None:
    if isinstance(v, dict):
        return "picked" if "picked" in v else "dir"
    if isinstance(v, PickedPin):
        return "picked"
    if isinstance(v, DirPin):
        return "dir"
    return None


TagsPin = Annotated[
    Annotated[DirPin, Tag("dir")] | Annotated[PickedPin, Tag("picked")],
    Discriminator(_tags_form),
]


# ---------------------------------------------------------------- tags, split, datum


class TagsBlock(_Model):
    family: Any
    side_m: PositiveNumber = 0.2
    side_m_by_id: dict[TagId, PositiveNumber] = Field(default_factory=dict)
    ids: list[TagId] = Field(min_length=1)

    @model_validator(mode="after")
    def _rules(self) -> TagsBlock:
        if self.family != ids.TAG_FAMILY:
            raise ValueError(
                f"family: Phase 10 detects and prints {ids.TAG_FAMILY} only (TH6, P10-31; "
                "cv2.aruco has no other family the contract accepts)"
            )
        try:
            ids.sorted_tag_ids(self.ids, "tags.ids id")
        except ContractError as e:
            raise ValueError(str(e)) from None
        extra = sorted(set(self.side_m_by_id) - set(self.ids), key=ids.tag_number)
        if extra:
            raise ValueError(f"side_m_by_id names tags that are not in tags.ids: {extra}")
        return self

    def side_of(self, tag_id: str) -> float:
        return float(self.side_m_by_id.get(tag_id, self.side_m))


class SplitBlock(_Model):
    control: list[TagId]
    check: list[TagId]
    photo: list[TagId] = Field(default_factory=list)

    @model_validator(mode="after")
    def _rules(self) -> SplitBlock:
        lists = {"control": self.control, "check": self.check, "photo": self.photo}
        for name, lst in lists.items():
            twice = sorted({t for t in lst if lst.count(t) > 1}, key=ids.tag_number)
            if twice:
                raise ValueError(f"split.{name} names {twice} twice")
        for a, b in (("control", "check"), ("control", "photo"), ("check", "photo")):
            both = sorted(set(lists[a]) & set(lists[b]), key=ids.tag_number)
            if both:
                raise ValueError(
                    f"split.{a} and split.{b} overlap: {both} (the lists are disjoint, §6.1)"
                )
        if len(self.control) < 5:
            raise ValueError(
                f"split.control has {len(self.control)} tags {self.control}; the contract needs "
                "at least 5 control tags (AD-12, TH15; 6-7 leave room for a missed detection)"
            )
        if len(self.check) < 4:
            raise ValueError(
                f"split.check has {len(self.check)} tags {self.check}; the contract needs at "
                "least 4 check tags (TH24)"
            )
        return self

    def as_dict(self) -> dict[str, list[str]]:
        return {"control": list(self.control), "check": list(self.check), "photo": list(self.photo)}


class SurveyPin(_Model):
    file: SitePath
    sha256: Pin
    axis_order: Literal["ENU", "NEU"]
    coordinate_kind: Literal["local_ground", "projected_grid"]
    combined_scale_factor: PositiveNumber | None = None
    unit: Literal["m"] = "m"
    frame_label: FreeText | None = None
    sigma_m: PositiveNumber | None = None

    @model_validator(mode="after")
    def _grid(self) -> SurveyPin:
        k = self.combined_scale_factor
        if self.coordinate_kind == "projected_grid" and k is None:
            raise ValueError(
                "coordinate_kind projected_grid needs combined_scale_factor (the grid scale k "
                "the survey coordinates carry; §6.1, TH16)"
            )
        if self.coordinate_kind == "local_ground" and k is not None:
            raise ValueError(
                "combined_scale_factor applies to projected_grid coordinates only; local_ground "
                "coordinates are not scaled"
            )
        return self


class DatumBlock(_Model):
    basis: Literal["survey", "e57"]
    e57_dataset: DirPin | None = None
    reference_cloud: DirPin | None = None
    e57_tags: TagsPin | None = None
    survey: SurveyPin | None = None
    centerline: FilePin | None = None
    record: DirPin | None = None

    @model_validator(mode="after")
    def _basis(self) -> DatumBlock:
        if self.basis == "e57" and self.survey is not None:
            raise ValueError("datum.survey is given only with basis survey (§6.1, P10-1)")
        return self


class CheckCamera(_Model):
    same_device_as: list[SensorRef] = Field(default_factory=list)


# ---------------------------------------------------------------- sensors


def _surface_steps(v: Any) -> Any:
    if not isinstance(v, dict):
        return v
    keys = list(v)
    unquoted = [k for k in keys if not isinstance(k, str)]
    if unquoted:
        raise ValueError(
            f'surfaces keys are the quoted steps "15000" and "30000"; YAML read '
            f"{unquoted[0]!r} unquoted as {type(unquoted[0]).__name__}"
        )
    if sorted(keys) != list(SURFACE_STEPS):
        raise ValueError(
            f'surfaces has exactly the keys "15000" and "30000" (P10-35), got {sorted(keys)}'
        )
    return v


Surfaces = Annotated[dict[str, DirPin], BeforeValidator(_surface_steps)]


class _ArtifactPins(_Model):
    @model_validator(mode="before")
    @classmethod
    def _no_single_surface(cls, data: Any) -> Any:
        if isinstance(data, dict) and "surface" in data:
            raise ValueError(
                'artifacts.surface (one surface) is replaced by surfaces {"15000": {path, '
                'record_sha256}, "30000": {path, record_sha256}}: a minegs_surface sensor pins '
                "the surfaces of both steps (P10-35, docs/PHASE10_CONTRACT.md §13.6)"
            )
        return data

    def pins(self) -> Iterator[tuple[str, str, DirPin | Picked]]:
        """``(where, artifact kind, pin)`` in §6.1 order; surfaces as ``surfaces.<step>``."""
        for name in type(self).model_fields:
            v = getattr(self, name)
            if v is None:
                continue
            if name == "surfaces":
                for step in SURFACE_STEPS:
                    yield f"surfaces.{step}", "surface", v[step]
            elif isinstance(v, PickedPin):
                yield f"{name}.picked", "picked", v.picked
            else:
                yield name, name, v


class Artifacts(_ArtifactPins):
    """§6.1 artifacts (only those that exist), with P10-35's ``surfaces`` replacing ``surface``.

    ``k2_import``, ``k2_registration`` and ``tags.picked`` belong to an ``xgrids_k2`` sensor
    (P10-39); ``tags.picked`` is a key of SiteRecord 1.1."""

    frameset: DirPin | None = None
    sfm: DirPin | None = None
    detections: DirPin | None = None
    tags: TagsPin | None = None
    registration: DirPin | None = None
    dataset: DirPin | None = None
    run: DirPin | None = None
    surfaces: Surfaces | None = None
    k2_import: DirPin | None = None
    k2_registration: DirPin | None = None


class ScannerAssistedArtifacts(_ArtifactPins):
    run: DirPin | None = None
    surfaces: Surfaces | None = None


def _refuse_k2_keys(artifacts: Artifacts, entry: str) -> None:
    keys = [k for k in K2_RECORD_FILES if getattr(artifacts, k) is not None]
    if isinstance(artifacts.tags, PickedPin):
        keys.append("tags.picked")
    if keys:
        raise ValueError(
            f"{', '.join(f'artifacts.{k}' for k in keys)}: only a sensor of kind xgrids_k2 has "
            f"such a pin; this entry is {entry} (P10-39)"
        )


class Exclude(_Model):
    reason: FreeText

    @model_validator(mode="after")
    def _reason(self) -> Exclude:
        if not self.reason.strip():
            raise ValueError("exclude needs a reason (P10-30); the reason is kept verbatim")
        return self


Geometry = Literal["minegs_surface", "sensor_point_cloud", "none"]
ViewModel = Literal["minegs_run_ply", "k2_3dgs_import", "none"]


class _Member(_Model):
    capture_time_min: Minutes | None = None
    exclude: Exclude | None = None
    artifacts: Artifacts = Field(default_factory=Artifacts)
    geometry: Geometry
    view_model: ViewModel

    @model_validator(mode="after")
    def _surfaces(self) -> _Member:
        if self.artifacts.surfaces is not None and self.geometry != "minegs_surface":
            raise ValueError(
                f"artifacts.surfaces belongs to geometry minegs_surface; this entry's geometry is "
                f"{self.geometry} (P10-35)"
            )
        return self


class Sensor(_Member):
    sensor_id: SensorId
    kind: Literal["matterport_e57", "xgrids_k2", "theta360", "iphone"]
    role: Literal["reference", "measured"]
    repeat_of: SensorRef | None = None

    @model_validator(mode="after")
    def _k2_keys(self) -> Sensor:
        if self.kind != "xgrids_k2":
            _refuse_k2_keys(self.artifacts, f"of kind {self.kind}")
        return self


class Combined(_Member):
    """§13.6 "P10-32": one Theta 360 sensor and one iPhone sensor read as one row (structure only
    in M1a; the binding is M3-b)."""

    combined_id: CombinedId
    components: list[SensorRef]
    role: Literal["measured"] = "measured"

    @model_validator(mode="after")
    def _k2_keys(self) -> Combined:
        _refuse_k2_keys(self.artifacts, "a combined row")
        return self


class ScannerAssisted(_Model):
    """§13.11 "P10-40": the run of a base sensor whose depth a K2 scan supervised, as a row of its
    own (structure only; the runs are compared in M3-b)."""

    row_id: RowId
    base: SensorRef
    supervised_by: SensorRef
    exclude: Exclude | None = None
    artifacts: ScannerAssistedArtifacts = Field(default_factory=ScannerAssistedArtifacts)
    geometry: Literal["minegs_surface"]
    view_model: Literal["minegs_run_ply"]


# ---------------------------------------------------------------- the record


class SiteRecord(VersionedModel):
    """§6.1 SiteRecord, the 1.0 form revised by §13.6 (``combined``, ``artifacts.surfaces``) and
    1.1 (§13.9): ``artifacts.tags.picked`` of a K2 sensor, ``scanner_assisted``, ``dark_masks``.

    A 1.0 file is read as it is and never rewritten. A ``dark_masks`` pin is refused by every
    command that reads the file: M3-b defines its record, so nothing can verify it yet."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    SCHEMA_VERSION: ClassVar[str] = SITE_SCHEMA_VERSIONS[-1]
    #: The verbatim free text of a site.yaml (AD-25): kept, never printed.
    FREE_TEXT: ClassVar[tuple[str, ...]] = (
        "description",
        "sensors[].exclude.reason",
        "sensors[].artifacts.tags.picked.tool",
        "sensors[].artifacts.tags.picked.operator",
        "combined[].exclude.reason",
        "scanner_assisted[].exclude.reason",
        "datum.survey.frame_label",
        "datum.e57_tags.picked.tool",
        "datum.e57_tags.picked.operator",
    )

    schema_version: Literal["1.0", "1.1"]
    site_id: SiteId
    description: FreeText | None = None
    thresholds_id: Literal["phase10-m0"]
    tags: TagsBlock
    split: SplitBlock
    datum: DatumBlock
    distances: FilePin | None = None
    check_camera: CheckCamera = Field(default_factory=CheckCamera)
    sensors: list[Sensor] = Field(min_length=1)
    combined: list[Combined] = Field(default_factory=list)
    scanner_assisted: list[ScannerAssisted] = Field(default_factory=list)
    dark_masks: DirPin | None = None

    @model_validator(mode="after")
    def _rules(self) -> SiteRecord:
        outside = sorted(
            {*self.split.control, *self.split.check, *self.split.photo} - set(self.tags.ids),
            key=ids.tag_number,
        )
        if outside:
            raise ValueError(f"split names tags that are not in tags.ids: {outside}")
        by_id: dict[str, Sensor] = {}
        for s in self.sensors:
            if s.sensor_id in by_id:
                raise ValueError(f"sensor_id {s.sensor_id!r} appears twice in sensors")
            by_id[s.sensor_id] = s
        refs = [s.sensor_id for s in self.sensors if s.role == "reference"]
        if len(refs) != 1:
            raise ValueError(
                f"exactly one sensor has role reference (P10-6); found {len(refs)}: {refs}"
            )
        for s in self.sensors:
            if s.repeat_of is None:
                continue
            target = by_id.get(s.repeat_of)
            if s.repeat_of == s.sensor_id:
                raise ValueError(f"sensor {s.sensor_id!r}: repeat_of names the sensor itself")
            if target is None:
                raise ValueError(
                    f"sensor {s.sensor_id!r}: repeat_of {s.repeat_of!r} is not a sensor_id of "
                    "this site"
                )
            if target.kind != s.kind:
                raise ValueError(
                    f"sensor {s.sensor_id!r}: repeat_of {s.repeat_of!r} is a {target.kind}, not a "
                    f"{s.kind} (a repeat is the same kind of sensor)"
                )
            if target.repeat_of is not None:
                raise ValueError(
                    f"sensor {s.sensor_id!r}: repeat_of {s.repeat_of!r}, which is itself a "
                    "repeat; repeats do not chain (name the first capture)"
                )
        seen_cam: set[str] = set()
        for sid in self.check_camera.same_device_as:
            if sid not in by_id:
                raise ValueError(f"check_camera.same_device_as names {sid!r}, not a sensor_id")
            if sid in seen_cam:
                raise ValueError(f"check_camera.same_device_as names {sid!r} twice")
            seen_cam.add(sid)
        seen: set[str] = set()
        for c in self.combined:
            if c.combined_id in by_id:
                raise ValueError(
                    f"combined_id {c.combined_id!r} is also a sensor_id; the two lists name "
                    "different rows"
                )
            if c.combined_id in seen:
                raise ValueError(f"combined_id {c.combined_id!r} appears twice in combined")
            seen.add(c.combined_id)
            members = [by_id.get(x) for x in c.components]
            missing = [x for x, m in zip(c.components, members, strict=True) if m is None]
            if missing:
                raise ValueError(
                    f"combined {c.combined_id!r}: components {missing} are not sensor_ids of "
                    "this site"
                )
            kinds = sorted(m.kind for m in members if m is not None)
            if len(c.components) != 2 or kinds != ["iphone", "theta360"]:
                raise ValueError(
                    f"combined {c.combined_id!r}: components are one theta360 sensor and one "
                    f"iphone sensor (P10-32), got kinds {kinds}"
                )
            not_measured = [m.sensor_id for m in members if m is not None and m.role != "measured"]
            if not_measured:
                raise ValueError(
                    f"combined {c.combined_id!r}: component {not_measured} has role reference; a "
                    "combined row is made of measured sensors only"
                )
        return self

    @model_validator(mode="after")
    def _rules_1_1(self) -> SiteRecord:
        if self.schema_version == "1.0":
            # A key counts when it is written, also with an empty list or null.
            keys: list[str] = [
                k for k in ("scanner_assisted", "dark_masks") if k in self.model_fields_set
            ]
            keys += [
                f"sensors[{i}].artifacts.tags.picked"
                for i, s in enumerate(self.sensors)
                if isinstance(s.artifacts.tags, PickedPin)
            ]
            if keys:
                raise ValueError(
                    f'the file says schema_version "1.0" and holds {", ".join(keys)}, which only '
                    'SiteRecord 1.1 has; write schema_version: "1.1" (docs/PHASE10_CONTRACT.md '
                    "§13.9)"
                )
            return self
        for s in self.sensors:
            if s.kind == "xgrids_k2" and s.view_model != "none":
                raise ValueError(
                    f"sensor {s.sensor_id!r}: the view_model of an xgrids_k2 sensor is none, not "
                    f"{s.view_model} (minegs opens no 3DGS file of a K2, P10-39)"
                )
        by_id = {s.sensor_id: s for s in self.sensors}
        taken = {*by_id, *(c.combined_id for c in self.combined)}
        for r in self.scanner_assisted:
            if r.row_id in taken:
                raise ValueError(
                    f"row_id {r.row_id!r} is already the id of another row; sensors, combined and "
                    "scanner_assisted name different rows"
                )
            taken.add(r.row_id)
            base, scan = by_id.get(r.base), by_id.get(r.supervised_by)
            if base is None or base.kind not in ("theta360", "iphone") or base.role != "measured":
                raise ValueError(
                    f"scanner_assisted {r.row_id!r}: base {r.base!r} is not a theta360 or iphone "
                    "sensor of this site with role measured (P10-40)"
                )
            if scan is None or scan.kind != "xgrids_k2":
                raise ValueError(
                    f"scanner_assisted {r.row_id!r}: supervised_by {r.supervised_by!r} is not an "
                    "xgrids_k2 sensor of this site (P10-40)"
                )
        if self.dark_masks is not None:
            raise ValueError(
                "dark_masks: the dark_masks record is defined by M3-b, which is not implemented; "
                "this pin cannot be verified (remove it until M3-b)"
            )
        return self

    @classmethod
    def load(cls, path: str | Path) -> SiteRecord:
        """``VersionedModel.load`` would read through ``load_structured`` (AD-27): use
        :func:`load_site`'s rules instead."""
        return load_site(path).site

    def save(self, path: str | Path) -> Path:
        raise TypeError("site.yaml is the PO's file; minegs reads it and never writes it")

    # ------------------------------------------------------------ derived values

    def split_sha256(self) -> str:
        return ids.split_sha256(self.split.as_dict())

    def tag_spec(self) -> dict[str, Any]:
        side = {t: self.tags.side_of(t) for t in self.tags.ids}
        return ids.tag_spec(ids.TAG_FAMILY, side, self.tags.ids)

    def tag_spec_sha256(self) -> str:
        return ids.sha256_hex(ids.canonical_bytes(self.tag_spec()))

    def sensor(self, sensor_id: str) -> Sensor:
        for s in self.sensors:
            if s.sensor_id == sensor_id:
                return s
        raise ContractError(f"no sensor {sensor_id!r} in site.yaml")


# ---------------------------------------------------------------- loading


def _loc(loc: tuple[Any, ...]) -> str:
    out = ""
    for i, part in enumerate(loc):
        if isinstance(part, int):
            out += f"[{part}]"
        elif i > 1 and part in ("dir", "picked") and loc[i - 1] in ("e57_tags", "tags"):
            continue  # the discriminator's tag, after datum.e57_tags or artifacts.tags
        else:
            out += f".{part}" if out else str(part)
    return out or "site.yaml"


def explain(e: ValidationError, limit: int = 12) -> str:
    """Location and rule of every error, never the offending value (it may be free text)."""
    lines = []
    for err in e.errors(include_input=False, include_url=False, include_context=False):
        msg = err["msg"]
        for prefix in ("Value error, ", "Assertion failed, "):
            msg = msg.removeprefix(prefix)
        lines.append(f"{_loc(tuple(err['loc']))}: {msg}")
    more = len(lines) - limit
    shown = lines[:limit] + ([f"... and {more} more"] if more > 0 else [])
    return "; ".join(shown)


@dataclass(frozen=True)
class SitePin:
    """One pin of a site.yaml: where it is, what it names, and the path it resolves to."""

    where: str
    artifact: str
    kind: Literal["file", "dir"]
    raw: str
    path: Path
    sha256: str

    @property
    def record_file(self) -> str | None:
        if self.kind != "dir":
            return None
        return RECORD_FILES.get(self.artifact) or K2_RECORD_FILES.get(self.artifact)


@dataclass(frozen=True)
class LoadedSite:
    site: SiteRecord
    path: Path
    directory: Path
    sha256: str

    def resolve(self, raw: str) -> Path:
        return resolve_site_path(raw, self.directory, "path")

    def pins(self) -> list[SitePin]:
        """Every pin in site.yaml order: datum, distances, then each sensor, combined and
        scanner_assisted row."""
        out: list[SitePin] = []

        def add(where: str, artifact: str, pin: Any) -> None:
            if isinstance(pin, DirPin):
                out.append(
                    SitePin(
                        where, artifact, "dir", pin.path, self.resolve(pin.path), pin.record_sha256
                    )
                )
            elif isinstance(pin, (FilePin, SurveyPin, Picked)):
                out.append(
                    SitePin(where, artifact, "file", pin.file, self.resolve(pin.file), pin.sha256)
                )

        d = self.site.datum
        add("datum.e57_dataset", "e57_dataset", d.e57_dataset)
        add("datum.reference_cloud", "reference_cloud", d.reference_cloud)
        if isinstance(d.e57_tags, PickedPin):
            add("datum.e57_tags.picked", "picked", d.e57_tags.picked)
        else:
            add("datum.e57_tags", "e57_tags", d.e57_tags)
        add("datum.survey", "survey", d.survey)
        add("datum.centerline", "centerline", d.centerline)
        add("datum.record", "datum", d.record)
        add("distances", "distances", self.site.distances)
        for i, s in enumerate(self.site.sensors):
            for where, artifact, pin in s.artifacts.pins():
                add(f"sensors[{i}].artifacts.{where}", artifact, pin)
        for i, c in enumerate(self.site.combined):
            for where, artifact, pin in c.artifacts.pins():
                add(f"combined[{i}].artifacts.{where}", artifact, pin)
        for i, r in enumerate(self.site.scanner_assisted):
            for where, artifact, pin in r.artifacts.pins():
                add(f"scanner_assisted[{i}].artifacts.{where}", artifact, pin)
        return out


def load_site(path: str | Path) -> LoadedSite:
    """Read and check ``site.yaml`` (AD-27); every refusal is a ``ContractError`` (exit 2)."""
    p = Path(path)
    if p.suffix not in SITE_SUFFIXES:
        raise ContractError(
            f"{p}: a site file ends in .yaml or .yml (lower case), not {p.suffix or 'nothing'!r} "
            "(docs/PHASE10_CONTRACT.md AD-27)"
        )
    if not p.is_file():
        raise ContractError(f"{p}: no site.yaml there")
    try:
        data = p.read_bytes()
        text = read_user_text(p, "site.yaml")
    except OSError as e:  # a file that is there but cannot be read: exit 2, never a traceback
        raise ContractError(f"{p}: site.yaml cannot be read ({e})") from None
    raw = _parse_yaml(text, p)
    if not isinstance(raw, dict):
        raise ContractError(f"{p}: site.yaml is a mapping of keys at its top level")
    if raw.get("schema_version") not in SITE_SCHEMA_VERSIONS:
        raise ContractError(
            f'{p}: schema_version is the quoted string "1.0" (SiteRecord 1.0, '
            'docs/PHASE10_CONTRACT.md §6.1) or "1.1" (SiteRecord 1.1, §13.9)'
        )
    directory = Path(os.path.abspath(p.parent))
    try:
        site = SiteRecord.model_validate(raw, context={"base_dir": directory})
    except ValidationError as e:
        raise ContractError(f"{p}: not a valid site.yaml: {explain(e)}") from None
    return LoadedSite(
        site=site,
        path=Path(os.path.abspath(p)),
        directory=directory,
        sha256=ids.sha256_hex(data),
    )


# ---------------------------------------------------------------- pins


@dataclass(frozen=True)
class VerifiedPin:
    pin: SitePin
    #: The Phase 10 record set the pin names (``LoadedSet``), when it names one.
    loaded: Any = None


def _phase10_model(artifact: str) -> Any:
    from minegs.site.k2_records import K2ImportRecord, MetricRegistrationRecord
    from minegs.site.records import (
        DatumRecord,
        ReferenceCloudRecord,
        TagDetectionRecord,
        TagSetRecord,
    )

    return {
        "detections": TagDetectionRecord,
        "tags": TagSetRecord,
        "e57_tags": TagSetRecord,
        "reference_cloud": ReferenceCloudRecord,
        "datum": DatumRecord,
        "k2_import": K2ImportRecord,
        "k2_registration": MetricRegistrationRecord,
    }.get(artifact)


def _verify(pin: SitePin) -> tuple[VerifiedPin | None, str | None]:
    """``(verified pin, None)`` or ``(None, the problem)``."""
    if pin.kind == "file":
        if not pin.path.is_file():
            return None, f"{pin.where}: no file at {pin.path}"
        got = sha256_file(pin.path)
        if got != pin.sha256:
            return (
                None,
                f"{pin.where}: sha256 mismatch for {pin.path} (pinned {pin.sha256}, file {got})",
            )
        return VerifiedPin(pin), None
    if not pin.path.is_dir():
        return None, f"{pin.where}: no directory at {pin.path}"
    model = _phase10_model(pin.artifact)
    loaded = None
    if model is not None:
        from minegs.site.records import load_set

        try:
            loaded = load_set(pin.path, model)
        except ContractError as e:
            return None, f"{pin.where}: {e}"
        got = loaded.record_sha256
    else:
        record = pin.path / str(pin.record_file)
        if not record.is_file():
            return None, (
                f"{pin.where}: {pin.path} has no {pin.record_file}; a directory is pinned by the "
                "sha256 of its record (AD-27)"
            )
        got = sha256_file(record)
    if got != pin.sha256:
        return None, (
            f"{pin.where}: sha256 mismatch for {pin.path / str(pin.record_file)} (pinned "
            f"{pin.sha256}, record {got})"
        )
    return VerifiedPin(pin, loaded), None


def verify_pins(loaded: LoadedSite, only: Collection[str] | None = None) -> list[VerifiedPin]:
    """The digest of every pin (P10-T34); one ``ContractError`` naming every pin that fails.

    A pinned file or record (or a member ``load_set`` hashes) that is there but cannot be read
    (``OSError``) fails like a digest that does not hold: exit 2, never a traceback (§7.2).

    *only* limits the check to the pins at those site.yaml keys (``SitePin.where``): a command
    verifies the inputs it reads (``site datum-check`` reads the datum inputs, not the sensors').
    """
    out: list[VerifiedPin] = []
    problems: list[str] = []
    for pin in loaded.pins():
        if only is not None and pin.where not in only:
            continue
        try:
            ok, problem = _verify(pin)
        except OSError as e:  # the file or record is there but cannot be read (§7.2: exit 2)
            ok, problem = None, f"{pin.where}: {pin.path} cannot be read ({e})"
        if problem is not None:
            problems.append(problem)
        elif ok is not None:
            out.append(ok)
    if problems:
        raise ContractError(
            f"{loaded.path}: {len(problems)} pin(s) do not hold: " + "; ".join(problems)
        )
    return out


__all__ = [
    "K2_RECORD_FILES",
    "RECORD_FILES",
    "SITE_ID_PATTERN",
    "SITE_SCHEMA_VERSIONS",
    "SITE_SUFFIXES",
    "SURFACE_STEPS",
    "Artifacts",
    "Combined",
    "DatumBlock",
    "DirPin",
    "FilePin",
    "LoadedSite",
    "Picked",
    "PickedPin",
    "ScannerAssisted",
    "Sensor",
    "SitePin",
    "SiteRecord",
    "SplitBlock",
    "SurveyPin",
    "TagsBlock",
    "VerifiedPin",
    "explain",
    "load_site",
    "verify_pins",
]
