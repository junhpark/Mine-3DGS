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
