"""The visual run's trainer input (docs/PHASE9_CONTRACT.md §5.3 2–5, AD-5, §7).

V-T14 (stray files stay out of ``images/``; an injected ``images_<f>/`` file is refused), V-T15
(unit: a factor that does not divide a camera size), V-T16 (unit: a model without 3D points),
V-T17 (a second, binary-only component), V-T18 (camera model id 6), V-T53 (COLMAP's ``.bin`` is
never what the trainer reads), the binary round trip, ``stage_downscaled``'s modes and refusals,
the ``.jpg`` post-training set check, and the 360-only record values ``rig_frames`` and
``crop_intrinsics_drift``. Inputs are made by Phase 3's own ``build_frameset`` and ``run_sfm``
with a stand-in SfM (``tests/visual_fakes.py``), so every record digest is Phase 3's.
"""

from __future__ import annotations

import ast
import copy
import json
import os
import posixpath
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pytest
from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.ingest.common import colmap_io
from minegs.ingest.common.colmap_io import (
    CAMERA_MODEL_IDS,
    Camera,
    ColmapModel,
    read_model,
    read_model_binary,
    write_model,
)
from minegs.ingest.video.dedup_blur import select_frames
from minegs.ingest.video.models import FrameSetRecord, check_frameset, load_frameset
from minegs.ingest.video.sfm.base import SfMRun
from minegs.ingest.video.sfm.models import SfmRecord, check_sfm, load_sfm, model_digest
from minegs.ingest.video.sfm.run import enumerate_components, run_sfm
from minegs.visual import trainer_input as ti_mod
from minegs.visual.records import SPARSE_BIN_FILES, TrainerInputBlock, minegs_strings, record_keys
from minegs.visual.trainer_input import (
    TRAINER_CAMERA_MODELS,
    build_trainer_input,
    check_divisible,
    check_sfm_model,
    count_model_dirs,
    crop_intrinsics_drift,
    relative_files,
    rig_frames,
    verify_upstream_png_set,
)
from minegs.visual.up_axis import estimate_up_axis
from minegs.viz.wording import visual_key_violations, visual_violations

from test_phase3_crop_rig import colmap_frames
from visual_fakes import (
    STAND_IN_RING,
    StandInSfm,
    build_inputs,
    colmap_rig_frames,
    dummy_video,
    plant_bin_component,
    plant_cameras_bin,
    textured_frames,
    tiny_model,
    view_directory_rig_config,
)


@dataclass
class Inputs:
    root: Path
    fs: Path
    sfm: Path
    rec_fs: FrameSetRecord
    rec_sfm: SfmRecord

    @property
    def ti(self) -> Path:
        return self.root / "visual" / "v.partial" / "trainer_input"

    def model(self) -> ColmapModel:
        return check_sfm_model(self.sfm, self.rec_sfm)

    def build(self, data_factor: int) -> ti_mod.TrainerInputFacts:
        return build_trainer_input(
            self.ti, self.fs, self.rec_fs, self.model(), self.rec_sfm, data_factor
        )


def _inputs(root: Path) -> Inputs:
    rec_fs, fs = load_frameset(root / "frameset")
    rec_sfm, sfm = load_sfm(root / "sfm")
    return Inputs(root, fs, sfm, rec_fs, rec_sfm)


@pytest.fixture(scope="module")
def _built(tmp_path_factory):
    return {"root": tmp_path_factory.mktemp("inputs"), "trees": {}}


@pytest.fixture
def make(_built, tmp_path):
    """``make(kind, **build_inputs kwargs, sfm={StandInSfm kwargs})``: a fresh copy of inputs
    built once per module for each distinct request."""

    def _make(kind: str = "video", *, sfm: dict | None = None, **kw) -> Inputs:
        key = repr((kind, sorted(kw.items()), sorted((sfm or {}).items())))
        trees = _built["trees"]
        if key not in trees:
            root = _built["root"] / f"b{len(trees)}"
            build_inputs(root, kind, sfm=StandInSfm(**(sfm or {})), **kw)
            trees[key] = root
        dst = tmp_path / f"case{len(list(tmp_path.iterdir()))}"
        shutil.copytree(trees[key], dst)
        return _inputs(dst)

    return _make


def _snapshot(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): (sha256_file(p) if p.is_file() else "dir")
        for p in sorted(root.rglob("*"))
    }


def _record_names(inp: Inputs) -> set[str]:
    return {e.name for e in inp.rec_fs.images}


# ---------------------------------------------------------------- the stand-ins themselves


@pytest.mark.parametrize(
    "suffix", [".png", ".jpg", ".JPG", ".jpeg", (".png", ".jpg", ".png", ".jpeg")]
)
def test_textured_frames_survive_phase3_selection(tmp_path, suffix):
    paths = textured_frames(tmp_path / "f", 4, (64, 48), suffix=suffix)
    decisions = select_frames(paths, 60.0, 6)
    assert [d.keep for d in decisions] == [True] * 4
    assert [p.name for p in paths] == [
        f"v_{i + 1:06d}{s}"
        for i, s in enumerate([suffix] * 4 if isinstance(suffix, str) else suffix)
    ]


def test_textured_equirect_frames_are_two_to_one(tmp_path):
    textured_frames(tmp_path / "ok", 2, (256, 128), equirect=True)
    with pytest.raises(ValueError, match="2:1"):
        textured_frames(tmp_path / "no", 2, (200, 128), equirect=True)
    assert dummy_video(tmp_path / "v" / "clip.mp4").read_bytes().startswith(b"stand-in video")


def test_stand_in_sfm_writes_a_model_consistent_with_the_images(make):
    inp = make("video", size=(64, 48))
    model = read_model(inp.sfm / "sparse" / "0")
    assert inp.rec_sfm.backend == "substituted_colmap_global"
    assert inp.rec_sfm.real_sfm_execution is False and inp.rec_sfm.commands == []
    assert inp.rec_sfm.options["camera_model"] == "SIMPLE_PINHOLE"
    assert [(c.model, c.width, c.height) for c in model.cameras.values()] == [
        ("SIMPLE_PINHOLE", 64, 48)
    ]
    assert {im.name for im in model.images.values()} == _record_names(inp)
    xyz = model.points_xyz()
    assert len(xyz) == 600 and xyz[:, 0].min() == -6.0 and xyz[:, 0].max() == 6.0
    counts, _ = np.histogram(xyz[:, 0], bins=np.arange(-6.0, 6.0 + 1e-9, 2.0))
    assert counts.min() >= 95  # ≈ 100 per 2-unit bin (V-T6 needs >= 2 populated bins)
    assert all(len(p.image_ids) == 2 for p in model.points3D.values())
    assert all(len(im.xys) > 0 for im in model.images.values())
    # camera up (−y) is world +z, so the display up axis of a stand-in model is the identity
    up = estimate_up_axis(model)
    assert np.allclose(up.rotation, np.eye(3))


def test_stand_in_sfm_gives_crops_their_rig_cameras(make):
    inp = make("video360")
    model = read_model(inp.sfm / "sparse" / "0")
    assert len(model.cameras) == STAND_IN_RING.n_yaw
    assert {c.model for c in model.cameras.values()} == {"PINHOLE"}
    by_view = {c.view: c for c in inp.rec_fs.crops}
    for im in model.images.values():
        cam = model.cameras[im.camera_id]
        crop = by_view[im.name.split("/")[0]]
        assert (cam.width, cam.height) == (crop.width, crop.height)
        assert np.allclose(cam.params, crop.camera_params(), rtol=1e-9)
    assert np.allclose(estimate_up_axis(model).rotation, np.eye(3), atol=1e-9)


def test_stand_in_sfm_groups_rig_frames_as_colmap_does(make):
    """The stand-in's ``rigs.txt``/``frames.txt`` follow COLMAP 4's ``ApplyRigConfig`` over the
    rig config ``run_sfm`` wrote. With Phase 3's crop names and prefix (P10-14 b) each frame holds
    exactly the crops of one panorama, by ``crops[].parent_frame`` rather than by name, and each
    crop's pose is its sensor's ``cam_from_rig`` after its frame's ``rig_from_world``. With the
    prefix cut back to ``<view>/`` (before P10-14) every crop is a frame of its own, and the
    digest-covered model is the same."""
    inp = make("video360", sfm={"frames": "rig_config"})
    assert inp.rec_sfm.options["rig_config"] == "rig_config.json"
    config = json.loads((inp.sfm / "rig_config.json").read_text(encoding="utf-8"))
    views = [v.name for v in STAND_IN_RING.crops()]
    assert [c["image_prefix"] for c in config[0]["cameras"]] == [f"{v}/{v}_" for v in views]
    model = read_model(inp.sfm / "sparse" / "0")
    images = model.images
    names = [images[i].name for i in sorted(images)]
    panoramas: dict[str, set[str]] = {}
    for crop in inp.rec_fs.crops:
        panoramas.setdefault(crop.parent_frame, set()).add(crop.name)
    assert len(panoramas) == 3 and {len(v) for v in panoramas.values()} == {len(views)}
    frames = [{images[i].name for _cid, i in f.image_ids} for f in model.frames.values()]
    assert sorted(map(sorted, frames)) == sorted(map(sorted, panoramas.values()))

    (rig,) = model.rigs.values()
    camera_of = {posixpath.dirname(images[i].name): images[i].camera_id for i in images}
    ref = next(c for c in config[0]["cameras"] if c.get("ref_sensor"))
    assert rig.sensors[0].sensor_from_rig is None
    assert rig.sensors[0].camera_id == camera_of[posixpath.dirname(ref["image_prefix"])]
    assert sorted(s.camera_id for s in rig.sensors) == sorted(model.cameras)
    sensor = {s.camera_id: s.sensor_from_rig for s in rig.sensors}
    for f in model.frames.values():
        assert f.rig_id == rig.id
        for cid, iid in f.image_ids:
            assert cid == images[iid].camera_id
            pose = f.rig_from_world if sensor[cid] is None else sensor[cid] @ f.rig_from_world
            # each pose went through the TXT model's 10 significant digits (colmap_io._fmt)
            assert np.allclose(pose.matrix(), images[iid].cam_from_world.matrix(), atol=1e-8)

    # The stand-in's rule is the one tests/test_phase3_crop_rig.py states for COLMAP.
    groups, hits = colmap_rig_frames(config, names)
    assert (groups, hits) == colmap_frames(config, names)
    assert [set(g) for g in groups.values()] == frames
    assert hits == [3] * len(views)

    bare = make("video360", sfm={"frames": "view_directory"})
    assert bare.rec_sfm.model_sha256 == inp.rec_sfm.model_sha256
    bare_model = read_model(bare.sfm / "sparse" / "0")
    bare_frames = [[i for _c, i in f.image_ids] for f in bare_model.frames.values()]
    assert sorted(bare_frames) == [[i] for i in sorted(images)]
    old = view_directory_rig_config(config)
    assert [c["image_prefix"] for c in old[0]["cameras"]] == [f"{v}/" for v in views]
    assert colmap_rig_frames(old, names) == colmap_frames(old, names)
    assert [len(g) for g in colmap_rig_frames(old, names)[0].values()] == [1] * len(names)

    video = make("video", sfm={"frames": "rig_config"})
    video_model = read_model(video.sfm / "sparse" / "0")
    assert [len(r.sensors) for r in video_model.rigs.values()] == [1]
    assert [[i] for i in sorted(video_model.images)] == [
        [i for _c, i in f.image_ids] for f in video_model.frames.values()
    ]
    with pytest.raises(ValueError, match="frames 'per_pano'"):
        StandInSfm(frames="per_pano")


@pytest.mark.parametrize(
    ("rig_config", "names", "frames"),
    [
        # the frame name is what follows the *last* occurrence of the prefix (rfind)
        (
            [{"cameras": [{"image_prefix": "a/a_"}]}],
            ["a/a_a/a_x.png", "a/a_x.png"],
            {(0, "x.png"): ["a/a_a/a_x.png", "a/a_x.png"]},
        ),
        # an empty prefix starts no name; an image no camera holds is a frame of its own
        (
            [{"cameras": [{"image_prefix": ""}, {"image_prefix": "b/"}]}],
            ["x.png", "b/x.png", "c/x.png"],
            {(0, "x.png"): ["b/x.png"], (None, "x.png"): ["x.png"], (None, "c/x.png"): ["c/x.png"]},
        ),
        # each rig keeps its own frame map, in frame-name order
        (
            [{"cameras": [{"image_prefix": "a/"}]}, {"cameras": [{"image_prefix": "b/"}]}],
            ["b/2.png", "a/2.png", "a/1.png", "b/1.png"],
            {
                (0, "1.png"): ["a/1.png"],
                (0, "2.png"): ["a/2.png"],
                (1, "1.png"): ["b/1.png"],
                (1, "2.png"): ["b/2.png"],
            },
        ),
    ],
)
def test_the_stand_in_frame_rule_is_colmaps(rig_config, names, frames):
    groups, hits = colmap_rig_frames(rig_config, names)
    assert groups == frames and list(groups) == list(frames)
    assert (groups, hits) == colmap_frames(rig_config, names)


def test_stand_in_sfm_records_its_calls_and_can_fail(tmp_path):
    sfm = StandInSfm()
    fs, _ = build_inputs(tmp_path / "a", "image_set", source="folder", sfm=sfm)
    assert len(sfm.calls) == 1 and sfm.calls[0][0] == fs / "images"
    failing = StandInSfm(fail=True)
    with pytest.raises(ContractError, match="asked to fail"):
        run_sfm(fs, tmp_path / "sfm2", executor=failing)
    assert not (tmp_path / "sfm2").exists() and len(failing.calls) == 1


# ---------------------------------------------------------------- §5.3 2: the SfM model


def test_count_model_dirs_counts_binary_and_text_model_directories(tmp_path):
    sparse = tmp_path / "sparse"
    assert count_model_dirs(sparse) == []
    for name, marker in (("0", "cameras.txt"), ("1", "cameras.bin"), ("2", "images.bin")):
        (sparse / name).mkdir(parents=True)
        (sparse / name / marker).write_bytes(b"")
    (sparse / "notes.txt").write_text("x\n", encoding="utf-8")
    assert count_model_dirs(sparse) == [sparse / "0", sparse / "1"]
    (sparse / "cameras.bin").write_bytes(b"")
    assert count_model_dirs(sparse) == [sparse, sparse / "0", sparse / "1"]


def test_trainer_camera_models_are_colmap_ids_zero_to_five():
    assert TRAINER_CAMERA_MODELS == (
        "SIMPLE_PINHOLE",
        "PINHOLE",
        "SIMPLE_RADIAL",
        "RADIAL",
        "OPENCV",
        "OPENCV_FISHEYE",
    )
    assert [CAMERA_MODEL_IDS[m] for m in TRAINER_CAMERA_MODELS] == [0, 1, 2, 3, 4, 5]


def test_a_checked_model_is_the_digest_covered_text_model(make):
    inp = make("video")
    model = check_sfm_model(inp.sfm, inp.rec_sfm)
    txt = read_model(inp.sfm / "sparse" / "0")
    assert ti_mod.model_differences(txt, model) == []
    (inp.sfm / "sparse" / "0" / "points3D.txt").write_text("# emptied\n", encoding="utf-8")
    with pytest.raises(ContractError, match="hashes to"):
        check_sfm_model(inp.sfm, inp.rec_sfm)


@pytest.mark.parametrize("planted", ["binary_only", "cameras_txt_only", "full_text", "in_sparse"])
def test_vt17_a_second_model_directory_is_refused(make, planted):
    inp = make("video")
    sparse = inp.sfm / "sparse"
    if planted == "binary_only":
        plant_bin_component(inp.sfm, "1")
    elif planted == "cameras_txt_only":
        (sparse / "1").mkdir()
        shutil.copy2(sparse / "0" / "cameras.txt", sparse / "1" / "cameras.txt")
    elif planted == "full_text":
        write_model(read_model(sparse / "0"), sparse / "1")
    else:
        shutil.copy2(sparse / "0" / "cameras.txt", sparse / "cameras.txt")
    check_sfm(inp.rec_sfm, inp.sfm)  # the record's own digest still holds
    if planted in ("binary_only", "cameras_txt_only"):
        assert enumerate_components(sparse) == [sparse / "0"]  # Phase 3 sees one (O-11)
    before = _snapshot(inp.root)
    with pytest.raises(ContractError) as e:
        check_sfm_model(inp.sfm, inp.rec_sfm)
    msg = " ".join(str(e.value).split())
    assert "holds 2 model directories" in msg and "nothing was written" in msg
    assert _snapshot(inp.root) == before


def test_the_one_model_directory_must_be_the_records(make):
    inp = make("video")
    model_dir = inp.sfm / "model"
    shutil.move(inp.sfm / "sparse" / "0", model_dir)
    plant_bin_component_dir = inp.sfm / "sparse" / "1"
    colmap_io.write_model_binary(read_model(model_dir), plant_bin_component_dir)
    rec = inp.rec_sfm.model_copy(update={"model_dir": "model"})
    check_sfm(rec, inp.sfm)
    with pytest.raises(
        ContractError, match=r"the one model directory under .* is 1, but the record"
    ):
        check_sfm_model(inp.sfm, rec)
    shutil.rmtree(plant_bin_component_dir)
    with pytest.raises(ContractError, match="holds 0 model directories"):
        check_sfm_model(inp.sfm, rec)


def test_vt16_a_model_without_3d_points_is_refused_and_nothing_is_written(make):
    inp = make("video", sfm={"points": 0})
    assert inp.rec_sfm.points == 0 and inp.rec_sfm.registered_images == 3
    check_sfm(inp.rec_sfm, inp.sfm)  # Phase 3 records it as a normal reconstruction (A13)
    plant_cameras_bin(inp.sfm, [70.0, 32.0, 24.0])  # COLMAP's .bin beside it: still no points
    before = _snapshot(inp.root)
    with pytest.raises(ContractError) as e:
        check_sfm_model(inp.sfm, inp.rec_sfm)
    msg = " ".join(str(e.value).split())
    assert "has no 3D points (3 registered images)" in msg
    assert "§2.1 A13" in msg and "nothing was written" in msg
    assert _snapshot(inp.root) == before
    assert not (inp.root / "visual").exists()


def test_a_model_without_a_registered_image_is_refused(make):
    names = tuple(f"v_{i:06d}.png" for i in (1, 2, 3))
    inp = make("video", sfm={"unregistered": names})
    assert inp.rec_sfm.registered_images == 0
    with pytest.raises(ContractError, match="has no registered image"):
        check_sfm_model(inp.sfm, inp.rec_sfm)


@pytest.mark.parametrize("camera_model", ["FULL_OPENCV", "THIN_PRISM_FISHEYE"])
def test_vt18_a_camera_model_outside_ids_zero_to_five_is_refused(make, camera_model):
    inp = make("video", sfm={"camera_model": camera_model})
    assert read_model(inp.sfm / "sparse" / "0").cameras[1].model == camera_model
    before = _snapshot(inp.root)
    with pytest.raises(ContractError) as e:
        check_sfm_model(inp.sfm, inp.rec_sfm)
    msg = " ".join(str(e.value).split())
    assert f"camera 1 is {camera_model}" in msg
    assert "(ids 0–5)" in msg and "§2.1 A3" in msg and "nothing was written" in msg
    assert _snapshot(inp.root) == before


@pytest.mark.parametrize("camera_model", TRAINER_CAMERA_MODELS)
def test_every_camera_model_the_trainer_reads_is_accepted(make, camera_model):
    inp = make("video", sfm={"camera_model": camera_model})
    facts = inp.build(4)
    assert [c["model"] for c in facts.cameras_as_read] == [camera_model]
    assert read_model_binary(inp.ti / "sparse" / "0").cameras[1].model == camera_model


def _model_executor(model: ColmapModel):
    def _run(_images_dir: Path, work_dir: Path, _opts) -> SfMRun:
        write_model(model, work_dir / "sparse" / "0")
        return SfMRun(sparse_root=work_dir / "sparse", commands=[], log=None)

    return _run


@pytest.mark.parametrize(
    ("defect", "phrase"),
    [
        ("track_to_missing_image", "point tracks name images [99]"),
        ("image_to_missing_camera", "images name cameras [7]"),
        ("duplicate_name", "appear more than once"),
    ],
)
def test_a_model_whose_references_do_not_resolve_is_refused(tmp_path, defect, phrase):
    fs, _ = build_inputs(tmp_path / "a", "video")
    model = tiny_model(20)  # names v_000001.png … v_000003.png, like the frame set
    if defect == "track_to_missing_image":
        p = model.points3D[1]
        p.image_ids, p.point2D_idxs = np.array([1, 99]), np.array([0, 0])
    elif defect == "image_to_missing_camera":
        model.images[2].camera_id = 7
    else:
        model.images[3].name = model.images[1].name
    rec_sfm, sfm = run_sfm(fs, tmp_path / "sfm_bad", executor=_model_executor(model))
    with pytest.raises(ContractError, match=re.escape(phrase)):
        check_sfm_model(sfm, rec_sfm)


# ---------------------------------------------------------------- §5.3 5: divisibility (V-T15)


def test_vt15_a_factor_that_does_not_divide_a_camera_size_is_refused(make):
    inp = make("video", size=(66, 50))
    model = inp.model()
    check_divisible(model, 2)
    with pytest.raises(ContractError) as e:
        check_divisible(model, 4)
    assert "data_factor 4 does not divide camera 1 66x50" in " ".join(str(e.value).split())
    before = _snapshot(inp.root)
    with pytest.raises(ContractError, match="does not divide camera 1 66x50"):
        inp.build(4)
    assert _snapshot(inp.root) == before and not inp.ti.parent.exists()
    facts = inp.build(2)
    assert facts.downscale["folder"] == "images_2"


def test_divisibility_is_checked_for_every_camera():
    model = tiny_model()
    model.cameras[2] = Camera(2, "PINHOLE", 64, 50, [50.0, 50.0, 32.0, 25.0])
    check_divisible(model, 2)
    with pytest.raises(ContractError, match=r"camera 2 64x50") as e:
        check_divisible(model, 4)
    assert "camera 1" not in str(e.value)


# ---------------------------------------------------------------- §5.3 3: images/ (V-T14)


def test_vt14_stray_files_in_the_frame_set_never_reach_the_trainer(make):
    inp = make("video")
    images = inp.fs / "images"
    (images / "Thumbs.db").write_bytes(b"\x00thumbs")
    (images / "desktop.ini").write_text("[.ShellClassInfo]\n", encoding="utf-8")
    check_frameset(inp.rec_fs, inp.fs)  # Phase 3 does not refuse non-image files
    facts = inp.build(4)
    assert relative_files(inp.ti / "images") == _record_names(inp)
    assert relative_files(inp.ti / "images_4") == _record_names(inp)
    assert facts.images == 3


def test_vt14_stray_files_in_a_360_view_folder_never_reach_the_trainer(make):
    inp = make("video360")
    (inp.fs / "images" / "Thumbs.db").write_bytes(b"\x00thumbs")
    (inp.fs / "images" / "p0y03" / "desktop.ini").write_text("[x]\n", encoding="utf-8")
    check_frameset(inp.rec_fs, inp.fs)
    facts = inp.build(1)
    assert relative_files(inp.ti / "images") == _record_names(inp)
    assert facts.images == len(inp.rec_fs.images) == 24
    assert sorted(p.name for p in inp.ti.iterdir()) == ["images", "sparse"]


def _wrap_stage_downscaled(monkeypatch, after):
    real = ti_mod.stage_downscaled

    def wrapped(staged_dir, names, factor):
        out = real(staged_dir, names, factor)
        after(Path(staged_dir) / f"images_{factor}")
        return out

    monkeypatch.setattr(ti_mod, "stage_downscaled", wrapped)


@pytest.mark.parametrize("extra", ["desktop.ini", "Thumbs.db", "sub/desktop.ini", "v_000000.png"])
def test_vt14_a_file_injected_into_the_downscaled_folder_is_refused(make, monkeypatch, extra):
    inp = make("video")

    def inject(folder: Path) -> None:
        (folder / extra).parent.mkdir(parents=True, exist_ok=True)
        (folder / extra).write_bytes(b"[x]\n")

    _wrap_stage_downscaled(monkeypatch, inject)
    with pytest.raises(ContractError) as e:
        inp.build(4)
    msg = " ".join(str(e.value).split())
    assert "images_4: its files are not the same set as" in msg
    assert f"extra ['{extra}']" in msg and "§2.1 A8" in msg


def test_vt14_a_file_missing_from_the_downscaled_folder_is_refused(make, monkeypatch):
    inp = make("video")
    _wrap_stage_downscaled(monkeypatch, lambda folder: (folder / "v_000002.png").unlink())
    with pytest.raises(ContractError, match=r"missing \['v_000002.png'\]"):
        inp.build(2)


def test_the_trainer_gets_every_record_image_including_unregistered_ones(make):
    inp = make("video", sfm={"unregistered": ("v_000002.png",)})
    assert inp.rec_sfm.registered_images == 2
    facts = inp.build(4)
    assert facts.images == 3
    assert relative_files(inp.ti / "images") == _record_names(inp)
    assert relative_files(inp.ti / "images_4") == _record_names(inp)
    assert {im.name for im in facts.model_as_read.images.values()} == {
        "v_000001.png",
        "v_000003.png",
    }


def test_images_are_hardlinks_of_the_record_images_with_their_digests(make):
    inp = make("video360")
    facts = inp.build(1)
    assert facts.link_mode == "hardlink"
    for entry in inp.rec_fs.images:
        dst = inp.ti / "images" / entry.name
        assert os.path.samefile(dst, inp.fs / "images" / entry.name)
        assert sha256_file(dst) == entry.sha256
    for dirpath, dirnames, _ in os.walk(inp.ti):
        assert not [d for d in dirnames if Path(dirpath, d).is_symlink()]


def test_the_link_mode_is_read_off_the_files(make, monkeypatch):
    real_link = os.link
    calls = {"n": 0}

    def no_link(src, dst, *a, **k):
        raise OSError("cross-device link")

    def every_other(src, dst, *a, **k):
        calls["n"] += 1
        if calls["n"] % 2:
            raise OSError("cross-device link")
        return real_link(src, dst, *a, **k)

    inp = make("video")
    monkeypatch.setattr(os, "link", no_link)
    assert inp.build(4).link_mode == "copy"
    assert not os.path.samefile(
        inp.ti / "images" / "v_000001.png", inp.fs / "images" / "v_000001.png"
    )
    inp2 = make("video")
    monkeypatch.setattr(os, "link", every_other)
    assert inp2.build(4).link_mode == "mixed"


def test_an_image_that_does_not_hash_to_its_record_digest_is_refused(make, monkeypatch):
    inp = make("video")

    def bad_copy(src: Path, dst: Path) -> None:
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(Path(src).read_bytes() + b"\x00")

    monkeypatch.setattr(ti_mod, "_link_or_copy", bad_copy)
    with pytest.raises(ContractError, match="does not hash to frame set"):
        inp.build(4)


def test_a_model_image_outside_the_frame_set_is_refused_before_writing(make):
    inp = make("video")
    model = inp.model()
    model.images[1].name = "stranger.png"
    with pytest.raises(ContractError, match=r"registered images \['stranger.png'\] that are not"):
        build_trainer_input(inp.ti, inp.fs, inp.rec_fs, model, inp.rec_sfm, 4)
    assert not inp.ti.parent.exists()


def test_a_record_image_name_that_is_not_canonical_is_refused(make):
    # "./v_000001.png" names the same file, but upstream lists images/ as "v_000001.png" and
    # looks the model's name up in that list (colmap.py:191-199): the two must be one string.
    inp = make("video")
    model = inp.model()
    odd = "./v_000001.png"
    entries = [
        e.model_copy(update={"name": odd}) if e.name == "v_000001.png" else e
        for e in inp.rec_fs.images
    ]
    rec_fs = inp.rec_fs.model_copy(update={"images": entries})
    next(im for im in model.images.values() if im.name == "v_000001.png").name = odd
    with pytest.raises(ContractError) as e:
        build_trainer_input(inp.ti, inp.fs, rec_fs, model, inp.rec_sfm, 4)
    msg = " ".join(str(e.value).split())
    assert "images: its files are not the same set as the record's images" in msg
    assert "missing ['./v_000001.png']" in msg


def test_an_existing_trainer_input_is_never_written_into(make):
    inp = make("video")
    inp.ti.mkdir(parents=True)
    (inp.ti / "keep.txt").write_text("mine\n", encoding="utf-8")
    with pytest.raises(ContractError, match="already exists"):
        inp.build(4)
    assert relative_files(inp.ti) == {"keep.txt"}


@pytest.mark.parametrize("factor", [0, 3, 8, True, 2.0, "2", None])
def test_a_data_factor_outside_one_two_four_is_refused_before_writing(make, factor):
    inp = make("video")
    with pytest.raises(ContractError, match="a visual run's data_factor is one of 1, 2, 4"):
        inp.build(factor)
    assert not inp.ti.parent.exists()


def test_a_write_failure_is_a_contract_error(make, monkeypatch):
    inp = make("video")

    def full(*_a, **_k):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(colmap_io, "write_model_binary", full)
    with pytest.raises(ContractError, match="cannot write the trainer input"):
        inp.build(4)


# ---------------------------------------------------------------- §5.3 4: sparse/0 (V-T53)


@pytest.mark.parametrize("kind", ["video", "video360"])
def test_vt53_colmaps_bin_is_never_what_the_trainer_reads(make, kind):
    inp = make(kind, sfm={"frames": "rig_config"} if kind == "video360" else {})
    sparse = inp.sfm / "sparse" / "0"
    txt = read_model(sparse)
    planted = [999.0, 1.0, 2.0] if kind == "video" else [999.0, 998.0, 1.0, 2.0]
    plant_cameras_bin(inp.sfm, planted)
    assert read_model_binary(sparse).cameras[1].params == planted
    check_sfm(inp.rec_sfm, inp.sfm)  # the digest covers the TXT model only
    facts = inp.build(4 if kind == "video" else 1)
    out = inp.ti / "sparse" / "0"
    assert sorted(os.listdir(out)) == sorted(SPARSE_BIN_FILES)  # no rigs, frames or *.txt
    assert sorted(os.listdir(inp.ti / "sparse")) == ["0"]
    assert facts.sparse_source == "converted_from_txt"
    assert facts.sparse_txt_model_sha256 == inp.rec_sfm.model_sha256 == model_digest(sparse)
    assert facts.sparse_bin_sha256 == {n: sha256_file(out / n) for n in SPARSE_BIN_FILES}
    assert (out / "cameras.bin").read_bytes() != (sparse / "cameras.bin").read_bytes()
    as_read = read_model_binary(out)
    assert ti_mod.model_differences(txt, as_read) == []
    assert [c["params"] for c in facts.cameras_as_read] == [
        [float(v) for v in txt.cameras[cid].params] for cid in sorted(txt.cameras)
    ]
    assert planted not in [c["params"] for c in facts.cameras_as_read]


def _nudge(x: float) -> float:
    return float(np.nextafter(x, np.inf))


def _perturb(model: ColmapModel, what: str) -> None:
    cam = model.cameras[min(model.cameras)]
    im = model.images[min(model.images)]
    pt = model.points3D[min(model.points3D)]
    if what == "camera_params":
        cam.params[0] = _nudge(cam.params[0])
    elif what == "camera_size":
        cam.width += 4
    elif what == "image_qvec":
        im.qvec = im.qvec.copy()
        im.qvec[1] = _nudge(im.qvec[1])
    elif what == "image_tvec":
        im.tvec = im.tvec.copy()
        im.tvec[0] = _nudge(im.tvec[0])
    elif what == "image_name":
        im.name = "w" + im.name
    elif what == "image_camera":
        im.camera_id = 99
    elif what == "point2d_xy":
        im.xys = im.xys.copy()
        im.xys[0, 0] = _nudge(im.xys[0, 0])
    elif what == "point2d_id":
        im.point3D_ids = im.point3D_ids.copy()
        im.point3D_ids[0] = -1
    elif what == "point_xyz":
        pt.xyz = pt.xyz.copy()
        pt.xyz[2] = _nudge(pt.xyz[2])
    elif what == "point_rgb":
        pt.rgb = pt.rgb.copy()
        pt.rgb[0] ^= 1
    elif what == "point_error":
        pt.error = _nudge(pt.error)
    elif what == "point_track_image":
        pt.image_ids = pt.image_ids[::-1].copy()
    elif what == "point_track_idx":
        pt.point2D_idxs = pt.point2D_idxs + 1
    elif what == "point_dropped":
        del model.points3D[min(model.points3D)]
    elif what == "image_dropped":
        del model.images[max(model.images)]
    else:  # camera_dropped: an image then names a camera the file lacks
        model.cameras[cam.id + 100] = copy.deepcopy(cam)
        model.cameras[cam.id + 100].id = cam.id + 100
        del model.cameras[cam.id]


@pytest.mark.parametrize(
    "what",
    [
        "camera_params",
        "camera_size",
        "image_qvec",
        "image_tvec",
        "image_name",
        "image_camera",
        "point2d_xy",
        "point2d_id",
        "point_xyz",
        "point_rgb",
        "point_error",
        "point_track_image",
        "point_track_idx",
        "point_dropped",
        "image_dropped",
        "camera_dropped",
    ],
)
def test_a_binary_model_that_reads_back_differently_is_refused(make, monkeypatch, what):
    inp = make("video")
    real = colmap_io.write_model_binary

    def skewed(model: ColmapModel, sparse_dir):
        model = copy.deepcopy(model)
        _perturb(model, what)
        return real(model, sparse_dir)

    monkeypatch.setattr(colmap_io, "write_model_binary", skewed)
    with pytest.raises(ContractError) as e:
        inp.build(4)
    msg = " ".join(str(e.value).split())
    assert "the binary model written for the trainer reads back differently" in msg
    assert "§5.3 4" in msg


def test_model_differences_is_empty_for_a_faithful_round_trip(tmp_path):
    model = tiny_model()
    colmap_io.write_model_binary(model, tmp_path / "b")
    assert ti_mod.model_differences(model, read_model_binary(tmp_path / "b")) == []


# ---------------------------------------------------------------- §5.3 5: downscale modes


def test_data_factor_one_writes_no_downscaled_folder(make):
    inp = make("video")
    facts = inp.build(1)
    assert facts.downscale == {"mode": "none", "rule": None, "folder": None}
    assert sorted(p.name for p in inp.ti.iterdir()) == ["images", "sparse"]


@pytest.mark.parametrize("factor", [2, 4])
def test_png_frames_are_downscaled_by_stage_downscaled(make, factor):
    from PIL import Image as PILImage

    inp = make("image_set", source="folder")
    facts = inp.build(factor)
    d = facts.downscale
    assert (d["mode"], d["folder"], d["factor"]) == ("minegs_png", f"images_{factor}", factor)
    assert d["rule"].startswith("PIL BICUBIC") and d["pillow"]
    for name in _record_names(inp):
        with PILImage.open(inp.ti / f"images_{factor}" / name) as im:
            assert im.size == (64 // factor, 48 // factor)


def test_jpg_frames_are_linked_for_upstream_to_resize(make):
    inp = make("video", source="folder", suffix=".jpg")
    facts = inp.build(2)
    assert facts.downscale["mode"] == "upstream_resize_from_jpg"
    assert "pillow" not in facts.downscale
    for name in _record_names(inp):
        assert os.path.samefile(inp.ti / "images_2" / name, inp.ti / "images" / name)


@pytest.mark.parametrize("suffix", [".jpeg", (".png", ".jpg", ".png")])
def test_jpeg_or_mixed_frames_get_stage_downscaleds_refusal(make, suffix):
    inp = make("image_set", source="folder", suffix=suffix)
    with pytest.raises(ContractError) as e:
        inp.build(2)
    msg = " ".join(str(e.value).split())
    assert "data_factor 2 with image suffixes" in msg
    assert "which pixels it trains on is not defined" in msg


def test_jpeg_frames_train_at_data_factor_one(make):
    inp = make("image_set", source="folder", suffix=".jpeg")
    assert inp.build(1).downscale["mode"] == "none"


def _upstream_resize(ti: Path, factor: int) -> Path:
    """What upstream writes in .jpg mode: every file of images/ as ``<stem>.png``."""
    out = ti / f"images_{factor}_png"
    for rel in relative_files(ti / "images"):
        target = out / (os.path.splitext(rel)[0] + ".png")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"png")
    return out


def test_the_upstream_png_set_must_be_the_image_set(make):
    inp = make("video", source="folder", suffix=".jpg")
    inp.build(2)
    names = sorted(_record_names(inp))
    with pytest.raises(ContractError, match=r"images_2_png: .*missing \['v_000001.png'"):
        verify_upstream_png_set(inp.ti, 2, names)
    png = _upstream_resize(inp.ti, 2)
    verify_upstream_png_set(inp.ti, 2, names)
    (png / "desktop.png").write_bytes(b"x")
    with pytest.raises(ContractError, match=r"extra \['desktop.png'\]"):
        verify_upstream_png_set(inp.ti, 2, names)
    (png / "desktop.png").unlink()
    (png / "v_000003.png").unlink()
    with pytest.raises(ContractError, match=r"missing \['v_000003.png'\]"):
        verify_upstream_png_set(inp.ti, 2, names)
    _upstream_resize(inp.ti, 2)
    (inp.ti / "images" / "Thumbs.db").write_bytes(b"x")
    with pytest.raises(ContractError, match=r"images: its files .*\(extra \['Thumbs.db'\]"):
        verify_upstream_png_set(inp.ti, 2, names)
    with pytest.raises(ContractError, match="no upstream resize"):
        verify_upstream_png_set(inp.ti, 1, names)


# ---------------------------------------------------------------- the record's view


@pytest.mark.parametrize(("kind", "factor"), [("video", 4), ("image_set", 2), ("video360", 1)])
def test_the_facts_are_the_records_trainer_input_block(make, kind, factor):
    inp = make(kind, source="folder")
    facts = inp.build(factor)
    block = facts.block()
    assert isinstance(block, TrainerInputBlock)
    assert block.data_factor == factor and block.images == len(inp.rec_fs.images)
    assert (block.crop_intrinsics_drift is None) == (kind != "video360")
    dumped = {"trainer_input": block.model_dump(mode="json")}
    assert visual_key_violations(record_keys(dumped)) == []
    assert visual_violations(minegs_strings(dumped)) == []


# ---------------------------------------------------------------- 360 record-only values


def test_rig_frames_reads_colmaps_frame_list_for_360_only(make):
    """One frame per panorama under the rig config's prefix (P10-14), one per crop under the
    bare view directory (§2.1 A4): the count is read off ``frames.txt``, not off the frame set."""
    per_pano = make("video360", sfm={"frames": "rig_config"})
    assert rig_frames(per_pano.sfm, per_pano.rec_sfm, kind="video360") == {
        "frame_count": 3,
        "max_frame_size": 8,
    }
    per_image = make("video360", sfm={"frames": "view_directory"})
    assert rig_frames(per_image.sfm, per_image.rec_sfm, kind="video360") == {
        "frame_count": 24,
        "max_frame_size": 1,
    }
    absent = make("video360")
    assert not (absent.sfm / "sparse" / "0" / "frames.txt").exists()
    assert rig_frames(absent.sfm, absent.rec_sfm, kind="video360") is None
    video = make("video", sfm={"frames": "rig_config"})
    assert (video.sfm / "sparse" / "0" / "frames.txt").is_file()
    assert rig_frames(video.sfm, video.rec_sfm, kind="video") is None
    assert rig_frames(video.sfm, video.rec_sfm, kind="image_set") is None


@pytest.mark.parametrize(
    "line",
    ["7 1 1 0 0 0 0 0 0 2 CAMERA 1 1", "7 1 1 0 0 0 0 0 0 x", "7 1 1 0", "7 1 1 0 0 0 0 0 0 -1"],
)
def test_a_frame_list_that_does_not_parse_is_refused(make, line):
    inp = make("video360", sfm={"frames": "rig_config"})
    frames = inp.sfm / "sparse" / "0" / "frames.txt"
    with open(frames, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    check_sfm(inp.rec_sfm, inp.sfm)  # outside the digest
    with pytest.raises(ContractError, match=r"frames.txt:\d+: not a COLMAP frame line"):
        rig_frames(inp.sfm, inp.rec_sfm, kind="video360")


def test_crop_intrinsics_drift_sets_each_crop_camera_beside_the_records_k(make):
    inp = make("video360")
    facts = inp.build(1)
    drift = facts.crop_intrinsics_drift
    assert [d["camera_id"] for d in drift] == list(range(1, 9))
    txt = read_model(inp.sfm / "sparse" / "0")
    for d in drift:
        crop_k = [c.camera_params() for c in inp.rec_fs.crops]
        assert d["record_K"] in crop_k
        assert d["model_K"] == [float(v) for v in txt.cameras[d["camera_id"]].params]
        assert np.allclose(d["model_K"], d["record_K"], rtol=1e-9)


def test_a_drifted_crop_focal_is_recorded_not_refused(make):
    inp = make("video360", sfm={"crop_k_scale": (1.0, 1.25)})
    facts = inp.build(1)
    for d in facts.crop_intrinsics_drift:
        assert d["model_K"][0] == pytest.approx(d["record_K"][0], rel=1e-9)
        assert d["model_K"][1] == pytest.approx(1.25 * d["record_K"][1], rel=1e-9)
    assert (
        facts.block().crop_intrinsics_drift[0].model_K == facts.crop_intrinsics_drift[0]["model_K"]
    )


def test_an_unregistered_view_has_no_drift_entry(make):
    view = [f"p0y03/p0y03_v_{i:06d}.png" for i in (1, 2, 3)]  # Phase 3's crop names (P10-14)
    inp = make("video360", sfm={"unregistered": tuple(view)})
    assert set(view) <= _record_names(inp)
    assert not set(view) & {im.name for im in read_model(inp.sfm / "sparse" / "0").images.values()}
    facts = inp.build(1)
    assert len(facts.crop_intrinsics_drift) == 7
    assert facts.images == 24  # the unregistered crops are still trainer images (§5.3 3)


def test_drift_reads_k_from_every_trainer_camera_model(make):
    inp = make("video360")
    model = inp.model()
    cid = min(model.cameras)
    fx, _fy, cx, cy = model.cameras[cid].params
    for name, params in (
        ("SIMPLE_PINHOLE", [fx, cx, cy]),
        ("SIMPLE_RADIAL", [fx, cx, cy, 0.1]),
        ("RADIAL", [fx, cx, cy, 0.1, 0.0]),
        ("OPENCV", [fx, fx + 1, cx, cy, 0.0, 0.0, 0.0, 0.0]),
    ):
        model.cameras[cid] = Camera(cid, name, 64, 64, params)
        entry = next(d for d in crop_intrinsics_drift(inp.rec_fs, model) if d["camera_id"] == cid)
        want = [fx, fx + 1, cx, cy] if name == "OPENCV" else [fx, fx, cx, cy]
        assert entry["model_K"] == want


def test_drift_is_null_without_crops(make):
    inp = make("video")
    assert crop_intrinsics_drift(inp.rec_fs, inp.model()) is None
    assert inp.build(4).crop_intrinsics_drift is None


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


def test_every_message_fragment_passes_the_visual_wording_guard():
    strings = _non_docstring_literals(Path(ti_mod.__file__))
    assert any("nothing was written" in s for s in strings)  # the refusal texts are in the scan
    assert visual_violations(strings) == []
