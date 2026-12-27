"""The focal length SfM found beside the 35 mm equivalent one the source states
(docs/PHASE10_CONTRACT.md §13.6 "초점 진단" and P10-38 ②; Phase 3 T64, T65).

The MOV and the EXIF blocks are built here and are no evidence that a real phone writes them this
way (AC-16). No COLMAP runs: the cameras are lines of ``cameras.txt`` the test wrote.
"""

from __future__ import annotations

import json
import struct
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace

import pytest
from minegs.cli.main import app
from minegs.ingest.common.equirect import RingCropSpec
from minegs.ingest.common.focal35 import exif_focal_35mm, quicktime_focal_35mm
from minegs.ingest.video.build import build_frameset, copy_extractor
from minegs.ingest.video.models import (
    FRAMESET_FILE,
    FrameSetRecord,
    check_frameset,
    load_frameset,
)
from minegs.ingest.video.sfm import run as sfm_run
from minegs.ingest.video.sfm.models import SFM_FILE, FocalDiagnostic, load_sfm
from minegs.ingest.video.sfm.run import run_sfm
from PIL import Image
from typer.testing import CliRunner

import phase10_scene as ps
from visual_fakes import StandInSfm, mp4_box, textured_frames

KEY = "com.apple.quicktime.camera.focal_length.35mm_equivalent"
W, H = 64, 48
#: The 35 mm frame's diagonal as the contract's formula has it: f35·√(W²+H²)/43.27.
DIAGONAL_35MM = 43.27


# ---------------------------------------------------------------- the files


def meta_box(
    raw: bytes = b"26",
    kind: int = 1,
    *,
    key: str = KEY,
    iso: bool = False,
    handler: bytes = b"mdta",
    keys: bytes | None = None,
) -> bytes:
    """A ``meta`` box of two keys, the maker's name and *key*, whose value is *raw* of the
    well-known type *kind*. ``iso`` puts ISO's version field in front; ``keys`` is another payload
    for the ``keys`` box."""
    if keys is None:
        names = ("com.apple.quicktime.make", key)
        keys = struct.pack(">II", 0, 2) + b"".join(mp4_box(b"mdta", k.encode()) for k in names)
    values = ((1, 1, b"minegs test"), (2, kind, raw))
    ilst = b"".join(
        mp4_box(struct.pack(">I", index), mp4_box(b"data", struct.pack(">II", of, 0) + value))
        for index, of, value in values
    )
    hdlr = mp4_box(b"hdlr", b"\0" * 8 + handler + b"\0" * 13)
    body = hdlr + mp4_box(b"keys", keys) + mp4_box(b"ilst", ilst)
    return mp4_box(b"meta", (b"\0" * 4 if iso else b"") + body)


def mov(path: Path, *in_moov: bytes) -> Path:
    path.write_bytes(
        mp4_box(b"ftyp", b"qt  \0\0\0\0qt  ")
        + mp4_box(b"mdat", b"\0" * 64)
        + mp4_box(b"moov", mp4_box(b"mvhd", b"\0" * 100) + b"".join(in_moov))
    )
    return path


def exif_35mm(value: object) -> bytes:
    """An EXIF block with FocalLengthIn35mmFilm *value*; no block at all for None."""
    if value is None:
        return b""
    exif = Image.Exif()
    exif.get_ifd(0x8769)[0xA405] = value
    return exif.tobytes()


def photos(folder: Path, blocks: Sequence[bytes]) -> Path:
    """One JPEG per EXIF block, named as a phone names repeated shots: with a space."""
    frames = textured_frames(folder, len(blocks), (W, H))
    for k, (frame, block) in enumerate(zip(frames, blocks, strict=True)):
        with Image.open(frame) as im:
            im.save(folder / f"IMG_0001 ({k}).jpg", quality=95, exif=block)
        frame.unlink()
    return folder


def photo_set(folder: Path, kind: str = "image_set") -> Path:
    """The frame set of a photo folder; every photo is kept."""
    _, fs = build_frameset(
        folder.parent / f"{folder.name}_fs",
        kind=kind,
        image_dir=folder,
        blur_threshold=0.0,
        hamming_threshold=-1,
    )
    return fs


def video_set(root: Path, movie: Path) -> tuple[FrameSetRecord, Path]:
    textured_frames(root / "frames", 6, (W, H))
    return build_frameset(
        root / "fs",
        kind="video",
        video=movie,
        extractor=copy_extractor(root / "frames"),
        synthetic_fps=10.0,
    )


class Sfm(StandInSfm):
    """The stand-in's model with these ``cameras.txt`` lines, one per image folder."""

    def __init__(self, *cameras: str, **options) -> None:
        super().__init__(**options)
        self.cameras = cameras

    def __call__(self, images_dir, work_dir, opts):
        done = super().__call__(images_dir, work_dir, opts)
        text = "\n".join(self.cameras) + "\n"
        (work_dir / "sparse" / "0" / "cameras.txt").write_text(text, encoding="utf-8")
        return done


def diagnose(fs: Path, sfm) -> list[FocalDiagnostic]:
    """What the record on disk says, one entry per camera."""
    _, out = run_sfm(fs, fs.parent / f"{fs.name}_sfm", executor=sfm)
    rec, _ = load_sfm(out)
    assert [d.camera_id for d in rec.focal_diagnostics] == [c.camera_id for c in rec.cameras]
    for found, cam in zip(rec.focal_diagnostics, rec.cameras, strict=True):
        assert (found.model, found.width, found.height) == (cam.model, cam.width, cam.height)
        assert found.part is None  # only a combined frame set has parts, and P10-38 holds it
    return rec.focal_diagnostics


def compared(found: FocalDiagnostic) -> tuple:
    return (found.focal_35mm, found.focal_35mm_source, found.expected_focal_px, found.ratio)


# ---------------------------------------------------------------- T64: the four statuses


def test_t64_a_video_with_the_key_is_compared(tmp_path):
    """T64: the video's own value, as the frame set recorded it, against the estimated focal."""
    _, fs = video_set(tmp_path, mov(tmp_path / "clip.mov", meta_box(b"26")))
    (found,) = diagnose(fs, Sfm(f"1 SIMPLE_PINHOLE {W} {H} 57.5 32 24"))
    expected = 26 * (W**2 + H**2) ** 0.5 / DIAGONAL_35MM
    assert expected == pytest.approx(48.07, abs=0.01)
    assert (found.status, found.focal_px) == ("compared", 57.5)
    assert compared(found) == (
        26.0,
        "quicktime_mdta",
        pytest.approx(expected),
        pytest.approx(57.5 / expected),
    )


@pytest.mark.parametrize("kind", ["image_set", "video"])
@pytest.mark.parametrize(
    ("values", "status", "focal"),
    [
        ((26, 26, 26), "compared", 26.0),
        ((None, None, None), "no_35mm_value", None),
        ((0, 0, 0), "no_35mm_value", None),  # EXIF's own word for unknown
        ((26, 52, 26), "mixed_35mm", None),
        ((26, None, 26), "mixed_35mm", None),
    ],
    ids=["same", "none", "zero", "two_values", "one_missing"],
)
def test_t64_photos_are_compared_only_when_they_all_state_one_value(
    tmp_path, kind, values, status, focal
):
    """T64: a folder's photos are read from EXIF, under their whole names; a folder where they
    differ, or where some state nothing, is ``mixed_35mm`` and has no value of its own."""
    fs = photo_set(photos(tmp_path / "in", [exif_35mm(v) for v in values]), kind)
    assert load_frameset(fs)[0].camera_metadata is None
    (found,) = diagnose(fs, StandInSfm(camera_model="SIMPLE_RADIAL"))
    assert (found.status, found.focal_35mm) == (status, focal)
    assert found.focal_35mm_source == (None if status == "no_35mm_value" else "exif")
    if status == "compared":
        assert found.expected_focal_px == pytest.approx(26 * 80 / DIAGONAL_35MM)
        assert found.ratio == pytest.approx(found.focal_px / (26 * 80 / DIAGONAL_35MM))
    else:
        assert found.expected_focal_px is None and found.ratio is None


def test_t64_each_camera_has_its_own_photos(tmp_path):
    """Two folders are two cameras: their values are not mixed with each other, and a photo that
    did not register says nothing about its camera."""
    photos(tmp_path / "in" / "wide", [exif_35mm(13)] * 2)
    photos(tmp_path / "in" / "tele", [exif_35mm(77), exif_35mm(77), exif_35mm(None)])
    fs = photo_set(tmp_path / "in")
    found = diagnose(fs, StandInSfm(unregistered=["tele/IMG_0001 (2).jpg"]))
    assert [(d.status, d.focal_35mm) for d in found] == [("compared", 77.0), ("compared", 13.0)]


def test_t64_a_360_crop_has_the_k_minegs_gave_it(tmp_path):
    """T64: every crop camera is ``synthetic_crop_K``, also when the 360 video states a value."""
    textured_frames(tmp_path / "panos", 2, (64, 32), equirect=True)
    rec, fs = build_frameset(
        tmp_path / "fs",
        kind="video360",
        video=mov(tmp_path / "pano.mov", meta_box(b"26")),
        extractor=copy_extractor(tmp_path / "panos"),
        hamming_threshold=-1,
        ring=RingCropSpec(n_yaw=4, fov_deg=90.0, width=32, height=32),
        pano_convention=ps.synthetic_convention(),
    )
    assert rec.camera_metadata.focal_35mm == 26.0
    found = diagnose(fs, StandInSfm())
    assert len(found) == 4
    for d in found:
        assert (d.status, d.focal_px) == ("synthetic_crop_K", pytest.approx(16.0))
        assert compared(d) == (None, None, None, None)


@pytest.mark.parametrize(
    ("camera", "focal_px"),
    [
        (f"PINHOLE {W} {H} 40 90 32 24", 60.0),
        (f"OPENCV {W} {H} 40 90 32 24 0.01 0 0 0", 60.0),
        (f"SIMPLE_RADIAL {W} {H} 40 32 24 0.01", 40.0),
        (f"RADIAL {W} {H} 40 32 24 0.01 0", 40.0),
    ],
    ids=lambda v: v.split()[0] if isinstance(v, str) else "",
)
def test_t64_the_focal_length_of_each_camera_model(tmp_path, camera, focal_px):
    """Two focal lengths count as √(fx·fy); the second parameter of a one-focal model is cx."""
    fs = photo_set(photos(tmp_path / "in", [exif_35mm(26)] * 2))
    (found,) = diagnose(fs, Sfm(f"1 {camera}"))
    assert found.focal_px == pytest.approx(focal_px)
    assert found.ratio == pytest.approx(focal_px / (26 * 80 / DIAGONAL_35MM))


# ---------------------------------------------------------------- T64: it changes nothing else


@pytest.fixture
def real_run(monkeypatch):
    """``ingest video sfm`` over a backend that writes *sfm*'s model and says COLMAP ran."""

    def run(fs: Path, out: Path, sfm):
        monkeypatch.setattr(sfm_run, "get_sfm_backend", lambda *_: SimpleNamespace(run=sfm))
        monkeypatch.setattr(sfm_run, "make_id", lambda kind: f"{kind}_test")
        res = CliRunner().invoke(app, ["ingest", "video", "sfm", str(fs), str(out), "--overwrite"])
        assert res.exit_code == 0, (res.output, res.exception)
        (found,) = load_sfm(out)[0].focal_diagnostics
        return found, res.output

    return run


def test_t64_a_wild_ratio_changes_neither_the_exit_code_nor_the_output(tmp_path, real_run):
    """T64: the same command with a focal length as stated and with ten times and a tenth of it:
    exit 0 and the same output, to the byte."""
    fs = photo_set(photos(tmp_path / "in", [exif_35mm(26)] * 2))
    focal = 26 * 80 / DIAGONAL_35MM
    outputs = set()
    for factor in (1.0, 10.0, 0.1):
        camera = f"1 SIMPLE_PINHOLE {W} {H} {factor * focal!r} 32 24"
        found, output = real_run(fs, tmp_path / "sfm", Sfm(camera))
        assert (found.status, found.ratio) == ("compared", pytest.approx(factor))
        outputs.add(output)
    assert len(outputs) == 1


@pytest.mark.parametrize(
    "block",
    [b"Exif\0\0garbagegarbage", b"Exif\0\0II*\0\xff\xff\xff\x7f", exif_35mm((26, 27))],
    ids=["no_tiff", "ifd_past_the_end", "two_values"],
)
def test_t64_a_photo_with_a_damaged_exif_block_does_not_cost_the_reconstruction(
    tmp_path, real_run, block
):
    """Pillow raises SyntaxError, TypeError and others for these. The value is then not there; the
    run ends as it would have without the diagnostic."""
    fs = photo_set(photos(tmp_path / "in", [block] * 2))
    found, _ = real_run(fs, tmp_path / "sfm", StandInSfm())
    assert found.status == "no_35mm_value" and (tmp_path / "sfm" / SFM_FILE).is_file()


def test_t64_a_focal_length_below_zero_does_not_cost_the_reconstruction(tmp_path, real_run):
    """COLMAP's ``bundle_adjuster`` has no lower bound for a focal length. The product of two is
    then negative, and its root would end the run; the signs stay in ``cameras[].params``."""
    fs = photo_set(photos(tmp_path / "in", [exif_35mm(26)] * 2))
    found, _ = real_run(fs, tmp_path / "sfm", Sfm(f"1 PINHOLE {W} {H} 40 -90 32 24"))
    assert (found.status, found.focal_px) == ("compared", pytest.approx(60.0))
    (camera,) = load_sfm(tmp_path / "sfm")[0].cameras
    assert camera.params == [40.0, -90.0, 32.0, 24.0]


def test_t64_a_model_that_names_a_photo_twice_is_recorded_as_before(tmp_path, real_run):
    """``visual run`` refuses such a model when it uses it; the diagnostic adds no refusal here."""

    def twice(images_dir, work_dir, opts):
        done = StandInSfm()(images_dir, work_dir, opts)
        path = work_dir / "sparse" / "0" / "images.txt"
        text = path.read_text(encoding="utf-8")
        assert "IMG_0001 (1).jpg" in text
        path.write_text(text.replace("(1).jpg", "(0).jpg"), encoding="utf-8")
        return done

    fs = photo_set(photos(tmp_path / "in", [exif_35mm(26)] * 2))
    found, _ = real_run(fs, tmp_path / "sfm", twice)
    assert found.status == "no_35mm_value" and compared(found) == (None, None, None, None)


def test_t64_exif_in_a_png_and_in_what_is_no_photo(tmp_path):
    png = tmp_path / "a.png"
    Image.new("RGB", (8, 6)).save(png, exif=exif_35mm(26))
    assert exif_focal_35mm(png) == 26.0
    Image.new("RGB", (8, 6)).save(png)
    assert exif_focal_35mm(png) is None
    png.write_bytes(b"not an image")
    assert exif_focal_35mm(png) is None
    assert exif_focal_35mm(tmp_path / "absent.jpg") is None


# ---------------------------------------------------------------- T65: camera_metadata


@pytest.mark.parametrize("iso", [False, True], ids=["quicktime_meta", "iso_meta"])
@pytest.mark.parametrize(
    ("kind", "raw", "value"),
    [
        (1, b"26", 26.0),
        (1, b"26.5", 26.5),
        (21, struct.pack(">i", 26), 26.0),
        (21, struct.pack(">h", 26), 26.0),
        (22, struct.pack(">B", 200), 200.0),
        (65, struct.pack(">b", 26), 26.0),
        (66, struct.pack(">h", 26), 26.0),
        (67, struct.pack(">i", 26), 26.0),
        (74, struct.pack(">q", 26), 26.0),
        (75, struct.pack(">B", 200), 200.0),
        (76, struct.pack(">H", 26), 26.0),
        (77, struct.pack(">I", 26), 26.0),
        (78, struct.pack(">Q", 26), 26.0),
        (23, struct.pack(">f", 26.5), 26.5),
        (24, struct.pack(">d", 26.5), 26.5),
    ],
)
def test_t65_the_value_is_read_in_every_number_type(tmp_path, kind, raw, value, iso):
    movie = mov(tmp_path / "clip.mov", meta_box(raw, kind, iso=iso))
    assert quicktime_focal_35mm(movie) == value


NO_VALUE = {
    "no_meta": [],
    "another_key": [meta_box(key=KEY + "x")],
    "another_handler": [meta_box(handler=b"mdir")],
    "in_a_track": [mp4_box(b"trak", meta_box())],
    "in_udta": [mp4_box(b"udta", meta_box())],
    "zero": [meta_box(b"0")],
    "negative": [meta_box(struct.pack(">i", -26), 21)],
    "nan": [meta_box(struct.pack(">f", float("nan")), 23)],
    "infinite": [meta_box(b"1e999")],
    "not_a_number": [meta_box(b"wide")],
    "not_utf8": [meta_box(b"\xff\xfe2")],
    "utf16": [meta_box("26".encode("utf-16-be"), 2)],
    "short_float": [meta_box(b"\0\0", 23)],
    "empty_keys": [meta_box(keys=b"")],
    "key_past_the_end": [
        meta_box(
            keys=struct.pack(">II", 0, 2)
            + mp4_box(b"mdta", b"minegs.test")
            + struct.pack(">I4s", 999, b"mdta")
            + KEY.encode()
        ),
    ],
}


@pytest.mark.parametrize("boxes", NO_VALUE.values(), ids=NO_VALUE)
def test_t65_what_is_missing_or_no_focal_length_is_null(tmp_path, boxes):
    assert quicktime_focal_35mm(mov(tmp_path / "clip.mov", *boxes)) is None


def test_t65_a_file_that_cannot_be_walked_is_null(tmp_path):
    whole = mov(tmp_path / "clip.mov", meta_box()).read_bytes()
    assert quicktime_focal_35mm(tmp_path / "clip.mov") == 26.0
    for name, data in {
        "cut": whole[:-1],
        "avi": b"RIFF" + whole,
        "empty": b"",
        "no_moov": mp4_box(b"ftyp", b"qt  "),
    }.items():
        (tmp_path / name).write_bytes(data)
        assert quicktime_focal_35mm(tmp_path / name) is None, name
    assert quicktime_focal_35mm(tmp_path / "absent.mov") is None
    assert quicktime_focal_35mm(tmp_path) is None


def test_t65_a_key_of_size_zero_does_not_hang_the_reader(tmp_path):
    """2^32 - 1 keys, the first of size 0: a reader that steps by the size alone never moves. It
    runs in a child process, which can be stopped."""
    keys = struct.pack(">II", 0, 2**32 - 1) + struct.pack(">I4s", 0, b"mdta")
    movie = mov(tmp_path / "clip.mov", meta_box(keys=keys))
    code = "import sys; from minegs.ingest.common.focal35 import quicktime_focal_35mm as read; "
    done = subprocess.run(
        [sys.executable, "-c", code + "print(read(sys.argv[1]))", str(movie)],
        capture_output=True,
        encoding="utf-8",
        timeout=60,
    )
    assert (done.returncode, done.stdout.strip()) == (0, "None"), done.stderr


def test_t65_the_frame_set_of_a_video_records_the_value_and_its_key(tmp_path):
    """T65: FrameSetRecord carries value, source and key, on disk too; a video without the key and
    a photo folder have null."""
    rec, fs = video_set(tmp_path, mov(tmp_path / "clip.mov", meta_box(b"26")))
    on_disk = json.loads((fs / FRAMESET_FILE).read_text(encoding="utf-8"))
    assert on_disk["schema_version"] == FrameSetRecord.SCHEMA_VERSION
    assert on_disk["camera_metadata"] == {
        "focal_35mm": 26.0,
        "source": "quicktime_mdta",
        "key": KEY,
    }
    assert load_frameset(fs)[0] == rec

    (tmp_path / "plain").mkdir()
    rec, fs = video_set(tmp_path / "plain", mov(tmp_path / "plain.mov"))
    on_disk = json.loads((fs / FRAMESET_FILE).read_text(encoding="utf-8"))
    assert rec.camera_metadata is None and on_disk["camera_metadata"] is None
    (found,) = diagnose(fs, StandInSfm())
    assert found.status == "no_35mm_value" and compared(found) == (None, None, None, None)


def test_t65_a_1_1_video_set_loads_and_has_no_value(tmp_path):
    """A set built before 1.2 loads and passes ``check_frameset``. Its video was never asked, and
    SfM cannot ask it any more: the diagnostic is ``no_35mm_value``."""
    rec, fs = video_set(tmp_path, mov(tmp_path / "clip.mov", meta_box(b"26")))
    path = fs / FRAMESET_FILE
    old = json.loads(path.read_text(encoding="utf-8"))
    del old["camera_metadata"]
    path.write_text(json.dumps({**old, "schema_version": "1.1"}), encoding="utf-8")
    loaded, _ = load_frameset(fs)
    assert loaded.schema_version == FrameSetRecord.SCHEMA_VERSION
    assert loaded == rec.model_copy(update={"camera_metadata": None})
    check_frameset(loaded, fs)
    (found,) = diagnose(fs, StandInSfm())
    assert found.status == "no_35mm_value"


def test_t65_a_1_0_photo_set_loads(tmp_path):
    fs = photo_set(photos(tmp_path / "in", [exif_35mm(26)] * 2))
    path = fs / FRAMESET_FILE
    old = json.loads(path.read_text(encoding="utf-8"))
    old["schema_version"] = "1.0"
    del old["camera_metadata"]
    for key in ("method", "interval_s", "windows", "empty_windows", "max_gap_s"):
        del old["selection"][key]
    for row in old["selection"]["decisions"]:
        del row["sample"], row["window"]
    rec, _ = load_frameset(fs)
    path.write_text(json.dumps(old), encoding="utf-8")
    loaded, _ = load_frameset(fs)
    assert loaded == rec and loaded.camera_metadata is None
    check_frameset(loaded, fs)
    (found,) = diagnose(fs, StandInSfm())
    assert (found.status, found.focal_35mm) == ("compared", 26.0)
