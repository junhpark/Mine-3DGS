"""Materialized epoch pairs for the Phase 7 loader and pipeline tests (docs/PHASE7_CONTRACT.md §9, §10).

Where ``change_pair_scene`` writes ``EpochSide`` values by hand for the pure judgement, this
module builds real epochs through the real builder: two synthetic staging trees
(``core.synthetic_staging``) with **different seeds**, each materialized by ``build_dataset`` with
its own ``DatasetBuildConfig.capture_epoch``, both with the explicit Matterport-like
``R_e57cam_from_cam`` (a calibration is bound to the digest of the source it measured, and the
two placeholder E57 digests differ by seed, §10), and both given **one** supplied ``TLS_GLOBAL``
centerline file, so the axis digests agree because the input did (AD-6).

The base pair goes through the whole e2e chain the way ``tests/test_e2e.py`` drives it —
``Workflow.execute`` with a stand-in trainer and the z-buffering ``TunnelDepthRenderer`` from
``tests/video_survey.py`` bound late to each dataset's LOCAL origin — so the surface, its run and
its e2e report are real artifacts on disk, and the surface section record is claim-capable
(``minegs_render``). The e2e SECTIONS_VOLUME stage also cuts the held-out TLS cloud on the same
grid; that ``raw_cloud`` record is each epoch's raw-cloud section (and reference section).

**Synthetic-only assumption (§10).** Both trees are generated in the same SOURCE frame
(``SOURCE_OFFSET`` and a seed-independent centerline), and both builds declare that frame to be
``TLS_GLOBAL`` (epoch A ``explicit_identity``, epoch B ``explicit_transform`` with the identity
matrix, so B also exercises a non-null ``config.source_frame.T_tls_from_source``). That shared
frame is a property of this generator, not frame evidence about any real survey pair.

Layout of the declared ranges (chainage 0..60 m, stations every 12 m from 6 m):

* holdout ``[20, 40]`` covers the change range ``[24, 28]`` and the stability range ``[32, 36]``
  slab by slab (t = 0.5 m);
* the datum support ``[4, 14]`` lies outside the holdout, change and stability ranges, where the
  leak-free init points are.

Everything is built once per session and cached here keyed by the session's base temp
directory, because a fixture function imported into several test modules is a separate fixture
in each of them. Tests that tamper with an artifact copy it first (``copy_dataset``,
``fresh_surface_chain``) and never edit the cached epochs.

**Other scenes (G1, §10).** An ``EpochPlan`` may carry ``staging``: ``StagingSpec`` fields over
``STAGING_KW`` (G1a's curvature 0 / grade 0 / noise 0 and its ``wall_changes``). Its staging
tree is cached by seed *and* scene, and its supplied axis file by the fields
``make_centerline`` reads (``AXIS_FIELDS``), so two plans with the same geometry share one axis
file whatever their seeds, noise or patches. An empty ``staging`` is the C2 base scene above,
built and cached exactly as before.
"""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from minegs.core.synthetic_staging import MATTERPORT_LIKE, StagingResult, StagingSpec

#: Small and fast: five stations, 64 px cube faces.
STAGING_KW: dict[str, Any] = {
    "length_m": 60.0,
    "station_spacing_m": 12.0,
    "points_per_m": 3000,
    "image_size": 64,
}
HOLDOUT_M = (20.0, 40.0)
CHANGE_M = (24.0, 28.0)
STABILITY_M = (32.0, 36.0)
SUPPORT_M = (4.0, 14.0)
GRID: dict[str, Any] = {"interval_m": 1.0, "thickness_m": 0.5, "angle_bins": 72}
#: Every depth pixel back-projected: at 64 px a slab between two stations is about one pixel
#: wide in the forward face, and every other pixel leaves it under-sampled.
E2E_STRIDE = 1
DECLARATION = {
    "statement": "both synthetic trees share the generator's SOURCE frame (synthetic only, §10)",
    "reference": None,
}
IDENTITY_4X4 = np.eye(4).tolist()


#: The ``StagingSpec`` fields ``make_centerline`` reads: plans whose scenes agree on these (over
#: ``STAGING_KW``) are given one supplied axis file.
AXIS_FIELDS = ("length_m", "curvature_deg_per_m", "grade")


@dataclass(frozen=True)
class EpochPlan:
    seed: int
    dataset_id: str
    epoch_id: str | None
    date: str | None
    #: ``explicit_identity`` or ``explicit_transform`` (with ``T_tls_from_source``).
    source_frame: dict[str, Any]
    #: ``StagingSpec`` fields over ``STAGING_KW`` (e.g. G1a's scene and ``wall_changes``).
    #: Empty: the C2 base scene.
    staging: dict[str, Any] = field(default_factory=dict)


PLAN_A = EpochPlan(
    seed=0,
    dataset_id="chg_tunnel_ep1",
    epoch_id="ep1",
    date="2026-01-01",
    source_frame={"mode": "explicit_identity", "note": "synthetic survey frame (§10)"},
)
PLAN_B = EpochPlan(
    seed=1,
    dataset_id="chg_tunnel_ep2",
    epoch_id="ep2",
    date="2026-03-01",
    source_frame={
        "mode": "explicit_transform",
        "T_tls_from_source": IDENTITY_4X4,
        "note": "the same synthetic survey frame, declared as a transform (§10)",
    },
)


@dataclass(frozen=True)
class EpochBuild:
    """One materialized epoch and the artifacts a spec can name for it."""

    role: str
    plan: EpochPlan
    staging: StagingResult
    build_config: Path
    dataset_dir: Path
    #: The staging scan cloud as a TLS_GLOBAL f8 PLY: the raw cloud and the TLS reference.
    tls_ply: Path
    #: ``raw_cloud`` SectionRecord cut from ``tls_ply`` on ``GRID`` over the whole axis.
    raw_sections: Path
    # ---- the e2e surface chain (None for raw-cloud-only builds)
    run_dir: Path | None = None
    surface_dir: Path | None = None
    surface_sections: Path | None = None
    e2e_report: Path | None = None


@dataclass(frozen=True)
class EpochPair:
    #: The one supplied TLS_GLOBAL axis file both builds were given.
    centerline_file: Path
    a: EpochBuild
    b: EpochBuild


@dataclass(frozen=True)
class SurfaceChain:
    """A run → depth → surface → surface sections chain made fresh for one test to tamper with."""

    run_dir: Path
    depth_dir: Path
    surface_dir: Path
    sections: Path
    run_id: str


_CACHE: dict[tuple[str, str], Any] = {}


def _cached(factory: pytest.TempPathFactory, key: str, make: Callable[[], Any]) -> Any:
    k = (str(factory.getbasetemp()), key)
    if k not in _CACHE:
        _CACHE[k] = make()
    return _CACHE[k]


# ---------------------------------------------------------------- building blocks


def _scene_key(scene: dict[str, Any]) -> str:
    return repr(sorted(scene.items()))


def staging_tree(factory: pytest.TempPathFactory, seed: int, **scene: Any) -> StagingResult:
    """A synthetic staging tree for *seed* (and *scene*: ``StagingSpec`` fields over
    ``STAGING_KW``), built once per session."""
    from minegs.core.synthetic_staging import generate_staging

    def make() -> StagingResult:
        root = factory.mktemp(f"chg_stg{seed}")
        return generate_staging(root, StagingSpec(seed=seed, **{**STAGING_KW, **scene}))

    key = f"staging{seed}" if not scene else f"staging{seed}:{_scene_key(scene)}"
    return _cached(factory, key, make)


def shared_centerline(factory: pytest.TempPathFactory, scene: dict[str, Any] | None = None) -> Path:
    """The one supplied TLS_GLOBAL axis file of a scene's geometry.

    The generator's centerline is seed-independent and depends on ``AXIS_FIELDS`` only (§10:
    ``make_centerline``), so it is written straight from ``make_centerline`` for a scene that
    changes any of them, and from the seed-0 base tree for the C2 base scene (as before).
    """
    from minegs.core.synthetic_staging import make_centerline

    geometry = {k: v for k, v in (scene or {}).items() if k in AXIS_FIELDS}
    if not geometry:

        def make() -> Path:
            path = factory.mktemp("chg_axis") / "centerline_tls_global.csv"
            staging_tree(factory, 0).centerline_source.to_csv(path)
            return path

        return _cached(factory, "axis", make)

    def make_scene_axis() -> Path:
        path = factory.mktemp("chg_axis") / "centerline_tls_global.csv"
        make_centerline(StagingSpec(**{**STAGING_KW, **geometry})).to_csv(path)
        return path

    return _cached(factory, f"axis:{_scene_key(geometry)}", make_scene_axis)


def tls_ply(
    staging: StagingResult, path: Path, tls_from_source: list[list[float]] | None = None
) -> Path:
    """The staging scan cloud as TLS_GLOBAL float64 (SOURCE is TLS_GLOBAL here, §10).

    *tls_from_source* (a 4x4) writes the cloud in the TLS frame a build *declares* instead: the
    raw cloud of an epoch whose ``explicit_transform`` is not the identity (G1b), so that epoch's
    raw sections live in the same declared frame as its dataset.
    """
    from minegs.core.frames import SE3
    from minegs.core.pointcloud import PointCloud, write_ply

    src = staging.points_source
    if path.is_file():
        return path
    xyz = src.xyz if tls_from_source is None else SE3.from_matrix(tls_from_source).apply(src.xyz)
    # float64: the SOURCE frame carries a UTM-scale offset and float32 would quantise it.
    return write_ply(PointCloud(xyz, rgb=src.rgb, frame="TLS_GLOBAL"), path, xyz_dtype="f8")


def build_config_dict(
    plan: EpochPlan,
    *,
    centerline: dict[str, Any],
    holdout: tuple[float, float] = HOLDOUT_M,
) -> dict[str, Any]:
    cfg: dict[str, Any] = {
        "schema_version": "1.0",
        "dataset_id": plan.dataset_id,
        "source_frame": dict(plan.source_frame),
        "camera": {
            "mode": "e57_pinhole",
            "R_e57cam_from_cam": [list(r) for r in MATTERPORT_LIKE],
        },
        "split": {"test_every": 3},
        "centerline": centerline,
        "geometry_holdout": {"ranges_m": [list(holdout)]},
        "initialization": {"voxel_m": 0.05, "max_points": 120_000, "sparse_max_points": 20_000},
    }
    if plan.epoch_id is not None:
        cfg["capture_epoch"] = {"id": plan.epoch_id, "date": plan.date}
    return cfg


def write_json(path: Path, data: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def edit_json(path: Path, fn: Callable[[dict[str, Any]], None]) -> Path:
    """Tamper with one stored artifact in place (a §9 negative fixture, on a copy)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    fn(data)
    return write_json(path, data)


def copy_dataset(src: Path, dst: Path) -> Path:
    """A byte copy; ``dataset_hash`` is over relative paths, so the copy hashes the same."""
    shutil.copytree(src, dst)
    return dst


def cut_sections(
    dataset_dir: Path,
    cloud: Path,
    out: Path,
    *,
    surface: bool = False,
    grid: dict[str, Any] | None = None,
) -> Path:
    """Cut a SectionRecord on ``GRID`` over the whole axis: raw cloud PLY or surface artifact.

    *grid* replaces any of ``GRID``'s keys, and may add ``start_m``/``end_m`` (a grid-identity
    negative fixture).
    """
    from minegs.core.pointcloud import read_ply
    from minegs.eval.geometry.evaluate import load_dataset_and_centerline, to_tls
    from minegs.eval.sections import build_section_record, section_source
    from minegs.eval.surface.models import check_surface, load_surface

    manifest, centerline = load_dataset_and_centerline(dataset_dir)
    if surface:
        from minegs.core.provenance import sha256_tree
        from minegs.train.runner.base import DATASET_HASH_PATTERNS

        rec, points = load_surface(cloud)
        pc = check_surface(
            rec, points, manifest.dataset_id, sha256_tree(dataset_dir, DATASET_HASH_PATTERNS)
        )
        src = section_source(rec, cloud)
        xyz = to_tls(pc, manifest).xyz
    else:
        src = section_source(None, cloud)
        xyz = read_ply(cloud).xyz
    record = build_section_record(
        xyz, src, dataset_dir, manifest, centerline, **{**GRID, **(grid or {})}
    )
    record.save(out)
    return out


# ---------------------------------------------------------------- e2e surface chain


def _stand_in_trainer(run_cfg, runner_cfg):
    """A run the real validators accept, minted without a GPU (as ``tests/test_e2e.py``)."""
    from test_depth_render import make_run

    run_dir = Path(run_cfg.run_dir)
    make_run(Path(run_cfg.dataset_dir), run_dir, run_id=run_dir.name)
    return run_dir


def tunnel_renderer(tls_xyz: np.ndarray, dataset_dir: Callable[[], Path]):
    """``TunnelDepthRenderer`` over the TLS cloud, moved into the dataset's LOCAL frame late.

    The LOCAL origin is decided by the dataset build, which has not run when the workflow starts
    (``tests/test_phase3_gate.py`` precedent).
    """
    from video_survey import TunnelDepthRenderer

    class _Late(TunnelDepthRenderer):
        def __init__(self) -> None:
            super().__init__(np.zeros((0, 3)))

        def render(self, checkpoint, cameras, images, expected_step=None):
            from minegs.core.manifest import Manifest

            m = Manifest.load_dataset(dataset_dir(), strict_layout=False)
            self.points = tls_xyz - np.asarray(m.T_tls_from_local.t)
            return super().render(checkpoint, cameras, images, expected_step)

    return _Late()


def _e2e_epoch(factory: pytest.TempPathFactory, role: str, plan: EpochPlan) -> EpochBuild:
    from minegs.e2e.models import Stage
    from minegs.e2e.runner import E2EConfig, Workflow
    from minegs.e2e.stages import default_specs

    staging = staging_tree(factory, plan.seed, **plan.staging)
    root = factory.mktemp(f"chg_e2e_{role}")
    axis = shared_centerline(factory, plan.staging)
    cfg_path = write_json(
        root / "build_config.json",
        build_config_dict(plan, centerline={"file": str(axis), "frame": "TLS_GLOBAL"}),
    )
    ply = tls_ply(staging, root / "tls_full.ply")
    cfg = E2EConfig(
        staging_dir=str(staging.staging_dir),
        build_config=str(cfg_path),
        dataset_dir=str(root / "dataset"),
        tls_reference_ply=str(ply),
        stride=E2E_STRIDE,
        max_dist_m=1.0,
        **GRID,
    )
    wf = Workflow(root / "wf", cfg)
    state = wf.execute(
        default_specs(),
        through=Stage.REPORT,
        trainer=_stand_in_trainer,
        renderer=tunnel_renderer(
            staging.points_source.xyz,
            lambda: Path(wf.state.stages[Stage.DATASET].outputs["dataset_dir"]),
        ),
    )
    out = {s: dict(state.stages[s].outputs) for s in Stage}
    return EpochBuild(
        role=role,
        plan=plan,
        staging=staging,
        build_config=cfg_path,
        dataset_dir=Path(out[Stage.DATASET]["dataset_dir"]),
        tls_ply=ply,
        raw_sections=Path(out[Stage.SECTIONS_VOLUME]["sections_reference_path"]),
        run_dir=Path(out[Stage.TRAIN]["run_dir"]),
        surface_dir=Path(out[Stage.SURFACE]["surface_dir"]),
        surface_sections=Path(out[Stage.SECTIONS_VOLUME]["sections_predicted_path"]),
        e2e_report=Path(out[Stage.REPORT]["report_json_path"]),
    )


def epoch_pair(factory: pytest.TempPathFactory) -> EpochPair:
    """The base pair: A (seed 0, ep1, 2026-01-01) and B (seed 1, ep2, 2026-03-01), e2e-built."""

    def make() -> EpochPair:
        a = _e2e_epoch(factory, "a", PLAN_A)
        b = _e2e_epoch(factory, "b", PLAN_B)
        return EpochPair(centerline_file=shared_centerline(factory), a=a, b=b)

    return _cached(factory, "pair", make)


def build_raw_epoch(
    factory: pytest.TempPathFactory,
    root: Path,
    plan: EpochPlan,
    *,
    centerline: dict[str, Any] | None = None,
    overwrite: bool = False,
    tls_from_source: list[list[float]] | None = None,
    **config: Any,
) -> EpochBuild:
    """Materialize *plan*'s staging tree into ``root/dataset`` with ``build_dataset`` (no run),
    and cut its raw-cloud section record. Not cached: for a test that rebuilds or edits it.

    *centerline* defaults to the supplied axis file of the plan's scene; *config* replaces
    top-level build config keys (e.g. ``initialization``, ``local_metric``). *overwrite*
    rebuilds an existing ``root/dataset`` in place — a rebuild after a record was written is how
    a stale hash happens (§5.1-8). *tls_from_source* writes the raw cloud in that declared TLS
    frame (``tls_ply``); by default it is the staging cloud as it is.
    """
    from minegs.dataset.build_config import DatasetBuildConfig
    from minegs.dataset.materialize import build_dataset

    staging = staging_tree(factory, plan.seed, **plan.staging)
    cl = centerline or {
        "file": str(shared_centerline(factory, plan.staging)),
        "frame": "TLS_GLOBAL",
    }
    cfg_dict = {**build_config_dict(plan, centerline=cl), **config}
    cfg_path = write_json(root / "build_config.json", cfg_dict)
    cfg = DatasetBuildConfig.from_dict(json.loads(cfg_path.read_text(encoding="utf-8")))
    ds = build_dataset(
        staging.staging_dir, root / "dataset", cfg, overwrite=overwrite, config_path=cfg_path
    )
    ply = tls_ply(staging, root / "tls_full.ply", tls_from_source)
    sections = cut_sections(ds.dataset_dir, ply, root / "sections_raw.json")
    return EpochBuild(
        role=plan.epoch_id or "x",
        plan=plan,
        staging=staging,
        build_config=cfg_path,
        dataset_dir=Path(ds.dataset_dir),
        tls_ply=ply,
        raw_sections=sections,
    )


def raw_epoch(
    factory: pytest.TempPathFactory,
    key: str,
    plan: EpochPlan,
    *,
    centerline: dict[str, Any] | None = None,
    tls_from_source: list[list[float]] | None = None,
    **config: Any,
) -> EpochBuild:
    """A raw-cloud-only epoch built with ``build_dataset`` (no run), cached by *key*.

    *centerline* defaults to the supplied axis file of the plan's scene; *tls_from_source* and
    *config* are ``build_raw_epoch``'s. The caller keeps *key* unique per build.
    """

    def make() -> EpochBuild:
        build = build_raw_epoch(
            factory,
            factory.mktemp(f"chg_{key}"),
            plan,
            centerline=centerline,
            tls_from_source=tls_from_source,
            **config,
        )
        return EpochBuild(**{**build.__dict__, "role": key})

    return _cached(factory, f"raw_{key}", make)


def masked_tls_cloud(
    epoch: EpochBuild, path: Path, drop_m: list[tuple[float, float]]
) -> tuple[Path, np.ndarray]:
    """*epoch*'s scan with every point whose chainage lies in a *drop_m* range removed.

    Written as a TLS_GLOBAL f8 PLY at *path* (a raw cloud to cut) and returned as an array (a
    cloud for the depth renderer). Chainage is the staging centerline's projection, the axis the
    shared supplied file was written from; a dropped range is kept wider than the slab it is meant
    to empty, so the 4-decimal CSV rounding of that axis cannot move a slab back into points.
    """
    from minegs.core.pointcloud import PointCloud, write_ply

    src = epoch.staging.points_source
    s, _ = epoch.staging.centerline_source.project(src.xyz)
    keep = np.ones(len(s), dtype=bool)
    for lo, hi in drop_m:
        keep &= ~((s >= lo) & (s <= hi))
    xyz = np.asarray(src.xyz[keep], dtype=np.float64)
    rgb = None if src.rgb is None else src.rgb[keep]
    write_ply(PointCloud(xyz, rgb=rgb, frame="TLS_GLOBAL"), path, xyz_dtype="f8")
    return path, xyz


def gpu_runtime() -> dict[str, Any]:
    """The ``RunRecord.runtime`` a run records when a GPU ran the pinned upstream trainer, so
    ``real_gpu_evidence`` is true — the one ``tests/test_phase4_compare.py`` defines (imported as
    ``tests/test_phase5_compose.py`` does). For a test of how that flag is read; no GPU ran."""
    from test_phase4_compare import _gpu_runtime

    return _gpu_runtime()


#: TEST-ONLY frame gate values (§10 G1b: test-only thresholds live in test code, never in the
#: product tree). Not a PO freeze and not a proposal: loose enough that the synthetic base pair,
#: whose datum p90 is a few centimetres, passes, so a test can move one statistic across them.
TEST_FRAME_GATE: dict[str, Any] = {
    "datum_max_p90_m": 1.0,
    "datum_max_rmse_m": 1.0,
    "datum_min_points_per_epoch": 100,
}


def write_thresholds(
    path: Path,
    *,
    calibration_raw: list[str] | None = None,
    calibration_hashes: list[str] | None = None,
    frame_gate: dict[str, Any] | None = None,
    thresholds_id: str = "test_only_thresholds",
) -> Path:
    """A test-only ``ChangeThresholds`` file. The default calibration names a pair no epoch here
    belongs to (digests no build produces)."""
    return write_json(
        path,
        {
            "schema_version": "1.0",
            "thresholds_id": thresholds_id,
            "frame_gate": dict(frame_gate or TEST_FRAME_GATE),
            "significance": None,
            "calibration": {
                "change_ids": ["change_test_only_calibration"],
                "dataset_hashes": list(calibration_hashes or []),
                "raw_asset_sha256": list(calibration_raw or ["0" * 64]),
            },
            "decision_ref": "test only: no ARCHITECTURE §14 entry, not a PO freeze",
            "frozen_at": "test only",
        },
    )


def fresh_surface_chain(
    epoch: EpochBuild,
    root: Path,
    run_id: str = "run_fresh",
    *,
    tls_xyz: np.ndarray | None = None,
    run: dict[str, Any] | None = None,
) -> SurfaceChain:
    """A new run, depth, surface and surface section record over *epoch*'s (unchanged) dataset.

    For tests that tamper with ``run.json``, the run directory or the surface: the cached e2e
    chain is never edited. *tls_xyz* is the TLS_GLOBAL cloud the depth renderer z-buffers
    (default: the epoch's whole scan); a cloud with a stretch of wall removed renders a surface
    with nothing there, so the sections cut from it are genuinely invalid at those stations.
    *run* sets ``RunRecord`` fields of the minted run (``make_run`` → ``RunRecord.save``, before
    the depth is rendered from it), for a test that reads a compute identity back.
    """
    from minegs.eval.surface.depth import build_depth_surface
    from minegs.eval.surface.render import render_depths

    from test_depth_render import make_run

    ds = epoch.dataset_dir
    run_dir = root / "runs" / run_id
    make_run(ds, run_dir, run_id=run_id, **(run or {}))
    depth_dir = root / "depth"
    render_depths(
        run_dir,
        ds,
        depth_dir,
        renderer=tunnel_renderer(
            epoch.staging.points_source.xyz if tls_xyz is None else tls_xyz, lambda: ds
        ),
    )
    _, surface_dir = build_depth_surface(
        depth_dir, ds, run_dir, root / "surface", stride=E2E_STRIDE
    )
    sections = cut_sections(ds, Path(surface_dir), root / "sections_surface.json", surface=True)
    return SurfaceChain(run_dir, depth_dir, Path(surface_dir), sections, run_id)


# ---------------------------------------------------------------- the spec


def _rel(path: Path | str | None, base: Path, relative: bool) -> str | None:
    if path is None:
        return None
    if not relative:
        return str(path)
    return os.path.relpath(Path(path), base)


def epoch_input(
    epoch: EpochBuild,
    kind: str = "surface",
    *,
    reference: bool = False,
    e2e_report: bool | Path | None = None,
    **over: Any,
) -> dict[str, Any]:
    """An ``EpochInput`` mapping for *epoch* (absolute paths; ``write_spec`` relativises them).

    *kind* picks the section record, ``"surface"`` or ``"raw"``; *reference* names the raw-cloud
    record as ``reference_sections``; *e2e_report* ``True`` names the epoch's e2e report (the
    default for surface sections), a path names that file, ``False`` names none. *over* replaces
    any key (``dataset_dir``, ``sections``, ``expected_epoch_id``, ...).
    """
    if kind not in ("surface", "raw"):
        raise ValueError(f"kind is 'surface' or 'raw', got {kind!r}")
    sec = epoch.surface_sections if kind == "surface" else epoch.raw_sections
    if e2e_report is None:
        e2e_report = kind == "surface"
    report = epoch.e2e_report if e2e_report is True else (e2e_report or None)
    d: dict[str, Any] = {
        "dataset_dir": str(epoch.dataset_dir),
        "expected_dataset_id": epoch.plan.dataset_id,
        "expected_epoch_id": epoch.plan.epoch_id,
        "sections": None if sec is None else str(sec),
        "reference_sections": str(epoch.raw_sections) if reference else None,
        "e2e_report": None if report is None else str(report),
    }
    d.update(over)
    return d


def tampered_epoch(
    epoch: EpochBuild,
    root: Path,
    *,
    manifest: Callable[[dict[str, Any]], None] | None = None,
    build_config: Callable[[dict[str, Any]], None] | None = None,
    recut: bool = True,
) -> dict[str, Any]:
    """An ``EpochInput`` over a copy of *epoch*'s dataset with ``manifest.json`` and/or
    ``build_config.json`` edited (§9's own fixtures).

    ``manifest.json`` is inside the dataset hash, so a raw-cloud section is cut again against
    the edited copy when *recut* (§9: a section cut before the edit is refused at
    ``check_section_record``'s dataset hash, which ``recut=False`` keeps). ``build_config.json``
    is outside the hash, so its edit leaves every section valid.
    """
    ds = copy_dataset(epoch.dataset_dir, root / "dataset")
    if manifest is not None:
        edit_json(ds / "manifest.json", manifest)
    if build_config is not None:
        edit_json(ds / "build_config.json", build_config)
    sections = cut_sections(ds, epoch.tls_ply, root / "sections_raw.json") if recut else None
    return epoch_input(
        epoch,
        "raw",
        dataset_dir=str(ds),
        sections=str(sections if sections is not None else epoch.raw_sections),
    )


def spec_dict(
    epoch_a: dict[str, Any],
    epoch_b: dict[str, Any],
    *,
    change_ranges: list[dict[str, Any]] | None = None,
    stability_ranges_m: list[tuple[float, float]] | None = None,
    datum_support_ranges_m: list[tuple[float, float]] | None = None,
    thresholds: str | None = None,
    spec_id: str = "chg_spec",
) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "spec_id": spec_id,
        "declared_at": "2026-03-02T09:00:00+09:00",
        "epoch_a": epoch_a,
        "epoch_b": epoch_b,
        "change_ranges": change_ranges
        if change_ranges is not None
        else [
            {
                "range_id": "patch",
                "range_m": list(CHANGE_M),
                "intent": "excavation",
                "expected_direction": "increase",
            }
        ],
        "stability_ranges_m": [
            list(r)
            for r in (stability_ranges_m if stability_ranges_m is not None else [STABILITY_M])
        ],
        "datum_support_ranges_m": [
            list(r)
            for r in (datum_support_ranges_m if datum_support_ranges_m is not None else [SUPPORT_M])
        ],
        "datum_declaration": dict(DECLARATION),
        "thresholds": thresholds,
    }


_PATH_KEYS = ("dataset_dir", "sections", "reference_sections", "e2e_report")


def write_spec(path: Path, spec: dict[str, Any], *, relative: bool = True) -> Path:
    """Write *spec* next to the data, its paths relative to the spec file's directory (§4.1).

    ``.yaml``/``.yml`` is written as YAML (strings quoted where YAML would read them as dates),
    anything else as JSON.
    """
    import yaml

    base = path.parent
    base.mkdir(parents=True, exist_ok=True)
    data = json.loads(json.dumps(spec))
    for role in ("epoch_a", "epoch_b"):
        for k in _PATH_KEYS:
            data[role][k] = _rel(data[role].get(k), base, relative)
    if data.get("thresholds"):
        data["thresholds"] = _rel(data["thresholds"], base, relative)
    if path.suffix in {".yaml", ".yml"}:
        path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    else:
        write_json(path, data)
    return path
