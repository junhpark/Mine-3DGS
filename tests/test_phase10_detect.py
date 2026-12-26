"""``minegs ingest tags detect`` (docs/PHASE10_CONTRACT.md §6.2, §7.1, §8.1, §8.2, AD-6, AD-14,
AD-16, TH5, TH6; P10-T1–T6, T8–T12, T27, T117–T124 for ``det_``).

Every CLI run asserts its exit code and that no traceback was printed (P10-T124). Tests that
detect real tags need OpenCV 4.11 (the ``tags`` extra, CI core job) through the ``cv2`` fixture;
the stand-in backend tests (Python API only, D7) need none. All images are drawn here.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
import pytest
import typer
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.publish import publish_set as real_publish_set
from minegs.site import ids as site_ids
from minegs.site.guard import minegs_strings
from minegs.site.records import TagDetectionRecord, load_detections
from minegs.tags import detect as detect_mod
from minegs.tags.detect import centre_groups, detect_tags
from minegs.tags.detector import adapt
from minegs.viz.wording import ranking_violations
from typer.testing import CliRunner

import phase10_scene as ps

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def cv2():
    """OpenCV 4.11 through the same gate the commands use (an error, never a skip, without it)."""
    from minegs.tags.cv2gate import require_cv2

    return require_cv2()


def _runner() -> CliRunner:
    try:
        return CliRunner(mix_stderr=False)
    except TypeError:
        return CliRunner()


def run(*argv: str):
    res = _runner().invoke(app, [str(a) for a in argv], env={"COLUMNS": "400"})
    err = res.stderr if res.stderr_bytes is not None else ""
    assert "Traceback" not in res.output and "Traceback" not in err, res.output + err
    assert res.exit_code != 1, res.output + err
    return res, " ".join((res.output + err).split())


def detect_cli(source: Path, out_root: Path, *extra: str, code: int = 0) -> str:
    res, text = run(
        "ingest", "tags", "detect", source, "--family", "tag36h11", "--out-root", out_root, *extra
    )
    assert res.exit_code == code, text
    return text


def only_set(out_root: Path) -> Path:
    sets = sorted(out_root.glob("det_*"))
    assert len(sets) == 1, sets
    return sets[0]


def record_of(out_root: Path) -> TagDetectionRecord:
    return load_detections(only_set(out_root)).record


def image(cv2, *tags, shape=(200, 240), background=160):
    """``tags``: ``(id, x0, y0, side)`` axis-aligned tag36h11 prints, or ``(cells, corners)``."""
    drawn = []
    for t in tags:
        if isinstance(t[0], np.ndarray):
            drawn.append(t)
        else:
            n, x0, y0, side = t
            drawn.append((ps.marker_cells(cv2, n), ps.square(x0, y0, side)))
    return ps.render_tags(shape, drawn, background=background)


def accepted(rec: TagDetectionRecord, name: str | None = None) -> list[str]:
    return [
        d.tag_id
        for d in rec.detections
        if d.status == "accepted" and (name is None or d.image == name)
    ]


# ---------------------------------------------------------------- P10-T1 … P10-T6, T10, T12


def test_t1_other_family_prints_are_recorded_not_accepted(cv2, tmp_path):
    """P10-T1: tag25h9, tag36h10 and tag16h5 prints with ``--family tag36h11``: nothing accepted,
    each print recorded as ``other_family``. Without the other dictionaries nothing is recorded."""
    others = [
        (ps.marker_cells(cv2, 3, "tag25h9"), ps.square(20, 30, 70)),
        (ps.marker_cells(cv2, 4, "tag36h10"), ps.square(130, 30, 70)),
    ]
    fs = ps.tag_frameset(
        tmp_path,
        {
            "a.png": ps.render_tags((200, 240), others),
            "b.png": ps.render_tags(
                (200, 240), [(ps.marker_cells(cv2, 5, "tag16h5"), ps.square(60, 40, 80))]
            ),
        },
    )
    detect_cli(fs, tmp_path / "out")
    rec = record_of(tmp_path / "out")
    assert accepted(rec) == []
    assert rec.reason_counts.other_family == 3
    assert sorted(d.tag_id for d in rec.detections if d.reason == "other_family") == [
        "T3",
        "T4",
        "T5",
    ]
    assert all(d.status == "rejected" for d in rec.detections)


@pytest.mark.parametrize("family", ["tag16h5", "tagStandard41h12", "tagCircle21h7", "36h11"])
def test_t2_other_families_are_refused_with_the_p10_31_reading(tmp_path, monkeypatch, family):
    """P10-T2 read per P10-31: any family but tag36h11 is exit 2 before anything else (OpenCV
    is not even needed); an AprilTag 3 family's message names it, says cv2.aruco has no
    dictionary for it and cites P10-31, and never says S4 is open."""
    monkeypatch.setitem(sys.modules, "cv2", None)
    res, text = run(
        "ingest", "tags", "detect", tmp_path, "--family", family, "--out-root", tmp_path / "out"
    )
    assert res.exit_code == 2, text
    assert repr(family) in text and "P10-31" in text and "tag36h11" in text
    assert "S4" not in text
    if family.startswith("tag") and family[3].isupper():
        assert "cv2.aruco 에 사전이 없음" in text
    assert not (tmp_path / "out").exists()


def test_t3_a_duplicate_id_in_one_image_drops_both(cv2, tmp_path):
    """P10-T3: two prints of id 5 in one image are both ``duplicate_in_image``; T5 has no
    observation in that image while a single T5 elsewhere and T0 beside the pair are accepted."""
    fs = ps.tag_frameset(
        tmp_path,
        {
            "pair.png": image(cv2, (5, 10, 20, 60), (5, 90, 20, 60), (0, 170, 20, 60)),
            "single.png": image(cv2, (5, 60, 40, 80)),
        },
    )
    detect_cli(fs, tmp_path / "out")
    rec = record_of(tmp_path / "out")
    pair = [d for d in rec.detections if d.image == "pair.png" and d.tag_id == "T5"]
    assert [d.reason for d in pair] == ["duplicate_in_image", "duplicate_in_image"]
    assert accepted(rec, "pair.png") == ["T0"]
    assert accepted(rec, "single.png") == ["T5"]
    assert rec.reason_counts.duplicate_in_image == 2


def test_t4_a_mirrored_frameset_is_refused_with_no_record(cv2, tmp_path):
    """P10-T4 / AD-16: a frame set whose every image is left-right flipped gives detections only
    on the flipped-back images: exit 2 ``mirrored_input`` and no output at all. The same images
    unflipped are accepted (the check does not refuse a normal set)."""
    imgs = {
        f"m{k}.png": image(cv2, (n, 40, 40, 90))
        for k, n in enumerate((0, 13, 300))  # asymmetric ids
    }
    flipped = {k: np.ascontiguousarray(v[:, ::-1]) for k, v in imgs.items()}
    fs = ps.tag_frameset(tmp_path, flipped, name="flipped")
    text = detect_cli(fs, tmp_path / "out", code=2)
    assert "mirrored_input" in text and "3 tag36h11 detections in the left-right flipped" in text
    assert not (tmp_path / "out").exists()
    fs_ok = ps.tag_frameset(tmp_path, imgs, name="normal")
    detect_cli(fs_ok, tmp_path / "out_ok")
    rec = record_of(tmp_path / "out_ok")
    assert sorted(accepted(rec)) == ["T0", "T13", "T300"]
    assert rec.mirrored_check.n_mirrored == 0 and rec.mirrored_check.n_normal == 3


def test_t4_mirrored_detections_are_recorded_and_the_majority_rule_holds(cv2, tmp_path):
    """AD-16 both ways: one flipped image among three normal ones is recorded (``mirrored``,
    ``by_id``) and the set is written; as many flipped as normal images is refused."""
    normal = {f"n{k}.png": image(cv2, (n, 40, 40, 90)) for k, n in enumerate((1, 2, 3))}
    odd = {"f.png": np.ascontiguousarray(image(cv2, (7, 40, 40, 90))[:, ::-1])}
    fs = ps.tag_frameset(tmp_path, {**normal, **odd}, name="one")
    detect_cli(fs, tmp_path / "out")
    rec = record_of(tmp_path / "out")
    assert rec.mirrored_check.n_mirrored == 1 and rec.mirrored_check.by_id == {"T7": 1}
    assert [d.reason for d in rec.detections if d.image == "f.png"] == ["mirrored"]
    tie = {**dict(list(normal.items())[:1]), **odd}
    fs_tie = ps.tag_frameset(tmp_path, tie, name="tie")
    assert "mirrored_input" in detect_cli(fs_tie, tmp_path / "out_tie", code=2)
    assert not (tmp_path / "out_tie").exists()


def test_t5_min_side_and_perimeter_rate(cv2, tmp_path):
    """P10-T5 / TH5: a 22 px tag in a 3840×2160 frame is detected with minMarkerPerimeterRate
    80/3840 (OpenCV's default 0.03 needs a 115 px perimeter) and accepted; a tag whose shortest
    side is 15 px (foreshortened 30 × 15 px; a square 15 px tag has a perimeter under 80 px and
    is not a detection at all) is ``below_min_side``."""
    big = ps.render_tags((2160, 3840), [(ps.marker_cells(cv2, 9), ps.square(1900.3, 1000.7, 22.0))])
    short = ps.render_tags(
        (200, 240), [(ps.marker_cells(cv2, 3), [(60, 60), (90, 60), (90, 75), (60, 75)])]
    )
    fs = ps.tag_frameset(tmp_path, {"k4.png": big, "short.png": short})
    detect_cli(fs, tmp_path / "out")
    rec = record_of(tmp_path / "out")
    assert rec.detector.perimeter_rate_by_size == {"3840x2160": 80 / 3840, "240x200": 80 / 240}
    (k4,) = [d for d in rec.detections if d.image == "k4.png"]
    assert (k4.tag_id, k4.status) == ("T9", "accepted") and 20 <= k4.side_px_min < 23
    (sd,) = [d for d in rec.detections if d.image == "short.png"]
    assert (sd.tag_id, sd.reason) == ("T3", "below_min_side") and sd.side_px_min < 16


def test_t6_g1_px_continuous_corners_within_0_1_px(cv2, tmp_path):
    """P10-T6 = G1-M1a-px: 24 area-integrated tags (random pose, mild perspective, side 60–110
    px) whose continuous corners are known: per axis |mean(true − corners_uv)| ≤ 0.1 px. Without
    the +0.5 of AD-6 the mean is about 0.5 px."""
    rng = np.random.default_rng(20261222)
    images, truth = {}, {}
    for k in range(24):
        side = rng.uniform(60, 110)
        ang = rng.uniform(0, 2 * np.pi)
        c = np.array([100.0, 100.0]) + rng.uniform(-0.5, 0.5, 2)
        sq = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float) * side / 2
        rot = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
        quad = (sq * np.array([1.0 + rng.uniform(-0.1, 0.1), 1.0])) @ rot.T + c
        tid = int(rng.integers(0, 587))
        name = f"t{k:02d}.png"
        images[name] = ps.render_tags((200, 200), [(ps.marker_cells(cv2, tid), quad)])
        truth[name] = (f"T{tid}", quad)
    fs = ps.tag_frameset(tmp_path, images)
    detect_cli(fs, tmp_path / "out")
    rec = record_of(tmp_path / "out")
    errors = []
    for name, (tag, quad) in truth.items():
        (d,) = [d for d in rec.detections if d.image == name and d.status == "accepted"]
        assert d.tag_id == tag
        errors.append(quad - np.asarray(d.corners_uv))
        assert np.allclose(np.asarray(d.corners_uv) - np.asarray(d.corners_cv), 0.5)
    mean = np.abs(np.concatenate(errors).mean(axis=0))
    print(f"G1-M1a-px: |mean(true - corners_uv)| = {mean[0]:.4f}, {mean[1]:.4f} px (24 tags)")
    assert mean[0] <= 0.1 and mean[1] <= 0.1
    assert rec.pixel_convention.offset_px == 0.5


def test_t10_two_flipped_bits_are_corrected(cv2, tmp_path):
    """P10-T10 / TH6: a 50 px tag with two data bits flipped is read as its id with
    ``maxCorrectionBits = 5`` (OpenCV 4.11's default 0 rejects it), and the record says 5."""
    cells = ps.marker_cells(cv2, 7)
    cells[1, 1] = ~cells[1, 1]
    cells[4, 5] = ~cells[4, 5]
    fs = ps.tag_frameset(
        tmp_path, {"flip2.png": ps.render_tags((200, 240), [(cells, ps.square(80, 60, 50))])}
    )
    detect_cli(fs, tmp_path / "out")
    rec = record_of(tmp_path / "out")
    assert accepted(rec) == ["T7"]
    assert rec.detector.max_correction_bits == 5
    assert rec.detector.params_dump["Dictionary"]["maxCorrectionBits"] == 5
    assert rec.detector.error_correction_rate == 0.6
    assert rec.detector.corner_refinement == "CORNER_REFINE_SUBPIX"
    assert rec.detector.detect_inverted is False
    assert rec.detector.cv2_version.startswith("4.11")


def test_t12_id_0_is_t0(cv2, tmp_path):
    """P10-T12 (detection part): OpenCV id 0 is detected and recorded as ``T0``, the site.yaml
    form (``tag_number("T0") == 0``)."""
    fs = ps.tag_frameset(tmp_path, {"zero.png": image(cv2, (0, 60, 40, 90))})
    detect_cli(fs, tmp_path / "out")
    rec = record_of(tmp_path / "out")
    assert accepted(rec) == ["T0"] and site_ids.tag_number("T0") == 0


def test_undeclared_and_out_of_dictionary_ids(cv2, tmp_path):
    """§6.2 reasons: with ``--ids 0-3`` a T5 print is ``undeclared_id``; an id the dictionary does
    not have (a stand-in returning 600) is ``out_of_dictionary``, never accepted."""
    fs = ps.tag_frameset(tmp_path, {"two.png": image(cv2, (2, 20, 40, 80), (5, 130, 40, 80))})
    detect_cli(fs, tmp_path / "out", "--ids", "0-3")
    rec = record_of(tmp_path / "out")
    assert accepted(rec) == ["T2"]
    assert [(d.tag_id, d.reason) for d in rec.detections if d.status == "rejected"] == [
        ("T5", "undeclared_id")
    ]
    stub_fs = ps.tag_frameset(tmp_path, {"s.png": ps.stub_image()}, name="stub")
    q = [(10.0, 10.0), (60.0, 10.0), (60.0, 60.0), (10.0, 60.0)]
    stub = ps.StubBackend("ood", ps.cv_quads(q), np.array([[600]], np.int32))
    res = detect_tags(stub_fs, tmp_path / "out_stub", family="tag36h11", backend=stub)
    assert [(d.tag_id, d.reason) for d in res.record.detections] == [("T600", "out_of_dictionary")]
    assert res.record.reason_counts.out_of_dictionary == 1


def test_reason_precedence_is_the_first_that_applies(tmp_path):
    """§12.2 M1a (detect order and reason precedence): a quad gets the first reason that applies,
    out_of_dictionary, undeclared_id, duplicate_in_image, below_min_side. With ``--ids 0-3`` an
    undeclared id printed twice is ``undeclared_id`` (§6.2 ``:1761``: outside ``--ids`` is
    ``undeclared_id``), an id outside the dictionary printed twice ``out_of_dictionary``, a
    declared id printed twice ``duplicate_in_image`` even when both prints are small, and a small
    single print ``below_min_side`` (stand-in backend, no cv2)."""

    def sq(x: float, y: float, side: float) -> list[tuple[float, float]]:
        return [(x, y), (x + side, y), (x + side, y + side), (x, y + side)]

    big, small = 40.0, 10.0  # sides in px; MIN_SIDE_PX is 20
    quads = [
        (600, sq(10, 10, big), "out_of_dictionary"),
        (600, sq(60, 10, big), "out_of_dictionary"),
        (700, sq(110, 10, small), "out_of_dictionary"),
        (9, sq(130, 10, big), "undeclared_id"),
        (9, sq(180, 10, big), "undeclared_id"),
        (7, sq(230, 10, small), "undeclared_id"),
        (2, sq(250, 10, big), "duplicate_in_image"),
        (2, sq(10, 100, big), "duplicate_in_image"),
        (3, sq(60, 100, small), "duplicate_in_image"),
        (3, sq(80, 100, small), "duplicate_in_image"),
        (1, sq(100, 100, small), "below_min_side"),
        (0, sq(130, 100, big), None),
    ]
    fs = ps.tag_frameset(tmp_path, {"s.png": ps.stub_image(320, 160)})
    stub = ps.StubBackend(
        "precedence",
        ps.cv_quads(*[c for _, c, _ in quads]),
        np.array([[n] for n, _, _ in quads], np.int32),
    )
    res = detect_tags(fs, tmp_path / "out", family="tag36h11", ids=[0, 1, 2, 3], backend=stub)
    got = {(d.tag_id, d.corners_cv): d.reason for d in res.record.detections}
    assert got == {(f"T{n}", tuple(c)): reason for n, c, reason in quads}
    counts = res.record.reason_counts
    assert (
        counts.out_of_dictionary,
        counts.undeclared_id,
        counts.duplicate_in_image,
        counts.below_min_side,
    ) == (3, 3, 4, 1)


# ---------------------------------------------------------------- P10-T8 (stand-in, no cv2)


SQ = [(10.0, 10.0), (60.0, 10.0), (60.0, 60.0), (10.0, 60.0)]
SQ2 = [(70.0, 20.0), (110.0, 20.0), (110.0, 60.0), (70.0, 60.0)]


@pytest.mark.parametrize(
    "corners, ids, n",
    [
        (ps.cv_quads(SQ, SQ2), np.array([[4], [9]], np.int32), 2),  # OpenCV 4.9 / 4.11
        (ps.cv_quads(SQ, SQ2), np.array([4, 9], np.int32), 2),  # OpenCV 5.1
        ((), None, 0),  # 4.11, nothing found
        ((), np.zeros((0,), np.int32), 0),  # 5.1, nothing found
    ],
    ids=["N_1", "N", "None", "empty_0"],
)
def test_t8_detector_return_shapes_give_the_same_record(tmp_path, corners, ids, n):
    """P10-T8: whatever shape the detector returns its ids in, the record is the same (the two
    found tags, or none); without the one adapter the run crashes or miscounts."""
    fs = ps.tag_frameset(tmp_path, {"s.png": ps.stub_image()})
    res = detect_tags(
        fs, tmp_path / "out", family="tag36h11", backend=ps.StubBackend("x", corners, ids)
    )
    rows = [(d.tag_id, d.corners_cv, d.status) for d in res.record.detections]
    if n == 2:
        assert rows == [
            ("T4", tuple(SQ), "accepted"),
            ("T9", tuple(SQ2), "accepted"),
        ]
    else:
        assert rows == []
    assert res.record.images[0].n_accepted == n
    assert res.record.detector.cv2_version == "stub:x"
    assert res.record.provenance.cv2 == "stub:x"


def test_adapter_refuses_inconsistent_returns():
    """The adapter fails closed (exit 2), never a crash, on returns it cannot read."""
    for corners, ids in [
        (ps.cv_quads(SQ), np.array([[1], [2]])),
        (ps.cv_quads(SQ), np.array([[1, 2]])),
        (ps.cv_quads(SQ), np.array([[1.5]])),
        ((np.zeros((1, 3, 2)),), np.array([1])),
        (ps.cv_quads([(np.nan, 1.0), *SQ[1:]]), np.array([1])),
        (ps.cv_quads(SQ), np.array([-1])),
    ]:
        with pytest.raises(ContractError):
            adapt(corners, ids)


# ---------------------------------------------------------------- source rules: P10-T11, T27, 0C


def test_t11_edited_image_or_stowaway_file_is_exit_2(cv2, tmp_path):
    """P10-T11: an image changed after its frame set record was written, or an image file the
    record does not name in ``images/``, is exit 2 with nothing written."""
    imgs = {"a.png": image(cv2, (1, 40, 40, 90)), "b.png": image(cv2, (2, 40, 40, 90))}
    fs = ps.tag_frameset(tmp_path, imgs, name="edited")
    with open(fs / "images" / "a.png", "ab") as f:
        f.write(b"\0")
    assert "hashes to" in detect_cli(fs, tmp_path / "out", code=2)
    fs2 = ps.tag_frameset(tmp_path, imgs, name="stowaway")
    shutil.copy(fs2 / "images" / "a.png", fs2 / "images" / "extra.png")
    assert "not in the record" in detect_cli(fs2, tmp_path / "out", code=2)
    assert not (tmp_path / "out").exists()


def test_t27_frameset_inside_a_phase9_workdir_is_refused(cv2, tmp_path):
    """P10-T27 (detect part) and AD-26: a frame set inside a Phase 9 visual WORKDIR (a complete
    ``visual run``, or one stopped after SfM that holds only the write lock) or inside a Phase 8
    export tree is exit 2 and nothing is written."""
    from visual_fakes import build_visual_run

    workdir, _visual_dir, _rec = build_visual_run(tmp_path / "v")
    text = detect_cli(workdir / "frameset", tmp_path / "out", code=2)
    assert "phase9_visual_workdir" in text
    fs = ps.tag_frameset(tmp_path, {"a.png": image(cv2, (1, 40, 40, 90))}, name="plain")
    stopped = tmp_path / "stopped"
    shutil.copytree(fs, stopped / "frameset")
    (stopped / ".minegs-write.lock").write_bytes(b"")
    assert "phase9_visual_workdir" in detect_cli(stopped / "frameset", tmp_path / "out", code=2)
    exported = tmp_path / "exported"
    shutil.copytree(fs, exported / "frameset")
    (exported / "export.json").write_text("{}\n", encoding="utf-8")
    assert "Phase 8/9 output tree" in detect_cli(exported / "frameset", tmp_path / "out", code=2)
    assert not (tmp_path / "out").exists()
    detect_cli(fs, tmp_path / "out")  # the same frame set outside is a source


def _dataset_copy(dataset_small, root: Path) -> Path:
    dst = root / "dataset"
    shutil.copytree(dataset_small.dataset_dir, dst)
    return dst


def _set_config(ds: Path, edit) -> None:
    """Edit build_config.json's config block and re-bind the manifest's config_hash to it (a
    consistent declaration of another dataset)."""
    from minegs.core.config import config_hash

    bc = json.loads((ds / "build_config.json").read_text(encoding="utf-8"))
    edit(bc["config"])
    (ds / "build_config.json").write_text(json.dumps(bc, indent=2) + "\n", encoding="utf-8")
    man = json.loads((ds / "manifest.json").read_text(encoding="utf-8"))
    man["provenance"]["config_hash"] = config_hash(bc["config"])
    (ds / "manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")


def test_e57_pinhole_dataset_is_a_source_and_spherical_or_staging_is_refused(
    cv2, tmp_path, dataset_small, staging_small
):
    """§7.1: a 0C e57_pinhole dataset is a source, verified through its records; each image's
    ``centre_group`` is its capture group (station). Refused with exit 2 and nothing written: an
    e57_spherical declaration, a build config that is not the manifest's, a Phase 0B staging tree,
    an image file the manifest does not name, an image whose bytes the build did not record."""
    from minegs.core.manifest import Manifest

    ds = _dataset_copy(dataset_small, tmp_path / "ok")
    detect_cli(ds, tmp_path / "out")
    rec = record_of(tmp_path / "out")
    manifest = Manifest.load_dataset(ds)
    assert rec.source.kind == "e57_dataset" and rec.source.id == manifest.dataset_id
    assert [im.name for im in rec.images] == manifest.all_images()
    assert all(im.centre_group == manifest.group_of(im.name) for im in rec.images)
    assert [i.role for i in rec.inputs] == ["source", "build_config"]
    assert (
        rec.inputs[0].sha256
        == rec.source.record_sha256
        == ps.bsha((ds / "manifest.json").read_bytes())
    )

    sph = _dataset_copy(dataset_small, tmp_path / "sph")
    _set_config(sph, lambda c: c["camera"].update(mode="e57_spherical"))
    assert "e57_spherical" in detect_cli(sph, tmp_path / "no", code=2)
    other = _dataset_copy(dataset_small, tmp_path / "other")
    bc = json.loads((other / "build_config.json").read_text(encoding="utf-8"))
    bc["config"]["dataset_id"] = "another"
    (other / "build_config.json").write_text(json.dumps(bc) + "\n", encoding="utf-8")
    assert "config_hash" in detect_cli(other, tmp_path / "no", code=2)
    assert "Phase 0B staging tree" in detect_cli(staging_small.staging_dir, tmp_path / "no", code=2)
    extra = _dataset_copy(dataset_small, tmp_path / "extra")
    first = manifest.all_images()[0]
    shutil.copy(extra / "images" / first, extra / "images" / "stowaway.png")
    assert "not in the manifest" in detect_cli(extra, tmp_path / "no", code=2)
    swapped = _dataset_copy(dataset_small, tmp_path / "swapped")
    with open(swapped / "images" / first, "ab") as f:
        f.write(b"\0")
    assert "not an image this dataset was built from" in detect_cli(
        swapped, tmp_path / "no", code=2
    )
    assert not (tmp_path / "no").exists()


def test_neither_source_nor_directory_is_exit_2(cv2, tmp_path):
    (tmp_path / "empty").mkdir()
    assert "neither a Phase 3 frame set" in detect_cli(tmp_path / "empty", tmp_path / "out", code=2)
    assert "is not a directory" in detect_cli(tmp_path / "missing", tmp_path / "out", code=2)
    assert not (tmp_path / "out").exists()


def test_centre_groups_are_the_optical_centres(tmp_path):
    """TH2 / §6.2 ``centre_group``: a 360 crop's parent panorama, an image-set image itself; a
    frame set kind tags detect does not enumerate is refused (fail closed)."""
    from minegs.ingest.common.equirect import RingCropSpec
    from minegs.ingest.common.geometry import PanoConvention
    from minegs.ingest.video.build import build_frameset
    from minegs.ingest.video.models import FrameSetRecord, load_frameset

    rng = np.random.default_rng(0)
    src = ps.write_images(
        tmp_path / "panos",
        {f"pano_{k}.png": rng.integers(0, 255, (64, 128), dtype=np.uint8) for k in range(2)},
    )
    rec, fs = build_frameset(
        tmp_path / "fs360",
        kind="video360",
        image_dir=src,
        blur_threshold=0.0,
        hamming_threshold=-1,
        ring=RingCropSpec(n_yaw=4, fov_deg=90.0, width=32, height=32),
        pano_convention=PanoConvention(
            az_sign=1, el_flip=False, az_offset_deg=0.0, source="Configured", vendor="synthetic"
        ),
    )
    groups = centre_groups(rec)
    assert len(groups) == 8 and set(groups.values()) == {"pano_0.png", "pano_1.png"}
    assert all(groups[c.name] == c.parent_frame for c in rec.crops)
    res = detect_tags(fs, tmp_path / "out", family="tag36h11", backend=ps.StubBackend("c"))
    assert {im.name: im.centre_group for im in res.record.images} == groups
    plain, _ = load_frameset(ps.tag_frameset(tmp_path, {"x.png": ps.stub_image()}))
    assert centre_groups(plain) == {"x.png": "x.png"}
    odd = FrameSetRecord.model_construct(**{**dict(plain), "kind": "not_a_kind"})
    with pytest.raises(ContractError, match="not_a_kind"):
        centre_groups(odd)


# ---------------------------------------------------------------- P10-T9, T117–T124 for det_


def _fake_cv2(version: str):
    import types

    mod = types.ModuleType("cv2")
    mod.__version__ = version
    mod.aruco = types.SimpleNamespace()
    return mod


def test_t9_cv2_missing_or_out_of_range_is_exit_4(tmp_path, monkeypatch):
    """P10-T9 (CLI): no OpenCV, or OpenCV 5.1.0, is exit 4 naming ``minegs[tags]``, nothing
    written; a plain ``import cv2`` would be a traceback (exit 1) or would run 5.1."""
    fs = ps.tag_frameset(tmp_path, {"s.png": ps.stub_image()})
    for fake in (None, _fake_cv2("5.1.0"), _fake_cv2("4.10.0")):
        monkeypatch.setitem(sys.modules, "cv2", fake)
        res, text = run(
            "ingest", "tags", "detect", fs, "--family", "tag36h11", "--out-root", tmp_path / "o"
        )
        assert res.exit_code == 4, text
        assert "pip install 'minegs[tags]'" in text
        assert not (tmp_path / "o").exists()


def _scene(cv2, root: Path) -> Path:
    return ps.tag_frameset(
        root,
        {
            "a.png": image(cv2, (0, 20, 40, 80), (5, 130, 40, 80)),
            "b.png": image(cv2, (2, 60, 40, 90)),
        },
    )


def test_detect_outputs_pass_ranking_and_write_once(cv2, tmp_path):
    """P10-T117 (det_): a rerun, even after an image (not an id input) changed, is exit 2
    "already computed at <dir>" before the source is read; an existing empty ``det_<id>/`` is
    refused the same way and left as it is; the record's bytes and mtime never change.
    P10-T120/T122/T123: every minegs string of the record and the console passes AD-25; no NaN
    or Infinity token; every null has its reason; the contract block is the §6.0 one and nothing
    says G2 or PASS."""
    fs = _scene(cv2, tmp_path)
    out = tmp_path / "out"
    text = detect_cli(fs, out)
    d = only_set(out)
    rec_path = d / "tag_detections.json"
    before = (rec_path.read_bytes(), rec_path.stat().st_mtime_ns)
    assert f"wrote {d}" in text and ranking_violations([text]) == []
    assert "already computed at" in detect_cli(fs, out, code=2)
    with open(fs / "images" / "a.png", "ab") as f:
        f.write(b"\0")  # not an id input: the refusal comes before the image is hashed
    again = detect_cli(fs, out, code=2)
    assert "already computed at" in again and "hashes to" not in again
    assert (rec_path.read_bytes(), rec_path.stat().st_mtime_ns) == before

    fs2 = _scene(cv2, tmp_path / "second")
    out2 = tmp_path / "out2"
    detect_cli(fs2, out2)
    d2 = only_set(out2)
    shutil.rmtree(d2)
    d2.mkdir()
    empty = detect_cli(fs2, out2, code=2)
    assert "already computed at" in empty and "incomplete (미완료)" in empty
    assert d2.is_dir() and list(d2.iterdir()) == []

    raw = rec_path.read_text(encoding="utf-8")
    assert not re.search(r"\b(NaN|Infinity)\b", raw)
    data = json.loads(raw)
    assert data["contract"] == {
        "document": "docs/PHASE10_CONTRACT.md",
        "thresholds_id": "phase10-m0",
    }
    assert ranking_violations(minegs_strings(data, TagDetectionRecord.VERBATIM_KEYS)) == []
    assert not re.search(r"maturity|\bG1\b", raw) and not ("G2" in raw and "PASS" in raw)
    assert data["members"] == [] and data["publish_method"] in ("link", "exclusive_create")
    assert data["inputs"] == [
        {"role": "source", "path_as_given": str(fs), "sha256": data["source"]["record_sha256"]}
    ]
    assert data["provenance"]["cv2"] == data["detector"]["cv2_version"]

    def nulls(v, path=""):
        if isinstance(v, dict):
            for k, x in v.items():
                if x is None:
                    assert k in v.get("null_reasons", {}), path + "." + k
                nulls(x, path + "." + k)
        elif isinstance(v, list):
            for x in v:
                nulls(x, path)

    nulls(data)


def test_path_as_given_is_verbatim(cv2, tmp_path, monkeypatch):
    """§6.0: the source path is recorded exactly as typed (a relative path stays relative)."""
    _scene(cv2, tmp_path)
    monkeypatch.chdir(tmp_path)
    detect_cli(Path("./fs/"), tmp_path / "out")
    rec = record_of(tmp_path / "out")
    assert rec.inputs[0].path_as_given == "fs"  # Path() as the test passes it
    res, text = run(
        "ingest", "tags", "detect", "./fs/", "--family", "tag36h11", "--out-root", "out_rel"
    )
    assert res.exit_code == 0, text
    assert record_of(tmp_path / "out_rel").inputs[0].path_as_given == "./fs/"


def _stub_frameset(root: Path) -> Path:
    return ps.tag_frameset(root, {"s.png": ps.stub_image(), "t.png": ps.stub_image(140, 90)})


def _stub() -> ps.StubBackend:
    return ps.StubBackend("pub", ps.cv_quads(SQ), np.array([[4]], np.int32))


def test_t118_an_exception_while_publishing_leaves_nothing(tmp_path, monkeypatch):
    """P10-T118 (a) for det_: an exception after the set directory exists and before the record
    leaves no record, no directory and no out-root the call made."""

    def failing(*a, **kw):
        def boom():
            raise RuntimeError("injected")

        return real_publish_set(*a, **kw, _before_rehash=boom)

    fs = _stub_frameset(tmp_path)
    monkeypatch.setattr(detect_mod, "publish_set", failing)
    with pytest.raises(RuntimeError, match="injected"):
        detect_tags(fs, tmp_path / "deep" / "out", family="tag36h11", backend=_stub())
    assert not (tmp_path / "deep").exists()


def test_t118_a_killed_run_leaves_an_incomplete_set_that_is_named_not_deleted(tmp_path):
    """P10-T118 (b) for det_: a process killed while publishing leaves ``det_<id>/`` without its
    record; a consumer reports it 미완료 and refuses it, the same run again is refused naming it,
    and nothing deletes it."""
    fs = _stub_frameset(tmp_path)
    out = tmp_path / "out"
    child = textwrap.dedent(
        f"""
        import os, sys
        sys.path.insert(0, {str(REPO / "tests")!r})
        import numpy as np
        import phase10_scene as ps
        from minegs.core.publish import publish_set
        from minegs.tags import detect as m

        def dying(*a, **kw):
            return publish_set(*a, **kw, _before_rehash=lambda: os._exit(9))

        m.publish_set = dying
        q = [(10.0, 10.0), (60.0, 10.0), (60.0, 60.0), (10.0, 60.0)]
        m.detect_tags({str(fs)!r}, {str(out)!r}, family="tag36h11",
                      backend=ps.StubBackend("pub", ps.cv_quads(q), np.array([[4]], np.int32)))
        """
    )
    proc = subprocess.run(
        [sys.executable, "-c", child],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONPATH": str(REPO)},
        check=False,
    )
    assert proc.returncode == 9, proc.stdout + proc.stderr
    (left,) = list(out.glob("det_*"))
    assert list(left.iterdir()) == []
    with pytest.raises(ContractError, match="미완료"):
        load_detections(left)
    with pytest.raises(ContractError, match=r"incomplete \(미완료\)"):
        detect_tags(fs, out, family="tag36h11", backend=_stub())
    assert left.is_dir()


def test_t119_an_input_changed_before_publication_is_refused(tmp_path, monkeypatch):
    """P10-T119 for det_: an image changed between its reading and the record's publication is
    exit 2 and nothing is published (the record would name bytes no longer there)."""
    fs = _stub_frameset(tmp_path)

    def editing(*a, **kw):
        def edit():
            with open(fs / "images" / "t.png", "ab") as f:
                f.write(b"\0")

        return real_publish_set(*a, **kw, _before_rehash=edit)

    monkeypatch.setattr(detect_mod, "publish_set", editing)
    with pytest.raises(ContractError, match="changed after it was read"):
        detect_tags(fs, tmp_path / "out", family="tag36h11", backend=_stub())
    assert not (tmp_path / "out").exists()


# ---------------------------------------------------------------- CLI surface, T120 help, T124


def test_tags_group_is_listed_and_imports_no_tag_code_at_startup():
    """``minegs ingest --help`` lists ``tags``; the help texts pass AD-25; importing the CLI
    imports neither ``minegs.tags`` nor cv2 (the viz and visual-real CI jobs have no cv2)."""
    for argv in (
        ("ingest", "--help"),
        ("ingest", "tags", "--help"),
        ("ingest", "tags", "detect", "--help"),
    ):
        res, text = run(*argv)
        assert res.exit_code == 0, text
        assert ranking_violations([res.output]) == []
    assert re.search(r"\btags\b", run("ingest", "--help")[0].output)
    assert "detect" in run("ingest", "tags", "--help")[0].output
    code = (
        "import sys\n"
        "import minegs.cli.main\n"
        "bad = [m for m in sys.modules if m.startswith(('minegs.tags', 'minegs.site', 'cv2'))]\n"
        "print(bad)\n"
        "sys.exit(1 if bad else 0)\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONPATH": str(REPO)},
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_detect_takes_no_overwrite_hash_diagnostic_or_threshold_option():
    """P10-T117 / §7.1: the options of ``ingest tags detect`` are exactly its four."""
    cmd = typer.main.get_command(app).commands["ingest"].commands["tags"].commands["detect"]
    assert sorted(p.name for p in cmd.params) == ["family", "ids", "out_root", "source_dir"]


@pytest.mark.parametrize(
    "extra, fragment",
    [
        (("--ids", "0-"), "is not an id or a range"),
        (("--ids", "a"), "is not an id or a range"),
        (("--ids", "05"), "is not an id or a range"),
        (("--ids", "5-3"), "runs backwards"),
        (("--ids", "0-600"), "ids 587–600 outside the tag36h11 dictionary"),
        (("--ids", "1,1"), "named twice"),
        (("--ids", "0-99999999"), "far outside"),
        (("--ids", ""), "give dictionary ids"),
    ],
)
def test_t124_bad_ids_are_exit_2_without_a_traceback(tmp_path, extra, fragment):
    """P10-T124 for detect's own argument: every malformed ``--ids`` is exit 2 naming it."""
    res, text = run(
        "ingest", "tags", "detect", tmp_path, "--family", "tag36h11", "--out-root",
        tmp_path / "out", *extra,
    )  # fmt: skip
    assert res.exit_code == 2, text
    assert fragment in text
    assert not (tmp_path / "out").exists()


def test_t124_a_broken_frameset_record_is_exit_2(cv2, tmp_path):
    """P10-T124: a frameset.json that is not JSON, or not a FrameSetRecord, is exit 2."""
    fs = _scene(cv2, tmp_path)
    (fs / "frameset.json").write_text("{not json", encoding="utf-8")
    detect_cli(fs, tmp_path / "out", code=2)
    (fs / "frameset.json").write_text('{"schema_version": "1.0"}', encoding="utf-8")
    detect_cli(fs, tmp_path / "out", code=2)
    (fs / "frameset.json").write_text("[]", encoding="utf-8")
    detect_cli(fs, tmp_path / "out", code=2)
    assert not (tmp_path / "out").exists()


def test_t124_an_image_pil_cannot_read_is_exit_2(cv2, tmp_path):
    """P10-T124: an image whose bytes do not decode, or a 16-bit image, is exit 2 (the frame
    set record is re-written to name the new bytes, as a careless edit would)."""
    from minegs.ingest.video.models import ImageEntry, images_digest, load_frameset

    fs = _scene(cv2, tmp_path)
    rec, _ = load_frameset(fs)
    (fs / "images" / "a.png").write_bytes(b"\x89PNG\r\n\x1a\n not a png")
    entries = [
        ImageEntry(name=e.name, sha256=ps.bsha((fs / "images" / e.name).read_bytes()))
        for e in rec.images
    ]
    rec = rec.model_copy(update={"images": entries, "images_sha256": images_digest(entries)})
    (fs / "frameset.json").write_text(rec.model_dump_json(indent=2), encoding="utf-8")
    assert "cannot be decoded" in detect_cli(fs, tmp_path / "out", code=2)
    from PIL import Image

    Image.fromarray(np.full((50, 60), 40000, np.uint16)).save(fs / "images" / "a.png")
    entries = [
        ImageEntry(name=e.name, sha256=ps.bsha((fs / "images" / e.name).read_bytes()))
        for e in rec.images
    ]
    rec = rec.model_copy(update={"images": entries, "images_sha256": images_digest(entries)})
    (fs / "frameset.json").write_text(rec.model_dump_json(indent=2), encoding="utf-8")
    assert "is not an 8-bit image" in detect_cli(fs, tmp_path / "out", code=2)
