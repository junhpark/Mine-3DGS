"""Reading the point cloud of an XGRIDS K2 export (docs/PHASE10_CONTRACT.md §13.9 "P10-39", §8.5).

Accepted is LAS 1.2 with point format 3 and 34 B records, and the LAZ that compresses it. laspy
2.7 reads some damaged files without an error, so the header is parsed here first and everything
that can be known from it is checked before a point is read:

* :func:`read_head` — the form, the header fields and the variable length records (VLRs);
* :func:`unit_evidence` — the unit table: the header decides, and ``--unit m`` counts only for a
  file without any coordinate system record (``LASF_Projection``);
* :func:`check_values` — scale and offset, the size of a LAS, the laszip record and the chunk
  table of a LAZ;
* :func:`read_chunks` — the points, in blocks of ``CHUNK_POINTS``.

Every refusal is a ``ContractError`` (exit 2). None quotes a coordinate, an offset value, a bound
or a text of the header, which may name the scanner. laspy and lazrs are imported inside the
functions that need them (:func:`require_laspy`: exit 4).
"""

from __future__ import annotations

import importlib
import logging
import math
import os
import struct
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import numpy as np

from minegs.core.errors import ContractError, MissingDependencyError
from minegs.core.gaussian_ply import GAUSSIAN_PROPERTIES
from minegs.site.consume import ply_header
from minegs.site.k2_records import UNIT_NOTES

#: Points per block, read and written at once. A processing constant: no result depends on it.
CHUNK_POINTS = 1_000_000

HEADER_BYTES = 227
RECORD_BYTES = 34
POINT_FORMAT = 3
_VLR_HEAD_BYTES = 54
_PROJECTION = b"LASF_Projection"
_LASZIP = b"laszip encoded"
#: The laszip record of point format 3: its length, and its items (how many, types, bytes of each).
_LASZIP_BYTES = 52
_LASZIP_ITEMS = (3, (6, 7, 8), (20, 8, 6))
_ACCEPTED = "only LAS 1.2 with point format 3 and 34 B records, or its LAZ, is read"
_CUT = "the file is cut or damaged"

#: The GeoKeys that state a linear unit, the one accepted value, and names for a refusal.
_GEO_KEY_DIRECTORY = 34735
_LINEAR_UNIT_KEYS = {3076: "horizontal", 4099: "vertical"}
_METRE = 9001
_UNIT_NAMES = {9002: " (foot)", 9003: " (US survey foot)"}
_UNDEFINED = (0, 32767)

# Without a handler of its own, laspy's messages about a damaged file would reach the console.
logging.getLogger("laspy").addHandler(logging.NullHandler())


@dataclass(frozen=True)
class LasHead:
    """What the header says. ``records`` holds the coordinate system and laszip VLRs as
    ``(user id, record id, data)``; ``hidden_projection``: the file holds a coordinate system
    record to which the header's own numbers do not lead."""

    size: int
    is_laz: bool
    offset_to_points: int
    n_points: int
    scale: tuple[float, float, float]
    offset: tuple[float, float, float]
    records: list[tuple[bytes, int, bytes]]
    hidden_projection: bool


def require_laspy(laz: bool = False) -> None:
    """laspy (and lazrs for a LAZ), or ``MissingDependencyError`` naming ``minegs[k2]``."""
    for name in ("laspy", "lazrs") if laz else ("laspy",):
        try:
            importlib.import_module(name)
        except Exception as e:  # ImportError, or a broken build failing while it loads
            raise MissingDependencyError(
                name,
                "k2",
                purpose=f"reading a K2 LAS/LAZ point cloud (import failed: {type(e).__name__})",
            ) from None


# ---------------------------------------------------------------- the header


def _other_form(path: Path, start: bytes) -> ContractError:
    """The refusal of a file that is no LAS, naming what was found."""
    if start.startswith(b"ply"):
        names = [ln.split()[-1] for ln in ply_header(path) if ln.startswith("property ")]
        if any(n in GAUSSIAN_PROPERTIES or n.startswith("f_rest_") for n in names):
            return ContractError(f"{path}: found a 3DGS PLY, not a point cloud; {_ACCEPTED}")
        return ContractError(
            f"{path}: found a PLY point cloud. A PLY header has no field for the unit, so its "
            f"coordinates have none; {_ACCEPTED}"
        )
    return ContractError(
        f"{path}: not a LAS or LAZ file (found suffix {path.suffix!r}); {_ACCEPTED}. A proprietary "
        "file is not read (docs/PHASE10_CONTRACT.md §13.3 STOP S3)"
    )


def _count(f: BinaryIO, start: int, end: int, word: bytes) -> int:
    """How often the bytes ``start..end`` of *f* hold *word*, read in blocks."""
    f.seek(start)
    n, tail = 0, b""
    while f.tell() < end and (block := f.read(min(end - f.tell(), 1 << 20))):
        n += (tail + block).count(word)
        tail = (tail + block)[1 - len(word) :]
    return n


def read_head(path: Path) -> LasHead:
    """The header and VLRs of *path*, refused unless it is a LAS or LAZ of the accepted form."""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        b = f.read(HEADER_BYTES)
        if not b.startswith(b"LASF"):
            raise _other_form(path, b)
        if len(b) < HEADER_BYTES:
            raise ContractError(f"{path}: {_CUT}: it ends inside the LAS header")
        version = (b[24], b[25])
        header_bytes, offset_to_points, n_vlrs = struct.unpack_from("<HII", b, 94)
        point_format, record_bytes, n_points = struct.unpack_from("<BHI", b, 104)
        # The two upper bits are no part of the format number: 0x80 marks a LAZ.
        compression = point_format & 0xC0
        if (
            version != (1, 2)
            or point_format & 0x3F != POINT_FORMAT
            or compression not in (0x00, 0x80)
            or record_bytes != RECORD_BYTES
        ):
            raise ContractError(
                f"{path}: found LAS {version[0]}.{version[1]}, point format {point_format & 0x3F}, "
                f"{record_bytes} B records, compression bits {compression >> 6}; {_ACCEPTED}"
            )
        if not HEADER_BYTES <= header_bytes <= offset_to_points <= size:
            raise ContractError(
                f"{path}: {_CUT}: its {size} bytes do not hold a header of {header_bytes} bytes "
                f"and points from byte {offset_to_points}"
            )
        records: list[tuple[bytes, int, bytes]] = []
        walked = 0
        at = header_bytes
        for i in range(n_vlrs):
            f.seek(at)
            vlr = f.read(_VLR_HEAD_BYTES).ljust(_VLR_HEAD_BYTES, b"\0")
            user, record_id, length = struct.unpack_from("<16sHH", vlr, 2)
            at += _VLR_HEAD_BYTES + length
            if at > offset_to_points:
                raise ContractError(
                    f"{path}: {_CUT}: record {i + 1} of the {n_vlrs} in its header runs past the "
                    "start of the points"
                )
            walked += user == _PROJECTION + b"\0"
            for known in (_PROJECTION, _LASZIP):
                if user.startswith(known):
                    records.append((known, record_id, f.read(length)))
        # A wrong header size, record count or record length must not hide a unit. The user id
        # field is 16 B, so the NUL tells a record from a text that only mentions the name.
        hidden = _count(f, HEADER_BYTES, offset_to_points, _PROJECTION + b"\0") > walked
    return LasHead(
        size=size,
        is_laz=compression != 0,
        offset_to_points=offset_to_points,
        n_points=n_points,
        scale=struct.unpack_from("<3d", b, 131),
        offset=struct.unpack_from("<3d", b, 155),
        records=records,
        hidden_projection=hidden,
    )


# ---------------------------------------------------------------- the unit


def _linear_units(head: LasHead) -> dict[int, int] | None:
    """The stated value of GeoKey 3076 and, if there is one, 4099; ``None`` when unreadable."""
    directories = [
        data
        for user, record_id, data in head.records
        if user == _PROJECTION and record_id == _GEO_KEY_DIRECTORY
    ]
    if head.hidden_projection or len(directories) != 1 or len(directories[0]) < 8:
        return None
    data = directories[0]
    n_keys = struct.unpack_from("<4H", data)[3]
    if len(data) != 8 + 8 * n_keys:
        return None
    units: dict[int, int] = {}
    for key, location, _count, value in struct.iter_unpack("<4H", data[8:]):
        if key in _LINEAR_UNIT_KEYS:
            if key in units or location != 0:
                return None
            units[key] = value
    return units if 3076 in units else None


def unit_evidence(path: Path, head: LasHead, unit: str | None) -> dict[str, str]:
    """The ``unit_evidence`` block of the record, or the refusal (§13.9 "P10-39", the unit table).

    *unit* is ``m`` or ``None``. A header that states metres is the evidence also when the
    person said ``m``; a header that states anything else is never overruled.
    """
    if not head.hidden_projection and all(user != _PROJECTION for user, _, _ in head.records):
        if unit is None:
            raise ContractError(
                f"{path}: the LAS header has no unit (no {_PROJECTION.decode()} record). If you "
                "know that the coordinates are metres, declare it with --unit m; there is no "
                "default"
            )
        return {"kind": "declared_by_human", "value": "m", "note": UNIT_NOTES["declared_by_human"]}
    units = _linear_units(head)
    for key, value in (units or {}).items():
        if value != _METRE and value not in _UNDEFINED:
            raise ContractError(
                f"{path}: the LAS header states a {_LINEAR_UNIT_KEYS[key]} unit that is not the "
                f"metre: GeoKey {key} is {value}{_UNIT_NAMES.get(value, '')}, not {_METRE}. "
                "minegs converts no unit, and --unit does not change it"
            )
    if units is None or set(units.values()) != {_METRE}:
        raise ContractError(
            f"{path}: the LAS header has a coordinate system record, but no linear unit can be "
            f"read from it (needed: GeoKey 3076 = {_METRE}, stated once; a WKT text is not read), "
            "and --unit does not change it"
        )
    return {"kind": "las_geokey", "value": "m", "note": UNIT_NOTES["las_geokey"]}


# ---------------------------------------------------------------- the values


def check_values(path: Path, head: LasHead) -> None:
    """Scale, offset and the point count against the file, before a point is read."""
    if head.n_points == 0:
        raise ContractError(f"{path}: the header says 0 points; there is nothing to import")
    for axis, scale, offset in zip("xyz", head.scale, head.offset, strict=True):
        if not (math.isfinite(scale) and scale > 0):
            raise ContractError(
                f"{path}: the scale of {axis} in the header is {scale}, not a finite number > 0"
            )
        if not math.isfinite(abs(offset) + scale * 2.0**31):
            raise ContractError(
                f"{path}: the scale and offset of {axis} in the header do not give finite "
                "coordinates"
            )
    if head.is_laz:
        _check_laz(path, head)
        return
    need = head.offset_to_points + head.n_points * RECORD_BYTES
    if head.size != need:
        raise ContractError(
            f"{path}: {_CUT}, or its header is wrong: it has {head.size} bytes, and the header "
            f"({head.n_points} points of {RECORD_BYTES} B from byte {head.offset_to_points}) "
            f"needs exactly {need}"
        )


def _check_laz(path: Path, head: LasHead) -> None:
    """The laszip record and the chunk table of a LAZ against its header.

    lazrs reads the points by the items of that record, so another item gives other coordinates and
    no error. It allocates memory by the numbers of the table; with a damaged one the process can
    end without an exception to turn into a refusal.
    """
    laszip = [data for user, _, data in head.records if user == _LASZIP]
    items: tuple = ()
    if [len(data) for data in laszip] == [_LASZIP_BYTES]:
        n_items, *fields = struct.unpack_from("<10H", laszip[0], 32)  # type, bytes, version of each
        items = (n_items, tuple(fields[0::3]), tuple(fields[1::3]))
    if items != _LASZIP_ITEMS:
        raise ContractError(
            f"{path}: {_CUT}: its laszip record is not the one of point format {POINT_FORMAT}"
        )
    (chunk_points,) = struct.unpack_from("<I", laszip[0], 12)
    start, end = head.offset_to_points + 8, head.size - 8
    table = n_chunks = 0
    if start <= end:
        with open(path, "rb") as f:
            f.seek(head.offset_to_points)
            (table,) = struct.unpack("<q", f.read(8))
            if start <= table <= end:
                f.seek(table)
                _version, n_chunks = struct.unpack("<II", f.read(8))
    if (
        not start <= table <= end
        or chunk_points in (0, 0xFFFFFFFF)
        or n_chunks != math.ceil(head.n_points / chunk_points)
        # Every chunk stores its first point as it is.
        or n_chunks * RECORD_BYTES > table - start
    ):
        raise ContractError(
            f"{path}: {_CUT}: the chunk table of this LAZ does not fit the {head.n_points} points "
            "of its header (a table placed at the very end of the file and chunks of varying size "
            "are not read)"
        )


# ---------------------------------------------------------------- the points


def read_chunks(path: Path, head: LasHead) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """The points in file order, ``CHUNK_POINTS`` at a time: float64 xyz (n, 3), uint8 rgb (n, 3).

    xyz uses the file's scale and offset as they are. A colour value above 255 is refused: the
    16-bit field of an accepted file holds 8-bit values, which are kept unchanged.
    """
    import laspy

    # One thread: the parallel reader can end the process on a damaged file (see the table check).
    backend = laspy.LazBackend.Lazrs if head.is_laz else None
    try:
        with laspy.lib.open_las(str(path), laz_backend=backend) as reader:
            for chunk in reader.chunk_iterator(CHUNK_POINTS):
                rgb = np.column_stack([np.asarray(chunk[k]) for k in ("red", "green", "blue")])
                if rgb.max() > 255:
                    raise ContractError(
                        f"{path}: a colour value is above 255; 16-bit colour is not opened"
                    )
                xyz = np.column_stack([np.asarray(chunk[k]) for k in "xyz"])
                yield xyz, rgb.astype(np.uint8)
    except (ContractError, OSError):
        raise
    except BaseException as e:
        # A panic inside lazrs is a BaseException, not an Exception.
        if not isinstance(e, Exception) and type(e).__module__ != "pyo3_runtime":
            raise
        raise ContractError(
            f"{path}: {_CUT}: laspy could not read its points ({type(e).__name__})"
        ) from None


__all__ = [
    "CHUNK_POINTS",
    "LasHead",
    "check_values",
    "read_chunks",
    "read_head",
    "require_laspy",
    "unit_evidence",
]
