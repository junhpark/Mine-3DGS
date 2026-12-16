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
            "inputs": {"camera_count": 3, "mean_up": [0.0, 0.0, 3.0]},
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
from typing import Any  # noqa: E402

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


class StandInSfm:
    """A substituted SfM executor ``(images_dir, work_dir, opts) -> SfMRun`` for ``run_sfm``.

    It writes the TXT model a successful reconstruction would leave in ``work_dir/sparse/0``,
    consistent with the images (sizes read with PIL), and runs no command (``commands=[]``):

    * cameras: one per image folder (COLMAP's ``single_camera_per_folder``). A folder that
      ``opts.rig_config`` names (360 crops) gets ``PINHOLE`` with the rig config's parameters,
      i.e. the crop records' K, times ``crop_k_scale`` (fx, fy) for a drift; any other folder gets
      ``camera_model`` (default ``opts.camera_model``) with COLMAP-style initial parameters.
    * poses: cameras look along world +x with their up (−y) along world +z, centres spread along
      x. 360 crops share their panorama's centre and are turned by the rig config's
      ``cam_from_rig`` (the reference view looks along +x).
    * points: ``points`` points spaced evenly along x over ``extent`` with small y/z jitter
      (about 100 per 2-unit bin at the default), each observed by two images (synthetic 2-D
      points inside the image), so tracks and 2-D points are not empty.
    * ``unregistered``: image names (relative to ``images_dir``) left out of the model.
    * ``frames``: also write ``rigs.txt``/``frames.txt`` as COLMAP 4.0 does: ``"per_image"`` (one
      frame per image, the rig constraint never engaged, §2.1 A4) or ``"per_pano"`` (one frame
      per panorama holding all its crops); None writes neither (a substituted SfM).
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
        if frames not in (None, "per_image", "per_pano"):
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

    def _rig(self, opts: Any) -> dict[str, dict[str, Any]]:
        if getattr(opts, "rig_config", None) is None:
            return {}
        config = json.loads(Path(opts.rig_config).read_text(encoding="utf-8"))
        out: dict[str, dict[str, Any]] = {}
        for entry in config[0]["cameras"]:
            rot = entry.get("cam_from_rig_rotation", [1.0, 0.0, 0.0, 0.0])
            out[entry["image_prefix"]] = {
                "params": [float(v) for v in entry["camera_params"]],
                "cam_from_ref": SE3.from_quat_t(
                    rot, entry.get("cam_from_rig_translation", [0.0] * 3)
                ),
                "ref": bool(entry.get("ref_sensor", False)),
            }
        return out

    def __call__(self, images_dir: Path, work_dir: Path, opts: Any) -> SfMRun:
        from PIL import Image as PILImage

        images_dir, work_dir = Path(images_dir), Path(work_dir)
        self.calls.append((images_dir, work_dir, opts))
        if self.fail:
            raise ContractError("stand-in SfM: asked to fail; nothing was reconstructed")
        rig = self._rig(opts)
        rels = [
            p.relative_to(images_dir).as_posix()
            for p in find_images(images_dir)
            if p.relative_to(images_dir).as_posix() not in self.unregistered
        ]
        folders = sorted({posixpath.dirname(r) for r in rels})
        cameras: dict[int, Camera] = {}
        camera_of: dict[str, int] = {}
        for cid, folder in enumerate(folders, start=1):
            sizes = set()
            for r in rels:
                if posixpath.dirname(r) == folder:
                    with PILImage.open(images_dir / r) as im:
                        sizes.add(im.size)
            if len(sizes) != 1:
                raise ValueError(f"stand-in SfM: folder {folder!r} holds sizes {sorted(sizes)}")
            ((w, h),) = sizes
            prefix = f"{folder}/" if folder else ""
            if prefix in rig:
                fx, fy, cx, cy = rig[prefix]["params"]
                sx, sy = self.crop_k_scale
                cameras[cid] = Camera(cid, "PINHOLE", w, h, [fx * sx, fy * sy, cx, cy])
            else:
                model = self.camera_model or opts.camera_model
                cameras[cid] = Camera(cid, model, w, h, _default_params(model, w, h))
            camera_of[folder] = cid

        # Poses: one centre per capture (a panorama's crops share it).
        def capture(rel: str) -> str:
            folder = posixpath.dirname(rel)
            stem = Path(rel).stem
            return stem.removesuffix(f"_{folder}") if f"{folder}/" in rig else rel

        captures = sorted({capture(r) for r in rels})
        xs = np.linspace(-4.5, 4.5, len(captures)) if len(captures) > 1 else np.zeros(len(captures))
        centre = {c: np.array([x, 0.0, 0.0]) for c, x in zip(captures, xs, strict=True)}
        images: dict[int, Image] = {}
        for iid, rel in enumerate(rels, start=1):
            folder = posixpath.dirname(rel)
            ref_from_world = SE3(_R_LOOK_X, centre[capture(rel)]).inverse()
            cam_from_ref = rig[f"{folder}/"]["cam_from_ref"] if f"{folder}/" in rig else None
            cfw = ref_from_world if cam_from_ref is None else cam_from_ref @ ref_from_world
            images[iid] = Image(iid, cfw.quat(), cfw.t, camera_of[folder], rel)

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
            self._add_frames(model, rig, capture)
        write_model(model, work_dir / "sparse" / "0")
        return SfMRun(sparse_root=work_dir / "sparse", commands=[], log=None)

    def _add_frames(self, model: ColmapModel, rig: dict, capture) -> None:
        """``rigs.txt``/``frames.txt`` content: one rig of all cameras (the rig config's reference
        view first) for 360 crops, else one single-camera rig per camera."""
        cams = sorted(model.cameras)
        if rig:
            prefix_of = {
                model.images[i].camera_id: posixpath.dirname(model.images[i].name)
                for i in model.images
            }
            ref = next(c for c in cams if rig[f"{prefix_of[c]}/"]["ref"])
            sensors = [RigSensor(ref, None)] + [
                RigSensor(c, rig[f"{prefix_of[c]}/"]["cam_from_ref"]) for c in cams if c != ref
            ]
            model.rigs = {1: Rig(1, sensors)}
            rig_of = dict.fromkeys(cams, 1)
        else:
            model.rigs = {c: Rig(c, [RigSensor(c, None)]) for c in cams}
            rig_of = {c: c for c in cams}
        groups: dict[str, list[int]] = {}
        for iid in sorted(model.images):
            key = capture(model.images[iid].name) if self.frames == "per_pano" else str(iid)
            groups.setdefault(key, []).append(iid)
        model.frames = {}
        for fid, (_key, members) in enumerate(sorted(groups.items()), start=1):
            first = model.images[members[0]]
            model.frames[fid] = Frame(
                fid,
                rig_of[first.camera_id],
                first.cam_from_world,
                [(model.images[i].camera_id, i) for i in members],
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
        build_frameset(
            fs_dir, kind=kind, video=video, fps=2.0, extractor=copy_extractor(src), **extra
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
