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

import re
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
INTERPOLATED_COLOUR = (160, 0, 255)
BEYOND_COLOUR = (255, 0, 255)
HIGHLIGHT_COLOUR = (255, 255, 255)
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

    #: Fields whose strings are copied from inputs (ids, hashes, paths, values filled into a
    #: label template). Everything else in the description is minegs's own text and is guarded.
    INPUT_FIELDS: ClassVar[frozenset[str]] = frozenset({"verbatim", "dataset", "provenance"})
    LAYER_INPUT_KEYS: ClassVar[frozenset[str]] = frozenset(
        {"name", "values", "sources", "bindings"}
    )

    def minegs_strings(self) -> list[str]:
        """Every string (keys and values) minegs authored here: the wording guard's input.

        Input-derived strings are kept apart and not checked (§5.3.4): ``verbatim``, ``dataset``,
        ``provenance``, and each layer's filled ``name``, ``values``, ``sources``, ``bindings``.
        Layer names and labels are checked as templates (``runs/{run_id}``), before any input
        value is filled in, so a run or profile named "after-fix" is shown, not refused.
        """
        out: list[str] = []
        for key, value in self.model_dump(mode="json").items():
            if key in self.INPUT_FIELDS:
                continue
            if key == "layers":
                for layer in value:
                    out += _strings(
                        {k: v for k, v in layer.items() if k not in self.LAYER_INPUT_KEYS}
                    )
                continue
            out.append(key)
            out += _strings(value)
        return out


def _strings(obj: Any) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        return [str(k) for k in obj] + [s for v in obj.values() for s in _strings(v)]
    if isinstance(obj, (list, tuple)):
        return [s for v in obj for s in _strings(v)]
    return []


def fill(template: str, values: dict[str, str]) -> str:
    """A label template with its input values filled in, in one pass over the template only.

    Only ``{key}`` for keys in ``values`` is replaced; a filled value is never scanned again, so
    an input value that itself reads ``{profile}`` is shown as written.
    """
    return re.sub(
        r"\{(\w+)\}",
        lambda m: str(values[m.group(1)]) if m.group(1) in values else m.group(0),
        template,
    )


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
    labels: list[str] = field(default_factory=list)  # templates: "{key}" filled from values
    notes: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)
    values: dict[str, str] = field(default_factory=dict)  # input-derived, never guarded
    name_template: str = ""  # the layer name before values are filled in

    def __post_init__(self) -> None:
        if not self.name_template:
            self.name_template = self.name

    def shown_labels(self) -> list[str]:
        return [fill(t, self.values) for t in self.labels]

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "name_template": self.name_template,
            "values": self.values,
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
    sections: list[dict[str, Any]]  # {name, chainage, valid, empty_bins, area_m2, rings}

    def at(self, s: float) -> dict[str, Any]:
        """Marker position and, per loaded SectionRecord, the nearest station as recorded.

        Nearest is ``min(|chainage - s|)``; a tie goes to the smaller chainage whatever order the
        record lists its stations in. ``ring`` is that station's drawn ring (None if invalid).
        """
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
            i = int(np.lexsort((ch, np.abs(ch - s)))[0])  # by |Δs|, then smaller chainage
            info["sections"].append(
                {
                    "layer": rec["name"],
                    "chainage_m": float(ch[i]),
                    "valid": bool(rec["valid"][i]),
                    "empty_bins": int(rec["empty_bins"][i]),
                    "area_m2": rec["area_m2"][i],
                    "ring": rec["rings"][i],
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


def _require_path(path: str | Path, what: str, kind: str = "any") -> Path:
    p = Path(path)
    if not p.exists():
        raise ContractError(f"{what} {p} does not exist")
    if kind == "file" and not p.is_file():
        raise ContractError(f"{what} {p} is not a file")
    if kind == "dir" and not p.is_dir():
        raise ContractError(f"{what} {p} is not a directory")
    return p


def _frame_comments(path: Path, what: str) -> None:
    """At most one frame label, and only minegs's own (``read_ply`` would take the last of any)."""
    try:
        with open(path, "rb") as f:
            head = f.read(1 << 16)
    except OSError as e:
        raise ContractError(f"{what} {path} cannot be read ({e})") from e
    end = head.find(b"end_header")
    lines = head[: end if end >= 0 else len(head)].decode("ascii", "replace").splitlines()
    frames = [ln.split() for ln in lines if ln.startswith("comment") and "frame=" in ln]
    if len(frames) > 1:
        raise ContractError(f"{what} {path} carries {len(frames)} frame labels; a file has one")
    if frames and (len(frames[0]) != 3 or frames[0][1] != "minegs"):
        raise ContractError(
            f"{what} {path}: frame label {' '.join(frames[0][1:])!r} is not a minegs frame comment"
        )


def _read_ply(path: Path, what: str):
    """``read_ply`` with a malformed file refused (exit 2), never a traceback (exit 1)."""
    from minegs.core.pointcloud import read_ply

    _frame_comments(Path(path), what)
    try:
        return read_ply(path)
    except ContractError:
        raise
    except (ValueError, KeyError, IndexError, TypeError, OSError, UnicodeDecodeError) as e:
        raise ContractError(f"{what} {path} is not a readable PLY ({type(e).__name__}: {e})") from e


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
    # Anchor on the run itself: a point_cloud/ that is a symlink would carry the anchor along
    # with the model it points to, so the directory may not be a link either.
    root = run_dir.resolve() / "point_cloud"
    if (
        (run_dir / "point_cloud").is_symlink()
        or model.is_symlink()
        or not model.resolve().is_relative_to(root)
    ):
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
    import math

    from minegs.core.centerline import Centerline
    from minegs.core.manifest import Manifest
    from minegs.ingest.common import colmap_io
    from minegs.train.runner.base import DATASET_HASH_PATTERNS

    if max_points < 1:
        raise ContractError("--max-points must be at least 1")
    ds = _require_path(dataset_dir, "dataset", "dir")
    for p, what, kind in [(tls, "--tls", "file"), (golden_gate, "--golden-gate", "dir"),
                          (surface, "--surface", "any"), (chunk_plan, "--chunk-plan", "file"),
                          (chunk_set, "--chunk-set", "file")]:  # fmt: skip
        if p is not None:
            _require_path(p, what, kind)
    for p in [*runs]:
        _require_path(p, "--run", "dir")
    for p in [*sections]:
        _require_path(p, "--sections", "file")
    if tls is not None and golden_gate is not None:
        raise ContractError("--tls and --golden-gate both name a TLS layer; give one")
    if chunk_set is not None and chunk_plan is None:
        raise ContractError("--chunk-set needs --chunk-plan (the set is checked against the plan)")
    if heatmap_all_chainage and heatmap_max_m is None:
        raise ContractError("--heatmap-all-chainage needs --heatmap-max-m")
    if heatmap_max_m is not None:
        if not (math.isfinite(heatmap_max_m) and heatmap_max_m > 0):
            raise ContractError("--heatmap-max-m must be a finite positive number of metres")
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
    verbatim: dict[str, Any] = {"dataset_dir": str(ds.resolve()), "paths": {}}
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
        try:
            cl = Centerline.from_csv(cl_path, manifest.centerline.frame, manifest.centerline.source)
        except ContractError:
            raise
        except (ValueError, KeyError, IndexError, TypeError, UnicodeDecodeError) as e:
            raise ContractError(
                f"centerline {cl_path} is not readable ({type(e).__name__}: {e})"
            ) from e
        if manifest.centerline.frame == "TLS_GLOBAL":
            axis_tls, cl_local = cl, cl.transformed(T_local_from_tls, "LOCAL_METRIC")
        else:
            axis_tls, cl_local = cl.transformed(manifest.T_tls_from_local, "TLS_GLOBAL"), cl
        centerline_desc.update(frame=manifest.centerline.frame)
        verbatim["paths"]["centerline"] = manifest.centerline.file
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
        init = _read_ply(init_path, "init points")
        _expect_frame(init.frame, "LOCAL_METRIC", f"init points {manifest.initialization.file}",
                      "; pass --no-init to view without them")  # fmt: skip
        check_float32_safe(init.xyz, "layer init")  # the whole layer, not the capped subset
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
    seen_runs: dict[str, Path] = {}
    for run_dir in runs:
        rec, gs = load_bound_run(run_dir, manifest, dataset_hash)
        if rec.run_id in seen_runs:
            raise ContractError(
                f"run {rec.run_id} is given twice ({seen_runs[rec.run_id]}, {run_dir}); one run "
                "is one layer"
            )
        seen_runs[rec.run_id] = Path(run_dir)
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
        name = f"runs/{rec.run_id}"
        check_float32_safe(gs.xyz, f"layer {name}")  # the whole model, not the capped subset
        idx, sel = _cap(len(gs), max_points)
        take = slice(None) if idx is None else idx
        values = {"run_id": rec.run_id, "profile": str((rec.profile or {}).get("name"))}
        labels = ["{run_id}", "profile {profile}", SPLAT_LABEL]
        if chunk is not None:
            values.update(chunk_id=str(chunk.get("chunk_id")), plan_id=str(chunk.get("plan_id")),
                          core=str(chunk.get("core_range_m")), support=str(chunk.get("support_range_m")))  # fmt: skip
            labels.append("chunk {chunk_id} of plan {plan_id}, core {core} m, support {support} m")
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
                  labels=labels + _k_of_n(len(gs) if idx is None else len(idx), len(gs), sel),
                  values=values, name_template="runs/{run_id}")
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
                          sources=[{"path": str(chunk_plan), "sha256": sha256_file(chunk_plan)}],
                          bindings={"plan_id": plan.plan_id, "chunk_id": c.chunk_id},
                          labels=["chunk {chunk_id} " + f"{part} [{lo}, {hi}) m"
                                  + ("" if loaded else ", no run loaded")],
                          values={"chunk_id": c.chunk_id},
                          name_template="chunks/{chunk_id}/" + part)
                )  # fmt: skip
    if chunk_set is not None:
        _check_chunk_set(chunk_set, manifest, dataset_hash, plan, run_records)
        parents.append(_load_chunk_set(chunk_set).chunk_set_id)

    # ---- TLS / golden gate
    gg_desc = None
    tls_digest = None
    if tls is not None:
        cloud = _read_ply(Path(tls), "--tls")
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
        check_float32_safe(pc.xyz, "layer surface")  # the whole layer, not the capped subset
        idx, sel = _cap(len(pc), max_points)
        surf_shown = pc.xyz if idx is None else pc.xyz[idx]
        parents.append(srec.surface_id)
        layers.append(
            Layer(f"surfaces/{srec.surface_id}", "points",
                  {"points": _f32(surf_shown, "surface"), "colours": np.full((len(surf_shown), 3), (230, 230, 230), np.uint8)},
                  len(pc), len(surf_shown), sel,
                  sources=[{"path": str(spoints), "sha256": sha256_file(spoints)}],
                  bindings={"surface_id": srec.surface_id},
                  labels=["surface points (verified artifact)", "depth_source re-derived: minegs_render" if why is None else "depth_source not re-derived: {reason}", *_k_of_n(len(surf_shown), len(pc), sel)],
                  values={"surface_id": srec.surface_id, **({} if why is None else {"reason": str(why)})},
                  name_template="surfaces/{surface_id}")
        )  # fmt: skip

    # ---- sections
    section_index: list[dict[str, Any]] = []
    for path in sections:
        layer_list, idx_entry = _section_layers(
            Path(path), ds, manifest, dataset_hash, axis_tls, T_local_from_tls, tls_digest,
            max_points,
        )  # fmt: skip
        layers.extend(layer_list)
        section_index.append(idx_entry)
        parents.append(idx_entry["section_id"])

    # ---- heatmap
    if heatmap_max_m is not None:
        layers.extend(
            _heatmap_layers(
                surface_pts_local, Path(str(tls)), manifest, axis_tls, holdout, heatmap_max_m,
                heatmap_all_chainage, max_points,
                [x for L in layers if L.name == "tls" or L.name.startswith("surfaces/") for x in L.sources],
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
        legend={
            "camera_roles": counts,
            "colours": {k: list(v) for k, v in ROLE_COLOURS.items()},
            "layer_colours": {
                "interpolated section bin": list(INTERPOLATED_COLOUR),
                "unobserved section station": list(UNOBSERVED_COLOUR),
                "heatmap beyond scale": list(BEYOND_COLOUR),
                "nearest section ring (scrubber)": list(HIGHLIGHT_COLOUR),
            },
        },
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

    from minegs.dataset.golden_gate import REPORT_FILE, TLS_SAMPLE_FILE

    report_path, sample = gg / REPORT_FILE, gg / TLS_SAMPLE_FILE
    if not report_path.is_file():
        raise ContractError(f"{gg}: no {REPORT_FILE}; run `minegs dataset golden-gate` first")
    if not sample.is_file():
        raise ContractError(f"{gg}: no {TLS_SAMPLE_FILE}")
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise ContractError(f"{report_path} is not readable JSON ({e})") from e
    if not isinstance(report, dict):
        raise ContractError(f"{report_path}: expected a JSON object")
    if not isinstance(report.get("input_hashes"), dict):
        raise ContractError(f"{report_path}: input_hashes is missing or not an object")
    if not isinstance(report.get("tls_sample_sha256"), (str, type(None))):
        raise ContractError(f"{report_path}: tls_sample_sha256 is not a string")
    if report.get("dataset_id") != manifest.dataset_id:
        raise ContractError(
            f"{gg} is the golden gate of dataset {report.get('dataset_id')}, not {manifest.dataset_id}"
        )
    want = report["input_hashes"].get("manifest.json")
    if want != sha256_file(ds / "manifest.json"):
        raise ContractError(
            f"{gg} was run on a different manifest.json (the dataset changed since its golden gate)"
        )
    cloud = _read_ply(sample, "golden-gate sample")
    _expect_frame(cloud.frame, "LOCAL_METRIC", f"golden-gate sample {sample}")
    check_float32_safe(cloud.xyz, "layer golden_gate_sample")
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


def _section_layers(
    path, ds, manifest, dataset_hash, axis_tls, T_local_from_tls, tls_digest, max_points
):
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
    # check_section_record checks identity only; what is drawn must at least agree with itself
    for sec in rec.series.sections:
        empty = sum(v is None for v in sec.radii_m)
        if sec.valid and empty == len(sec.radii_m):
            raise ContractError(
                f"section {rec.section_id} station {sec.chainage_m}: valid with no observed bin"
            )
        if sec.valid and empty != sec.empty_bins:
            raise ContractError(
                f"section {rec.section_id} station {sec.chainage_m}: {empty} empty radii but "
                f"empty_bins {sec.empty_bins}"
            )
    n = rec.series.angle_bins
    theta = (np.arange(n) + 0.5) / n * 2 * np.pi  # bin centres (eval/sections/sections.py)
    rings, station_rings, interp_pts, unobserved, deviation, turn = [], [], [], [], [], []

    def to_local(p):
        return np.asarray(p, np.float64) @ T_local_from_tls.R.T + T_local_from_tls.t

    for sec in rec.series.sections:
        T = axis_tls.frame_at(float(sec.chainage_m))
        if not sec.valid:
            unobserved.append(T.t)
            station_rings.append(None)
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
        station_rings.append(_f32(_polyline_segments(to_local(ring)), "sections"))
        if missing.any():
            interp_pts.append(pts[missing])
        deviation.append(float(np.linalg.norm(np.asarray(sec.center, np.float64) - T.t)))
        tan = np.asarray(sec.tangent, np.float64)
        norm = float(np.linalg.norm(tan))
        if norm > 0 and np.isfinite(norm):  # a zero or non-finite tangent has no direction
            cosang = float(np.clip(tan @ T.R[:, 0] / norm, -1.0, 1.0))
            turn.append(float(np.degrees(np.arccos(cosang))))
        else:
            turn.append(float("nan"))
    name = f"sections/{rec.section_id}"
    segs = to_local(np.concatenate(rings)) if rings else np.zeros((0, 2, 3))
    source = [{"path": str(path), "sha256": sha256_file(path)}]
    values = {"section_id": rec.section_id}
    out = [
        Layer(name, "segments",
              {"segments": _f32(segs, name), "colour": np.array(SECTION_COLOUR, np.uint8)},
              len(rec.series.sections), len(rings),
              sources=source,
              bindings={"section_id": rec.section_id, "source_kind": rec.source.kind},
              frame_in="TLS_GLOBAL", transform="T_local_from_tls",
              labels=["{section_id}", f"source {rec.source.kind}",
                      f"interval {rec.series.interval_m} m, thickness {rec.series.thickness_m} m, "
                      f"{rec.series.angle_bins} bins",
                      "derived polygon: per-bin median radius about the reference axis (star-shaped approximation)",
                      "identity-checked; areas as recorded, not re-derived"],
              notes=[f"stored centre vs recomputed: max {max(deviation) if deviation else 0.0:.3f} m, "
                     "stored tangent vs recomputed: "
                     + (f"max {np.nanmax(turn):.2f} deg" if turn and not np.isnan(turn).all() else "undefined")
                     + (", some stored tangents undefined (zero length)" if np.isnan(turn).any() else "")
                     + " "
                     "(information only)"],
              values=values, name_template="sections/{section_id}")
    ]  # fmt: skip
    if interp_pts:
        p = to_local(np.concatenate(interp_pts))
        idx, sel = _cap(len(p), max_points)
        q = p if idx is None else p[idx]
        out.append(
            Layer(f"{name}/interpolated", "points",
                  {"points": _f32(q, name), "colours": np.full((len(q), 3), INTERPOLATED_COLOUR, np.uint8)},
                  len(p), len(q), sel, sources=source,
                  labels=["interpolated bin", *_k_of_n(len(q), len(p), sel)],
                  values=values, name_template="sections/{section_id}/interpolated")
        )  # fmt: skip
    if unobserved:
        p = to_local(np.array(unobserved))
        out.append(
            Layer(f"{name}/unobserved", "markers",
                  {"points": _f32(p, name), "colours": np.full((len(p), 3), UNOBSERVED_COLOUR, np.uint8)},
                  len(p), len(p), sources=source, labels=["unobserved station (no valid section)"],
                  values=values, name_template="sections/{section_id}/unobserved")
        )  # fmt: skip
    entry = {
        "name": name,
        "section_id": rec.section_id,
        "chainage": np.array([s.chainage_m for s in rec.series.sections], np.float64),
        "valid": [s.valid for s in rec.series.sections],
        "empty_bins": [s.empty_bins for s in rec.series.sections],
        "area_m2": [s.area_m2 for s in rec.series.sections],
        "rings": station_rings,
    }
    return out, entry


# ---------------------------------------------------------------- heatmap


def _heatmap_layers(
    surface_local,
    tls_path,
    manifest,
    axis_tls,
    holdout,
    max_m,
    all_chainage,
    max_points,
    sources,
):
    from minegs.eval.geometry.metrics import nn_distances
    from minegs.viz.overlay import colormap_turbo_like

    T_tls_from_local = manifest.T_tls_from_local
    surf_tls = surface_local @ T_tls_from_local.R.T + T_tls_from_local.t
    tls_pts = _read_ply(tls_path, "--tls").xyz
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
                  len(query), len(q), sel, sources=sources, frame_in="TLS_GLOBAL", transform="T_local_from_tls",
                  meta={"distances_m": d, "reference_count": len(ref)},
                  labels=[what, f"colour scale 0..{max_m} m; beyond scale: {int(beyond.sum())} point(s)", "view-time recomputation from verified inputs; not the GeometryReport; no claim", *labels_extra, *_k_of_n(len(q), len(query), sel)])
        )  # fmt: skip
    return out


__all__ = ["Layer", "Scene", "SceneDescription", "Scrubber", "build_scene", "load_bound_run"]
