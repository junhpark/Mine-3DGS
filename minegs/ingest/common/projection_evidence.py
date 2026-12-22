"""The projection evidence of a video file: whether its own metadata says it is a stitched
equirectangular panorama (docs/PHASE9_CONTRACT.md §5.5, D17, #23; Phase 3 §17.10).

Read-only, with no new dependency (no ffprobe: it gives positive evidence only). Two callers read
the same file the same way and differ only in the words their refusals end with
(``EvidenceWording``): ``visual run --camera theta`` (``minegs.visual.theta``, which re-exports
these names and keeps the photo readers), and Phase 3 ``build_frameset`` for a ``--kind
video360`` video file (the PO's answer of 2026-12-22: a dual-fisheye video is refused there too).

``mp4_projection_evidence`` is a small ISO base media (MP4) box walker over the file. It reads
two places, both inside ``moov``:

* the Spherical Video RFC v1 ``uuid`` box ``ffcc8263-f855-4a93-8814-587a02521fdd`` in a
  ``trak`` (``theta-metadata/README.md`` "Video Metadata": stored only when the video is
  stitched as equirectangular). Its XML must say ``Stitched`` true and ``ProjectionType``
  equirectangular (and ``Spherical`` true when it says it), in any ``trak``; the positive label
  ``"spherical_v1_equirectangular"`` is taken from a video ``trak`` (``mdia/hdlr`` ``vide``)
  only;
* ``moov/udta/RMKN`` ("Same structure as Photo Metadata"): TIFF header, 0th IFD, Exif IFD
  (0x8769), MakerNote (0x927C) with the ``Ricoh\\0\\0\\0`` header, its tag 0x4001 (offset of the
  RICOH THETA IFD), and that IFD's tag 0x0001 Image Type (SHORT): ``1`` equirectangular, ``2``
  to ``6`` dual or single fisheye. Anything but ``1`` is refused: it is the one piece of
  contrary evidence there is (T4). Type 1 is ``"ricoh_image_type_equirectangular"`` and is
  preferred to the ``uuid`` label (the maker's own word).

Fail-closed reading (D17): a box that is present but cannot be read may be the contrary
evidence, so it is refused, as is an MP4 whose box structure cannot be walked through ``moov``
(absence cannot be shown there). A video file is read as ISO base media when its first eight
bytes are a box header: a box type an ISO base media file or a QuickTime movie starts with
(``ftyp``, ``styp``, ``uuid``, ``moov``, ``mdat``, ``free``, ``skip``, ``wide``, ``pnot``)
whatever its size (one past the end of the file is a cut file, refused by the walk), or any other
type of four printable ASCII characters with a size of 0, 1 or 8 up to the file's size. A video
file that does not start so (an AVI, a Matroska file, an MPEG stream) has no boxes to read:
``"absent"``. ``"absent"`` lets the caller go on (#23): such an input may be dual fisheye, and
nothing here can tell. A file of another format whose first eight bytes happen to read as a box
header is walked, and refused when the walk fails (fail-closed).

TIFF offsets are counted from the TIFF header, as in every Exif IFD. The README does not say
what the MakerNote's 0x4001 offset counts from; the header is assumed there too [inferred]. A
real file laid out otherwise is refused as unreadable (fail-closed), never read as ``"absent"``.

This module imports nothing from ``minegs.visual`` or ``minegs.ingest.video``: Phase 3 reads it
without depending on the visual path, and ``minegs.visual.theta`` imports Phase 3.
"""

from __future__ import annotations

import os
import struct
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from minegs.core.errors import ContractError

#: ``VisualRunRecord.source.projection_evidence`` values of a video file (§4.2, §5.5, #23).
SPHERICAL_V1_EQUIRECTANGULAR = "spherical_v1_equirectangular"
RICOH_IMAGE_TYPE_EQUIRECTANGULAR = "ricoh_image_type_equirectangular"
EVIDENCE_ABSENT = "absent"

#: The Spherical Video RFC v1 ``uuid`` box's user type (``theta-metadata/README.md``).
SPHERICAL_V1_UUID = bytes.fromhex("ffcc8263f8554a938814587a02521fdd")
#: RICOH THETA IFD tag 0x0001 Image Type: 1 Equirectangular; 2, 3 DualFisheye; 4 to 6
#: SingleFisheye (``theta-metadata/README.md`` "RICOH THETA IFD").
RICOH_IMAGE_TYPES = {
    1: "Equirectangular",
    2: "DualFisheye",
    3: "DualFisheye (upright)",
    4: "SingleFisheye",
    5: "SingleFisheye (Front-lens)",
    6: "SingleFisheye (Rear-lens)",
}
RICOH_EQUIRECTANGULAR = 1

#: Box types an ISO base media file (or a QuickTime movie, or a media segment) starts with: a
#: file that starts with one is walked whatever the box's size says.
_FIRST_BOXES = frozenset(
    {b"ftyp", b"styp", b"uuid", b"moov", b"mdat", b"free", b"skip", b"wide", b"pnot"}
)
#: The bytes any other first box type is made of: printable ASCII.
_BOX_TYPE_BYTES = frozenset(range(0x20, 0x7F))
#: The largest box payloads read into memory: the spherical XML and the RMKN TIFF.
_MAX_XML = 1 << 20
_MAX_RMKN = 1 << 26
_RICOH_MAKERNOTE = b"Ricoh\0\0\0"

_TAG_EXIF_IFD = 0x8769
_TAG_MAKERNOTE = 0x927C
_TAG_THETA_IFD = 0x4001
_TAG_IMAGE_TYPE = 0x0001
#: Bytes per value of each TIFF type (BYTE … IFD).
_TIFF_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8, 13: 4}

#: What ``ET.fromstring`` raises for bytes it cannot parse: a syntax error, an XML declaration
#: naming an encoding Python does not know (LookupError) or one expat does not take (ValueError).
_XML_ERRORS = (ET.ParseError, LookupError, ValueError)


@dataclass(frozen=True)
class EvidenceWording:
    """The words a refusal ends with: what takes only a stitched equirectangular input
    (``takes``), and where that rule is written (``ref``)."""

    takes: str
    ref: str


#: ``visual run --camera theta`` (Phase 9 §5.5): the texts as they were before the move.
PHASE9_WORDING = EvidenceWording(takes="--camera theta", ref="docs/PHASE9_CONTRACT.md §5.5")
#: Phase 3 ``build_frameset`` of a ``--kind video360`` video file (Phase 3 §17.10, PO 2026-12-22).
PHASE3_WORDING = EvidenceWording(takes="--kind video360", ref="docs/PHASE3_CONTRACT.md §17.10")


class _UnreadableError(Exception):
    """A structure that is there and cannot be read (an internal signal; callers refuse)."""


# ---------------------------------------------------------------- TIFF (Exif, RMKN)


class _Tiff:
    """A bounds-checked reader of one TIFF structure (``II*\\0`` or ``MM\\0*``)."""

    def __init__(self, data: bytes) -> None:
        if data[:4] == b"II*\0":
            self.order = "<"
        elif data[:4] == b"MM\0*":
            self.order = ">"
        else:
            raise _UnreadableError(f"no TIFF header (it starts {data[:4]!r})")
        self.data = data

    def _unpack(self, fmt: str, offset: int) -> int:
        size = struct.calcsize(fmt)
        if offset < 0 or offset + size > len(self.data):
            raise _UnreadableError(f"offset {offset} lies outside the {len(self.data)} bytes there")
        return struct.unpack_from(self.order + fmt, self.data, offset)[0]

    def first_ifd(self) -> int:
        return self._unpack("I", 4)

    def ifd(self, offset: int, what: str) -> dict[int, tuple[int, int, int]]:
        """The entries of the IFD at ``offset``: tag → (type, count, offset of the value
        field). A tag listed twice cannot be read one way."""
        count = self._unpack("H", offset)
        if offset + 2 + 12 * count > len(self.data):
            raise _UnreadableError(f"{what} at offset {offset} lists {count} entries past the end")
        out: dict[int, tuple[int, int, int]] = {}
        for k in range(count):
            at = offset + 2 + 12 * k
            tag = self._unpack("H", at)
            if tag in out:
                raise _UnreadableError(f"{what} lists tag 0x{tag:04X} twice")
            out[tag] = (self._unpack("H", at + 2), self._unpack("I", at + 4), at + 8)
        return out

    def span(self, entry: tuple[int, int, int], what: str) -> tuple[int, int]:
        """(offset, length) of an entry's value bytes."""
        kind, n, field = entry
        if kind not in _TIFF_SIZES:
            raise _UnreadableError(f"{what} has the unknown TIFF type {kind}")
        length = _TIFF_SIZES[kind] * n
        offset = field if length <= 4 else self._unpack("I", field)
        if offset + length > len(self.data):
            raise _UnreadableError(f"{what} ({length} bytes at offset {offset}) runs past the end")
        return offset, length

    def pointer(self, entry: tuple[int, int, int], what: str) -> int:
        kind, n, field = entry
        if kind not in (4, 13) or n != 1:
            raise _UnreadableError(f"{what} is TIFF type {kind} x{n}, not one LONG offset")
        return self._unpack("I", field)

    def short(self, entry: tuple[int, int, int], what: str) -> int:
        kind, n, field = entry
        if kind != 3 or n != 1:
            raise _UnreadableError(f"{what} is TIFF type {kind} x{n}, not one SHORT")
        return self._unpack("H", field)


def ricoh_image_type(tiff: bytes) -> int | None:
    """The RICOH THETA IFD's Image Type in a TIFF structure (an Exif APP1 body or an RMKN box):
    0th IFD → Exif IFD (0x8769) → MakerNote (0x927C) starting ``Ricoh\\0\\0\\0`` → its tag
    0x4001 → the RICOH THETA IFD's tag 0x0001 (SHORT). None when there is no Exif IFD, no
    MakerNote, a MakerNote of another maker, or no 0x4001; ``_UnreadableError`` when a part that is
    there cannot be read, including a RICOH THETA IFD without tag 0x0001."""
    r = _Tiff(tiff)
    ifd0 = r.ifd(r.first_ifd(), "the 0th IFD")
    if _TAG_EXIF_IFD not in ifd0:
        return None
    exif = r.ifd(r.pointer(ifd0[_TAG_EXIF_IFD], "the Exif IFD pointer"), "the Exif IFD")
    if _TAG_MAKERNOTE not in exif:
        return None
    offset, length = r.span(exif[_TAG_MAKERNOTE], "the MakerNote")
    if length < len(_RICOH_MAKERNOTE) or tiff[offset : offset + 8] != _RICOH_MAKERNOTE:
        return None
    maker = r.ifd(offset + len(_RICOH_MAKERNOTE), "the RICOH MakerNote IFD")
    if _TAG_THETA_IFD not in maker:
        return None
    theta = r.ifd(r.pointer(maker[_TAG_THETA_IFD], "tag 0x4001"), "the RICOH THETA IFD")
    if _TAG_IMAGE_TYPE not in theta:
        raise _UnreadableError("the RICOH THETA IFD has no tag 0x0001 (Image Type)")
    return r.short(theta[_TAG_IMAGE_TYPE], "the Image Type (tag 0x0001)")


def _not_equirectangular(
    path: Path, where: str, value: int, wording: EvidenceWording = PHASE9_WORDING
) -> ContractError:
    name = RICOH_IMAGE_TYPES.get(value, "not a type the maker's README lists")
    return ContractError(
        f"{path}: the RICOH Image Type in {where} is {value} ({name}), not 1 (Equirectangular): "
        f"{wording.takes} takes a stitched equirectangular input, and the maker's own metadata "
        f"says this one is not ({wording.ref})"
    )


def _unreadable(
    path: Path, where: str, why: object, wording: EvidenceWording = PHASE9_WORDING
) -> ContractError:
    return ContractError(
        f"{path}: {where} is there but cannot be read ({why}). It may be the evidence that this "
        f"is not a stitched equirectangular input, so the input is refused ({wording.ref})"
    )


# ---------------------------------------------------------------- MP4 (ISO base media)


@dataclass(frozen=True)
class _Box:
    kind: bytes
    start: int  # the payload's first byte (past the header and a uuid's user type)
    end: int
    usertype: bytes | None


def _boxes(f: BinaryIO, start: int, end: int, where: str) -> Iterator[_Box]:
    """The boxes from ``start`` to ``end``, one at a time; ``_UnreadableError`` for a box whose
    size lies outside its parent or is smaller than its header. Zero bytes shorter than a box
    header close a container (QuickTime's terminator)."""
    pos = start
    while pos < end:
        f.seek(pos)
        rest = end - pos
        if rest < 8:
            if f.read(rest).strip(b"\0"):
                raise _UnreadableError(f"{rest} stray bytes at offset {pos} in {where}")
            return
        head = f.read(8)
        if len(head) < 8:
            raise _UnreadableError(f"the file ends inside a box header at offset {pos}")
        size, kind = struct.unpack(">I4s", head)
        header = 8
        if size == 1:
            big = f.read(8)
            if len(big) < 8:
                raise _UnreadableError(f"the file ends inside a box header at offset {pos}")
            size, header = struct.unpack(">Q", big)[0], 16
        elif size == 0:
            size = end - pos  # to the end of the parent
        usertype = None
        if kind == b"uuid":
            usertype = f.read(16)
            if len(usertype) < 16:
                raise _UnreadableError(f"the file ends inside a uuid box header at offset {pos}")
            header += 16
        if size < header:
            raise _UnreadableError(
                f"box {kind!r} at offset {pos} has size {size}, below its header"
            )
        if pos + size > end:
            raise _UnreadableError(
                f"box {kind!r} at offset {pos} has size {size}, past the end of {where} "
                f"(offset {end})"
            )
        yield _Box(kind, pos + header, pos + size, usertype)
        pos += size


def _payload(f: BinaryIO, box: _Box, limit: int, what: str) -> bytes:
    length = box.end - box.start
    if length > limit:
        raise _UnreadableError(f"{what} of {length} bytes is larger than the {limit} read here")
    f.seek(box.start)
    data = f.read(length)
    if len(data) != length:
        raise _UnreadableError(f"the file ends inside {what}")
    return data


def _local(tag: object) -> str | None:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else None


def _check_spherical(path: Path, xml: bytes, wording: EvidenceWording = PHASE9_WORDING) -> None:
    """A Spherical Video RFC v1 XML that does not say a stitched equirectangular video, or that
    cannot be parsed, is refused (§5.5)."""
    try:
        root = ET.fromstring(xml)
    except _XML_ERRORS as e:
        where = "the spherical video XML (Spherical Video RFC v1 uuid box)"
        raise _unreadable(path, where, e, wording) from e
    said: dict[str, list[str]] = {"Spherical": [], "Stitched": [], "ProjectionType": []}
    for el in root.iter():
        name = _local(el.tag)
        if name in said:
            said[name].append((el.text or "").strip())
    stitched = bool(said["Stitched"]) and all(v.lower() == "true" for v in said["Stitched"])
    equirect = bool(said["ProjectionType"]) and all(
        v.lower() == "equirectangular" for v in said["ProjectionType"]
    )
    spherical = all(v.lower() == "true" for v in said["Spherical"])
    if not (stitched and equirect and spherical):
        shown = "; ".join(f"{k} {' / '.join(map(repr, v)) or '(none)'}" for k, v in said.items())
        raise ContractError(
            f"{path}: the spherical video XML (Spherical Video RFC v1 uuid box) says {shown}: "
            f"not a stitched equirectangular video, which is what {wording.takes} takes "
            f"({wording.ref})"
        )


def _mp4_evidence(f: BinaryIO, size: int, path: Path, wording: EvidenceWording) -> str:
    moov = next((b for b in _boxes(f, 0, size, "the file") if b.kind == b"moov"), None)
    if moov is None:
        raise _UnreadableError("no moov box (the movie's metadata) in the file")
    video_label = False
    ricoh: list[int] = []
    for child in _boxes(f, moov.start, moov.end, "moov"):
        if child.kind == b"trak":
            handler: bytes | None = None
            xmls: list[bytes] = []
            for t in _boxes(f, child.start, child.end, "trak"):
                if t.kind == b"mdia":
                    for m in _boxes(f, t.start, t.end, "mdia"):
                        if m.kind == b"hdlr":
                            body = _payload(f, m, 1 << 16, "an hdlr box")
                            if len(body) < 12:
                                raise _UnreadableError(f"an hdlr box of {len(body)} bytes")
                            handler = body[8:12]
                elif t.kind == b"uuid" and t.usertype == SPHERICAL_V1_UUID:
                    xmls.append(_payload(f, t, _MAX_XML, "the spherical video XML"))
            for xml in xmls:
                _check_spherical(path, xml, wording)
            video_label = video_label or (bool(xmls) and handler == b"vide")
        elif child.kind == b"udta":
            for u in _boxes(f, child.start, child.end, "udta"):
                if u.kind == b"RMKN":
                    body = _payload(f, u, _MAX_RMKN, "moov/udta/RMKN")
                    try:
                        value = ricoh_image_type(body)
                    except _UnreadableError as e:
                        raise _unreadable(path, "moov/udta/RMKN", e, wording) from e
                    if value is None:
                        raise _unreadable(
                            path,
                            "moov/udta/RMKN",
                            "it holds no RICOH THETA IFD Image Type",
                            wording,
                        )
                    if value != RICOH_EQUIRECTANGULAR:
                        raise _not_equirectangular(path, "moov/udta/RMKN", value, wording)
                    ricoh.append(value)
    if ricoh:
        return RICOH_IMAGE_TYPE_EQUIRECTANGULAR
    if video_label:
        return SPHERICAL_V1_EQUIRECTANGULAR
    return EVIDENCE_ABSENT


def _box_header(head: bytes, file_size: int) -> bool:
    """Whether a file of ``file_size`` bytes that starts with ``head`` (8 bytes) starts with an
    ISO base media box header: one of ``_FIRST_BOXES`` (its size is checked by the walk), or a
    type of four printable ASCII characters and a size of 0 (to the end of the file), 1 (a 64-bit
    size follows) or from 8 to the file's size."""
    if head[4:8] in _FIRST_BOXES:
        return True
    size = struct.unpack(">I", head[:4])[0]
    plausible_size = size in (0, 1) or 8 <= size <= file_size
    return plausible_size and all(b in _BOX_TYPE_BYTES for b in head[4:8])


def mp4_projection_evidence(path: str | Path, *, wording: EvidenceWording = PHASE9_WORDING) -> str:
    """The projection evidence of a video file (§5.5, D17): ``"ricoh_image_type_equirectangular"``,
    ``"spherical_v1_equirectangular"`` or ``"absent"``; ``ContractError`` for contrary evidence
    and for what cannot be read (see the module text). ``wording`` picks the words the refusals
    end with; the default is ``visual run --camera theta``'s."""
    p = Path(path)
    try:
        with open(p, "rb") as f:
            size = os.fstat(f.fileno()).st_size
            head = f.read(8)
            if len(head) < 8 or not _box_header(head, size):
                return EVIDENCE_ABSENT  # not an ISO base media file: no boxes to read
            try:
                return _mp4_evidence(f, size, p, wording)
            except _UnreadableError as e:
                raise ContractError(
                    f"{p}: an MP4 (ISO base media) file whose boxes cannot be walked through "
                    f"moov ({e}), so the absence of a spherical video XML or a RICOH Image "
                    f"Type that says it is not equirectangular cannot be shown ({wording.ref})"
                ) from e
    except OSError as e:
        raise ContractError(f"{p}: cannot read SOURCE ({e})") from e


__all__ = [
    "EVIDENCE_ABSENT",
    "PHASE3_WORDING",
    "PHASE9_WORDING",
    "RICOH_EQUIRECTANGULAR",
    "RICOH_IMAGE_TYPES",
    "RICOH_IMAGE_TYPE_EQUIRECTANGULAR",
    "SPHERICAL_V1_EQUIRECTANGULAR",
    "SPHERICAL_V1_UUID",
    "EvidenceWording",
    "mp4_projection_evidence",
    "ricoh_image_type",
]
