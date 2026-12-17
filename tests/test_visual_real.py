"""V-T50 (visual_real): the real ffmpeg and COLMAP 4.0.4 (CPU) on synthetic clips
(docs/PHASE9_CONTRACT.md §9 (b), §5.10).

Marker ``visual_real``: these tests run in the CI visual-real job (``MINEGS_REQUIRE_VISUAL_REAL=1
pytest -m visual_real``). ``tests/conftest.py`` deselects them unless the marker expression names
``visual_real`` positively, and with ``MINEGS_REQUIRE_VISUAL_REAL=1`` fails collection when ffmpeg
or colmap is missing, the COLMAP banner is older than 4.0.4 or ``colmap help`` lists no
``global_mapper``. Nothing here is ever skipped: a tool that is not there fails the test.

One test per clip (``tests/visual_scene.py``: rendered and encoded into ``tmp_path`` at test
time, never committed), each in one WORKDIR, in two steps:

1. **CLI, real tools, no training.** ``python -m minegs.cli.main visual run --kind K [--camera
   theta] --sfm-cpu --stop-after sfm -- CLIP WD`` in a child process exits 0 and writes
   ``frameset/`` (``extraction.method "ffmpeg"``, ``real_execution`` true) and ``sfm/``
   (``real_sfm_execution`` true) and nothing under ``visual/``.
2. **Library, the trainer substituted.** ``visual_run`` on the same CLIP and WD with the same
   settings, only ``trainer_executor`` injected: the frame set and SfM stages are judged complete
   and skipped (every file under ``frameset/`` and ``sfm/`` keeps its bytes, size and mtime), and
   ``visual/<id>/visual.json`` is written, copying ``real_execution`` / ``real_sfm_execution``
   true and recording ``real_training_execution`` false.

The fixture values (``visual_scene.thresholds``: L, d_bar, tau, tau_rot, the path's singular
values) are computed from the scene definition before any tool runs, and the 360 path's design
self-check (s3 / s1 >= 0.05, s3 >= 4 tau) is asserted then too. After the run, §9 (b):

1. the frame set's extraction is ``ffmpeg`` and real; the SfM is real;
2. the backend is ``colmap_global`` (mapper ``global``, never incremental) and its banner parses
   to exactly (4, 0, 4); ``source.ffmpeg_version_probe`` is an ``ffmpeg version …`` line;
3. registered images >= L (a fixture expectation for this scene, not a quality threshold);
4. 3D points > 0;
5. the Sim(3) (Umeyama, det +1) of the COLMAP camera centres onto the render centres leaves a
   **max** residual <= tau (360: a panorama's centre is the mean of its registered crops');
6. 360: the up and forward directions of every registered crop, rotated by the Umeyama R, are
   within tau_rot of the directions the crop really looks in: the GPano directions (the scene's
   own mapping, never ``PanoConvention``) of the panorama pixels minegs sampled for the crop's
   principal point and its +1 pixel x and y neighbours. With the rank-3 path this is the mirror
   detector of §9 (b) 6;
7. no silent fallback: (2) plus the conftest hook.

Every check is computed before any is asserted, the numbers are printed as one JSON line
(``V-T50 numbers``) for docs/PHASE9_CONTRACT.md §12.5, and the failure lists every frozen check
that did not hold. ``rig_frames`` and ``crop_intrinsics_drift`` (360) and the pinhole orientation
are recorded values: printed, never judged.
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import minegs
import numpy as np
import pytest
from minegs.core.frames import quat_to_rotmat
from minegs.core.provenance import sha256_file
from minegs.eval.register.sim3 import umeyama
from minegs.ingest.common import colmap_io
from minegs.ingest.common.equirect import CropView, RingCropSpec
from minegs.ingest.common.geometry import dirs_to_equirect_uv
from minegs.ingest.video.build import FRAMES_DIRNAME
from minegs.ingest.video.models import FRAMESET_FILE, load_frameset
from minegs.ingest.video.sfm.models import SFM_FILE, load_sfm
from minegs.visual.records import VISUAL_FILE, check_visual
from minegs.visual.run import FRAMESET_DIR, SFM_DIR, SKIPPED, VISUAL_DIR, WRITTEN, visual_run
from PIL import Image

import visual_scene
from visual_fakes import StandInTrainer

pytestmark = pytest.mark.visual_real

#: The COLMAP this job pins (#10) and how its banner names a version (``sfm/base.py``).
PINNED_COLMAP = (4, 0, 4)
COLMAP_BANNER_RE = re.compile(r"COLMAP\s+v?(\d+)\.(\d+)(?:\.(\d+))?")
FFMPEG_VERSION_RE = re.compile(r"^ffmpeg version \S+")
FRAME_INDEX_RE = re.compile(r"^v_(\d{6})\.png$")
#: Seconds the CLI step may take (frames, 96 crops and a CPU SfM of them; minutes in practice).
CLI_TIMEOUT = 3600.0
#: Downscaled size of the index check, per kind (render and frame alike).
INDEX_CHECK_SIZE = {"video": (160, 120), "video360": (256, 128)}


def _child_env() -> dict[str, str]:
    """The CLI child imports the same minegs tree as this test run."""
    root = str(Path(minegs.__file__).resolve().parents[1])
    path = [root, *filter(None, [os.environ.get("PYTHONPATH")])]
    return {**os.environ, "PYTHONPATH": os.pathsep.join(path), "PYTHONDONTWRITEBYTECODE": "1"}


def _tree_state(root: Path) -> dict[str, tuple[int, int]]:
    """Every file under *root*: relative POSIX path -> (size, mtime_ns)."""
    return {
        p.relative_to(root).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def _stage_state(wd: Path) -> dict:
    """What the skipped stages must keep: the sha256 of ``frameset.json`` and ``sfm.json``, and
    the size and mtime of every file under ``frameset/`` and ``sfm/``."""
    return {
        "records": {
            name: sha256_file(wd / stage / name)
            for stage, name in ((FRAMESET_DIR, FRAMESET_FILE), (SFM_DIR, SFM_FILE))
        },
        "files": {d: _tree_state(wd / d) for d in (FRAMESET_DIR, SFM_DIR)},
    }


def _render_index(frame_name: str) -> int:
    """Render index of an extracted frame ``v_%06d.png``: frame *k* (from 1) is render *k* - 1."""
    m = FRAME_INDEX_RE.match(frame_name)
    if m is None:
        raise AssertionError(f"{frame_name!r} is not an extracted frame name v_NNNNNN.png")
    return int(m.group(1)) - 1


def _small(path: Path, size: tuple[int, int]) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(
            im.convert("RGB").resize(size, Image.Resampling.BILINEAR), dtype=np.float64
        )


def _index_check(frames: list[Path], renders: tuple[Path, ...], size: tuple[int, int]) -> dict:
    """Each extracted frame against every render (mean squared difference of small copies): the
    closest render must be the one its name says (the fixture's 2 fps premise)."""
    stack = np.stack([_small(p, size) for p in renders])
    mismatches, psnr = [], []
    for p in frames:
        mse = ((stack - _small(p, size)) ** 2).mean(axis=(1, 2, 3))
        j = int(np.argmin(mse))
        psnr.append(10 * math.log10(255.0**2 / max(float(mse[j]), 1e-12)))
        if j != _render_index(p.name):
            mismatches.append([p.name, j])
    return {
        "frames": len(frames),
        "renders": len(renders),
        "mismatches": mismatches,
        "min_psnr_db": min(psnr) if psnr else None,
    }


def _angle_deg(a: np.ndarray, b: np.ndarray) -> float:
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    return math.degrees(math.acos(float(np.clip(a @ b, -1.0, 1.0))))


def _banner_version(banner: str | None) -> tuple[int, ...] | None:
    m = COLMAP_BANNER_RE.search(banner or "")
    return None if m is None else tuple(int(g or 0) for g in m.groups())


def _crop_frames(rec_fs, fs_dir: Path, clip: visual_scene.Clip) -> dict[str, np.ndarray]:
    """Crop name -> the world frame (columns right, down, forward) the crop really looks along:
    the scene's GPano directions of the panorama pixels minegs sampled for the crop's principal
    point and its +1 pixel x and y neighbours (minegs's crop geometry and the convention the
    frame set records decide which pixels; the scene decides where they look)."""
    spec = RingCropSpec(**rec_fs.crop_spec)
    conv = rec_fs.pano_convention
    out = {}
    for crop in rec_fs.crops:
        with Image.open(fs_dir / FRAMES_DIRNAME / crop.parent_frame) as im:
            pw, ph = im.size
        view = CropView(crop.view, crop.yaw_deg, crop.pitch_deg, spec)
        rays_cam = np.array([[0.0, 0.0, 1.0], [1.0 / crop.fx, 0.0, 1.0], [0.0, 1.0 / crop.fy, 1.0]])
        uv = dirs_to_equirect_uv(rays_cam @ view.R_scanner_from_cam.T, pw, ph, conv)
        k = _render_index(crop.parent_frame)
        d = visual_scene.gpano_dirs(uv, float(clip.angles_deg[k]), pw, ph)
        z = d[0] / np.linalg.norm(d[0])
        x = d[1] - (d[1] @ z) * z
        x /= np.linalg.norm(x)
        y = d[2] - (d[2] @ z) * z
        y /= np.linalg.norm(y)
        out[crop.name] = np.stack([x, y, z], axis=1)
    return out


@pytest.mark.parametrize("kind", visual_scene.KINDS)
def test_vt50_real_ffmpeg_and_colmap_then_the_library_trains_in_the_same_workdir(kind, tmp_path):
    numbers: dict = {"kind": kind, "timings_s": {}}
    timings = numbers["timings_s"]

    # Frozen fixture values, from the scene definition alone: no tool has run yet.
    th = visual_scene.thresholds(kind)
    numbers["thresholds"] = th.as_dict()
    print(f"V-T50 {kind} thresholds (before any tool): {json.dumps(th.as_dict())}", flush=True)
    if kind == "video360":
        assert th.s3_over_s1 >= visual_scene.RANK_FLOOR, th
        assert th.svals[2] >= visual_scene.MIRROR_MARGIN * th.tau, th

    t0 = time.perf_counter()
    clip = visual_scene.write_clip(kind, tmp_path / "clip")
    timings["render_and_encode"] = time.perf_counter() - t0

    # Step 1: the command, with the real ffmpeg and COLMAP, up to the SfM.
    wd = tmp_path / "wd"
    camera = ["--camera", "theta"] if kind == "video360" else []
    argv = [sys.executable, "-m", "minegs.cli.main", "visual", "run", "--kind", kind, *camera]
    argv += ["--sfm-cpu", "--stop-after", "sfm", "--", str(clip.video), str(wd)]
    t0 = time.perf_counter()
    cli = subprocess.run(
        argv,
        env=_child_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=CLI_TIMEOUT,
        check=False,
    )
    timings["cli_frameset_and_sfm"] = time.perf_counter() - t0
    output = cli.stdout + cli.stderr
    print(f"V-T50 {kind} CLI exit {cli.returncode}:\n{output}", flush=True)
    assert cli.returncode == 0, output
    assert (wd / FRAMESET_DIR).is_dir() and (wd / SFM_DIR).is_dir(), output
    assert not (wd / VISUAL_DIR).exists(), output

    before = _stage_state(wd)

    # Step 2: the library, same WORKDIR and settings, only the trainer substituted.
    lines: list[str] = []
    t0 = time.perf_counter()
    result = visual_run(
        clip.video,
        wd,
        kind=kind,
        camera="theta" if kind == "video360" else None,
        profile="preview",
        sfm_cpu=True,
        trainer_executor=StandInTrainer(),
        echo=lines.append,
    )
    timings["library_train_stage"] = time.perf_counter() - t0
    print(f"V-T50 {kind} library run:\n" + "\n".join(lines), flush=True)
    assert result.stages == {"frameset": SKIPPED, "sfm": SKIPPED, "train": WRITTEN}, lines
    assert _stage_state(wd) == before, "the skipped frame set or SfM stage changed a file"
    rec = check_visual(result.visual_dir)
    raw = json.loads((result.visual_dir / VISUAL_FILE).read_text(encoding="utf-8"))

    rec_fs, fs_dir = load_frameset(wd / FRAMESET_DIR)
    rec_sfm, sfm_dir = load_sfm(wd / SFM_DIR)
    model = colmap_io.read_model(rec_sfm.model_path(sfm_dir))
    version = _banner_version(rec_sfm.backend_version)

    frames = sorted((fs_dir / FRAMES_DIRNAME).glob("v_*.png"))
    index = _index_check(frames, clip.renders, INDEX_CHECK_SIZE[kind])

    # Sim(3) of the COLMAP camera centres onto the render centres.
    images = sorted(model.images.values(), key=lambda im: im.name)
    if kind == "video":
        ks = [_render_index(im.name) for im in images]
        src = np.asarray([im.center for im in images])
    else:
        crop_by_name = {c.name: c for c in rec_fs.crops}
        by_pano: dict[int, list[np.ndarray]] = {}
        for im in images:
            by_pano.setdefault(_render_index(crop_by_name[im.name].parent_frame), []).append(
                im.center
            )
        ks = sorted(by_pano)
        src = np.asarray([np.mean(by_pano[k], axis=0) for k in ks])
    dst = clip.centres[ks]
    sim3 = umeyama(src, dst)
    residual = np.linalg.norm(sim3.apply(src) - dst, axis=1)

    # Orientation after alignment: up (-y) and forward (+z) of every registered camera.
    if kind == "video":
        expected = {
            im.name: visual_scene.look_R(float(clip.angles_deg[k]))
            for im, k in zip(images, ks, strict=True)
        }
    else:
        expected = _crop_frames(rec_fs, fs_dir, clip)
    fwd, up = [], []
    for im in images:
        r_world_from_cam = quat_to_rotmat(im.qvec).T
        want = expected[im.name]
        fwd.append(_angle_deg(sim3.R @ r_world_from_cam[:, 2], want[:, 2]))
        up.append(_angle_deg(sim3.R @ -r_world_from_cam[:, 1], -want[:, 1]))
    orientation = {
        "forward_max": max(fwd),
        "up_max": max(up),
        "max": max(max(fwd), max(up)),
        "forward_median": float(np.median(fwd)),
        "up_median": float(np.median(up)),
    }

    numbers.update(
        {
            "cli_exit": cli.returncode,
            "stages": result.stages,
            "index_check": index,
            "extraction": {
                "method": rec_fs.extraction.method,
                "real_execution": rec_fs.extraction.real_execution,
                "fps": rec_fs.extraction.fps,
                "frames_extracted": len(frames),
                "images_kept": len(rec_fs.images),
            },
            "ffmpeg_version_probe": rec.source.ffmpeg_version_probe,
            "sfm": {
                "backend": rec_sfm.backend,
                "backend_version": rec_sfm.backend_version,
                "version": version,
                "mapper": rec.sfm.mapper,
                "real_sfm_execution": rec_sfm.real_sfm_execution,
                "registered_images": rec_sfm.registered_images,
                "model_images": len(model.images),
                "points": rec_sfm.points,
                "options": rec_sfm.options,
                "cameras": [
                    [c.id, c.model, c.width, c.height, [float(v) for v in c.params]]
                    for c in sorted(model.cameras.values(), key=lambda c: c.id)
                ],
            },
            "sim3": {
                "n": len(residual),
                "scale": float(sim3.s),
                "det_R": float(np.linalg.det(sim3.R)),
                "residual_max": float(residual.max()),
                "residual_rms": float(math.sqrt(float((residual**2).mean()))),
                "residual_max_over_tau": float(residual.max() / th.tau),
            },
            "orientation_deg": orientation,
            "orientation_judged": kind == "video360",
            "record": {
                "visual_id": rec.visual_id,
                "real_execution": raw["source"]["extraction"]["real_execution"],
                "real_sfm_execution": raw["sfm"]["real_sfm_execution"],
                "real_training_execution": raw["execution"]["real_training_execution"],
                "runner": rec.execution.runner,
                "projection_evidence": rec.source.projection_evidence,
                "pano_convention": raw["source"]["pano_convention"],
                "rig_frames": raw["sfm"]["rig_frames"],
                "crop_intrinsics_drift": raw["trainer_input"]["crop_intrinsics_drift"],
                "data_factor": rec.trainer_input.data_factor,
                "trainer_images": rec.trainer_input.images,
                "gaussian_count": rec.model.gaussian_count,
            },
        }
    )
    print(f"V-T50 numbers: {json.dumps(numbers, default=str)}", flush=True)

    checks = {
        # §9 (b) 1
        "extraction is ffmpeg, real": rec_fs.extraction.method == "ffmpeg"
        and rec_fs.extraction.real_execution is True,
        "SfM real": rec_sfm.real_sfm_execution is True,
        "record copies real_execution true": raw["source"]["extraction"]["method"] == "ffmpeg"
        and raw["source"]["extraction"]["real_execution"] is True,
        "record copies real_sfm_execution true": raw["sfm"]["real_sfm_execution"] is True,
        "record has real_training_execution false": raw["execution"]["real_training_execution"]
        is False,
        # §9 (b) 2 and 7
        "backend colmap_global, mapper global": rec_sfm.backend == "colmap_global"
        and rec.sfm.backend == "colmap_global"
        and rec.sfm.mapper == "global",
        "banner is COLMAP 4.0.4": version == PINNED_COLMAP
        and rec.sfm.backend_version == rec_sfm.backend_version,
        "ffmpeg_version_probe is a version line": bool(
            FFMPEG_VERSION_RE.match(rec.source.ffmpeg_version_probe or "")
        ),
        # fixture premise: frame k is render k - 1
        "extracted frames are the renders in order": not index["mismatches"]
        and index["frames"] == index["renders"],
        # §9 (b) 3, 4
        "registered >= L": rec_sfm.registered_images >= th.L,
        "points > 0": rec_sfm.points > 0 and len(model.points3D) > 0,
        # §9 (b) 5
        "Sim(3) det +1": float(np.linalg.det(sim3.R)) > 0,
        "Sim(3) max residual <= tau": float(residual.max()) <= th.tau,
    }
    if kind == "video360":
        # §9 (b) 6, with the rank-3 path asserted before any tool ran
        checks["orientation max <= tau_rot"] = orientation["max"] <= th.tau_rot_deg
        checks["theta preset, unverified"] = (
            rec.source.camera_preset == "theta" and rec.source.preset_status == "unverified"
        )
        checks["rig_frames and crop_intrinsics_drift recorded"] = (
            raw["sfm"]["rig_frames"] is not None
            and raw["trainer_input"]["crop_intrinsics_drift"] is not None
        )
    failed = [name for name, ok in checks.items() if not ok]
    assert not failed, f"V-T50 {kind}: {failed}; numbers: {json.dumps(numbers, default=str)}"
