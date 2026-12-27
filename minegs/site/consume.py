"""The consumer checks of ``site datum-check`` for the inputs other commands make
(docs/PHASE10_CONTRACT.md §1.5, §6.4, §6.7, §6.8, §6.9, §8.3, AD-7, AD-32).

M1a consumes three records whose producers are not M1a's (§1.5): the 0C ``e57_pinhole`` dataset
that defines TLS_GLOBAL (Phase 0C), the E57-side TagSetRecord (M1b's ``ingest tags triangulate
--e57-dataset``) and the ReferenceCloudRecord (M1b's ``site reference-cloud``). Each is read only
through its record and refused (``ContractError``, exit 2) unless it is bound to the others:

* :func:`open_e57_dataset` — the dataset's ``manifest.json`` (strict layout), its
  ``build_config.json`` only when ``config_hash(config)`` is the manifest's
  ``provenance.config_hash``, ``camera.mode`` ``e57_pinhole``, and the declared
  ``source_frame`` (mode and ``T_tls_from_source``): the ``tls_global_definition`` of §6.9. The
  two M1b producers open their DATASET_DIR with it too.
* :func:`check_reference_cloud` — a ReferenceCloudRecord of that dataset (id, manifest and
  build_config sha256, ``T_tls_from_source``), and both PLY files float64 xyz with exactly one
  ``comment minegs frame=TLS_GLOBAL`` and the vertex count the record names (§6.8).
* :func:`check_e57_tagset` — a TagSetRecord in frame TLS_GLOBAL (P10-T44) whose pose source is
  that dataset (§6.9 "E57 tags.json 과 reference cloud 는 tls_global_definition 의 dataset 에서
  나와야 한다"), with its CSV members equal to its ``tags[]`` values.

Every message names the input by its site.yaml key and states what differs; none quotes site.yaml
free text.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import ValidationError

from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.site.csvio import read_points_csv
from minegs.site.records import (
    LoadedSet,
    ReferenceCloudRecord,
    TagSetRecord,
    TriangulatedTag,
    _rigid,
)

MANIFEST_FILE = "manifest.json"
BUILD_CONFIG_FILE = "build_config.json"
PLY_FRAME_COMMENT = "comment minegs frame=TLS_GLOBAL"
#: The PLY header is read up to ``end_header``, never further than this.
_MAX_HEADER_BYTES = 64 * 1024


def _matrix(m: Any) -> np.ndarray:
    return np.asarray(m, dtype=np.float64).reshape(4, 4)


def _same_matrix(a: Any, b: Any) -> bool:
    return bool(np.array_equal(_matrix(a), _matrix(b)))


@dataclass(frozen=True)
class E57Dataset:
    """The 0C dataset that defines TLS_GLOBAL (§6.9 ``tls_global_definition``)."""

    directory: Path
    dataset_id: str
    manifest_path: Path
    manifest_sha256: str
    build_config_path: Path
    build_config_sha256: str
    camera_mode: str
    source_frame_mode: str
    T_tls_from_source: list[list[float]]
    T_tls_from_local: list[list[float]]
    #: sha256 of the manifest's ``provenance.source_assets``, in order: the E57 itself, the three
    #: artifacts of the staging tree the dataset was built from, then its other inputs.
    source_sha256s: tuple[str, ...]

    def definition(self) -> dict[str, Any]:
        return {
            "dataset_id": self.dataset_id,
            "manifest_sha256": self.manifest_sha256,
            "build_config_sha256": self.build_config_sha256,
            "camera_mode": self.camera_mode,
            "source_frame_mode": self.source_frame_mode,
            "T_tls_from_source": tuple(tuple(r) for r in self.T_tls_from_source),
        }


def _require_rigid(T_tls_from_source: list[list[float]], where: str) -> None:
    """The rigidity a Phase 10 record needs of the declared transform (0C accepts 1e-6)."""
    try:
        _rigid(T_tls_from_source, "source_frame.T_tls_from_source")
    except ValueError as e:
        r = _matrix(T_tls_from_source)[:3, :3]
        off = np.abs(r.T @ r - np.diag(np.diag(r.T @ r))).max()
        raise ContractError(
            f"{where}: source_transform_not_rigid: {e} (largest off-diagonal element of RᵀR "
            f"{off:.2g}, a Phase 10 record needs 1e-9 or less). Write the rotation of the build "
            "config's source_frame with 12 or more digits and build the dataset again"
        ) from None


def open_e57_dataset(
    directory: str | Path,
    manifest_sha256: str,
    *,
    where: str = "datum.e57_dataset",
    modes: tuple[str, ...] = ("e57_pinhole",),
) -> E57Dataset:
    """A 0C dataset whose ``camera.mode`` is one of *modes*, read through its manifest and its
    verified build declaration only (AD-7). *where* names it in the messages."""
    from minegs.core.config import config_hash
    from minegs.core.manifest import Manifest
    from minegs.dataset.build_config import SourceFrameConfig

    d = Path(directory)
    where = f"{where} {d}"
    mpath = d / MANIFEST_FILE
    if sha256_file(mpath) != manifest_sha256:
        raise ContractError(f"{where}: {MANIFEST_FILE} changed after its sha256 was read")
    try:
        manifest = Manifest.load_dataset(d)
    except ContractError as e:
        raise ContractError(f"{where}: not a readable 0C dataset ({e})") from None
    bc_path = d / BUILD_CONFIG_FILE
    if not bc_path.is_file():
        raise ContractError(
            f"{where}: no {BUILD_CONFIG_FILE}; only a 0C dataset built from an E57 declares how "
            "its SOURCE frame becomes TLS_GLOBAL (docs/PHASE10_CONTRACT.md AD-7)"
        )
    bc_bytes = bc_path.read_bytes()
    try:
        data = json.loads(bc_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ContractError(f"{where}: {BUILD_CONFIG_FILE} is not readable JSON ({e})") from None
    config = data.get("config") if isinstance(data, dict) else None
    if not isinstance(config, dict):
        raise ContractError(f"{where}: {BUILD_CONFIG_FILE} has no config block")
    digest = config_hash(config)
    if digest != manifest.provenance.config_hash:
        raise ContractError(
            f"{where}: {BUILD_CONFIG_FILE} hashes to config_hash {digest[:12]}, but the manifest "
            f"names {manifest.provenance.config_hash[:12]!r}; it is not the declaration this "
            "dataset was built from"
        )
    camera = config.get("camera")
    mode = camera.get("mode") if isinstance(camera, dict) else None
    if mode not in modes:
        raise ContractError(
            f"{where}: camera.mode is {mode!r}; the TLS_GLOBAL definition is a 0C "
            f"{' or '.join(modes)} dataset (docs/PHASE10_CONTRACT.md AD-7, §6.9)"
        )
    try:
        sf = SourceFrameConfig.model_validate(config.get("source_frame"))
    except ValidationError as e:
        raise ContractError(f"{where}: unusable source_frame declaration ({e})") from None
    T_tls_from_source = sf.se3().to_list()
    _require_rigid(T_tls_from_source, where)
    return E57Dataset(
        directory=d,
        dataset_id=manifest.dataset_id,
        manifest_path=mpath,
        manifest_sha256=manifest_sha256,
        build_config_path=bc_path,
        build_config_sha256=sha256_file(bc_path),
        camera_mode=mode,
        source_frame_mode=sf.mode,
        T_tls_from_source=T_tls_from_source,
        T_tls_from_local=[list(map(float, r)) for r in manifest.coordinate_frames.T_tls_from_local],
        source_sha256s=tuple(a.sha256 for a in manifest.provenance.source_assets),
    )


@dataclass(frozen=True)
class ReferenceCloud:
    loaded: LoadedSet[ReferenceCloudRecord]

    @property
    def record(self) -> ReferenceCloudRecord:
        return self.loaded.record

    @property
    def full_path(self) -> Path:
        return self.loaded.directory / self.record.full.file

    @property
    def reg_path(self) -> Path:
        return self.loaded.directory / self.record.reg_subsample.file

    def ref(self) -> dict[str, str]:
        return {
            "reference_json_sha256": self.loaded.record_sha256,
            "full_sha256": self.record.full.sha256,
            "reg_sha256": self.record.reg_subsample.sha256,
        }


def ply_header(path: Path) -> list[str]:
    """The header lines of a PLY file (up to ``end_header``), refused when there is none."""
    with open(path, "rb") as f:
        head = f.read(_MAX_HEADER_BYTES)
    end = head.find(b"end_header\n")
    if not head.startswith(b"ply\n") or end < 0:
        raise ContractError(f"{path}: not a PLY file with a header (ply … end_header)")
    try:
        text = head[:end].decode("ascii")
    except UnicodeDecodeError:
        raise ContractError(f"{path}: the PLY header is not ASCII") from None
    return text.split("\n")


def _check_ply(path: Path, n_points: int, what: str) -> None:
    lines = [ln.strip() for ln in ply_header(path)]
    frames = [ln for ln in lines if ln.startswith("comment minegs frame=")]
    if frames != [PLY_FRAME_COMMENT]:
        raise ContractError(
            f"{what} {path}: the header has {frames or 'no frame comment'}; a reference cloud "
            f"carries exactly one '{PLY_FRAME_COMMENT}' (docs/PHASE10_CONTRACT.md §6.8)"
        )
    vertex = [ln.split() for ln in lines if ln.startswith("element vertex ")]
    if len(vertex) != 1 or len(vertex[0]) != 3 or vertex[0][2] != str(n_points):
        raise ContractError(
            f"{what} {path}: the header does not hold exactly 'element vertex {n_points}' (the "
            "record's count)"
        )
    props: dict[str, str] = {}
    in_vertex = False
    for ln in lines:
        tok = ln.split()
        if tok[:1] == ["element"]:
            in_vertex = tok[1:2] == ["vertex"]
        elif tok[:1] == ["property"] and in_vertex and len(tok) == 3:
            props[tok[2]] = tok[1]
    bad = {k: props.get(k) for k in ("x", "y", "z") if props.get(k) not in ("double", "float64")}
    if bad:
        raise ContractError(
            f"{what} {path}: vertex x, y, z are float64 in a reference cloud (§6.8), got {bad}"
        )


def check_reference_cloud(
    loaded: LoadedSet[ReferenceCloudRecord], dataset: E57Dataset
) -> ReferenceCloud:
    """``datum.reference_cloud``: a ReferenceCloudRecord of the TLS_GLOBAL dataset (§6.8)."""
    rec = loaded.record
    where = f"datum.reference_cloud {loaded.directory}"
    problems = []
    if rec.dataset_id != dataset.dataset_id:
        problems.append(f"dataset_id {rec.dataset_id!r}, not {dataset.dataset_id!r}")
    if rec.manifest_sha256 != dataset.manifest_sha256:
        problems.append(f"manifest_sha256 {rec.manifest_sha256}, not {dataset.manifest_sha256}")
    if rec.build_config_sha256 != dataset.build_config_sha256:
        problems.append(
            f"build_config_sha256 {rec.build_config_sha256}, not {dataset.build_config_sha256}"
        )
    if not _same_matrix(rec.T_tls_from_source, dataset.T_tls_from_source):
        problems.append("T_tls_from_source differs from the dataset's source_frame declaration")
    if problems:
        raise ContractError(
            f"{where}: it is not the reference cloud of datum.e57_dataset ({dataset.dataset_id}): "
            + "; ".join(problems)
        )
    cloud = ReferenceCloud(loaded)
    _check_ply(cloud.full_path, rec.full.n_points, where)
    _check_ply(cloud.reg_path, rec.reg_subsample.n_points, where)
    return cloud


@dataclass(frozen=True)
class E57TagSet:
    loaded: LoadedSet[TagSetRecord]

    @property
    def record(self) -> TagSetRecord:
        return self.loaded.record

    def tags(self) -> dict[str, TriangulatedTag]:
        return {t.tag_id: t for t in self.record.tags}

    def member_paths(self) -> list[Path]:
        return [self.loaded.directory / m.name for m in self.record.members]


def check_tagset_csvs(loaded: LoadedSet[TagSetRecord], where: str) -> None:
    """The target and corner CSVs of a tag set hold the values of its ``tags.json`` (§6.5)."""
    rec = loaded.record
    accepted = [t for t in rec.tags if t.status == "accepted"]
    for out in rec.outputs:
        rows = read_points_csv(loaded.directory / out.file, frame=rec.frame, kind=out.point_kind)
        if out.point_kind == "ctr":
            want = {f"{t.tag_id}.ctr": tuple(t.ctr) for t in accepted if t.ctr is not None}
        else:
            want = {
                f"{t.tag_id}.{c}": tuple(getattr(t.corners, c))
                for t in accepted
                if t.corners is not None
                for c in ("c0", "c1", "c2", "c3")
            }
        if rows != want:
            raise ContractError(
                f"{where}: {out.file} does not hold the values of tags.json (§6.5: the CSV and "
                "the record agree bit for bit)"
            )


def check_e57_tagset(loaded: LoadedSet[TagSetRecord], dataset: E57Dataset) -> E57TagSet:
    """``datum.e57_tags``: a TagSetRecord in TLS_GLOBAL from the TLS_GLOBAL dataset (P10-T44)."""
    rec = loaded.record
    where = f"datum.e57_tags {loaded.directory}"
    if rec.frame != "TLS_GLOBAL" or rec.pose_source.kind != "e57_dataset":
        raise ContractError(
            f"{where}: the tag set {rec.tagset_id} is in frame {rec.frame} (pose source "
            f"{rec.pose_source.kind}); the E57 side of a datum is a TLS_GLOBAL tag set "
            "triangulated in the datum's 0C dataset (`ingest tags triangulate --e57-dataset`, "
            "docs/PHASE10_CONTRACT.md §6.9, §8.3, P10-T44)"
        )
    ps = rec.pose_source
    problems = []
    if ps.dataset_id != dataset.dataset_id:
        problems.append(f"dataset_id {ps.dataset_id!r}, not {dataset.dataset_id!r}")
    if ps.manifest_sha256 != dataset.manifest_sha256:
        problems.append(f"manifest_sha256 {ps.manifest_sha256}, not {dataset.manifest_sha256}")
    if ps.build_config_sha256 != dataset.build_config_sha256:
        problems.append(
            f"build_config_sha256 {ps.build_config_sha256}, not {dataset.build_config_sha256}"
        )
    if not _same_matrix(ps.T_tls_from_local, dataset.T_tls_from_local):
        problems.append("T_tls_from_local differs from the dataset manifest's")
    if problems:
        raise ContractError(
            f"{where}: the tag set {rec.tagset_id} was not triangulated in datum.e57_dataset "
            f"({dataset.dataset_id}): " + "; ".join(problems)
        )
    check_tagset_csvs(loaded, where)
    return E57TagSet(loaded)


__all__ = [
    "BUILD_CONFIG_FILE",
    "MANIFEST_FILE",
    "PLY_FRAME_COMMENT",
    "E57Dataset",
    "E57TagSet",
    "ReferenceCloud",
    "check_e57_tagset",
    "check_reference_cloud",
    "check_tagset_csvs",
    "open_e57_dataset",
    "ply_header",
]
