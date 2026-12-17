"""The trainer stand-in of ``tests/visual_fakes.py`` (Phase 9 V1, WP2b).

The visual gate's tests run the upstream trainer through ``StandInTrainer``, so what the stand-in
does is what those tests can show about the trainer input (docs/PHASE9_CONTRACT.md §5.3, §2.1
A1/A2/A3/A7/A8, V-T13). These tests pin the stand-in to the pinned upstream behaviour:

* the Parser: the A1 failure on an SfM directory, ``.bin`` before ``.txt``, camera ids 0–5, the
  silent pairing of sorted file lists (A8), the ``.jpg`` resize into ``images_<f>_png/``;
* the trainer: tyro's argv rules, ``cfg.yml`` as ``yaml.dump(vars(cfg))`` that reads back as the
  configuration ``build_command`` requested, the files and steps upstream writes, the model's
  Gaussian means exactly the SfM points (D45), and every knob the later gate tests use.
"""

from __future__ import annotations

import os
import shutil
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest
import yaml
from minegs.core.errors import ContractError
from minegs.core.pointcloud import read_ply
from minegs.ingest.common.colmap_io import (
    Camera,
    read_model,
    read_model_binary,
    write_model,
    write_model_binary,
)
from minegs.ingest.video.models import load_frameset
from minegs.ingest.video.sfm.models import load_sfm
from minegs.train.backends.gsplat import GsplatBackend, read_trainer_config, strategy_name
from minegs.train.runner.base import _MISSING, _cfg_value, _same
from minegs.visual.profiles import load_visual_profile
from minegs.visual.trainer_input import (
    build_trainer_input,
    check_sfm_model,
    verify_upstream_png_set,
)
from minegs.viz.gaussians import load_gaussians

from visual_fakes import (
    CFG_DELETE,
    FORK_CAMERA_MODELS,
    UPSTREAM_CONFIG,
    StandInMisuseError,
    StandInSfm,
    StandInTrainer,
    UpstreamUsageError,
    build_inputs,
    plant_cameras_bin,
    plant_colmap_bin,
    textured_frames,
    tiny_model,
    upstream_cfg_yaml,
    upstream_config,
    upstream_parser_check,
    upstream_ply_bytes,
    upstream_property_names,
)

MAX_STEPS = {"preview": 7000, "full": 30000}


# ---------------------------------------------------------------- inputs


@pytest.fixture(scope="module")
def _built(tmp_path_factory):
    return {"root": tmp_path_factory.mktemp("stand_in"), "trees": {}}


@pytest.fixture
def make(_built, tmp_path):
    """``make(kind, data_factor, **build_inputs kwargs)`` -> a fresh copy of ``<root>`` holding
    ``in/frameset``, ``in/sfm`` and the trainer input ``visual/v.partial/trainer_input`` (built
    once per module for each distinct request). ``data_factor=None`` builds no trainer input."""

    def _make(kind: str = "video", data_factor: int | None = 1, **kw) -> Path:
        key = repr((kind, data_factor, sorted(kw.items())))
        trees = _built["trees"]
        if key not in trees:
            root = _built["root"] / f"b{len(trees)}"
            fs, sfm = build_inputs(root / "in", kind, **kw)
            if data_factor is not None:
                rec_fs, fs = load_frameset(fs)
                rec_sfm, sfm = load_sfm(sfm)
                build_trainer_input(
                    _ti(root), fs, rec_fs, check_sfm_model(sfm, rec_sfm), rec_sfm, data_factor
                )
            trees[key] = root
        dst = tmp_path / f"case{len(list(tmp_path.iterdir()))}"
        shutil.copytree(trees[key], dst)
        (dst / "visual" / "v.partial" / "log").mkdir(parents=True, exist_ok=True)
        return dst

    return _make


def _ti(root: Path) -> Path:
    return root / "visual" / "v.partial" / "trainer_input"


def _result(root: Path) -> Path:
    return root / "visual" / "v.partial" / "trainer"


def _log(root: Path) -> Path:
    return root / "visual" / "v.partial" / "log" / "train.log"


def _command(data_dir: Path, result_dir: Path, name: str = "preview", data_factor: int = 1):
    """The gate's command: ``build_command`` on a visual profile, argv[0] ``sys.executable``."""
    profile = load_visual_profile(name)
    profile.data_factor = data_factor
    cmd = GsplatBackend().build_command(
        data_dir, result_dir, profile, trainer=Path("simple_trainer.py"), check_trainer=False
    )
    return [sys.executable, *cmd.argv[1:]], cmd, profile


def _run(root: Path, trainer: StandInTrainer | None = None, *, data_dir: Path | None = None, **kw):
    trainer = trainer or StandInTrainer()
    argv, cmd, profile = _command(data_dir or _ti(root), _result(root), **kw)
    code = trainer(argv, {"MINEGS_BACKEND": "gsplat", "CUDA_VISIBLE_DEVICES": "0"}, _log(root))
    return code, trainer, cmd, profile


def _files(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def _bin_xyz(ti: Path) -> np.ndarray:
    pts = read_model_binary(ti / "sparse" / "0").points3D
    return np.array([p.xyz for p in pts.values()], dtype=np.float32)


# ---------------------------------------------------------------- the Parser


@pytest.mark.parametrize(("factor", "folder"), [(1, "images"), (4, "images_4")])
def test_a1_an_sfm_directory_fails_for_lack_of_images(make, factor, folder):
    """§2.1 A1 (V-T13): the SfM directory, as a real COLMAP leaves it (TXT and ``.bin``), given
    as ``--data_dir``: the model is read, then ``Image folder …/images does not exist.``."""
    root = make("video", None)
    sfm = root / "in" / "sfm"
    plant_colmap_bin(sfm)
    with pytest.raises(ValueError) as e:
        upstream_parser_check(sfm, factor)
    assert str(e.value) == f"Image folder {os.path.join(sfm, folder)} does not exist."

    trainer = StandInTrainer()
    code, *_ = _run(root, trainer, data_dir=sfm, data_factor=factor)
    assert code == 1
    assert isinstance(trainer.errors[0], ValueError)
    log = _log(root).read_text(encoding="utf-8")
    assert f"ValueError: Image folder {os.path.join(sfm, folder)} does not exist." in log
    # Runner.__init__ made its directories before the Parser failed; nothing was written.
    assert _files(_result(root)) == []
    assert {p.name for p in _result(root).iterdir()} == {"ckpts", "stats", "renders", "ply", "tb"}


def test_the_pinned_reader_cannot_read_a_text_model(make):
    """gsplat's pinned COLMAP reader on Python 3: ``images.txt`` and ``points3D.txt`` fail,
    ``cameras.txt`` reads (OPENCV and OPENCV_FISHEYE excepted). So a text-only SfM directory
    (the stand-in SfM's) fails before the image folder check."""
    root = make("video", 1)
    sfm, ti = root / "in" / "sfm", _ti(root)
    with pytest.raises(Exception) as e:  # the reader raises a bare Exception
        upstream_parser_check(sfm, 1)
    assert type(e.value) is Exception
    assert str(e.value) == "Input quaternion should be a 3- or 4-vector"

    txt = root / "txt"
    write_model(read_model_binary(ti / "sparse" / "0"), txt)
    sparse = ti / "sparse" / "0"
    (sparse / "points3D.bin").unlink()
    shutil.copy(txt / "points3D.txt", sparse)
    with pytest.raises(ValueError, match=r"^cannot reshape array of size 1 into shape \(2\)$"):
        upstream_parser_check(ti, 1)


@pytest.mark.parametrize(
    ("model", "params", "error"),
    [
        ("SIMPLE_PINHOLE", [70.0, 32.0, 24.0], None),
        ("PINHOLE", [70.0, 71.0, 32.0, 24.0], None),
        ("OPENCV", [70.0, 71.0, 32.0, 24.0, 0.0, 0.0, 0.0, 0.0], TypeError),
        ("FULL_OPENCV", [70.0, 71.0, 32.0, 24.0] + [0.0] * 8, Exception),
    ],
)
def test_cameras_txt_is_read_with_the_readers_python_3_semantics(make, model, params, error):
    root = make("video", 1)
    ti = _ti(root)
    sparse = ti / "sparse" / "0"
    m = read_model_binary(sparse)
    for cam in m.cameras.values():
        cam.model, cam.params = model, params
    write_model(m, root / "txt")
    (sparse / "cameras.bin").unlink()
    shutil.copy(root / "txt" / "cameras.txt", sparse)
    if error is None:
        parse = upstream_parser_check(ti, 1)
        assert parse.read_from == {
            "cameras": "cameras.txt",
            "images": "images.bin",
            "points3D": "points3D.bin",
        }
        assert parse.Ks[1][0, 0] == 70.0
    else:
        with pytest.raises(error) as e:
            upstream_parser_check(ti, 1)
        assert type(e.value) is error
        want = {
            TypeError: "'map' object is not subscriptable",
            Exception: "Camera type not supported",
        }
        assert str(e.value) == want[error]


def test_each_model_file_is_read_from_its_bin_first(make):
    """A2/§5.3 4: the reader opens ``.bin`` before ``.txt``, file by file."""
    root = make("video", None)
    sfm = root / "in" / "sfm"
    shutil.copytree(root / "in" / "frameset" / "images", sfm / "images")
    plant_cameras_bin(sfm, [99.0, 32.0, 24.0])
    parse = upstream_parser_check(sfm, 1)
    assert parse.read_from == {
        "cameras": "cameras.bin",
        "images": "images.bin",
        "points3D": "points3D.bin",
    }
    assert parse.Ks[1][0, 0] == 99.0
    assert read_model(sfm / "sparse" / "0").cameras[1].params[0] != 99.0


@pytest.mark.parametrize(
    ("kind", "factor", "kw"),
    [
        ("video", 1, {}),
        ("video", 4, {}),
        ("video", 2, {"n": 5}),
        ("video360", 1, {}),
        ("image_set", 4, {"source": "folder"}),
    ],
)
def test_a_trainer_input_parses_as_upstream_reads_it(make, kind, factor, kw):
    """§2.1 A7: ``images/`` and ``sparse/0`` (plus ``images_<f>/``) are enough. Every image is
    paired with its own file, the model comes from the three ``.bin`` files, and the points are
    ``points3D.bin``'s, in file order."""
    root = make(kind, factor, **kw)
    ti = _ti(root)
    parse = upstream_parser_check(ti, factor)
    model = read_model_binary(ti / "sparse" / "0")
    names = sorted(im.name for im in model.images.values())
    folder = "images" if factor == 1 else f"images_{factor}"
    assert parse.read_from == {
        "cameras": "cameras.bin",
        "images": "images.bin",
        "points3D": "points3D.bin",
    }
    assert parse.image_names == names
    assert parse.image_paths == [os.path.join(ti, folder, n) for n in names]
    assert parse.resized_dir is None
    np.testing.assert_array_equal(parse.points, _bin_xyz(ti))
    for cid, cam in model.cameras.items():
        assert parse.imsize[cid] == (cam.width // factor, cam.height // factor)
    by_name = {im.name: im.id for im in model.images.values()}
    point_ids = list(model.points3D)
    assert parse.point_indices
    for name, idx in parse.point_indices.items():
        pids = [point_ids[i] for i in idx]
        assert all(by_name[name] in model.points3D[p].image_ids for p in pids)


def test_camera_ids_zero_to_five_are_read_and_six_is_not(make):
    """§2.1 A3: the reader knows ids 0–5 and refuses every other one."""
    root = make("video", 1)
    sparse = _ti(root) / "sparse" / "0"
    good = {
        "SIMPLE_PINHOLE": [70.0, 32.0, 24.0],
        "PINHOLE": [70.0, 71.0, 32.0, 24.0],
        "SIMPLE_RADIAL": [70.0, 32.0, 24.0, 0.01],
        "RADIAL": [70.0, 32.0, 24.0, 0.01, 0.0],
        "OPENCV": [70.0, 71.0, 32.0, 24.0, 0.0, 0.0, 0.0, 0.0],
        "OPENCV_FISHEYE": [70.0, 71.0, 32.0, 24.0, 0.0, 0.0, 0.0, 0.0],
    }
    assert sorted(name for name, _ in FORK_CAMERA_MODELS.values()) == sorted(good)
    m = read_model_binary(sparse)
    for model, params in [*good.items(), ("FULL_OPENCV", [70.0, 71.0, 32.0, 24.0] + [0.0] * 8)]:
        for cam in m.cameras.values():
            cam.model, cam.params = model, params
        write_model_binary(m, sparse)
        if model in good:
            assert upstream_parser_check(_ti(root), 1).Ks[1][0, 0] == 70.0
        else:
            with pytest.raises(Exception) as e:  # the reader raises a bare Exception
                upstream_parser_check(_ti(root), 1)
            assert (type(e.value), str(e.value)) == (Exception, "Camera type not supported")


def test_sorted_file_lists_are_paired_silently(make):
    """§2.1 A8: a stray file in ``images_<f>/`` shifts the pairs without an error; one in
    ``images/`` leaves the last name without a partner (``KeyError``); a stray that is paired
    first fails at the first image read."""
    root = make("video", 2, n=5)
    ti = _ti(root)
    (ti / "images_2" / "v_000002.ini").write_bytes(b"[.ShellClassInfo]\r\n")
    parse = upstream_parser_check(ti, 2)
    pairs = dict(zip(parse.image_names, parse.image_paths, strict=True))
    assert pairs["v_000001.png"] == str(ti / "images_2" / "v_000001.png")
    assert pairs["v_000002.png"] == str(ti / "images_2" / "v_000002.ini")
    wrong = [n for n, p in pairs.items() if p != str(ti / "images_2" / n)]
    assert wrong == ["v_000002.png", "v_000003.png", "v_000004.png", "v_000005.png"]

    (ti / "images_2" / "v_000002.ini").unlink()
    (ti / "images" / "Thumbs.db").write_bytes(b"\0")
    with pytest.raises(KeyError) as e:
        upstream_parser_check(ti, 2)
    assert e.value.args == ("v_000005.png",)

    (ti / "images" / "Thumbs.db").unlink()
    (ti / "images_2" / "desktop.ini").write_bytes(b"[.ShellClassInfo]\r\n")
    with pytest.raises(ValueError) as e:
        upstream_parser_check(ti, 2)
    assert str(e.value) == (
        f"Could not find a backend to open `{os.path.join(ti, 'images_2', 'desktop.ini')}`` "
        "with iomode `ri`."
    )


def test_the_image_folders_must_exist_downscaled_one_first(make):
    root = make("video", 2)
    ti = _ti(root)
    shutil.move(ti / "images", root / "images.away")
    with pytest.raises(ValueError) as e:
        upstream_parser_check(ti, 2)
    assert str(e.value) == f"Image folder {os.path.join(ti, 'images')} does not exist."
    shutil.rmtree(ti / "images_2")
    with pytest.raises(ValueError) as e:
        upstream_parser_check(ti, 2)
    assert str(e.value) == f"Image folder {os.path.join(ti, 'images_2')} does not exist."


@pytest.mark.parametrize("suffix", [".jpg", ".JPG"])
def test_jpg_frames_are_downscaled_by_the_parser_into_images_f_png(make, suffix):
    """§5.3 5: ``.jpg`` mode. ``images_2/`` holds the originals; the Parser writes
    ``images_2_png/<stem>.png`` at ``round(w / 2)`` and pairs with those."""
    root = make("video", 2, suffix=suffix)
    ti = _ti(root)
    names = sorted(p.name for p in (ti / "images").iterdir())
    assert all(n.endswith(suffix) for n in names)
    parse = upstream_parser_check(ti, 2)
    png = ti / "images_2_png"
    assert parse.resized_dir == str(png)
    stems = [n[: -len(suffix)] + ".png" for n in names]
    assert sorted(p.name for p in png.iterdir()) == stems
    assert parse.image_paths == [str(png / s) for s in stems]
    from PIL import Image

    for s in stems:
        with Image.open(png / s) as im:
            assert (im.size, im.mode) == ((32, 24), "RGB")
    verify_upstream_png_set(ti, 2, names)


def test_jpg_frames_in_a_subfolder_fail_in_the_parser(tmp_path):
    """Upstream's ``_resize_image_folder`` creates ``images_<f>_png`` but not its subfolders,
    and imageio does not create a missing directory: nested ``.jpg`` frames at data_factor 2
    fail there (an image_set folder with subfolders always has data_factor 2 or 4)."""
    d = tmp_path / "data"
    textured_frames(d / "images" / "sub", 3, (64, 48), suffix=".jpg")
    shutil.copytree(d / "images", d / "images_2")
    m = tiny_model()
    for im in m.images.values():
        im.name = "sub/" + im.name.replace(".png", ".jpg")
    m.cameras[1] = Camera(1, "SIMPLE_PINHOLE", 64, 48, [70.0, 32.0, 24.0])
    write_model_binary(m, d / "sparse" / "0")
    with pytest.raises(FileNotFoundError) as e:
        upstream_parser_check(d, 2)
    assert (
        str(e.value)
        == f"[Errno 2] The directory does not exist: '{os.path.join(d, 'images_2_png', 'sub')}'"
    )


def test_other_parser_refusals(make):
    root = make("video", 1)
    ti = _ti(root)
    sparse = ti / "sparse" / "0"
    m = read_model_binary(sparse)
    point = next(iter(m.points3D.values()))
    point.image_ids = point.image_ids.copy()
    point.image_ids[0] = 99
    write_model_binary(m, sparse)
    with pytest.raises(KeyError) as e:
        upstream_parser_check(ti, 1)
    assert e.value.args == (99,)

    m = read_model_binary(sparse)
    m.images, m.points3D = {}, {}
    write_model_binary(m, sparse)
    with pytest.raises(ValueError, match=r"^No images found in COLMAP\.$"):
        upstream_parser_check(ti, 1)

    shutil.rmtree(ti / "sparse")
    with pytest.raises(AssertionError) as e:
        upstream_parser_check(ti, 1)
    assert str(e.value) == f"COLMAP directory {os.path.join(ti, 'sparse')} does not exist."


# ---------------------------------------------------------------- the trainer


@pytest.mark.parametrize("name", ["preview", "full"])
def test_the_stand_in_writes_what_upstream_writes(make, name):
    """cfg.yml, and at ``save_steps - 1`` / ``ply_steps - 1`` below ``max_steps`` and at
    ``max_steps - 1``: ``stats/train_step{step:04d}_rank0.json``, ``ckpts/ckpt_{step}_rank0.pt``,
    ``ply/point_cloud_{step}.ply``. ``collect_evidence`` reads the last step's PLY."""
    root = make("video", 1)
    code, trainer, _cmd, profile = _run(root, name=name)
    assert code == 0
    assert trainer.exit_codes == [0]
    steps = [6999] if name == "preview" else [6999, 29999]
    want = ["cfg.yml"]
    for s in steps:
        want += [f"ckpts/ckpt_{s}_rank0.pt", f"ply/point_cloud_{s}.ply"]
        want += [f"stats/train_step{s:04d}_rank0.json"]
    assert _files(_result(root)) == sorted(want)
    assert (_result(root) / "renders").is_dir()
    assert (_result(root) / "tb").is_dir()
    ev = GsplatBackend().collect_evidence(_result(root), profile)
    assert ev.final_model == _result(root) / "ply" / f"point_cloud_{MAX_STEPS[name] - 1}.ply"
    assert ev.observed_final_step == MAX_STEPS[name] - 1
    assert ev.stats_gaussian_count == len(_bin_xyz(_ti(root)))


@pytest.mark.parametrize(("kind", "factor"), [("video", 4), ("video360", 1)])
def test_the_model_means_are_exactly_the_sfm_points(make, kind, factor):
    """D45: upstream's ``init_type "sfm"`` starts the Gaussians at the SfM points and the
    stand-in trains nothing, so the model's means are ``points3D.bin``'s xyz, in its order. The
    PLY is upstream's layout: no comment line, so it reads as ``UNKNOWN``."""
    root = make(kind, factor)
    code, *_ = _run(root, data_factor=factor)
    assert code == 0
    ply = _result(root) / "ply" / "point_cloud_6999.ply"
    g = load_gaussians(ply)
    np.testing.assert_array_equal(g.xyz.astype(np.float32), _bin_xyz(_ti(root)))
    assert g.property_names == upstream_property_names(3)
    assert g.frame == "UNKNOWN"
    assert read_ply(ply).frame == "UNKNOWN"
    assert b"comment" not in ply.read_bytes()[: g.header_bytes]


@pytest.mark.parametrize("factor", [1, 2, 4])
@pytest.mark.parametrize("name", ["preview", "full"])
def test_cfg_yml_reads_back_as_the_requested_configuration(make, name, factor):
    """``cfg.yml`` through ``read_trainer_config`` equals ``build_command``'s
    ``expected_config`` plus the visual gate's ``disable_viewer``, ``save_ply`` and
    ``ply_steps`` (D20), compared with Phase 4's own ``_cfg_value``/``_same``."""
    root = make("video", factor)
    code, _t, cmd, _p = _run(root, name=name, data_factor=factor)
    assert code == 0
    path = _result(root) / "cfg.yml"
    text = path.read_text(encoding="utf-8")
    assert "!!python/object:gsplat.strategy.default.DefaultStrategy" in text
    assert "!!python/tuple" in text
    with pytest.raises(yaml.constructor.ConstructorError):
        yaml.safe_load(text)
    cfg = read_trainer_config(path)
    want = {
        **cmd.expected_config,
        "disable_viewer": True,
        "save_ply": True,
        "ply_steps": [7000, 30000],
    }
    got = {k: _cfg_value(cfg, k) for k in want}
    assert all(got[k] is not _MISSING and _same(got[k], v) for k, v in want.items()), got
    assert cfg["data_dir"] == str(_ti(root))
    assert cfg["result_dir"] == str(_result(root))
    assert set(cfg) == {*UPSTREAM_CONFIG, "strategy"}


def test_argv_the_gate_must_not_drop_shows_in_cfg_yml(make):
    """V-T19's flags: without ``--disable_viewer`` or ``--no-normalize_world_space`` upstream
    runs with the viewer on and the world normalised, and ``cfg.yml`` says so."""
    root = make("video", 1)
    argv, *_ = _command(_ti(root), _result(root))
    trainer = StandInTrainer()
    argv = [a for a in argv if a not in ("--disable_viewer", "--no-normalize_world_space")]
    assert trainer(argv, {}, _log(root)) == 0
    cfg = read_trainer_config(_result(root) / "cfg.yml")
    assert cfg["disable_viewer"] is False
    assert cfg["normalize_world_space"] is True
    assert "Viewer running... Ctrl+C to exit." in _log(root).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "change",
    [
        ["--no_such_option", "1"],
        ["--save_ply", "True"],
        ["--max_steps"],
        ["--max_steps", "ten"],
        ["--camera_model", "panorama"],
        ["--bilateral_grid_shape", "8", "8"],
        "subcommand",
    ],
)
def test_an_argv_tyro_refuses_exits_2_before_anything(make, change):
    root = make("video", 1)
    argv, *_ = _command(_ti(root), _result(root))
    if change == "subcommand":
        argv = [*argv[:2], "splatfacto", *argv[3:]]
    else:
        argv = argv + change
    trainer = StandInTrainer()
    assert trainer(argv, {}, _log(root)) == 2
    assert not _result(root).exists()
    assert "tyro refuses the arguments (exit 2)" in _log(root).read_text(encoding="utf-8")
    with pytest.raises(UpstreamUsageError):
        upstream_config(argv[2:])


def test_steps_scaler_and_mcmc_follow_upstream():
    cfg = upstream_config(["default", "--max_steps", "1000", "--steps_scaler", "0.5"])
    assert cfg.values["max_steps"] == 500
    assert cfg.values["ply_steps"] == [3500, 15000]
    assert cfg.strategy["refine_stop_iter"] == 7500
    assert cfg.strategy["verbose"] is True
    mcmc = upstream_config(["mcmc"])
    assert mcmc.strategy_class == "MCMCStrategy"
    assert (mcmc.values["init_opa"], mcmc.values["scale_reg"]) == (0.5, 0.01)
    assert "!!python/object:gsplat.strategy.mcmc.MCMCStrategy" in upstream_cfg_yaml(mcmc)


def test_too_few_sfm_points_cannot_initialise(make):
    """``init_type "sfm"`` sizes each Gaussian from its 4 nearest SfM points."""
    root = make("video", 1, sfm=StandInSfm(points=3))
    trainer = StandInTrainer()
    code, *_ = _run(root, trainer)
    assert code == 1
    assert "knn(points, 4) cannot run on 3 SfM points" in str(trainer.errors[0])
    assert not (_result(root) / "cfg.yml").exists()


# ---------------------------------------------------------------- knobs


def test_calls_record_argv_env_and_what_the_data_dir_held(make):
    root = make("video", 2, suffix=".jpg")
    trainer = StandInTrainer()
    code, *_ = _run(root, trainer, data_factor=2)
    assert code == 0
    ((argv, env, listing),) = trainer.calls
    assert argv[0] == sys.executable
    assert argv[argv.index("--data_dir") + 1] == str(_ti(root))
    assert env == {"MINEGS_BACKEND": "gsplat", "CUDA_VISIBLE_DEVICES": "0"}
    assert "images/v_000001.jpg" in listing
    assert "images_2/v_000001.jpg" in listing
    assert {"sparse/0/cameras.bin", "sparse/0/images.bin", "sparse/0/points3D.bin"} <= set(listing)
    # taken before the Parser wrote its pngs
    assert not any(p.startswith("images_2_png/") for p in listing)
    assert (_ti(root) / "images_2_png" / "v_000001.png").is_file()
    assert trainer.parses[0].resized_dir == str(_ti(root) / "images_2_png")


def test_exit_code_stops_after_cfg_yml(make):
    root = make("video", 1)
    code, *_ = _run(root, StandInTrainer(exit_code=3))
    assert code == 3
    assert _files(_result(root)) == ["cfg.yml"]


def test_cfg_override_writes_another_configuration(make):
    root = make("video", 1)
    override = {"data_factor": 2, "save_ply": CFG_DELETE, "strategy": "MCMCStrategy"}
    code, _t, cmd, _p = _run(root, StandInTrainer(cfg_override=override))
    assert code == 0
    cfg = read_trainer_config(_result(root) / "cfg.yml")
    assert cfg["data_factor"] == 2 != cmd.expected_config["data_factor"]
    assert "save_ply" not in cfg
    assert strategy_name(cfg) == "MCMCStrategy"
    # the outputs follow the configuration that ran, not the dump
    assert (_result(root) / "ply" / "point_cloud_6999.ply").is_file()


def test_write_ply_false_and_ply_defects(make):
    root = make("video", 1)
    assert _run(root, StandInTrainer(write_ply=False))[0] == 0
    files = _files(_result(root))
    assert "cfg.yml" in files
    assert not [f for f in files if f.startswith("ply/")]
    for defect in ("no_rot", "zero_quat"):
        shutil.rmtree(_result(root))
        assert _run(root, StandInTrainer(ply_defect=defect))[0] == 0
        with pytest.raises(ContractError):
            load_gaussians(_result(root) / "ply" / "point_cloud_6999.ply")
    with pytest.raises(ValueError):
        StandInTrainer(ply_defect="nan")


def test_drop_png_leaves_the_upstream_png_set_short(make):
    root = make("video", 2, suffix=".jpg")
    names = sorted(p.name for p in (_ti(root) / "images").iterdir())
    assert _run(root, StandInTrainer(drop_png="v_000002.jpg"), data_factor=2)[0] == 0
    assert not (_ti(root) / "images_2_png" / "v_000002.png").exists()
    with pytest.raises(ContractError):
        verify_upstream_png_set(_ti(root), 2, names)

    png_root = make("video", 2)
    with pytest.raises(StandInMisuseError):
        _run(png_root, StandInTrainer(drop_png="v_000002.png"), data_factor=2)


def test_extra_files_are_written_under_result_dir(make):
    root = make("video", 1)
    stray = upstream_ply_bytes(np.zeros((4, 3)))
    assert _run(root, StandInTrainer(extra_files={"renders/x.ply.raw": stray}))[0] == 0
    assert (_result(root) / "renders" / "x.ply.raw").read_bytes() == stray
    for bad in ("../x.ply", "/abs/x.ply"):
        with pytest.raises(ValueError):
            StandInTrainer(extra_files={bad: b""})


def test_block_holds_the_run_until_released(make, tmp_path):
    root = make("video", 1)
    started, release = tmp_path / "started", tmp_path / "release"
    seen: dict[str, list[str]] = {}

    def release_when_started() -> None:
        deadline = time.monotonic() + 60
        while not started.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        seen["files"] = _files(_result(root))
        release.write_text("go", encoding="utf-8")

    t = threading.Thread(target=release_when_started)
    t.start()
    code, *_ = _run(root, StandInTrainer(block=(started, release)))
    t.join()
    assert code == 0
    assert seen["files"] == ["cfg.yml"]
    assert (_result(root) / "ply" / "point_cloud_6999.ply").is_file()

    shutil.rmtree(_result(root))
    started.unlink()
    release.unlink()
    trainer = StandInTrainer(block=(started, release), block_timeout=0.2)
    assert _run(root, trainer)[0] == 1
    assert started.is_file()
    assert _files(_result(root)) == ["cfg.yml"]
    assert "did not appear" in _log(root).read_text(encoding="utf-8")
