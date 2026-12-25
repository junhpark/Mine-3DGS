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
  reads the Spherical Video RFC v1 ``uuid`` box of a ``trak`` and ``moov/udta/RMKN``'s RICOH
  Image Type (1 equirectangular; anything else is refused). It lives in
  ``minegs.ingest.common.projection_evidence``, with the TIFF reader ``ricoh_image_type`` and
  the evidence labels, because Phase 3 reads a ``--kind video360`` video file the same way
  (Phase 3 §17.10, PO 2026-12-22); this module re-exports those names, and their default wording
  is this command's (``PHASE9_WORDING``). That module's text says what is read and how a box
  that cannot be read is refused.
* ``jpeg_projection_evidence`` / ``folder_projection_evidence``: a photo's APP1 XMP
  ``GPano:ProjectionType`` (THETA writes Photo Sphere XMP into equirectangular JPEGs only) and its
  APP1 Exif MakerNote's same RICOH Image Type. A folder whose every image carries positive
  evidence is ``"ricoh_image_type_equirectangular"`` when every image says so by its Image Type
  and not every one by GPano, else ``"gpano_equirectangular"`` (§5.5 "사진 폴더": the photo
  folder's label, read from GPano and the MakerNote both); a folder with one image that carries
  neither is ``"absent"``. A PNG carries neither.

Fail-closed reading (D17): a segment that is present but cannot be read may be the contrary
evidence, so it is refused. A photo that is not a JPEG (a PNG) has no segments to read:
``"absent"``. ``"absent"`` is recorded and the run goes on (#23): such an input may be dual
fisheye, and nothing here can tell.

TIFF offsets are counted from the TIFF header, as in every Exif IFD. The README does not say
what the MakerNote's 0x4001 offset counts from; the header is assumed there too [inferred]. A
real file laid out otherwise is refused as unreadable (fail-closed), never read as ``"absent"``.
"""

from __future__ import annotations

import struct
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from pathlib import Path
from typing import BinaryIO

from minegs.core.errors import ContractError
from minegs.ingest.common.geometry import PanoConvention

# The video file's reader and the TIFF reader, shared with Phase 3 (re-exported here).
from minegs.ingest.common.projection_evidence import (
    _XML_ERRORS,
    EVIDENCE_ABSENT,
    RICOH_EQUIRECTANGULAR,
    RICOH_IMAGE_TYPE_EQUIRECTANGULAR,
    RICOH_IMAGE_TYPES,
    SPHERICAL_V1_EQUIRECTANGULAR,
    SPHERICAL_V1_UUID,
    _not_equirectangular,
    _unreadable,
    _UnreadableError,
    mp4_projection_evidence,
    ricoh_image_type,
)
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

#: The photo folder's ``VisualRunRecord.source.projection_evidence`` value (§4.2, §5.5); the
#: video file's values and ``"absent"`` are re-exported from the shared reader above.
GPANO_EQUIRECTANGULAR = "gpano_equirectangular"
#: The Photo Sphere XMP namespace (GPano).
GPANO_NS = "http://ns.google.com/photos/1.0/panorama/"

_EXIF_HEADER = b"Exif\0\0"
_XMP_HEADER = b"http://ns.adobe.com/xap/1.0/\0"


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
