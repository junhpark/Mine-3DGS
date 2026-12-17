"""Phase 9 test scene: the PLY files a metric consumer may be handed in place of a scanner cloud.

Not a test module (never collected). It builds, from the synthetic metric dataset of
``tests/conftest.py`` (``synthetic``), the PLY variants of docs/PHASE9_CONTRACT.md §5.1 2a/2b and
§8 V-T6, V-T59, V-T60 (V-T62, V-T63 reuse them):

* (b) ``upstream_gaussian_ply``: a 3D Gaussian PLY in the layout gsplat v1.5.3's
  ``splat2ply_bytes`` writes (``x y z f_dc_0..2 f_rest_0..44 opacity scale_0..2 rot_0..3``, all
  ``float``, binary little endian) and with no comment line. Written here from that layout,
  not with any minegs writer and not with ``tests/visual_fakes.py``.
* (c) ``phase8_ply_export``: what ``minegs viz export --format ply`` writes for a Phase 8 run
  (``viz.export.export_run`` over ``phase8_scene.write_gaussian_run``): no comment line either.
* (d) ``single_property_ply``: ``x y z`` plus exactly one of the four properties §13.4 F3 names.
* (e) ``drop_frame_comment``: a labelled PLY with its frame comment line removed, every other
  byte kept. Applied to ``init_points.ply``/``raw/tls_full.ply`` it gives a scanner cloud
  that reads as ``UNKNOWN`` (``write_ply(frame="UNKNOWN")`` would write an explicit comment).
* (f), (g) ``relabel_frame``: the same bytes under another frame comment (``SFM_INTERNAL``,
  ``SOURCE``, ``LOCAL_METRIC``, …).

The Gaussian variants sit at the dataset's own ``LOCAL_METRIC`` points (every second point of
``init_points.ply``, still dense enough for ``eval sections`` to find valid stations with
``tests/test_cli.py``'s parameters), so a consumer that wrongly read them as a scanner cloud would
get as far as a number; that is what a refusal test needs from its mutant.

No ``minegs.visual`` import (and none of ``minegs.core.gaussian_ply``): the tests built on this
file need no visual code, so at a commit before Phase 9 they fail on behaviour, not on import.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from minegs.core.pointcloud import PointCloud, read_ply

#: The four vertex properties that make a PLY a trained Gaussian model (§5.1 2a, §13.4 F3).
GAUSSIAN_PROPERTY_NAMES = ("f_dc_0", "opacity", "scale_0", "rot_0")

#: gsplat v1.5.3 ``splat2ply_bytes`` property order for SH degree 3.
UPSTREAM_PROPERTY_NAMES = (
    "x",
    "y",
    "z",
    "f_dc_0",
    "f_dc_1",
    "f_dc_2",
    *(f"f_rest_{i}" for i in range(45)),
    "opacity",
    "scale_0",
    "scale_1",
    "scale_2",
    "rot_0",
    "rot_1",
    "rot_2",
    "rot_3",
)

_END_HEADER = b"end_header\n"


def metric_points(dataset_dir: str | Path, *, step: int = 2) -> np.ndarray:
    """Every *step*-th point of the dataset's ``init_points.ply`` (``LOCAL_METRIC``)."""
    pc = read_ply(Path(dataset_dir) / "init_points.ply")
    if pc.frame != "LOCAL_METRIC":
        raise AssertionError(f"init_points.ply is in {pc.frame}, expected LOCAL_METRIC")
    return pc.xyz[::step].copy()


def _gaussian_column(name: str, n: int, rng: np.random.Generator) -> np.ndarray:
    if name.startswith(("f_dc_", "f_rest_")):
        return rng.normal(0.0, 0.3 if name.startswith("f_dc_") else 0.01, n)
    if name == "opacity":
        return rng.normal(0.0, 1.0, n)
    if name.startswith("scale_"):
        return np.full(n, np.log(0.02))
    if name == "rot_0":
        return np.ones(n)
    if name.startswith("rot_"):
        return np.zeros(n)
    raise ValueError(name)


def write_float_ply(path: str | Path, columns: dict[str, np.ndarray]) -> Path:
    """A binary little-endian PLY of ``float`` vertex properties in *columns* order, with no
    comment line: ``ply``, ``format``, ``element vertex N``, the properties, ``end_header``."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    names = list(columns)
    n = len(next(iter(columns.values())))
    head = ["ply", "format binary_little_endian 1.0", f"element vertex {n}"]
    head += [f"property float {name}" for name in names]
    head.append("end_header")
    payload = np.stack([np.asarray(columns[k], np.float64) for k in names], axis=1).astype("<f4")
    path.write_bytes(("\n".join(head) + "\n").encode("ascii") + payload.tobytes())
    return path


def upstream_gaussian_ply(path: str | Path, xyz: np.ndarray, *, seed: int = 0) -> Path:
    """(b) An upstream-layout 3D Gaussian PLY (SH degree 3) at means *xyz*, no comment line."""
    xyz = np.asarray(xyz, np.float64).reshape(-1, 3)
    rng = np.random.default_rng(seed)
    cols = {"x": xyz[:, 0], "y": xyz[:, 1], "z": xyz[:, 2]}
    for name in UPSTREAM_PROPERTY_NAMES[3:]:
        cols[name] = _gaussian_column(name, len(xyz), rng)
    return write_float_ply(path, cols)


def single_property_ply(path: str | Path, xyz: np.ndarray, prop: str, *, seed: int = 0) -> Path:
    """(d) ``x y z`` and the one Gaussian property *prop*, no comment line."""
    if prop not in GAUSSIAN_PROPERTY_NAMES:
        raise ValueError(prop)
    xyz = np.asarray(xyz, np.float64).reshape(-1, 3)
    rng = np.random.default_rng(seed)
    cols = {"x": xyz[:, 0], "y": xyz[:, 1], "z": xyz[:, 2]}
    cols[prop] = _gaussian_column(prop, len(xyz), rng)
    return write_float_ply(path, cols)


def phase8_gaussian_run(dataset_dir: str | Path, run_dir: str | Path, *, step: int = 2) -> Path:
    """A succeeded Phase 8 run (``phase8_scene.write_gaussian_run``) whose final model holds
    Gaussians at the dataset's thinned ``init_points``; its PLY is labelled ``LOCAL_METRIC``.
    Returns the run directory."""
    from phase8_scene import gaussian_cloud, write_gaussian_run

    xyz = metric_points(dataset_dir, step=step)
    props = gaussian_cloud(len(xyz), seed=5)
    cloud = PointCloud(xyz, normals=np.zeros_like(xyz), extra=props.extra, frame="LOCAL_METRIC")
    write_gaussian_run(Path(dataset_dir), Path(run_dir), run_id="run_p9", cloud=cloud)
    return Path(run_dir)


def phase8_ply_export(run_dir: str | Path, dataset_dir: str | Path, out_root: str | Path) -> Path:
    """(c) The ``.ply`` that Phase 8's ``export_run(…, ["ply"])`` writes for the run *run_dir*
    over *dataset_dir* (canonical header, no comment line). Returns the exported file."""
    from minegs.viz.export import export_run

    out, rec = export_run(Path(run_dir), Path(dataset_dir), ["ply"], out_root=Path(out_root))
    (ply,) = [out / f.path for f in rec.files if f.format == "ply"]
    if ply.read_bytes().find(b"comment") >= 0:
        raise AssertionError(f"{ply}: a Phase 8 .ply export is expected to carry no comment")
    return ply


def _split_header(data: bytes, src: Path) -> tuple[list[bytes], bytes]:
    """(header lines before ``end_header``, ``end_header`` line and payload)."""
    end = data.find(b"\n" + _END_HEADER)
    if not data.startswith(b"ply\n") or end < 0:
        raise AssertionError(f"{src}: not a PLY with an LF header")
    return data[:end].split(b"\n"), data[end + 1 :]


def _is_frame_comment(line: bytes) -> bool:
    tok = line.split()
    return len(tok) >= 3 and tok[0] == b"comment" and tok[2].startswith(b"frame=")


def drop_frame_comment(src: str | Path, dst: str | Path) -> Path:
    """(a)/(e) *dst* = *src* without its ``comment … frame=`` header line(s); every other byte,
    the payload included, is kept."""
    src, dst = Path(src), Path(dst)
    lines, rest = _split_header(src.read_bytes(), src)
    kept = [ln for ln in lines if not _is_frame_comment(ln)]
    if len(kept) == len(lines):
        raise AssertionError(f"{src}: has no frame comment to drop")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(b"\n".join(kept) + b"\n" + rest)
    return dst


def relabel_frame(src: str | Path, dst: str | Path, frame: str) -> Path:
    """(f)/(g) *dst* = *src* with its frame comment line replaced by
    ``comment minegs frame=<frame>``; every other byte is kept."""
    src, dst = Path(src), Path(dst)
    lines, rest = _split_header(src.read_bytes(), src)
    at = [i for i, ln in enumerate(lines) if _is_frame_comment(ln)]
    if len(at) != 1:
        raise AssertionError(f"{src}: expected one frame comment, found {len(at)}")
    lines[at[0]] = f"comment minegs frame={frame}".encode("ascii")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(b"\n".join(lines) + b"\n" + rest)
    return dst


# ---------------------------------------------------------------- WP6b: the reference places
#
# docs/PHASE9_CONTRACT.md §5.1 2b, §8 V-T62, V-T63. The PLY variants above serve as references
# too; what the two reference places need besides them is a prediction ``eval geometry`` reaches
# the reference with when ``--diagnostic`` is not given (a raw PLY is refused before the
# reference is read), and a registration scene for ``eval register``.

#: Where ``verified_surface``'s run keeps its checkpoint (the last step of a 7000-step run).
CHECKPOINT_REL = "ckpt/ckpt_6999_rank0.pt"


def verified_surface(dataset_dir: str | Path, run_dir: str | Path, *, depth_m: float = 3.0):
    """A surface ``eval geometry`` accepts without ``--diagnostic``: a succeeded gsplat run over
    *dataset_dir* with a checkpoint on disk, depth rendered from it by a stand-in presenting as
    the pinned rasteriser, fused by ``build_depth_surface`` (the ``tests/test_depth_render.py``
    chain ``make_run`` → ``render_depths`` → ``build_depth_surface``, written out here rather
    than imported from a test module). Returns ``(SurfaceRecord, surface_dir)``."""
    from minegs.core.manifest import Manifest
    from minegs.core.provenance import ProvenanceRecord, sha256_tree
    from minegs.eval.surface.depth import build_depth_surface
    from minegs.eval.surface.render import DepthRenderer, GsplatDepthRenderer, render_depths
    from minegs.train.backends.gsplat import PINNED_GSPLAT
    from minegs.train.runner.base import DATASET_HASH_PATTERNS, RunRecord, RunStatus

    class PinnedStandInRenderer(DepthRenderer):
        """Constant depth in every view (one pixel that hit nothing), under the name and
        version of the renderer this build ships: promotion requires both."""

        name = GsplatDepthRenderer.name
        backend = GsplatDepthRenderer.backend
        pinned_version = GsplatDepthRenderer.pinned_version

        def version(self) -> str:
            return GsplatDepthRenderer.pinned_version

        def require_available(self) -> None:
            return None

        def settings(self) -> dict:
            return {"render_mode": "ED", "min_alpha": 0.5}

        def render(self, checkpoint, cameras, images, expected_step=None):
            for im in images.values():
                cam = cameras[im.camera_id]
                arr = np.full((cam.height, cam.width), depth_m, np.float32)
                arr[0, 0] = np.nan
                yield im, arr

    dataset_dir, run_dir = Path(dataset_dir), Path(run_dir)
    m = Manifest.load_dataset(dataset_dir)
    rec = RunRecord(
        run_id=run_dir.name,
        dataset_id=m.dataset_id,
        dataset_hash=sha256_tree(dataset_dir, DATASET_HASH_PATTERNS),
        backend={"name": "gsplat", "version": PINNED_GSPLAT},
        profile={"name": "light"},
        runner="local",
        status=RunStatus.SUCCEEDED,
        provenance=ProvenanceRecord(),
        T_local_from_internal=np.eye(4).tolist(),
        final_checkpoint=CHECKPOINT_REL,
        checkpoint_step=6999,
    )
    run_dir.mkdir(parents=True, exist_ok=True)
    rec.save(run_dir / "run.json")
    ckpt = run_dir / CHECKPOINT_REL
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    ckpt.write_bytes(b"weights would live here; the renderer is substituted")
    _, depth_dir = render_depths(run_dir, dataset_dir, renderer=PinnedStandInRenderer())
    return build_depth_surface(depth_dir, dataset_dir, run_dir, run_dir / "surface" / "v1")


def register_scene(root: str | Path):
    """The inputs of ``eval register --basis known_target``: ``tests/phase4_scene.py``'s
    ``video_scene`` (imported, unmodified) builds a stand-in SfM artifact of a synthetic drift,
    survey control in both frames and the ``TLS_GLOBAL`` reference ``raw/tls_full.ply`` (``f8``).
    Returns ``sfm_dir``, ``targets_sfm``, ``targets_tls``, ``tls``."""
    from types import SimpleNamespace

    from phase4_scene import video_scene

    s = video_scene(Path(root))
    return SimpleNamespace(
        sfm_dir=Path(s.sfm_dir),
        targets_sfm=Path(s.survey.targets_sfm),
        targets_tls=Path(s.survey.targets_tls),
        tls=Path(s.tls),
    )
