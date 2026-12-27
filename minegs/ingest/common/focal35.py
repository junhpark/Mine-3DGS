"""The 35 mm equivalent focal length a video or a photo says about itself
(docs/PHASE10_CONTRACT.md §13.6 and P10-38).

It is a diagnostic's input: whatever is missing, cannot be read or is not a finite number above 0
is None, never a refusal. The box walker is ``projection_evidence``'s, whose own callers refuse
what it cannot read.
"""

from __future__ import annotations

import math
import os
import struct
from pathlib import Path
from typing import BinaryIO

from minegs.ingest.common.projection_evidence import _Box, _boxes, _payload, _UnreadableError

#: The key an iPhone writes into ``moov/meta``. The same key in a track is not read.
QUICKTIME_KEY = "com.apple.quicktime.camera.focal_length.35mm_equivalent"

_MAX_META = 1 << 20
#: A value longer than this is no number (and an integer this long still fits a float).
_MAX_VALUE = 64
#: QuickTime's well-known types of an integer. How many bytes it has is the box's length.
_SIGNED = (21, 65, 66, 67, 74)
_UNSIGNED = (22, 75, 76, 77, 78)

_EXIF_IFD = 0x8769
_FOCAL_LENGTH_IN_35MM_FILM = 0xA405


def quicktime_focal_35mm(path: str | Path) -> float | None:
    """The value of ``QUICKTIME_KEY`` in a QuickTime or MP4 file's ``moov/meta``."""
    try:
        with open(path, "rb") as f:
            value = _moov_meta_value(f, os.fstat(f.fileno()).st_size)
    except (OSError, _UnreadableError, struct.error, ValueError):
        return None
    return _positive(value)


def exif_focal_35mm(path: str | Path) -> float | None:
    """A photo's EXIF FocalLengthIn35mmFilm (0xA405), where 0 means unknown."""
    from PIL import Image

    try:
        # Not getexif(): it decodes a whole PNG to look for EXIF behind the pixels.
        with Image.open(path) as im:
            raw = im.info.get("exif")
        exif = Image.Exif()
        exif.load(raw)
        value = float(exif.get_ifd(_EXIF_IFD).get(_FOCAL_LENGTH_IN_35MM_FILM, 0))
    except Exception:  # Pillow raises SyntaxError, TypeError and more for a damaged EXIF block, and
        return None  # an error here would throw away a finished reconstruction
    return _positive(value)


def _positive(value: float | None) -> float | None:
    return value if value is not None and 0 < value < math.inf else None


def _moov_meta_value(f: BinaryIO, size: int) -> float | None:
    moov = _first(f, 0, size, b"moov")
    meta = _first(f, moov.start, moov.end, b"meta")
    # ISO's meta box has a version field of four bytes in front of its boxes, QuickTime's has none.
    f.seek(meta.start)
    start = meta.start if f.read(8)[4:] == b"hdlr" else meta.start + 4
    hdlr = _payload(f, _first(f, start, meta.end, b"hdlr"), _MAX_META, "moov/meta/hdlr")
    if hdlr[8:12] != b"mdta":
        return None
    keys = _payload(f, _first(f, start, meta.end, b"keys"), _MAX_META, "moov/meta/keys")
    ilst = _first(f, start, meta.end, b"ilst")
    item = _first(f, ilst.start, ilst.end, struct.pack(">I", _key_index(keys)))
    data = _payload(f, _first(f, item.start, item.end, b"data"), _MAX_VALUE, "a metadata value")
    return _number(struct.unpack_from(">I", data)[0], data[8:])  # type, locale, value


def _first(f: BinaryIO, start: int, end: int, kind: bytes) -> _Box:
    for box in _boxes(f, start, end, "its parent"):
        if box.kind == kind:
            return box
    raise _UnreadableError(f"no {kind!r} box")


def _key_index(keys: bytes) -> int:
    """The place of ``QUICKTIME_KEY`` in a ``keys`` box, which ``ilst`` names its value by: from 1."""
    at = 8  # version and flags, then the number of keys
    for index in range(1, struct.unpack_from(">I", keys, 4)[0] + 1):
        size, namespace = struct.unpack_from(">I4s", keys, at)
        if not 8 <= size <= len(keys) - at:
            # A size of 0 would also stay on the spot, up to 2^32 times.
            raise _UnreadableError(f"key {index} has size {size}")
        if namespace == b"mdta" and keys[at + 8 : at + size] == QUICKTIME_KEY.encode():
            return index
        at += size
    raise _UnreadableError(f"no key {QUICKTIME_KEY}")


def _number(kind: int, raw: bytes) -> float | None:
    if kind == 1:  # UTF-8
        return float(raw.decode("utf-8"))
    if kind in _SIGNED or kind in _UNSIGNED:
        return float(int.from_bytes(raw, "big", signed=kind in _SIGNED))
    if kind in (23, 24):
        return struct.unpack(">f" if kind == 23 else ">d", raw)[0]
    return None


__all__ = ["QUICKTIME_KEY", "exif_focal_35mm", "quicktime_focal_35mm"]
