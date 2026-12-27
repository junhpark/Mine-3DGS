"""``minegs ingest k2 cloud FILE --out-root DIR [--unit m]`` (docs/PHASE10_CONTRACT.md §13.9
"P10-39", §6.12, §7.1, §8.1, §8.5, AD-14).

One LAS or LAZ of an XGRIDS K2 export becomes ``k2_<id>/k2_SOURCE.ply`` (float64 xyz, 8-bit RGB,
the file's order) and ``k2_import.json``. The frame is ``SOURCE``, the scanner's own: this command
writes no TLS_GLOBAL. Order of work (§8.1):

1. ``--unit`` (``m`` or nothing), the path (valid UTF-8; one file; a folder is refused and never
   searched for the caller), the Phase 8/9 trees (AD-26) and laspy (exit 4).
2. The sha256 of the file gives the output id; an existing ``k2_<id>/`` is refused before the file
   is parsed.
3. The header, the unit and the values (:mod:`minegs.site.k2_las`).
4. The points go from the file to the PLY in blocks, never all in memory. The PLY gets its name
   only when as many points were read as the header says and the file was hashed again.

The console shows the number of points, the form, the evidence for the unit and the output place;
the record holds the same and the path as given. Neither holds a coordinate, an offset, a bound
or a text of the LAS header. GPS time is not written.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.core.publish import Published, Rehash, publish_set, refuse_existing
from minegs.site import ids, k2_las
from minegs.site.guard import require_clean
from minegs.site.k2_records import (
    IMPORT_NULL_REASONS,
    POINT_ATTRIBUTES,
    SOURCE_PLY,
    K2ImportRecord,
)
from minegs.site.paths import refuse_visual_tree
from minegs.site.records import current_provenance, record_bytes

RECORD_FILE = K2ImportRecord.RECORD_FILE
PREFIX = K2ImportRecord.PREFIX

#: A vertex of both K2 clouds, 27 bytes.
PLY_DTYPE = np.dtype(
    [("x", "<f8"), ("y", "<f8"), ("z", "<f8"), ("red", "u1"), ("green", "u1"), ("blue", "u1")]
)

#: The console lines; each template is checked by the AD-25 guard where it is used.
TEMPLATES: dict[str, str] = {
    "points": "points: {n} read, as many as the header says",
    "form": "form: {form}, point format 3, 34 B records",
    "unit": "unit m: {kind} ({note})",
    "wrote": "ingest k2 cloud: wrote {directory}",
}


def _t(key: str, **values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], f"ingest k2 cloud template {key!r}")
    return template.format(**values)


# ---------------------------------------------------------------- the PLY of a K2 cloud


def ply_head(frame: str, n_points: int) -> bytes:
    """The PLY header of *n_points* vertices, as ``write_ply`` makes it (minegs/core/pointcloud.py)."""
    types = {"<f8": "double", "|u1": "uchar"}
    lines = [
        "ply",
        "format binary_little_endian 1.0",
        f"comment minegs frame={frame}",
        f"element vertex {n_points}",
        *(f"property {types[PLY_DTYPE[k].str]} {k}" for k in PLY_DTYPE.names or ()),
        "end_header\n",
    ]
    return "\n".join(lines).encode("ascii")


def ply_block(xyz: np.ndarray, rgb: np.ndarray) -> bytes:
    """The vertices of float64 *xyz* (n, 3) and uint8 *rgb* (n, 3)."""
    rec = np.empty(len(xyz), PLY_DTYPE)
    rec["x"], rec["y"], rec["z"] = xyz.T
    rec["red"], rec["green"], rec["blue"] = rgb.T
    return rec.tobytes()


def iter_ply(path: Path, frame: str, n_points: int) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """The ``(xyz, rgb)`` blocks of a PLY written with :func:`ply_head` and :func:`ply_block`."""
    head = ply_head(frame, n_points)
    with open(path, "rb") as f:
        if (
            f.read(len(head)) != head
            or os.path.getsize(path) != len(head) + n_points * PLY_DTYPE.itemsize
        ):
            raise ContractError(
                f"{path}: not the {n_points} points in frame {frame} its record names"
            )
        while block := f.read(k2_las.CHUNK_POINTS * PLY_DTYPE.itemsize):
            if len(block) % PLY_DTYPE.itemsize:
                raise ContractError(f"{path}: it changed while it was read; nothing was written")
            rec = np.frombuffer(block, PLY_DTYPE)
            yield (
                np.column_stack([rec["x"], rec["y"], rec["z"]]),
                np.column_stack([rec["red"], rec["green"], rec["blue"]]),
            )


# ---------------------------------------------------------------- the command


@dataclass(frozen=True)
class K2CloudResult:
    k2_id: str
    lines: list[str]
    published: Published


def refuse_unwritable_path(path: str | Path, what: str) -> None:
    """Refuse a path that is no UTF-8 before any work; the record is built last, and would fail. A
    ZIP with cp949 names unpacked on Linux leaves such paths."""
    try:
        str(path).encode("utf-8")
    except UnicodeEncodeError:
        raise ContractError(
            f"{what} {str(path)!r}: the path is not valid UTF-8, and neither the record nor the "
            "console can hold it; rename the file or folder"
        ) from None


def _one_file(file: str) -> Path:
    """The file *file* names; a folder is refused with what to do next."""
    path = Path(file)
    if path.is_dir():
        clouds = sorted(p.name for p in path.iterdir() if p.suffix.lower() in (".las", ".laz"))
        if clouds:
            raise ContractError(
                f"{path} is a folder; name the file to import. It holds {', '.join(clouds)}"
            )
        raise ContractError(
            f"{path} is a folder without a LAS or LAZ file. minegs reads the K2 point cloud only "
            "from LAS 1.2 with point format 3, or its LAZ. If the export holds nothing but "
            "proprietary files (.lcc, .xbin), the work stops here (docs/PHASE10_CONTRACT.md §13.3 "
            "STOP S3): export the point cloud as LAS"
        )
    if not path.is_file():
        raise ContractError(f"no file at {path}")
    return path


def import_cloud(file: str, out_root: str | Path, *, unit: str | None = None) -> K2CloudResult:
    """Import *file* into ``k2_<id>/`` under *out_root*; ``ContractError`` when it is refused.

    ``publish_set`` maps the failure of a write itself, so an ``OSError`` here is a read.
    """
    try:
        return _import_cloud(file, out_root, unit)
    except OSError as e:
        raise ContractError(f"{file}: cannot be read ({e}); nothing was written") from None


def _import_cloud(file: str, out_root: str | Path, unit: str | None) -> K2CloudResult:
    if unit not in (None, "m"):
        raise ContractError(
            f"--unit takes only m, got {unit!r}: it declares that the coordinates are metres, and "
            "minegs converts no unit"
        )
    refuse_unwritable_path(file, "the K2 file")
    refuse_unwritable_path(out_root, "--out-root")
    path = _one_file(file)
    refuse_visual_tree(path, "the K2 file")
    k2_las.require_laspy()

    sha = sha256_file(path)
    prov = current_provenance()
    k2_id = ids.output_id(PREFIX, [sha], {"unit": unit}, provenance=prov)
    refuse_existing(out_root, PREFIX, k2_id, RECORD_FILE)

    head = k2_las.read_head(path)
    form = "laz" if head.is_laz else "las"
    if head.is_laz:
        k2_las.require_laspy(laz=True)
    evidence = k2_las.unit_evidence(path, head, unit)
    k2_las.check_values(path, head)

    def cloud() -> Iterator[bytes]:
        yield ply_head("SOURCE", head.n_points)
        n_read = 0
        for xyz, rgb in k2_las.read_chunks(path, head):
            n_read += len(xyz)
            yield ply_block(xyz, rgb)
        if n_read != head.n_points:
            raise ContractError(
                f"{path}: {n_read} points were read, but the header says {head.n_points}"
            )

    def make(published: list[tuple[str, str]], method: str) -> bytes:
        return record_bytes(
            K2ImportRecord(
                k2_id=k2_id,
                created_at=datetime.now(timezone.utc).isoformat(),
                inputs=[{"role": "k2_cloud", "path_as_given": file, "sha256": sha}],
                files=[{"path": file, "sha256": sha, "format": form}],
                n_points=head.n_points,
                unit_evidence=evidence,
                frame="SOURCE",
                point_attributes=list(POINT_ATTRIBUTES),
                is_3dgs_standard=False,
                sh_degree=None,
                has_panoramas=None,
                has_trajectory=None,
                null_reasons=IMPORT_NULL_REASONS,
                members=[{"name": n, "sha256": s} for n, s in published],
                publish_method=method,
                provenance=prov,
            )
        )

    published = publish_set(
        out_root,
        PREFIX,
        k2_id,
        [(SOURCE_PLY, cloud)],
        RECORD_FILE,
        make,
        [Rehash(path, sha, "the K2 file")],
    )
    lines = [
        _t("points", n=head.n_points),
        _t("form", form="LAZ of LAS 1.2" if head.is_laz else "LAS 1.2"),
        _t("unit", kind=evidence["kind"], note=evidence["note"]),
        _t("wrote", directory=published.directory),
    ]
    return K2CloudResult(k2_id, lines, published)


__all__ = [
    "PLY_DTYPE",
    "K2CloudResult",
    "import_cloud",
    "iter_ply",
    "ply_block",
    "ply_head",
    "refuse_unwritable_path",
]
