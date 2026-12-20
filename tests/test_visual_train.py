"""The training gate of the visual path, library level (Phase 9 V1, WP3a).

``train_visual`` writes ``<out_root>/<visual_id>/`` from a frame set and its SfM with the trainer
stand-in injected (docs/PHASE9_CONTRACT.md §4.2, §5.3, AD-4, AD-9, AD-10). These tests cover the
success path and the gate's own checks:

* V-T12 the frame set / SfM binding, V-T13 the trainer reads ``<id>.partial/trainer_input`` (and
  the SfM directory itself fails upstream's parser, A1), V-T19 the trainer command and its one
  GPU, V-T20 every PLY of the run carries the SFM_INTERNAL label, V-T21 the saved record, V-T24 a
  ``cfg.yml`` other than the request is refused, V-T29 (record part) the display up axis;
* the record's source facts (file or directory SOURCE, the THETA preset only for the exact
  preset convention), the tree digest ``visual run`` uses;
* the native trainer seam: its log and exit code, an interrupt stops the child first, and a
  trainer that outlives a killed gate keeps the write lock (§4.1), so nobody deletes the
  ``.partial`` it still writes in.

The failure paths of the gate (write-once, CUDA, trainer exit, failed log) are WP3b's tests.
"""

from __future__ import annotations

import ast
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath, PureWindowsPath

import numpy as np
import pytest
from minegs.core.errors import ContractError
from minegs.core.frames import quat_to_rotmat, rotmat_to_quat
from minegs.core.pointcloud import read_ply
from minegs.core.provenance import sha256_file, sha256_tree_of
from minegs.ingest.common.colmap_io import read_model, read_model_binary, write_model
from minegs.ingest.common.geometry import PanoConvention
from minegs.ingest.video.build import build_frameset, find_images
from minegs.ingest.video.models import load_frameset
from minegs.ingest.video.sfm.models import SfmRecord, load_sfm, model_digest
from minegs.train.backends.gsplat import UPSTREAM_TRAINER_SHA256
from minegs.visual import lock as lock_mod
from minegs.visual import theta as theta_mod
from minegs.visual import train as train_mod
from minegs.visual.lock import LOCK_FILE, held_lock_fds, holds_lock, write_lock
from minegs.visual.model_ply import SFM_INTERNAL_COMMENT, has_sfm_internal_line, is_ply_file
from minegs.visual.records import (
    SPARSE_BIN_DIR,
    SPARSE_BIN_FILES,
    VISUAL_FILE,
    VisualRunRecord,
    check_visual,
    minegs_strings,
    record_keys,
)
from minegs.visual.theta import THETA_PRESET, THETA_PRESET_SOURCE
from minegs.visual.tools import torch_cuda_available
from minegs.visual.train import (
    NativeTrainer,
    SourceFacts,
    clean_stale_visual_partials,
    prepare_visual_training,
    run_prepared_training,
    source_facts_from_frameset,
    train_visual,
    tree_digest,
)
from minegs.visual.up_axis import estimate_up_axis
from minegs.viz.gaussians import load_gaussians
from minegs.viz.wording import visual_key_violations, visual_violations

from visual_fakes import (
    CFG_DELETE,
    STAND_IN_RING,
    StandInSfm,
    StandInTrainer,
    build_inputs,
    plant_colmap_bin,
    upstream_parser_check,
)

CONTENTION = "another minegs process is writing in"
#: How each kind's inputs are given (image_set is a folder; video and video360 a file).
SOURCE_OF = {"video": "file", "image_set": "folder", "video360": "file"}
DEFAULT_FACTOR = {"video": 4, "image_set": 4, "video360": 1}


def _folded(text: str) -> str:
    return " ".join(str(text).split())


@pytest.fixture(autouse=True)
def _no_host_trainer(tmp_path, monkeypatch):
    """Host-independent trainer lookup: ``MINEGS_GSPLAT_TRAINER`` names a file that does not
    exist, so an injected run finds no upstream script whatever the host has (§5.3 8)."""
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(tmp_path / "no_such_trainer.py"))
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)


@pytest.fixture(scope="module")
def _built(tmp_path_factory):
    return {"root": tmp_path_factory.mktemp("train_inputs"), "trees": {}}


@pytest.fixture
def make(_built, tmp_path):
    """``make(kind, **build_inputs kwargs)`` -> (frameset_dir, sfm_dir): a fresh copy of inputs
    built once per module for each distinct request."""

    def _make(kind: str = "video", **kw) -> tuple[Path, Path]:
        kw.setdefault("source", SOURCE_OF[kind])
        key = repr((kind, sorted((k, repr(v)) for k, v in kw.items())))
        trees = _built["trees"]
        if key not in trees:
            root = _built["root"] / f"b{len(trees)}"
            build_inputs(root, kind, **kw)
            trees[key] = root
        dst = tmp_path / f"in{len(list(tmp_path.glob('in*')))}"
        shutil.copytree(trees[key], dst)
        return dst / "frameset", dst / "sfm"

    return _make


def _train(fs: Path, sfm: Path, out: Path, trainer=None, **kw):
    trainer = trainer or StandInTrainer()
    profile = kw.pop("profile", "preview")
    rec, d = train_visual(fs, sfm, out, profile=profile, trainer_executor=trainer, **kw)
    return rec, d, trainer


def _listing(root: Path) -> dict[str, str | None]:
    return {
        p.relative_to(root).as_posix(): (sha256_file(p) if p.is_file() else None)
        for p in sorted(root.rglob("*"))
    }


def _strings(node) -> list[str]:
    if isinstance(node, dict):
        return [s for v in node.values() for s in _strings(v)]
    if isinstance(node, list):
        return [s for v in node for s in _strings(v)]
    return [node] if isinstance(node, str) else []


# ---------------------------------------------------------------- the success path


@pytest.mark.parametrize("kind", ["video", "image_set", "video360"])
def test_a_visual_run_is_written_once_and_read_back(make, tmp_path, kind):
    fs, sfm = make(kind)
    out = tmp_path / "out"
    rec, d, st = _train(fs, sfm, out)
    rec_fs, _ = load_frameset(fs)
    rec_sfm, _ = load_sfm(sfm)

    assert d == out.absolute() / rec.visual_id
    assert sorted(p.name for p in out.iterdir()) == sorted([LOCK_FILE, rec.visual_id])
    assert (out / LOCK_FILE).read_bytes() == b""
    assert sorted(p.name for p in d.iterdir()) == sorted(
        ["log", "model", "trainer", "trainer_input", VISUAL_FILE]
    )
    assert not (d / "trainer" / "ply").exists()
    assert (d / "trainer" / "cfg.yml").is_file()
    assert (d / "log" / "train.log").read_bytes().startswith(b"[stand_in_trainer]")
    assert check_visual(d) == rec == VisualRunRecord.load(d / VISUAL_FILE)
    assert st.exit_codes == [0]

    assert rec.source.frameset_id == rec_fs.frameset_id
    assert rec.source.kind == kind
    assert rec.source.images_sha256 == rec_fs.images_sha256
    assert rec.source.extraction.method == ("none" if kind == "image_set" else "copy")
    # Copied as Phase 3 wrote it (a folder SOURCE has no extraction; §9 (a)).
    assert rec.source.extraction.real_execution is rec_fs.extraction.real_execution
    assert rec.source.extraction.fps == rec_fs.extraction.fps
    if kind != "image_set":
        assert rec.source.extraction.real_execution is False  # the copy extractor
    assert rec.sfm.sfm_id == rec_sfm.sfm_id
    assert rec.sfm.backend == "substituted_colmap_global"
    assert rec.sfm.mapper == "global"
    assert rec.sfm.model_sha256 == rec_sfm.model_sha256
    assert (rec.sfm.registered_images, rec.sfm.points) == (rec_sfm.registered_images, 600)
    assert rec.sfm.options.camera_model == rec_sfm.options["camera_model"]
    assert rec.sfm.options.extra == rec_sfm.options["extra"]
    assert rec.sfm.real_sfm_execution is False
    assert rec.sfm.rig_frames is None  # the stand-in SfM writes no frames.txt
    assert rec.trainer_input.images == len(rec_fs.images)
    assert rec.trainer_input.data_factor == DEFAULT_FACTOR[kind]
    assert rec.trainer.profile.data_factor == DEFAULT_FACTOR[kind]
    assert rec.trainer_input.sparse_source == "converted_from_txt"
    assert rec.trainer_input.sparse_txt_model_sha256 == rec_sfm.model_sha256
    assert rec.trainer.profile.name == "preview"
    assert rec.trainer.profile.max_steps == 7000
    assert rec.trainer.config_matches_request is True
    assert rec.trainer.cfg_yml_sha256 == sha256_file(d / "trainer" / "cfg.yml")
    assert rec.model.gaussian_count == 600
    assert rec.model.sh_degree == 3
    if kind == "video360":
        drift = rec.trainer_input.crop_intrinsics_drift
        assert drift is not None and len(drift) == STAND_IN_RING.n_yaw
        assert rec.source.pano_convention is not None
    else:
        assert rec.trainer_input.crop_intrinsics_drift is None
        assert rec.source.pano_convention is None


def test_the_full_profile_trains_to_its_own_last_step(make, tmp_path):
    fs, sfm = make("image_set")
    rec, d, st = _train(fs, sfm, tmp_path / "out", profile="full")
    assert rec.trainer.profile.name == "full"
    assert rec.trainer.profile.max_steps == 30000
    argv = st.calls[0][0]
    assert argv[argv.index("--max_steps") + 1] == "30000"
    assert not (d / "trainer" / "ply").exists()
    check_visual(d)


def test_a_360_run_records_colmap_s_frame_list(make, tmp_path):
    """#13: with a ``frames.txt`` beside the SfM model (COLMAP 4.0 writes one), a 360 run records
    its frame count and largest frame; recorded only. The stand-in groups frames by COLMAP's rule
    under the rig config's prefix, so since P10-14 each kept panorama's crops are one frame."""
    fs, sfm = make("video360", sfm=StandInSfm(frames="rig_config"))
    rec, _, _ = _train(fs, sfm, tmp_path / "out")
    assert rec.sfm.rig_frames is not None
    assert rec.sfm.rig_frames.model_dump() == {"frame_count": 3, "max_frame_size": 8}


class _LastPlyMissing(StandInTrainer):
    """The stand-in, then its last PLY taken away: a run that stopped short of max_steps."""

    def __call__(self, argv, env, log_path):
        code = super().__call__(argv, env, log_path)
        result = Path(argv[argv.index("--result_dir") + 1])
        plys = sorted((result / "ply").glob("*.ply"), key=lambda p: int(p.stem.split("_")[-1]))
        plys[-1].unlink()
        return code


def test_a_run_whose_last_ply_is_not_the_last_step_is_refused(make, tmp_path):
    fs, sfm = make("image_set")
    out = tmp_path / "out"
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=_LastPlyMissing(), profile="full")
    msg = _folded(e.value)
    assert "point_cloud_6999.ply, not point_cloud_29999.ply" in msg
    assert "did not reach its last step" in msg
    assert [p for p in out.iterdir() if p.is_dir()] == []


def test_the_model_means_are_the_sfm_points(make, tmp_path):
    """D45: the trained Gaussians start at the SfM points, so the stand-in's means are exactly
    the trainer input's ``points3D.bin`` (the fixture V-T6 relies on). The model is labelled, not
    rewritten: removing the label line gives back the trainer's own PLY."""
    fs, sfm = make("video")
    rec, d, _ = _train(fs, sfm, tmp_path / "out")
    model = d / rec.model.path
    pts = read_model_binary(d / SPARSE_BIN_DIR).points3D
    xyz = np.array([p.xyz for p in pts.values()], dtype=np.float32).astype(np.float64)
    gs = load_gaussians(model)
    assert gs.frame == "SFM_INTERNAL"
    assert np.array_equal(gs.xyz, xyz)
    raw = tmp_path / "raw.ply"
    raw.write_bytes(model.read_bytes().replace(SFM_INTERNAL_COMMENT + b"\n", b"", 1))
    upstream = load_gaussians(raw)
    assert upstream.frame == "UNKNOWN"
    assert upstream.payload_sha256 == gs.payload_sha256
    assert model.stat().st_size == raw.stat().st_size + len(SFM_INTERNAL_COMMENT) + 1


# ---------------------------------------------------------------- V-T12: binding (§5.3 1)


def test_vt12_a_frame_set_of_the_same_images_is_not_the_sfm_s_frame_set(make, tmp_path):
    fs, sfm = make("image_set")
    other, _ = build_frameset(
        tmp_path / "frameset_b", kind="image_set", image_dir=fs.parent / "source"
    )
    rec_a, _ = load_frameset(fs)
    assert (other.images_sha256, other.frameset_id) != (rec_a.images_sha256, rec_a.frameset_id)
    assert other.images_sha256 == rec_a.images_sha256  # same pictures, another frame set
    out = tmp_path / "out"
    with pytest.raises(ContractError) as e:
        _train(tmp_path / "frameset_b", sfm, out)
    msg = _folded(e.value)
    assert f"was reconstructed from frame set {rec_a.frameset_id}, not {other.frameset_id}" in msg
    assert "nothing was written" in msg
    assert not out.exists()


def test_vt12_an_sfm_of_another_image_set_is_refused(make, tmp_path):
    fs, sfm = make("image_set")
    rec_sfm, _ = load_sfm(sfm)
    rec_sfm.images_sha256 = "e" * 64  # the record now names another set of pictures
    rec_sfm.save(sfm / "sfm.json")
    out = tmp_path / "out"
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out)
    assert "was reconstructed from image set eeeeeeeeeeee" in _folded(e.value)
    assert not out.exists()


def test_vt12_a_frame_set_whose_images_were_edited_is_refused(make, tmp_path):
    fs, sfm = make("image_set")
    img = sorted((fs / "images").iterdir())[0]
    img.write_bytes(img.read_bytes() + b"\0")
    out = tmp_path / "out"
    with pytest.raises(ContractError):
        _train(fs, sfm, out)
    assert not out.exists()


# ---------------------------------------------------------------- V-T13: --data_dir (§5.3 6)


@pytest.mark.parametrize("kind", ["video", "video360"])
def test_vt13_the_trainer_reads_the_trainer_input_never_the_sfm_directory(make, tmp_path, kind):
    fs, sfm = make(kind)
    plant_colmap_bin(sfm)  # the SfM directory as a real COLMAP leaves it: .bin beside the TXT
    out = tmp_path / "out"
    rec, _d, st = _train(fs, sfm, out)
    rec_fs, _ = load_frameset(fs)
    names = sorted(e.name for e in rec_fs.images)
    argv, env, listing = st.calls[0]
    partial = out.absolute() / f"{rec.visual_id}.partial"
    data_dir = argv[argv.index("--data_dir") + 1]
    assert data_dir == str(partial / "trainer_input")
    assert PurePosixPath(Path(data_dir).as_posix()).parts[-2:] == (
        f"{rec.visual_id}.partial",
        "trainer_input",
    )
    assert argv[argv.index("--result_dir") + 1] == str(partial / "trainer")
    f = DEFAULT_FACTOR[kind]
    want = {f"images/{n}" for n in names} | {f"sparse/0/{b}" for b in SPARSE_BIN_FILES}
    if f > 1:
        want |= {f"images_{f}/{n}" for n in names}
    assert set(listing) == want
    assert st.parses[0].image_names == names  # every record image, registered and paired
    assert str(sfm) not in " ".join(argv)

    # A1: upstream's parser pointed at the SfM directory finds no images there.
    expected = f"Image folder {os.path.join(str(sfm), 'images' if f == 1 else f'images_{f}')}"
    with pytest.raises(ValueError, match="does not exist") as e:
        upstream_parser_check(sfm, f)
    assert str(e.value) == f"{expected} does not exist."
    replay = list(argv)
    replay[replay.index("--data_dir") + 1] = str(sfm)
    replay[replay.index("--result_dir") + 1] = str(tmp_path / "replay")
    again = StandInTrainer()
    assert again(replay, env, tmp_path / "replay.log") == 1
    assert str(again.errors[0]) == f"{expected} does not exist."


# ---------------------------------------------------------------- V-T19: command and env


@pytest.mark.parametrize(
    ("visible", "device"),
    [
        (None, "0"),
        ("", "0"),
        ("2", "2"),
        ("3,1", "3"),
        (" 5 , 6", "5"),
        ("GPU-ab,GPU-cd", "GPU-ab"),
    ],
)
def test_vt19_the_trainer_command_is_upstream_default_on_one_gpu(
    make, tmp_path, monkeypatch, visible, device
):
    if visible is not None:
        monkeypatch.setenv("CUDA_VISIBLE_DEVICES", visible)
    fs, sfm = make("video")
    rec, _, st = _train(fs, sfm, tmp_path / "out")
    argv, env, _ = st.calls[0]
    assert argv[0] == sys.executable and Path(argv[0]).is_absolute()
    assert argv[0] != "python"
    assert argv[2] == "default"
    for flag in ("--no-normalize_world_space", "--disable_viewer", "--save_ply"):
        assert argv.count(flag) == 1
    assert argv[argv.index("--data_factor") + 1] == "4"
    assert argv[argv.index("--max_steps") + 1] == "7000"
    assert argv[argv.index("--ply_steps") + 1 : argv.index("--ply_steps") + 3] == ["7000", "30000"]
    assert not any("mcmc" in a or a in ("--packed", "--app_opt") for a in argv)
    assert env["CUDA_VISIBLE_DEVICES"] == device
    assert "," not in env["CUDA_VISIBLE_DEVICES"]

    assert device == rec.trainer.env.CUDA_VISIBLE_DEVICES
    assert rec.trainer.argv == [
        "<python>",
        "<upstream_trainer>",
        "default",
        "--data_dir",
        "trainer_input",
        "--result_dir",
        "trainer",
        *argv[7:],
    ]
    assert argv[3:7] == ["--data_dir", argv[4], "--result_dir", argv[6]]
    assert not any(
        PurePosixPath(a).is_absolute() or PureWindowsPath(a).is_absolute() for a in rec.trainer.argv
    )
    assert rec.trainer.interpreter.route == "same_interpreter"
    assert rec.trainer.interpreter.python_version == platform.python_version()
    assert (rec.trainer.normalize_world_space, rec.trainer.viewer_disabled) == (False, True)
    assert rec.trainer.masks_used_by_trainer is False


# ---------------------------------------------------------------- V-T20: every PLY is labelled


def test_vt20_every_ply_of_the_run_reads_as_sfm_internal(make, tmp_path):
    fs, sfm = make("video")
    rec, d, _ = _train(fs, sfm, tmp_path / "out")
    model = d / rec.model.path
    assert rec.model.path == f"model/{rec.visual_id}.ply"
    assert read_ply(model).frame == "SFM_INTERNAL"
    assert load_gaussians(model).frame == "SFM_INTERNAL"
    plys = [p for p in sorted(d.rglob("*")) if p.is_file() and is_ply_file(p)]
    assert plys == [model]
    assert all(has_sfm_internal_line(p) for p in plys)
    assert model.read_bytes().count(SFM_INTERNAL_COMMENT) == 1
    assert not (d / "trainer" / "ply").exists()

    # An unlabelled upstream PLY put back under any name makes the tree a refused one.
    raw = d / "trainer" / "ply" / "x.ply.raw"
    raw.parent.mkdir()
    raw.write_bytes(model.read_bytes().replace(SFM_INTERNAL_COMMENT + b"\n", b"", 1))
    assert read_ply(raw).frame == "UNKNOWN"
    with pytest.raises(ContractError) as e:
        check_visual(d)
    assert "x.ply.raw" in _folded(e.value)
    assert SFM_INTERNAL_COMMENT.decode() in _folded(e.value)


# ---------------------------------------------------------------- V-T21: the saved record


def test_vt21_the_saved_record_says_metric_false_and_names_no_outside_path(make, tmp_path):
    fs, sfm = make("image_set")
    _rec, d, _ = _train(fs, sfm, tmp_path / "out")
    text = (d / VISUAL_FILE).read_text(encoding="utf-8")
    data = json.loads(text)
    assert "metric" in data and data["metric"] is False
    assert data["frame"] == "SFM_INTERNAL"
    assert data["unit"] == "arbitrary"
    assert data["claims"] == []
    rec_fs, _ = load_frameset(fs)
    rec_sfm, _ = load_sfm(sfm)
    assert data["provenance"]["parent_ids"] == [rec_fs.frameset_id, rec_sfm.sfm_id]
    assert data["execution"]["real_training_execution"] is False
    assert data["execution"]["runner"] == "substituted_stand_in_trainer"
    assert data["execution"]["exit_code"] == 0
    assert data["execution"]["gpu_model"] is None
    assert data["execution"]["torch_cuda_available"] == torch_cuda_available()
    assert data["trainer"]["upstream_trainer_sha256"] is None  # no trainer file found
    assert data["trainer"]["gsplat_version"] is None or isinstance(
        data["trainer"]["gsplat_version"], str
    )

    # No path outside the run directory: not the test's, not any absolute one.
    assert str(tmp_path) not in text
    assert str(tmp_path.resolve()) not in text
    assert not [
        s
        for s in _strings(data)
        if PurePosixPath(s).is_absolute() or PureWindowsPath(s).is_absolute()
    ]
    assets = data["provenance"]["source_assets"]
    assert [a["path"].replace("\\", "/") for a in assets] == [
        f"{SPARSE_BIN_DIR}/{n}" for n in SPARSE_BIN_FILES
    ]
    assert {PurePosixPath(a["path"].replace("\\", "/")).name: a["sha256"] for a in assets} == (
        data["trainer_input"]["sparse_bin_sha256"]
    )
    # §5.9: the provenance's ffmpeg is the record's own probe (both absent without ffmpeg).
    assert (
        data["provenance"]["tool_versions"].get("ffmpeg") == data["source"]["ffmpeg_version_probe"]
    )
    # §5.2 over keys and minegs-written values (the V-T7 guard's view of this record).
    assert visual_key_violations(record_keys(data)) == []
    assert visual_violations(minegs_strings(data)) == []
    assert not [k for k in record_keys(data) if k.endswith(("_m", "_m2", "_m3"))]


def test_an_injected_run_records_the_trainer_file_it_found(make, tmp_path, monkeypatch):
    """D37: with an injected trainer the trainer file is not checked, but if one is found its
    digest is recorded as it is, and the run is still not real training (AD-9)."""
    script = tmp_path / "simple_trainer.py"
    script.write_text("# not upstream\n", encoding="utf-8")
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(script))
    fs, sfm = make("image_set")
    rec, _, st = _train(fs, sfm, tmp_path / "out")
    assert st.calls[0][0][1] == str(script)
    assert rec.trainer.upstream_trainer_sha256 == sha256_file(script)
    assert rec.trainer.upstream_trainer_sha256 != UPSTREAM_TRAINER_SHA256
    assert rec.execution.real_training_execution is False


# ---------------------------------------------------------------- V-T24: cfg.yml (§5.3 7)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("data_factor", 2),
        ("max_steps", 30000),
        ("disable_viewer", False),
        ("normalize_world_space", True),
        ("save_ply", CFG_DELETE),
        ("ply_steps", [30000]),
        ("strategy", "MCMCStrategy"),
        ("data_dir", "elsewhere"),
    ],
)
def test_vt24_a_cfg_yml_other_than_the_request_is_refused(make, tmp_path, key, value):
    fs, sfm = make("video")
    out = tmp_path / "out"
    st = StandInTrainer(cfg_override={key: value})
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=st)
    msg = _folded(e.value)
    assert "did not run the configuration this visual run requested" in msg
    assert f"{key}:" in msg
    assert st.exit_codes == [0]
    assert not list(out.glob("visual_*.partial"))
    assert [p for p in out.iterdir() if p.is_dir()] == []
    assert len(list(out.glob("visual_*.failed.log"))) == 1


# ---------------------------------------------------------------- V-T29 (record part)


def _turn_sfm(sfm: Path, R0: np.ndarray) -> None:
    """Rewrite the SfM's TXT model in a world turned by R0 (points R0·p, cameras turned with it)
    and its record's digest: another reconstruction of the same pictures, whose up is not +z."""
    sparse = sfm / "sparse" / "0"
    model = read_model(sparse)
    for im in model.images.values():
        im.qvec = rotmat_to_quat(quat_to_rotmat(im.qvec) @ R0.T)
    for p in model.points3D.values():
        p.xyz = R0 @ np.asarray(p.xyz, dtype=np.float64)
    write_model(model, sparse)
    rec = SfmRecord.load(sfm / "sfm.json")
    rec.model_sha256 = model_digest(sparse)
    rec.save(sfm / "sfm.json")


def _rot(axis: int, deg: float) -> np.ndarray:
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    i, j = [k for k in range(3) if k != axis]
    R = np.eye(3)
    R[i, i], R[i, j], R[j, i], R[j, j] = c, -s, s, c
    return R


def test_vt29_the_display_up_axis_is_recorded_and_the_model_is_not_turned(make, tmp_path):
    fs, sfm = make("video")
    R0 = _rot(0, 30.0) @ _rot(1, 20.0)
    _turn_sfm(sfm, R0)
    rec, d, _ = _train(fs, sfm, tmp_path / "out")
    up = estimate_up_axis(read_model(sfm / "sparse" / "0"))
    R = np.asarray(rec.display.up_axis_rotation)
    assert np.allclose(R, up.rotation)
    assert not np.allclose(R, np.eye(3))
    assert np.allclose(R @ R.T, np.eye(3)) and np.isclose(np.linalg.det(R), 1.0)
    assert np.allclose(R @ (R0 @ [0.0, 0.0, 1.0]), [0.0, 0.0, 1.0], atol=1e-9)
    assert rec.display.method == "mean_camera_up_v1"
    assert rec.display.applied_to_model_file is False
    assert rec.display.inputs.camera_count == 3
    # The model is the trainer's, untouched by the display rotation: its means are the turned
    # SfM points as they are, and its digest is the file's.
    model = d / rec.model.path
    assert rec.model.sha256 == sha256_file(model)
    pts = read_model(sfm / "sparse" / "0").points3D
    want = np.array([p.xyz for p in pts.values()], dtype=np.float32).astype(np.float64)
    assert np.array_equal(load_gaussians(model).xyz, want)


# ---------------------------------------------------------------- source facts


def test_a_frame_set_with_the_theta_preset_is_recorded_as_the_unverified_preset(make, tmp_path):
    fs, sfm = make("video360", pano_convention=THETA_PRESET)
    rec, _, _ = _train(fs, sfm, tmp_path / "out")
    assert rec.source.camera_preset == "theta"
    assert rec.source.preset_status == "unverified"
    assert rec.source.projection_evidence is None
    pc = rec.source.pano_convention
    assert pc is not None
    assert (pc.az_sign, pc.el_flip, pc.az_offset_deg, pc.vendor) == (
        -1,
        False,
        180.0,
        "RICOH THETA",
    )
    assert pc.source == THETA_PRESET_SOURCE
    assert "theta preset" in pc.source and "unverified" in pc.source


@pytest.mark.parametrize(
    "convention",
    [
        PanoConvention(+1, False, 180.0, THETA_PRESET_SOURCE, "RICOH THETA"),
        PanoConvention(-1, True, 180.0, THETA_PRESET_SOURCE, "RICOH THETA"),
        PanoConvention(-1, False, 0.0, THETA_PRESET_SOURCE, "RICOH THETA"),
        PanoConvention(-1, False, 180.0, THETA_PRESET_SOURCE, "another vendor"),
        PanoConvention(-1, False, 180.0, "Configured", "RICOH THETA"),
    ],
)
def test_only_the_whole_preset_convention_is_the_theta_preset(make, tmp_path, convention):
    """D41: the source string is a free string (``--pano-source``); the record claims the
    preset only when all five fields are the preset's."""
    fs, sfm = make("video360", pano_convention=convention)
    rec, _, _ = _train(fs, sfm, tmp_path / "out")
    assert rec.source.camera_preset is None
    assert rec.source.preset_status is None
    assert rec.source.pano_convention is not None
    assert rec.source.pano_convention.source == convention.source


def test_the_theta_preset_values():
    assert (
        PanoConvention(
            az_sign=-1,
            el_flip=False,
            az_offset_deg=180.0,
            source="theta preset v1 (unverified; docs/PHASE9_CONTRACT.md §5.5)",
            vendor="RICOH THETA",
        )
        == THETA_PRESET
    )
    assert visual_violations([THETA_PRESET_SOURCE]) == []


@pytest.mark.parametrize(
    ("kind", "source", "source_type"),
    [
        ("video", "file", "file"),
        ("video", "folder", "directory"),
        ("image_set", "folder", "directory"),
    ],
)
def test_visual_train_reads_the_source_type_off_the_frame_set(
    make, tmp_path, kind, source, source_type
):
    """D44: ``visual train`` never sees SOURCE, so it records no tree digest."""
    fs, sfm = make(kind, source=source)
    rec_fs, _ = load_frameset(fs)
    facts = source_facts_from_frameset(rec_fs)
    assert facts == SourceFacts(source_type=source_type)
    rec, _, _ = _train(fs, sfm, tmp_path / "out")
    assert rec.source.source_type == source_type
    assert rec.source.source_tree_sha256 is None
    assert (rec.source.source_sha256 is None) == (source_type == "directory")


def test_facts_passed_by_visual_run_are_recorded(make, tmp_path):
    fs, sfm = make("image_set")
    digest = tree_digest(fs.parent / "source")
    rec, _, _ = _train(fs, sfm, tmp_path / "out", source=SourceFacts("directory", digest))
    assert rec.source.source_tree_sha256 == digest


@pytest.mark.parametrize(
    "facts",
    [
        SourceFacts("file"),
        SourceFacts("directory", None, "theta", "unverified"),
        SourceFacts("directory", None, None, None, "absent"),
    ],
)
def test_facts_that_do_not_fit_the_frame_set_are_refused_before_writing(make, tmp_path, facts):
    fs, sfm = make("image_set")
    out = tmp_path / "out"
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, source=facts)
    assert "nothing was written" in _folded(e.value)
    assert sorted(p.name for p in out.iterdir()) == [LOCK_FILE]


def test_a_360_frame_set_without_the_preset_convention_cannot_be_recorded_as_theta(make, tmp_path):
    """A caller's facts never claim the preset for a convention that is not the preset's."""
    fs, sfm = make("video360")
    out = tmp_path / "out"
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, source=SourceFacts("file", None, "theta", "unverified"))
    assert "does not carry the THETA preset's convention" in _folded(e.value)
    assert sorted(p.name for p in out.iterdir()) == [LOCK_FILE]


def test_the_tree_digest_is_the_sorted_relative_paths_and_their_contents(tmp_path):
    root = tmp_path / "photos"
    (root / "sub").mkdir(parents=True)
    (root / "b.png").write_bytes(b"b")
    (root / "sub" / "a.JPG").write_bytes(b"a")
    (root / "Thumbs.db").write_bytes(b"not an image")
    want = sha256_tree_of(
        {"b.png": sha256_file(root / "b.png"), "sub/a.JPG": sha256_file(root / "sub" / "a.JPG")}
    )
    assert tree_digest(root) == want
    assert [p.relative_to(root).as_posix() for p in find_images(root)] == ["b.png", "sub/a.JPG"]
    (root / "desktop.ini").write_bytes(b"x")
    assert tree_digest(root) == want  # only images count
    (root / "b.png").write_bytes(b"B")
    assert tree_digest(root) != want
    (root / "b.png").write_bytes(b"b")
    (root / "sub" / "a.JPG").rename(root / "a.JPG")
    assert tree_digest(root) != want
    with pytest.raises(ContractError):
        tree_digest(tmp_path / "missing")


# ---------------------------------------------------------------- prepare writes nothing


def test_prepare_reads_and_writes_nothing(make, tmp_path):
    fs, sfm = make("video")
    before = _listing(fs.parent)
    prep = prepare_visual_training(fs, sfm, profile="preview", trainer_executor=StandInTrainer())
    assert _listing(fs.parent) == before
    assert prep.data_factor == 4 == prep.profile.data_factor
    assert prep.native is False
    assert prep.runner == "substituted_stand_in_trainer"
    assert prep.trainer_script is None and prep.trainer_sha256 is None
    assert prep.torch_cuda_available == torch_cuda_available()


@pytest.mark.parametrize("name", ["light", "Preview", "", "native trainer", None])
def test_an_unknown_profile_or_executor_name_is_refused(make, tmp_path, name):
    fs, sfm = make("video")
    out = tmp_path / "out"
    with pytest.raises(ContractError):
        if name in ("light", "Preview"):
            _train(fs, sfm, out, profile=name)
        else:
            _train(fs, sfm, out, trainer=_Named(name))
    assert not out.exists()


class _Named(StandInTrainer):
    def __init__(self, name):
        super().__init__()
        self.name = name


def test_the_run_needs_the_write_lock_of_its_out_root(make, tmp_path):
    fs, sfm = make("video")
    prep = prepare_visual_training(fs, sfm, profile="preview", trainer_executor=StandInTrainer())
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(ContractError) as e:
        run_prepared_training(prep, out)
    assert "write lock" in _folded(e.value)
    assert list(out.iterdir()) == []
    with pytest.raises(ContractError):
        clean_stale_visual_partials(out)
    other = tmp_path / "other"
    other.mkdir()
    with write_lock(other):
        assert holds_lock(other) and not holds_lock(out)
        with pytest.raises(ContractError):
            run_prepared_training(prep, out)
    with write_lock(out):
        assert holds_lock(out) and holds_lock(str(out) + "/.")
        _rec, d = run_prepared_training(prep, out)
    assert not holds_lock(out)
    check_visual(d)


def test_stale_visual_partials_are_removed_by_the_lock_holder_and_printed(make, tmp_path):
    out = tmp_path / "out"
    stale = out / "visual_20261216_0a1b2c.partial"
    (stale / "trainer_input").mkdir(parents=True)
    (stale / "log").mkdir()
    (stale / "log" / "train.log").write_bytes(b"x\n")
    kept = [out / "foo.partial", out / "visual_2026_0a1b2c.partial"]
    for k in kept:
        k.mkdir()
    (out / "visual_20261216_ffffff.partial").write_bytes(b"a file, not a run\n")
    (out / "visual_20261216_eeeeee.partial").symlink_to(kept[0], target_is_directory=True)
    fs, sfm = make("video")
    said: list[str] = []
    _rec, d, _ = _train(fs, sfm, out, echo=said.append)
    assert not stale.exists()
    assert all(k.is_dir() for k in kept)
    assert (out / "visual_20261216_ffffff.partial").is_file()
    assert (out / "visual_20261216_eeeeee.partial").is_symlink()
    assert [s for s in said if str(stale) in s] == [said[0]]
    assert "removed" in said[0]
    assert visual_violations(said) == []
    check_visual(d)


# ---------------------------------------------------------------- the native trainer seam


def _child_env(**extra: str) -> dict[str, str]:
    """The child imports the same minegs tree as this test run."""
    root = str(Path(train_mod.__file__).resolve().parents[2])
    path = [root, *filter(None, [os.environ.get("PYTHONPATH")])]
    return {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(path),
        "PYTHONDONTWRITEBYTECODE": "1",
        **extra,
    }


def test_the_native_trainer_appends_to_the_log_and_returns_the_exit_code(tmp_path, monkeypatch):
    monkeypatch.setenv("MINEGS_TEST_PARENT_VAR", "parent")
    log = tmp_path / "train.log"
    log.write_bytes(b"earlier\n")
    code = (
        "import os, sys; print('out', os.environ['MINEGS_TEST_PARENT_VAR'], "
        "os.environ['MINEGS_TEST_CHILD_VAR']); sys.stdout.flush(); "
        "sys.stderr.write('err\\n'); sys.exit(3)"
    )
    rc = NativeTrainer()([sys.executable, "-c", code], {"MINEGS_TEST_CHILD_VAR": "child"}, log)
    assert rc == 3
    assert log.read_bytes().splitlines() == [b"earlier", b"out parent child", b"err"]
    assert NativeTrainer.name == "native"


def test_a_trainer_that_cannot_start_is_a_contract_error(tmp_path):
    with pytest.raises(ContractError) as e:
        NativeTrainer()([str(tmp_path / "no_python"), "x"], {}, tmp_path / "train.log")
    assert "could not start the trainer" in _folded(e.value)


def test_the_native_trainer_shares_every_write_lock_this_process_holds(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    assert held_lock_fds() == ()
    probe = (
        "import os, sys; fds = [int(x) for x in sys.argv[1].split(',')]; "
        "inodes = [os.fstat(fd).st_ino for fd in fds]; "
        "want = sorted(os.stat(p).st_ino for p in sys.argv[2:]); "
        "sys.exit(0 if sorted(inodes) == want else 5)"
    )
    with write_lock(a), write_lock(b):
        fds = held_lock_fds()
        assert len(fds) == 2 and all(os.get_inheritable(fd) is False for fd in fds)
        argv = [sys.executable, "-c", probe, ",".join(map(str, fds))]
        argv += [str(a / LOCK_FILE), str(b / LOCK_FILE)]
        assert NativeTrainer()(argv, {}, tmp_path / "train.log") == 0
        assert all(os.get_inheritable(fd) is False for fd in fds)  # the parent's stay private
    assert held_lock_fds() == ()


def test_an_interrupted_native_run_stops_the_trainer_before_the_interrupt_rises(
    tmp_path, monkeypatch
):
    started: list[subprocess.Popen] = []

    class InterruptedPopen(subprocess.Popen):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            started.append(self)
            self._interrupted = False

        def wait(self, timeout=None):
            if timeout is None and not self._interrupted:
                self._interrupted = True
                raise KeyboardInterrupt
            return super().wait(timeout)

    monkeypatch.setattr(train_mod.subprocess, "Popen", InterruptedPopen)
    monkeypatch.setattr(train_mod, "TRAINER_STOP_GRACE", 0.3)
    sleeper = [sys.executable, "-c", "import time; time.sleep(120)"]
    try:
        with pytest.raises(KeyboardInterrupt):
            NativeTrainer()(sleeper, {}, tmp_path / "train.log")
        (proc,) = started
        assert proc.returncode == -signal.SIGKILL  # given the grace, then killed and reaped
        with pytest.raises(ProcessLookupError):
            os.kill(proc.pid, 0)
    finally:
        for p in started:
            if p.poll() is None:
                p.kill()
                p.wait()


_BLOCKING_TRAINER = """
import os, sys, time
from pathlib import Path

here = Path(__file__).resolve().parent
tmp = here / "started.tmp"
tmp.write_text(str(os.getpid()), encoding="utf-8")
tmp.replace(here / "started")
deadline = time.monotonic() + 120
while not (here / "release").exists() and time.monotonic() < deadline:
    time.sleep(0.05)
sys.exit(0)
"""

_GATE = """
import hashlib, sys
from pathlib import Path

import minegs.visual.train as train

fs, sfm, out, script = sys.argv[1:5]
# The native route on a CPU host: the pinned digest is the fixture trainer's, CUDA is reported.
train.UPSTREAM_TRAINER_SHA256 = hashlib.sha256(Path(script).read_bytes()).hexdigest()
train.torch_cuda_available = lambda: True
train.gsplat_version = lambda: None
train.cuda_gpu_model = lambda: None
train.train_visual(fs, sfm, out, profile="preview")
"""


def _wait_for(path: Path, proc: subprocess.Popen, what: str) -> None:
    deadline = time.monotonic() + 60
    while not path.exists():
        if proc.poll() is not None:
            _, err = proc.communicate()
            raise AssertionError(f"{what} exited early: {err.decode(errors='replace')}")
        if time.monotonic() > deadline:
            raise AssertionError(f"{what} did not start within 60 s")
        time.sleep(0.05)


def _lock_is_free(directory: Path) -> bool:
    try:
        with write_lock(directory):
            return True
    except ContractError:
        return False


def test_a_trainer_that_outlives_its_killed_gate_keeps_the_write_lock(make, tmp_path):
    """§4.1: the lock holder deletes a ``.partial`` only when its writer is dead. The native
    trainer shares the gate's lock, so a gate killed mid-training (SIGKILL: none of its own
    cleanup runs) leaves the lock taken until the orphaned trainer exits too."""
    fs, sfm = make("image_set")
    out = tmp_path / "out"
    tdir = tmp_path / "trainer"
    tdir.mkdir()
    script = tdir / "simple_trainer.py"
    script.write_text(_BLOCKING_TRAINER, encoding="utf-8")
    gate = subprocess.Popen(
        [sys.executable, "-c", _GATE, str(fs), str(sfm), str(out), str(script)],
        env=_child_env(MINEGS_GSPLAT_TRAINER=str(script)),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    trainer_pid = None
    try:
        _wait_for(tdir / "started", gate, "the gate")
        trainer_pid = int((tdir / "started").read_text(encoding="utf-8"))
        (partial,) = out.glob("visual_*.partial")
        assert (partial / "trainer_input" / "sparse" / "0" / "cameras.bin").is_file()
        before = _listing(out)
        gate.kill()  # SIGKILL
        gate.communicate(timeout=60)
        os.kill(trainer_pid, 0)  # the trainer still runs, orphaned

        said: list[str] = []
        with pytest.raises(ContractError) as e:
            _train(fs, sfm, out, echo=said.append)
        msg = _folded(e.value)
        assert f"{CONTENTION} {out.absolute()}" in msg
        assert said == []
        assert _listing(out) == before  # its .partial is still there, untouched
    finally:
        (tdir / "release").write_text("go\n", encoding="utf-8")
        if gate.poll() is None:
            gate.kill()
            gate.communicate(timeout=60)

    deadline = time.monotonic() + 60
    while not _lock_is_free(out):
        assert time.monotonic() < deadline, "the trainer did not release the lock within 60 s"
        time.sleep(0.05)
    said = []
    _rec, d, _ = _train(fs, sfm, out, echo=said.append)
    assert not partial.exists()
    assert any(str(partial) in s and "removed" in s for s in said)
    check_visual(d)


def test_the_lock_module_tracks_only_the_locks_held_now(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    assert not holds_lock(d)
    with write_lock(d):
        (fd,) = held_lock_fds()
        assert os.fstat(fd).st_ino == os.stat(d / LOCK_FILE).st_ino
        assert holds_lock(d)
        with pytest.raises(ContractError), write_lock(d):
            pass
        assert holds_lock(d) and held_lock_fds() == (fd,)
    with pytest.raises(RuntimeError), write_lock(d):
        assert holds_lock(d)
        raise RuntimeError
    assert not holds_lock(d) and held_lock_fds() == ()
    assert lock_mod._HELD == {}


# ---------------------------------------------------------------- wording (§5.2)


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


@pytest.mark.parametrize("module", [train_mod, theta_mod])
def test_every_message_fragment_passes_the_visual_wording_guard(module):
    strings = _non_docstring_literals(Path(module.__file__))
    assert strings
    assert visual_violations(strings) == []
