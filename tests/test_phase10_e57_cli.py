"""``minegs ingest tags triangulate DET_DIR --e57-dataset DATASET_DIR --out-root DIR``
(docs/PHASE10_CONTRACT.md §7.1; the command-line half of P10-T24 and P10-T25). The library's own
tests are ``tests/test_phase10_e57_tagset.py``; ``tests/test_phase10_m1b_g1.py`` goes on to a datum.

``tags detect`` runs through the library with a stand-in backend (D7), so no cv2 is needed.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import typer
from minegs.cli.main import app
from minegs.site.records import load_tagset
from minegs.viz.wording import ranking_violations

import phase10_m1b_scene as ms
import phase10_scene as ps
import test_phase10_exit_codes as codes

_SGR = re.compile(r"\x1b\[[0-9;]*m")


def run(*argv, code: int = 0) -> str:
    r = codes.invoke(*argv)
    codes.assert_no_bug(r, {0, 2}, " ".join(map(str, argv[:3])))
    text = " ".join((r.out + r.err).split())
    assert r.code == code, text
    return text


def tri(det: Path, out: Path, *source, code: int = 0) -> str:
    return run("ingest", "tags", "triangulate", det, *source, "--out-root", out, code=code)


@pytest.fixture(scope="module")
def survey(tmp_path_factory):
    """One survey with three tags and its detections, read only."""
    root = tmp_path_factory.mktemp("e57cli")
    s = ms.tag_survey(root)
    s.det = ms.detect_survey(s, root / "det")
    return s


def test_t24_the_frame_and_file_names_come_from_the_pose_source(survey, tmp_path):
    """P10-T24 (d): a good e57_pinhole dataset gives frame TLS_GLOBAL and
    ``targets_TLS_GLOBAL.csv``; an SfM gives SFM_INTERNAL and ``targets_SFM_INTERNAL.csv``."""
    wall = ps.wall_scene(tmp_path / "sfm", codes.XS4, codes.TAGS3)
    for name, det, source, frame in (
        ("e57", survey.det, ("--e57-dataset", survey.ds), "TLS_GLOBAL"),
        ("sfm", wall.det, ("--sfm", wall.sfm), "SFM_INTERNAL"),
    ):
        text = tri(det, tmp_path / name, *source)
        assert f"frame {frame}" in text and ranking_violations([text]) == []
        (d,) = (tmp_path / name).glob("tags_*")
        assert load_tagset(d).record.frame == frame
        assert sorted(p.name for p in d.iterdir()) == [
            f"corners_{frame}.csv",
            "tags.json",
            f"targets_{frame}.csv",
        ]
        assert "already computed at" in tri(det, tmp_path / name, *source, code=2)


@pytest.mark.parametrize("case", ["staging", "spherical", "manifest", "build_config", "large"])
def test_t24_t25_refused_pose_sources_are_exit_2_and_write_nothing(survey, tmp_path, case):
    """P10-T24 (a)-(c), P10-T25: a staging tree, an e57_spherical dataset, a manifest or build
    config changed after the detections, and 4.15e6 m SOURCE coordinates: exit 2, no CSV."""
    det, ds = survey.det, survey.ds
    if case == "staging":
        ds, fragment = survey.staging, "Phase 0B staging tree"
    elif case == "spherical":
        ds = ms.e57_survey(tmp_path / "s", image_mode="spherical", camera=ms.SPHERICAL).ds
        fragment = "camera.mode is 'e57_spherical'"
    elif case == "large":
        s = ms.tag_survey(tmp_path / "s", offset=(4.15e6, 100.0, 5.0))
        det, ds = ms.detect_survey(s, tmp_path / "det"), s.ds
        fragment = "pose_precision_unknown_at_magnitude"
    else:
        ds = ms.copy_dataset(survey.ds, tmp_path / "s")
        with open(ds / f"{case}.json", "ab") as fh:
            fh.write(b"\n")
        fragment = f"different: {case}.json sha256"
    assert fragment in tri(det, tmp_path / "out", "--e57-dataset", ds, code=2)
    assert not (tmp_path / "out").exists()


def test_exactly_one_pose_source(survey, tmp_path):
    """§7.1 ``(--sfm SFM_DIR | --e57-dataset DATASET_DIR)``: neither and both are exit 2."""
    both = ("--sfm", tmp_path, "--e57-dataset", survey.ds)
    for source in ((), both):
        assert "give exactly one pose source" in tri(survey.det, tmp_path / "out", *source, code=2)
    assert not (tmp_path / "out").exists()


def test_triangulate_help_names_both_pose_sources():
    cmd = typer.main.get_command(app).commands["ingest"].commands["tags"].commands["triangulate"]
    options = {p.name: p for p in cmd.params}
    assert not options["sfm"].required and not options["e57_dataset"].required
    text = _SGR.sub("", codes.invoke("ingest", "tags", "triangulate", "--help").out)
    for word in ("--sfm", "--e57-dataset", "SFM_INTERNAL", "TLS_GLOBAL"):
        assert word in text, (word, text)
    assert ranking_violations([text]) == []
