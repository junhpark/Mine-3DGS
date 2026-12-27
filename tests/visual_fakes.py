"""Phase 9 test support: what an upstream trainer writes, a tiny SfM model, a hand-built visual run.

Not a test module (never collected). Later Phase 9 work packages append helpers here; the ones
below keep their signatures.

* ``write_upstream_ply`` writes the PLY gsplat's ``splat2ply_bytes`` writes (v1.5.3,
  ``gsplat/exporter.py``), from that layout, not from any minegs writer: ``ply``, ``format
  binary_little_endian 1.0``, ``element vertex N``, then ``x y z``, ``f_dc_0..2``,
  ``f_rest_0..`` (45 for SH degree 3), ``opacity``, ``scale_0..2``, ``rot_0..3``, all ``float``,
  ``end_header``, and the payload. No comment line and no ``nx ny nz``.
* ``tiny_model`` is a ``ColmapModel`` with one ``SIMPLE_PINHOLE`` camera, three images whose
  camera up (−y) is world +z, and points spread along x.
* ``minimal_visual_tree`` hand-builds a valid ``<out_root>/<visual_id>/`` (no pipeline): the
  labelled model, the trainer input's ``.bin`` model, and a ``VisualRunRecord`` whose digests
  match the files.
"""

from __future__ import annotations

import struct
from pathlib import Path

import numpy as np
from minegs.core.frames import SE3
from minegs.core.provenance import ProvenanceRecord, SourceAsset, sha256_file
from minegs.ingest.common.colmap_io import Camera, ColmapModel, Image, Point3D, write_model_binary
from minegs.visual.model_ply import label_sfm_internal
from minegs.visual.records import (
    SPARSE_BIN_DIR,
    SPARSE_BIN_FILES,
    VISUAL_FILE,
    VisualRunRecord,
)
from minegs.viz.gaussians import load_gaussians

#: A fixed, well-formed visual id (``visual_<YYYYMMDD>_<hex6>``).
VISUAL_ID = "visual_20261216_0a1b2c"
FRAMESET_ID = "frameset_20261216_111111"
SFM_ID = "sfm_20261216_222222"
TXT_MODEL_SHA = "c" * 64

#: Upstream's property names for SH degree d (``splat2ply_bytes`` order).
F_REST = {0: 0, 1: 9, 2: 24, 3: 45}


def upstream_property_names(sh_degree: int = 3) -> list[str]:
    return [
        "x",
        "y",
        "z",
        "f_dc_0",
        "f_dc_1",
        "f_dc_2",
        *[f"f_rest_{i}" for i in range(F_REST[sh_degree])],
        "opacity",
        "scale_0",
        "scale_1",
        "scale_2",
        "rot_0",
        "rot_1",
        "rot_2",
        "rot_3",
    ]


def upstream_ply_bytes(
    xyz: np.ndarray, *, sh_degree: int = 3, drop: tuple[str, ...] = (), zero_quat: bool = False
) -> bytes:
    """The bytes of an upstream Gaussian PLY with means *xyz* (see the module docstring)."""
    xyz = np.asarray(xyz, dtype=np.float64).reshape(-1, 3)
    n = len(xyz)
    rng = np.random.default_rng(7)
    cols: dict[str, np.ndarray] = {"x": xyz[:, 0], "y": xyz[:, 1], "z": xyz[:, 2]}
    for i in range(3):
        cols[f"f_dc_{i}"] = rng.normal(0.0, 0.3, n)
    for i in range(F_REST[sh_degree]):
        cols[f"f_rest_{i}"] = rng.normal(0.0, 0.01, n)
    cols["opacity"] = np.full(n, 0.5)
    for i in range(3):
        cols[f"scale_{i}"] = np.full(n, np.log(0.02))
    quat = np.zeros((n, 4)) if zero_quat else np.tile([1.0, 0.0, 0.0, 0.0], (n, 1))
    for i in range(4):
        cols[f"rot_{i}"] = quat[:, i]
    names = [p for p in upstream_property_names(sh_degree) if p not in drop]
    head = [b"ply", b"format binary_little_endian 1.0", f"element vertex {n}".encode()]
    head += [f"property float {p}".encode() for p in names]
    head.append(b"end_header")
    payload = np.stack([cols[p] for p in names], axis=1).astype("<f4").tobytes()
    return b"\n".join(head) + b"\n" + payload


def write_upstream_ply(
    path: str | Path,
    xyz: np.ndarray,
    *,
    sh_degree: int = 3,
    drop: tuple[str, ...] = (),
    zero_quat: bool = False,
) -> Path:
    """Write an upstream (unlabelled) Gaussian PLY: ``drop`` removes named properties,
    ``zero_quat`` writes a zero rotation for every Gaussian."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(upstream_ply_bytes(xyz, sh_degree=sh_degree, drop=drop, zero_quat=zero_quat))
    return path


def tiny_model(n_points: int = 60) -> ColmapModel:
    """One ``SIMPLE_PINHOLE`` camera (64x48), three images looking along +x with camera −y = world
    +z, and *n_points* points spread along x ∈ [−6, 6] with small y/z jitter."""
    cam = Camera(1, "SIMPLE_PINHOLE", 64, 48, [50.0, 32.0, 24.0])
    # world_from_cam: camera x (right) = world −y, camera y (down) = world −z, camera z = world +x
    R = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])
    images = {
        i: Image.from_world_from_cam(i, SE3(R, np.array([x, 0.0, 0.0])), 1, f"v_{i:06d}.png")
        for i, x in ((1, -1.0), (2, 0.0), (3, 1.0))
    }
    rng = np.random.default_rng(3)
    xs = np.linspace(-6.0, 6.0, n_points)
    points = {
        j + 1: Point3D(
            j + 1,
            np.array([xs[j], rng.normal(0.0, 0.05), rng.normal(0.0, 0.05)]),
            rng.integers(0, 256, 3),
        )
        for j in range(n_points)
    }
    return ColmapModel({1: cam}, images, points)


def _png_bytes() -> bytes:
    """A real 1x1 PNG (an image file in the trainer input, never a PLY)."""
    import zlib

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(b"\x00\x80\x80\x80"))
        + chunk(b"IEND", b"")
    )


def visual_record_dict(visual_id: str, run_dir: Path, *, model_path: Path) -> dict:
    """A consistent ``VisualRunRecord`` (as JSON) for the files already in *run_dir*."""
    gs = load_gaussians(model_path)
    bins = {n: sha256_file(run_dir / SPARSE_BIN_DIR / n) for n in SPARSE_BIN_FILES}
    rec = VisualRunRecord(
        visual_id=visual_id,
        created_at="2026-12-16T00:00:00+00:00",
        source={
            "frameset_id": FRAMESET_ID,
            "kind": "video",
            "source_name": "clip.mp4",
            "source_sha256": "a" * 64,
            "images_sha256": "b" * 64,
            "source_type": "file",
            "source_tree_sha256": None,
            "extraction": {"method": "copy", "real_execution": False, "fps": 2.0},
            "ffmpeg_version_probe": None,
            "pano_convention": None,
            "camera_preset": None,
            "preset_status": None,
            "projection_evidence": None,
        },
        sfm={
            "sfm_id": SFM_ID,
            "backend": "colmap_global",
            "backend_version": None,
            "mapper": "global",
            "model_sha256": TXT_MODEL_SHA,
            "registered_images": 3,
            "points": 60,
            "real_sfm_execution": False,
            "options": {
                "camera_model": "SIMPLE_PINHOLE",
                "fix_intrinsics": False,
                "extra": {},
            },
            "rig_frames": None,
        },
        trainer_input={
            "images": 1,
            "link_mode": "copy",
            "data_factor": 4,
            "downscale": {
                "mode": "minegs_png",
                "rule": "PIL BICUBIC to (round(w / f), round(h / f)), RGB, PNG",
                "folder": "images_4",
                "factor": 4,
                "pillow": "11.0.0",
            },
            "sparse_source": "converted_from_txt",
            "sparse_txt_model_sha256": TXT_MODEL_SHA,
            "sparse_bin_sha256": bins,
            "cameras_as_read": [
                {
                    "camera_id": 1,
                    "model": "SIMPLE_PINHOLE",
                    "width": 64,
                    "height": 48,
                    "params": [50.0, 32.0, 24.0],
                }
            ],
            "crop_intrinsics_drift": None,
        },
        trainer={
            "upstream": "gsplat examples/simple_trainer.py",
            "gsplat_version": None,
            "upstream_trainer_sha256": None,
            "preset": "default",
            "profile": {
                "name": "preview",
                "max_steps": 7000,
                "data_factor": 4,
                "sources": ["gsplat:examples/simple_trainer.py:57"],
            },
            "argv": [
                "<python>",
                "<upstream_trainer>",
                "default",
                "--data_dir",
                "trainer_input",
                "--result_dir",
                "trainer",
                "--data_factor",
                "4",
                "--max_steps",
                "7000",
                "--disable_viewer",
                "--no-normalize_world_space",
                "--save_ply",
            ],
            "interpreter": {"route": "same_interpreter", "python_version": "3.11.0"},
            "env": {"CUDA_VISIBLE_DEVICES": "0"},
            "cfg_yml_sha256": "d" * 64,
            "config_matches_request": True,
            "normalize_world_space": False,
            "viewer_disabled": True,
            "masks_used_by_trainer": False,
        },
        execution={
            "real_training_execution": False,
            "runner": "substituted_stand_in_trainer",
            "gpu_model": None,
            "torch_cuda_available": False,
            "exit_code": 0,
            "started_at": "2026-12-16T00:00:01+00:00",
            "finished_at": "2026-12-16T00:00:02+00:00",
        },
        model={
            "path": f"model/{visual_id}.ply",
            "sha256": sha256_file(model_path),
            "size_bytes": model_path.stat().st_size,
            "gaussian_count": len(gs),
            "sh_degree": gs.sh_degree,
            "frame_comment": "SFM_INTERNAL",
        },
        display={
            "up_axis_rotation": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
            "method": "mean_camera_up_v1",
            "inputs": {"camera_count": 3, "mean_up": [0.0, 0.0, 1.0]},
            "applied_to_model_file": False,
        },
        provenance=ProvenanceRecord(
            git_commit="unknown",
            created_at="2026-12-16T00:00:00+00:00",
            parent_ids=[FRAMESET_ID, SFM_ID],
            source_assets=[
                SourceAsset(
                    path=f"{SPARSE_BIN_DIR}/{n}",
                    sha256=bins[n],
                    size_bytes=(run_dir / SPARSE_BIN_DIR / n).stat().st_size,
                )
                for n in SPARSE_BIN_FILES
            ],
            tool_versions={"python": "3.11.0"},
            host="test-host",
        ),
    )
    return rec.model_dump(mode="json")


def minimal_visual_tree(
    out_root: str | Path, *, model_xyz: np.ndarray | None = None, visual_id: str = VISUAL_ID
) -> Path:
    """A valid ``<out_root>/<visual_id>/``, built by hand (no pipeline): ``visual.json``, the
    labelled ``model/<visual_id>.ply``, ``trainer_input/`` (one image, the ``.bin`` model),
    ``trainer/cfg.yml`` and ``log/train.log``. The model's Gaussian means are *model_xyz*, or the
    points of ``tiny_model()``."""
    out_root = Path(out_root)
    d = out_root / visual_id
    model = tiny_model()
    write_model_binary(model, d / SPARSE_BIN_DIR)
    (d / "trainer_input" / "images").mkdir(parents=True)
    (d / "trainer_input" / "images" / "v_000001.png").write_bytes(_png_bytes())
    (d / "trainer").mkdir()
    (d / "trainer" / "cfg.yml").write_text("max_steps: 7000\n", encoding="utf-8")
    (d / "log").mkdir()
    (d / "log" / "train.log").write_text("step 6999\n", encoding="utf-8")
    raw = out_root / f".{visual_id}.upstream.ply"
    write_upstream_ply(raw, model.points_xyz() if model_xyz is None else model_xyz)
    model_path = d / "model" / f"{visual_id}.ply"
    label_sfm_internal(raw, model_path)
    raw.unlink()
    rec = VisualRunRecord.from_dict(visual_record_dict(visual_id, d, model_path=model_path))
    rec.save(d / VISUAL_FILE)
    return d


def resave_record(run_dir: Path, **changes) -> None:
    """Rewrite *run_dir*'s ``visual.json`` with ``model`` digests recomputed from the model file
    and *changes* (``block={...}`` merged one level deep) applied."""
    from minegs.core.config import load_structured

    data = load_structured(run_dir / VISUAL_FILE)
    model_path = run_dir / data["model"]["path"]
    data["model"]["sha256"] = sha256_file(model_path)
    data["model"]["size_bytes"] = model_path.stat().st_size
    for block, value in changes.items():
        if isinstance(value, dict):
            data[block].update(value)
        else:
            data[block] = value
    VisualRunRecord.from_dict(data).save(run_dir / VISUAL_FILE)


# ---------------------------------------------------------------- WP2a: frames, stand-in SfM, inputs
#
# ``textured_frames`` writes frames that Phase 3 selection keeps (blur score >= 60, dHash Hamming
# > 6 to the previous kept frame), ``StandInSfm`` is a substituted SfM executor for
# ``run_sfm(..., executor=...)`` and ``build_inputs`` makes a frame set and an SfM directory with
# the Phase 3 code itself (``build_frameset``, ``run_sfm``), so every record digest is the one
# Phase 3 computes. The model mutators plant what a real COLMAP run can leave beside the
# digest-covered TXT model.

import json  # noqa: E402
import posixpath  # noqa: E402
from collections.abc import Sequence  # noqa: E402
from typing import Any, NamedTuple  # noqa: E402

from minegs.core.errors import ContractError  # noqa: E402
from minegs.ingest.common.colmap_io import (  # noqa: E402
    CAMERA_MODELS,
    Frame,
    Rig,
    RigSensor,
    read_model,
    write_model,
)
from minegs.ingest.common.equirect import RingCropSpec  # noqa: E402
from minegs.ingest.common.geometry import PanoConvention  # noqa: E402
from minegs.ingest.video.build import build_frameset, copy_extractor, find_images  # noqa: E402
from minegs.ingest.video.sfm.base import SfMOptions, SfMRun  # noqa: E402
from minegs.ingest.video.sfm.run import run_sfm  # noqa: E402

#: A panorama convention declared as a stand-in 360 camera's own. ``build_frameset`` refuses a
#: video360 set without one, and refuses ``E57Embedded`` (the scanner's).
STAND_IN_CONVENTION = PanoConvention(
    az_sign=1, el_flip=False, az_offset_deg=0.0, source="Configured", vendor="stand_in_360"
)
#: Phase 3's CLI ring (8 yaws, FOV 90°, pitch 0) at a test-sized crop: f = cx = cy = 32.
STAND_IN_RING = RingCropSpec(n_yaw=8, fov_deg=90.0, width=64, height=64)

#: Parameter counts of COLMAP camera models that ``colmap_io.CAMERA_MODELS`` does not list.
_OTHER_MODEL_PARAMS = {
    "SIMPLE_RADIAL_FISHEYE": 4,
    "RADIAL_FISHEYE": 5,
    "FOV": 5,
    "THIN_PRISM_FISHEYE": 12,
    "RAD_TAN_THIN_PRISM_FISHEYE": 16,
}
#: world_from_cam of a camera looking along world +x with its up (−y) along world +z.
_R_LOOK_X = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])


def textured_frames(
    directory: str | Path,
    n: int,
    size: tuple[int, int],
    *,
    equirect: bool = False,
    seed: int = 0,
    suffix: str | Sequence[str] = ".png",
) -> list[Path]:
    """Write *n* frames ``v_000001<suffix>``, … of a random 4-pixel block texture, *size* =
    (width, height). ``suffix`` is one suffix or one per frame (``.png``, ``.jpg``, ``.jpeg`` in
    any case). Each frame is read back and must pass Phase 3 selection unchanged (blur score >= 60,
    dHash Hamming > 6 to the previous frame): a frame selection would drop is an error here, not a
    silently shorter set. ``equirect`` frames must be 2:1."""
    from minegs.ingest.video.dedup_blur import blur_score, dhash, hamming
    from PIL import Image as PILImage

    w, h = size
    if equirect and w != 2 * h:
        raise ValueError(f"an equirectangular frame is 2:1, not {w}x{h}")
    suffixes = [suffix] * n if isinstance(suffix, str) else list(suffix)
    if len(suffixes) != n:
        raise ValueError(f"{len(suffixes)} suffixes for {n} frames")
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    out: list[Path] = []
    last: int | None = None
    for i, sfx in enumerate(suffixes):
        cells = rng.integers(0, 256, size=(-(-h // 4), -(-w // 4), 3), dtype=np.uint8)
        img = cells.repeat(4, axis=0).repeat(4, axis=1)[:h, :w]
        path = d / f"v_{i + 1:06d}{sfx}"
        PILImage.fromarray(np.ascontiguousarray(img)).save(path, quality=95)
        with PILImage.open(path) as im:
            arr = np.asarray(im.convert("RGB"))
        score, code = blur_score(arr), dhash(arr)
        if score < 60.0 or (last is not None and hamming(code, last) <= 6):
            raise RuntimeError(f"{path} would not survive Phase 3 selection (blur {score:.1f})")
        last = code
        out.append(path)
    return out


def dummy_video(path: str | Path) -> Path:
    """A file that stands as a video SOURCE when the frames come from an injected extractor."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"stand-in video: its frames come from an injected copy extractor\n")
    return path


def _default_params(model: str, w: int, h: int) -> list[float]:
    """COLMAP-style initial parameters: f = 1.2 max(w, h), principal point at the centre."""
    f, cx, cy = 1.2 * max(w, h), w / 2.0, h / 2.0
    base = {
        "SIMPLE_PINHOLE": [f, cx, cy],
        "PINHOLE": [f, f, cx, cy],
        "SIMPLE_RADIAL": [f, cx, cy, 0.0],
        "RADIAL": [f, cx, cy, 0.0, 0.0],
    }
    if model in base:
        return base[model]
    count = CAMERA_MODELS.get(model) or _OTHER_MODEL_PARAMS.get(model)
    if count is None:
        raise ValueError(f"the stand-in SfM knows no camera model {model!r}")
    return [f, f, cx, cy] + [0.0] * (count - 4)


def colmap_rig_frames(
    rig_config: Sequence[dict], image_names: Sequence[str]
) -> tuple[dict[tuple[int | None, str], list[str]], list[int]]:
    """COLMAP 4's rig frame grouping (``ApplyRigConfig``), without COLMAP.

    The rule of ``colmap:src/colmap/scene/rig.cc`` (the same at tags 4.0.0 and 4.0.4), as
    ``tests/test_phase3_crop_rig.py::colmap_frames`` states it: each rig config keeps a frame map
    of its own (:339-345). An image belongs to every camera whose ``image_prefix`` starts its
    name, and its frame name is the text after the *last* occurrence of that prefix (:349-352;
    ``StringStartsWith`` is false for an empty prefix and ``StringGetAfter`` uses ``rfind``,
    ``colmap:src/colmap/util/string.cc:257-260`` and ``:237-247`` at 4.0.4). The images of one
    rig with equal frame names form one frame; an image no camera matched gets a frame of its
    own (rig.cc:423-442).

    Returns the frames in COLMAP's order: rig by rig, frame names sorted as its ``std::map``
    holds them, keyed ``(rig index, frame name)``; then ``(None, image name)`` for each image no
    camera matched. Members keep the order of *image_names*. Also returns, per camera, how many
    images it matched (COLMAP stops when one matched none, rig.cc:384-385).
    """
    frames: dict[tuple[int | None, str], list[str]] = {}
    hits: list[int] = []
    matched: set[str] = set()
    for r, rig in enumerate(rig_config):
        cams = rig["cameras"]
        rig_hits = [0] * len(cams)
        rig_frames: dict[str, list[str]] = {}
        for name in image_names:
            for k, cam in enumerate(cams):
                prefix = cam["image_prefix"]
                if prefix and name.startswith(prefix):
                    frame_name = name[name.rfind(prefix) + len(prefix) :]
                    rig_frames.setdefault(frame_name, []).append(name)
                    rig_hits[k] += 1
                    matched.add(name)
        frames.update({(r, key): rig_frames[key] for key in sorted(rig_frames)})
        hits.extend(rig_hits)
    for name in image_names:
        if name not in matched:
            frames[(None, name)] = [name]
    return frames, hits


def view_directory_rig_config(rig_config: Sequence[dict]) -> list[dict]:
    """*rig_config* with each ``image_prefix`` cut back to its view directory ``<view>/``: the
    prefix both rig builders wrote before P10-14 (``ingest/video/rig.py``)."""
    return [
        {
            **rig,
            "cameras": [
                {**cam, "image_prefix": posixpath.dirname(cam["image_prefix"]) + "/"}
                for cam in rig["cameras"]
            ],
        }
        for rig in rig_config
    ]


class _RigCamera(NamedTuple):
    """One camera of the rig config ``run_sfm`` hands the backend (``opts.rig_config``)."""

    key: tuple[int, int]  # (rig index, camera index)
    prefix: str
    params: list[float]
    cam_from_ref: SE3


#: ``StandInSfm(frames=...)``: which ``image_prefix`` COLMAP's grouping rule is applied with.
STAND_IN_FRAME_MODES = (None, "rig_config", "view_directory")


class StandInSfm:
    """A substituted SfM executor ``(images_dir, work_dir, opts) -> SfMRun`` for ``run_sfm``.

    It writes the TXT model a successful reconstruction would leave in ``work_dir/sparse/0``,
    consistent with the images (sizes read with PIL), and runs no command (``commands=[]``).
    It reads the rig config ``opts.rig_config`` the way COLMAP 4's ``ApplyRigConfig`` does: a
    rig camera holds the images its ``image_prefix`` starts (``colmap_rig_frames``).

    * cameras: one per image folder (COLMAP's ``single_camera_per_folder``). A folder whose
      images one rig camera holds (360 crops) gets ``PINHOLE`` with that camera's parameters,
      i.e. the crop records' K, times ``crop_k_scale`` (fx, fy) for a drift; any other folder gets
      ``camera_model`` (default ``opts.camera_model``) with COLMAP-style initial parameters. A rig
      camera holding images of two folders (COLMAP: "Inconsistent cameras", rig.cc:354-360), or
      a folder with images of two rig cameras, or of one and of none, raises ``ValueError``.
    * poses: cameras look along world +x with their up (−y) along world +z, centres spread along
      x, one centre per capture. A rig camera's image is captured at its COLMAP frame name: for
      a 360 crop ``<view>/<view>_<stem>.png`` under the prefix ``<view>/<view>_`` that is its
      panorama's ``<stem>.png``, so a panorama's crops share one centre and are turned by the rig
      config's ``cam_from_rig`` (the reference view looks along +x). Any other image is a capture
      of its own.
    * points: ``points`` points spaced evenly along x over ``extent`` with small y/z jitter
      (about 100 per 2-unit bin at the default), each observed by two images (synthetic 2-D
      points inside the image), so tracks and 2-D points are not empty.
    * ``unregistered``: image names (relative to ``images_dir``) left out of the model.
    * ``frames``: also write ``rigs.txt``/``frames.txt`` as COLMAP 4.0 does, the frames grouped by
      COLMAP's rule (``colmap_rig_frames``) over the registered images: a rig per rig config (its
      reference camera, then the others with their ``cam_from_rig``) and a frame per frame name;
      a one-camera rig per camera and a frame per image for the images no rig camera holds.
      ``"rig_config"`` applies the rule with the prefixes of the rig config ``run_sfm`` wrote:
      since P10-14 a 360 frame set gives one frame per panorama holding its crops, as real COLMAP
      4.0.4 did on a synthetic 360 clip (Phase 10 §12.5). ``"view_directory"`` applies it with
      each prefix cut back to ``<view>/`` (``view_directory_rig_config``), the prefix before
      P10-14: a crop's remainder keeps its view, so every crop is a frame of its own and the rig
      constraint never engages (§2.1 A4). Cameras, poses and points are the same either way.
      Video and image_set get one frame per image. None writes neither file (a substituted SfM).
    * ``fail``: raise ``ContractError`` before writing anything.

    ``calls`` records ``(images_dir, work_dir, opts)`` per call.
    """

    def __init__(
        self,
        *,
        points: int = 600,
        extent: tuple[float, float] = (-6.0, 6.0),
        camera_model: str | None = None,
        fail: bool = False,
        crop_k_scale: tuple[float, float] = (1.0, 1.0),
        unregistered: Sequence[str] = (),
        frames: str | None = None,
        seed: int = 0,
    ) -> None:
        if frames not in STAND_IN_FRAME_MODES:
            raise ValueError(f"frames {frames!r}")
        self.points = points
        self.extent = extent
        self.camera_model = camera_model
        self.fail = fail
        self.crop_k_scale = crop_k_scale
        self.unregistered = set(unregistered)
        self.frames = frames
        self.seed = seed
        self.calls: list[tuple[Path, Path, Any]] = []

    @staticmethod
    def _rig_config(opts: Any) -> list[dict]:
        if getattr(opts, "rig_config", None) is None:
            return []
        return json.loads(Path(opts.rig_config).read_text(encoding="utf-8"))

    @staticmethod
    def _rig_cameras(rig_config: list[dict]) -> list[_RigCamera]:
        out: list[_RigCamera] = []
        for r, rig in enumerate(rig_config):
            for k, entry in enumerate(rig["cameras"]):
                rot = entry.get("cam_from_rig_rotation", [1.0, 0.0, 0.0, 0.0])
                out.append(
                    _RigCamera(
                        key=(r, k),
                        prefix=entry["image_prefix"],
                        params=[float(v) for v in entry["camera_params"]],
                        cam_from_ref=SE3.from_quat_t(
                            rot, entry.get("cam_from_rig_translation", [0.0] * 3)
                        ),
                    )
                )
        return out

    @staticmethod
    def _holder(name: str, rig_cams: list[_RigCamera]) -> _RigCamera | None:
        """The rig camera whose ``image_prefix`` starts *name* (COLMAP's ``StringStartsWith``:
        never an empty prefix); an image two rig cameras hold is outside the stand-in."""
        held = [c for c in rig_cams if c.prefix and name.startswith(c.prefix)]
        if len(held) > 1:
            raise ValueError(f"stand-in SfM: {name} starts {len(held)} rig cameras' image_prefix")
        return held[0] if held else None

    def __call__(self, images_dir: Path, work_dir: Path, opts: Any) -> SfMRun:
        from PIL import Image as PILImage

        images_dir, work_dir = Path(images_dir), Path(work_dir)
        self.calls.append((images_dir, work_dir, opts))
        if self.fail:
            raise ContractError("stand-in SfM: asked to fail; nothing was reconstructed")
        rig_config = self._rig_config(opts)
        rig_cams = self._rig_cameras(rig_config)
        rels = [
            p.relative_to(images_dir).as_posix()
            for p in find_images(images_dir)
            if p.relative_to(images_dir).as_posix() not in self.unregistered
        ]
        holder = {r: self._holder(r, rig_cams) for r in rels}
        for rc in rig_cams:
            held_in = sorted({posixpath.dirname(r) for r in rels if holder[r] is rc})
            if len(held_in) > 1:
                raise ValueError(
                    f"stand-in SfM: rig camera {rc.prefix!r} holds images of folders {held_in}, "
                    "which have cameras of their own (COLMAP: Inconsistent cameras)"
                )
        folders = sorted({posixpath.dirname(r) for r in rels})
        cameras: dict[int, Camera] = {}
        camera_of: dict[str, int] = {}
        for cid, folder in enumerate(folders, start=1):
            members = [r for r in rels if posixpath.dirname(r) == folder]
            sizes = set()
            for r in members:
                with PILImage.open(images_dir / r) as im:
                    sizes.add(im.size)
            if len(sizes) != 1:
                raise ValueError(f"stand-in SfM: folder {folder!r} holds sizes {sorted(sizes)}")
            ((w, h),) = sizes
            held_by = {None if holder[r] is None else holder[r].key for r in members}
            if len(held_by) != 1:
                raise ValueError(f"stand-in SfM: folder {folder!r} holds images of {held_by}")
            rc = holder[members[0]]
            if rc is not None:
                fx, fy, cx, cy = rc.params
                sx, sy = self.crop_k_scale
                cameras[cid] = Camera(cid, "PINHOLE", w, h, [fx * sx, fy * sy, cx, cy])
            else:
                model = self.camera_model or opts.camera_model
                cameras[cid] = Camera(cid, model, w, h, _default_params(model, w, h))
            camera_of[folder] = cid

        # Poses: one centre per capture. A rig camera's image is captured at its COLMAP frame
        # name (colmap_rig_frames' rule), so a panorama's crops share its centre.
        def capture(rel: str) -> str:
            rc = holder[rel]
            return rel if rc is None else rel[rel.rfind(rc.prefix) + len(rc.prefix) :]

        captures = sorted({capture(r) for r in rels})
        xs = np.linspace(-4.5, 4.5, len(captures)) if len(captures) > 1 else np.zeros(len(captures))
        centre = {c: np.array([x, 0.0, 0.0]) for c, x in zip(captures, xs, strict=True)}
        images: dict[int, Image] = {}
        rig_from_world: dict[int, SE3] = {}
        for iid, rel in enumerate(rels, start=1):
            folder = posixpath.dirname(rel)
            ref_from_world = SE3(_R_LOOK_X, centre[capture(rel)]).inverse()
            rc = holder[rel]
            cfw = ref_from_world if rc is None else rc.cam_from_ref @ ref_from_world
            images[iid] = Image(iid, cfw.quat(), cfw.t, camera_of[folder], rel)
            rig_from_world[iid] = ref_from_world

        # Points along x, each seen by two images (one when there is only one).
        rng = np.random.default_rng(self.seed)
        ids = sorted(images)
        obs: dict[int, list[tuple[float, float, int]]] = {i: [] for i in ids}
        points: dict[int, Point3D] = {}
        xs_pts = np.linspace(self.extent[0], self.extent[1], self.points)
        for j in range(self.points):
            pid = j + 1
            seen = sorted({ids[j % len(ids)], ids[(j + 1) % len(ids)]}) if ids else []
            track_img, track_idx = [], []
            for iid in seen:
                cam = cameras[images[iid].camera_id]
                obs[iid].append(((j * 7.3) % cam.width, (j * 3.1) % cam.height, pid))
                track_img.append(iid)
                track_idx.append(len(obs[iid]) - 1)
            points[pid] = Point3D(
                pid,
                np.array([xs_pts[j], rng.normal(0.0, 0.05), rng.normal(0.0, 0.05)]),
                rng.integers(0, 256, 3).astype(np.uint8),
                float(rng.uniform(0.1, 1.0)),
                np.array(track_img, dtype=np.int64),
                np.array(track_idx, dtype=np.int64),
            )
        for iid, rows in obs.items():
            if rows:
                arr = np.array(rows, dtype=np.float64)
                images[iid].xys = arr[:, :2]
                images[iid].point3D_ids = arr[:, 2].astype(np.int64)
        model = ColmapModel(cameras, images, points)
        if self.frames is not None:
            config = rig_config
            if self.frames == "view_directory":
                config = view_directory_rig_config(rig_config)
            self._add_frames(model, config, rig_from_world)
        write_model(model, work_dir / "sparse" / "0")
        return SfMRun(sparse_root=work_dir / "sparse", commands=[], log=None)

    @staticmethod
    def _add_frames(
        model: ColmapModel, rig_config: list[dict], rig_from_world: dict[int, SE3]
    ) -> None:
        """``rigs.txt``/``frames.txt`` content as ``ApplyRigConfig`` builds it (rig.cc:330-442):
        a rig per rig config, its reference camera first, each sensor the camera of the images its
        prefix starts; a frame per frame name of ``colmap_rig_frames`` in its order; for the images
        no rig camera holds, a one-camera rig per camera and a frame per image. A frame's pose is
        its capture's ``rig_from_world``."""
        order = sorted(model.images)
        names = [model.images[i].name for i in order]
        iid_of = {model.images[i].name: i for i in order}
        groups, _hits = colmap_rig_frames(rig_config, names)
        model.rigs, model.frames = {}, {}
        rig_id_of: dict[int, int] = {}
        for r, rig in enumerate(rig_config):
            sensors: list[RigSensor] = []
            for entry in rig["cameras"]:
                prefix = entry["image_prefix"]
                cids = {
                    model.images[iid_of[n]].camera_id
                    for n in names
                    if prefix and n.startswith(prefix)
                }
                if len(cids) != 1 or cids & {s.camera_id for s in sensors}:
                    raise ValueError(
                        f"stand-in SfM: rig camera {prefix!r} holds images of cameras "
                        f"{sorted(cids)}; COLMAP binds one camera per rig camera (rig.cc:354-391)"
                    )
                (cid,) = cids
                if entry.get("ref_sensor", False):
                    sensors.insert(0, RigSensor(cid, None))
                else:
                    cam_from_rig = SE3.from_quat_t(
                        entry["cam_from_rig_rotation"], entry["cam_from_rig_translation"]
                    )
                    sensors.append(RigSensor(cid, cam_from_rig))
            rig_id_of[r] = len(model.rigs) + 1
            model.rigs[rig_id_of[r]] = Rig(rig_id_of[r], sensors)
        trivial: dict[int, int] = {}  # camera id -> its one-camera rig
        for (r, _frame_name), members in groups.items():
            iids = [iid_of[n] for n in members]
            first = model.images[iids[0]]
            if r is None:
                rid = trivial.get(first.camera_id)
                if rid is None:
                    rid = trivial[first.camera_id] = len(model.rigs) + 1
                    model.rigs[rid] = Rig(rid, [RigSensor(first.camera_id, None)])
            else:
                rid = rig_id_of[r]
            fid = len(model.frames) + 1
            model.frames[fid] = Frame(
                fid,
                rid,
                rig_from_world[iids[0]],
                [(model.images[i].camera_id, i) for i in iids],
            )


def visual_sfm_options(kind: str) -> SfMOptions:
    """The visual SfM options of §5.4: video360 fixes the intrinsics and skips retriangulation;
    video and image_set estimate one focal (``SIMPLE_PINHOLE``)."""
    if kind == "video360":
        return SfMOptions(fix_intrinsics=True, extra={"GlobalMapper.skip_retriangulation": "1"})
    return SfMOptions(camera_model="SIMPLE_PINHOLE")


def build_inputs(
    root: str | Path,
    kind: str,
    *,
    n: int = 3,
    size: tuple[int, int] = (64, 48),
    pano: tuple[int, int] = (256, 128),
    source: str = "file",
    suffix: str | Sequence[str] = ".png",
    sfm: StandInSfm | None = None,
    sfm_options: SfMOptions | None = None,
    ring: RingCropSpec | None = None,
    pano_convention: PanoConvention | None = None,
    seed: int = 0,
) -> tuple[Path, Path]:
    """A frame set ``<root>/frameset`` and an SfM directory ``<root>/sfm`` made by Phase 3's own
    ``build_frameset`` and ``run_sfm``: *n* textured frames (or 2:1 panoramas of size *pano* for
    video360, cut into ``ring``) from ``<root>/source``, given as a video file (``source="file"``:
    ``<root>/clip.mp4`` with the copy extractor, fps 2.0) or a folder (``source="folder"``:
    ``image_dir``). SfM is ``sfm`` (default ``StandInSfm()``) with ``visual_sfm_options(kind)``."""
    root = Path(root)
    src = root / "source"
    frame_size = pano if kind == "video360" else size
    textured_frames(src, n, frame_size, equirect=kind == "video360", seed=seed, suffix=suffix)
    extra: dict[str, Any] = {}
    if kind == "video360":
        extra["ring"] = ring or STAND_IN_RING
        extra["pano_convention"] = pano_convention or STAND_IN_CONVENTION
    fs_dir, sfm_dir = root / "frameset", root / "sfm"
    if source == "file":
        if kind == "image_set":
            raise ValueError("an image_set SOURCE is a folder")
        video = dummy_video(root / "clip.mp4")
        # A --kind video file's substituted frames are spaced at 2.0 (synthetic_fps, Phase 10
        # P10-33 ③); a video360 file is extracted at fps 2.0.
        rate = {"synthetic_fps": 2.0} if kind == "video" else {"fps": 2.0}
        build_frameset(
            fs_dir, kind=kind, video=video, extractor=copy_extractor(src), **rate, **extra
        )
    elif source == "folder":
        build_frameset(fs_dir, kind=kind, image_dir=src, **extra)
    else:
        raise ValueError(f"source {source!r}")
    run_sfm(
        fs_dir,
        sfm_dir,
        options=sfm_options or visual_sfm_options(kind),
        executor=sfm if sfm is not None else StandInSfm(),
    )
    return fs_dir, sfm_dir


def plant_bin_component(sfm_dir: str | Path, name: str = "1") -> Path:
    """A second, binary-only reconstruction ``sparse/<name>/`` (``cameras.bin``, ``images.bin``,
    ``points3D.bin``) beside the digest-covered one, as a real COLMAP leaves one: its
    ``model_converter`` converts only ``sparse/0`` to text (§13.3 O-11). Outside every digest."""
    sfm_dir = Path(sfm_dir)
    model = read_model(sfm_dir / "sparse" / "0")
    return write_model_binary(
        ColmapModel(model.cameras, model.images, model.points3D), sfm_dir / "sparse" / name
    )


def plant_cameras_bin(sfm_dir: str | Path, params: Sequence[float]) -> Path:
    """COLMAP's own ``.bin`` model in ``sparse/0`` beside the TXT model, with every camera's
    parameters replaced by *params*: bytes the record digest does not cover (§5.3 4)."""
    sparse = Path(sfm_dir) / "sparse" / "0"
    model = read_model(sparse)
    for cam in model.cameras.values():
        cam.params = [float(v) for v in params]
    return write_model_binary(ColmapModel(model.cameras, model.images, model.points3D), sparse)


# ---------------------------------------------------------------- WP2b: the trainer stand-in
#
# gsplat v1.5.3's ``examples/simple_trainer.py`` (sha256 ``79319e1c…62c05``) emulated in this
# process, behind the visual gate's trainer seam ``(argv, env, log_path) -> int`` (§5.3 8). It is
# written from the pinned sources (``gsplat`` tag v1.5.3 and gsplat's COLMAP reader
# ``rmbrualla/pycolmap@cc7ea4b``); no test reads those files. Line numbers below are theirs.
#
# * argv: tyro's ``overridable_config_cli`` over the presets ``default`` and ``mcmc``
#   (simple_trainer.py:1203-1222) and the ``Config`` fields (:43-180): unknown options, a value
#   after a flag, a missing value or a choice outside a ``Literal`` exit 2, as tyro does; then
#   ``cfg.adjust_steps(cfg.steps_scaler)`` (:1223, :187-207).
# * ``Runner.__init__`` (:313-345): ``result_dir`` with ``ckpts/ stats/ renders/ ply/ tb/``,
#   then the Parser (``upstream_parser_check``), then ``init_type "sfm"``: the Gaussians start
#   at the SfM points (:254-256).
# * ``train()`` (:552-554, :755-815): ``cfg.yml`` = ``yaml.dump(vars(cfg))`` first (strategy
#   ``!!python/object:gsplat.strategy…``, tuples ``!!python/tuple``); then
#   ``stats/train_step{step:04d}_rank0.json`` and ``ckpts/ckpt_{step}_rank0.pt`` at
#   ``save_steps - 1`` and ``max_steps - 1``; with ``save_ply``, ``ply/point_cloud_{step}.ply``
#   at ``ply_steps - 1`` and ``max_steps - 1``, laid out as ``splat2ply_bytes`` writes it
#   (``write_upstream_ply``: no comment line, so ``read_ply`` reads ``UNKNOWN``).
# * An uncaught exception ends a Python process with exit code 1 and a traceback on stderr: the
#   stand-in returns 1 and writes the exception line to the log.
#
# Not emulated, because the stand-in trains nothing: optimisation and densification (the
# Gaussians stay at the SfM points, so a stand-in model's means are exactly the xyz of
# ``<data_dir>/sparse/0/points3D.bin``, D45), eval renders, trajectory videos, tensorboard
# events, undistortion maps, the in-memory world normalisation (``normalize_world_space`` true
# is only what ``cfg.yml`` says), multi-GPU ranks, and the viewer: without ``--disable_viewer``
# upstream sleeps 1e6 s after training (:1185-1188); the stand-in logs that line and returns.

import array  # noqa: E402
import errno  # noqa: E402
import os  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from dataclasses import dataclass  # noqa: E402

#: ``simple_trainer.Config`` (v1.5.3, :43-180): every field but ``strategy``, with its default,
#: in definition order.
UPSTREAM_CONFIG: dict[str, Any] = {
    "disable_viewer": False,
    "ckpt": None,
    "compression": None,
    "render_traj_path": "interp",
    "data_dir": "data/360_v2/garden",
    "data_factor": 4,
    "result_dir": "results/garden",
    "test_every": 8,
    "patch_size": None,
    "global_scale": 1.0,
    "normalize_world_space": True,
    "camera_model": "pinhole",
    "port": 8080,
    "batch_size": 1,
    "steps_scaler": 1.0,
    "max_steps": 30_000,
    "eval_steps": [7_000, 30_000],
    "save_steps": [7_000, 30_000],
    "save_ply": False,
    "ply_steps": [7_000, 30_000],
    "disable_video": False,
    "init_type": "sfm",
    "init_num_pts": 100_000,
    "init_extent": 3.0,
    "sh_degree": 3,
    "sh_degree_interval": 1000,
    "init_opa": 0.1,
    "init_scale": 1.0,
    "ssim_lambda": 0.2,
    "near_plane": 0.01,
    "far_plane": 1e10,
    "packed": False,
    "sparse_grad": False,
    "visible_adam": False,
    "antialiased": False,
    "random_bkgd": False,
    "means_lr": 1.6e-4,
    "scales_lr": 5e-3,
    "opacities_lr": 5e-2,
    "quats_lr": 1e-3,
    "sh0_lr": 2.5e-3,
    "shN_lr": 2.5e-3 / 20,
    "opacity_reg": 0.0,
    "scale_reg": 0.0,
    "pose_opt": False,
    "pose_opt_lr": 1e-5,
    "pose_opt_reg": 1e-6,
    "pose_noise": 0.0,
    "app_opt": False,
    "app_embed_dim": 16,
    "app_opt_lr": 1e-3,
    "app_opt_reg": 1e-6,
    "use_bilateral_grid": False,
    "bilateral_grid_shape": (16, 16, 8),
    "depth_loss": False,
    "depth_lambda": 1e-2,
    "tb_every": 100,
    "tb_save_image": False,
    "lpips_net": "alex",
    "with_ut": False,
    "with_eval3d": False,
    "use_fused_bilagrid": False,
}
#: The two densification strategies (``gsplat/strategy/default.py:79-94``, ``mcmc.py``): the
#: module the ``cfg.yml`` tag names, and the fields with their defaults.
UPSTREAM_STRATEGIES: dict[str, tuple[str, dict[str, Any]]] = {
    "DefaultStrategy": (
        "gsplat.strategy.default",
        {
            "prune_opa": 0.005,
            "grow_grad2d": 0.0002,
            "grow_scale3d": 0.01,
            "grow_scale2d": 0.05,
            "prune_scale3d": 0.1,
            "prune_scale2d": 0.15,
            "refine_scale2d_stop_iter": 0,
            "refine_start_iter": 500,
            "refine_stop_iter": 15_000,
            "reset_every": 3000,
            "refine_every": 100,
            "pause_refine_after_reset": 0,
            "absgrad": False,
            "revised_opacity": False,
            "verbose": False,
            "key_for_gradient": "means2d",
        },
    ),
    "MCMCStrategy": (
        "gsplat.strategy.mcmc",
        {
            "cap_max": 1_000_000,
            "noise_lr": 5e5,
            "refine_start_iter": 500,
            "refine_stop_iter": 25_000,
            "refine_every": 100,
            "min_opacity": 0.005,
            "verbose": False,
        },
    ),
}
#: The presets tyro offers as subcommands (:1206-1221): Config overrides and the strategy, which
#: both presets build with ``verbose=True``.
UPSTREAM_PRESETS: dict[str, tuple[dict[str, Any], str]] = {
    "default": ({}, "DefaultStrategy"),
    "mcmc": (
        {"init_opa": 0.5, "init_scale": 0.1, "opacity_reg": 0.01, "scale_reg": 0.01},
        "MCMCStrategy",
    ),
}
#: Fields whose default is None, with what tyro parses a given value as.
_UPSTREAM_OPTIONAL = {"ckpt": "strs", "compression": "str", "patch_size": "int"}
#: ``Literal`` choices (Config and DefaultStrategy).
_UPSTREAM_CHOICES = {
    "camera_model": ("pinhole", "ortho", "fisheye"),
    "lpips_net": ("vgg", "alex"),
    "compression": ("png",),
    "key_for_gradient": ("means2d", "gradient_2dgs"),
}


class UpstreamUsageError(Exception):
    """An argv tyro would not parse (upstream then exits 2 before doing anything)."""


class StandInMisuseError(Exception):
    """A stand-in knob that cannot apply to this run: a test-author error, never a trainer
    failure, so the stand-in raises it instead of returning an exit code."""


@dataclass
class UpstreamConfig:
    """What upstream's ``cfg`` holds after parsing: the preset, every Config field but
    ``strategy`` (``values``), and the strategy's class name and fields."""

    preset: str
    values: dict[str, Any]
    strategy_class: str
    strategy: dict[str, Any]


def _upstream_kind(key: str, default: Any) -> str:
    if key in _UPSTREAM_OPTIONAL:
        return "optional"
    if isinstance(default, bool):
        return "bool"
    if isinstance(default, list):
        return "ints"
    if isinstance(default, tuple):
        return "tuple"
    if isinstance(default, int):
        return "int"
    if isinstance(default, float):
        return "float"
    return "str"


def _upstream_value(key: str, kind: str, vals: list[str], flag: str) -> Any:
    try:
        if kind == "ints":
            if not vals:
                raise ValueError("expects at least one value")
            return [int(v) for v in vals]
        if kind == "tuple":
            if len(vals) != 3:
                raise ValueError(f"expects 3 values, got {len(vals)}")
            return tuple(int(v) for v in vals)
        if kind == "optional":
            if vals == ["None"]:
                return None
            inner = _UPSTREAM_OPTIONAL[key]
            if inner == "strs":
                if not vals:
                    raise ValueError("expects at least one value")
                return list(vals)
            return _upstream_value(key, inner, vals, flag)
        if len(vals) != 1:
            raise ValueError(f"expects 1 value, got {len(vals)}")
        value: Any = {"int": int, "float": float, "str": str}[kind](vals[0])
    except ValueError as e:
        raise UpstreamUsageError(f"{flag}: {e}") from None
    choices = _UPSTREAM_CHOICES.get(key)
    if choices is not None and value not in choices:
        raise UpstreamUsageError(f"{flag}: {value!r} is not one of {choices}")
    return value


def upstream_config(args: Sequence[str]) -> UpstreamConfig:
    """Parse upstream's arguments (argv after the script path) the way tyro does for the pinned
    trainer, then apply ``adjust_steps(steps_scaler)``. ``UpstreamUsageError`` where tyro exits 2.
    The last occurrence of an option wins."""
    args = [str(a) for a in args]
    if not args or args[0] not in UPSTREAM_PRESETS:
        got = args[0] if args else "nothing"
        raise UpstreamUsageError(
            f"expected a subcommand ({' | '.join(UPSTREAM_PRESETS)}), got {got!r}"
        )
    overrides, strategy_class = UPSTREAM_PRESETS[args[0]]
    defaults = {**UPSTREAM_CONFIG, **overrides}
    sdefaults = {**UPSTREAM_STRATEGIES[strategy_class][1], "verbose": True}
    values = {k: list(v) if isinstance(v, list) else v for k, v in defaults.items()}
    strategy = dict(sdefaults)
    i = 1
    while i < len(args):
        flag = args[i]
        if not flag.startswith("--"):
            raise UpstreamUsageError(f"unrecognized argument {flag!r}")
        j = i + 1
        while j < len(args) and not args[j].startswith("--"):
            j += 1
        vals = args[i + 1 : j]
        name = flag[2:]
        target, tdefaults = values, defaults
        if name.startswith("strategy."):
            name = name[len("strategy.") :]
            target, tdefaults = strategy, sdefaults
        negated = False
        for prefix in ("no-", "no_"):
            rest = name[len(prefix) :].replace("-", "_")
            if name.startswith(prefix) and isinstance(tdefaults.get(rest), bool):
                negated, name = True, rest
                break
        key = name.replace("-", "_")
        if key not in tdefaults:
            raise UpstreamUsageError(f"unrecognized option {flag}")
        kind = _upstream_kind(key, tdefaults[key])
        if kind == "bool":
            if vals:
                raise UpstreamUsageError(f"{flag} is a flag and takes no value, got {vals}")
            target[key] = not negated
        else:
            target[key] = _upstream_value(key, kind, vals, flag)
        i = j
    _upstream_adjust_steps(values, strategy_class, strategy)
    return UpstreamConfig(args[0], values, strategy_class, strategy)


def _upstream_adjust_steps(values: dict[str, Any], strategy_class: str, strategy: dict) -> None:
    """``Config.adjust_steps(steps_scaler)`` (:187-207), applied unconditionally by ``main``."""
    f = float(values["steps_scaler"])
    for key in ("eval_steps", "save_steps", "ply_steps"):
        values[key] = [int(i * f) for i in values[key]]
    values["max_steps"] = int(values["max_steps"] * f)
    values["sh_degree_interval"] = int(values["sh_degree_interval"] * f)
    keys = ["refine_start_iter", "refine_stop_iter", "refine_every"]
    if strategy_class == "DefaultStrategy":
        keys.append("reset_every")
    for key in keys:
        strategy[key] = int(strategy[key] * f)


#: A ``cfg_override`` value that leaves its key out of ``cfg.yml``.
CFG_DELETE = object()


def upstream_cfg_yaml(cfg: UpstreamConfig, override: dict[str, Any] | None = None) -> str:
    """``yaml.dump(vars(cfg))`` as upstream writes ``cfg.yml``: the default Dumper, so the
    strategy is ``!!python/object:<module>.<class>`` and a tuple ``!!python/tuple``.

    ``override`` changes the dump only (a trainer that did not run the requested configuration):
    ``"strategy"`` renames the strategy class, ``"strategy.<field>"`` sets a strategy field, any
    other key a Config field; the value ``CFG_DELETE`` leaves the key out.
    """
    import yaml

    values = dict(cfg.values)
    strategy_class, strategy = cfg.strategy_class, dict(cfg.strategy)
    for key, value in (override or {}).items():
        if key == "strategy":
            strategy_class = str(value)
        elif key.startswith("strategy."):
            target, name = strategy, key[len("strategy.") :]
            if value is CFG_DELETE:
                target.pop(name, None)
            else:
                target[name] = value
        elif value is CFG_DELETE:
            values.pop(key, None)
        else:
            values[key] = value
    module = UPSTREAM_STRATEGIES.get(strategy_class, ("gsplat.strategy.other", {}))[0]
    cls = type(strategy_class, (), {"__module__": module})
    st = cls.__new__(cls)
    st.__dict__.update(strategy)
    data = dict(values)
    data["strategy"] = st
    return yaml.dump(data)


# ---- gsplat's COLMAP reader (rmbrualla/pycolmap@cc7ea4b), read as the pinned trainer reads it

#: Camera model ids the pinned reader knows (``camera.py:31-73``), with their parameter counts.
#: Any other id or name is ``Exception("Camera type not supported")``.
FORK_CAMERA_MODELS: dict[int, tuple[str, int]] = {
    0: ("SIMPLE_PINHOLE", 3),
    1: ("PINHOLE", 4),
    2: ("SIMPLE_RADIAL", 4),
    3: ("RADIAL", 5),
    4: ("OPENCV", 8),
    5: ("OPENCV_FISHEYE", 8),
}


class _ForkCamera:
    """``pycolmap.Camera.__init__`` of the pinned reader (``camera.py:89-131``), with Python 3
    semantics: from ``cameras.txt`` the parameters arrive as a ``map``, which unpacks but cannot
    be sliced, so OPENCV and OPENCV_FISHEYE read from text fail with ``TypeError`` as there."""

    def __init__(self, type_: Any, width: int, height: int, params: Any) -> None:
        self.width, self.height = width, height
        if type_ == 0 or type_ == "SIMPLE_PINHOLE":
            self.fx, self.cx, self.cy = params
            self.fy, self.camera_type = self.fx, 0
        elif type_ == 1 or type_ == "PINHOLE":
            self.fx, self.fy, self.cx, self.cy = params
            self.camera_type = 1
        elif type_ == 2 or type_ == "SIMPLE_RADIAL":
            self.fx, self.cx, self.cy, self.k1 = params
            self.fy, self.camera_type = self.fx, 2
        elif type_ == 3 or type_ == "RADIAL":
            self.fx, self.cx, self.cy, self.k1, self.k2 = params
            self.fy, self.camera_type = self.fx, 3
        elif type_ == 4 or type_ == "OPENCV":
            self.fx, self.fy, self.cx, self.cy = params[:4]
            self.k1, self.k2, self.p1, self.p2 = params[4:]
            self.camera_type = 4
        elif type_ == 5 or type_ == "OPENCV_FISHEYE":
            self.fx, self.fy, self.cx, self.cy = params[:4]
            self.k1, self.k2, self.k3, self.k4 = params[4:]
            self.camera_type = 5
        else:
            raise Exception("Camera type not supported")


def _fork_text_rows(path: str) -> list[list[str]]:
    """The reader's text loop (``iter(lambda: f.readline().strip(), '')``): it stops at the first
    blank line, not only at the end of the file, and skips ``#`` lines."""
    with open(path, encoding="utf-8") as f:
        lines = list(iter(lambda: f.readline().strip(), ""))
    return [line.split() for line in lines if not line.startswith("#")]


def _fork_cameras(folder: str) -> tuple[dict[int, _ForkCamera], str]:
    path = folder + "cameras.bin"
    if os.path.exists(path):
        cameras: dict[int, _ForkCamera] = {}
        with open(path, "rb") as f:
            # The reader unpacks native 'L' and 'IiLL': 8-byte 'L' on Linux, where the trainer
            # runs (#2 (d)); native Windows fails there (§2.4 A10). The explicit forms below are
            # the Linux sizes, so the stand-in reads the same bytes on any host.
            (n,) = struct.unpack("<Q", f.read(8))
            for _ in range(n):
                cid, ctype, w, h = struct.unpack("<IiQQ", f.read(24))
                if ctype not in FORK_CAMERA_MODELS:
                    raise Exception("Camera type not supported")
                k = FORK_CAMERA_MODELS[ctype][1]
                params = struct.unpack("<" + "d" * k, f.read(8 * k))
                cameras[cid] = _ForkCamera(ctype, w, h, params)
        return cameras, "cameras.bin"
    path = folder + "cameras.txt"
    if os.path.exists(path):
        cameras = {}
        for data in _fork_text_rows(path):
            cameras[int(data[0])] = _ForkCamera(
                data[1], int(data[2]), int(data[3]), map(float, data[4:])
            )
        return cameras, "cameras.txt"
    raise OSError("no cameras file found")


def _fork_cstring(f, path: str) -> str:
    out = bytearray()
    while True:
        c = f.read(1)
        if c == b"\x00":
            return out.decode()
        if not c:
            # The reader's ``iter(lambda: f.read(1), b'\x00')`` would spin forever here.
            raise EOFError(f"{path}: an image name runs past the end of the file")
        out += c


def _fork_images(folder: str) -> tuple[dict[int, tuple[str, int]], str]:
    """``{image_id: (name, camera_id)}`` in file order. Poses are not kept: the stand-in trains
    nothing, so it never needs ``Image.R()``."""
    path = folder + "images.bin"
    if os.path.exists(path):
        images: dict[int, tuple[str, int]] = {}
        head = struct.Struct("<I4d3dI")
        with open(path, "rb") as f:
            (n,) = struct.unpack("<Q", f.read(8))
            for _ in range(n):
                data = head.unpack(f.read(head.size))
                name = _fork_cstring(f, path)
                (n2d,) = struct.unpack("<Q", f.read(8))
                xyid = array.array("d")
                xyid.fromfile(f, 3 * n2d)
                images[data[0]] = (name, data[8])
        return images, "images.bin"
    path = folder + "images.txt"
    if os.path.exists(path):
        for _data in _fork_text_rows(path):
            # scene_manager.py:166-169 builds ``Quaternion(np.array(map(float, ...)))``. Under
            # Python 3 that array is 0-d, and the reader's Quaternion refuses it: gsplat's pinned
            # reader cannot read an images.txt that names an image (run against the pinned fork
            # on Python 3.11, 2026-12-16). A real COLMAP sparse/0 also holds images.bin, which
            # is read first.
            raise Exception("Input quaternion should be a 3- or 4-vector")
        return {}, "images.txt"
    raise OSError("no images file found")


@dataclass
class _ForkPoints:
    ids: list[int]
    xyz: np.ndarray
    rgb: np.ndarray
    tracks: dict[int, np.ndarray]


def _fork_points(folder: str) -> tuple[_ForkPoints, str]:
    path = folder + "points3D.bin"
    if os.path.exists(path):
        head = struct.Struct("<Q3d3BdQ")
        with open(path, "rb") as f:
            (n,) = struct.unpack("<Q", f.read(8))
            ids: list[int] = []
            xyz = np.empty((n, 3))
            rgb = np.empty((n, 3), dtype=np.uint8)
            tracks: dict[int, np.ndarray] = {}
            for i in range(n):
                data = head.unpack(f.read(head.size))
                ids.append(data[0])
                xyz[i] = data[1:4]
                rgb[i] = data[4:7]
                length = data[8]
                pairs = struct.unpack(f"<{2 * length}I", f.read(8 * length))
                tracks[data[0]] = np.array(pairs, dtype=np.uint32).reshape(length, 2)
        return _ForkPoints(ids, xyz, rgb, tracks), "points3D.bin"
    path = folder + "points3D.txt"
    if os.path.exists(path):
        for _data in _fork_text_rows(path):
            # scene_manager.py:274-276: ``np.array(map(np.uint32, data[8:])).reshape(-1, 2)``
            # fails under Python 3 the same way (one 0-d object element).
            raise ValueError("cannot reshape array of size 1 into shape (2)")
        return _ForkPoints([], np.zeros((0, 3)), np.zeros((0, 3), np.uint8), {}), "points3D.txt"
    raise OSError("no points3D file found")


def _upstream_rel_paths(path_dir: str) -> list[str]:
    """``_get_rel_paths`` (examples/datasets/colmap.py:22-28): every file, recursively."""
    return [
        os.path.relpath(os.path.join(dp, f), path_dir)
        for dp, _dn, fn in os.walk(path_dir)
        for f in fn
    ]


def _upstream_resize_image_folder(image_dir: str, resized_dir: str, factor: int) -> str:
    """``_resize_image_folder`` (colmap.py:31-53): every file of ``image_dir`` (an image or not)
    to ``<resized_dir>/<rel without suffix>.png``, PIL bicubic to ``round(w / f)``, existing
    files kept. Only ``resized_dir`` itself is created, not the subfolders of a nested name."""
    from PIL import Image as PILImage

    os.makedirs(resized_dir, exist_ok=True)
    for image_file in _upstream_rel_paths(image_dir):
        image_path = os.path.join(image_dir, image_file)
        resized_path = os.path.join(resized_dir, os.path.splitext(image_file)[0] + ".png")
        if os.path.isfile(resized_path):
            continue
        image = _upstream_imread(image_path)[..., :3]
        size = (round(image.shape[1] / factor), round(image.shape[0] / factor))
        parent = os.path.dirname(resized_path)
        if not os.path.isdir(parent):
            # imageio.v2.imwrite refuses a missing directory and does not create it.
            raise FileNotFoundError(errno.ENOENT, "The directory does not exist", parent)
        PILImage.fromarray(np.ascontiguousarray(image)).resize(size, PILImage.BICUBIC).save(
            resized_path
        )
    return resized_dir


def _upstream_imread(path: str) -> np.ndarray:
    """``imageio.v2.imread`` as far as the Parser relies on it: the pixel array, a missing file
    ``FileNotFoundError``, a file no plugin reads (``Thumbs.db``, ``desktop.ini``) imageio's
    ``ValueError`` (its message as imageio 2.38 words it)."""
    from PIL import Image as PILImage
    from PIL import UnidentifiedImageError

    try:
        with PILImage.open(path) as im:
            return np.asarray(im)
    except UnidentifiedImageError:
        raise ValueError(f"Could not find a backend to open `{path}`` with iomode `ri`.") from None


@dataclass
class UpstreamParse:
    """What the pinned ``Parser`` ends up holding (the parts the stand-in uses or a test reads).

    ``read_from`` names the file each part of the model came from; ``image_paths[i]`` is the file
    the Parser pairs with ``image_names[i]``; ``points`` is float32 in ``points3D`` file order, as
    ``init_type "sfm"`` takes it; ``resized_dir`` is ``images_<f>_png`` when the Parser wrote it.
    """

    data_dir: str
    colmap_dir: str
    read_from: dict[str, str]
    image_names: list[str]
    image_paths: list[str]
    camera_ids: list[int]
    Ks: dict[int, np.ndarray]
    imsize: dict[int, tuple[int, int]]
    points: np.ndarray
    points_rgb: np.ndarray
    point_indices: dict[str, np.ndarray]
    resized_dir: str | None = None


def upstream_parser_check(data_dir: str | Path, data_factor: int) -> UpstreamParse:
    """The pinned ``Parser.__init__`` (examples/datasets/colmap.py:58-273, ``normalize=False``)
    up to the first image read, raising what it raises, in its order:

    1. ``data_dir/sparse/0/`` else ``data_dir/sparse`` (``AssertionError`` if neither exists);
    2. the model, each of cameras, images, points3D from its ``.bin`` if present, else its
       ``.txt`` (``OSError`` if neither); a camera model id or name outside 0–5 is
       ``Exception("Camera type not supported")``; the text readers fail as described above;
    3. ``ValueError("No images found in COLMAP.")`` for a model without images;
    4. ``images_<f>`` (f > 1) then ``images`` must exist: ``ValueError(f"Image folder {d} does
       not exist.")``;
    5. the first (sorted) file of ``images_<f>`` ending ``.jpg`` (any case): the Parser writes
       ``images_<f>_png/`` from ``images/`` and pairs with that instead;
    6. the sorted relative paths of ``images/`` and of the image folder are paired with ``zip``,
       silently: extra or missing files shift the pairs, and a name left without a partner is a
       ``KeyError``;
    7. tracks naming an unknown image id are a ``KeyError``;
    8. the first paired image is read (a file that is no image fails there) and its actual size
       rescales every K (colmap.py:262-273).

    ``Ks`` and ``imsize`` are the values at that point. For camera models 2–5 the Parser then
    replaces both with OpenCV's undistorted ones (colmap.py:275-342), which the stand-in does not
    compute: it trains nothing, and its outputs do not depend on them.
    """
    data_dir = str(data_dir)
    factor = data_factor
    colmap_dir = os.path.join(data_dir, "sparse/0/")
    if not os.path.exists(colmap_dir):
        colmap_dir = os.path.join(data_dir, "sparse")
    if not os.path.exists(colmap_dir):
        raise AssertionError(f"COLMAP directory {colmap_dir} does not exist.")
    folder = colmap_dir if colmap_dir.endswith("/") else colmap_dir + "/"
    cameras, cam_src = _fork_cameras(folder)
    images, img_src = _fork_images(folder)
    pts, pts_src = _fork_points(folder)

    Ks: dict[int, np.ndarray] = {}
    imsize: dict[int, tuple[int, int]] = {}
    camera_ids: list[int] = []
    for image_id in images:
        camera_id = images[image_id][1]
        camera_ids.append(camera_id)
        cam = cameras[camera_id]
        K = np.array([[cam.fx, 0, cam.cx], [0, cam.fy, cam.cy], [0, 0, 1]], dtype=np.float64)
        K[:2, :] /= factor
        Ks[camera_id] = K
        imsize[camera_id] = (cam.width // factor, cam.height // factor)
    if len(images) == 0:
        raise ValueError("No images found in COLMAP.")
    names = [images[k][0] for k in images]
    inds = np.argsort(names)
    image_names = [names[i] for i in inds]
    camera_ids = [camera_ids[i] for i in inds]

    extconf = {"spiral_radius_scale": 1.0, "no_factor_suffix": False}
    extconf_file = os.path.join(data_dir, "ext_metadata.json")
    if os.path.exists(extconf_file):
        with open(extconf_file, encoding="utf-8") as f:
            extconf.update(json.load(f))
    suffix = f"_{factor}" if factor > 1 and not extconf["no_factor_suffix"] else ""
    colmap_image_dir = os.path.join(data_dir, "images")
    image_dir = os.path.join(data_dir, "images" + suffix)
    for d in [image_dir, colmap_image_dir]:
        if not os.path.exists(d):
            raise ValueError(f"Image folder {d} does not exist.")
    colmap_files = sorted(_upstream_rel_paths(colmap_image_dir))
    image_files = sorted(_upstream_rel_paths(image_dir))
    resized_dir = None
    if factor > 1 and os.path.splitext(image_files[0])[1].lower() == ".jpg":
        image_dir = resized_dir = _upstream_resize_image_folder(
            colmap_image_dir, image_dir + "_png", factor
        )
        image_files = sorted(_upstream_rel_paths(image_dir))
    colmap_to_image = dict(zip(colmap_files, image_files, strict=False))
    image_paths = [os.path.join(image_dir, colmap_to_image[f]) for f in image_names]

    name_to_image_id = {images[k][0]: k for k in images}
    image_id_to_name = {v: k for k, v in name_to_image_id.items()}
    index_of = {pid: i for i, pid in enumerate(pts.ids)}
    point_indices: dict[str, list[int]] = {}
    for pid, data in pts.tracks.items():
        for image_id, _ in data:
            point_indices.setdefault(image_id_to_name[int(image_id)], []).append(index_of[pid])

    actual_height, actual_width = _upstream_imread(image_paths[0])[..., :3].shape[:2]
    colmap_width, colmap_height = imsize[camera_ids[0]]
    s_height, s_width = actual_height / colmap_height, actual_width / colmap_width
    for camera_id, K in Ks.items():
        K[0, :] *= s_width
        K[1, :] *= s_height
        width, height = imsize[camera_id]
        imsize[camera_id] = (int(width * s_width), int(height * s_height))
    return UpstreamParse(
        data_dir=data_dir,
        colmap_dir=colmap_dir,
        read_from={"cameras": cam_src, "images": img_src, "points3D": pts_src},
        image_names=image_names,
        image_paths=image_paths,
        camera_ids=camera_ids,
        Ks=Ks,
        imsize=imsize,
        points=pts.xyz.astype(np.float32),
        points_rgb=pts.rgb.astype(np.uint8),
        point_indices={k: np.array(v, dtype=np.int32) for k, v in point_indices.items()},
        resized_dir=resized_dir,
    )


# ---- the trainer

#: How long ``block`` waits for its release file before the stand-in exits 1.
BLOCK_TIMEOUT = 120.0
#: ``ply_defect`` values: an upstream-laid-out PLY without ``rot_0..3``, or with zero rotations.
PLY_DEFECTS = (None, "no_rot", "zero_quat")
_CKPT_BYTES = b"stand-in checkpoint: not a torch file\n"


def _argv_value(argv: Sequence[str], flag: str) -> str | None:
    value = None
    for i, token in enumerate(argv[:-1]):
        if token == flag:
            value = argv[i + 1]
    return value


def _file_listing(root: str | None) -> list[str] | None:
    """Every file under ``root`` as a sorted relative POSIX path (None when it is no directory)."""
    if root is None or not os.path.isdir(root):
        return None
    return sorted(
        Path(os.path.relpath(os.path.join(dp, f), root)).as_posix()
        for dp, _dn, fn in os.walk(root)
        for f in fn
    )


class StandInTrainer:
    """A substituted trainer for the visual gate: ``(argv, env, log_path) -> int``.

    ``argv`` is the gate's command (``[python, script, preset, --data_dir …, …]``); the stand-in
    parses ``argv[2:]`` as upstream does, runs ``upstream_parser_check`` on ``--data_dir``, and
    writes into ``--result_dir`` what upstream writes (see the section comment), with the
    Gaussian means exactly the SfM points. It appends log lines to ``log_path`` (opened ``ab``,
    like the gate's own trainer log; its directory must exist). Exit codes: 0 done; 2 an argv
    tyro would refuse; 1 an exception upstream would die of (the Parser's included).

    Knobs: ``exit_code`` (≠ 0: exit with it right after writing ``cfg.yml``, as a trainer that
    crashed during training); ``cfg_override`` (``upstream_cfg_yaml``'s override: a ``cfg.yml``
    other than the one requested); ``write_ply`` (False: no PLY at all); ``ply_defect``
    (``"no_rot"`` or ``"zero_quat"``); ``drop_png`` (a record image name whose
    ``images_<f>_png/<stem>.png`` is deleted after training, ``.jpg`` mode only);
    ``extra_files`` (``{path relative to result_dir: bytes}``, written last); ``block``
    (``(started_marker, release_file)``, both outside the visual tree: after ``cfg.yml`` write the
    marker, then wait until the release file exists, at most ``block_timeout`` seconds, else
    exit 1).

    Records per call: ``calls`` ``(argv, env, data_dir_listing)`` with the listing taken before
    the Parser runs (None when ``--data_dir`` is no directory), ``parses`` (``UpstreamParse``),
    ``errors`` (the exception behind an exit 1) and ``exit_codes``.
    """

    def __init__(
        self,
        name: str = "stand_in_trainer",
        exit_code: int = 0,
        cfg_override: dict[str, Any] | None = None,
        write_ply: bool = True,
        ply_defect: str | None = None,
        drop_png: str | None = None,
        extra_files: dict[str, bytes] | None = None,
        block: tuple[str | Path, str | Path] | None = None,
        block_timeout: float = BLOCK_TIMEOUT,
    ) -> None:
        if ply_defect not in PLY_DEFECTS:
            raise ValueError(f"ply_defect {ply_defect!r} (one of {PLY_DEFECTS})")
        for rel in extra_files or {}:
            parts = Path(rel).parts
            if Path(rel).is_absolute() or ".." in parts or not parts:
                raise ValueError(f"extra_files path {rel!r} is not a path inside result_dir")
        self.name = name
        self.exit_code = exit_code
        self.cfg_override = dict(cfg_override or {})
        self.write_ply = write_ply
        self.ply_defect = ply_defect
        self.drop_png = drop_png
        self.extra_files = dict(extra_files or {})
        self.block = block
        self.block_timeout = block_timeout
        self.calls: list[tuple[list[str], dict[str, str], list[str] | None]] = []
        self.parses: list[UpstreamParse] = []
        self.errors: list[BaseException] = []
        self.exit_codes: list[int] = []

    def __call__(self, argv: Sequence[str], env: dict[str, str], log_path: str | Path) -> int:
        argv = [str(a) for a in argv]
        env = {str(k): str(v) for k, v in dict(env).items()}
        self.calls.append((argv, env, _file_listing(_argv_value(argv, "--data_dir"))))
        with open(log_path, "ab") as log:

            def say(line: str) -> None:
                log.write(f"{line}\n".encode())
                log.flush()

            say(
                f"[{self.name}] in-process stand-in for gsplat v1.5.3 "
                "examples/simple_trainer.py; it trains nothing"
            )
            try:
                cfg = upstream_config(argv[2:])
            except UpstreamUsageError as e:
                say(f"[{self.name}] tyro refuses the arguments (exit 2): {e}")
                return self._exit(2)
            try:
                code = self._run(cfg, say)
            except StandInMisuseError:
                raise
            except Exception as e:  # what an uncaught exception does to the trainer process
                self.errors.append(e)
                say("Traceback (most recent call last):")
                say(f"  [{self.name}] (in-process stand-in; no Python frames of upstream)")
                say("".join(traceback.format_exception_only(type(e), e)).rstrip())
                code = 1
        return self._exit(code)

    def _exit(self, code: int) -> int:
        self.exit_codes.append(code)
        return code

    def _run(self, cfg: UpstreamConfig, say) -> int:
        v = cfg.values
        result = Path(v["result_dir"])
        for sub in ("ckpts", "stats", "renders", "ply", "tb"):
            (result / sub).mkdir(parents=True, exist_ok=True)
        parse = upstream_parser_check(v["data_dir"], v["data_factor"])
        self.parses.append(parse)
        say(
            f"[Parser] {len(parse.image_names)} images, taken by "
            f"{len(set(parse.camera_ids))} cameras."
        )
        if v["init_type"] == "random":
            raise NotImplementedError("the stand-in trainer emulates init_type sfm only")
        if v["init_type"] != "sfm":
            raise ValueError("Please specify a correct init_type: sfm or random")
        means = parse.points
        if len(means) < 4:
            # :254-259 sizes each Gaussian from knn(points, 4); sklearn's NearestNeighbors
            # cannot return 4 neighbours of fewer than 4 points (inferred, §2.1 A13).
            raise ValueError(
                f"[{self.name}] knn(points, 4) cannot run on {len(means)} SfM points "
                "(init_type sfm)"
            )
        sh_degree = 0 if v["app_opt"] else int(v["sh_degree"])
        if sh_degree not in F_REST:
            raise ValueError(f"[{self.name}] sh_degree {sh_degree} is not emulated")
        say(f"Model initialized. Number of GS: {len(means)}")

        (result / "cfg.yml").write_text(upstream_cfg_yaml(cfg, self.cfg_override), encoding="utf-8")
        if self.block is not None:
            started, release = Path(self.block[0]), Path(self.block[1])
            started.write_text(f"{os.getpid()}\n", encoding="utf-8")
            deadline = time.monotonic() + self.block_timeout
            while not release.exists():
                if time.monotonic() > deadline:
                    say(f"[{self.name}] {release} did not appear in {self.block_timeout} s")
                    return 1
                time.sleep(0.02)
        if self.exit_code:
            say(f"[{self.name}] exiting with code {self.exit_code} during training")
            return self.exit_code

        tic = time.monotonic()
        max_steps = int(v["max_steps"])
        save_at = {s - 1 for s in v["save_steps"]} | {max_steps - 1}
        ply_at = {s - 1 for s in v["ply_steps"]} | {max_steps - 1}
        for step in sorted(s for s in save_at | ply_at if 0 <= s < max_steps):
            if step in save_at:
                stats = {"mem": 0.0, "ellipse_time": time.monotonic() - tic, "num_GS": len(means)}
                say(f"Step:  {step} {stats}")
                (result / "stats" / f"train_step{step:04d}_rank0.json").write_text(
                    json.dumps(stats), encoding="utf-8"
                )
                (result / "ckpts" / f"ckpt_{step}_rank0.pt").write_bytes(_CKPT_BYTES)
            if step in ply_at and v["save_ply"] and self.write_ply:
                write_upstream_ply(
                    result / "ply" / f"point_cloud_{step}.ply",
                    means,
                    sh_degree=sh_degree,
                    drop=("rot_0", "rot_1", "rot_2", "rot_3")
                    if self.ply_defect == "no_rot"
                    else (),
                    zero_quat=self.ply_defect == "zero_quat",
                )
        if self.drop_png is not None:
            if parse.resized_dir is None:
                raise StandInMisuseError(
                    "drop_png: the Parser wrote no images_<f>_png/ in this run"
                )
            png = Path(parse.resized_dir) / (posixpath.splitext(self.drop_png)[0] + ".png")
            if not png.is_file():
                raise StandInMisuseError(f"drop_png: {png} was not written")
            png.unlink()
        for rel, data in self.extra_files.items():
            path = result / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        if not v["disable_viewer"]:
            say("Viewer running... Ctrl+C to exit.")
            say(f"[{self.name}] (upstream now sleeps 1e6 s; the stand-in returns instead)")
        return 0


def plant_colmap_bin(sfm_dir: str | Path) -> Path:
    """COLMAP's own binary model in ``sparse/0`` beside the TXT one, holding the same model, as a
    real COLMAP run leaves it (``model_converter`` adds the TXT files, nothing deletes the
    ``.bin``; §5.3 4). Outside every digest."""
    sparse = Path(sfm_dir) / "sparse" / "0"
    model = read_model(sparse)
    return write_model_binary(ColmapModel(model.cameras, model.images, model.points3D), sparse)


# ---------------------------------------------------------------- WP4a: a whole ``visual run``


def build_visual_run(
    root: str | Path,
    kind: str = "image_set",
    *,
    n: int = 3,
    size: tuple[int, int] = (64, 48),
    pano: tuple[int, int] = (256, 128),
    sfm: StandInSfm | None = None,
    trainer: StandInTrainer | None = None,
    seed: int = 0,
    **run_kw: Any,
) -> tuple[Path, Path, VisualRunRecord]:
    """A complete ``visual run`` made by the library ``visual_run`` into ``<root>/workdir``:
    *n* textured frames (2:1 panoramas of size *pano* for video360) in ``<root>/source``, given
    as a folder (image_set) or as the stand-in video ``<root>/clip.mp4`` with the copy extractor
    (video, video360 with ``camera="theta"``); SfM ``sfm`` (default ``StandInSfm()``), trainer
    ``trainer`` (default ``StandInTrainer()``), profile ``preview`` unless ``run_kw`` names one.
    Returns (workdir, visual_dir, record)."""
    from minegs.visual.run import visual_run

    root = Path(root)
    src = root / "source"
    frame_size = pano if kind == "video360" else size
    textured_frames(src, n, frame_size, equirect=kind == "video360", seed=seed)
    kw: dict[str, Any] = {"profile": "preview", "echo": lambda _line: None, **run_kw}
    if kind == "video360":
        kw.setdefault("camera", "theta")
    if kind == "image_set":
        source: Path = src
    else:
        source = dummy_video(root / "clip.mp4")
        kw.setdefault("extractor", copy_extractor(src))
    result = visual_run(
        source,
        root / "workdir",
        kind=kind,
        sfm_executor=sfm if sfm is not None else StandInSfm(),
        trainer_executor=trainer if trainer is not None else StandInTrainer(),
        **kw,
    )
    if result.visual_dir is None or result.record is None:
        raise RuntimeError(f"visual_run stopped at {list(result.stages)}; no visual run")
    return result.workdir, result.visual_dir, result.record


# ---------------------------------------------------------------- WP4b: fake ffmpeg and COLMAP
#
# The core job has neither ffmpeg nor COLMAP (``.github/workflows/ci.yml``), and a developer host
# may have either. The tool-boundary tests therefore run Phase 3's own ``extract_frames`` and
# COLMAP backend against stand-ins on a PATH that holds nothing else (``isolated_path``), so the
# result never depends on what the host has installed. A stand-in is a ``/bin/sh`` launcher that
# runs this interpreter, isolated (``-I``), on a stdlib-only script; it names the interpreter by
# its absolute path, so the PATH needs no Python on it.

import shlex  # noqa: E402
import sys  # noqa: E402

#: ``ffmpeg -version``'s first line from the stand-in (V-T28: "정해 둔 첫 줄").
FAKE_FFMPEG_VERSION = "ffmpeg version 0.0-minegs-fake Copyright (c) the minegs test stand-in"
#: The first line ffmpeg prints for ``-h``: what ``core.provenance._cli_version`` records (§5.9).
FFMPEG_HELP_BANNER = "Hyper fast Audio and Video encoder"
#: COLMAP's ``-h`` first lines (the version is read from the banner, ``sfm/base.py``).
COLMAP_404_BANNER = "COLMAP 4.0.4 -- Structure-from-Motion and Multi-View Stereo"
COLMAP_391_BANNER = "COLMAP 3.9.1 -- Structure-from-Motion and Multi-View Stereo"
#: The subcommands every stand-in COLMAP knows; ``global_mapper`` is added on request.
FAKE_COLMAP_COMMANDS = (
    "feature_extractor",
    "sequential_matcher",
    "exhaustive_matcher",
    "vocab_tree_matcher",
    "rig_configurator",
    "mapper",
    "bundle_adjuster",
    "model_converter",
)

_FAKE_TOOL_HEAD = """\
import json
import os
import sys

ARGS = sys.argv[1:]
CALLS = {calls!r}
PROBE = {probe!r}


def _log():
    if CALLS is not None:
        with open(CALLS, "a", encoding="utf-8") as f:
            f.write(json.dumps(ARGS) + "\\n")


def _probe(tool):
    # What this process sees of a write lock: whether another open file holds it, and whether
    # this process holds a descriptor of the lock file itself (inherited from its parent).
    if PROBE is None:
        return
    lock_file, report = PROBE
    st = os.stat(lock_file)
    holds = False
    try:
        fds = sorted(int(n) for n in os.listdir("/dev/fd") if n.isdigit())
    except OSError:
        fds = list(range(3, 4096))
    for fd in fds:
        if fd < 3:
            continue
        try:
            s = os.fstat(fd)
        except OSError:
            continue
        if (s.st_dev, s.st_ino) == (st.st_dev, st.st_ino):
            holds = True
    import fcntl

    with open(lock_file, "ab") as fh:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            taken = True
        else:
            taken = False
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    entry = {{"tool": tool, "args": ARGS, "locked_by_another": taken, "holds_lock_fd": holds}}
    with open(report, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\\n")


_log()
"""

_FAKE_FFMPEG_BODY = """\
VERSION = {version!r}
BANNER = {banner!r}
FRAMES = {frames!r}
PPM = {ppm!r}
EXIT = {exit_code!r}

_probe("ffmpeg")
if ARGS == ["--version"]:  # ffmpeg 6.1.1 rejects it (exit 8)
    sys.stderr.write("Unrecognized option '-version'.\\nError splitting the argument list\\n")
    sys.exit(8)
if ARGS == ["-h"]:
    print(BANNER)
    print("usage: ffmpeg [options] [[infile options] -i infile]... {{[outfile options] outfile}}...")
    sys.exit(0)
if ARGS == ["-version"]:
    print(VERSION)
    print("built by the minegs tests; it decodes nothing")
    sys.exit(0)
if "-i" not in ARGS or ARGS.index("-i") + 1 >= len(ARGS) - 1:
    sys.stderr.write("fake ffmpeg: it only extracts frames (-i INPUT ... OUTPUT_PATTERN)\\n")
    sys.exit(1)
src = ARGS[ARGS.index("-i") + 1]
if not os.path.isfile(src):
    sys.stderr.write(src + ": No such file or directory\\n")
    sys.exit(1)
if ARGS[-1] == "pipe:1":
    # The window method's sample (sample_command): 8-bit RGB PPM images on standard output. The
    # stand-in video is a 2 per second clip of FRAMES, so an fps=F sample holds each frame
    # round(F / 2) times (10 per second: five copies of each).
    import base64

    vf = ARGS[ARGS.index("-vf") + 1] if "-vf" in ARGS else ""
    if not vf.startswith("fps="):
        sys.stderr.write("fake ffmpeg: a pipe:1 sample needs -vf fps=F\\n")
        sys.exit(1)
    copies = round(float(vf.split(",")[0][len("fps="):]) / 2.0)
    out = sys.stdout.buffer
    try:
        for i, ppm in enumerate(PPM, 1):
            if EXIT and i > 1:
                out.flush()
                sys.stderr.write("fake ffmpeg: error while decoding frame %d (asked to fail)\\n" % i)
                sys.exit(EXIT)
            data = base64.b64decode(ppm)
            for _ in range(copies):
                out.write(data)
        out.flush()
    except BrokenPipeError:
        sys.stderr.write("fake ffmpeg: pipe:1: Broken pipe\\n")
        os._exit(1)
    sys.exit(EXIT)
pattern = ARGS[-1]
for i, frame in enumerate(FRAMES, 1):
    if EXIT and i > 1:
        sys.stderr.write("fake ffmpeg: error while decoding frame %d (asked to fail)\\n" % i)
        sys.exit(EXIT)
    with open(frame, "rb") as a, open(pattern % i, "wb") as b:
        b.write(a.read())
sys.exit(EXIT)
"""

_FAKE_COLMAP_BODY = """\
BANNER = {banner!r}
COMMANDS = {commands!r}

_probe("colmap")
if not ARGS or ARGS[0] in ("-h", "--help", "help"):
    print(BANNER)
    print("(fake COLMAP of the minegs tests; it reconstructs nothing)")
    print("")
    print("Usage:")
    print("  colmap [command] [options]")
    if ARGS[:1] == ["help"]:
        print("Available commands:")
        for name in ["help", *COMMANDS]:
            print("  " + name)
    sys.exit(0)
if ARGS[0] not in COMMANDS:
    sys.stderr.write(
        "E1217 00:00:00.000000 1 colmap.cc:161] Command `%s` not recognized. To list the "
        "available commands, run `colmap help`.\\n" % ARGS[0]
    )
    sys.exit(1)
if ARGS[0] == "feature_extractor" and "--database_path" in ARGS:
    open(ARGS[ARGS.index("--database_path") + 1], "ab").close()
sys.exit(0)
"""


def install_fake_tool(bin_dir: str | Path, name: str, script: str) -> Path:
    """``<bin_dir>/<name>``: a ``/bin/sh`` launcher that runs this interpreter, isolated, on the
    Python ``script`` (kept beside it as ``.<name>-stand-in.py``, which no PATH lookup of
    ``<name>`` finds). Returns the launcher."""
    bin_dir = Path(bin_dir)
    bin_dir.mkdir(parents=True, exist_ok=True)
    body = bin_dir / f".{name}-stand-in.py"
    body.write_text(script, encoding="utf-8")
    launcher = bin_dir / name
    launcher.write_text(
        f'#!/bin/sh\nexec {shlex.quote(sys.executable)} -I {shlex.quote(str(body))} "$@"\n',
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    return launcher


def _frame_files(frames: str | Path | Sequence[str | Path]) -> list[str]:
    if isinstance(frames, (str, Path)):
        found = find_images(frames)
        if not found:
            raise ValueError(f"no frames under {frames}")
        return [str(p) for p in found]
    return [str(p) for p in frames]


def fake_ffmpeg_script(
    frames: str | Path | Sequence[str | Path],
    *,
    exit_code: int = 0,
    version_line: str = FAKE_FFMPEG_VERSION,
    calls: str | Path | None = None,
    probe_lock: tuple[str | Path, str | Path] | None = None,
) -> str:
    """A stand-in ``ffmpeg`` that answers like 6.1.1: ``--version`` exits 8, ``-h`` prints
    ``FFMPEG_HELP_BANNER`` first (exit 0), ``-version`` prints ``version_line`` first (exit 0).
    Any ``… -i INPUT … PATTERN`` call (``extract_command``'s) needs INPUT to be a file and writes
    the files ``frames`` (a directory, read with ``find_images``, or a list) to ``PATTERN % 1``,
    ``PATTERN % 2``, …; with ``exit_code`` ≠ 0 it writes the first one and exits with it, as a
    decode that fails part-way. A ``… -i INPUT -vf fps=F[,…] … pipe:1`` call (``sample_command``'s,
    the window method of a ``--kind video`` file, Phase 10 P10-33) answers as a 2 per second clip
    of ``frames``: it writes each frame's 8-bit RGB PPM image to standard output round(F / 2)
    times (at F = 10: five copies, so *n* frames give 5 *n* candidates in *n* 0.5 s windows);
    with ``exit_code`` ≠ 0 it writes the first frame's copies and exits with it. The PPM bytes
    are made here with PIL, because the stand-in runs stdlib only (``-I``). ``calls``: every argv
    is appended to it as a JSON line. ``probe_lock`` = (lock file, report): each call appends what
    it sees of that lock."""
    import base64

    from PIL import Image as PILImage

    files = _frame_files(frames)
    ppm: list[str] = []
    for f in files:
        with PILImage.open(f) as im:
            rgb = im.convert("RGB")
        data = b"P6\n%d %d\n255\n" % rgb.size + rgb.tobytes()
        ppm.append(base64.b64encode(data).decode("ascii"))
    head = _FAKE_TOOL_HEAD.format(
        calls=None if calls is None else str(calls),
        probe=None if probe_lock is None else tuple(str(p) for p in probe_lock),
    )
    return head + _FAKE_FFMPEG_BODY.format(
        version=version_line,
        banner=FFMPEG_HELP_BANNER,
        frames=files,
        ppm=ppm,
        exit_code=int(exit_code),
    )


def fake_colmap_script(
    banner: str,
    *,
    has_global_mapper: bool = True,
    calls: str | Path | None = None,
    probe_lock: tuple[str | Path, str | Path] | None = None,
) -> str:
    """A stand-in ``colmap``: ``-h`` (and ``help``) print ``banner`` first and exit 0; any other
    first argument that is not one of its subcommands is "not recognized" and exits 1, as
    COLMAP's own dispatcher does (``--version`` included, which COLMAP rejects). Its subcommands
    are ``FAKE_COLMAP_COMMANDS`` plus ``global_mapper`` when ``has_global_mapper``; each exits 0
    and writes nothing but an empty database for ``feature_extractor``, so a mapper that "runs"
    leaves no reconstruction. ``calls`` and ``probe_lock`` as for ``fake_ffmpeg_script``."""
    commands = [*FAKE_COLMAP_COMMANDS, *(("global_mapper",) if has_global_mapper else ())]
    head = _FAKE_TOOL_HEAD.format(
        calls=None if calls is None else str(calls),
        probe=None if probe_lock is None else tuple(str(p) for p in probe_lock),
    )
    return head + _FAKE_COLMAP_BODY.format(banner=banner, commands=commands)


def read_calls(calls: str | Path) -> list[list[str]]:
    """The argv lines a stand-in appended to ``calls`` (none when it was never run)."""
    path = Path(calls)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def isolated_path(monkeypatch: Any, bin_dir: str | Path) -> Path:
    """PATH = ``bin_dir`` alone (created if needed): a tool is found only if a test installed
    it there. The stand-ins need nothing else on PATH (they name the interpreter and ``/bin/sh``
    by absolute path)."""
    bin_dir = Path(bin_dir)
    bin_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("PATH", str(bin_dir))
    return bin_dir


# ---------------------------------------------------------------- WP5: THETA metadata in test files
#
# Files made by the test that carry what docs/PHASE9_CONTRACT.md §5.5 reads, written here from
# the published layouts, never from minegs's reader (``minegs.visual.theta``): ISO base media
# boxes (32-bit size, four-character type, payload; ``uuid`` adds a 16-byte user type; size 1
# adds a 64-bit size), the RICOH THETA metadata README (theta-api-specs 15d1910,
# ``theta-metadata/README.md``: ``moov/udta/RMKN`` has the structure of the photo metadata, a TIFF
# header, the 0th IFD, the Exif IFD (0x8769), the MakerNote (0x927C) starting ``Ricoh\0\0\0``, its
# tag 0x4001 (LONG, the offset of the RICOH THETA IFD) and that IFD's tag 0x0001 Image Type
# (SHORT: 1 Equirectangular, 2 and 3 DualFisheye, 4 to 6 SingleFisheye)), the Spherical Video RFC
# v1 XML in a ``uuid`` box of the video ``trak`` (``ffcc8263-f855-4a93-8814-587a02521fdd``) and
# Photo Sphere XMP (GPano) in a JPEG APP1 segment. Every TIFF offset counts from the TIFF header
# (the Exif rule; the README does not say what the 0x4001 offset counts from). These are not
# real THETA files and are no evidence that real THETA files read this way (§5.5 "시험").

#: The Spherical Video RFC v1 box's user type.
SPHERICAL_V1_UUID_BYTES = bytes.fromhex("ffcc8263f8554a938814587a02521fdd")
#: The Photo Sphere XMP namespace.
GPANO_NAMESPACE = "http://ns.google.com/photos/1.0/panorama/"


def mp4_box(kind: bytes, payload: bytes = b"", *, large: bool = False) -> bytes:
    """One ISO base media box: size, type, payload (``large``: size 1 and a 64-bit size)."""
    if len(kind) != 4:
        raise ValueError(f"a box type is four bytes, not {kind!r}")
    if large:
        return struct.pack(">I4sQ", 1, kind, 16 + len(payload)) + payload
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def spherical_v1_xml(
    *, stitched: str = "true", projection: str = "equirectangular", spherical: str | None = "true"
) -> bytes:
    """The Spherical Video RFC v1 XML (``rdf:SphericalVideo`` with ``GSpherical:`` elements);
    ``spherical=None`` leaves the ``Spherical`` element out."""
    parts = [
        '<?xml version="1.0"?>',
        '<rdf:SphericalVideo xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" '
        'xmlns:GSpherical="http://ns.google.com/videos/1.0/spherical/">',
    ]
    if spherical is not None:
        parts.append(f"<GSpherical:Spherical>{spherical}</GSpherical:Spherical>")
    if stitched is not None:
        parts.append(f"<GSpherical:Stitched>{stitched}</GSpherical:Stitched>")
    parts.append("<GSpherical:StitchingSoftware>minegs test file</GSpherical:StitchingSoftware>")
    if projection is not None:
        parts.append(f"<GSpherical:ProjectionType>{projection}</GSpherical:ProjectionType>")
    parts.append("</rdf:SphericalVideo>")
    return "".join(parts).encode("utf-8")


def _tiff_ifd(order: str, entries: list[tuple[int, int, int, bytes]], at: int) -> bytes:
    """An IFD at offset ``at`` of its TIFF: (tag, type, count, value bytes) sorted by tag; a value
    longer than four bytes goes right behind the IFD, at the offset the entry names."""
    entries = sorted(entries)
    table = struct.pack(order + "H", len(entries))
    extra = b""
    tail = at + 2 + 12 * len(entries) + 4
    for tag, kind, count, value in entries:
        if len(value) <= 4:
            field = value.ljust(4, b"\0")
        else:
            field = struct.pack(order + "I", tail + len(extra))
            extra += value + (b"\0" if len(value) % 2 else b"")
        table += struct.pack(order + "HHI", tag, kind, count) + field
    return table + struct.pack(order + "I", 0) + extra


def ricoh_tiff(
    image_type: int | None,
    *,
    byte_order: str = "<",
    makernote_header: bytes = b"Ricoh\0\0\0",
    image_type_kind: int = 3,
    theta_ifd: bool = True,
) -> bytes:
    """A TIFF structure as RICOH THETA writes it (README "Photo Metadata"): header, 0th IFD
    (Make "RICOH", the Exif IFD pointer), Exif IFD (MakerNote), the MakerNote (its 8-byte header,
    tag 0x0005 and tag 0x4001), and the RICOH THETA IFD (tag 0x0001 Image Type, tag 0x0007
    Zenith Correction 1). ``image_type=None`` leaves tag 0x0001 out; ``theta_ifd=False`` leaves
    tag 0x4001 out; ``image_type_kind`` 4 writes the Image Type as a LONG."""
    o = byte_order
    head = (b"II*\0" if o == "<" else b"MM\0*") + struct.pack(o + "I", 8)
    make = b"RICOH\0"
    ifd0_at = 8
    ifd0_len = 2 + 12 * 2 + 4 + len(make)
    exif_at = ifd0_at + ifd0_len
    exif_len = 2 + 12 + 4
    mn_at = exif_at + exif_len
    mn_entries = 2 if theta_ifd else 1
    mn_len = len(makernote_header) + 2 + 12 * mn_entries + 4
    theta_at = mn_at + mn_len
    ifd0 = _tiff_ifd(
        o,
        [(0x010F, 2, len(make), make), (0x8769, 4, 1, struct.pack(o + "I", exif_at))],
        ifd0_at,
    )
    theta_entries = [(0x0007, 3, 1, struct.pack(o + "H", 1))]
    if image_type is not None:
        value = struct.pack(o + ("H" if image_type_kind == 3 else "I"), image_type)
        theta_entries.append((0x0001, image_type_kind, 1, value))
    theta = _tiff_ifd(o, theta_entries, theta_at)
    mn_tags = [(0x0005, 3, 1, struct.pack(o + "H", 0))]
    if theta_ifd:
        mn_tags.append((0x4001, 4, 1, struct.pack(o + "I", theta_at)))
    makernote = makernote_header + _tiff_ifd(o, mn_tags, mn_at + len(makernote_header))
    if len(makernote) != mn_len:
        raise AssertionError("MakerNote layout")
    exif = _tiff_ifd(o, [(0x927C, 7, len(makernote), struct.pack(o + "I", mn_at))], exif_at)
    data = head + ifd0 + exif + makernote + theta
    if len(head + ifd0) != exif_at or len(head + ifd0 + exif) != mn_at:
        raise AssertionError("TIFF layout")
    return data


def _trak(handler: bytes, extra: bytes) -> bytes:
    hdlr = mp4_box(b"hdlr", b"\0" * 8 + handler + b"\0" * 12 + b"minegs test handler\0")
    mdia = mp4_box(b"mdia", mp4_box(b"mdhd", b"\0" * 24) + hdlr)
    return mp4_box(b"trak", mp4_box(b"tkhd", b"\0" * 84) + mdia + extra)


def mp4_with_boxes(
    path: str | Path,
    *,
    spherical_xml: bytes | None = None,
    spherical_in: str = "video",
    rmkn_image_type: int | None = None,
    rmkn_raw: bytes | None = None,
    byte_order: str = "<",
    truncate_at: int | None = None,
    large_mdat: bool = False,
    udta_terminator: bool = False,
) -> Path:
    """An MP4 laid out as the README's THETA video: ``ftyp``, ``mdat``, then ``moov`` with
    ``mvhd``, a video ``trak`` and an audio ``trak`` (``mdia/hdlr`` ``vide`` / ``soun``) and
    ``udta`` (``@mod`` and, when asked, ``RMKN``). ``spherical_xml`` goes into a ``uuid`` box of
    the ``spherical_in`` trak ("video" or "audio"); ``rmkn_image_type`` writes ``ricoh_tiff`` into
    ``RMKN``, ``rmkn_raw`` writes those bytes instead; ``truncate_at`` keeps ``data[:n]``
    (negative: drops the last bytes, which are ``moov``'s). It has no decodable video."""
    if spherical_in not in ("video", "audio"):
        raise ValueError(f"spherical_in {spherical_in!r}")
    uuid = (
        b"" if spherical_xml is None else mp4_box(b"uuid", SPHERICAL_V1_UUID_BYTES + spherical_xml)
    )
    video = _trak(b"vide", uuid if spherical_in == "video" else b"")
    audio = _trak(b"soun", uuid if spherical_in == "audio" else b"")
    udta = mp4_box(b"\xa9mod", struct.pack(">HH", 13, 0) + b"RICOH THETA X")
    if rmkn_raw is not None:
        udta += mp4_box(b"RMKN", rmkn_raw)
    elif rmkn_image_type is not None:
        udta += mp4_box(b"RMKN", ricoh_tiff(rmkn_image_type, byte_order=byte_order))
    if udta_terminator:
        udta += b"\0\0\0\0"
    moov = mp4_box(b"moov", mp4_box(b"mvhd", b"\0" * 100) + video + audio + mp4_box(b"udta", udta))
    data = (
        mp4_box(b"ftyp", b"isom\0\0\x02\0isomiso2avc1mp41")
        + mp4_box(b"mdat", b"\0" * 64, large=large_mdat)
        + moov
    )
    if truncate_at is not None:
        data = data[:truncate_at]
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


def _xmp_packet(projection: str, form: str) -> bytes:
    if form == "attribute":
        desc = (
            f'<rdf:Description rdf:about="" xmlns:GPano="{GPANO_NAMESPACE}" '
            f'GPano:ProjectionType="{projection}" GPano:UsePanoramaViewer="True"/>'
        )
    elif form == "element":
        desc = (
            f'<rdf:Description rdf:about="" xmlns:GPano="{GPANO_NAMESPACE}">'
            f"<GPano:UsePanoramaViewer>True</GPano:UsePanoramaViewer>"
            f"<GPano:ProjectionType>{projection}</GPano:ProjectionType></rdf:Description>"
        )
    else:
        raise ValueError(f"form {form!r}")
    return (
        '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        f"{desc}</rdf:RDF></x:xmpmeta>"
        '<?xpacket end="w"?>'
    ).encode()


def _app1(body: bytes) -> bytes:
    if len(body) + 2 > 0xFFFF:
        raise ValueError("an APP1 segment holds at most 65533 bytes")
    return b"\xff\xe1" + struct.pack(">H", len(body) + 2) + body


def add_jpeg_metadata(
    path: str | Path,
    *,
    gpano_projection: str | None = None,
    gpano_form: str = "attribute",
    gpano_raw: bytes | None = None,
    ricoh_image_type: int | None = None,
    exif_raw: bytes | None = None,
) -> Path:
    """Put APP1 segments right behind the SOI of the JPEG at ``path``: Exif (``ricoh_tiff`` of
    ``ricoh_image_type``, or ``exif_raw``) and XMP (GPano ``ProjectionType``, or ``gpano_raw`` as
    the packet). The image data is not touched."""
    p = Path(path)
    data = p.read_bytes()
    if data[:2] != b"\xff\xd8":
        raise ValueError(f"{p} is not a JPEG")
    segments = b""
    if exif_raw is not None:
        segments += _app1(b"Exif\0\0" + exif_raw)
    elif ricoh_image_type is not None:
        segments += _app1(b"Exif\0\0" + ricoh_tiff(ricoh_image_type, byte_order=">"))
    if gpano_raw is not None:
        segments += _app1(b"http://ns.adobe.com/xap/1.0/\0" + gpano_raw)
    elif gpano_projection is not None:
        segments += _app1(
            b"http://ns.adobe.com/xap/1.0/\0" + _xmp_packet(gpano_projection, gpano_form)
        )
    p.write_bytes(data[:2] + segments + data[2:])
    return p


def jpeg_with_metadata(
    path: str | Path, size: tuple[int, int] = (256, 128), *, seed: int = 0, **metadata: Any
) -> Path:
    """A JPEG of a random block texture of ``size`` (width, height) with ``add_jpeg_metadata``'s
    segments."""
    from PIL import Image as PILImage

    w, h = size
    rng = np.random.default_rng(seed)
    cells = rng.integers(0, 256, size=(-(-h // 4), -(-w // 4), 3), dtype=np.uint8)
    img = np.ascontiguousarray(cells.repeat(4, axis=0).repeat(4, axis=1)[:h, :w])
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    PILImage.fromarray(img).save(p, format="JPEG", quality=95)
    return add_jpeg_metadata(p, **metadata)


# ---------------------------------------------------------------- WP5 review: a tag listed twice


def ricoh_tiff_listing_image_type_twice(first: int, second: int, *, byte_order: str = "<") -> bytes:
    """``ricoh_tiff(first)`` whose RICOH THETA IFD (the last structure in it) lists tag 0x0001
    Image Type (SHORT) twice, ``first`` then ``second`` in that order, and nothing else: a TIFF
    that cannot be read one way."""
    o = byte_order
    base = ricoh_tiff(first, byte_order=o)
    entries = b"".join(struct.pack(o + "HHIH", 0x0001, 3, 1, v) + b"\0\0" for v in (first, second))
    theta = struct.pack(o + "H", 2) + entries + struct.pack(o + "I", 0)
    old = base[-len(theta) :]
    if struct.unpack(o + "HH", old[:4]) != (2, 0x0001):
        raise AssertionError("ricoh_tiff no longer ends with its two-entry RICOH THETA IFD")
    return base[: -len(theta)] + theta
