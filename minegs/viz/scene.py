"""The viewer's scene, built and checked without a viewer (docs/PHASE8_CONTRACT.md AD-2).

``build_scene`` does every load, binding, frame, float32 and display-cap decision and returns
plain arrays plus a ``SceneDescription``. It never imports viser: a refused input is a refusal
(exit 2) whether or not viser is installed, and the whole scene can be built and asserted on a
CPU in CI. ``viz/viser_adapter.py`` only draws what this module returns.

Display frame: the dataset's ``LOCAL_METRIC`` with offset 0 (AD-4). Every array is resolved in
float64, checked with ``check_float32_safe`` and only then cast. Nothing here measures, judges
or promotes anything (AD-1); the wording rules are in ``viz/wording.py``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar

import numpy as np
from pydantic import Field

from minegs.core.config import VersionedModel
from minegs.core.errors import ContractError, FrameError
from minegs.core.frames import check_float32_safe, require_metric_frame
from minegs.core.provenance import ProvenanceRecord, sha256_file, sha256_tree, stamp
from minegs.viz import wording

SH_C0 = 0.28209479177387814
UP_NOTE = "+z up assumed (not part of the frame contract)"
SPLAT_LABEL = "Gaussian splats, not a surface; view-independent DC colour"
ROLE_COLOURS = {
    "train": (80, 160, 255),
    "test": (255, 80, 80),
    "holdout_excluded": (255, 170, 0),
    "other": (160, 160, 160),
}
INTERPOLATED_COLOUR = (255, 0, 255)
BEYOND_COLOUR = (255, 0, 255)
SECTION_COLOUR = (0, 220, 220)
UNOBSERVED_COLOUR = (120, 120, 120)


class SceneDescription(VersionedModel):
    """``viz view --describe OUT.json``: what the scene shows, by count and digest (§4.2)."""

    SCHEMA_VERSION: ClassVar[str] = "1.0"

    dataset: dict[str, str]
    display: dict[str, Any]
    banners: list[str] = Field(default_factory=list)
    legend: dict[str, Any] = Field(default_factory=dict)
    layers: list[dict[str, Any]] = Field(default_factory=list)
    golden_gate: dict[str, Any] | None = None
    verbatim: dict[str, Any] = Field(default_factory=dict)
    centerline: dict[str, Any] = Field(default_factory=dict)
    not_loaded: list[str] = Field(default_factory=list)
    provenance: ProvenanceRecord

    def minegs_strings(self) -> list[str]:
        """Every string minegs authored here (the wording guard's input; ``verbatim`` excluded)."""
        out = list(self.banners)
        out += [str(k) for k in self.legend] + _strings(self.legend)
        for layer in self.layers:
            out.append(layer["name"])
            out += list(layer.get("labels", [])) + list(layer.get("notes", []))
        out += list(self.not_loaded)
        out += _strings(self.display) + _strings(self.centerline)
        return out


def _strings(obj: Any) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        return [s for v in obj.values() for s in _strings(v)]
    if isinstance(obj, (list, tuple)):
        return [s for v in obj for s in _strings(v)]
    return []


@dataclass
class Layer:
    name: str
    kind: str  # frustums | points | splats | segments | markers
    arrays: dict[str, np.ndarray]
    total: int
    shown: int
    selection: str = "all"
    sources: list[dict[str, Any]] = field(default_factory=list)
    bindings: dict[str, Any] = field(default_factory=dict)
    frame_in: str = "LOCAL_METRIC"
    transform: str = "identity"
    labels: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "sources": self.sources,
            "bindings": self.bindings,
            "frame_in": self.frame_in,
            "transform": self.transform,
            "total": self.total,
            "shown": self.shown,
            "selection": self.selection,
            "labels": self.labels,
            "notes": self.notes,
        }


@dataclass
class Scrubber:
    """Chainage slider: the centreline (LOCAL_METRIC), holdout ranges and recorded sections."""

    centerline: Any  # Centerline in LOCAL_METRIC
    s_start: float
    s_end: float
    step: float
    holdout_ranges: list[tuple[float, float]]
    sections: list[dict[str, Any]]  # {name, chainage (array), valid, empty_bins, area_m2}

    def at(self, s: float) -> dict[str, Any]:
        s = float(np.clip(s, self.s_start, self.s_end))
        info: dict[str, Any] = {
            "s": s,
            "position": self.centerline.point_at(s),
            "in_holdout": any(lo <= s <= hi for lo, hi in self.holdout_ranges),
            "sections": [],
        }
        for rec in self.sections:
            ch = rec["chainage"]
            if not len(ch):
                continue
            i = int(np.argmin(np.abs(ch - s)))  # ties: argmin returns the first = smaller chainage
            info["sections"].append(
                {
                    "layer": rec["name"],
                    "chainage_m": float(ch[i]),
                    "valid": bool(rec["valid"][i]),
                    "empty_bins": int(rec["empty_bins"][i]),
                    "area_m2": rec["area_m2"][i],
                    "note": "as recorded, not re-derived",
                }
            )
        return info


@dataclass
class Scene:
    description: SceneDescription
    layers: list[Layer]
    scrubber: Scrubber | None
    camera_images: dict[str, str]  # image name -> path under dataset images/

    def layer(self, name: str) -> Layer:
        for layer in self.layers:
            if layer.name == name:
                return layer
        raise KeyError(name)


# ---------------------------------------------------------------- helpers


def _f32(arr: np.ndarray, layer: str) -> np.ndarray:
    """float64 -> checked -> float32 (AD-4)."""
    a = np.asarray(arr, dtype=np.float64)
    check_float32_safe(a, f"layer {layer}")
    return a.astype(np.float32)


def _require_path(path: str | Path, what: str) -> Path:
    p = Path(path)
    if not p.exists():
        raise ContractError(f"{what} {p} does not exist")
    return p


def _expect_frame(label: str, expected: str, what: str, hint: str = "") -> None:
    if label != expected:
        try:
            require_metric_frame(label, what)  # SFM_INTERNAL / UNKNOWN get its own sentence
        except FrameError as e:
            raise FrameError(f"{e}{hint}") from None
        raise FrameError(f"{what} is labelled {label}, not {expected}{hint}")


def _cap(n: int, max_points: int) -> tuple[np.ndarray | None, str]:
    """Indices for a display cap: the rule ``PointCloud.subsample`` uses (uniform, seed 0)."""
    if n <= max_points:
        return None, "all"
    idx = np.sort(np.random.default_rng(0).choice(n, size=max_points, replace=False))
    return idx, "uniform, seed 0"


def _k_of_n(shown: int, total: int, selection: str) -> list[str]:
    return [] if selection == "all" else [f"showing {shown} of {total} ({selection})"]


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.asarray(x, np.float64)))


def _polyline_segments(points: np.ndarray) -> np.ndarray:
    pts = np.asarray(points, np.float64)
    return np.stack([pts[:-1], pts[1:]], axis=1) if len(pts) > 1 else np.zeros((0, 2, 3))


def _range_polyline(cl, lo: float, hi: float) -> np.ndarray:
    """Centreline points from ``lo`` to ``hi`` (vertices inside, plus both ends)."""
    lo, hi = max(lo, cl.s_start), min(hi, cl.s_end)
    if hi <= lo:
        return np.zeros((0, 3))
    s = cl.chainage
    inner = s[(s > lo) & (s < hi)]
    return cl.point_at(np.concatenate([[lo], inner, [hi]]))


# ---------------------------------------------------------------- binding


def load_bound_run(run_dir: str | Path, manifest, dataset_hash: str):
    """A run this dataset produced, and its final model (§5.1). Returns ``(record, GaussianSet)``."""
    from minegs.eval.compare.runs import check_run_binding
    from minegs.train.runner.base import load_record
    from minegs.viz.gaussians import load_gaussians

    run_dir = Path(run_dir)
    if not (run_dir / "run.json").is_file():
        raise ContractError(f"{run_dir}: no run.json; not a run directory")
    rec = load_record(run_dir)
    check_run_binding(rec, "displayed", manifest, dataset_hash)
    if not rec.final_model:
        raise ContractError(f"run {rec.run_id} records no final_model")
    if rec.final_model not in (rec.outputs or []):
        raise ContractError(
            f"run {rec.run_id}: final_model {rec.final_model} is not among its outputs"
        )
    model = run_dir / rec.final_model
    root = (run_dir / "point_cloud").resolve()
    if model.is_symlink() or not model.resolve().is_relative_to(root):
        raise ContractError(
            f"run {rec.run_id}: final_model {rec.final_model} is not a file under point_cloud/"
        )
    if not model.is_file():
        raise ContractError(f"run {rec.run_id}: final_model {model} does not exist")
    gs = load_gaussians(model)
    _expect_frame(gs.frame, "LOCAL_METRIC", f"run {rec.run_id} model {rec.final_model}")
    if rec.gaussian_count is not None and len(gs) != rec.gaussian_count:
        raise ContractError(
            f"run {rec.run_id}: the model holds {len(gs)} Gaussians, run.json records "
            f"{rec.gaussian_count}; it is not the model the run finished with"
        )
    return rec, gs


# ---------------------------------------------------------------- the scene


def build_scene(
    dataset_dir: str | Path,
    *,
    runs: Sequence[str | Path] = (),
    tls: str | Path | None = None,
    golden_gate: str | Path | None = None,
    surface: str | Path | None = None,
    sections: Sequence[str | Path] = (),
    chunk_plan: str | Path | None = None,
    chunk_set: str | Path | None = None,
    heatmap_max_m: float | None = None,
    heatmap_all_chainage: bool = False,
    no_init: bool = False,
    max_points: int = 1_000_000,
) -> Scene:
    from minegs.core.centerline import Centerline
    from minegs.core.manifest import Manifest
    from minegs.core.pointcloud import read_ply
    from minegs.ingest.common import colmap_io
    from minegs.train.runner.base import DATASET_HASH_PATTERNS

    if max_points < 1:
        raise ContractError("--max-points must be at least 1")
    ds = _require_path(dataset_dir, "dataset")
    for p, what in [(tls, "--tls"), (golden_gate, "--golden-gate"), (surface, "--surface"),
                    (chunk_plan, "--chunk-plan"), (chunk_set, "--chunk-set")]:  # fmt: skip
        if p is not None:
            _require_path(p, what)
    for p in [*runs]:
        _require_path(p, "--run")
    for p in [*sections]:
        _require_path(p, "--sections")
    if tls is not None and golden_gate is not None:
        raise ContractError("--tls and --golden-gate both name a TLS layer; give one")
    if chunk_set is not None and chunk_plan is None:
        raise ContractError("--chunk-set needs --chunk-plan (the set is checked against the plan)")
    if heatmap_all_chainage and heatmap_max_m is None:
        raise ContractError("--heatmap-all-chainage needs --heatmap-max-m")
    if heatmap_max_m is not None:
        if not heatmap_max_m > 0:
            raise ContractError("--heatmap-max-m must be positive")
        if surface is None or tls is None:
            raise ContractError(
                "the distance heatmap needs a verified --surface and a TLS_GLOBAL --tls (never "
                "Gaussian centres, init points or the golden-gate sample)"
            )

    manifest = Manifest.load_dataset(ds)
    dataset_hash = sha256_tree(ds, DATASET_HASH_PATTERNS)
    T_local_from_tls = manifest.T_local_from_tls
    layers: list[Layer] = []
    banners = [wording.DISPLAY_ONLY]
    not_loaded: list[str] = []
    verbatim: dict[str, Any] = {"dataset_dir": str(ds.resolve())}
    parents = [manifest.dataset_id]

    # ---- centreline (TLS_GLOBAL axis for sections; LOCAL_METRIC copy for display)
    axis_tls = cl_local = None
    centerline_desc: dict[str, Any] = {"declared": manifest.centerline is not None}
    holdout = (
        list(manifest.split.geometry_holdout.chainage_ranges_m)
        if manifest.split.geometry_holdout
        else []
    )
    if manifest.centerline is not None:
        cl_path = ds / manifest.centerline.file
        if not cl_path.is_file():
            raise ContractError(
                f"the manifest declares centerline {manifest.centerline.file}, but {cl_path} does "
                "not exist (the viewer reads it where the evaluators do: inside the dataset)"
            )
        cl = Centerline.from_csv(cl_path, manifest.centerline.frame, manifest.centerline.source)
        if manifest.centerline.frame == "TLS_GLOBAL":
            axis_tls, cl_local = cl, cl.transformed(T_local_from_tls, "LOCAL_METRIC")
        else:
            axis_tls, cl_local = cl.transformed(manifest.T_tls_from_local, "TLS_GLOBAL"), cl
        centerline_desc.update(file=manifest.centerline.file, frame=manifest.centerline.frame)
        layers.append(
            Layer(
                "centerline", "segments",
                {"segments": _f32(_polyline_segments(cl_local.vertices), "centerline"),
                 "colour": np.array([255, 200, 0], np.uint8)},
                len(cl_local.vertices), len(cl_local.vertices),
                sources=[{"path": manifest.centerline.file, "sha256": sha256_file(cl_path)}],
                frame_in=manifest.centerline.frame,
                transform="T_local_from_tls" if manifest.centerline.frame == "TLS_GLOBAL" else "identity",
                labels=["centreline polyline (chainage is defined on these straight segments)"],
            )
        )  # fmt: skip
        if holdout:
            pieces = [_polyline_segments(_range_polyline(cl_local, lo, hi)) for lo, hi in holdout]
            segs = np.concatenate([x for x in pieces if len(x)] or [np.zeros((0, 2, 3))])
            layers.append(
                Layer("holdout", "segments",
                      {"segments": _f32(segs, "holdout"), "colour": np.array([255, 120, 0], np.uint8)},
                      len(holdout), len(holdout),
                      labels=["holdout (not trained)"],
                      meta={"ranges_m": holdout})
            )  # fmt: skip
    else:
        not_loaded.append("no centerline declared: no chainage, no holdout bands, no sections")
        if (
            sections
            or chunk_plan is not None
            or (heatmap_max_m is not None and not heatmap_all_chainage)
        ):
            raise ContractError(
                "this dataset declares no centerline, so --sections, --chunk-plan and a holdout "
                "heatmap have no chainage to stand on"
            )

    # ---- cameras
    model = colmap_io.read_model(ds / "sparse" / "0")
    train = set(manifest.train_images())
    test = set(manifest.test_images())
    in_train_groups = set(manifest.images_of(manifest.split.train_groups))
    roles, positions, wxyz, fovs, aspects, names = [], [], [], [], [], []
    for im in sorted(model.images.values(), key=lambda im: im.name):
        cam = model.cameras[im.camera_id]
        K = cam.K()
        role = (
            "train" if im.name in train
            else "test" if im.name in test
            else "holdout_excluded" if im.name in in_train_groups
            else "other"
        )  # fmt: skip
        wfc = im.world_from_cam
        roles.append(role)
        positions.append(wfc.t)
        wxyz.append(wfc.quat())
        fovs.append(2 * np.arctan(cam.height / (2 * K[1, 1])))
        aspects.append(cam.width / cam.height)
        names.append(im.name)
    counts = {r: roles.count(r) for r in ROLE_COLOURS}
    layers.append(
        Layer("cameras", "frustums",
              {"positions": _f32(np.array(positions).reshape(-1, 3), "cameras"),
               "wxyz": np.array(wxyz, np.float64).reshape(-1, 4),
               "fov": np.array(fovs, np.float64), "aspect": np.array(aspects, np.float64),
               "colours": np.array([ROLE_COLOURS[r] for r in roles], np.uint8).reshape(-1, 3)},
              len(names), len(names),
              sources=[{"path": "sparse/0"}],
              labels=[f"{r}: {n}" for r, n in counts.items()],
              meta={"names": names, "roles": roles})
    )  # fmt: skip
    camera_images = {n: str(ds / "images" / n) for n in names}

    # ---- init points
    if no_init:
        not_loaded.append("init points not loaded (--no-init)")
    else:
        init_path = ds / manifest.initialization.file
        init = read_ply(init_path)
        _expect_frame(init.frame, "LOCAL_METRIC", f"init points {manifest.initialization.file}",
                      "; pass --no-init to view without them")  # fmt: skip
        idx, sel = _cap(len(init), max_points)
        shown = init if idx is None else init.select(idx)
        colours = shown.rgb if shown.rgb is not None else np.full((len(shown), 3), 180, np.uint8)
        layers.append(
            Layer("init", "points", {"points": _f32(shown.xyz, "init"), "colours": colours},
                  len(init), len(shown), sel,
                  sources=[{"path": manifest.initialization.file, "sha256": sha256_file(init_path)}],
                  labels=_k_of_n(len(shown), len(init), sel))
        )  # fmt: skip

    # ---- runs
    chunk_runs = 0
    plan = None
    if chunk_plan is not None:
        from minegs.chunks.plan import verify_chunk_plan

        plan = verify_chunk_plan(ds, chunk_plan, manifest=manifest)
        parents.append(plan.plan_id)
    seen_chunks: dict[str, str] = {}
    run_records = []
    for run_dir in runs:
        rec, gs = load_bound_run(run_dir, manifest, dataset_hash)
        run_records.append((Path(run_dir), rec))
        parents.append(rec.run_id)
        chunk = rec.chunk or None
        if plan is not None:
            if chunk is None:
                raise ContractError(
                    f"run {rec.run_id} is not a chunk run; --chunk-plan shows chunk runs only"
                )
            if chunk.get("plan_digest") != plan.plan_digest:
                raise ContractError(
                    f"run {rec.run_id} was trained on plan {chunk.get('plan_id')} "
                    f"({str(chunk.get('plan_digest'))[:12]}), not {plan.plan_id}"
                )
            cid = chunk.get("chunk_id")
            if cid not in {c.chunk_id for c in plan.chunks}:
                raise ContractError(f"run {rec.run_id}: chunk {cid} is not in plan {plan.plan_id}")
            if cid in seen_chunks:
                raise ContractError(
                    f"chunk {cid} is given twice ({seen_chunks[cid]}, {rec.run_id})"
                )
            seen_chunks[cid] = rec.run_id
        if chunk is not None:
            chunk_runs += 1
        idx, sel = _cap(len(gs), max_points)
        take = slice(None) if idx is None else idx
        name = f"runs/{rec.run_id}"
        labels = [rec.run_id, f"profile {(rec.profile or {}).get('name')}", SPLAT_LABEL]
        if chunk is not None:
            labels.append(
                f"chunk {chunk.get('chunk_id')} of plan {chunk.get('plan_id')}, core "
                f"{chunk.get('core_range_m')} m, support {chunk.get('support_range_m')} m"
            )
        rgb = np.clip(0.5 + SH_C0 * gs.f_dc[take].astype(np.float64), 0.0, 1.0)
        from minegs.viz.gaussians import covariances

        layers.append(
            Layer(name, "splats",
                  {"centers": _f32(gs.xyz[take], name),
                   "covariances": covariances(gs.log_scale[take], gs.rot_wxyz[take]).astype(np.float32),
                   "rgbs": rgb.astype(np.float32),
                   "opacities": _sigmoid(gs.opacity[take]).astype(np.float32)[:, None]},
                  len(gs), int(len(gs) if idx is None else len(idx)), sel,
                  sources=[{"path": str(Path(run_dir) / rec.final_model), "sha256": gs.file_sha256}],
                  bindings={"run_id": rec.run_id, "dataset_hash": rec.dataset_hash,
                            **({"chunk_id": chunk.get("chunk_id"), "plan_id": chunk.get("plan_id")} if chunk else {})},
                  labels=labels + _k_of_n(len(gs) if idx is None else len(idx), len(gs), sel))
        )  # fmt: skip
    if len(runs) > 1 and chunk_runs < len(runs):
        banners.append(wording.SAME_DATASET_RUNS)
    if chunk_runs > 1:
        banners.append(wording.CHUNK_OVERLAP.format(k=chunk_runs))

    # ---- chunk plan bands and chunk set
    if plan is not None:
        assert cl_local is not None
        for c in plan.chunks:
            loaded = c.chunk_id in seen_chunks
            for part, (lo, hi), colour in (
                ("core", c.core_range_m, (0, 200, 120) if loaded else (90, 90, 90)),
                ("support", c.support_range_m, (0, 120, 80) if loaded else (60, 60, 60)),
            ):
                band = _polyline_segments(_range_polyline(cl_local, lo, hi))
                lname = f"chunks/{c.chunk_id}/{part}"
                layers.append(
                    Layer(lname, "segments", {"segments": _f32(band, lname), "colour": np.array(colour, np.uint8)},
                          1, 1,
                          bindings={"plan_id": plan.plan_id, "chunk_id": c.chunk_id},
                          labels=[f"chunk {c.chunk_id} {part} [{lo}, {hi}) m"
                                  + ("" if loaded else ", no run loaded")])
                )  # fmt: skip
    if chunk_set is not None:
        _check_chunk_set(chunk_set, manifest, dataset_hash, plan, run_records)
        parents.append(_load_chunk_set(chunk_set).chunk_set_id)

    # ---- TLS / golden gate
    gg_desc = None
    tls_digest = None
    if tls is not None:
        cloud = read_ply(tls)
        _expect_frame(cloud.frame, "TLS_GLOBAL", f"--tls {tls}",
                      "; a LOCAL_METRIC sample is shown with --golden-gate, which binds it to this dataset"
                      if cloud.frame == "LOCAL_METRIC" else "")  # fmt: skip
        tls_digest = sha256_file(tls)
        local = cloud.xyz @ T_local_from_tls.R.T + T_local_from_tls.t  # float64 hop
        check_float32_safe(local, "layer tls (after TLS_GLOBAL -> LOCAL_METRIC)")
        idx, sel = _cap(len(local), max_points)
        shown = local if idx is None else local[idx]
        layers.append(
            Layer("tls", "points",
                  {"points": _f32(shown, "tls"), "colours": np.full((len(shown), 3), (120, 220, 120), np.uint8)},
                  len(local), len(shown), sel,
                  sources=[{"path": str(tls), "sha256": tls_digest}],
                  frame_in="TLS_GLOBAL", transform="T_local_from_tls",
                  labels=["TLS reference (as given)", *_k_of_n(len(shown), len(local), sel)])
        )  # fmt: skip
    if golden_gate is not None:
        gg_desc, gg_layer, gg_verbatim, gg_banner = _golden_gate_layer(
            Path(golden_gate), ds, manifest, max_points
        )
        layers.append(gg_layer)
        verbatim["golden_gate"] = gg_verbatim
        if gg_banner:
            banners.append(gg_banner)

    # ---- verified surface
    surface_pts_local = None
    if surface is not None:
        from minegs.eval.surface.depth import rederive_depth_source
        from minegs.eval.surface.models import check_surface, load_surface

        srec, spoints = load_surface(surface)
        pc = check_surface(srec, spoints, manifest.dataset_id, dataset_hash)
        why = rederive_depth_source(srec, ds)
        surface_pts_local = pc.xyz
        idx, sel = _cap(len(pc), max_points)
        surf_shown = pc.xyz if idx is None else pc.xyz[idx]
        parents.append(srec.surface_id)
        layers.append(
            Layer(f"surfaces/{srec.surface_id}", "points",
                  {"points": _f32(surf_shown, "surface"), "colours": np.full((len(surf_shown), 3), (230, 230, 230), np.uint8)},
                  len(pc), len(surf_shown), sel,
                  sources=[{"path": str(spoints), "sha256": sha256_file(spoints)}],
                  bindings={"surface_id": srec.surface_id},
                  labels=["surface points (verified artifact)", "depth_source re-derived: minegs_render" if why is None else f"depth_source not re-derived: {why}", *_k_of_n(len(surf_shown), len(pc), sel)])
        )  # fmt: skip

    # ---- sections
    section_index: list[dict[str, Any]] = []
    for path in sections:
        layer_list, idx_entry = _section_layers(
            Path(path), ds, manifest, dataset_hash, axis_tls, T_local_from_tls, tls_digest
        )
        layers.extend(layer_list)
        section_index.append(idx_entry)
        parents.append(idx_entry["section_id"])

    # ---- heatmap
    if heatmap_max_m is not None:
        layers.extend(
            _heatmap_layers(
                surface_pts_local, Path(tls), manifest, axis_tls, holdout, heatmap_max_m,
                heatmap_all_chainage, max_points,
            )
        )  # fmt: skip

    scrubber = None
    if cl_local is not None:
        scrubber = Scrubber(cl_local, cl_local.s_start, cl_local.s_end, 0.5, holdout, section_index)

    desc = SceneDescription(
        schema_version=SceneDescription.SCHEMA_VERSION,
        dataset={"dataset_id": manifest.dataset_id, "dataset_hash": dataset_hash},
        display={
            "frame": "LOCAL_METRIC",
            "offset": [0.0, 0.0, 0.0],
            "up": UP_NOTE,
            "point_precision": "float32",
            "splat_covariance_precision": "float16 (viser 1.1.x, fixed)",
        },
        banners=banners,
        legend={"camera_roles": counts, "colours": {k: list(v) for k, v in ROLE_COLOURS.items()}},
        layers=[layer.describe() for layer in layers],
        golden_gate=gg_desc,
        verbatim=verbatim,
        centerline=centerline_desc,
        not_loaded=not_loaded,
        provenance=stamp({"dataset_dir": str(ds)}, parents=parents),
    )
    bad = wording.violations(desc.minegs_strings())
    if bad:  # a bug, not a data problem: minegs itself wrote a forbidden word
        raise AssertionError(f"scene wording outside the whitelist: {bad}")
    return Scene(desc, layers, scrubber, camera_images)


# ---------------------------------------------------------------- golden gate


def _golden_gate_layer(gg: Path, ds: Path, manifest, max_points: int):
    import json

    from minegs.core.pointcloud import read_ply
    from minegs.dataset.golden_gate import REPORT_FILE, TLS_SAMPLE_FILE

    report_path, sample = gg / REPORT_FILE, gg / TLS_SAMPLE_FILE
    if not report_path.is_file():
        raise ContractError(f"{gg}: no {REPORT_FILE}; run `minegs dataset golden-gate` first")
    if not sample.is_file():
        raise ContractError(f"{gg}: no {TLS_SAMPLE_FILE}")
    report = json.loads(report_path.read_text())
    if report.get("dataset_id") != manifest.dataset_id:
        raise ContractError(
            f"{gg} is the golden gate of dataset {report.get('dataset_id')}, not {manifest.dataset_id}"
        )
    want = (report.get("input_hashes") or {}).get("manifest.json")
    if want != sha256_file(ds / "manifest.json"):
        raise ContractError(
            f"{gg} was run on a different manifest.json (the dataset changed since its golden gate)"
        )
    cloud = read_ply(sample)
    _expect_frame(cloud.frame, "LOCAL_METRIC", f"golden-gate sample {sample}")
    digest = sha256_file(sample)
    recorded = report.get("tls_sample_sha256")
    if recorded is not None and recorded != digest:
        raise ContractError(f"{sample} is not the sample its report digested ({recorded[:12]})")
    status = "verified" if recorded is not None else "not digested by its report"
    idx, sel = _cap(len(cloud), max_points)
    shown = cloud.xyz if idx is None else cloud.xyz[idx]
    layer = Layer(
        "golden_gate_sample", "points",
        {"points": _f32(shown, "golden_gate_sample"), "colours": np.full((len(shown), 3), (120, 220, 120), np.uint8)},
        len(cloud), len(shown), sel,
        sources=[{"path": str(sample), "sha256": digest}],
        bindings={"golden_gate_dataset_id": report.get("dataset_id")},
        labels=[f"golden-gate TLS sample ({'sample digest verified' if recorded else 'sample not digested by its report'})", *_k_of_n(len(shown), len(cloud), sel)],
    )  # fmt: skip
    verbatim = {
        "structural_result": report.get("structural_result"),
        "structural_problems": report.get("structural_problems"),
        "real_data_validation_status": report.get("real_data_validation_status"),
    }
    banner = None
    if report.get("structural_result") == "fail":
        banner = (
            "golden-gate structural_result is fail; its own problem list is shown as recorded "
            "by its report"
        )
    return {"sample_digest": status}, layer, verbatim, banner


# ---------------------------------------------------------------- chunk set


def _load_chunk_set(path: str | Path):
    from minegs.chunks.compose import ChunkRunSet

    return ChunkRunSet.load(path)


def _check_chunk_set(path, manifest, dataset_hash, plan, run_records) -> None:
    cs = _load_chunk_set(path)
    if cs.dataset_id != manifest.dataset_id or cs.dataset_hash != dataset_hash:
        raise ContractError(f"chunk set {cs.chunk_set_id} is bound to another dataset")
    if cs.plan_id != plan.plan_id or cs.plan_digest != plan.plan_digest:
        raise ContractError(
            f"chunk set {cs.chunk_set_id} is for plan {cs.plan_id}, not {plan.plan_id}"
        )
    by_id = {e.chunk_id: e for e in cs.chunks}
    for run_dir, rec in run_records:
        cid = (rec.chunk or {}).get("chunk_id")
        entry = by_id.get(cid)
        if entry is None or entry.run_id != rec.run_id:
            raise ContractError(
                f"run {rec.run_id} (chunk {cid}) is not the set's run for that chunk"
            )
        sha = (entry.model or {}).get("sha256")
        if not sha:
            raise ContractError(f"chunk set {cs.chunk_set_id}: chunk {cid} records no model digest")
        if sha != sha256_file(run_dir / rec.final_model):
            raise ContractError(
                f"chunk set {cs.chunk_set_id}: chunk {cid}'s model is not the file in {run_dir}"
            )


# ---------------------------------------------------------------- sections


def _section_layers(path, ds, manifest, dataset_hash, axis_tls, T_local_from_tls, tls_digest):
    from minegs.eval.sections.models import check_section_record, load_section_input

    try:
        rec, _series = load_section_input(path)
    except ContractError:
        raise
    except (ValueError, TypeError, KeyError) as e:  # a JSON that is not a section record at all
        raise ContractError(f"{path}: not a sections record ({type(e).__name__})") from e
    if rec is None:
        raise ContractError(
            f"{path}: a bare section series carries no identity; the viewer shows SectionRecords only"
        )
    check_section_record(rec, manifest.dataset_id, dataset_hash, ds, manifest, axis_tls)
    if rec.source.kind == "raw_cloud" and (
        tls_digest is None or rec.source.point_sha256 != tls_digest
    ):
        raise ContractError(
            f"section {rec.section_id} was cut from a raw cloud ({str(rec.source.point_sha256)[:12]}) "
            "that is not the --tls file in this scene; a raw cloud may be a Gaussian centre dump"
        )
    n = rec.series.angle_bins
    theta = (np.arange(n) + 0.5) / n * 2 * np.pi
    rings, interp_pts, unobserved, deviation = [], [], [], []
    for sec in rec.series.sections:
        T = axis_tls.frame_at(float(sec.chainage_m))
        if not sec.valid:
            unobserved.append(T.t)
            continue
        r = np.array([v if v is not None else np.nan for v in sec.radii_m], np.float64)
        missing = np.isnan(r)
        if missing.any():
            good = ~missing
            r = np.interp(theta, theta[good], r[good], period=2 * np.pi)
        local = np.stack([np.zeros(n), r * np.cos(theta), r * np.sin(theta)], axis=1)
        pts = local @ T.R.T + T.t  # TLS_GLOBAL, float64
        ring = np.vstack([pts, pts[:1]])
        rings.append(_polyline_segments(ring))
        if missing.any():
            interp_pts.append(pts[missing])
        deviation.append(float(np.linalg.norm(np.asarray(sec.center) - T.t)))
    to_local = lambda p: p @ T_local_from_tls.R.T + T_local_from_tls.t  # noqa: E731
    name = f"sections/{rec.section_id}"
    segs = to_local(np.concatenate(rings)) if rings else np.zeros((0, 2, 3))
    out = [
        Layer(name, "segments",
              {"segments": _f32(segs, name), "colour": np.array(SECTION_COLOUR, np.uint8)},
              len(rec.series.sections), len(rings),
              sources=[{"path": str(path)}],
              bindings={"section_id": rec.section_id, "source_kind": rec.source.kind},
              frame_in="TLS_GLOBAL", transform="T_local_from_tls",
              labels=[rec.section_id, f"source {rec.source.kind}",
                      f"interval {rec.series.interval_m} m, thickness {rec.series.thickness_m} m, "
                      f"{rec.series.angle_bins} bins",
                      "derived polygon: per-bin median radius about the reference axis (star-shaped approximation)",
                      "identity-checked; areas as recorded, not re-derived"],
              notes=[f"stored centre vs recomputed: max {max(deviation) if deviation else 0.0:.3f} m (information only)"])
    ]  # fmt: skip
    if interp_pts:
        p = to_local(np.concatenate(interp_pts))
        out.append(
            Layer(f"{name}/interpolated", "points",
                  {"points": _f32(p, name), "colours": np.full((len(p), 3), INTERPOLATED_COLOUR, np.uint8)},
                  len(p), len(p), labels=["interpolated bin"])
        )  # fmt: skip
    if unobserved:
        p = to_local(np.array(unobserved))
        out.append(
            Layer(f"{name}/unobserved", "markers",
                  {"points": _f32(p, name), "colours": np.full((len(p), 3), UNOBSERVED_COLOUR, np.uint8)},
                  len(p), len(p), labels=["unobserved station (no valid section)"])
        )  # fmt: skip
    entry = {
        "name": name,
        "section_id": rec.section_id,
        "chainage": np.array([s.chainage_m for s in rec.series.sections], np.float64),
        "valid": [s.valid for s in rec.series.sections],
        "empty_bins": [s.empty_bins for s in rec.series.sections],
        "area_m2": [s.area_m2 for s in rec.series.sections],
    }
    return out, entry


# ---------------------------------------------------------------- heatmap


def _heatmap_layers(
    surface_local, tls_path, manifest, axis_tls, holdout, max_m, all_chainage, max_points
):
    from minegs.core.pointcloud import read_ply
    from minegs.eval.geometry.metrics import nn_distances
    from minegs.viz.overlay import colormap_turbo_like

    T_tls_from_local = manifest.T_tls_from_local
    surf_tls = surface_local @ T_tls_from_local.R.T + T_tls_from_local.t
    tls_pts = read_ply(tls_path).xyz
    labels_extra: list[str] = []
    if not all_chainage:
        if not holdout:
            raise ContractError(
                "no holdout is declared, so the heatmap has no default region; pass "
                "--heatmap-all-chainage to colour the whole tunnel (it includes trained geometry)"
            )

        def keep(p):
            # the geometry gate's region rule: project on the TLS_GLOBAL axis, keep holdout chainage
            s, _ = axis_tls.project(p)
            m = np.zeros(len(s), bool)
            for lo, hi in holdout:
                m |= (s >= lo) & (s <= hi)
            return m

        surf_tls, tls_pts = surf_tls[keep(surf_tls)], tls_pts[keep(tls_pts)]
        labels_extra.append("holdout chainage only")
    else:
        labels_extra.append("includes trained geometry")
    out = []
    T_local_from_tls = manifest.T_local_from_tls
    for name, query, ref, what in (
        (
            "heatmap/surface_to_tls",
            surf_tls,
            tls_pts,
            "distance from each surface point to the TLS",
        ),
        (
            "heatmap/tls_to_surface",
            tls_pts,
            surf_tls,
            "distance from each TLS point to the surface",
        ),
    ):
        if not len(query) or not len(ref):
            raise ContractError(f"{name}: no points in the heatmap region")
        idx, sel = _cap(len(query), max_points)
        q = query if idx is None else query[idx]
        d = nn_distances(q, ref, max_dist=max_m)  # reference is always complete
        beyond = ~np.isfinite(d)
        colours = colormap_turbo_like(np.where(beyond, 1.0, d / max_m))
        colours[beyond] = BEYOND_COLOUR
        local = q @ T_local_from_tls.R.T + T_local_from_tls.t
        out.append(
            Layer(name, "points", {"points": _f32(local, name), "colours": colours},
                  len(query), len(q), sel, frame_in="TLS_GLOBAL", transform="T_local_from_tls",
                  labels=[what, f"colour scale 0..{max_m} m; beyond scale: {int(beyond.sum())} point(s)", "view-time recomputation from verified inputs; not the GeometryReport; no claim", *labels_extra, *_k_of_n(len(q), len(query), sel)])
        )  # fmt: skip
    return out


__all__ = ["Layer", "Scene", "SceneDescription", "Scrubber", "build_scene", "load_bound_run"]
