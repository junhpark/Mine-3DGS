"""The Ricoh THETA preset of the visual path (docs/PHASE9_CONTRACT.md §5.5, AD-8, #5, #23).

The preset fills a ``PanoConvention`` and its source string; both stay in
``FrameSetRecord.pano_convention`` unchanged (no schema change). Its values are inferred, not
confirmed by a maker's sentence or by a real THETA file (§5.5 "근거"), so everything that shows
it says "unverified" until the PO's first run with a real file amends §5.5 (§9 사람 gate).

Input checks of ``--camera theta`` (§5.5 "입력 검사"), all read-only and with no new dependency
(no ffprobe, §5.5: it gives positive evidence only, §2.6 T4):

* ``check_two_to_one``: every frame is 2:1 (width twice the height). That is necessary for an
  equirectangular panorama and not enough: V/Z1 dual-fisheye video is 3840x1920 too (T4).
* ``mp4_projection_evidence``: a small ISO base media (MP4) box walker over the SOURCE file. It
  reads two places, both inside ``moov``:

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

* ``jpeg_projection_evidence`` / ``folder_projection_evidence``: a photo's APP1 XMP
  ``GPano:ProjectionType`` (THETA writes Photo Sphere XMP into equirectangular JPEGs only) and its
  APP1 Exif MakerNote's same RICOH Image Type. A folder whose every image carries positive
  evidence is ``"ricoh_image_type_equirectangular"`` when every image says so by its Image Type
  and not every one by GPano, else ``"gpano_equirectangular"`` (§5.5 "사진 폴더": the photo
  folder's label, read from GPano and the MakerNote both); a folder with one image that carries
  neither is ``"absent"``. A PNG carries neither.

Fail-closed reading (D17): a box or segment that is present but cannot be read may be the
contrary evidence, so it is refused, as is an MP4 whose box structure cannot be walked through
``moov`` (absence cannot be shown there). A video file is read as ISO base media when its first
eight bytes are a box header: a box type an ISO base media file or a QuickTime movie starts
with (``ftyp``, ``styp``, ``uuid``, ``moov``, ``mdat``, ``free``, ``skip``, ``wide``, ``pnot``)
whatever its size (one past the end of the file is a cut file, refused by the walk), or any
other type of four printable ASCII characters with a size of 0, 1 or 8 up to the file's size. A
video file that does not start so (an AVI, a Matroska file, an MPEG stream), or a photo that is
not a JPEG (a PNG), has no boxes or segments to read: ``"absent"``. ``"absent"`` is recorded and
the run goes on (#23): such an input may be dual fisheye, and nothing here can tell. A file of
another format whose first eight bytes happen to read as a box header is walked, and refused
when the walk fails (fail-closed).

TIFF offsets are counted from the TIFF header, as in every Exif IFD. The README does not say
what the MakerNote's 0x4001 offset counts from; the header is assumed there too [inferred]. A
real file laid out otherwise is refused as unreadable (fail-closed), never read as ``"absent"``.
"""

from __future__ import annotations

import os
import struct
import xml.etree.ElementTree as ET
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from minegs.core.errors import ContractError
from minegs.ingest.common.geometry import PanoConvention
from minegs.ingest.video.build import find_images

_REF = "docs/PHASE9_CONTRACT.md"

#: The fixed source string of the preset (§5.5): it names "theta preset" and "unverified".
THETA_PRESET_SOURCE = "theta preset v1 (unverified; docs/PHASE9_CONTRACT.md §5.5)"
#: The preset's convention, all five fields (§5.5 "값"). A frame set carries the preset only when
#: its ``pano_convention`` equals this in every field.
THETA_PRESET = PanoConvention(
    az_sign=-1,
    el_flip=False,
    az_offset_deg=180.0,
    source=THETA_PRESET_SOURCE,
    vendor="RICOH THETA",
)
#: ``VisualRunRecord.source.camera_preset`` / ``preset_status`` for a THETA run (§4.2).
THETA_CAMERA_PRESET = "theta"
PRESET_UNVERIFIED = "unverified"

#: ``VisualRunRecord.source.projection_evidence`` values (§4.2, §5.5, #23).
SPHERICAL_V1_EQUIRECTANGULAR = "spherical_v1_equirectangular"
RICOH_IMAGE_TYPE_EQUIRECTANGULAR = "ricoh_image_type_equirectangular"
GPANO_EQUIRECTANGULAR = "gpano_equirectangular"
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
#: The Photo Sphere XMP namespace (GPano).
GPANO_NS = "http://ns.google.com/photos/1.0/panorama/"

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
_EXIF_HEADER = b"Exif\0\0"
_XMP_HEADER = b"http://ns.adobe.com/xap/1.0/\0"
_RICOH_MAKERNOTE = b"Ricoh\0\0\0"

_TAG_EXIF_IFD = 0x8769
_TAG_MAKERNOTE = 0x927C
_TAG_THETA_IFD = 0x4001
_TAG_IMAGE_TYPE = 0x0001
#: Bytes per value of each TIFF type (BYTE … IFD).
_TIFF_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8, 13: 4}


class _UnreadableError(Exception):
    """A structure that is there and cannot be read (an internal signal; callers refuse)."""


# ---------------------------------------------------------------- 2:1


def check_two_to_one(frames: Sequence[str | Path]) -> None:
    """Every frame is 2:1 (width twice the height), or ``ContractError`` naming the first one
    that is not (§5.5: necessary for an equirectangular panorama; a THETA X lens file is
    2752x2752)."""
    from PIL import Image

    for frame in frames:
        p = Path(frame)
        try:
            with Image.open(p) as im:
                width, height = im.size
        except (OSError, ValueError, Image.DecompressionBombError) as e:
            raise ContractError(f"{p}: cannot read the size of this frame ({e})") from e
        if width != 2 * height:
            raise ContractError(
                f"{p}: a {width}x{height} frame is not 2:1 (width twice the height). --camera "
                "theta takes stitched equirectangular panoramas, which are 2:1; a lens file of "
                f"one fisheye or a cropped frame is not one ({_REF} §5.5)"
            )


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


def _not_equirectangular(path: Path, where: str, value: int) -> ContractError:
    name = RICOH_IMAGE_TYPES.get(value, "not a type the maker's README lists")
    return ContractError(
        f"{path}: the RICOH Image Type in {where} is {value} ({name}), not 1 (Equirectangular): "
        "--camera theta takes a stitched equirectangular input, and the maker's own metadata "
        f"says this one is not ({_REF} §5.5)"
    )


def _unreadable(path: Path, where: str, why: object) -> ContractError:
    return ContractError(
        f"{path}: {where} is there but cannot be read ({why}). It may be the evidence that this "
        f"is not a stitched equirectangular input, so the input is refused ({_REF} §5.5)"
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


#: What ``ET.fromstring`` raises for bytes it cannot parse: a syntax error, an XML declaration
#: naming an encoding Python does not know (LookupError) or one expat does not take (ValueError).
_XML_ERRORS = (ET.ParseError, LookupError, ValueError)


def _check_spherical(path: Path, xml: bytes) -> None:
    """A Spherical Video RFC v1 XML that does not say a stitched equirectangular video, or that
    cannot be parsed, is refused (§5.5)."""
    try:
        root = ET.fromstring(xml)
    except _XML_ERRORS as e:
        where = "the spherical video XML (Spherical Video RFC v1 uuid box)"
        raise _unreadable(path, where, e) from e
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
            "not a stitched equirectangular video, which is what --camera theta takes "
            f"({_REF} §5.5)"
        )


def _mp4_evidence(f: BinaryIO, size: int, path: Path) -> str:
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
                _check_spherical(path, xml)
            video_label = video_label or (bool(xmls) and handler == b"vide")
        elif child.kind == b"udta":
            for u in _boxes(f, child.start, child.end, "udta"):
                if u.kind == b"RMKN":
                    body = _payload(f, u, _MAX_RMKN, "moov/udta/RMKN")
                    try:
                        value = ricoh_image_type(body)
                    except _UnreadableError as e:
                        raise _unreadable(path, "moov/udta/RMKN", e) from e
                    if value is None:
                        raise _unreadable(
                            path, "moov/udta/RMKN", "it holds no RICOH THETA IFD Image Type"
                        )
                    if value != RICOH_EQUIRECTANGULAR:
                        raise _not_equirectangular(path, "moov/udta/RMKN", value)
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


def mp4_projection_evidence(path: str | Path) -> str:
    """The projection evidence of a video file (§5.5, D17): ``"ricoh_image_type_equirectangular"``,
    ``"spherical_v1_equirectangular"`` or ``"absent"``; ``ContractError`` for contrary evidence
    and for what cannot be read (see the module text)."""
    p = Path(path)
    try:
        with open(p, "rb") as f:
            size = os.fstat(f.fileno()).st_size
            head = f.read(8)
            if len(head) < 8 or not _box_header(head, size):
                return EVIDENCE_ABSENT  # not an ISO base media file: no boxes to read
            try:
                return _mp4_evidence(f, size, p)
            except _UnreadableError as e:
                raise ContractError(
                    f"{p}: an MP4 (ISO base media) file whose boxes cannot be walked through "
                    f"moov ({e}), so the absence of a spherical video XML or a RICOH Image "
                    f"Type that says it is not equirectangular cannot be shown ({_REF} §5.5)"
                ) from e
    except OSError as e:
        raise ContractError(f"{p}: cannot read SOURCE ({e})") from e


# ---------------------------------------------------------------- JPEG (a photo folder)


def _app1_segments(f: BinaryIO) -> list[bytes] | None:
    """The APP1 payloads of a JPEG up to its first scan; None when the file is not a JPEG."""
    if f.read(2) != b"\xff\xd8":
        return None
    out: list[bytes] = []
    while True:
        at = f.tell()
        b = f.read(1)
        if not b:
            raise _UnreadableError("the file ends with no start-of-scan segment")
        if b != b"\xff":
            raise _UnreadableError(f"no segment marker at offset {at}")
        m = f.read(1)
        while m == b"\xff":  # fill bytes
            m = f.read(1)
        if not m:
            raise _UnreadableError("the file ends inside a segment marker")
        marker = m[0]
        if marker in (0xDA, 0xD9):  # start of scan, end of image
            return out
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:  # no length
            continue
        raw = f.read(2)
        if len(raw) < 2:
            raise _UnreadableError(f"the file ends inside the length of segment 0xFF{marker:02X}")
        length = struct.unpack(">H", raw)[0]
        if length < 2:
            raise _UnreadableError(f"segment 0xFF{marker:02X} at offset {at} has length {length}")
        body = f.read(length - 2)
        if len(body) != length - 2:
            raise _UnreadableError(f"segment 0xFF{marker:02X} at offset {at} runs past the end")
        if marker == 0xE1:
            out.append(body)


def _gpano_projections(path: Path, xmp: bytes) -> list[str]:
    try:
        root = ET.fromstring(xmp)
    except _XML_ERRORS as e:
        raise _unreadable(path, "the XMP packet (APP1) that would hold GPano", e) from e
    key = f"{{{GPANO_NS}}}ProjectionType"
    found: list[str] = []
    for el in root.iter():
        if el.tag == key:
            found.append((el.text or "").strip())
        if key in el.attrib:
            found.append(el.attrib[key].strip())
    return found


def _jpeg_kinds(path: Path) -> set[str]:
    """The positive evidence one image carries: ``"gpano"`` and/or ``"ricoh"``; empty for an
    image with neither, or for a file that is not a JPEG (a PNG)."""
    try:
        with open(path, "rb") as f:
            try:
                segments = _app1_segments(f)
            except _UnreadableError as e:
                raise _unreadable(path, "the JPEG's segments up to its image data", e) from e
    except OSError as e:
        raise ContractError(f"{path}: cannot read this image ({e})") from e
    kinds: set[str] = set()
    for body in segments or []:
        if body.startswith(_EXIF_HEADER):
            try:
                value = ricoh_image_type(body[len(_EXIF_HEADER) :])
            except _UnreadableError as e:
                raise _unreadable(path, "the Exif APP1 segment (and any RICOH MakerNote)", e) from e
            if value is not None:
                if value != RICOH_EQUIRECTANGULAR:
                    raise _not_equirectangular(path, "the Exif MakerNote", value)
                kinds.add("ricoh")
        elif body.startswith(_XMP_HEADER):
            projections = _gpano_projections(path, body[len(_XMP_HEADER) :])
            contrary = [v for v in projections if v.lower() != "equirectangular"]
            if contrary:
                raise ContractError(
                    f"{path}: GPano ProjectionType {contrary[0]!r} is not equirectangular; "
                    f"--camera theta takes stitched equirectangular panoramas ({_REF} §5.5)"
                )
            if projections:
                kinds.add("gpano")
    return kinds


def jpeg_projection_evidence(path: str | Path) -> str:
    """One photo's projection evidence: ``"gpano_equirectangular"`` (GPano says so),
    ``"ricoh_image_type_equirectangular"`` (only the MakerNote's Image Type 1 says so) or
    ``"absent"``; ``ContractError`` for contrary evidence and for what cannot be read."""
    kinds = _jpeg_kinds(Path(path))
    if "gpano" in kinds:
        return GPANO_EQUIRECTANGULAR
    if "ricoh" in kinds:
        return RICOH_IMAGE_TYPE_EQUIRECTANGULAR
    return EVIDENCE_ABSENT


def folder_projection_evidence(paths: Sequence[str | Path]) -> str:
    """A panorama folder's evidence (§5.5 "사진 폴더"): every image is read (any refusal stands).
    When every image carries positive evidence: ``"ricoh_image_type_equirectangular"`` when every
    image's Image Type is 1 and not every image's GPano says equirectangular, else
    ``"gpano_equirectangular"`` (the contract's photo-folder label, also for a folder whose images
    say so some by GPano and some by the Image Type alone). ``"absent"`` when one image carries
    neither, or there is no image."""
    per_image = [_jpeg_kinds(Path(p)) for p in paths]
    if not per_image or not all(per_image):
        return EVIDENCE_ABSENT
    if all("ricoh" in k for k in per_image) and not all("gpano" in k for k in per_image):
        return RICOH_IMAGE_TYPE_EQUIRECTANGULAR
    return GPANO_EQUIRECTANGULAR


def source_projection_evidence(source: str | Path, *, is_file: bool) -> str:
    """The evidence of a ``visual run --camera theta`` SOURCE: a video file's boxes, or the
    images of a panorama folder (``find_images``, the set Phase 3 copies)."""
    if is_file:
        return mp4_projection_evidence(source)
    return folder_projection_evidence(find_images(source))


def describe_evidence(evidence: str, *, is_file: bool) -> str:
    """The console line of a THETA run (§5.5 "unverified preset" 표시; #23: an ``"absent"``
    result is said on the screen as in the record, with what was not found in a video file
    (``is_file``) or in a panorama folder)."""
    line = f"camera preset theta ({PRESET_UNVERIFIED} preset), projection evidence: {evidence}"
    if evidence == EVIDENCE_ABSENT:
        missing = (
            "SOURCE has no spherical video XML in a video trak and no RICOH Image Type in "
            "moov/udta/RMKN"
            if is_file
            else "not every image carries GPano equirectangular or RICOH Image Type 1"
        )
        line += (
            f" ({missing}, so a dual-fisheye input cannot be told from a stitched "
            "equirectangular one)"
        )
    return line


__all__ = [
    "EVIDENCE_ABSENT",
    "GPANO_EQUIRECTANGULAR",
    "GPANO_NS",
    "PRESET_UNVERIFIED",
    "RICOH_EQUIRECTANGULAR",
    "RICOH_IMAGE_TYPES",
    "RICOH_IMAGE_TYPE_EQUIRECTANGULAR",
    "SPHERICAL_V1_EQUIRECTANGULAR",
    "SPHERICAL_V1_UUID",
    "THETA_CAMERA_PRESET",
    "THETA_PRESET",
    "THETA_PRESET_SOURCE",
    "check_two_to_one",
    "describe_evidence",
    "folder_projection_evidence",
    "jpeg_projection_evidence",
    "mp4_projection_evidence",
    "ricoh_image_type",
    "source_projection_evidence",
]
