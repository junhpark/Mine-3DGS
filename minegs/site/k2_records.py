"""Record models of the XGRIDS K2 point cloud (docs/PHASE10_CONTRACT.md §6.11, §6.12, §13.9 "P10-39").

They follow the rules of :mod:`minegs.site.records` and live apart from it because that module's
``RECORD_MODELS`` is the list of M1a.

The import record states where the unit of the coordinates comes from and carries no coordinate:
no offset, no bounds and no text of the LAS header. The registration record is the measured SE3 that
takes that cloud to ``TLS_GLOBAL``, with what it was measured from.
"""

from __future__ import annotations

from typing import ClassVar, Literal

from pydantic import Field, model_validator

from minegs.site.records import (
    Block,
    Finite,
    Layout,
    LoadedSet,
    Mat4,
    NonNegative,
    OutputId,
    Phase10Record,
    Positive,
    PositiveInt,
    ReflectionTest,
    Sha256,
    TagId,
    Text,
    _rigid,
)

#: TH20: the largest ``|s_sim3 - 1|`` of a K2 cloud. It finds a wrong unit; it is no accuracy test.
MAX_UNIT_DEVIATION = 0.10

SOURCE_PLY = "k2_SOURCE.ply"
TLS_PLY = "k2_TLS_GLOBAL.ply"

#: ``unit_evidence.note`` of each kind of evidence, as the console prints it too.
UNIT_NOTES: dict[str, str] = {
    "declared_by_human": "사람이 선언한 단위",
    "las_geokey": "LAS 헤더의 GeoKey 3076 이 9001 (미터)",
}

#: The fields of LAS point format 3, under names of minegs' own: laspy's name for the scan angle
#: holds a word the AD-25 guard refuses.
POINT_ATTRIBUTES: tuple[str, ...] = (
    "x",
    "y",
    "z",
    "intensity",
    "return_number",
    "number_of_returns",
    "scan_direction_flag",
    "edge_of_flight_line",
    "classification",
    "synthetic",
    "key_point",
    "withheld",
    "scan_angle",
    "user_data",
    "point_source_id",
    "gps_time",
    "red",
    "green",
    "blue",
)

#: The reasons of K2ImportRecord's nulls. The export folder is never opened, so what it holds is
#: answered in docs/PHASE10_K2_AUDIT.md and not in the record.
IMPORT_NULL_REASONS: dict[str, str] = {
    "sh_degree": "not_3dgs",
    "has_panoramas": "export_folder_not_read",
    "has_trajectory": "export_folder_not_read",
}


class UnitEvidence(Block):
    """What says that the coordinates are metres: the LAS header or the person who ran the import."""

    kind: Literal["las_geokey", "declared_by_human"]
    value: Literal["m"]
    note: Text

    @model_validator(mode="after")
    def _note_belongs_to_kind(self) -> UnitEvidence:
        if self.note != UNIT_NOTES[self.kind]:
            raise ValueError(f"unit_evidence.note is not the note of kind {self.kind}")
        return self


class K2File(Block):
    path: Text
    sha256: Sha256
    format: Literal["las", "laz"]


class K2ImportRecord(Phase10Record):
    """§6.12: one LAS or LAZ file imported as it is, in the scanner's own frame ``SOURCE``."""

    RECORD_FILE: ClassVar[str] = "k2_import.json"
    PREFIX: ClassVar[str] = "k2"
    ID_FIELD: ClassVar[str] = "k2_id"
    VERBATIM_KEYS: ClassVar[frozenset[str]] = frozenset({"path_as_given", "path"})

    k2_id: OutputId
    files: list[K2File]
    n_points: PositiveInt
    unit_evidence: UnitEvidence
    frame: Literal["SOURCE"]
    point_attributes: list[Text]
    is_3dgs_standard: Literal[False]
    sh_degree: None
    has_panoramas: None
    has_trajectory: None

    @model_validator(mode="after")
    def _one_file_one_cloud(self) -> K2ImportRecord:
        if len(self.files) != 1 or len(self.inputs) != 1:
            raise ValueError("a K2 import has exactly one file, and it is its one input")
        if self.files[0].sha256 != self.inputs[0].sha256:
            raise ValueError("files[0].sha256 is not the sha256 of the input")
        if [m.name for m in self.members] != [SOURCE_PLY]:
            raise ValueError(f"members[] of a K2 import is {SOURCE_PLY} alone")
        return self


# ---------------------------------------------------------------- §6.11 the registration


class K2FileRef(Block):
    sha256: Sha256
    format: Literal["las", "laz"]


class K2ImportRef(Block):
    """What a registration copies from its import: the registration alone then says which scan it
    moved and what the unit of that scan rests on."""

    record_sha256: Sha256
    cloud_sha256: Sha256
    files: list[K2FileRef] = Field(min_length=1, max_length=1)
    unit_evidence: UnitEvidence

    @classmethod
    def of(cls, imported: LoadedSet[K2ImportRecord]) -> K2ImportRef:
        rec = imported.record
        return cls(
            record_sha256=imported.record_sha256,
            cloud_sha256=rec.member_shas()[SOURCE_PLY],
            files=[K2FileRef(sha256=f.sha256, format=f.format) for f in rec.files],
            unit_evidence=rec.unit_evidence,
        )


class CheckResidual(Block):
    tag_id: TagId
    chainage_m: Finite
    residual_m: NonNegative


class ControlResidual(CheckResidual):
    loo_residual_m: NonNegative


class ScaleDiag(Block):
    scale: Positive


class RegistrationGates(Block):
    layout: Layout
    reflection: Literal["proper"]
    unit_sanity_abs_s_minus_1: NonNegative


class MetricRegistrationRecord(Phase10Record):
    """§6.11: the SE3 from a K2 import cloud to ``TLS_GLOBAL``, fitted to the control tags.

    The Sim3 scale, the residuals and the drift slope are recorded and never applied (AD-20). TH20
    is judged again on every read, so a record edited after it was written is refused."""

    RECORD_FILE: ClassVar[str] = "metric_registration.json"
    PREFIX: ClassVar[str] = "k2reg"
    ID_FIELD: ClassVar[str] = "k2reg_id"

    k2reg_id: OutputId
    sensor_id: Text
    source_frame: Literal["SOURCE"]
    target_frame: Literal["TLS_GLOBAL"]
    model: Literal["SE3"]
    T: Mat4
    tag_origin: Literal["picked_by_human"]
    control: list[ControlResidual]
    check: list[CheckResidual]
    along_axis_drift_slope_mm_per_m: Finite
    along_axis_drift_slope_se_mm_per_m: NonNegative
    sim3_diag: ScaleDiag
    reflection_test: ReflectionTest
    datum_record_sha256: Sha256
    split_sha256: Sha256
    gates: RegistrationGates
    k2_import: K2ImportRef

    @property
    def picked_sha256(self) -> str:
        """The CSV of picked corners the SE3 was fitted to (an input, in no field of its own)."""
        return next(i.sha256 for i in self.inputs if i.role == "picked")

    @model_validator(mode="after")
    def _passed(self) -> MetricRegistrationRecord:
        scale = self.sim3_diag.scale
        deviation = abs(scale - 1.0)
        if not deviation <= MAX_UNIT_DEVIATION:
            raise ValueError(
                f"sim3_diag.scale {scale!r}: |s - 1| {deviation:.4g} > {MAX_UNIT_DEVIATION:.2f} "
                "(unit check, TH20)"
            )
        if self.gates.unit_sanity_abs_s_minus_1 != deviation:
            raise ValueError("gates.unit_sanity_abs_s_minus_1 is not |sim3_diag.scale - 1|")
        _rigid(self.T, "T")
        tags = [r.tag_id for r in (*self.control, *self.check)]
        if len(set(tags)) != len(tags):
            raise ValueError("control[] and check[] name a tag twice")
        if {r.tag_id: r.chainage_m for r in self.control} != self.gates.layout.chainage_m:
            raise ValueError("control[] and gates.layout.chainage_m differ")
        for rows in (self.control, self.check):
            chainage = [r.chainage_m for r in rows]
            if chainage != sorted(chainage):
                raise ValueError("control[] and check[] are in ascending chainage")
        if [m.name for m in self.members] != [TLS_PLY]:
            raise ValueError(f"members[] of a K2 registration is {TLS_PLY} alone")
        if [i.role for i in self.inputs].count("picked") != 1:
            raise ValueError("inputs[] names one picked CSV (role picked)")
        return self


#: The K2 record models (the record tests of this stage walk them all).
K2_RECORD_MODELS: tuple[type[Phase10Record], ...] = (K2ImportRecord, MetricRegistrationRecord)

__all__ = [
    "IMPORT_NULL_REASONS",
    "K2_RECORD_MODELS",
    "MAX_UNIT_DEVIATION",
    "POINT_ATTRIBUTES",
    "SOURCE_PLY",
    "TLS_PLY",
    "UNIT_NOTES",
    "CheckResidual",
    "ControlResidual",
    "K2File",
    "K2ImportRecord",
    "K2ImportRef",
    "MetricRegistrationRecord",
    "RegistrationGates",
    "ScaleDiag",
    "UnitEvidence",
]
