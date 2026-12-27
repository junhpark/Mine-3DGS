"""The relation between the 360 crops of a panorama, held by COLMAP and checked in its result
(docs/PHASE10_CONTRACT.md P10-36; Phase 3 T56–T63), and the K of those crops (T79, T80).

No COLMAP runs here. The command lists are compared with literal ones, the check gets poses the
test wrote, and "a real run" is a backend put in the place of ``get_sfm_backend`` that writes a
chosen model and the directories COLMAP would leave (``RealRun``). The same check on COLMAP 4.0.4's
own model is Phase 10's G1-M1a-360-real.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from minegs.cli._common import console, err_console
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.frames import SE3
from minegs.ingest.common.colmap_io import read_images_by_name
from minegs.ingest.common.equirect import RingCropSpec
from minegs.ingest.video.build import build_frameset
from minegs.ingest.video.models import CropRecord, load_frameset
from minegs.ingest.video.rig import (
    CROP_K_TOL,
    RIG_ROTATION_TOL_DEG,
    RIG_TRANSLATION_TOL_STEP,
    crop_cam_from_rig,
    crop_k_deviation,
    measure_rig_relation,
)
from minegs.ingest.video.sfm import run as sfm_run
from minegs.ingest.video.sfm.base import SfMBackend, SfMOptions, get_sfm_backend
from minegs.ingest.video.sfm.models import SFM_FILE, SfmRecord, load_sfm
from minegs.ingest.video.sfm.run import run_sfm
from minegs.site.records import TAGSET_THRESHOLDS
from minegs.tags.colmap_text import read_text_model
from minegs.tags.rig360 import rig_preconditions
from minegs.viz.wording import visual_violations
from typer.testing import CliRunner

import phase10_scene as ps
from visual_fakes import COLMAP_404_BANNER, StandInSfm, textured_frames

MAPPERS = ("global", "incremental")
RING = RingCropSpec(n_yaw=4, fov_deg=90.0, pitches_deg=[0.0, 30.0], width=32, height=32)
N_PANO = 4
N_CROPS = 8
STEP = 0.5


def pano_scene(fs: Path) -> SimpleNamespace:
    """The frame set and one pose per panorama: STEP apart, each turned another way."""
    rec, _ = load_frameset(fs)
    parents = {
        p: (ps.rot_axis((0.2, -0.4, 1.0), 25.0 * k), np.array([STEP * k, 0.1, -0.2]))
        for k, p in enumerate(dict.fromkeys(c.parent_frame for c in rec.crops))
    }
    return SimpleNamespace(fs=fs, crops=rec.crops, parents=parents)


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    return pano_scene(ps.pano_frameset(tmp_path_factory.mktemp("rig"), N_PANO, RING, size=(64, 32)))


@pytest.fixture(scope="module")
def spaced_scene(tmp_path_factory):
    """Panorama files as a camera's numbering of repeated shots names them, with a space."""
    root = tmp_path_factory.mktemp("spaced")
    for k, frame in enumerate(textured_frames(root / "frames", 3, (64, 32), equirect=True)):
        (root / "panoramas").mkdir(exist_ok=True)
        shutil.copy(frame, root / "panoramas" / f"R001 ({k}).png")
    _, fs = build_frameset(
        root / "fs",
        kind="video360",
        image_dir=root / "panoramas",
        hamming_threshold=-1,
        ring=RING,
        pano_convention=ps.synthetic_convention(),
    )
    return pano_scene(fs)


def poses_sfm(scene, *, offsets=None, turns=None, registered=None, parents=None) -> ps.PoseSfm:
    """An executor that writes the scene's rigid ring, with some crops moved, turned or left out."""
    poses = ps.crop_poses(scene.crops, parents or scene.parents, offsets=offsets, turns=turns)
    gone = [n for n in poses if registered is not None and n not in registered]
    return ps.PoseSfm(poses, unregistered=gone)


def turned(crop: str, deg: float) -> dict[str, np.ndarray]:
    return {crop: ps.rot_axis((0.3, -0.5, 0.8), deg)}


def crops_of(scene, *parents: int) -> list[str]:
    names = [list(scene.parents)[k] for k in parents]
    return [c.name for c in scene.crops if c.parent_frame in names]


# ---------------------------------------------------------------- T56–T58: the commands

IMAGES, WORK, RIG = Path("/fs/images"), Path("/w"), Path("/w/rig_config.json")

FEATURES = (
    "colmap feature_extractor --database_path /w/database.db --image_path /fs/images "
    "--ImageReader.camera_model PINHOLE --ImageReader.single_camera_per_folder 1 "
    "--FeatureExtraction.use_gpu 1"
)
RIG_IN_DATABASE = (
    "colmap rig_configurator --database_path /w/database.db --rig_config_path /w/rig_config.json"
)
MATCHER = "colmap sequential_matcher --database_path /w/database.db --FeatureMatching.use_gpu 1"
TO_TEXT = (
    "colmap model_converter --input_path /w/sparse/0 --output_path /w/sparse/0 --output_type TXT"
)
FREE_RIG = [
    "colmap bundle_adjuster --input_path /w/sparse/0 --output_path /w/free_rig/0 "
    "--BundleAdjustment.refine_sensor_from_rig 1 --BundleAdjustment.refine_focal_length 0 "
    "--BundleAdjustment.refine_principal_point 0 --BundleAdjustment.refine_extra_params 0",
    "colmap model_converter --input_path /w/free_rig/0 --output_path /w/free_rig/0 "
    "--output_type TXT",
]


def commands(mapper: str, **options) -> list[str]:
    opts = SfMOptions(**options)
    return [" ".join(c) for c in get_sfm_backend("colmap", mapper).commands(IMAGES, WORK, opts)]


def test_t56_the_global_commands_with_and_without_a_rig():
    """T56 (P10-36 ②): with a rig config the nine commands, in order, with every option; command 5
    has the ``--database_path`` COLMAP demands even when only a model is changed. Without a rig
    config the list is the four commands of before P10-36, byte for byte."""
    mapper = (
        "colmap global_mapper --database_path /w/database.db --image_path /fs/images --output_path "
    )
    assert commands("global", rig_config=RIG) == [
        FEATURES,
        RIG_IN_DATABASE,
        MATCHER,
        mapper + "/w/mapper",
        RIG_IN_DATABASE + " --input_path /w/mapper/0 --output_path /w/sparse/0",
        "colmap bundle_adjuster --input_path /w/sparse/0 --output_path /w/sparse/0 "
        "--BundleAdjustment.refine_sensor_from_rig 0",
        TO_TEXT,
        *FREE_RIG,
    ]
    fixed = (
        " --GlobalMapper.ba_refine_focal_length 0 --GlobalMapper.ba_refine_principal_point 0"
        " --GlobalMapper.ba_refine_extra_params 0"
    )
    extra = {"GlobalMapper.skip_retriangulation": "1"}
    rigged = commands("global", rig_config=RIG, fix_intrinsics=True, extra=extra)
    assert rigged[3] == mapper + "/w/mapper" + fixed + " --GlobalMapper.skip_retriangulation 1"
    assert sum("skip_retriangulation" in c for c in rigged) == 1
    assert not any("GlobalMapper.ba_refine_sensor_from_rig" in c for c in rigged)

    assert commands("global") == [FEATURES, MATCHER, mapper + "/w/sparse", TO_TEXT]
    assert commands("global", fix_intrinsics=True)[2] == mapper + "/w/sparse" + fixed


def test_t57_the_incremental_commands_with_and_without_a_rig():
    """T57 (P10-36 ⑤): with a rig config the mapper is told to hold the relation, and the two
    diagnostic commands end the list. Without one the list is that of before P10-36."""
    mapper = (
        "colmap mapper --database_path /w/database.db --image_path /fs/images "
        "--output_path /w/sparse"
    )
    held = " --Mapper.ba_refine_sensor_from_rig 0"
    assert commands("incremental", rig_config=RIG) == [
        FEATURES,
        RIG_IN_DATABASE,
        MATCHER,
        mapper + held,
        TO_TEXT,
        *FREE_RIG,
    ]
    fixed = (
        " --Mapper.ba_refine_focal_length 0 --Mapper.ba_refine_principal_point 0"
        " --Mapper.ba_refine_extra_params 0"
    )
    rigged = commands(
        "incremental", rig_config=RIG, fix_intrinsics=True, extra={"Mapper.multiple_models": "0"}
    )
    assert rigged[3] == mapper + fixed + held + " --Mapper.multiple_models 0"

    assert commands("incremental") == [FEATURES, MATCHER, mapper, TO_TEXT]
    assert commands("incremental", fix_intrinsics=True)[2] == mapper + fixed


@pytest.mark.parametrize("mapper", MAPPERS)
@pytest.mark.parametrize("fix_intrinsics", [False, True])
def test_t58_k_is_held_with_fix_intrinsics_and_always_in_the_diagnostic(mapper, fix_intrinsics):
    """T58 (P10-36 ③, ⑩): the three K options stand in the global path's own bundle adjustment
    only with ``fix_intrinsics``, and in the diagnostic one always, on both paths."""
    held = (
        " --BundleAdjustment.refine_focal_length 0 --BundleAdjustment.refine_principal_point 0"
        " --BundleAdjustment.refine_extra_params 0"
    )
    adjusters = [
        c
        for c in commands(mapper, rig_config=RIG, fix_intrinsics=fix_intrinsics)
        if c.startswith("colmap bundle_adjuster ")
    ]
    free = "colmap bundle_adjuster --input_path /w/sparse/0 --output_path /w/free_rig/0 "
    assert adjusters.pop() == free + "--BundleAdjustment.refine_sensor_from_rig 1" + held
    if mapper == "global":
        own = "colmap bundle_adjuster --input_path /w/sparse/0 --output_path /w/sparse/0 "
        assert adjusters.pop() == (
            own + "--BundleAdjustment.refine_sensor_from_rig 0" + (held if fix_intrinsics else "")
        )
    assert adjusters == []


@pytest.mark.parametrize("mapper", MAPPERS)
@pytest.mark.parametrize("rig", [None, RIG], ids=["no_rig", "rig"])
def test_t56_every_output_directory_exists_when_its_command_runs(
    tmp_path, monkeypatch, mapper, rig
):
    """COLMAP 4.0.4 aborts or exits 1 when an ``--output_path`` is not there. Every one exists when
    its command starts, except the numbered model the mapper makes itself; without a rig only
    ``sparse/`` is made, as before P10-36."""
    executed: list[list[str]] = []

    def colmap(argv, **_):
        if "--output_path" in argv:
            out = Path(argv[argv.index("--output_path") + 1])
            assert out.is_dir(), argv
            if argv[1] in ("mapper", "global_mapper"):
                (out / "0").mkdir()
        executed.append(argv)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(shutil, "which", lambda _: "/usr/bin/colmap")
    monkeypatch.setattr("minegs.ingest.video.sfm.base.require_colmap_version", lambda: None)
    monkeypatch.setattr(subprocess, "run", colmap)
    backend, opts = get_sfm_backend("colmap", mapper), SfMOptions(rig_config=rig)
    work = tmp_path / "w"
    backend.run(IMAGES, work, opts)
    assert executed == backend.commands(IMAGES, work, opts)
    made = {p.relative_to(work).as_posix() for p in work.rglob("*") if p.is_dir()}
    want = {"sparse", "sparse/0"}
    if rig is not None:
        want |= {"free_rig", "free_rig/0"}
        if mapper == "global":
            want |= {"mapper", "mapper/0"}
    assert made == want


# ---------------------------------------------------------------- T59: the pure check


def through_text(folder: Path, cam_from_world: dict[str, SE3]) -> dict[str, SE3]:
    """The poses as COLMAP writes them (17 digits, a POINTS2D line that is empty for some images)
    and as minegs reads them back. ``write_model`` has 10 digits, too few at coordinates of 1000."""
    lines = ["# Image list with two lines of data per image:"]
    for i, (name, T) in enumerate(cam_from_world.items(), start=1):
        pose = " ".join(f"{v:.17g}" for v in (*T.quat(), *T.t))
        lines += [f"{i} {pose} 1 {name}", "" if i % 2 else "10.5 11.5 -1 3 4 7"]
    folder.mkdir(exist_ok=True)
    (folder / "images.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    images = read_images_by_name(folder)
    assert list(images) == list(cam_from_world)
    return {name: image.cam_from_world for name, image in images.items()}


def ring_poses(scene, **moved) -> dict[str, SE3]:
    """The scene's crops around coordinates of 1000."""
    far = np.array([1000.0, -1200.0, 900.0])
    parents = {p: (R, c + far) for p, (R, c) in scene.parents.items()}
    poses = ps.crop_poses(scene.crops, parents, **moved)
    return {name: SE3(R, centre).inverse() for name, (R, centre) in poses.items()}


def ring_measure(scene, poses: dict[str, SE3], folder: Path):
    members = [(c.name, c.parent_frame) for c in scene.crops]
    return measure_rig_relation(
        members, crop_cam_from_rig(scene.crops), through_text(folder, poses)
    )


def assert_kept(found, n_parents: int, n_pairs: int) -> None:
    assert (found.n_parents, found.n_pairs, found.null_reasons) == (n_parents, n_pairs, {})
    assert found.max_rotation_deg < RIG_ROTATION_TOL_DEG
    assert found.max_translation_over_step < RIG_TRANSLATION_TOL_STEP


def test_t59_a_kept_ring_is_below_both_tolerances_and_a_small_move_above(scene, tmp_path):
    """T59 (P10-36 ⑥–⑧): a ring of two pitch rows placed as the crop records say stays below both
    tolerances through a 17-digit text file, at coordinates around 1000. One crop turned by 1e-5°
    is above the first one and one centre moved by 1e-5 of the step above the second, each named
    and with its size, and neither touches the other value."""
    assert {c.pitch_deg for c in scene.crops} == {0.0, 30.0}
    pairs = N_PANO * (N_CROPS - 1)
    assert_kept(ring_measure(scene, ring_poses(scene), tmp_path), N_PANO, pairs)

    crop = crops_of(scene, 2)[5]
    found = ring_measure(scene, ring_poses(scene, turns=turned(crop, 1e-5)), tmp_path)
    assert found.max_rotation_deg == pytest.approx(1e-5, rel=1e-3) and found.worst_rotation == crop
    assert found.max_translation_over_step < RIG_TRANSLATION_TOL_STEP

    moved = {crop: (0.0, 1e-5 * STEP, 0.0)}
    found = ring_measure(scene, ring_poses(scene, offsets=moved), tmp_path)
    assert found.max_translation_over_step == pytest.approx(1e-5, rel=1e-3)
    assert found.worst_translation == crop and found.max_rotation_deg < RIG_ROTATION_TOL_DEG


def test_t59_the_reference_is_the_first_registered_crop(scene, tmp_path):
    """A panorama whose first crop is not registered is compared all the same, with its next crop
    as the reference: the pairs are one fewer, and a turned reference is seen in the others."""
    first, second = crops_of(scene, 1)[:2]
    poses = ring_poses(scene)
    del poses[first]
    assert_kept(ring_measure(scene, poses, tmp_path), N_PANO, N_PANO * (N_CROPS - 1) - 1)

    poses = ring_poses(scene, turns=turned(second, 1e-5))
    del poses[first]
    found = ring_measure(scene, poses, tmp_path)
    assert found.max_rotation_deg == pytest.approx(1e-5, rel=1e-3)
    assert found.worst_rotation in crops_of(scene, 1)[2:]


def test_t59_the_step_follows_the_panoramas_in_record_order(tmp_path):
    """The panoramas keep the order of the records when the first record of one is not registered
    (TH9's order). Here the records list one member of every panorama, then the other. The steps
    between 0, 1, 3 and 13 are 1, 2 and 10: their median is 2 and their mean more than twice that,
    so one long gap does not loosen the refusal. In the order 1, 3, 0, 13 they would be 2, 3, 13."""
    members = [(f"{m}_{p}", p) for m in "ab" for p in ("p0", "p1", "p2", "p3")]
    same = {name: SE3.identity() for name, _ in members}
    at = {"p0": 0.0, "p1": 1.0, "p2": 3.0, "p3": 13.0}
    poses = {name: SE3(np.eye(3), np.array([-at[p], 0.0, 0.0])) for name, p in members}
    del poses["a_p0"]
    poses["b_p1"] = SE3(np.eye(3), np.array([-1.0, 0.3, 0.0]))
    found = measure_rig_relation(members, same, through_text(tmp_path, poses))
    assert (found.n_parents, found.n_pairs) == (4, 3)
    # b_p1 also moves the mean of its panorama, by half of 0.3 to one side
    assert found.max_translation_over_step == pytest.approx(0.3 / np.hypot(2.0, 0.15))


def test_t59_a_rig_whose_members_are_apart(tmp_path):
    """The configured relation may have an offset (P10-37's lenses): two members 1 apart, back to
    back, on a device that turns between the captures. As configured it is below both tolerances,
    and a member moved by 1e-5 of the step is above, with the step taken between the rig origins:
    the mean of the two centres swings around the origin and has another step."""
    back = SE3(ps.rot_axis((0.0, 0.0, 1.0), 180.0), np.array([1.0, 0.0, 0.0]))
    cam_from_rig, members, poses = {}, [], {}
    for k in range(5):
        turn = ps.rot_axis((0.1, 0.2, 1.0), 70.0 * k)
        rig_from_world = SE3(turn, np.array([1000.0 + STEP * k, -900.0, 800.0])).inverse()
        for name, T in ((f"front_{k}", SE3.identity()), (f"back_{k}", back)):
            members.append((name, f"capture_{k}"))
            cam_from_rig[name] = T
            poses[name] = T @ rig_from_world
    found = measure_rig_relation(members, cam_from_rig, through_text(tmp_path, poses))
    assert_kept(found, 5, 5)

    world_from_cam = poses["back_3"].inverse()
    centre = world_from_cam.t + np.array([0.0, 0.0, 1e-5 * STEP])
    poses["back_3"] = SE3(world_from_cam.R, centre).inverse()
    found = measure_rig_relation(members, cam_from_rig, through_text(tmp_path, poses))
    assert found.max_translation_over_step == pytest.approx(1e-5, rel=1e-3)
    assert found.worst_translation == "back_3" and found.max_rotation_deg < RIG_ROTATION_TOL_DEG


# ---------------------------------------------------------------- T60: a real run


def write_marker(folder: Path, name: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_bytes(b"")


def leave(*models: str) -> Callable[[Path], None]:
    """Reconstructions in COLMAP's binary form only, which is how it writes all but ``0``."""

    def edit(out: Path) -> None:
        for model in models:
            write_marker(out / model, "cameras.bin")

    return edit


class RealRun:
    """A backend that says it ran COLMAP. ``sfm`` writes ``sparse/0``; the mapper's own model, which
    is binary, and with a rig a copy of the result as ``free_rig/0`` stand beside it. ``edit`` then
    changes the directory."""

    def __init__(self, sfm, *, edit: Callable[[Path], None] | None = None) -> None:
        self.sfm = sfm
        self.edit = edit
        self.mapper = ""

    def run(self, images_dir: Path, out: Path, opts: SfMOptions):
        done = self.sfm(images_dir, out, opts)
        rigged = opts.rig_config is not None
        leave("mapper/0" if rigged and self.mapper == "global" else "sparse/0")(out)
        if rigged:
            shutil.copytree(out / "sparse" / "0", out / "free_rig" / "0")
        if self.edit is not None:
            self.edit(out)
        return done


@pytest.fixture
def cli(tmp_path, monkeypatch):
    """``ingest video sfm`` with a :class:`RealRun`; the output without colour and line breaks. The
    error console is wide enough for any path: a narrow one folds inside ``sfm_0``, and what is left
    of it can read as a unit. A 360 set gets ``--fix-intrinsics``, which a real run needs (T79)."""
    monkeypatch.setattr(err_console, "_width", 4096)

    def run(fs: Path, backend: RealRun, mapper: str, *options: str, code: int) -> SimpleNamespace:
        backend.mapper = mapper
        if load_frameset(fs)[0].crops:
            options = (*options, "--fix-intrinsics")
        monkeypatch.setattr(sfm_run, "get_sfm_backend", lambda _, m: backend)
        monkeypatch.setattr(sfm_run, "tool_versions", lambda: {"colmap": COLMAP_404_BANNER})
        out = tmp_path / f"sfm_{len(list(tmp_path.iterdir()))}"
        res = CliRunner().invoke(
            app, ["ingest", "video", "sfm", str(fs), str(out), "--mapper", mapper, *options]
        )
        text = " ".join(re.sub(r"\x1b\[[0-9;]*m", "", res.output).split())
        assert res.exit_code == code and "Traceback" not in res.output, (res.output, res.exception)
        assert out.exists() == (code == 0)
        assert code == 0 or text.startswith("error: "), text
        return SimpleNamespace(out=out, message=text.removeprefix("error: "))

    return run


def assert_nulls_explained(relation) -> None:
    """Every null of the block has a reason, and nothing else has one."""
    block = relation.model_dump()
    reasons = block.pop("null_reasons")
    nulls = set()
    for key, value in block.items():
        if isinstance(value, dict):
            nulls |= {f"{key}.{k}" for k, v in value.items() if v is None}
        elif value is None:
            nulls.add(key)
    assert set(reasons) == nulls and all(reasons.values())


def free_model(scene, **moved) -> Callable[[Path], None]:
    """Another model as ``free_rig/0``: the scene's ring with these crops moved or left out."""

    def edit(out: Path) -> None:
        shutil.rmtree(out / "free_rig")
        poses_sfm(scene, **moved)(scene.fs / "images", out / "tmp", SfMOptions())
        shutil.move(out / "tmp" / "sparse", out / "free_rig")

    return edit


@pytest.mark.parametrize("mapper", MAPPERS)
def test_t60_a_real_run_that_kept_the_relation_is_recorded(scene, cli, mapper):
    """The passing twin of the refusals below: exit 0, ``unchanged``, the method of the mapper, and
    the diagnostic's two numbers, which come from ``free_rig/0`` and are not judged."""
    free = free_model(scene, turns=turned(crops_of(scene, 1)[3], 2.0))
    run = cli(scene.fs, RealRun(poses_sfm(scene), edit=free), mapper, code=0)
    rec, _ = load_sfm(run.out)
    relation = rec.rig_relation
    assert rec.real_sfm_execution and rec.options["rig_relation"] == "fixed"
    methods = {"global": "global_rerig_ba", "incremental": "incremental_fixed"}
    assert (relation.verdict, relation.method) == ("unchanged", methods[mapper])
    assert (relation.n_parents, relation.n_pairs) == (N_PANO, N_PANO * (N_CROPS - 1))
    assert relation.max_rotation_deg <= relation.tolerance.rotation_deg == 1e-6
    assert relation.max_translation_over_step <= relation.tolerance.translation_step == 1e-6
    assert {relation.worst.rotation, relation.worst.translation} <= {c.name for c in scene.crops}
    assert relation.free_ba.max_rotation_deg == pytest.approx(2.0, rel=1e-6)
    assert relation.free_ba.max_translation_over_step < 1e-6
    assert_nulls_explained(relation)


def test_t60_a_diagnostic_without_a_value_says_why_and_refuses_nothing(scene, cli):
    """P10-36 ⑩: a diagnostic model with one registered panorama has no step to divide by. In the
    result that is a refusal (⑨); here the value is null, with the reason, and the run passes."""
    free = free_model(scene, registered=crops_of(scene, 1))
    run = cli(scene.fs, RealRun(poses_sfm(scene), edit=free), "global", code=0)
    relation = load_sfm(run.out)[0].rig_relation
    assert relation.verdict == "unchanged"
    assert relation.free_ba.max_translation_over_step is None
    assert relation.free_ba.max_rotation_deg < 1e-6
    assert relation.null_reasons == {
        "free_ba.max_translation_over_step": "fewer_than_two_registered_parents"
    }
    assert_nulls_explained(relation)


def test_t60_a_real_run_with_spaces_in_the_file_names_is_recorded(spaced_scene, cli):
    """COLMAP registers ``R001 (0).png`` under its whole name, and so does the check."""
    run = cli(spaced_scene.fs, RealRun(poses_sfm(spaced_scene)), "global", code=0)
    relation = load_sfm(run.out)[0].rig_relation
    assert (relation.verdict, relation.n_parents, relation.n_pairs) == ("unchanged", 3, 21)


@pytest.mark.parametrize("mapper", MAPPERS)
def test_t60_a_relation_that_moved_is_refused_with_its_values(scene, cli, mapper):
    """T60 (P10-36 ⑦): one crop turned by 0.1°, or one centre moved by a fifth of the step: exit 2,
    no ``sfm.json``. The run's directory is gone, so the message carries both maxima, the crop, both
    tolerances and COLMAP's version. `visual run` prints it too, so none of its words is one §5.2
    keeps off that console."""
    crop = crops_of(scene, 2)[5]
    pattern = (
        r"rotation max (\S+) deg at (\S+) \(tolerance 1e-06 deg\), centre max (\S+) of the median "
        r"panorama step at (\S+) \(tolerance 1e-06\); COLMAP version: COLMAP 4\.0\.4 "
    )
    run = cli(scene.fs, RealRun(poses_sfm(scene, turns=turned(crop, 0.1))), mapper, code=2)
    m = re.search(pattern, run.message)
    assert m and m[2] == crop, run.message
    assert float(m[1]) == pytest.approx(0.1, rel=1e-4) and float(m[3]) < 1e-6
    assert visual_violations([run.message]) == []

    moved = poses_sfm(scene, offsets={crop: (0.0, 0.2 * STEP, 0.0)})
    run = cli(scene.fs, RealRun(moved), mapper, code=2)
    m = re.search(pattern, run.message)
    assert m and m[4] == crop, run.message
    # the moved crop also carries the mean of its panorama, so its two steps are not quite STEP
    assert float(m[1]) < 1e-6 and float(m[3]) == pytest.approx(0.2, rel=1e-2)
    assert visual_violations([run.message]) == []


def test_t60_a_moved_relation_is_refused_without_the_diagnostic_model(scene, cli):
    """The refusal does not wait for ``free_rig/0``: a missing file there must not hide it."""
    moved = poses_sfm(scene, turns=turned(crops_of(scene, 0)[1], 0.1))
    backend = RealRun(moved, edit=lambda out: shutil.rmtree(out / "free_rig"))
    assert "differs from the crop records" in cli(scene.fs, backend, "global", code=2).message


@pytest.mark.parametrize("mapper", MAPPERS)
def test_t60_a_relation_that_cannot_be_judged_is_refused(scene, cli, mapper):
    """T60 (P10-36 ⑨): one registered panorama, one centre for all of them, and one crop per
    panorama. A real run is refused with the reason, and no message holds a word §5.2 keeps off
    `visual run`'s console."""
    one_centre = {p: (R, np.zeros(3)) for p, (R, _) in scene.parents.items()}
    for sfm, reason, counts in (
        (
            poses_sfm(scene, registered=crops_of(scene, 1)),
            "fewer_than_two_registered_parents",
            "1 registered panorama(s), 7 crop pair(s)",
        ),
        (
            poses_sfm(scene, parents=one_centre),
            "zero_median_step",
            "4 registered panorama(s), 28 crop pair(s)",
        ),
        (
            poses_sfm(scene, registered=[c.name for c in scene.crops if c.view == "p0y01"]),
            "no_parent_with_two_crops",
            "4 registered panorama(s), 0 crop pair(s)",
        ),
    ):
        run = cli(scene.fs, RealRun(sfm), mapper, code=2)
        assert f"cannot be judged ({reason}): {counts}" in run.message
        assert visual_violations([run.message]) == []


@pytest.mark.parametrize("component", [(), ("--component", "0")], ids=["", "component_0"])
@pytest.mark.parametrize(
    ("mapper", "models", "names"),
    [
        ("global", ["mapper/1"], "2 reconstruction(s) under mapper/: 0, 1."),
        ("incremental", ["sparse/1"], "2 reconstruction(s) under sparse/: 0, 1."),
        ("global", None, "1 reconstruction(s) under mapper/: 1."),
    ],
    ids=["global_two", "incremental_two", "global_only_1"],
)
def test_t60_a_mapper_that_left_more_than_reconstruction_0_is_refused(
    scene, cli, mapper, models, names, component
):
    """T60 (P10-36 ④): a second reconstruction, or one that is not named 0, is exit 2, also with
    ``--component 0``. The other reconstruction holds only ``cameras.bin``, as COLMAP leaves it:
    counting text models would not see it, and the model in ``sparse/0`` passes the check."""

    def only_1(out: Path) -> None:
        (out / "mapper" / "0").rename(out / "mapper" / "1")

    edit = only_1 if models is None else leave(*models)
    run = cli(scene.fs, RealRun(poses_sfm(scene), edit=edit), mapper, *component, code=2)
    assert f"COLMAP's {mapper} mapper left {names}" in run.message
    assert "naming another component does not help" in run.message
    assert visual_violations([run.message]) == []


def test_t60_a_text_model_counts_as_a_reconstruction_too(scene, cli):
    """A directory with ``cameras.txt`` alone is a model as well as one with ``cameras.bin``."""
    backend = RealRun(
        poses_sfm(scene), edit=lambda out: write_marker(out / "mapper" / "1", "cameras.txt")
    )
    run = cli(scene.fs, backend, "global", code=2)
    assert "left 2 reconstruction(s) under mapper/: 0, 1." in run.message


def edit_image_line(model: str, name: str, change: Callable[[list[str]], list[str]]):
    """Change the fields of one image's header line in ``<model>/images.txt``."""

    def edit(out: Path) -> None:
        path = out / model / "images.txt"
        lines = path.read_text(encoding="utf-8").splitlines()
        (at,) = [i for i, line in enumerate(lines) if line.endswith(" " + name)]
        lines[at] = " ".join(change(lines[at].split()))
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return edit


@pytest.mark.parametrize("model", ["sparse/0", "free_rig/0"])
def test_t60_an_image_without_a_crop_record_is_refused(scene, cli, model):
    """A registered name that no crop record has is refused, not skipped: here the crop turned by
    5° carries it, and without it the rest of the rig is as configured."""
    crop = crops_of(scene, 2)[5]
    stray = crop.replace(".png", "_x.png")
    rename = edit_image_line(model, crop, lambda tok: [*tok[:9], stray])
    turns = turned(crop, 5.0) if model == "sparse/0" else None
    run = cli(scene.fs, RealRun(poses_sfm(scene, turns=turns), edit=rename), "global", code=2)
    assert f"no crop record for: {stray}." in run.message
    assert visual_violations([run.message]) == []


@pytest.mark.parametrize("model", ["sparse/0", "free_rig/0"])
@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda tok: [*tok[:3], "abc", *tok[4:]], "could not convert string to float: 'abc'"),
        (lambda tok: [*tok[:5], "nan", *tok[6:]], "a pose value is not finite"),
        (lambda tok: [tok[0], "0", "0", "0", "0", *tok[5:]], "zero quaternion"),
        (lambda tok: tok[:6], "6 fields, not 10"),
    ],
    ids=["not_a_number", "nan", "no_rotation", "short"],
)
def test_t60_a_line_that_is_no_image_line_is_refused(scene, cli, model, change, reason):
    """A damaged line of ``images.txt``, in the result or in the diagnostic model, is exit 2 with
    the reason, not a traceback, and nothing is recorded. The diagnostic model's names the line too;
    it starts with the path, which is not compared."""
    edit = edit_image_line(model, crops_of(scene, 1)[0], change)
    run = cli(scene.fs, RealRun(poses_sfm(scene), edit=edit), "global", code=2)
    assert f"({reason})" in run.message
    assert model == "sparse/0" or " line " in run.message
    assert visual_violations([run.message]) == []


def not_utf8(path: Path) -> None:
    path.write_bytes(path.read_bytes() + b"\xff\xfe")


@pytest.mark.parametrize(
    ("file", "damage", "message"),
    [
        ("free_rig/0/images.txt", Path.unlink, "cannot be read as a COLMAP images.txt"),
        ("free_rig/0/images.txt", not_utf8, "cannot be read as a COLMAP images.txt"),
        ("sparse/0/images.txt", not_utf8, "cannot read the text model sparse/0"),
        (
            "sparse/0/cameras.txt",
            lambda path: path.write_text("1 PINHOLE 32\n", encoding="utf-8"),
            "cannot read the text model sparse/0",
        ),
        (
            "sparse/0/cameras.txt",
            lambda path: path.write_text("1 PINHOLE 32 32 16\n", encoding="utf-8"),
            "cannot read the text model sparse/0 (camera 1: PINHOLE, 32 x 32, 1 parameter(s))",
        ),
        (
            "sparse/0/cameras.txt",
            lambda path: path.write_text("1 PINHOLE 0 32 16 16 16 16\n", encoding="utf-8"),
            "cannot read the text model sparse/0 (camera 1: PINHOLE, 0 x 32, 4 parameter(s))",
        ),
        (
            "sparse/0/points3D.txt",
            lambda path: path.write_text("1 0 0 0 300 0 0 0.5\n", encoding="utf-8"),
            "cannot read the text model sparse/0",
        ),
    ],
    ids=[
        "free_missing",
        "free_not_utf8",
        "not_utf8",
        "camera_cut",
        "camera_cut_in_the_parameters",
        "camera_of_no_width",
        "colour_300",
    ],
)
def test_t60_an_unreadable_model_is_refused(scene, cli, file, damage, message):
    backend = RealRun(poses_sfm(scene), edit=lambda out: damage(out / file))
    run = cli(scene.fs, backend, "incremental", code=2)
    assert message in run.message
    assert visual_violations([run.message]) == []


@pytest.mark.parametrize("model", ["sparse/0", "free_rig/0"])
def test_t60_an_image_name_that_appears_twice_is_refused(scene, cli, model):
    """Two poses under one name: neither is taken in silence."""
    one, two = crops_of(scene, 1)[:2]
    edit = edit_image_line(model, two, lambda tok: [*tok[:9], one])
    run = cli(scene.fs, RealRun(poses_sfm(scene), edit=edit), "global", code=2)
    assert f"image {one} appears twice" in run.message


# ---------------------------------------------------------------- T61: a substituted run


def substituted(scene, tmp_path, sfm):
    """The block ``run_sfm(executor=)`` wrote, read back; every null in it has a reason."""
    _, out = run_sfm(scene.fs, tmp_path / f"sfm_{len(list(tmp_path.iterdir()))}", executor=sfm)
    rec, _ = load_sfm(out)
    relation = rec.rig_relation
    assert not rec.real_sfm_execution and rec.options["rig_relation"] == "fixed"
    assert (relation.method, relation.verdict) == ("substituted", "not_judged")
    assert relation.free_ba is None
    assert relation.null_reasons["free_ba"] == "substituted_execution"
    assert_nulls_explained(relation)
    return relation


def test_t61_a_substituted_run_is_recorded_and_not_judged(scene, tmp_path):
    """T61 (P10-36 ⑨): one crop turned by 0.1° in a substituted model is written down as 0.1° and
    not refused."""
    crop = crops_of(scene, 2)[5]
    relation = substituted(scene, tmp_path, poses_sfm(scene, turns=turned(crop, 0.1)))
    assert relation.max_rotation_deg == pytest.approx(0.1, rel=1e-4)
    assert relation.worst.rotation == crop
    assert relation.max_translation_over_step < 1e-6
    assert (relation.n_parents, relation.n_pairs) == (N_PANO, N_PANO * (N_CROPS - 1))
    assert set(relation.null_reasons) == {"free_ba"}


def test_t61_an_image_without_a_crop_record_is_left_out_of_a_substituted_run(scene, tmp_path):
    """T60's refusal of such a name is for real runs only: here its pair is not measured."""
    crop = crops_of(scene, 2)[5]
    rename = edit_image_line(
        "sparse/0", crop, lambda tok: [*tok[:9], crop.replace(".png", "_x.png")]
    )

    def sfm(images_dir, work_dir, opts):
        done = poses_sfm(scene, turns=turned(crop, 5.0))(images_dir, work_dir, opts)
        rename(work_dir)
        return done

    relation = substituted(scene, tmp_path, sfm)
    assert (relation.n_parents, relation.n_pairs) == (N_PANO, N_PANO * (N_CROPS - 1) - 1)
    assert relation.max_rotation_deg < 1e-6


def test_t61_only_what_cannot_be_had_is_null(scene, tmp_path):
    """One registered panorama, and one centre for all panoramas: there is no step to divide by,
    but the angle and the crops of both maxima are there. One crop per panorama: there is no pair,
    so nothing is."""
    crop = crops_of(scene, 1)[4]
    turns = turned(crop, 0.1)
    one = poses_sfm(scene, turns=turns, registered=crops_of(scene, 1))
    one_centre = {p: (R, np.zeros(3)) for p, (R, _) in scene.parents.items()}
    for sfm, reason, n_parents in (
        (one, "fewer_than_two_registered_parents", 1),
        (poses_sfm(scene, turns=turns, parents=one_centre), "zero_median_step", N_PANO),
    ):
        relation = substituted(scene, tmp_path, sfm)
        assert relation.null_reasons["max_translation_over_step"] == reason
        assert relation.max_rotation_deg == pytest.approx(0.1, rel=1e-4)
        assert relation.worst.rotation == crop and relation.worst.translation is not None
        assert relation.n_parents == n_parents

    view = [c.name for c in scene.crops if c.view == "p1y02"]
    relation = substituted(scene, tmp_path, poses_sfm(scene, registered=view))
    assert (relation.n_parents, relation.n_pairs) == (N_PANO, 0)
    fields = {"max_rotation_deg", "max_translation_over_step", "worst.rotation"}
    assert {k: v for k, v in relation.null_reasons.items() if k != "free_ba"} == dict.fromkeys(
        fields | {"worst.translation"}, "no_parent_with_two_crops"
    )


def test_t61_image_names_with_spaces_are_read_whole(spaced_scene, tmp_path):
    relation = substituted(spaced_scene, tmp_path, poses_sfm(spaced_scene))
    assert (relation.n_parents, relation.n_pairs) == (3, 3 * (N_CROPS - 1))
    assert relation.max_rotation_deg < 1e-6 and relation.max_translation_over_step < 1e-6
    assert relation.worst.rotation in {c.name for c in spaced_scene.crops}


# ---------------------------------------------------------------- T62: the record


def photo_set(tmp_path: Path, kind: str) -> Path:
    textured_frames(tmp_path / f"src_{kind}", 3, (64, 48))
    _, fs = build_frameset(tmp_path / f"fs_{kind}", kind=kind, image_dir=tmp_path / f"src_{kind}")
    return fs


def test_t62_a_1_0_record_reads_as_1_1_without_a_relation(scene, tmp_path):
    """T62 (P10-36 ⑭): a file written before 1.1 loads, with both new fields null and the rest as
    it was; a record built in code says 1.1; a later version is refused."""
    rec, out = run_sfm(scene.fs, tmp_path / "sfm", executor=StandInSfm())
    path = out / SFM_FILE
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert rec.schema_version == on_disk["schema_version"] == SfmRecord.SCHEMA_VERSION == "1.1"
    assert on_disk["rig_relation"]["verdict"] == "not_judged"

    old = {**on_disk, "schema_version": "1.0"}
    del old["rig_relation"], old["focal_diagnostics"]
    path.write_text(json.dumps(old), encoding="utf-8")
    loaded, _ = load_sfm(out)
    assert loaded.schema_version == "1.1"
    assert loaded.rig_relation is None and loaded.focal_diagnostics is None
    new_fields = {"schema_version", "rig_relation", "focal_diagnostics"}
    assert loaded.model_dump(exclude=new_fields) == rec.model_dump(exclude=new_fields)

    with pytest.raises(ContractError, match="newer than supported"):
        SfmRecord.from_dict({**on_disk, "schema_version": "1.2"})


@pytest.mark.parametrize("kind", ["video", "image_set"])
def test_t62_other_kinds_have_no_relation_and_no_option_key(scene, tmp_path, kind):
    """Frame sets without crops carry a null relation and no ``options.rig_relation``. That holds
    also for the options object of a 360 run used again: ``run_sfm`` leaves it as it was, so the
    360 set's rig does not reach the next one."""
    options = SfMOptions()
    seen: list[Path | None] = []

    def executor(images_dir, work_dir, opts):
        seen.append(opts.rig_config)
        return StandInSfm()(images_dir, work_dir, opts)

    rec, out = run_sfm(scene.fs, tmp_path / "sfm360", options=options, executor=executor)
    assert rec.options["rig_relation"] == "fixed" and rec.rig_relation is not None
    assert options == SfMOptions()

    fs = photo_set(tmp_path, kind)
    rec, _ = run_sfm(fs, tmp_path / "sfm", options=options, executor=executor)
    assert rec.rig_relation is None and "rig_relation" not in rec.options
    assert rec.options["rig_config"] is None
    assert seen == [out / "rig_config.json", None]


@pytest.mark.parametrize("kind", ["video", "image_set"])
def test_t62_a_real_run_of_the_other_kinds_is_judged_as_before(tmp_path, cli, kind):
    """P10-36 ④ and ⑥ look at rig runs only. A photo run of the incremental mapper with a second,
    binary-only reconstruction goes on not seeing it (Phase 9 O-11) and has no relation."""
    fs = photo_set(tmp_path, kind)
    run = cli(fs, RealRun(StandInSfm(), edit=leave("sparse/1")), "incremental", code=0)
    rec, _ = load_sfm(run.out)
    assert rec.real_sfm_execution and rec.rig_relation is None
    assert "rig_relation" not in rec.options


def test_t62_a_model_of_the_other_kinds_that_cannot_be_read_is_refused(tmp_path, cli):
    """The model is read the same way for every kind: exit 2, where it used to be a traceback."""
    backend = RealRun(StandInSfm(), edit=lambda out: not_utf8(out / "sparse/0/images.txt"))
    run = cli(photo_set(tmp_path, "image_set"), backend, "global", code=2)
    assert "cannot read the text model sparse/0" in run.message


def test_t62_a_rig_config_for_a_set_without_crops_is_refused(tmp_path):
    """The rig comes from the crop records alone. One that the caller sets for a set without any is
    refused, not dropped in silence, and before ``overwrite`` removes a reconstruction."""
    fs = photo_set(tmp_path, "image_set")
    _, out = run_sfm(fs, tmp_path / "sfm", executor=StandInSfm())
    before = (out / SFM_FILE).read_bytes()
    second = StandInSfm()
    options = SfMOptions(rig_config=tmp_path / "my_rig.json")
    with pytest.raises(ContractError, match=r"my_rig\.json.* has no crops"):
        run_sfm(fs, out, options=options, executor=second, overwrite=True)
    assert second.calls == [] and (out / SFM_FILE).read_bytes() == before


# ---------------------------------------------------------------- T63: --dry-run


@pytest.mark.parametrize("mapper", MAPPERS)
def test_t63_the_dry_run_prints_the_commands_of_the_run(scene, tmp_path, monkeypatch, mapper):
    """T63: the preview of a 360 set is the run's own list into the same OUT, rig commands
    included, one command per line whatever the console's width and whatever OUT is called, and it
    makes nothing."""
    out = tmp_path / "out[x]:x:"
    argv = ["ingest", "video", "sfm", str(scene.fs), str(out), "--mapper", mapper]
    argv += ["--fix-intrinsics", "--no-gpu"]
    # Not ``width``: restoring that property would pin the shared console to today's width.
    monkeypatch.setattr(console, "_width", 60)
    dry = CliRunner().invoke(app, [*argv, "--dry-run"])
    assert dry.exit_code == 0, dry.output
    assert not out.exists()

    ran: list[str] = []

    def record(self, images_dir, work_dir, opts):
        ran.extend(" ".join(c) for c in self.commands(images_dir, work_dir, opts))
        raise ContractError("recorded")

    monkeypatch.setattr(SfMBackend, "run", record)
    res = CliRunner().invoke(app, argv)
    assert res.exit_code == 2 and "recorded" in res.output, res.output
    assert dry.output.splitlines() == ran
    assert sum(line.startswith("colmap bundle_adjuster ") for line in ran) == (
        2 if mapper == "global" else 1
    )


# ---------------------------------------------------------------- T79: K is not estimated


HOW = ("--fix-intrinsics", "sfm_options.fix_intrinsics: true")


@pytest.mark.parametrize("mapper", MAPPERS)
def test_t79_a_real_360_run_without_fixed_k_is_refused(scene, tmp_path, monkeypatch, mapper):
    """T79 (PO 2026-12-27): the crops' K is exact, so a real run that would estimate it is exit 2
    before COLMAP, the message names both ways to say it, and no directory is made. The option is
    not switched on for the caller."""
    ran: list[SfMOptions] = []
    monkeypatch.setattr(SfMBackend, "run", lambda self, images, out, opts: ran.append(opts))
    out = tmp_path / "sfm"
    argv = ["ingest", "video", "sfm", str(scene.fs), str(out), "--mapper", mapper]
    res = CliRunner().invoke(app, argv)
    text = " ".join(re.sub(r"\x1b\[[0-9;]*m", "", res.output).split())
    assert res.exit_code == 2 and text.startswith("error: "), res.output
    assert all(how in text for how in HOW), text
    assert "P10-36" in text and visual_violations([text]) == []
    assert ran == [] and not out.exists()


@pytest.mark.parametrize("options", [None, SfMOptions()], ids=["none", "default"])
def test_t79_the_refusal_comes_before_overwrite_removes_anything(scene, tmp_path, options):
    """Also from Python, where the options may be left out: with ``overwrite`` the reconstruction
    that is there stays, byte for byte, and the caller's options stay as they were."""
    _, out = run_sfm(scene.fs, tmp_path / "sfm", executor=poses_sfm(scene))
    before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    with pytest.raises(ContractError, match="fix_intrinsics is off"):
        run_sfm(scene.fs, out, options=options, overwrite=True)
    assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == before
    assert options is None or options == SfMOptions()


@pytest.mark.parametrize("mapper", MAPPERS)
def test_t79_the_dry_run_is_refused_too(scene, tmp_path, mapper):
    """A preview of commands the run would refuse is not printed (its passing twin is T63)."""
    out = tmp_path / "sfm"
    argv = ["ingest", "video", "sfm", str(scene.fs), str(out), "--mapper", mapper, "--dry-run"]
    res = CliRunner().invoke(app, argv)
    text = " ".join(re.sub(r"\x1b\[[0-9;]*m", "", res.output).split())
    assert res.exit_code == 2 and all(how in text for how in HOW), res.output
    assert "colmap feature_extractor" not in text and not out.exists()


def test_t79_crop_names_from_before_p10_14_keep_their_own_refusal(scene, tmp_path, monkeypatch):
    """Such a set has to be rebuilt whatever the options are, so that is what is said first."""
    rec, root = load_frameset(scene.fs)
    crops = [c.model_copy(update={"name": c.name.replace("_pano", "-pano")}) for c in rec.crops]
    old = rec.model_copy(update={"crops": crops})
    monkeypatch.setattr(sfm_run, "load_frameset", lambda _: (old, root))
    monkeypatch.setattr(sfm_run, "check_frameset", lambda *_: None)
    with pytest.raises(ContractError, match="before P10-14"):
        run_sfm(scene.fs, tmp_path / "sfm")


def test_t79_a_substituted_run_is_left_as_it_was(scene, tmp_path):
    """It estimates nothing: without the option, and with a K 1 % off, it is recorded as it is."""
    sfm = poses_sfm(scene)
    sfm.k_scale = (1.0, 1.01)
    rec, _ = run_sfm(scene.fs, tmp_path / "sfm", executor=sfm)
    assert rec.options["fix_intrinsics"] is False and not rec.real_sfm_execution
    assert rec.cameras[0].params[1] == pytest.approx(1.01 * scene.crops[0].fy)


@pytest.mark.parametrize("kind", ["video", "image_set"])
def test_t79_the_other_kinds_are_left_as_they_were(tmp_path, cli, kind):
    """Their K is not known: a real run and its preview go on without the option, and the record
    says that K was estimated."""
    fs = photo_set(tmp_path, kind)
    run = cli(fs, RealRun(StandInSfm()), "global", code=0)
    assert load_sfm(run.out)[0].options["fix_intrinsics"] is False
    argv = ["ingest", "video", "sfm", str(fs), str(tmp_path / "sfm"), "--dry-run"]
    dry = CliRunner().invoke(app, argv)
    assert dry.exit_code == 0 and dry.output.startswith("colmap feature_extractor "), dry.output


# ---------------------------------------------------------------- T80: K in the result


def k_scaled(scene, k_scale: tuple[float, float]) -> ps.PoseSfm:
    sfm = poses_sfm(scene)
    sfm.k_scale = k_scale
    return sfm


@pytest.mark.parametrize("mapper", MAPPERS)
def test_t80_a_result_with_another_k_is_refused(scene, cli, mapper):
    """T80 (PO 2026-12-27): fy 2e-6 too long is exit 2 with the value, the crop, the parameter and
    the tolerance, and no ``sfm.json``; 5e-7 passes, as TH7 has it."""
    run = cli(scene.fs, RealRun(k_scaled(scene, (1.0, 1.0 + 2e-6))), mapper, code=2)
    m = re.search(
        r"max \|K / K_crop - 1\| (\S+) at (\S+) \(fy\), tolerance 1e-06; COLMAP version: "
        r"COLMAP 4\.0\.4 ",
        run.message,
    )
    assert m and m[2] in {c.name for c in scene.crops}, run.message
    assert float(m[1]) == pytest.approx(2e-6, rel=1e-3)
    assert "P10-36" in run.message and visual_violations([run.message]) == []
    cli(scene.fs, RealRun(k_scaled(scene, (1.0, 1.0 + 5e-7))), mapper, code=0)


def test_t80_the_k_quarter_too_short_of_the_run_that_raised_it(scene, cli):
    """The finding behind the rule: fx right, fy 151 px where 200 px is true, the relation kept."""
    run = cli(scene.fs, RealRun(k_scaled(scene, (1.0, 0.755))), "global", code=2)
    assert "max |K / K_crop - 1| 0.245 at " in run.message


@pytest.mark.parametrize(
    ("camera", "message"),
    [
        ("6 PINHOLE 32 32 16 16 16.1 16", "0.00625 at p1y01/p1y01_pano_000.png (cx)"),
        ("6 PINHOLE 32 32 16 -16 16 16", "2 at p1y01/p1y01_pano_000.png (fy)"),
        ("6 PINHOLE 32 32 nan 16 16 16", "inf at p1y01/p1y01_pano_000.png (fx)"),
        ("6 PINHOLE 32 32 16 16 16", "(camera model PINHOLE, 3 parameter(s))"),
        ("6 OPENCV 32 32 16 16 16 16 0 0 0 0", "(camera model OPENCV, 8 parameter(s))"),
        ("9 PINHOLE 32 32 16 16 16 16", "(camera model missing from cameras.txt, 0 parameter(s))"),
    ],
    ids=["cx", "negative", "nan", "cut", "other_model", "no_camera"],
)
def test_t80_one_camera_of_the_ring_is_enough(scene, cli, camera, message):
    """The camera of one view of the tilted row alone is off, or no K can be read from it: refused.
    COLMAP has a camera per view, so the other seven are right."""

    def edit(out: Path) -> None:
        path = out / "sparse" / "0" / "cameras.txt"
        lines = path.read_text(encoding="utf-8").splitlines()
        (at,) = [i for i, line in enumerate(lines) if line.startswith("6 ")]
        assert lines[at].split()[1:4] == ["PINHOLE", "32", "32"]
        lines[at] = camera
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    run = cli(scene.fs, RealRun(poses_sfm(scene), edit=edit), "global", code=2)
    assert "differs from the crop records: max |K / K_crop - 1| " in run.message
    assert message in run.message, run.message


def test_t80_the_deviation_is_th7(scene, tmp_path):
    """The limit is TH7's number, and the value is what the 360 preconditions of ``tags
    triangulate`` measure on the same model, over registered crops only."""
    assert CROP_K_TOL == TAGSET_THRESHOLDS["max_k_deviation"] == 1e-6
    sfm = poses_sfm(scene, registered=[c.name for c in scene.crops if c.view != "p0y00"])
    sfm.k_scale = (1.0 + 3e-5, 1.0 - 7e-5)
    _, out = run_sfm(scene.fs, tmp_path / "sfm", executor=sfm)
    model = read_text_model(out / "sparse" / "0")
    cameras = {
        name: (model.cameras[im.camera_id].model, model.cameras[im.camera_id].params)
        for name, im in model.by_name().items()
    }
    found, crop, what = crop_k_deviation(scene.crops, cameras)
    convention = load_frameset(scene.fs)[0].pano_convention.to_manifest()
    th7 = rig_preconditions(scene.crops, model, convention)
    assert found == th7.th7_max == pytest.approx(7e-5, rel=1e-3)
    assert what == "fy" and not crop.startswith("p0y00/")


def test_t80_each_parameter_is_compared_with_its_own():
    """A K whose numbers differ, unlike the ring's 16, 16, 16, 16. A camera with one focal length has
    it as fx and as fy. A record whose cx is 0 has no ratio: that is refused, not passed or raised."""
    crop = CropRecord(
        name="v/v_a.png",
        parent_frame="a.png",
        view="v",
        yaw_deg=0.0,
        pitch_deg=0.0,
        width=30,
        height=34,
        fx=20.0,
        fy=21.0,
        cx=15.0,
        cy=17.0,
        sha256="0",
    )
    k = (20.0, 21.0, 15.0, 17.0)
    assert crop_k_deviation([crop], {crop.name: ("PINHOLE", k)})[0] == 0.0
    for at, name in enumerate(("fx", "fy", "cx", "cy")):
        off = tuple(v * (1.5 if i == at else 1.0) for i, v in enumerate(k))
        assert crop_k_deviation([crop], {crop.name: ("PINHOLE", off)}) == (0.5, crop.name, name)
    square = crop.model_copy(update={"fy": 20.0})
    simple = {crop.name: ("SIMPLE_PINHOLE", (20.0, 15.0, 17.0))}
    assert crop_k_deviation([square], simple)[0] == 0.0
    assert crop_k_deviation([crop], simple) == (pytest.approx(1 / 21), crop.name, "fy")
    zero = crop.model_copy(update={"cx": 0.0})
    camera = {crop.name: ("PINHOLE", (20.0, 21.0, 0.0, 17.0))}
    assert crop_k_deviation([zero], camera) == (np.inf, crop.name, "cx")


def test_t80_a_crop_whose_name_has_a_space_is_compared_too(spaced_scene, cli):
    """A crop that is not found under its whole name would be left out without a word."""
    backend = RealRun(k_scaled(spaced_scene, (1.0, 1.1)))
    run = cli(spaced_scene.fs, backend, "global", code=2)
    assert "max |K / K_crop - 1| 0.1 at p0y00/p0y00_R001 (0).png (fy)" in run.message
