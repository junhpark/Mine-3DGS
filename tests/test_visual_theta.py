"""``--camera theta``: the THETA preset's input checks and G1 (a) for video360 (Phase 9 V1, WP5;
docs/PHASE9_CONTRACT.md §5.5, #23, V-T25, §9 (a)).

* V-T25: ``--camera theta`` outside video360 → 2; a frame that is not 2:1 → 2; in a test-made
  MP4, ``moov/udta/RMKN`` Image Type 2 (dual fisheye) → 2, a spherical v1 XML with
  ``Stitched=false`` → 2, Image Type 1 → ``"ricoh_image_type_equirectangular"``, the ``uuid``
  alone → ``"spherical_v1_equirectangular"``, neither → ``"absent"`` and the run goes on. The
  record carries the §5.5 convention, its source names "theta preset" and "unverified", and
  ``preset_status == "unverified"``.
* D17: contrary evidence anywhere (any ``trak``, any photo) refuses; a box, IFD, XMP packet or
  segment that is there and cannot be read refuses; a file that is not an ISO base media file
  (or not a JPEG) is ``"absent"``; the positive ``uuid`` label comes from the video ``trak`` only.
* Every refusal of SOURCE comes before anything is written (before WORKDIR exists, before ffmpeg
  and before the CUDA probe, D24); a 360 frame set whose frames are not 2:1 is not renamed, and
  one already complete is refused and kept.
* G1 (a) video360: a video file (substituted extraction, ``method "copy"``) and a 360 panorama
  folder (``method "none"``, the SOURCE tree digest, GPano evidence) run to the end with SfM and
  the trainer substituted; an edited panorama on resume differs (V-T27).

The MP4 and JPEG files are made by the test (``visual_fakes``), not by a THETA camera: they are
no evidence that real THETA files read this way (§5.5 "시험").
"""

from __future__ import annotations

import ast
import dataclasses
import json
import shutil
import struct
from pathlib import Path

import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.ingest.video.build import build_frameset, copy_extractor
from minegs.ingest.video.models import load_frameset
from minegs.ingest.video.sfm.models import load_sfm
from minegs.visual import theta as theta_mod
from minegs.visual.lock import LOCK_FILE
from minegs.visual.records import VISUAL_FILE, check_visual
from minegs.visual.run import DEFAULT_FPS, VISUAL_RING, visual_run
from minegs.visual.theta import (
    PRESET_UNVERIFIED,
    THETA_PRESET,
    THETA_PRESET_SOURCE,
    check_two_to_one,
    describe_evidence,
    folder_projection_evidence,
    jpeg_projection_evidence,
    mp4_projection_evidence,
)
from minegs.visual.train import tree_digest
from minegs.viz.wording import NOT_METRIC_BANNER, visual_violations
from typer.testing import CliRunner

from visual_fakes import (
    StandInSfm,
    StandInTrainer,
    add_jpeg_metadata,
    dummy_video,
    fake_ffmpeg_script,
    install_fake_tool,
    isolated_path,
    jpeg_with_metadata,
    mp4_box,
    mp4_with_boxes,
    ricoh_tiff,
    ricoh_tiff_listing_image_type_twice,
    spherical_v1_xml,
    textured_frames,
)

runner = CliRunner()

#: §5.5 "값", written out here rather than read from ``THETA_PRESET``.
PRESET_VALUES = {"az_sign": -1, "el_flip": False, "az_offset_deg": 180.0, "vendor": "RICOH THETA"}
DIFFERS = "differs from this request"
NOTHING = "nothing was written"
RICOH = "ricoh_image_type_equirectangular"
SPHERICAL = "spherical_v1_equirectangular"
GPANO = "gpano_equirectangular"
ABSENT = "absent"
#: XML that ``ET.fromstring`` cannot parse without a ``ParseError``: a declaration naming an
#: encoding Python does not know (LookupError) and one expat does not take (ValueError).
UNKNOWN_ENCODING_XML = (
    b'<?xml version="1.0" encoding="x-unknown"?><x:xmpmeta xmlns:x="adobe:ns:meta/"/>'
)
UTF32_XML = b'<?xml version="1.0" encoding="UTF-32"?><x:xmpmeta xmlns:x="adobe:ns:meta/"/>'
SPHERICAL_UNREADABLE = (
    "the spherical video XML (Spherical Video RFC v1 uuid box) is there but cannot be read"
)
XMP_UNREADABLE = "the XMP packet (APP1) that would hold GPano is there but cannot be read"


def _folded(text: object) -> str:
    return " ".join(str(text).split())


def _plain(text: str) -> str:
    """CLI output with rich's box drawing removed and whitespace folded."""
    return _folded("".join(" " if "\u2500" <= c <= "\u257f" else c for c in text))


def _cli(*args: object):
    """``minegs visual run …`` with a terminal wide enough that rich never breaks a path."""
    return runner.invoke(app, ["visual", "run", *map(str, args)], env={"COLUMNS": "4096"})


def _listing(root: Path) -> dict[str, str | None]:
    return {
        p.relative_to(root).as_posix(): sha256_file(p) if p.is_file() else None
        for p in sorted(root.rglob("*"))
    }


@pytest.fixture(autouse=True)
def _no_host_trainer(tmp_path, monkeypatch):
    """No test finds whatever upstream trainer script the host has (§5.3 8)."""
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(tmp_path / "no_such_trainer.py"))
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)


class ExtractorSpy:
    """The copy extractor of ``src`` (it stands in for ffmpeg on a video file), counting calls."""

    def __init__(self, src: Path) -> None:
        self.copy = copy_extractor(src)
        self.calls: list[dict] = []

    def __call__(self, video: Path, out_dir: Path, settings: dict) -> list[Path]:
        self.calls.append(dict(settings))
        return self.copy(video, out_dir, settings)


def _run(source: Path, wd: Path, **kw):
    """``visual_run`` of a THETA 360 SOURCE with SfM and the trainer substituted."""
    kw.setdefault("profile", "preview")
    kw.setdefault("sfm_executor", StandInSfm())
    kw.setdefault("trainer_executor", StandInTrainer())
    kw.setdefault("echo", lambda _line: None)
    return visual_run(source, wd, kind="video360", camera="theta", **kw)


def _panoramas(folder: Path, n: int, **metadata) -> list[Path]:
    """``n`` 2:1 JPEG panoramas that survive Phase 3 selection, each with ``metadata``."""
    frames = textured_frames(folder, n, (256, 128), equirect=True, suffix=".jpg")
    return [add_jpeg_metadata(p, **metadata) for p in frames]


def _non_docstring_literals(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docs = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        and node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
    }
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs
    ]


# ---------------------------------------------------------------- the preset (§5.5 "값")


def test_vt25_the_preset_is_the_contract_s_convention_and_says_it_is_unverified():
    """§5.5: ``PanoConvention(az_sign=-1, el_flip=False, az_offset_deg=180.0,
    source=THETA_PRESET_SOURCE, vendor="RICOH THETA")``; the fixed source string names "theta
    preset" and "unverified" (directive §5.5 "Theta preset 의 출처 기록 생략")."""
    got = dataclasses.asdict(THETA_PRESET)
    assert {k: got[k] for k in PRESET_VALUES} == PRESET_VALUES
    assert got["source"] == THETA_PRESET_SOURCE
    assert "theta preset" in THETA_PRESET_SOURCE and "unverified" in THETA_PRESET_SOURCE
    assert PRESET_UNVERIFIED == "unverified"


# ---------------------------------------------------------------- MP4 boxes (unit)


@pytest.mark.parametrize("byte_order", ["<", ">"], ids=["II", "MM"])
@pytest.mark.parametrize("with_uuid", [False, True], ids=["rmkn", "rmkn_and_uuid"])
def test_vt25_ricoh_image_type_1_is_ricoh_and_comes_ahead_of_the_uuid(
    tmp_path, byte_order, with_uuid
):
    """RMKN Image Type 1 → ``"ricoh_image_type_equirectangular"``, in either TIFF byte order,
    and the maker's Image Type is the label when the spherical ``uuid`` says so too (D17)."""
    xml = spherical_v1_xml() if with_uuid else None
    clip = mp4_with_boxes(
        tmp_path / "clip.mp4", rmkn_image_type=1, byte_order=byte_order, spherical_xml=xml
    )
    assert mp4_projection_evidence(clip) == RICOH


def test_vt25_a_stitched_equirectangular_uuid_in_the_video_trak_is_spherical_v1(tmp_path):
    """The ``uuid`` box alone (no RMKN) → ``"spherical_v1_equirectangular"``; the ``Spherical``
    element may be left out."""
    clip = mp4_with_boxes(tmp_path / "a.mp4", spherical_xml=spherical_v1_xml())
    assert mp4_projection_evidence(clip) == SPHERICAL
    clip = mp4_with_boxes(tmp_path / "b.mp4", spherical_xml=spherical_v1_xml(spherical=None))
    assert mp4_projection_evidence(clip) == SPHERICAL


@pytest.mark.parametrize(
    "layout",
    [{}, {"large_mdat": True}, {"udta_terminator": True}],
    ids=["plain", "64-bit mdat size", "udta terminator"],
)
def test_vt25_an_mp4_with_neither_box_is_absent(tmp_path, layout):
    """Neither the ``uuid`` nor RMKN → ``"absent"`` (#23: the run goes on), whether ``mdat``
    has a 64-bit size or ``udta`` ends with QuickTime's four zero bytes."""
    assert mp4_projection_evidence(mp4_with_boxes(tmp_path / "clip.mp4", **layout)) == ABSENT


def test_a_positive_uuid_in_the_audio_trak_alone_is_absent(tmp_path):
    """D17: the positive label is taken from a video ``trak`` (``hdlr`` ``vide``) only."""
    clip = mp4_with_boxes(
        tmp_path / "clip.mp4", spherical_xml=spherical_v1_xml(), spherical_in="audio"
    )
    assert mp4_projection_evidence(clip) == ABSENT


@pytest.mark.parametrize("image_type", [2, 3, 4, 5, 6, 0, 7, 65535])
def test_vt25_a_ricoh_image_type_other_than_1_is_refused(tmp_path, image_type):
    """RMKN Image Type 2–6 (dual or single fisheye) and any type the README does not list → 2:
    it is the one contrary evidence there is (§5.5, T4)."""
    clip = mp4_with_boxes(
        tmp_path / "clip.mp4", rmkn_image_type=image_type, spherical_xml=spherical_v1_xml()
    )
    with pytest.raises(ContractError) as e:
        mp4_projection_evidence(clip)
    msg = _folded(e.value)
    assert f"the RICOH Image Type in moov/udta/RMKN is {image_type} (" in msg
    assert "not 1 (Equirectangular)" in msg
    if image_type == 2:
        assert "(DualFisheye)" in msg


@pytest.mark.parametrize(
    ("xml", "where"),
    [
        (spherical_v1_xml(stitched="false"), "video"),
        (spherical_v1_xml(stitched="false"), "audio"),
        (spherical_v1_xml(projection="cubemap"), "video"),
        (spherical_v1_xml(projection="cubemap"), "audio"),
        (spherical_v1_xml(spherical="false"), "video"),
        (spherical_v1_xml(stitched=None), "video"),
        (spherical_v1_xml(projection=None), "video"),
    ],
    ids=[
        "not_stitched",
        "not_stitched_in_audio",
        "cubemap",
        "cubemap_in_audio",
        "not_spherical",
        "no_stitched",
        "no_projection",
    ],
)
def test_vt25_a_spherical_xml_that_is_not_stitched_equirectangular_is_refused(tmp_path, xml, where):
    """§5.5: a spherical v1 XML that does not say stitched and equirectangular → 2, in any
    ``trak`` (D17), even with an RMKN Image Type 1 beside it."""
    clip = mp4_with_boxes(
        tmp_path / "clip.mp4", spherical_xml=xml, spherical_in=where, rmkn_image_type=1
    )
    with pytest.raises(ContractError) as e:
        mp4_projection_evidence(clip)
    msg = _folded(e.value)
    assert "spherical video XML" in msg and "not a stitched equirectangular video" in msg


@pytest.mark.parametrize(
    "xml",
    [b"<GSpherical:Stitched>true</GSpherical:Stitched>", UNKNOWN_ENCODING_XML, UTF32_XML],
    ids=["undeclared_prefix", "unknown_encoding", "utf32_declared"],
)
@pytest.mark.parametrize("where", ["video", "audio"])
def test_an_unparseable_spherical_xml_is_refused(tmp_path, where, xml):
    """D17: a present ``uuid`` XML that cannot be parsed may be the contrary evidence → 2 (a
    ``ContractError``, whatever the XML parser raises: also an encoding it does not know)."""
    clip = mp4_with_boxes(tmp_path / "clip.mp4", spherical_xml=xml, spherical_in=where)
    with pytest.raises(ContractError) as e:
        mp4_projection_evidence(clip)
    assert SPHERICAL_UNREADABLE in _folded(e.value)


@pytest.mark.parametrize(
    ("raw", "why"),
    [
        (b"not a TIFF structure", "no TIFF header"),
        (ricoh_tiff(1)[:60], "past the end"),
        (ricoh_tiff(None), "has no tag 0x0001 (Image Type)"),
        (ricoh_tiff(1, image_type_kind=4), "not one SHORT"),
        (ricoh_tiff(1, theta_ifd=False), "it holds no RICOH THETA IFD Image Type"),
        (ricoh_tiff(1, makernote_header=b"Pentax\0\0"), "it holds no RICOH THETA IFD Image Type"),
        (
            ricoh_tiff_listing_image_type_twice(2, 1),
            "the RICOH THETA IFD lists tag 0x0001 twice",
        ),
        (
            ricoh_tiff_listing_image_type_twice(2, 1, byte_order=">"),
            "the RICOH THETA IFD lists tag 0x0001 twice",
        ),
    ],
    ids=[
        "not_tiff",
        "truncated_ifd",
        "no_image_type",
        "long_image_type",
        "no_0x4001",
        "other_maker",
        "image_type_twice",
        "image_type_twice_MM",
    ],
)
def test_a_present_rmkn_that_cannot_be_read_is_refused(tmp_path, raw, why):
    """D17: an RMKN box that is there and does not give one Image Type cannot show that the
    input is not fisheye → 2, never ``"absent"``. An IFD that lists the Image Type twice (2,
    then 1) is not read as its last value."""
    clip = mp4_with_boxes(tmp_path / "clip.mp4", rmkn_raw=raw, spherical_xml=spherical_v1_xml())
    with pytest.raises(ContractError) as e:
        mp4_projection_evidence(clip)
    msg = _folded(e.value)
    assert "moov/udta/RMKN is there but cannot be read" in msg and why in msg


def _iso(*boxes: bytes) -> bytes:
    return mp4_box(b"ftyp", b"isom\0\0\x02\0isom") + b"".join(boxes)


def _hdlr_trak(handler_payload: bytes) -> bytes:
    mdia = mp4_box(b"mdia", mp4_box(b"hdlr", handler_payload))
    return mp4_box(b"trak", mdia)


@pytest.mark.parametrize(
    ("data", "why"),
    [
        (None, "past the end of the file"),  # truncated moov (mp4_with_boxes truncate_at)
        (_iso(mp4_box(b"mdat", b"\0" * 32)), "no moov box"),
        (_iso(mp4_box(b"moov", struct.pack(">I4s", 4, b"trak"))), "below its header"),
        (
            _iso(mp4_box(b"moov", struct.pack(">I4s", 400, b"udta") + b"\0" * 8)),
            "past the end of moov",
        ),
        (_iso(mp4_box(b"moov", mp4_box(b"mvhd", b"\0" * 8) + b"\x01\x02")), "stray bytes"),
        (_iso(mp4_box(b"moov", _hdlr_trak(b"\0" * 6))), "an hdlr box of 6 bytes"),
        (_iso(struct.pack(">I4s", 1, b"moov") + b"\0\0"), "inside a box header"),
        (struct.pack(">I4s", 4096, b"ftyp") + b"isom" + b"\0" * 16, "past the end of the file"),
        (struct.pack(">I4s", 1 << 20, b"mdat") + b"\0" * 64, "past the end of the file"),
        (struct.pack(">I4s", 1 << 20, b"uuid") + bytes(16) + b"\0" * 64, "past the end of"),
    ],
    ids=[
        "truncated_moov",
        "no_moov",
        "size_below_header",
        "past_moov",
        "stray_bytes",
        "short_hdlr",
        "cut_largesize",
        "cut_in_ftyp",
        "cut_in_a_first_mdat",
        "cut_in_a_first_uuid",
    ],
)
def test_an_mp4_whose_boxes_cannot_be_walked_through_moov_is_refused(tmp_path, data, why):
    """D17: an ISO base media file whose structure cannot be walked through ``moov`` cannot
    show that no contrary evidence is there → 2. That includes a file cut inside its first box
    (``ftyp``, an ``mdat`` or a ``uuid`` written first): a box type such a file starts with is
    walked whatever size it gives."""
    clip = tmp_path / "clip.mp4"
    if data is None:
        mp4_with_boxes(clip, rmkn_image_type=1, truncate_at=-20)
    else:
        clip.write_bytes(data)
    with pytest.raises(ContractError) as e:
        mp4_projection_evidence(clip)
    msg = _folded(e.value)
    assert "boxes cannot be walked through moov" in msg and why in msg


def test_what_follows_a_complete_moov_is_not_read(tmp_path):
    """The walk stops at ``moov``: a cut ``mdat`` behind it (a file still being copied, say)
    leaves the evidence ``moov`` gave."""
    whole = mp4_with_boxes(tmp_path / "whole.mp4", spherical_xml=spherical_v1_xml()).read_bytes()
    ftyp_end = struct.unpack(">I", whole[:4])[0]
    mdat_end = ftyp_end + struct.unpack(">I", whole[ftyp_end : ftyp_end + 4])[0]
    clip = tmp_path / "clip.mp4"
    clip.write_bytes(whole[:ftyp_end] + whole[mdat_end:] + struct.pack(">I4s", 999, b"mdat"))
    assert mp4_projection_evidence(clip) == SPHERICAL


def test_a_file_that_is_not_iso_base_media_is_absent(tmp_path):
    """D17: no boxes to read → ``"absent"``: the stand-in video, an empty file, a file shorter
    than a box header, a PNG, a JPEG named like a video, the heads of an AVI, a Matroska file and
    an MPEG program stream, and eight bytes that read as an unknown box type whose size runs
    past the end of the file."""
    files = [dummy_video(tmp_path / "stand_in.mp4")]
    heads = {
        "empty.mp4": b"",
        "short.mp4": b"\0\0\0\x08fty",
        "riff.avi": b"RIFF" + struct.pack("<I", 4 + 12 + 56) + b"AVI LIST" + b"\0" * 64,
        "ebml.mkv": bytes.fromhex(
            "1a45dfa3a34286810142f7810142f2810442f381084282886d6174726f736b61"
        ),
        # a type no ISO base media file starts with, and a size past the end of the file
        "past_end.mp4": struct.pack(">I4s", 4096, b"abcd") + b"\0" * 16,
        # an MPEG program stream pack header: its first word reads as the size 442, its next
        # four bytes are no box type
        "program.mpg": bytes.fromhex("000001ba4400040004010189c3f8") + b"\xff" * 600,
    }
    for name, data in heads.items():
        (tmp_path / name).write_bytes(data)
        files.append(tmp_path / name)
    files += textured_frames(tmp_path / "png", 1, (64, 32), suffix=".png")
    jpeg = jpeg_with_metadata(tmp_path / "photo.mp4", gpano_projection="cylindrical")
    files.append(jpeg)
    assert [mp4_projection_evidence(f) for f in files] == [ABSENT] * len(files)


#: Boxes an ISO base media file may start with other than ``ftyp`` (D17: a file is ISO base
#: media when it starts with a box header, whatever the box).
FIRST_BOXES = {
    "uuid": mp4_box(b"uuid", bytes(range(16)) + b"another vendor's box"),
    "styp": mp4_box(b"styp", b"msdh\0\0\0\0msdhmsix"),
    "junk": mp4_box(b"junk", b"\0" * 8),
    "free_64bit": mp4_box(b"free", b"\0" * 8, large=True),
}


@pytest.mark.parametrize("first", sorted(FIRST_BOXES))
def test_an_mp4_that_starts_with_another_box_than_ftyp_is_read(tmp_path, first):
    """D17: a file whose first box is not ``ftyp`` (a ``uuid``, ``styp``, ``junk`` or 64-bit
    ``free`` box) is ISO base media all the same and is read through ``moov``: RMKN Image Type
    2 and a spherical XML with ``Stitched=false`` are refused there, Image Type 1 is read, and
    a cut ``moov`` behind such a box is refused (never ``"absent"``)."""

    def clip(name: str, **boxes) -> Path:
        path = mp4_with_boxes(tmp_path / f"{name}.mp4", **boxes)
        path.write_bytes(FIRST_BOXES[first] + path.read_bytes())
        return path

    with pytest.raises(ContractError) as e:
        mp4_projection_evidence(clip("fisheye", rmkn_image_type=2))
    assert "the RICOH Image Type in moov/udta/RMKN is 2 (DualFisheye)" in _folded(e.value)
    with pytest.raises(ContractError) as e:
        mp4_projection_evidence(
            clip("unstitched", spherical_xml=spherical_v1_xml(stitched="false"))
        )
    assert "says Spherical 'true'; Stitched 'false'" in _folded(e.value)
    assert mp4_projection_evidence(clip("equirect", rmkn_image_type=1)) == RICOH
    assert mp4_projection_evidence(clip("uuid", spherical_xml=spherical_v1_xml())) == SPHERICAL
    assert mp4_projection_evidence(clip("neither")) == ABSENT
    with pytest.raises(ContractError) as e:
        mp4_projection_evidence(clip("cut", rmkn_image_type=1, truncate_at=-20))
    assert "boxes cannot be walked through moov" in _folded(e.value)


# ---------------------------------------------------------------- JPEG and folders (unit)


@pytest.mark.parametrize("form", ["attribute", "element"])
def test_a_jpeg_whose_gpano_says_equirectangular_is_gpano(tmp_path, form):
    jpeg = jpeg_with_metadata(
        tmp_path / "a.jpg", gpano_projection="equirectangular", gpano_form=form
    )
    assert jpeg_projection_evidence(jpeg) == GPANO
    both = jpeg_with_metadata(
        tmp_path / "b.jpg", gpano_projection="equirectangular", ricoh_image_type=1
    )
    assert jpeg_projection_evidence(both) == GPANO


def test_a_jpeg_whose_makernote_alone_says_image_type_1_is_ricoh(tmp_path):
    """A photo without GPano whose MakerNote's Image Type is 1: the maker's word, labelled as
    such (never as GPano)."""
    jpeg = jpeg_with_metadata(tmp_path / "a.jpg", ricoh_image_type=1)
    assert jpeg_projection_evidence(jpeg) == RICOH


@pytest.mark.parametrize(
    ("metadata", "fragment"),
    [
        (
            {"gpano_projection": "cylindrical"},
            "GPano ProjectionType 'cylindrical' is not equirectangular",
        ),
        (
            {"gpano_projection": "cylindrical", "gpano_form": "element"},
            "GPano ProjectionType 'cylindrical'",
        ),
        ({"gpano_projection": "", "gpano_form": "element"}, "GPano ProjectionType '' is not"),
        ({"ricoh_image_type": 2}, "the RICOH Image Type in the Exif MakerNote is 2 (DualFisheye)"),
        (
            {"ricoh_image_type": 4, "gpano_projection": "equirectangular"},
            "Exif MakerNote is 4 (SingleFisheye)",
        ),
    ],
    ids=["cylindrical", "cylindrical_element", "empty", "image_type_2", "image_type_4_with_gpano"],
)
def test_a_jpeg_with_contrary_evidence_is_refused(tmp_path, metadata, fragment):
    """§5.5, §7: GPano ``ProjectionType`` not equirectangular, or a MakerNote Image Type other
    than 1 (even beside an equirectangular GPano) → 2."""
    jpeg = jpeg_with_metadata(tmp_path / "a.jpg", **metadata)
    with pytest.raises(ContractError) as e:
        jpeg_projection_evidence(jpeg)
    assert fragment in _folded(e.value)


@pytest.mark.parametrize(
    ("metadata", "fragment"),
    [
        (
            {"gpano_raw": b'<x:xmpmeta GPano:ProjectionType="equirectangular"/>'},
            "the XMP packet (APP1) that would hold GPano is there but cannot be read",
        ),
        (
            {"exif_raw": b"MM\0*\0\0\0\x08\x00"},
            "the Exif APP1 segment (and any RICOH MakerNote) is there but cannot be read",
        ),
        ({"exif_raw": ricoh_tiff(None)}, "has no tag 0x0001 (Image Type)"),
        ({"gpano_raw": UNKNOWN_ENCODING_XML}, f"{XMP_UNREADABLE} (unknown encoding: x-unknown)"),
        ({"gpano_raw": UTF32_XML}, XMP_UNREADABLE),
        (
            {"exif_raw": ricoh_tiff_listing_image_type_twice(2, 1, byte_order=">")},
            "the RICOH THETA IFD lists tag 0x0001 twice",
        ),
    ],
    ids=[
        "xmp",
        "exif",
        "theta_ifd_without_image_type",
        "xmp_unknown_encoding",
        "xmp_utf32_declared",
        "image_type_twice",
    ],
)
def test_a_jpeg_whose_metadata_cannot_be_read_is_refused(tmp_path, metadata, fragment):
    """D17: an XMP packet or an Exif structure that is there and cannot be read → 2 (a
    ``ContractError``, whatever the XML parser raises)."""
    jpeg = jpeg_with_metadata(tmp_path / "a.jpg", **metadata)
    with pytest.raises(ContractError) as e:
        jpeg_projection_evidence(jpeg)
    assert fragment in _folded(e.value)


def test_a_jpeg_whose_segments_run_past_its_end_is_refused(tmp_path):
    data = jpeg_with_metadata(tmp_path / "a.jpg", gpano_projection="equirectangular").read_bytes()
    cut = tmp_path / "cut.jpg"
    cut.write_bytes(data[:40])
    with pytest.raises(ContractError) as e:
        jpeg_projection_evidence(cut)
    assert "the JPEG's segments up to its image data is there but cannot be read" in _folded(
        e.value
    )


def test_photos_without_theta_metadata_are_absent(tmp_path):
    """No GPano and no RICOH THETA IFD → ``"absent"``: a plain JPEG, a MakerNote of another
    maker, a RICOH MakerNote without tag 0x4001, a PNG."""
    files = [
        jpeg_with_metadata(tmp_path / "plain.jpg"),
        jpeg_with_metadata(
            tmp_path / "other.jpg", exif_raw=ricoh_tiff(1, makernote_header=b"OLYMP\0\1\0")
        ),
        jpeg_with_metadata(tmp_path / "gr.jpg", exif_raw=ricoh_tiff(1, theta_ifd=False)),
        *textured_frames(tmp_path / "png", 1, (64, 32)),
    ]
    assert [jpeg_projection_evidence(f) for f in files] == [ABSENT] * 4


def test_a_folder_is_positive_only_when_every_image_says_so(tmp_path):
    """§5.5 "사진 폴더": every image GPano equirectangular → ``"gpano_equirectangular"``; every
    image Image Type 1 (not every one GPano) → ``"ricoh_image_type_equirectangular"``; every
    image positive, some by GPano and some by the Image Type alone → the photo folder's label
    ``"gpano_equirectangular"`` (evidence on every image is not ``"absent"``); one image with
    neither → ``"absent"``."""
    g = [
        jpeg_with_metadata(tmp_path / f"g{i}.jpg", gpano_projection="equirectangular")
        for i in range(2)
    ]
    r = [jpeg_with_metadata(tmp_path / f"r{i}.jpg", ricoh_image_type=1) for i in range(2)]
    both = jpeg_with_metadata(
        tmp_path / "both.jpg", gpano_projection="equirectangular", ricoh_image_type=1
    )
    plain = jpeg_with_metadata(tmp_path / "plain.jpg")
    (png,) = textured_frames(tmp_path / "png", 1, (64, 32))
    assert folder_projection_evidence(g) == GPANO
    assert folder_projection_evidence([*g, both]) == GPANO
    assert folder_projection_evidence(r) == RICOH
    assert folder_projection_evidence([*r, both]) == RICOH
    assert folder_projection_evidence([g[0], r[0]]) == GPANO
    assert folder_projection_evidence([*r, g[0]]) == GPANO
    assert folder_projection_evidence([*g, *r, both]) == GPANO
    assert folder_projection_evidence([g[0], r[0], plain]) == ABSENT
    assert folder_projection_evidence([*g, plain]) == ABSENT
    assert folder_projection_evidence([*g, png]) == ABSENT
    assert folder_projection_evidence([]) == ABSENT


@pytest.mark.parametrize(
    "bad",
    [{"gpano_projection": "cylindrical"}, {"ricoh_image_type": 2}, {"gpano_raw": b"<unclosed"}],
    ids=["cylindrical", "image_type_2", "unparseable_xmp"],
)
def test_one_contrary_or_unreadable_photo_refuses_its_folder(tmp_path, bad):
    good = [
        jpeg_with_metadata(tmp_path / f"g{i}.jpg", gpano_projection="equirectangular")
        for i in range(2)
    ]
    with pytest.raises(ContractError):
        folder_projection_evidence([*good, jpeg_with_metadata(tmp_path / "bad.jpg", **bad)])


# ---------------------------------------------------------------- 2:1 (unit)


def test_check_two_to_one(tmp_path):
    """§5.5: every frame width == 2 × height; the first one that is not is named; a file that
    is not an image is refused, not skipped."""
    ok = textured_frames(tmp_path / "ok", 2, (256, 128), equirect=True)
    check_two_to_one(ok)
    check_two_to_one([])
    for size in [(128, 128), (258, 128), (256, 129)]:
        (bad,) = textured_frames(tmp_path / f"bad_{size[0]}x{size[1]}", 1, size)
        with pytest.raises(ContractError) as e:
            check_two_to_one([*ok, bad])
        msg = _folded(e.value)
        assert f"{bad}: a {size[0]}x{size[1]} frame is not 2:1" in msg
    junk = tmp_path / "junk.png"
    junk.write_bytes(b"not an image")
    with pytest.raises(ContractError, match="cannot read the size of this frame"):
        check_two_to_one([junk])


# ---------------------------------------------------------------- the run: refusals


def test_vt25_camera_theta_on_another_kind_is_refused(tmp_path):
    """V-T25: kind video + ``--camera theta`` → 2, nothing written."""
    clip = mp4_with_boxes(tmp_path / "clip.mp4", rmkn_image_type=1)
    wd = tmp_path / "workdir"
    res = _cli(clip, wd, "--kind", "video", "--camera", "theta", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert "--camera theta is only for --kind video360, not video" in _plain(res.output)
    with pytest.raises(ContractError, match="--camera theta is only for --kind video360"):
        visual_run(clip, wd, kind="video", camera="theta")
    assert not wd.exists()


def test_vt25_a_video_whose_frames_are_not_2_to_1_leaves_no_frame_set(tmp_path):
    """V-T25 "1:1 입력 → 2": a video file's frames are known once extracted, so the check runs
    in ``frameset.partial/`` and the stage is not renamed; the ``.partial`` is removed."""
    frames = tmp_path / "frames"
    textured_frames(frames, 1, (128, 128))
    clip = dummy_video(tmp_path / "clip.mp4")
    wd = tmp_path / "workdir"
    spy = ExtractorSpy(frames)
    with pytest.raises(ContractError) as e:
        _run(clip, wd, extractor=spy, stop_after="frameset")
    msg = _folded(e.value)
    assert "a 128x128 frame is not 2:1" in msg and msg.endswith("; no frame set was written")
    assert sorted(p.name for p in wd.iterdir()) == [LOCK_FILE]
    assert len(spy.calls) == 1


def test_vt25_a_folder_whose_images_are_not_2_to_1_is_refused_before_anything_is_written(
    tmp_path, monkeypatch
):
    """V-T25 "1:1 입력 → 2" for a panorama folder: its images are read where they are, so the
    refusal comes before WORKDIR exists, also through the command (no tool runs)."""
    folder = tmp_path / "panoramas"
    _panoramas(folder, 1, gpano_projection="equirectangular")
    (square,) = textured_frames(tmp_path / "square", 1, (128, 128), seed=5)
    shutil.move(str(square), str(folder / "v_000002.png"))
    wd = tmp_path / "workdir"
    with pytest.raises(ContractError) as e:
        _run(folder, wd, stop_after="frameset")
    msg = _folded(e.value)
    assert "a 128x128 frame is not 2:1" in msg and msg.endswith(NOTHING)
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    res = _cli(folder, wd, "--kind", "video360", "--camera", "theta", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert "a 128x128 frame is not 2:1" in text and NOTHING in text
    assert NOT_METRIC_BANNER not in text and not wd.exists()


@pytest.mark.parametrize(
    ("boxes", "fragment"),
    [
        ({"rmkn_image_type": 2}, "the RICOH Image Type in moov/udta/RMKN is 2 (DualFisheye)"),
        (
            {"spherical_xml": spherical_v1_xml(stitched="false")},
            "says Spherical 'true'; Stitched 'false'",
        ),
        ({"rmkn_raw": b"not a TIFF structure"}, "moov/udta/RMKN is there but cannot be read"),
        ({"rmkn_image_type": 1, "truncate_at": -20}, "boxes cannot be walked through moov"),
        ({"spherical_xml": UNKNOWN_ENCODING_XML}, SPHERICAL_UNREADABLE),
    ],
    ids=["image_type_2", "not_stitched", "unreadable_rmkn", "truncated_moov", "unknown_encoding"],
)
@pytest.mark.parametrize("last", ["frameset", "train"])
def test_vt25_contrary_or_unreadable_evidence_refuses_the_run_before_anything_is_written(
    tmp_path, monkeypatch, boxes, fragment, last
):
    """§5.5, §7, D17, D24: the evidence of the SOURCE file is read first. Its refusal comes
    before WORKDIR exists, before the extraction (the spy is never called; the command finds no
    ffmpeg on its PATH and does not need one) and before the CUDA probe of a run that would
    train."""
    frames = tmp_path / "frames"
    textured_frames(frames, 1, (256, 128), equirect=True)
    clip = mp4_with_boxes(tmp_path / "clip.mp4", **boxes)
    wd = tmp_path / "workdir"
    spy = ExtractorSpy(frames)
    with pytest.raises(ContractError) as e:
        _run(clip, wd, extractor=spy, stop_after=last, trainer_executor=None)
    msg = _folded(e.value)
    assert fragment in msg and msg.endswith(NOTHING)
    assert not wd.exists() and spy.calls == []
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    args = ["--stop-after", "frameset"] if last == "frameset" else ["--profile", "preview"]
    res = _cli(clip, wd, "--kind", "video360", "--camera", "theta", *args)
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert fragment in text and NOTHING in text
    assert "CUDA" not in text and "required" not in text and NOT_METRIC_BANNER not in text
    assert not wd.exists()


@pytest.mark.parametrize(
    ("bad", "fragment"),
    [
        ({"gpano_projection": "cylindrical"}, "GPano ProjectionType 'cylindrical'"),
        ({"ricoh_image_type": 2}, "the RICOH Image Type in the Exif MakerNote is 2"),
        ({"gpano_raw": b"<x:xmpmeta"}, XMP_UNREADABLE),
        ({"gpano_raw": UNKNOWN_ENCODING_XML}, XMP_UNREADABLE),
    ],
    ids=["gpano_cylindrical", "makernote_image_type_2", "unparseable_xmp", "unknown_encoding"],
)
def test_vt25_a_contrary_panorama_folder_is_refused_before_anything_is_written(
    tmp_path, monkeypatch, bad, fragment
):
    """§5.5, D17: one contrary or unreadable panorama refuses the folder before WORKDIR exists,
    in the library and through the command (exit 2, never a traceback's 1)."""
    folder = tmp_path / "panoramas"
    _panoramas(folder, 1, gpano_projection="equirectangular")
    jpeg_with_metadata(folder / "v_000009.jpg", seed=9, **bad)
    wd = tmp_path / "workdir"
    with pytest.raises(ContractError) as e:
        _run(folder, wd, stop_after="frameset")
    msg = _folded(e.value)
    assert str(folder / "v_000009.jpg") in msg and fragment in msg and msg.endswith(NOTHING)
    assert not wd.exists()
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    res = _cli(folder, wd, "--kind", "video360", "--camera", "theta", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert fragment in text and NOTHING in text and NOT_METRIC_BANNER not in text
    assert not wd.exists()


@pytest.mark.parametrize("first", ["uuid", "styp"])
def test_vt25_an_mp4_that_starts_with_another_box_is_refused_by_the_command(
    tmp_path, monkeypatch, first
):
    """D17 through the command: an MP4 whose first box is ``uuid`` or ``styp`` and whose
    ``moov/udta/RMKN`` says Image Type 2 → exit 2 before WORKDIR exists (no ffmpeg is on the
    PATH, and none is needed)."""
    clip = mp4_with_boxes(tmp_path / "clip.mp4", rmkn_image_type=2)
    clip.write_bytes(FIRST_BOXES[first] + clip.read_bytes())
    wd = tmp_path / "workdir"
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    res = _cli(clip, wd, "--kind", "video360", "--camera", "theta", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert "the RICOH Image Type in moov/udta/RMKN is 2 (DualFisheye)" in text
    assert NOTHING in text and NOT_METRIC_BANNER not in text
    assert not wd.exists()


def test_a_complete_360_frame_set_whose_frames_are_not_2_to_1_is_refused_and_kept(tmp_path):
    """A frame set Phase 3 wrote from 1:1 frames with the THETA preset and the visual ring is
    complete for a ``--camera theta`` request by every §6 comparison; its frames are not 2:1,
    so it is refused, not skipped, and kept as it is (the extraction is not run again)."""
    frames = tmp_path / "frames"
    textured_frames(frames, 1, (128, 128))
    clip = dummy_video(tmp_path / "clip.mp4")
    wd = tmp_path / "workdir"
    wd.mkdir()
    build_frameset(
        wd / "frameset",
        kind="video360",
        video=clip,
        fps=DEFAULT_FPS,
        extractor=copy_extractor(frames),
        ring=VISUAL_RING.model_copy(deep=True),
        pano_convention=THETA_PRESET,
    )
    before = _listing(wd)
    spy = ExtractorSpy(frames)
    with pytest.raises(ContractError) as e:
        _run(clip, wd, extractor=spy, stop_after="sfm")
    msg = _folded(e.value)
    assert "a 128x128 frame is not 2:1" in msg
    assert msg.endswith(f"the frame set {wd / 'frameset'} is kept as it is")
    after = _listing(wd)
    assert after.pop(LOCK_FILE) == sha256_file(wd / LOCK_FILE)  # the run's empty lock
    assert after == before and spy.calls == []


# ---------------------------------------------------------------- G1 (a) video360


@pytest.mark.parametrize(
    ("boxes", "evidence"),
    [
        ({"rmkn_image_type": 1}, RICOH),
        ({"spherical_xml": spherical_v1_xml()}, SPHERICAL),
        ({}, ABSENT),
    ],
    ids=["rmkn", "uuid", "neither"],
)
def test_g1a_a_360_video_file_runs_end_to_end_and_records_its_evidence(tmp_path, boxes, evidence):
    """§9 (a) video360 (file): extraction, SfM and trainer substituted; ``method "copy"``,
    ``real_execution`` false, no real SfM or training. V-T25: the record has the §5.5
    convention, a source naming "theta preset" and "unverified", ``preset_status`` unverified and
    the evidence read from the file (``"absent"`` too: the run goes on, #23). A resume skips
    every stage and reads the evidence again."""
    frames = tmp_path / "frames"
    textured_frames(frames, 1, (256, 128), equirect=True)
    clip = mp4_with_boxes(tmp_path / "clip.mp4", **boxes)
    wd = tmp_path / "workdir"
    spy = ExtractorSpy(frames)
    res = _run(clip, wd, extractor=spy)
    assert res.stages == {"frameset": "written", "sfm": "written", "train": "written"}
    assert res.projection_evidence == evidence
    rec_fs, _ = load_frameset(wd / "frameset")
    assert (rec_fs.extraction.method, rec_fs.extraction.real_execution) == ("copy", False)
    assert rec_fs.pano_convention == THETA_PRESET
    rec_sfm, _ = load_sfm(wd / "sfm")
    assert rec_sfm.real_sfm_execution is False
    rec = res.record
    assert check_visual(res.visual_dir) == rec
    assert rec.execution.real_training_execution is False
    src = rec.source
    assert (src.kind, src.source_type, src.source_tree_sha256) == ("video360", "file", None)
    assert (src.extraction.method, src.extraction.real_execution) == ("copy", False)
    assert src.source_sha256 == sha256_file(clip)
    pano = src.pano_convention.model_dump()
    assert {k: pano[k] for k in PRESET_VALUES} == PRESET_VALUES
    assert "theta preset" in pano["source"] and "unverified" in pano["source"]
    assert (src.camera_preset, src.preset_status) == ("theta", "unverified")
    assert src.projection_evidence == evidence
    data = json.loads((res.visual_dir / VISUAL_FILE).read_text(encoding="utf-8"))
    assert data["source"]["projection_evidence"] == evidence
    assert data["source"]["preset_status"] == "unverified"

    again = _run(clip, wd, extractor=spy)
    assert again.stages == {"frameset": "skipped", "sfm": "skipped", "train": "skipped"}
    assert again.projection_evidence == evidence and again.visual_dir == res.visual_dir
    assert len(spy.calls) == 1


def test_g1a_a_360_panorama_folder_runs_end_to_end_and_an_edited_one_differs(tmp_path):
    """§9 (a) "360 파노라마 폴더": no extraction to substitute (``method "none"``, Phase 3's own
    ``real_execution``), the SOURCE tree digest, GPano evidence, the §5.5 convention, no real SfM
    or training. V-T27: a resume skips; once one panorama is edited, the folder differs by its
    tree digest and nothing is written or removed."""
    folder = tmp_path / "panoramas"
    _panoramas(folder, 2, gpano_projection="equirectangular")
    wd = tmp_path / "workdir"
    res = _run(folder, wd)
    assert res.stages == {"frameset": "written", "sfm": "written", "train": "written"}
    rec_fs, fs_root = load_frameset(wd / "frameset")
    assert rec_fs.extraction.method == "none" and rec_fs.source_sha256 is None
    assert len(rec_fs.images) == 16
    rec = res.record
    assert check_visual(res.visual_dir) == rec
    src = rec.source
    assert (src.kind, src.source_type) == ("video360", "directory")
    assert src.source_tree_sha256 == tree_digest(folder) == tree_digest(fs_root / "frames")
    assert src.extraction.method == "none"
    assert src.extraction.real_execution is rec_fs.extraction.real_execution
    assert src.projection_evidence == GPANO and res.projection_evidence == GPANO
    assert (src.camera_preset, src.preset_status) == ("theta", "unverified")
    pano = src.pano_convention.model_dump()
    assert {k: pano[k] for k in PRESET_VALUES} == PRESET_VALUES
    assert "theta preset" in pano["source"] and "unverified" in pano["source"]
    assert rec.sfm.real_sfm_execution is False
    assert rec.execution.real_training_execution is False

    again = _run(folder, wd)
    assert again.stages == {"frameset": "skipped", "sfm": "skipped", "train": "skipped"}

    edited = sorted(folder.iterdir())[1]
    edited.write_bytes(edited.read_bytes() + b"\0")  # still a 2:1 GPano JPEG; other bytes
    assert jpeg_projection_evidence(edited) == GPANO
    before = _listing(wd)
    with pytest.raises(ContractError) as e:
        _run(folder, wd)
    msg = _folded(e.value)
    assert DIFFERS in msg and "SOURCE tree digest: recorded" in msg
    assert _listing(wd) == before


# ---------------------------------------------------------------- the command's screen


def test_the_command_says_the_preset_is_unverified_and_what_evidence_source_carries(
    tmp_path, monkeypatch
):
    """§5.5 "unverified preset" 표시 and #23 (an ``"absent"`` input is said on the screen as in
    the record): a panorama folder and a video file run to the frame stage print the preset and
    the evidence first (ahead of any stage, final review), then their stage line, then the
    banner. An ``"absent"`` line says what was not
    found: in a folder, evidence on every image; in a video file, the spherical XML of a video
    ``trak`` and the RMKN Image Type. The lines pass the §5.2 guard."""
    bin_dir = isolated_path(monkeypatch, tmp_path / "bin")
    frames = tmp_path / "frames"
    textured_frames(frames, 1, (256, 128), equirect=True)
    install_fake_tool(bin_dir, "ffmpeg", fake_ffmpeg_script(frames))
    shown: list[str] = []
    for name, metadata, evidence in [
        ("gpano", {"gpano_projection": "equirectangular"}, GPANO),
        ("plain", {}, ABSENT),
        ("one_plain", None, ABSENT),
        ("clip", None, ABSENT),
    ]:
        wd = tmp_path / name / "workdir"
        if name == "clip":
            source = mp4_with_boxes(tmp_path / name / "clip.mp4")
            count = 8
        else:
            source = tmp_path / name / "panoramas"
            if metadata is None:  # one image with GPano, one with nothing
                add_jpeg_metadata(_panoramas(source, 2)[0], gpano_projection="equirectangular")
            else:
                _panoramas(source, 1, **metadata)
            count = 8 * len(list(source.iterdir()))
        res = _cli(
            source, wd, "--kind", "video360", "--camera", "theta", "--stop-after", "frameset"
        )
        assert res.exit_code == 0, res.output
        rec_fs, _ = load_frameset(wd / "frameset")
        lines = res.output.splitlines()
        assert lines == [
            describe_evidence(evidence, is_file=name == "clip"),
            f"frameset: written {wd / 'frameset'} (frame set {rec_fs.frameset_id}, {count} images)",
            NOT_METRIC_BANNER,
        ]
        shown.append(lines[0])
    assert shown[0] == (
        "camera preset theta (unverified preset), projection evidence: gpano_equirectangular"
    )
    folder_absent = (
        "camera preset theta (unverified preset), projection evidence: absent (not every image "
        "carries GPano equirectangular or RICOH Image Type 1, so a dual-fisheye input cannot be "
        "told from a stitched equirectangular one)"
    )
    assert shown[1] == shown[2] == folder_absent
    assert shown[3] == (
        "camera preset theta (unverified preset), projection evidence: absent (SOURCE has no "
        "spherical video XML in a video trak and no RICOH Image Type in moov/udta/RMKN, so a "
        "dual-fisheye input cannot be told from a stitched equirectangular one)"
    )
    assert visual_violations(shown) == []


def test_every_theta_message_passes_the_visual_wording_guard():
    """§5.2 and the Phase 8 words over every literal of the THETA module and the lines it
    makes."""
    strings = _non_docstring_literals(Path(theta_mod.__file__))
    assert strings and visual_violations(strings) == []
    lines = [
        describe_evidence(v, is_file=is_file)
        for v in (RICOH, SPHERICAL, GPANO, ABSENT)
        for is_file in (True, False)
    ]
    assert visual_violations(lines) == []


# ---------------------------------------------------------------- V-T69: the moved readers
#
# Phase 10 V1 follow-up 1 (COORD C7, the narrowed D12) moved the video file's reader, the TIFF
# reader and the shared refusal helpers into ``minegs.ingest.common.projection_evidence`` so that
# Phase 3 reads a ``--kind video360`` video file the same way; ``minegs.visual.theta`` keeps the
# photo readers and re-exports the moved names. Phase 9's texts must stay byte for byte. These
# are what b8814fe printed, copied from its output (``{p}`` is the file; ``{why}`` is the XML
# parser's own message, which depends on the Python version and is read from it here).

PHASE9_TEXTS_B8814FE = {
    "rmkn_2": (
        "{p}: the RICOH Image Type in moov/udta/RMKN is 2 (DualFisheye), not 1 (Equirectangular): "
        "--camera theta takes a stitched equirectangular input, and the maker's own metadata says "
        "this one is not (docs/PHASE9_CONTRACT.md §5.5)"
    ),
    "rmkn_7": (
        "{p}: the RICOH Image Type in moov/udta/RMKN is 7 (not a type the maker's README lists), "
        "not 1 (Equirectangular): --camera theta takes a stitched equirectangular input, and the "
        "maker's own metadata says this one is not (docs/PHASE9_CONTRACT.md §5.5)"
    ),
    "rmkn_no_type": (
        "{p}: moov/udta/RMKN is there but cannot be read (the RICOH THETA IFD has no tag 0x0001 "
        "(Image Type)). It may be the evidence that this is not a stitched equirectangular input, "
        "so the input is refused (docs/PHASE9_CONTRACT.md §5.5)"
    ),
    "rmkn_junk": (
        "{p}: moov/udta/RMKN is there but cannot be read (no TIFF header (it starts b'junk')). It "
        "may be the evidence that this is not a stitched equirectangular input, so the input is "
        "refused (docs/PHASE9_CONTRACT.md §5.5)"
    ),
    "xml_unstitched": (
        "{p}: the spherical video XML (Spherical Video RFC v1 uuid box) says Spherical 'true'; "
        "Stitched 'false'; ProjectionType 'equirectangular': not a stitched equirectangular "
        "video, which is what --camera theta takes (docs/PHASE9_CONTRACT.md §5.5)"
    ),
    "xml_unparsable": (
        "{p}: the spherical video XML (Spherical Video RFC v1 uuid box) is there but cannot be "
        "read ({why}). It may be the evidence that this is not a stitched equirectangular input, "
        "so the input is refused (docs/PHASE9_CONTRACT.md §5.5)"
    ),
    "cut_moov": (
        "{p}: an MP4 (ISO base media) file whose boxes cannot be walked through moov (box b'moov' "
        "at offset 104 has size 671, past the end of the file (offset 755)), so the absence of a "
        "spherical video XML or a RICOH Image Type that says it is not equirectangular cannot be "
        "shown (docs/PHASE9_CONTRACT.md §5.5)"
    ),
    "oserror": "{p}: cannot read SOURCE ([Errno 21] Is a directory: '{p}')",
    "jpeg_makernote_2": (
        "{p}: the RICOH Image Type in the Exif MakerNote is 2 (DualFisheye), not 1 "
        "(Equirectangular): --camera theta takes a stitched equirectangular input, and the "
        "maker's own metadata says this one is not (docs/PHASE9_CONTRACT.md §5.5)"
    ),
    "jpeg_gpano_cubemap": (
        "{p}: GPano ProjectionType 'cubemap' is not equirectangular; --camera theta takes "
        "stitched equirectangular panoramas (docs/PHASE9_CONTRACT.md §5.5)"
    ),
    "jpeg_bad_segments": (
        "{p}: the JPEG's segments up to its image data is there but cannot be read (the file ends "
        "inside the length of segment 0xFFE1). It may be the evidence that this is not a stitched "
        "equirectangular input, so the input is refused (docs/PHASE9_CONTRACT.md §5.5)"
    ),
    "jpeg_bad_xmp": (
        "{p}: the XMP packet (APP1) that would hold GPano is there but cannot be read ({why}). It "
        "may be the evidence that this is not a stitched equirectangular input, so the input is "
        "refused (docs/PHASE9_CONTRACT.md §5.5)"
    ),
}


def _parse_error(xml: bytes) -> str:
    import xml.etree.ElementTree as ET

    try:
        ET.fromstring(xml)
    except ET.ParseError as e:
        return str(e)
    raise AssertionError(f"{xml!r} parses")


def test_vt69_the_moved_evidence_readers_keep_phase_9_s_words_and_pass_the_visual_guards(
    tmp_path,
):
    """Every Phase 9 refusal that runs through the moved code — the RICOH Image Type of an RMKN
    (documented and undocumented), an RMKN that cannot be read, a spherical XML that is not
    stitched or cannot be parsed, a box walk that fails, a SOURCE that cannot be opened, and the
    photo readers that stayed in ``theta`` but use the shared helpers (MakerNote, GPano, JPEG
    segments, XMP) — is byte for byte what b8814fe said. ``theta`` re-exports the moved names as
    the same objects. The new module's message literals pass §5.2 and the Phase 8 words, its
    whole text has no ranking word, and it imports neither ``minegs.visual`` nor
    ``minegs.ingest.video`` (Phase 3 reads it without the visual path). Rules that must make
    this fail: other default words (``PHASE9_WORDING``); a Phase 8 word or a ranking word in the
    moved text; an import of the visual package there."""
    from minegs.ingest.common import projection_evidence as pe

    from test_visual_wording import RANKING

    bad_xml = b"<rdf:SphericalVideo"
    bad_xmp = b"<x:xmpmeta"
    mp4 = {
        "rmkn_2": {"rmkn_image_type": 2},
        "rmkn_7": {"rmkn_image_type": 7},
        "rmkn_no_type": {"rmkn_raw": ricoh_tiff(None)},
        "rmkn_junk": {"rmkn_raw": b"junk"},
        "xml_unstitched": {"spherical_xml": spherical_v1_xml(stitched="false")},
        "xml_unparsable": {"spherical_xml": bad_xml},
        "cut_moov": {"rmkn_image_type": 1, "truncate_at": -20},
    }
    calls = {
        name: (mp4_projection_evidence, mp4_with_boxes(tmp_path / f"{name}.mp4", **boxes))
        for name, boxes in mp4.items()
    }
    folder = tmp_path / "a_directory.mp4"
    folder.mkdir()
    calls["oserror"] = (mp4_projection_evidence, folder)
    jpegs = {
        "jpeg_makernote_2": {"ricoh_image_type": 2},
        "jpeg_gpano_cubemap": {"gpano_projection": "cubemap"},
        "jpeg_bad_xmp": {"gpano_raw": bad_xmp},
    }
    for name, meta in jpegs.items():
        calls[name] = (
            jpeg_projection_evidence,
            jpeg_with_metadata(tmp_path / f"{name}.jpg", **meta),
        )
    cut = tmp_path / "jpeg_bad_segments.jpg"
    cut.write_bytes(b"\xff\xd8\xff\xe1\x00")
    calls["jpeg_bad_segments"] = (jpeg_projection_evidence, cut)
    assert set(calls) == set(PHASE9_TEXTS_B8814FE)
    why = {"xml_unparsable": _parse_error(bad_xml), "jpeg_bad_xmp": _parse_error(bad_xmp)}

    for name, (read, path) in calls.items():
        with pytest.raises(ContractError) as e:
            read(path)
        expected = PHASE9_TEXTS_B8814FE[name].replace("{p}", str(path))
        assert str(e.value) == expected.replace("{why}", why.get(name, "")), name
        # The folder reader goes through the same photo reader.
        if read is jpeg_projection_evidence:
            with pytest.raises(ContractError) as f:
                folder_projection_evidence([path])
            assert str(f.value) == str(e.value)

    for name in (
        "EVIDENCE_ABSENT",
        "RICOH_EQUIRECTANGULAR",
        "RICOH_IMAGE_TYPES",
        "RICOH_IMAGE_TYPE_EQUIRECTANGULAR",
        "SPHERICAL_V1_EQUIRECTANGULAR",
        "SPHERICAL_V1_UUID",
        "mp4_projection_evidence",
        "ricoh_image_type",
    ):
        assert name in theta_mod.__all__ and getattr(theta_mod, name) is getattr(pe, name), name
    assert (
        pe.EvidenceWording(takes="--camera theta", ref="docs/PHASE9_CONTRACT.md §5.5")
        == pe.PHASE9_WORDING
    )

    path = Path(pe.__file__)
    strings = _non_docstring_literals(path)
    assert strings and visual_violations(strings) == []
    text = path.read_text(encoding="utf-8")
    assert RANKING.findall(text) == []
    imported: set[str] = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert imported and not [
        m for m in imported if m.startswith(("minegs.visual", "minegs.ingest.video"))
    ]
