"""``minegs ingest tags triangulate DET_DIR --sfm SFM_DIR --out-root DIR`` (docs/PHASE10_CONTRACT.md
§6.4, §6.5, §7.1, §8.1, §8.2, AD-2–AD-4, AD-14, TH2–TH4, Q47; P10-T13–T16, T22, T23, T26, T27,
T117–T124 for ``tags_``). The 360 preconditions are ``tests/test_phase10_rig360.py``.

The scenes are pose-consistent and synthetic (``tests/phase10_scene.py``): the SfM model holds the
true poses (``PoseSfm``) and the detections are those poses' exact projections of the 3-D tag
corners, given to ``tags detect`` through a stand-in backend keyed by each image's pixels (D7).
Frame sets are built from folders, never from a video file. No cv2.

Every CLI run asserts its exit code and that no traceback was printed (P10-T124).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import typer
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.publish import publish_set as real_publish_set
from minegs.eval.register.initial_alignment import load_targets_csv
from minegs.eval.register.target_frame import require_role_frame
from minegs.ingest.common.equirect import RingCropSpec
from minegs.ingest.video.models import FrameSetRecord, load_frameset
from minegs.ingest.video.sfm.run import run_sfm
from minegs.site.csvio import read_points_csv
from minegs.site.guard import minegs_strings
from minegs.site.records import TagSetRecord, load_tagset
from minegs.tags import colmap_text
from minegs.tags import tagset as tagset_mod
from minegs.tags.detect import detect_tags
from minegs.tags.tagset import centre_rule, triangulate_tags
from minegs.tags.triangulate import MAX_RMS_MRAD, Observation, triangulate_tag
from minegs.viz.wording import ranking_violations
from typer.testing import CliRunner

import phase10_scene as ps

REPO = Path(__file__).resolve().parents[1]
SFM_CSV = ("targets_SFM_INTERNAL.csv", "corners_SFM_INTERNAL.csv")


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


def tri(det: Path, sfm: Path, out: Path, *, code: int = 0) -> str:
    res, text = run("ingest", "tags", "triangulate", det, "--sfm", sfm, "--out-root", out)
    assert res.exit_code == code, text
    return text


def only_set(out: Path) -> Path:
    sets = sorted(out.glob("tags_*"))
    assert len(sets) == 1, sets
    return sets[0]


def tag(rec: TagSetRecord, tag_id: str):
    (t,) = [t for t in rec.tags if t.tag_id == tag_id]
    return t


def wall(root: Path, xs, tags, **kw) -> SimpleNamespace:
    root.mkdir(parents=True, exist_ok=True)
    return ps.wall_scene(root, xs, tags, **kw)


#: Three tags on the wall 4 units in front of four cameras spread 4 units: each seen by all.
XS4 = (-2.0, -0.7, 0.7, 2.0)
TAGS3 = {0: ps.wall_tag(-0.4, 0.2), 5: ps.wall_tag(0.3, -0.3), 12: ps.wall_tag(0.6, 0.4)}


# ---------------------------------------------------------------- TH2–TH4: P10-T13 … P10-T16


def test_accepted_tags_are_the_true_corners(tmp_path):
    """Exact poses and exact corners: every tag accepted, its corners and ``.ctr`` (the mean of
    the four, AD-4) at the true positions, sides 0.2, RMS ~ 0; diagnostics defined."""
    s = wall(tmp_path / "s", XS4, TAGS3)
    text = tri(s.det, s.sfm, tmp_path / "out")
    assert "accepted: 3 tags: T0, T5, T12" in text
    rec = load_tagset(only_set(tmp_path / "out")).record
    for n, X in TAGS3.items():
        t = tag(rec, f"T{n}")
        assert t.status == "accepted" and t.reasons == []
        assert (t.n_centres, t.n_observations) == (4, 16)
        got = np.array([t.corners.c0, t.corners.c1, t.corners.c2, t.corners.c3])
        np.testing.assert_allclose(got, X, atol=1e-9)
        np.testing.assert_allclose(t.ctr, X.mean(axis=0), atol=1e-9)
        assert t.rms_mrad < 1e-6 and t.rms_px < 1e-6 and t.max_obs_residual_mrad < 1e-6
        assert 20.0 <= t.max_angle_deg < 60.0
        assert all(
            v == pytest.approx(0.2, abs=1e-9)
            for v in t.side_lengths_m.model_dump(exclude={"null_reasons"}).values()
        )
        assert t.loo_ratio_max is not None and t.ctr_sigma_pred_mm > 0
        assert t.elevation_range_deg is None and t.null_reasons == {
            "elevation_range_deg": "not_360"
        }
    assert rec.frame == "SFM_INTERNAL" and rec.pose_source.kind == "colmap_sfm"
    assert rec.preconditions.pre360 is None and rec.preconditions.camera_model.models == ["PINHOLE"]


def test_t13_three_crops_of_one_parent_and_one_of_another_is_two_centres(tmp_path):
    """P10-T13: a tag seen in three crops of one panorama and one crop of another has two optical
    centres (TH2 counts panoramas, not images) and is ``too_few_centres``; a tag seen from four
    panoramas is accepted in the same set."""
    ring = RingCropSpec(n_yaw=8, fov_deg=90.0, pitches_deg=[0.0, 30.0], width=160, height=160)
    root = tmp_path / "s360"
    root.mkdir()
    fs = ps.pano_frameset(root, 4, ring)
    rec_fs, _ = load_frameset(fs)
    parents = {f"pano_{k:03d}.png": (np.eye(3), np.array([0.6 * k, 0.0, 0.0])) for k in range(4)}
    poses = ps.crop_poses(rec_fs.crops, parents)
    K = ring.K()
    tags = {1: ps.wall_tag(0.9, 0.4, side=0.4, y=1.3), 2: ps.wall_tag(0.3, 0.6, side=0.4, y=1.3)}
    quads = ps.visible_quads(poses, lambda _n: K, lambda _n: (160, 160), tags)

    def side(uv) -> float:
        return float(np.min(np.linalg.norm(uv - np.roll(uv, -1, axis=0), axis=1)))

    seen2 = {
        p: [
            n
            for n, items in quads.items()
            if n.endswith(p) and any(k == 2 and side(uv) > 21 for k, uv in items)
        ]
        for p in parents
    }
    keep = set(seen2["pano_000.png"][:3]) | set(seen2["pano_002.png"][:1])
    assert len(keep) == 4
    for n in quads:
        quads[n] = [(k, uv) for k, uv in quads[n] if k != 2 or n in keep]
    det = detect_tags(
        fs, root / "det", family="tag36h11", backend=ps.SceneBackend(fs / "images", quads)
    )
    _, sfm = run_sfm(fs, root / "sfm", executor=ps.PoseSfm(poses))
    tri(det.published.directory, sfm, tmp_path / "out")
    rec = load_tagset(only_set(tmp_path / "out")).record
    t2 = tag(rec, "T2")
    assert (t2.status, t2.reasons) == ("rejected", ["too_few_centres"])
    assert (t2.n_centres, t2.n_observations) == (2, 16)
    assert t2.max_angle_deg >= 20.0 and t2.rms_mrad < 1e-3  # only TH2 fails
    t1 = tag(rec, "T1")
    assert t1.status == "accepted" and t1.n_centres == 4
    assert t1.elevation_range_deg is not None and t1.elevation_range_deg > 0
    np.testing.assert_allclose(t1.ctr, tags[1].mean(axis=0), atol=1e-6)


def test_t14_two_wide_video_frames_are_refused_and_no_tag_is_exit_0(tmp_path):
    """P10-T14: a tag seen only in two video frames 53° apart is rejected (k = 2,
    ``too_few_centres``). With no tag accepted the run still exits 0 with tags.json, every tag
    and its reasons, and no CSV (§7.1 "받은 태그 ≥ 1 일 때", D9)."""
    s = wall(
        tmp_path / "s", (-2.0, 0.0, 2.0), {3: ps.wall_tag(0.0, 0.0)}, kind="video", see={3: [0, 2]}
    )
    text = tri(s.det, s.sfm, tmp_path / "out")
    assert "accepted: 0 tags: none" in text and "outputs: none" in text
    assert "T3: too_few_centres (seen from 2 optical centres, needs 3)" in text
    d = only_set(tmp_path / "out")
    assert sorted(p.name for p in d.iterdir()) == ["tags.json"]
    rec = load_tagset(d).record
    t3 = tag(rec, "T3")
    assert (t3.status, t3.reasons, t3.n_centres) == ("rejected", ["too_few_centres"], 2)
    assert t3.max_angle_deg == pytest.approx(2 * np.degrees(np.arctan(0.5)), abs=1e-6)
    assert rec.outputs == [] and rec.members == []


def test_t15_three_centres_over_15_degrees(tmp_path):
    """P10-T15: three optical centres spanning 15° is ``intersection_angle_below_min`` (TH3 20°;
    the directive's 5° would accept it)."""
    x = 4.0 * np.tan(np.radians(7.5))
    s = wall(tmp_path / "s", (-x, 0.0, x), {4: ps.wall_tag(0.0, 0.0)})
    text = tri(s.det, s.sfm, tmp_path / "out")
    assert "intersection_angle_below_min (max angle 15 deg, needs 20)" in text
    t = tag(load_tagset(only_set(tmp_path / "out")).record, "T4")
    assert (t.status, t.reasons, t.n_centres) == ("rejected", ["intersection_angle_below_min"], 3)
    assert t.max_angle_deg == pytest.approx(15.0, abs=1e-6)


def test_t16_two_tags_merged_into_one_id_fail_rms(tmp_path):
    """P10-T16: observations of two tags 0.1 apart given one id: RMS ≥ 7.7 mrad,
    ``reprojection_rms_exceeded`` with "id 중복 또는 자세 불일치 의심"; the true tag in the same
    set is accepted."""
    root = tmp_path / "s"
    s = wall(
        root,
        (-1.5, -0.5, 0.5, 1.5),
        {7: ps.wall_tag(0.0, 0.3, y=2.5), 8: ps.wall_tag(-0.6, -0.2, y=2.5)},
        see={7: [0, 1]},
    )
    # The same id printed twice, 0.1 apart: cameras 2 and 3 see the second print.
    other = ps.visible_quads(
        s.poses, lambda _n: s.K, lambda _n: (960, 720), {7: ps.wall_tag(0.1, 0.3, y=2.5)}
    )
    quads = {n: s.quads[n] + (other[n] if i in (2, 3) else []) for i, n in enumerate(s.names)}
    det = detect_tags(
        s.fs, root / "det2", family="tag36h11", backend=ps.SceneBackend(s.fs / "images", quads)
    )
    text = tri(det.published.directory, s.sfm, tmp_path / "out")
    assert "id 중복 또는 자세 불일치 의심" in text
    rec = load_tagset(only_set(tmp_path / "out")).record
    t7 = tag(rec, "T7")
    assert (t7.status, t7.reasons, t7.n_centres) == ("rejected", ["reprojection_rms_exceeded"], 4)
    assert t7.rms_mrad >= 7.7 and t7.max_angle_deg >= 20.0
    assert tag(rec, "T8").status == "accepted"


def test_th4_rms_is_recomputed_from_the_recorded_corners():
    """AD-2/TH4 by value: ``rms_mrad = 1000·sqrt(Σ|r|²/f²/N_obs)`` with N_obs every corner
    observation (4 per image), |r| the 2-D pixel residual, f = sqrt(fx·fy) of that camera and no
    degrees-of-freedom correction; ``rms_px`` and ``max_obs_residual_mrad`` beside it. Recomputed
    here with an independent projection of the recorded corners through each camera's K and pose,
    with fx ≠ fy and noisy corners, so a normalisation by images or f = fx changes the value."""
    rng = np.random.default_rng(7)
    X = ps.wall_tag(0.1, 0.2)  # 4 × 3, the wall 4 units in front
    cams = []
    for n, (x, fx, fy) in enumerate(
        [(-1.5, 900.0, 700.0), (-0.5, 800.0, 800.0), (0.5, 640.0, 960.0), (1.5, 1000.0, 850.0)]
    ):
        K = np.array([[fx, 0.0, 480.0 + 3 * n], [0.0, fy, 360.0 - 2 * n], [0.0, 0.0, 1.0]])
        R = ps.look_y().T  # cam_from_world (R_LOOK_Y is world_from_cam)
        C = np.array([x, 0.0, 0.1 * n])
        cams.append((f"img{n}.png", K, R, -R @ C, C))

    def project(K, R, t, P):
        pc = R @ P + t
        return np.array([K[0, 0] * pc[0] / pc[2] + K[0, 2], K[1, 1] * pc[1] / pc[2] + K[1, 2]])

    obs = [
        Observation(
            name,
            name,
            K,
            R,
            t,
            np.array([project(K, R, t, P) for P in X]) + rng.normal(0, 0.5, (4, 2)),
        )
        for name, K, R, t, _ in cams
    ]
    entry = triangulate_tag("T3", obs, {name: C for name, *_, C in cams}, None)
    corners = [np.array(entry["corners"][c]) for c in ("c0", "c1", "c2", "c3")]
    sq_mrad, sq_px, worst = 0.0, 0.0, 0.0
    for (_, K, R, t, _), o in zip(cams, obs, strict=True):
        f2 = K[0, 0] * K[1, 1]
        for j, P in enumerate(corners):
            r2 = float(np.sum((project(K, R, t, P) - o.uv[j]) ** 2))
            sq_px += r2
            sq_mrad += r2 / f2
            worst = max(worst, 1000.0 * np.sqrt(r2 / f2))
    n_obs = 4 * len(cams)
    assert entry["n_observations"] == n_obs
    assert entry["rms_mrad"] == pytest.approx(1000.0 * np.sqrt(sq_mrad / n_obs), rel=1e-12)
    assert entry["rms_px"] == pytest.approx(np.sqrt(sq_px / n_obs), rel=1e-12)
    assert entry["max_obs_residual_mrad"] == pytest.approx(worst, rel=1e-12)
    # The corner noise makes the value non-trivial; it stays under the TH4 limit.
    assert 0.1 < entry["rms_mrad"] < MAX_RMS_MRAD


def test_a_tag_seen_only_in_unregistered_images_stays_with_its_reason(tmp_path):
    """A tag whose detections are all in images the SfM did not register is kept in tags[] with
    no observation (``too_few_centres``, every undefined value null with that reason), never
    dropped silently; one seen from one centre likewise."""
    tags = {**TAGS3, 9: ps.wall_tag(-0.8, -0.4), 10: ps.wall_tag(0.9, -0.4)}
    s = wall(tmp_path / "s", XS4, tags, see={9: [3], 10: [1]}, unregistered=["img_03.png"])
    tri(s.det, s.sfm, tmp_path / "out")
    rec = load_tagset(only_set(tmp_path / "out")).record
    t9, t10 = tag(rec, "T9"), tag(rec, "T10")
    assert (t9.n_centres, t9.n_observations, t9.reasons) == (0, 0, ["too_few_centres"])
    assert (t10.n_centres, t10.n_observations, t10.reasons) == (1, 4, ["too_few_centres"])
    for t in (t9, t10):
        assert t.ctr is None and t.corners is None and t.rms_mrad is None
        assert t.null_reasons["ctr"] == "too_few_centres"
        assert t.null_reasons["elevation_range_deg"] == "not_360"
    assert [t.tag_id for t in rec.tags] == ["T0", "T5", "T9", "T10", "T12"]


# ---------------------------------------------------------------- P10-T22, P10-T23


@pytest.mark.parametrize("model", ["SIMPLE_RADIAL", "OPENCV"])
def test_t22_distorted_camera_models_are_refused(tmp_path, model):
    """P10-T22: an SfM camera SIMPLE_RADIAL or OPENCV is exit 2 ``camera_model_not_pinhole``
    (its distortion is never ignored); nothing is written."""
    s = wall(tmp_path / "s", XS4, TAGS3, model=model)
    text = tri(s.det, s.sfm, tmp_path / "out", code=2)
    assert "camera_model_not_pinhole" in text and f"camera 1 {model}" in text
    assert not (tmp_path / "out").exists()


def test_simple_pinhole_is_accepted(tmp_path):
    s = wall(tmp_path / "s", XS4, TAGS3, model="SIMPLE_PINHOLE")
    tri(s.det, s.sfm, tmp_path / "out")
    rec = load_tagset(only_set(tmp_path / "out")).record
    assert rec.preconditions.camera_model.models == ["SIMPLE_PINHOLE"]
    assert all(t.status == "accepted" for t in rec.tags)


def test_t23_image_size_differs_from_camera(tmp_path):
    """P10-T23: a detection image whose size is not its camera's (cameras.txt) is exit 2."""

    def taller(model) -> None:
        for cam in model.cameras.values():
            cam.height += 2

    s = wall(tmp_path / "s", XS4, TAGS3, edit=taller)
    text = tri(s.det, s.sfm, tmp_path / "out", code=2)
    assert (
        "differ in size from their camera" in text
        and "img_00.png 960x720 (camera 1 960x722)" in text
    )
    assert not (tmp_path / "out").exists()


# ---------------------------------------------------------------- P10-T26: the CSVs


def test_t26_targets_csv_ctr_only_frame_column_repr_float(tmp_path):
    """P10-T26: ``targets_SFM_INTERNAL.csv`` holds the ``.ctr`` of the accepted tags only, in tag
    order, with the frame column and ``repr(float)`` values; ``load_targets_csv`` reads back
    exactly tags.json's values; ``corners_SFM_INTERNAL.csv`` holds their c0..c3; a rejected tag is
    in neither; tags.json binds both by sha256; eval register's frame check takes the targets."""
    tags = {**TAGS3, 2: ps.wall_tag(-0.1, -0.45)}
    s = wall(tmp_path / "s", XS4, tags, see={2: [0, 1]})
    tri(s.det, s.sfm, tmp_path / "out")
    d = only_set(tmp_path / "out")
    rec = load_tagset(d).record
    acc = [t for t in rec.tags if t.status == "accepted"]
    assert [t.tag_id for t in acc] == ["T0", "T5", "T12"] and tag(rec, "T2").status == "rejected"
    targets = (d / SFM_CSV[0]).read_text(encoding="utf-8")
    lines = targets.split("\n")
    assert lines[0] == "id,x,y,z,frame" and lines[-1] == "" and "\r" not in targets
    assert [ln.split(",")[0] for ln in lines[1:-1]] == ["T0.ctr", "T5.ctr", "T12.ctr"]
    for ln, t in zip(lines[1:-1], acc, strict=True):
        assert ln == f"{t.tag_id}.ctr,{t.ctr[0]!r},{t.ctr[1]!r},{t.ctr[2]!r},SFM_INTERNAL"
        assert "np.float64" not in ln
    loaded = load_targets_csv(d / SFM_CSV[0])
    assert list(loaded) == [f"{t.tag_id}.ctr" for t in acc]
    for t in acc:
        assert tuple(float(v) for v in loaded[f"{t.tag_id}.ctr"]) == t.ctr  # bit for bit
    corners = read_points_csv(d / SFM_CSV[1], frame="SFM_INTERNAL", kind="corner")
    assert list(corners) == [f"{t.tag_id}.c{k}" for t in acc for k in range(4)]
    for t in acc:
        for k in range(4):
            assert corners[f"{t.tag_id}.c{k}"] == getattr(t.corners, f"c{k}")
    assert require_role_frame(d / SFM_CSV[0], "targets") == "SFM_INTERNAL"
    assert {o.file: (o.sha256, o.point_kind, o.n_rows) for o in rec.outputs} == {
        SFM_CSV[0]: (ps.bsha((d / SFM_CSV[0]).read_bytes()), "ctr", 3),
        SFM_CSV[1]: (ps.bsha((d / SFM_CSV[1]).read_bytes()), "corner", 12),
    }
    assert rec.member_shas() == {o.file: o.sha256 for o in rec.outputs}


# ---------------------------------------------------------------- P10-T27, binding (§8.2, D6)


def test_t27_sfm_inside_a_phase9_workdir_is_refused(tmp_path):
    """P10-T27 (SfM part) and AD-26: an SfM inside a Phase 9 visual WORKDIR (a complete visual
    run, or one that holds only the write lock), an SfM inside a Phase 8 export tree, and a
    detection record whose frame set now lies in a WORKDIR are exit 2, nothing written."""
    from visual_fakes import build_visual_run

    s = wall(tmp_path / "s", XS4, TAGS3)
    workdir, _visual, _rec = build_visual_run(tmp_path / "v")
    text = tri(s.det, workdir / "sfm", tmp_path / "out", code=2)
    assert "phase9_visual_workdir" in text and "SFM_DIR" in text
    stopped = tmp_path / "stopped"
    shutil.copytree(s.sfm, stopped / "sfm")
    (stopped / ".minegs-write.lock").write_bytes(b"")
    assert "phase9_visual_workdir" in tri(s.det, stopped / "sfm", tmp_path / "out", code=2)
    exported = tmp_path / "exported"
    shutil.copytree(s.sfm, exported / "sfm")
    (exported / "export.json").write_text("{}\n", encoding="utf-8")
    assert "Phase 8/9 output tree" in tri(s.det, exported / "sfm", tmp_path / "out", code=2)
    assert not (tmp_path / "out").exists()
    tri(s.det, s.sfm, tmp_path / "out")  # the same inputs outside are triangulated
    (s.fs / ".minegs-write.lock").write_bytes(b"")
    text = tri(s.det, s.sfm, tmp_path / "out2", code=2)
    assert "phase9_visual_workdir" in text and "the detections' frame set" in text
    assert not (tmp_path / "out2").exists()


def test_detection_and_sfm_of_different_frame_sets_are_refused(tmp_path):
    """§8.2: the detections, their frame set and the SfM must name one frame set: an SfM of
    another frame set, a frame set replaced at the detections' path, and an SfM model edited
    after its record are exit 2, nothing written."""
    a = wall(tmp_path / "a", XS4, TAGS3)
    b = wall(tmp_path / "b", XS4, TAGS3)
    assert "different frame sets" in tri(a.det, b.sfm, tmp_path / "out", code=2)

    moved = tmp_path / "moved"
    shutil.copytree(tmp_path / "a", moved)
    shutil.rmtree(a.fs)
    shutil.copytree(b.fs, a.fs)  # another frame set where the detections' one was
    assert "is not the one the detections were made from" in tri(
        moved / "det" / a.det.name, moved / "sfm", tmp_path / "out", code=2
    )
    shutil.rmtree(a.fs)
    shutil.copytree(moved / "fs", a.fs)
    with open(moved / "sfm" / "sparse" / "0" / "images.txt", "a", encoding="utf-8") as fh:
        fh.write("# edited\n")
    assert "hashes to" in tri(moved / "det" / a.det.name, moved / "sfm", tmp_path / "out", code=2)
    assert not (tmp_path / "out").exists()


def test_the_frame_set_is_checked_again_before_triangulation(tmp_path):
    """The frame set is re-read through ``check_frameset`` (P10-T11's rule on the triangulate
    side): an image edited after the detections, or an image file its record does not name in
    ``images/``, is exit 2 before anything is computed or written."""
    s = wall(tmp_path / "s", XS4, TAGS3)
    extra = s.fs / "images" / "stowaway.png"
    shutil.copy(s.fs / "images" / "img_00.png", extra)
    assert "not in the record" in tri(s.det, s.sfm, tmp_path / "out", code=2)
    extra.unlink()
    with open(s.fs / "images" / "img_02.png", "ab") as fh:
        fh.write(b"\0")
    assert "hashes to" in tri(s.det, s.sfm, tmp_path / "out", code=2)
    assert not (tmp_path / "out").exists()


def test_a_relative_frame_set_path_is_read_from_the_folder_detect_ran_in(tmp_path, monkeypatch):
    """D6 (PQ3): the frame set is found as ``tags detect`` was given it. A relative SOURCE_DIR
    works from the same folder and is refused from another, with the advice."""
    s = wall(tmp_path / "s", XS4, TAGS3)
    monkeypatch.chdir(tmp_path / "s")
    det = detect_tags(
        "fs", "rel", family="tag36h11", backend=ps.SceneBackend(s.fs / "images", s.quads)
    ).published.directory
    tri(det, s.sfm, tmp_path / "out")
    rec = load_tagset(only_set(tmp_path / "out")).record
    assert [(i.role, i.path_as_given) for i in rec.inputs] == [
        ("detections", str(det)),
        ("sfm", str(s.sfm)),
        ("sfm_model", os.path.join(str(s.sfm), "sparse/0")),
        ("frameset", "fs"),
    ]
    monkeypatch.chdir(tmp_path)
    text = tri(tmp_path / "s" / det, s.sfm, tmp_path / "out2", code=2)
    assert "('fs', as `tags detect` was given it) is not a frame set from" in text
    assert "give `tags detect` an absolute path" in text


def test_detections_of_a_0c_dataset_are_not_triangulated_with_sfm(tmp_path, dataset_small):
    """§7.1: detections of a 0C dataset are triangulated with that dataset's poses
    (``--e57-dataset``, M1b), not with --sfm: exit 2 naming it."""
    ds = tmp_path / "dataset"
    shutil.copytree(dataset_small.dataset_dir, ds)
    det = detect_tags(ds, tmp_path / "det", family="tag36h11", backend=ps.StubBackend("none"))
    s = wall(tmp_path / "s", XS4, TAGS3)
    text = tri(det.published.directory, s.sfm, tmp_path / "out", code=2)
    assert "0C dataset" in text and "--e57-dataset" in text and "M1b" in text


# ---------------------------------------------------------------- Q47: the frame-set kinds


def test_a_kind_not_enumerated_is_refused():
    """Q47 (fail closed): video and image_set have an optical centre per image, video360 one per
    panorama; a kind the command does not list is refused, never sent down the video rules."""

    def rec(kind: str) -> FrameSetRecord:
        return FrameSetRecord.model_construct(kind=kind, frameset_id="frameset_x")

    assert centre_rule(rec("video")) == "image" and centre_rule(rec("image_set")) == "image"
    assert centre_rule(rec("video360")) == "parent"
    with pytest.raises(ContractError, match=r"kind 'not_a_kind' is not one .*Q47"):
        centre_rule(rec("not_a_kind"))


# ---------------------------------------------------------------- T117–T124 for tags_


def _strings_and_nulls(data):
    """Every null of a record must be named in its object's null_reasons (§6.0)."""
    if isinstance(data, dict):
        reasons = data.get("null_reasons", {})
        for k, v in data.items():
            if v is None:
                assert k in reasons, (k, data)
            _strings_and_nulls(v)
    elif isinstance(data, list):
        for v in data:
            _strings_and_nulls(v)


def test_triangulate_outputs_pass_ranking_and_write_once(tmp_path):
    """P10-T117: a rerun, an empty ``tags_<id>/`` and a rerun after a non-id input changed (a frame
    set image) are exit 2 "already computed" before anything is read; bytes and mtime unchanged.
    P10-T120: record strings, CSVs and console pass AD-25. P10-T122: no NaN/Infinity token, every
    null with its reason (a rejected tag's undefined values). P10-T123: no maturity field, no G2
    with PASS, ``contract`` exactly its two keys."""
    tags = {**TAGS3, 9: ps.wall_tag(-0.8, -0.4)}
    s = wall(tmp_path / "s", XS4, tags, see={9: [3]})
    out = tmp_path / "out"
    first = tri(s.det, s.sfm, out)
    d = only_set(out)
    rec_file = d / "tags.json"
    before = (rec_file.read_bytes(), rec_file.stat().st_mtime_ns)
    assert "already computed at" in tri(s.det, s.sfm, out, code=2)
    empty = tmp_path / "out_empty"
    (empty / d.name).mkdir(parents=True)
    assert "already computed at" in tri(s.det, s.sfm, empty, code=2)
    assert list((empty / d.name).iterdir()) == []
    with open(s.fs / "images" / "img_00.png", "ab") as fh:
        fh.write(b"\0")  # not an id input: the refusal comes before the frame set is read
    text = tri(s.det, s.sfm, out, code=2)
    assert "already computed at" in text and "hashes to" not in text
    assert (rec_file.read_bytes(), rec_file.stat().st_mtime_ns) == before

    raw = rec_file.read_text(encoding="utf-8")
    assert "NaN" not in raw and "Infinity" not in raw
    data = json.loads(raw)
    _strings_and_nulls(data)
    t9 = next(t for t in data["tags"] if t["tag_id"] == "T9")
    assert t9["rms_mrad"] is None and t9["null_reasons"]["rms_mrad"] == "too_few_centres"
    assert ranking_violations(minegs_strings(data, TagSetRecord.VERBATIM_KEYS)) == []
    assert ranking_violations([first]) == []
    for name in SFM_CSV:
        assert ranking_violations([(d / name).read_text(encoding="utf-8")]) == []
    assert data["contract"] == {
        "document": "docs/PHASE10_CONTRACT.md",
        "thresholds_id": "phase10-m0",
    }
    assert not re.search(r"maturity|g1_|g2_|validated", raw, re.IGNORECASE)
    assert not ("G2" in raw and "PASS" in raw)
    assert data["thresholds"] == {
        "thresholds_id": "phase10-m0",
        "min_centres": 3,
        "min_angle_deg": 20.0,
        "max_rms_mrad": 4.0,
        "min_side_px": 20,
        "max_k_deviation": 1e-6,
        "min_view_completeness": 0.9,
        "max_parent_spread": 0.05,
        "max_rot_disagreement_deg": 0.5,
        "max_source_abs_m": 4096.0,
    }


def test_a_ranking_word_in_a_console_template_is_a_bug(tmp_path, monkeypatch):
    """P10-T120: a fixed console template holding 'best' raises AssertionError (a bug)."""
    s = wall(tmp_path / "s", XS4, TAGS3)
    monkeypatch.setitem(tagset_mod.TEMPLATES, "wrote", "tags triangulate: best set at {directory}")
    with pytest.raises(AssertionError, match="best"):
        triangulate_tags(s.det, s.sfm, tmp_path / "out")


def test_t118_a_recordless_detection_directory_is_incomplete(tmp_path):
    """P10-T118 (consumer half): a ``det_`` directory without tag_detections.json (a run that
    never finished) is exit 2 naming it 미완료; nothing is read or written, nothing deleted."""
    s = wall(tmp_path / "s", XS4, TAGS3)
    left = tmp_path / "left" / s.det.name
    left.mkdir(parents=True)
    text = tri(left, s.sfm, tmp_path / "out", code=2)
    assert "incomplete (미완료)" in text and "tag_detections.json" in text
    assert left.is_dir() and not (tmp_path / "out").exists()


def test_t118_an_exception_while_publishing_leaves_nothing(tmp_path, monkeypatch):
    """P10-T118 (a) for tags_: an exception after the CSVs and before the record leaves no record,
    no CSV and no directory."""

    def failing(*a, **kw):
        def boom():
            raise RuntimeError("injected")

        return real_publish_set(*a, **kw, _before_rehash=boom)

    s = wall(tmp_path / "s", XS4, TAGS3)
    monkeypatch.setattr(tagset_mod, "publish_set", failing)
    with pytest.raises(RuntimeError, match="injected"):
        triangulate_tags(s.det, s.sfm, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_t119_an_input_changed_before_publication_is_refused(tmp_path, monkeypatch):
    """P10-T119 for tags_: the SfM model or a frame set image changed between their reading and
    the record's publication is exit 2 and nothing is published."""

    def editing(path: Path):
        def wrapper(*a, **kw):
            def edit():
                with open(path, "ab") as fh:
                    fh.write(b"\n")

            return real_publish_set(*a, **kw, _before_rehash=edit)

        return wrapper

    for i, which in enumerate(("model", "image")):
        s = wall(tmp_path / f"s{i}", XS4, TAGS3)
        path = (
            s.sfm / "sparse" / "0" / "points3D.txt"
            if which == "model"
            else s.fs / "images" / "img_01.png"
        )
        monkeypatch.setattr(tagset_mod, "publish_set", editing(path))
        with pytest.raises(ContractError, match="changed after it was read"):
            triangulate_tags(s.det, s.sfm, tmp_path / f"out{i}")
        assert not (tmp_path / f"out{i}").exists()


def test_triangulate_cli_surface_help_and_no_cv2(tmp_path, monkeypatch):
    """§7.1: the options are exactly DET_DIR, --sfm, --e57-dataset and --out-root (no --overwrite,
    --no-hash, --diagnostic or threshold override, no frame option); the help passes AD-25; the
    command needs no OpenCV (never exit 4) and importing it imports none."""
    cmd = typer.main.get_command(app).commands["ingest"].commands["tags"].commands["triangulate"]
    assert sorted(p.name for p in cmd.params) == ["det_dir", "e57_dataset", "out_root", "sfm"]
    for argv in (("ingest", "tags", "--help"), ("ingest", "tags", "triangulate", "--help")):
        res, text = run(*argv)
        assert res.exit_code == 0, text
        assert ranking_violations([res.output]) == []
    assert "triangulate" in run("ingest", "tags", "--help")[0].output
    s = wall(tmp_path / "s", XS4, TAGS3)
    monkeypatch.setitem(sys.modules, "cv2", None)
    tri(s.det, s.sfm, tmp_path / "out")
    code = (
        "import sys\n"
        "import minegs.tags.tagset, minegs.tags.rig360, minegs.tags.triangulate, "
        "minegs.tags.colmap_text, minegs.cli.main\n"
        "print('cv2' in sys.modules)\n"
    )
    res = subprocess.run(
        [sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, encoding="utf-8",
        timeout=120, check=False,
    )  # fmt: skip
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == "False"


@pytest.mark.parametrize("damage", ["no_det_dir", "no_sfm_json", "sfm_not_json", "det_not_json"])
def test_t124_broken_inputs_are_exit_2(tmp_path, damage):
    """P10-T124: a missing DET_DIR, an SFM_DIR without sfm.json, an sfm.json or a
    tag_detections.json that is not JSON: exit 2, no traceback, nothing written."""
    s = wall(tmp_path / "s", XS4, TAGS3)
    det, sfm = s.det, s.sfm
    if damage == "no_det_dir":
        det = tmp_path / "missing"
    elif damage == "no_sfm_json":
        (sfm / "sfm.json").unlink()
    elif damage == "sfm_not_json":
        (sfm / "sfm.json").write_text("{not json", encoding="utf-8")
    else:
        (det / "tag_detections.json").write_text("{not json", encoding="utf-8")
    text = tri(det, sfm, tmp_path / "out", code=2)
    fragment = {
        "no_det_dir": "is not a directory",
        "no_sfm_json": "no sfm.json",
        "sfm_not_json": "not readable as SfmRecord",
        "det_not_json": "not a readable TagDetectionRecord",
    }[damage]
    assert fragment in text
    assert not (tmp_path / "out").exists()


# ---------------------------------------------------------------- the COLMAP text reader (D11)


def test_text_model_reads_what_read_model_reads(tmp_path):
    """The cameras.txt/images.txt reader gives the poses ``colmap_io.read_model`` gives, with and
    without POINTS2D lines, and never opens rigs.txt or frames.txt."""
    from minegs.ingest.common.colmap_io import read_model

    from visual_fakes import StandInSfm

    s = wall(tmp_path / "s", XS4, TAGS3)
    _, sfm = run_sfm(
        s.fs, tmp_path / "standin", executor=StandInSfm(points=40, frames="rig_config")
    )
    for model_dir in (sfm / "sparse" / "0", s.sfm / "sparse" / "0"):
        ref = read_model(model_dir)
        got = colmap_text.read_text_model(model_dir)
        assert sorted(got.images) == sorted(ref.images)
        for iid, im in ref.images.items():
            g = got.images[iid]
            assert (g.name, g.camera_id) == (im.name, im.camera_id)
            np.testing.assert_array_equal(g.qvec, im.qvec)
            np.testing.assert_array_equal(g.tvec, im.tvec)
        assert {c: (m.model, m.width, m.height, m.params) for c, m in got.cameras.items()} == {
            c: (m.model, m.width, m.height, m.params) for c, m in ref.cameras.items()
        }


@pytest.mark.parametrize(
    "file, text, fragment",
    [
        ("cameras.txt", "1 PINHOLE 640 480 600 600 320\n", "has 3 parameters, not 4"),
        ("cameras.txt", "1 PINHOLE 640 x 600 600 320 240\n", "height 'x' is not an integer"),
        ("cameras.txt", "1 PINHOLE 640 480 nan 600 320 240\n", "is not a finite number"),
        ("cameras.txt", "1 PINHOLE 640\n", "a camera line is"),
        ("images.txt", "1 1 0 0 0 0 0 0 1\n\n", "an image line is"),
        ("images.txt", "1 0 0 0 0 0 0 0 1 a.png\n\n", "has no valid rotation"),
        ("images.txt", "1 1 0 0 0 0 0 0 2 a.png\n\n", "names camera 2"),
        ("images.txt", "1 1 0 0 0 0 0 0 1 a.png\n\n2 1 0 0 0 0 0 0 1 a.png\n\n", "appears twice"),
    ],
)
def test_t124_a_broken_text_model_is_a_contract_error(tmp_path, file, text, fragment):
    """P10-T124: every defect of cameras.txt or images.txt is a ContractError naming the file
    and line (exit 2), never the IndexError/ValueError of a bare parse (exit 1)."""
    d = tmp_path / "model"
    d.mkdir()
    (d / "cameras.txt").write_text("1 PINHOLE 640 480 600 600 320 240\n", encoding="utf-8")
    (d / "images.txt").write_text("1 1 0 0 0 0 0 0 1 a.png\n\n", encoding="utf-8")
    (d / file).write_text(text, encoding="utf-8")
    with pytest.raises(ContractError, match=re.escape(fragment)) as e:
        colmap_text.read_text_model(d)
    assert file in str(e.value)
