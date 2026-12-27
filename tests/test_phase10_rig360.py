"""The 360 preconditions of ``minegs ingest tags triangulate --sfm`` (docs/PHASE10_CONTRACT.md
§8.2, TH7–TH10, §13.6 TH10 record, Q3 (a), Q49 (a), Q51 (a); P10-T17–T20, P10-T125, P10-T126).

Synthetic ``video360`` frame sets are cut from panorama **folders** (never a video file) with two
pitch rows, so the CropRecord yaw *and* pitch enter TH10. The SfM models come from two
substituted executors: ``StandInSfm`` (``tests/visual_fakes.py``, unchanged), which places the
crops by the rig config as COLMAP's rig binding does, and ``PoseSfm`` (``tests/phase10_scene.py``),
which writes chosen poses (crop centre offsets and rotations for a rig that is not rigid). The
detection records hold no detection (a stand-in backend, D7), which is all the preconditions need
(they read images.txt, cameras.txt and the CropRecords only). No cv2.

Every CLI run asserts its exit code and that no traceback was printed (P10-T124).
"""

from __future__ import annotations

import itertools
import json
import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.ingest.common.equirect import RingCropSpec
from minegs.ingest.video.models import load_frameset
from minegs.ingest.video.sfm.run import run_sfm
from minegs.site.records import load_tagset
from minegs.tags.detect import detect_tags
from minegs.tags.tagset import triangulate_tags
from typer.testing import CliRunner

import phase10_scene as ps
from visual_fakes import StandInSfm

RING = RingCropSpec(n_yaw=4, fov_deg=90.0, pitches_deg=[0.0, 30.0], width=32, height=32)
N_PANO = 5
STEP = 0.5
PANOS = [f"pano_{k:03d}.png" for k in range(N_PANO)]

#: Q51 (a): the one line, with every measured value and limit.
LINE = re.compile(
    r"360 preconditions \(TH7-TH10\): TH7 max \|K/K_crop - 1\| (?P<th7>\S+) \(limit 1e-06\); "
    r"TH8 min view completeness (?P<th8>\S+) \(limit 0\.9\); TH9 max panorama centre spread "
    r"(?P<th9>\S+) \(limit 0\.05\); TH10 rot_disagreement_deg p50 (?P<p50>\S+) p95 (?P<p95>\S+) "
    r"max (?P<max>\S+) \(limit 0\.5\); registered (?P<n_reg>\d+)/(?P<n_crops>\d+) crops, "
    r"(?P<n_par_reg>\d+)/(?P<n_par>\d+) panoramas; (?P<verdict>pass|refused)"
)


def _runner() -> CliRunner:
    try:
        return CliRunner(mix_stderr=False)
    except TypeError:
        return CliRunner()


def triangulate_cli(det: Path, sfm: Path, out: Path, *, code: int = 0) -> SimpleNamespace:
    res = _runner().invoke(
        app,
        ["ingest", "tags", "triangulate", str(det), "--sfm", str(sfm), "--out-root", str(out)],
        env={"COLUMNS": "400"},
    )
    err = res.stderr if res.stderr_bytes is not None else ""
    out_text = res.stdout
    assert "Traceback" not in res.output and "Traceback" not in err, res.output + err
    assert res.exit_code == code, res.output + err
    return SimpleNamespace(
        stdout=out_text, lines=out_text.splitlines(), err=" ".join(err.split()), res=res
    )


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    """Five panoramas STEP apart along x, cut into 8 crops each (two pitch rows), and a detection
    record of that frame set with no detection."""
    root = tmp_path_factory.mktemp("rig360")
    fs = ps.pano_frameset(root, N_PANO, RING, size=(64, 32))
    rec, _ = load_frameset(fs)
    det = detect_tags(fs, root / "det", family="tag36h11", backend=ps.StubBackend("none"))
    parents = {p: (np.eye(3), np.array([STEP * k, 0.0, 0.0])) for k, p in enumerate(PANOS)}
    return SimpleNamespace(
        fs=fs, rec=rec, crops=rec.crops, det=det.published.directory, parents=parents
    )


def sfm_dir(scene, tmp_path: Path, executor) -> Path:
    _, d = run_sfm(
        scene.fs, tmp_path / f"sfm_{len(list(tmp_path.glob('sfm_*')))}", executor=executor
    )
    return d


def pose_sfm(scene, tmp_path: Path, *, offsets=None, turns=None, **kw) -> Path:
    poses = ps.crop_poses(scene.crops, scene.parents, offsets=offsets, turns=turns)
    return sfm_dir(scene, tmp_path, ps.PoseSfm(poses, **kw))


def view_crops(scene, view: str) -> list[str]:
    return [c.name for c in scene.crops if c.view == view]


def number(text: str, pattern: str) -> float:
    m = re.search(pattern, text)
    assert m, (pattern, text)
    return float(m.group(1))


# ---------------------------------------------------------------- passing rigs, Q51 (a)


def test_a_rig_bound_stand_in_passes_and_its_line_comes_first(scene, tmp_path):
    """A rig-consistent stand-in 360 SfM (crops placed by the rig config, as COLMAP binds them)
    passes TH7–TH10, with the measured values on the first line of the output (Q51 (a)); a
    detection record with no detection still writes tags.json with no tag and no CSV, exit 0
    (§7.1, D9)."""
    sfm = sfm_dir(scene, tmp_path, StandInSfm())
    run = triangulate_cli(scene.det, sfm, tmp_path / "out")
    m = LINE.fullmatch(run.lines[0])
    assert m, run.lines[0]
    assert m["verdict"] == "pass"
    assert (
        float(m["th7"]) < 1e-12 and float(m["th8"]) == 1.0
    )  # the text model rounds K to 10 digits
    assert float(m["th9"]) < 1e-6 and float(m["max"]) < 1e-6
    assert (m["n_reg"], m["n_crops"], m["n_par_reg"], m["n_par"]) == ("40", "40", "5", "5")
    assert run.lines[1].startswith("tags triangulate: wrote ")
    (out,) = (tmp_path / "out").glob("tags_*")
    assert sorted(p.name for p in out.iterdir()) == ["tags.json"]
    rec = load_tagset(out).record
    pre = rec.preconditions.pre360
    assert rec.tags == [] and rec.outputs == []
    assert pre.verdict == "pass" and pre.unregistered_parents == []
    assert [k.image for k in pre.k_check] == [c.name for c in scene.crops]
    assert pre.completeness == {v: (5, 5) for v in dict.fromkeys(c.view for c in scene.crops)}
    assert pre.spread.median_step == pytest.approx(9.0 / 4)  # the stand-in's 5 centres in 9 units
    assert pre.rot_disagreement_deg.max < 1e-6
    assert set(pre.rot_pairwise_max_deg) == set(PANOS)
    assert (
        pre.pano_convention
        == json.loads((scene.fs / "frameset.json").read_text("utf-8"))["pano_convention"]
    )


def test_a_rigid_ring_with_chosen_poses_passes(scene, tmp_path):
    """The same judgement from poses written directly: R_world_from_cam = R_world_from_pano ·
    R_pano_from_cam(yaw, pitch); a whole panorama left unregistered is named, not dropped, and
    does not fail TH8 (every view loses one crop)."""
    gone = [c.name for c in scene.crops if c.parent_frame == PANOS[2]]
    sfm = pose_sfm(scene, tmp_path, unregistered=gone)
    run = triangulate_cli(scene.det, sfm, tmp_path / "out")
    m = LINE.fullmatch(run.lines[0])
    assert m and m["verdict"] == "pass", run.lines[0]
    assert (m["n_reg"], m["n_par_reg"]) == ("32", "4")
    pre = load_tagset(next((tmp_path / "out").glob("tags_*"))).record.preconditions.pre360
    assert pre.unregistered_parents == [PANOS[2]]
    assert all(v == (4, 4) for v in pre.completeness.values())
    assert pre.spread.median_step == pytest.approx(STEP)


# ---------------------------------------------------------------- P10-T17 … P10-T20


def test_t17_fy_drift_is_crop_intrinsics_drift(scene, tmp_path):
    """P10-T17: a rig-consistent stand-in SfM whose crop fy is × 0.6 is exit 2
    ``crop_intrinsics_drift`` with the measured 0.4 and the 1e-6 limit; nothing is written."""
    sfm = sfm_dir(scene, tmp_path, StandInSfm(crop_k_scale=(1.0, 0.6)))
    run = triangulate_cli(scene.det, sfm, tmp_path / "out", code=2)
    assert "crop_intrinsics_drift" in run.err
    assert number(run.err, r"TH7 max \|K/K_crop - 1\| = (\S+) \(limit 1e-06, at \S+ fy\)") == (
        pytest.approx(0.4)
    )
    assert LINE.fullmatch(run.lines[0])["verdict"] == "refused"
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("param", ["cx", "cy"])
def test_t17_principal_point_drift_is_crop_intrinsics_drift(scene, tmp_path, param):
    """P10-T17 beyond fy: TH7 judges fx, fy, cx and cy one by one, so one camera whose principal
    point is 1 px off (fx and fy exact) is exit 2 ``crop_intrinsics_drift`` naming that
    parameter, with the measured 1 px / c_crop; nothing is written."""
    index = {"cx": 2, "cy": 3}[param]

    def shift(model) -> None:
        model.cameras[min(model.cameras)].params[index] += 1.0

    run = triangulate_cli(
        scene.det, pose_sfm(scene, tmp_path, edit=shift), tmp_path / "out", code=2
    )
    assert "crop_intrinsics_drift" in run.err
    m = re.search(r"TH7 max \|K/K_crop - 1\| = (\S+) \(limit 1e-06, at (\S+) (\w+)\)", run.err)
    assert m and m[3] == param, run.err
    (crop,) = [c for c in scene.crops if c.name == m[2]]
    assert float(m[1]) == pytest.approx(1.0 / getattr(crop, param))
    assert LINE.fullmatch(run.lines[0])["verdict"] == "refused"
    assert not (tmp_path / "out").exists()


def test_t18_centre_offset_and_crop_rotation_are_rig_inconsistent(scene, tmp_path):
    """P10-T18: one crop's centre moved by 0.2 of the panorama step, or every crop turned by 2°
    on its own axis: each is exit 2 ``rig_inconsistent`` (TH9 resp. TH10), with the value."""
    crop = view_crops(scene, "p0y01")[2]
    sfm = pose_sfm(scene, tmp_path, offsets={crop: (0.0, 0.2 * STEP, 0.0)})
    run = triangulate_cli(scene.det, sfm, tmp_path / "out", code=2)
    assert "rig_inconsistent" in run.err and "view_stream_incomplete" not in run.err
    spread = number(run.err, r"TH9 max panorama centre spread = (\S+) \(limit 0\.05")
    assert spread == pytest.approx(0.2 * 7 / 8, rel=1e-3)  # 7/8 of the offset, over the step
    assert f"over the limit: {PANOS[2]} " in run.err

    rng = np.random.default_rng(18)
    turns = {c.name: ps.rot_axis(rng.normal(size=3), 2.0) for c in scene.crops}
    sfm = pose_sfm(scene, tmp_path, turns=turns)
    run = triangulate_cli(scene.det, sfm, tmp_path / "out", code=2)
    assert "rig_inconsistent" in run.err
    th10 = number(run.err, r"TH10 rot_disagreement_deg p50 \S+ p95 \S+ max (\S+) \(limit 0\.5")
    assert 0.5 < th10 <= 4.0 + 1e-6
    assert number(run.err, r"TH9 max panorama centre spread = (\S+) ") < 1e-6
    assert not (tmp_path / "out").exists()


def test_t19_unregistered_view_stream(scene, tmp_path):
    """P10-T19: every ``p0y02/…`` crop unregistered is exit 2 ``view_stream_incomplete`` naming
    the view and its 0/5."""
    sfm = sfm_dir(scene, tmp_path, StandInSfm(unregistered=view_crops(scene, "p0y02")))
    run = triangulate_cli(scene.det, sfm, tmp_path / "out", code=2)
    assert "view_stream_incomplete" in run.err
    assert "TH8 min view completeness = 0 (limit 0.9, view p0y02 0/5)" in run.err
    assert not (tmp_path / "out").exists()


def test_t20_frames_txt_is_never_read(scene, tmp_path):
    """P10-T20: images.txt as it is, frames.txt/rigs.txt replaced by 8-crop frames, or by bytes no
    COLMAP reader parses: the same verdict and the same bytes of ``preconditions``. (frames.txt and
    rigs.txt are outside ``model_sha256``; reading them would change the judgement or fail.)"""
    own = sfm_dir(scene, tmp_path, StandInSfm(frames="view_directory"))
    bound = sfm_dir(scene, tmp_path, StandInSfm(frames="rig_config"))
    model_own, model_bound = own / "sparse" / "0", bound / "sparse" / "0"
    assert (model_own / "images.txt").read_bytes() == (model_bound / "images.txt").read_bytes()
    assert (model_own / "frames.txt").read_bytes() != (model_bound / "frames.txt").read_bytes()

    def preconditions(sfm: Path, out: Path) -> bytes:
        triangulate_cli(scene.det, sfm, out)
        data = json.loads(next(out.glob("tags_*")).joinpath("tags.json").read_text("utf-8"))
        return json.dumps(data["preconditions"], sort_keys=True).encode()

    first = preconditions(own, tmp_path / "out_own")
    regrouped = tmp_path / "regrouped"
    shutil.copytree(own, regrouped)
    for name in ("frames.txt", "rigs.txt"):
        shutil.copy(model_bound / name, regrouped / "sparse" / "0" / name)
    assert preconditions(regrouped, tmp_path / "out_regrouped") == first
    garbled = tmp_path / "garbled"
    shutil.copytree(own, garbled)
    for name in ("frames.txt", "rigs.txt"):
        (garbled / "sparse" / "0" / name).write_text("1 not a frame\n", encoding="utf-8")
    assert preconditions(garbled, tmp_path / "out_garbled") == first


# ---------------------------------------------------------------- P10-T125, P10-T126 (Q49, Q51)


def test_t125_rotation_0_45_passes_0_55_refused(scene, tmp_path):
    """P10-T125 (TH10 0.5° unchanged): one crop view turned uniformly by 0.45° passes with
    ``rot_disagreement_deg.max`` ≈ 0.45; by 0.55° it is exit 2 ``rig_inconsistent`` and the
    message has the measured maximum and 0.5."""
    axis = (0.3, -0.5, 0.8)
    for deg, code in ((0.45, 0), (0.55, 2)):
        turns = {name: ps.rot_axis(axis, deg) for name in view_crops(scene, "p0y01")}
        out = tmp_path / f"out_{deg}"
        run = triangulate_cli(scene.det, pose_sfm(scene, tmp_path, turns=turns), out, code=code)
        m = LINE.fullmatch(run.lines[0])
        assert float(m["max"]) == pytest.approx(deg, abs=1e-6)
        if code == 0:
            pre = load_tagset(next(out.glob("tags_*"))).record.preconditions.pre360
            assert pre.rot_disagreement_deg.max == pytest.approx(0.45, abs=1e-6)
            assert all(
                v == pytest.approx(0.45, abs=1e-6) for v in pre.rot_pairwise_max_deg.values()
            )
        else:
            assert "rig_inconsistent" in run.err
            assert "max 0.55 (limit 0.5;" in run.err
            assert not out.exists()


def test_th10_is_the_angle_to_the_first_registered_crop(scene, tmp_path):
    """TH10 formula of 2026-12-20 (Q3 (a)): each crop against its panorama's first registered crop
    in CropRecord order. Two views turned +0.3° and −0.3° about one axis pass with max 0.3; their
    pairwise 0.6° is recorded as a diagnostic only (Q3 (b), the pairwise maximum, would refuse it
    and so tighten TH10). With a panorama's first crop unregistered its next crop (+0.3°) is the
    reference, so that panorama disagrees by 0.6° and is named over the limit."""
    turns = {n: ps.rot_axis((0.0, 1.0, 0.0), 0.3) for n in view_crops(scene, "p0y01")}
    turns |= {n: ps.rot_axis((0.0, 1.0, 0.0), -0.3) for n in view_crops(scene, "p0y02")}
    out = tmp_path / "out"
    run = triangulate_cli(scene.det, pose_sfm(scene, tmp_path, turns=turns), out)
    m = LINE.fullmatch(run.lines[0])
    assert float(m["p50"]) == pytest.approx(0.3, abs=1e-6)
    assert float(m["max"]) == pytest.approx(0.3, abs=1e-6)
    pre = load_tagset(next(out.glob("tags_*"))).record.preconditions.pre360
    assert pre.rot_pairwise_max_deg == {p: pytest.approx(0.6, abs=1e-6) for p in PANOS}

    first = scene.crops[0].name  # p0y00 of pano_000
    sfm = pose_sfm(scene, tmp_path, turns=turns, unregistered=[first])
    run = triangulate_cli(scene.det, sfm, tmp_path / "out2", code=2)
    m = LINE.fullmatch(run.lines[0])
    assert float(m["max"]) == pytest.approx(0.6, abs=1e-6)
    assert "over the limit: pano_000.png 0.6)" in run.err


def test_t126_one_message_carries_th7_to_th10(scene, tmp_path):
    """P10-T126 (Q49 (a)): TH8 and TH10 fail together: one exit-2 message has the measured value
    and the limit of every one of TH7, TH8, TH9 and TH10 (p50, p95, max and the panoramas over
    the limit), not only the first failure."""
    turns = {name: ps.rot_axis((0.0, 0.0, 1.0), 2.0) for name in view_crops(scene, "p0y01")}
    sfm = pose_sfm(scene, tmp_path, turns=turns, unregistered=view_crops(scene, "p0y02"))
    run = triangulate_cli(scene.det, sfm, tmp_path / "out", code=2)
    err = run.err
    assert "360 preconditions refused (view_stream_incomplete, rig_inconsistent)" in err
    assert number(err, r"TH7 max \|K/K_crop - 1\| = (\S+) \(limit 1e-06") < 1e-9
    assert "TH8 min view completeness = 0 (limit 0.9, view p0y02 0/5)" in err
    assert number(err, r"TH9 max panorama centre spread = (\S+) \(limit 0\.05, median step") < 1e-6
    for stat in ("p50", "p95", "max"):
        assert number(err, rf"TH10 rot_disagreement_deg .*?{stat} (\S+) ") == pytest.approx(2.0)
    assert "(limit 0.5; over the limit: " + ", ".join(f"{p} 2" for p in PANOS) + ")" in err
    m = LINE.fullmatch(run.lines[0])
    assert m and m["verdict"] == "refused" and float(m["th8"]) == 0.0
    assert not (tmp_path / "out").exists()


def test_t126_the_line_comes_first_even_with_zero_detections(scene, tmp_path):
    """P10-T126 (Q51 (a)): with a passing stand-in SfM and a detection record with no detection,
    the line with every TH7–TH10 value is the first line of the output and the run exits 0 with
    no CSV."""
    run = triangulate_cli(scene.det, pose_sfm(scene, tmp_path), tmp_path / "out")
    assert LINE.fullmatch(run.lines[0])["verdict"] == "pass"
    assert sum(1 for line in run.lines if line.startswith("360 preconditions")) == 1
    assert "outputs: none" in run.lines[-1]
    assert not list((tmp_path / "out").rglob("*.csv"))


def test_t126_the_line_comes_before_a_detection_stage_refusal(scene, tmp_path):
    """P10-T126, E-a variant: a refusal of the detection stage (each registered image's size
    differs from its camera's, P10-T23) exits 2 after the 360 judgement, and the line with every
    TH7–TH10 value was printed first. A judgement moved after the detections would refuse
    without printing it."""

    def wider(model) -> None:
        for cam in model.cameras.values():
            cam.width += 1

    run = triangulate_cli(
        scene.det, pose_sfm(scene, tmp_path, edit=wider), tmp_path / "out", code=2
    )
    m = LINE.fullmatch(run.lines[0])
    assert m and m["verdict"] == "pass", run.stdout
    assert len(run.lines) == 1
    assert "differ in size from their camera" in run.err and "P10-T23" in run.err
    assert not (tmp_path / "out").exists()


def test_the_line_is_given_to_the_caller_before_a_refusal(scene, tmp_path):
    """The Python API hands the line to ``emit`` as soon as it is measured: a refused set still
    delivers it before the ContractError."""
    seen: list[str] = []
    sfm = sfm_dir(scene, tmp_path, StandInSfm(crop_k_scale=(1.0, 0.6)))
    with pytest.raises(ContractError, match="crop_intrinsics_drift"):
        triangulate_tags(scene.det, sfm, tmp_path / "out", emit=seen.append)
    assert len(seen) == 1 and LINE.fullmatch(seen[0])["verdict"] == "refused"


# ---------------------------------------------------------------- undefined values fail closed


def test_th9_undefined_spread_is_refused(scene, tmp_path):
    """TH9 needs two registered panoramas at distinct centres: with one registered panorama, or
    all at one centre, the spread is undefined and the set is refused (``rig_inconsistent``,
    fail closed), naming why."""
    keep = PANOS[1]
    gone = [c.name for c in scene.crops if c.parent_frame != keep]
    run = triangulate_cli(
        scene.det, pose_sfm(scene, tmp_path, unregistered=gone), tmp_path / "o1", code=2
    )
    assert "rig_inconsistent" in run.err
    assert (
        "TH9 max panorama centre spread = undefined (fewer than two registered panoramas)"
        in run.err
    )
    assert "unregistered panoramas: " + ", ".join(p for p in PANOS if p != keep) in run.err

    still = dict.fromkeys(PANOS, (np.eye(3), np.zeros(3)))
    poses = ps.crop_poses(scene.crops, still)
    run = triangulate_cli(
        scene.det, sfm_dir(scene, tmp_path, ps.PoseSfm(poses)), tmp_path / "o2", code=2
    )
    assert "undefined (the registered panoramas share one centre)" in run.err
    assert not (tmp_path / "o1").exists() and not (tmp_path / "o2").exists()


def test_th9_th10_p50_p95_are_numpy_percentile_linear(scene, tmp_path):
    """The recorded p50/p95 of TH9 (spread) and TH10 (``rot_disagreement_deg``) are
    ``numpy.percentile`` with its default linear method over the panoramas (module docstring,
    §12.2; only the max is judged). Five panoramas that disagree by uneven amounts (one crop
    turned, another moved, by a different amount in each) pass, and the record and the line carry
    the linear p50/p95; a nearest-rank p95 would be the max here."""
    turned = [0.30, 0.05, 0.45, 0.12, 0.10]  # degrees: the p0y01 crop of each panorama
    moved = [0.012, 0.002, 0.020, 0.005, 0.004]  # along y: the p1y02 crop of each panorama
    by = {(c.parent_frame, c.view): c.name for c in scene.crops}
    axis = (0.3, -0.5, 0.8)
    turns = {by[(p, "p0y01")]: ps.rot_axis(axis, a) for p, a in zip(PANOS, turned, strict=True)}
    offsets = {by[(p, "p1y02")]: (0.0, d, 0.0) for p, d in zip(PANOS, moved, strict=True)}
    out = tmp_path / "out"
    run = triangulate_cli(scene.det, pose_sfm(scene, tmp_path, offsets=offsets, turns=turns), out)
    m = LINE.fullmatch(run.lines[0])
    assert m and m["verdict"] == "pass", run.lines[0]
    pre = load_tagset(next(out.glob("tags_*"))).record.preconditions.pre360

    # TH10: each panorama disagrees by its turned crop's angle (the reference crop is unturned).
    rot50, rot95 = np.percentile(turned, [50.0, 95.0])
    assert (rot50, rot95) == pytest.approx((0.12, 0.42))
    assert np.percentile(turned, 95.0, method="nearest") == 0.45  # what the mutation would give
    rot = pre.rot_disagreement_deg
    assert (rot.p50, rot.p95, rot.max) == pytest.approx((rot50, rot95, 0.45), abs=1e-6)
    assert (float(m["p50"]), float(m["p95"])) == pytest.approx((rot50, rot95), abs=1e-5)

    # TH9: one of n crops moved by d puts the mean d/n off and that crop d(n-1)/n from it.
    n = sum(c.parent_frame == PANOS[0] for c in scene.crops)
    means = [np.array([STEP * k, d / n, 0.0]) for k, d in enumerate(moved)]
    step = float(np.median([np.linalg.norm(b - a) for a, b in itertools.pairwise(means)]))
    spread = [d * (n - 1) / n / step for d in moved]
    sp50, sp95 = np.percentile(spread, [50.0, 95.0])
    assert sp95 < max(spread) - 1e-3  # linear p95 is not the max here
    s = pre.spread
    assert s.median_step == pytest.approx(step, abs=1e-9)
    assert (s.p50, s.p95, s.max) == pytest.approx((sp50, sp95, max(spread)), abs=1e-7)


# ---------------------------------------------------------------- P10-T148 (P10-36 ⑬)


def rewritten(sfm: Path, how: str | None) -> Path:
    """*sfm* with its ``sfm.json`` rewritten as a real run's: with the verdict *how*, with a null
    ``rig_relation`` (None), or as the 1.0 record from before P10-36 (``"1.0"``)."""
    path = sfm / "sfm.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["real_sfm_execution"] = True
    if how is None:
        data["rig_relation"] = None
    elif how == "1.0":
        data["schema_version"] = "1.0"
        del data["rig_relation"], data["focal_diagnostics"], data["options"]["rig_relation"]
    else:
        data["rig_relation"]["verdict"] = how
    path.write_text(json.dumps(data), encoding="utf-8")
    return sfm


@pytest.mark.parametrize(
    ("how", "found"),
    [(None, "null"), ("1.0", "null"), ("not_judged", "verdict 'not_judged'")],
    ids=["null", "record_1_0", "not_judged"],
)
def test_t148_a_real_360_sfm_without_the_verdict_is_refused(scene, tmp_path, how, found):
    """P10-T148: a real 360 SfM whose record does not say ``rig_relation.verdict "unchanged"`` is
    exit 2, naming the command to run again, and writes nothing. The TH7–TH10 line, here a pass,
    is printed first."""
    sfm = rewritten(sfm_dir(scene, tmp_path, StandInSfm()), how)
    run = triangulate_cli(scene.det, sfm, tmp_path / "out", code=2)
    assert len(run.lines) == 1 and LINE.fullmatch(run.lines[0])["verdict"] == "pass"
    sfm_id = json.loads((sfm / "sfm.json").read_text(encoding="utf-8"))["sfm_id"]
    assert f"SfM {sfm_id} is a real 360 reconstruction" in run.err
    assert f"has rig_relation {found}, not verdict 'unchanged'" in run.err
    assert "`minegs ingest video sfm`" in run.err and "P10-36" in run.err
    assert not (tmp_path / "out").exists()


def test_t148_the_th_refusal_stands_in_front_of_it(scene, tmp_path):
    """The verdict of TH7–TH10 comes first too: a real 360 SfM that fails both gets the message it
    got before P10-36, with every value."""
    turns = {n: ps.rot_axis((0.0, 0.0, 1.0), 2.0) for n in view_crops(scene, "p0y01")}
    sfm = rewritten(pose_sfm(scene, tmp_path, turns=turns), None)
    run = triangulate_cli(scene.det, sfm, tmp_path / "out", code=2)
    assert LINE.fullmatch(run.lines[0])["verdict"] == "refused"
    assert "360 preconditions refused (rig_inconsistent)" in run.err
    assert "rig_relation" not in run.err


def test_t148_what_is_not_refused(scene, tmp_path):
    """A real 360 SfM with the verdict ``unchanged``; a substituted one, whose verdict is
    ``not_judged``; and a real SfM of photos, which have no rig, so its relation is null."""
    sfm = rewritten(sfm_dir(scene, tmp_path, StandInSfm()), "unchanged")
    triangulate_cli(scene.det, sfm, tmp_path / "out_real")
    sfm = sfm_dir(scene, tmp_path, StandInSfm())
    stand_in = json.loads((sfm / "sfm.json").read_text(encoding="utf-8"))
    assert stand_in["real_sfm_execution"] is False
    assert stand_in["rig_relation"]["verdict"] == "not_judged"
    triangulate_cli(scene.det, sfm, tmp_path / "out_stand_in")

    photos = {f"img_{k}.png": ps.noise_image(k, 64, 48) for k in range(3)}
    fs = ps.tag_frameset(tmp_path, photos)
    det = detect_tags(fs, tmp_path / "det", family="tag36h11", backend=ps.StubBackend("none"))
    _, sfm = run_sfm(fs, tmp_path / "sfm_photos", executor=StandInSfm())
    triangulate_cli(det.published.directory, rewritten(sfm, None), tmp_path / "out_photos")
    for out in ("out_real", "out_stand_in", "out_photos"):
        assert len(list((tmp_path / out).glob("tags_*/tags.json"))) == 1
