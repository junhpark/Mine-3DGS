"""Phase 3 refuses a ``--kind video360`` video file whose own metadata says it is not a stitched
equirectangular panorama (the PO's answer of 2026-12-22, observation 2; Phase 3 §17.10).

``build_frameset`` reads the THETA projection evidence of ``visual run --camera theta``
(``minegs.ingest.common.projection_evidence``) for a ``--kind video360`` video file before
anything is written: a RICOH Image Type in ``moov/udta/RMKN`` other than 1, a Spherical Video
RFC v1 XML that is not stitched equirectangular, and evidence that is there but cannot be read
are refused with exit 2, in Phase 3's words; ``"absent"`` evidence goes on, nothing is printed for
it and the record has no field for it. A directory SOURCE is not read (PQ1, default no), and no
other kind is read.

The MP4 and JPEG files are made by ``tests/visual_fakes.py`` from the published layouts; they are
not real THETA files. Each test names, in its docstring, the rule whose removal must make it fail.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.dataset.from_sfm import SfmDatasetConfig
from minegs.e2e.models import Phase3Inputs
from minegs.ingest.video.build import build_frameset, copy_extractor
from minegs.ingest.video.models import FRAMESET_FILE, check_frameset, load_frameset
from typer.testing import CliRunner

from visual_fakes import (
    STAND_IN_CONVENTION,
    STAND_IN_RING,
    dummy_video,
    fake_ffmpeg_script,
    install_fake_tool,
    isolated_path,
    jpeg_with_metadata,
    mp4_with_boxes,
    ricoh_tiff,
    spherical_v1_xml,
    textured_frames,
)

#: The words every Phase 3 refusal of this kind ends with.
PHASE3_REF = "(docs/PHASE3_CONTRACT.md §17.10); no frame set was written"
#: The RICOH Image Types that are not equirectangular, and an undocumented one.
NOT_EQUIRECTANGULAR = {
    2: "DualFisheye",
    3: "DualFisheye (upright)",
    4: "SingleFisheye",
    5: "SingleFisheye (Front-lens)",
    6: "SingleFisheye (Rear-lens)",
    7: "not a type the maker's README lists",
}


def flat(text: str) -> str:
    return " ".join(text.split())


def tree(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): sha256_file(p)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def panoramas(root: Path, n: int = 2) -> Path:
    textured_frames(root, n, (256, 128), equirect=True)
    return root


def build_360(out: Path, video: Path, panos: Path, **kw):
    """``build_frameset`` of a ``--kind video360`` video file, the frames substituted."""
    return build_frameset(
        out,
        kind="video360",
        video=video,
        fps=2.0,
        extractor=copy_extractor(panos),
        ring=STAND_IN_RING,
        pano_convention=STAND_IN_CONVENTION,
        **kw,
    )


def existing_set(root: Path) -> Path:
    """A 360 frame set of this command's own (from a folder), to be replaced under overwrite."""
    _, out = build_frameset(
        root / "fs",
        kind="video360",
        image_dir=panoramas(root / "panos_old"),
        ring=STAND_IN_RING,
        pano_convention=STAND_IN_CONVENTION,
    )
    return out


def cli_360(video: Path, out: Path, *extra: str):
    argv = ["ingest", "video", "frameset", str(video), str(out), "--kind", "video360"]
    argv += ["--pano-source", "configured for a test", "--n-yaw", "4", "--size", "64"]
    return CliRunner().invoke(app, [*argv, *extra])


@pytest.mark.parametrize("image_type", sorted(NOT_EQUIRECTANGULAR))
def test_t51_a_video360_video_whose_ricoh_image_type_is_not_1_is_refused_before_anything_is_written(
    tmp_path, monkeypatch, image_type
):
    """RICOH Image Type 2 to 6 (dual and single fisheye) and an undocumented value in
    ``moov/udta/RMKN``: the library raises ``ContractError`` naming the value and its name in
    Phase 3's words (not ``--camera theta``'s), no frame set directory is made, an existing frame
    set stays byte for byte under ``overwrite``, and the CLI exits 2 without a traceback. No
    ffmpeg is on PATH, and none is needed. Rules that must make this fail: no evidence read;
    reading it after ``prepare_frameset_dir``."""
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    video = mp4_with_boxes(tmp_path / "clip.mp4", rmkn_image_type=image_type)
    panos = panoramas(tmp_path / "panos")
    out = tmp_path / "fs"
    with pytest.raises(ContractError) as e:
        build_360(out, video, panos)
    assert str(e.value) == (
        f"{video}: the RICOH Image Type in moov/udta/RMKN is {image_type} "
        f"({NOT_EQUIRECTANGULAR[image_type]}), not 1 (Equirectangular): --kind video360 takes a "
        "stitched equirectangular input, and the maker's own metadata says this one is not "
        f"{PHASE3_REF}"
    )
    assert "--camera theta" not in str(e.value) and "PHASE9" not in str(e.value)
    assert not out.exists()

    old = existing_set(tmp_path / "old")
    before = tree(old)
    with pytest.raises(ContractError, match=re.escape("not 1 (Equirectangular)")):
        build_360(old, video, panos, overwrite=True)
    assert tree(old) == before

    res = cli_360(video, tmp_path / "cli_fs")
    assert res.exit_code == 2, res.output
    text = flat(res.output)
    assert f"the RICOH Image Type in moov/udta/RMKN is {image_type} (" in text
    assert PHASE3_REF in text and "Traceback" not in res.output
    assert not (tmp_path / "cli_fs").exists()
    res = cli_360(video, old, "--overwrite")
    assert res.exit_code == 2, res.output
    assert tree(old) == before


#: Spherical XML and unreadable evidence: (mp4_with_boxes keywords, words of the refusal).
CONTRARY_OR_UNREADABLE = [
    (
        {"spherical_xml": spherical_v1_xml(stitched="false")},
        "says Spherical 'true'; Stitched 'false'; ProjectionType 'equirectangular': not a "
        "stitched equirectangular video, which is what --kind video360 takes",
    ),
    (
        {"spherical_xml": spherical_v1_xml(projection="cubemap")},
        "ProjectionType 'cubemap': not a stitched equirectangular video",
    ),
    (
        {"spherical_xml": spherical_v1_xml(spherical="false")},
        "Spherical 'false'; Stitched 'true'",
    ),
    (
        {"spherical_xml": b"<rdf:SphericalVideo"},
        "the spherical video XML (Spherical Video RFC v1 uuid box) is there but cannot be read",
    ),
    (
        {"rmkn_raw": ricoh_tiff(None)},
        "moov/udta/RMKN is there but cannot be read (the RICOH THETA IFD has no tag 0x0001",
    ),
    ({"rmkn_raw": b"junk"}, "moov/udta/RMKN is there but cannot be read (no TIFF header"),
    (
        {"rmkn_image_type": 1, "truncate_at": -20},
        "an MP4 (ISO base media) file whose boxes cannot be walked through moov",
    ),
]


@pytest.mark.parametrize(
    ("boxes", "words"),
    CONTRARY_OR_UNREADABLE,
    ids=["unstitched", "cubemap", "not-spherical", "xml", "rmkn-no-type", "rmkn-junk", "cut"],
)
def test_t52_spherical_xml_that_is_not_stitched_equirectangular_or_unreadable_evidence_is_refused(
    tmp_path, boxes, words
):
    """A Spherical Video RFC v1 XML that does not say a stitched equirectangular video, one that
    cannot be parsed, an RMKN that cannot be read or holds no Image Type, and an MP4 whose boxes
    cannot be walked through ``moov``: refused before anything is written, in Phase 3's words.
    Rule that must make this fail: reading what cannot be read as ``"absent"``."""
    video = mp4_with_boxes(tmp_path / "clip.mp4", **boxes)
    out = tmp_path / "fs"
    with pytest.raises(ContractError) as e:
        build_360(out, video, panoramas(tmp_path / "panos"))
    msg = str(e.value)
    assert msg.startswith(f"{video}: ") and words in msg and msg.endswith(PHASE3_REF)
    assert "--camera theta" not in msg
    assert not out.exists()


def test_t52_a_video_file_that_cannot_be_read_is_refused(tmp_path):
    """SOURCE that cannot be opened (here a directory where the file should be): refused as
    ``cannot read SOURCE``, not built."""
    where = tmp_path / "clip.mp4"
    where.mkdir()
    out = tmp_path / "fs"
    with pytest.raises(ContractError, match="cannot read SOURCE") as e:
        build_360(out, where, panoramas(tmp_path / "panos"))
    assert str(e.value).endswith("; no frame set was written") and not out.exists()


@pytest.mark.parametrize(
    "made",
    ["rmkn-1", "spherical", "both", "plain-mp4", "text"],
)
def test_t53_equirectangular_or_absent_evidence_builds_the_frame_set(tmp_path, capsys, made):
    """RICOH Image Type 1, a stitched equirectangular Spherical XML, both, an MP4 with neither
    and a file that is not ISO base media (``"absent"``): the frame set is built as before (the
    threshold method, 60 and 6), ``build_frameset`` prints nothing about the evidence, and the
    record holds no field for it (COORD D-f). Rule that must make this fail: refusing
    ``"absent"``."""
    if made == "text":
        video = dummy_video(tmp_path / "clip.mp4")
    else:
        boxes = {
            "rmkn-1": {"rmkn_image_type": 1},
            "spherical": {"spherical_xml": spherical_v1_xml()},
            "both": {"rmkn_image_type": 1, "spherical_xml": spherical_v1_xml()},
            "plain-mp4": {},
        }[made]
        video = mp4_with_boxes(tmp_path / "clip.mp4", **boxes)
    rec, out = build_360(tmp_path / "fs", video, panoramas(tmp_path / "panos"))
    assert capsys.readouterr() == ("", "")
    check_frameset(*load_frameset(out))
    assert rec.kind == "video360" and rec.selection.method == "threshold"
    assert (rec.selection.blur_threshold, rec.selection.hamming_threshold) == (60.0, 6)
    assert len(rec.crops) == 8 * rec.selection.kept
    text = (out / FRAMESET_FILE).read_text(encoding="utf-8")
    assert "evidence" not in text and "absent" not in text
    assert "ricoh_image_type" not in text and "spherical_v1" not in text


def test_t53_the_cli_prints_no_evidence_line(tmp_path, monkeypatch):
    """The Phase 3 CLI with a stand-in ffmpeg: a video360 MP4 with RICOH Image Type 1 and one
    with no evidence are built (exit 0), and nothing printed names the evidence."""
    panos = panoramas(tmp_path / "panos")
    bin_dir = isolated_path(monkeypatch, tmp_path / "bin")
    install_fake_tool(bin_dir, "ffmpeg", fake_ffmpeg_script(panos))
    for name, boxes in (("rmkn", {"rmkn_image_type": 1}), ("none", {})):
        video = mp4_with_boxes(tmp_path / f"{name}.mp4", **boxes)
        res = cli_360(video, tmp_path / f"fs_{name}")
        assert res.exit_code == 0, res.output
        text = flat(res.output).lower()
        assert "selected 2 / 2 frames" in text and "8 crops from 2 panoramas" in text
        # What minegs said, without the paths it printed (a path is the test's, not minegs's
        # words); whitespace is dropped first, so a path the console folded is still found.
        said = "".join(res.output.split()).replace("".join(str(tmp_path).split()), "").lower()
        for word in ("evidence", "absent", "ricoh", "spherical", "equirectangular", "theta"):
            assert word not in said, (name, word)


def test_t54_only_a_video360_video_file_is_read(tmp_path):
    """An MP4 that says RICOH Image Type 2 is not read as a ``--kind video`` file (the window
    method, substituted at 2 per second) or as an ``image_set`` file source, and a ``--kind
    video360`` **directory** of JPEG panoramas whose MakerNote says Image Type 2 is not read
    either (PQ1's default: directories are not read in Phase 3): all three build. Rule that
    must make this fail: reading the evidence for every kind, or for directories."""
    fisheye = mp4_with_boxes(tmp_path / "fisheye.mp4", rmkn_image_type=2)
    frames = tmp_path / "frames"
    textured_frames(frames, 3, (64, 48))

    rec, out = build_frameset(
        tmp_path / "video_fs",
        kind="video",
        video=fisheye,
        extractor=copy_extractor(frames),
        synthetic_fps=2.0,
    )
    assert rec.selection.method == "interval_max_blur" and rec.selection.kept == 3
    check_frameset(*load_frameset(out))

    rec, out = build_frameset(
        tmp_path / "image_set_fs",
        kind="image_set",
        video=fisheye,
        extractor=copy_extractor(frames),
    )
    assert rec.kind == "image_set" and rec.selection.kept == 3
    check_frameset(*load_frameset(out))

    folder = tmp_path / "jpeg_panos"
    for i in range(2):
        jpeg_with_metadata(folder / f"p_{i:02d}.jpg", (256, 128), seed=i, ricoh_image_type=2)
    rec, out = build_frameset(
        tmp_path / "folder_fs",
        kind="video360",
        image_dir=folder,
        ring=STAND_IN_RING,
        pano_convention=STAND_IN_CONVENTION,
        blur_threshold=0.0,
        hamming_threshold=-1,
    )
    assert rec.kind == "video360" and rec.selection.kept == 2 and len(rec.crops) == 16
    check_frameset(*load_frameset(out))


def test_t55_e2e_ingest_refuses_a_dual_fisheye_video360_video(tmp_path):
    """The e2e INGEST stage builds its frame set with ``build_frameset``, so a video360 MP4 whose
    RICOH Image Type is 2 is refused there, in Phase 3's words, before a frame set is written."""
    from minegs.e2e.phase3 import _video_ingest_run

    video = mp4_with_boxes(tmp_path / "clip.mp4", rmkn_image_type=2)
    block = Phase3Inputs(
        kind="video360",
        video=str(video),
        ring=STAND_IN_RING,
        pano_convention=STAND_IN_CONVENTION,
        dataset=SfmDatasetConfig(dataset_id="t55", source="video360"),
    )
    ctx = SimpleNamespace(
        config=SimpleNamespace(require_phase3=lambda: block, tls_reference_ply=None),
        work_dir=tmp_path / "wf",
        rebuilding=False,
        frame_extractor=copy_extractor(panoramas(tmp_path / "panos")),
        sfm=None,
    )
    with pytest.raises(ContractError) as e:
        _video_ingest_run(ctx)
    msg = str(e.value)
    assert "the RICOH Image Type in moov/udta/RMKN is 2 (DualFisheye)" in msg
    assert msg.endswith(PHASE3_REF)
    assert not (tmp_path / "wf").exists()


def test_t53_the_record_of_a_360_video_is_the_same_with_or_without_evidence(tmp_path):
    """The evidence read adds nothing to the record: a frame set built from an MP4 with RICOH
    Image Type 1 and one from a text "video" differ only in what names the source (its name and
    digest, the provenance) and in the ids and times."""
    panos = panoramas(tmp_path / "panos")
    with_rmkn, _ = build_360(
        tmp_path / "a", mp4_with_boxes(tmp_path / "a.mp4", rmkn_image_type=1), panos
    )
    without, _ = build_360(tmp_path / "b", dummy_video(tmp_path / "b.mp4"), panos)
    skip = {"frameset_id", "source_name", "source_sha256", "provenance"}
    a = json.loads(with_rmkn.model_dump_json(exclude=skip))
    b = json.loads(without.model_dump_json(exclude=skip))
    a["extraction"]["argv"] = b["extraction"]["argv"] = None  # the argv names the file
    assert a == b
