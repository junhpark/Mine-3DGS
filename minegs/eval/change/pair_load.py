"""Loading a Phase 7 epoch pair and binding every artifact it rests on (docs/PHASE7_CONTRACT.md).

The pure :func:`~minegs.eval.change.pair.judge_change` reasons over facts. This module is where
the facts come from, and it trusts none of them on their word (§4.4): the dataset hash is
re-derived, ``build_config.json`` is read only after its ``config`` block hashes to the
manifest's ``config_hash`` (and then only the four values §5.2 names, never the top-level copies
that share their names), every section record is checked against its own dataset, a run is
reached only through a surface that is still on disk and whose ``run_dir`` is still there, and an
e2e report speaks for an epoch only when its run, dataset hash and surface are all named and are
that epoch's.

The order is §6 steps 2-6, and nothing is built before it has passed:

* step 2 — :func:`load_spec_file` reads the spec and the thresholds file it names (UTF-8, a BOM
  tolerated, relative paths against the spec file's directory) and records each file's sha256;
* step 3 — :func:`load_epoch`, epoch A completely, then epoch B: manifest, dataset hash,
  ``build_config_verified``, ``section_record`` (the reference section too), and — only when
  the run is reached — ``check_run`` and ``run_binding``, then ``e2e_report_binding`` when the
  spec names a report;
* steps 4-6 — :func:`~minegs.eval.change.pair.admission_checks` over both epochs (identity,
  source/scale/registration/rotation, axis digest and frame): the implementation
  ``judge_change`` itself runs;
* only then is each :class:`EpochSide` built, with the claim-evidence re-cut (step 14's E
  evidence, recorded and never raised) and the compute identity of the reached run.

A U refusal raises ``ContractError`` naming its check, and there is no diagnostic mode here: U is
never exempt (§6). What the measurement layer needs beside the side — the series, the grid, the
epoch's unchanged ``judge()`` output, the init points and their sampling facts, the dataset's
axis — is carried on :class:`LoadedEpoch`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from pydantic import ValidationError

from minegs.core.centerline import Centerline
from minegs.core.config import config_hash, load_structured
from minegs.core.errors import ContractError
from minegs.core.manifest import Manifest
from minegs.core.provenance import sha256_file, sha256_tree
from minegs.dataset.build_config import CenterlineConfig, InitializationConfig, SourceFrameConfig
from minegs.dataset.materialize import BUILD_CONFIG_FILE, CONVENTION_FILE
from minegs.eval.change.pair import (
    CaptureEpochSide,
    ChangePairSpec,
    ChangeThresholds,
    CheckName,
    ComputeIdentity,
    EpochExecution,
    EpochGrid,
    EpochInput,
    EpochSide,
    PairFacts,
    RendererInfo,
    SamplingSide,
    SharedInputs,
    admission_checks,
    canonical_capture,
    parse_spec,
    parse_thresholds,
    u_refusal,
)
from minegs.eval.protocol import Judgement, judge
from minegs.eval.sections.models import SectionRecord, check_section_record, load_section_input
from minegs.train.runner.base import DATASET_HASH_PATTERNS

__all__ = [
    "INIT_POINTS_FILE",
    "EpochLoad",
    "LoadedEpoch",
    "LoadedPair",
    "LoadedSpec",
    "load_epoch",
    "load_pair",
    "load_spec_file",
    "named_shared_inputs",
    "resolve_spec_paths",
]

#: The init cloud the datum check measures: the one ``DATASET_HASH_PATTERNS`` binds by name.
INIT_POINTS_FILE = "init_points.ply"


# --------------------------------------------------------------------------------------------
# Step 2: the spec and thresholds files
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class LoadedSpec:
    """The parsed step-2 inputs. ``spec`` has its paths resolved to absolute (what a record
    stores, §4.1); the two digests are of the files' original bytes, recorded only."""

    spec: ChangePairSpec
    spec_path: Path
    spec_sha256: str
    thresholds: ChangeThresholds | None
    thresholds_path: Path | None
    thresholds_sha256: str | None


def _read_human_file(name: CheckName, path: Path, what: str) -> Any:
    """``load_structured`` (UTF-8, BOM tolerated) with every failure refused under *name*."""
    if not path.is_file():
        raise u_refusal(name, f"{path}: no {what} file there")
    try:
        return load_structured(path)
    except UnicodeDecodeError as e:
        raise u_refusal(
            name,
            f"{path}: the {what} is not UTF-8 text (undecodable byte at offset {e.start}); save "
            "it as UTF-8 (a BOM is accepted)",
        ) from None
    except yaml.YAMLError as e:
        # The offending line may hold anything: say where, not what (VersionedModel.load).
        mark = getattr(e, "problem_mark", None)
        where = f"line {mark.line + 1}, column {mark.column + 1}" if mark else "unknown position"
        raise u_refusal(name, f"{path}: the {what} is not valid YAML ({where})") from e
    except json.JSONDecodeError as e:
        raise u_refusal(name, f"{path}: the {what} is not valid JSON ({e})") from e


def _resolve(base: Path | None, p: str | None) -> str | None:
    """Relative to *base* (the spec file's directory), absolute paths as given (§4.1).

    Without a *base* a relative path has nothing to be relative to but the cwd, and a result
    must not depend on the cwd: refused.
    """
    if p is None:
        return None
    q = Path(p)
    if q.is_absolute():
        return str(q)
    if base is None:
        raise u_refusal(
            "spec_file",
            f"relative path {p!r} with no spec file directory to resolve it against (§4.1)",
        )
    return str((base / q).resolve())


def resolve_spec_paths(spec: ChangePairSpec, base: str | Path | None) -> ChangePairSpec:
    """The spec with every path resolved against *base*, so no result depends on the cwd.

    ``base=None`` accepts only a spec whose paths are all absolute (a record's stored spec).
    """
    base = None if base is None else Path(base)
    data = spec.model_dump(mode="json")
    for role in ("epoch_a", "epoch_b"):
        for key in ("dataset_dir", "sections", "reference_sections", "e2e_report"):
            data[role][key] = _resolve(base, data[role][key])
    data["thresholds"] = _resolve(base, data["thresholds"])
    return ChangePairSpec.model_validate(data)


def load_spec_file(path: str | Path) -> LoadedSpec:
    """§6 step 2: the spec, then the thresholds file it names (``spec_file``/``thresholds_file``)."""
    path = Path(path)
    spec = parse_spec(_read_human_file("spec_file", path, "change pair spec"), where=str(path))
    spec_sha = sha256_file(path)
    resolved = resolve_spec_paths(spec, path.resolve().parent)
    thresholds = thresholds_sha = tpath = None
    if resolved.thresholds is not None:
        tpath = Path(resolved.thresholds)
        data = _read_human_file("thresholds_file", tpath, "change thresholds")
        thresholds = parse_thresholds(data, where=str(tpath))
        thresholds_sha = sha256_file(tpath)
    return LoadedSpec(
        spec=resolved,
        spec_path=path.resolve(),
        spec_sha256=spec_sha,
        thresholds=thresholds,
        thresholds_path=tpath,
        thresholds_sha256=thresholds_sha,
    )


# --------------------------------------------------------------------------------------------
# Step 3: one epoch
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Config:
    """The four values §5.2/§5.1-4 read from a verified ``build_config.json`` ``config`` block."""

    source_frame_mode: str
    T_tls_from_source: list[list[float]] | None
    voxel_m: float | None
    max_points: int
    centerline_file: str | None


@dataclass(frozen=True, eq=False)
class EpochLoad:
    """What §6 step 3 read and bound for one epoch, before the cross-pair steps 4-6."""

    role: str
    epoch_input: EpochInput
    dataset_dir: Path
    manifest: Manifest
    dataset_hash: str
    config_hash: str
    config: _Config
    centerline: Centerline
    section: SectionRecord
    reference_section: SectionRecord | None
    #: The surface the section names, when it is on disk.
    surface: Any
    #: The run reached through that surface (§5.4-6), or ``None``.
    run: Any
    run_dir: Path | None
    e2e_report: Any
    e2e_report_sha256: str | None
    notes: tuple[str, ...]

    def facts(self) -> PairFacts:
        """The step 4-6 facts, from the manifest and the verified config."""
        m = self.manifest
        _, comparison = named_shared_inputs(m, self.config.centerline_file)
        return PairFacts(
            role=self.role,
            capture_epoch=None
            if m.capture_epoch is None
            else CaptureEpochSide(id=m.capture_epoch.id, date=m.capture_epoch.date),
            dataset_id=m.dataset_id,
            dataset_hash=self.dataset_hash,
            raw_asset_sha256=comparison,
            source=m.source,
            scale_basis=None if m.scale is None else m.scale.basis,
            has_registration=m.registration is not None,
            T_tls_from_local=m.coordinate_frames.T_tls_from_local,
            reference_axis_sha256=self.section.reference_axis_sha256,
            centerline_frame=None if m.centerline is None else m.centerline.frame,
        )


def named_shared_inputs(
    manifest: Manifest, centerline_file: str | None
) -> tuple[SharedInputs, tuple[str, ...]]:
    """§5.1-4: the two named shared inputs, and the comparison set with exactly those removed.

    The supplied centerline is the ``source_assets`` entry whose path is
    ``str(Path(config.centerline.file))`` (the builder writes it that way), the camera
    convention the entry whose path is ``CONVENTION_FILE``. Entries are removed by path, never by
    digest value, so another input that happens to carry the same bytes stays in the set. A named
    path matched by entries of more than one digest names no single input: its digest is
    ``None`` (the input witness then refuses, E).
    """
    cl_path = None if centerline_file is None else str(Path(centerline_file))
    cl_digests: set[str] = set()
    conv_digests: set[str] = set()
    rest: set[str] = set()
    for asset in manifest.provenance.source_assets:
        if cl_path is not None and asset.path == cl_path:
            cl_digests.add(asset.sha256)
        elif asset.path == CONVENTION_FILE:
            conv_digests.add(asset.sha256)
        else:
            rest.add(asset.sha256)
    shared = SharedInputs(
        centerline_input_sha256=next(iter(cl_digests)) if len(cl_digests) == 1 else None,
        camera_convention_sha256=next(iter(conv_digests)) if len(conv_digests) == 1 else None,
    )
    return shared, tuple(sorted(rest))


def _block(config: dict[str, Any], key: str, fields: tuple[str, ...], where: str) -> dict:
    blk = config.get(key)
    if not isinstance(blk, dict) or any(f not in blk for f in fields):
        raise u_refusal(
            "build_config_verified",
            f"{where}: the verified config block has no {key}.{{{', '.join(fields)}}}",
        )
    return blk


def _verified_config(role: str, dataset_dir: Path, manifest: Manifest) -> tuple[str, _Config]:
    """``build_config_verified`` (§5.2 선언 읽기): the ``config`` block, only once it hashes to
    ``manifest.provenance.config_hash``, and from it only ``source_frame.{mode,
    T_tls_from_source}``, ``initialization.{voxel_m, max_points}`` and ``centerline.file``. The
    top-level ``frames``/``initialization``/``centerline`` copies are outside the hash and unread.
    """
    where = f"epoch {role}: {dataset_dir / BUILD_CONFIG_FILE}"
    path = dataset_dir / BUILD_CONFIG_FILE
    if not path.is_file():
        raise u_refusal(
            "build_config_verified",
            f"{where} does not exist. Only the TLS builder writes it, so an image-only or "
            "generate() dataset has no declaration to verify (§5.1-4, §5.2)",
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise u_refusal("build_config_verified", f"{where} is not readable JSON ({e})") from e
    config = data.get("config") if isinstance(data, dict) else None
    if not isinstance(config, dict):
        raise u_refusal("build_config_verified", f"{where} has no config block")
    digest = config_hash(config)
    if digest != manifest.provenance.config_hash:
        raise u_refusal(
            "build_config_verified",
            f"{where}: config_hash(config) is {digest[:12]}, but the manifest's "
            f"provenance.config_hash is {manifest.provenance.config_hash[:12]!r}; the declaration "
            "is not the one this dataset was built from (§4.4)",
        )
    sf = _block(config, "source_frame", ("mode", "T_tls_from_source"), where)
    init = _block(config, "initialization", ("voxel_m", "max_points"), where)
    cl = config.get("centerline")
    try:
        source_frame = SourceFrameConfig.model_validate(sf)
        initialization = InitializationConfig.model_validate(init)
        centerline = None if cl is None else CenterlineConfig.model_validate(cl)
    except ValidationError as e:
        raise u_refusal("build_config_verified", f"{where}: unusable config values ({e})") from e
    return digest, _Config(
        source_frame_mode=source_frame.mode,
        T_tls_from_source=source_frame.T_tls_from_source,
        voxel_m=initialization.voxel_m,
        max_points=initialization.max_points,
        centerline_file=None if centerline is None else centerline.file,
    )


def _load_record(role: str, path: Path, what: str) -> SectionRecord:
    """A section record; a bare series, an unreadable file or a missing one is U."""
    try:
        rec, _ = load_section_input(path)
    except (ContractError, ValueError) as e:  # ValueError: JSON/UTF-8 decode errors
        raise u_refusal("section_record", f"epoch {role}: {what} {path}: {e}") from e
    except yaml.YAMLError as e:  # a .yaml/.yml record: say where, not what (_read_human_file)
        mark = getattr(e, "problem_mark", None)
        where = f"line {mark.line + 1}, column {mark.column + 1}" if mark else "unknown position"
        raise u_refusal(
            "section_record", f"epoch {role}: {what} {path} is not valid YAML ({where})"
        ) from e
    if rec is None:
        raise u_refusal(
            "section_record",
            f"epoch {role}: {what} {path} is a bare SectionSeries; it carries no provenance to "
            "check against this dataset, so it is not a pair input (§5.5)",
        )
    return rec


def _dataset_centerline(role: str, dataset_dir: Path, manifest: Manifest) -> Centerline:
    """The dataset's own axis, in TLS_GLOBAL (``check_section_record`` and chainage need it)."""
    ref = manifest.centerline
    if ref is None:
        raise u_refusal(
            "section_record",
            f"epoch {role}: dataset {manifest.dataset_id} declares no centerline; sections are "
            "defined along a reference axis",
        )
    try:
        cl = Centerline.from_csv(dataset_dir / ref.file, ref.frame, ref.source)
    except (ContractError, OSError, ValueError) as e:
        raise u_refusal("section_record", f"epoch {role}: its reference axis: {e}") from e
    if ref.frame == "LOCAL_METRIC":
        cl = cl.transformed(manifest.T_tls_from_local, "TLS_GLOBAL")
    return cl


def _reached_run(role: str, section: SectionRecord) -> tuple[Any, Path | None]:
    """§5.4-6: ``(surface, run_dir)``. The surface when it is on disk; the run directory only
    when the record is kind ``surface``, the surface is there and its ``run_dir`` is a
    directory (the same conditions ``check_section_record`` and ``rederive_depth_source`` use).
    """
    from minegs.eval.surface.models import find_surface, load_surface

    src = section.source
    if src.kind != "surface" or not src.point_path or find_surface(src.point_path) is None:
        return None, None
    surface, _ = load_surface(src.point_path)
    run_dir = surface.parameters.get("run_dir")
    if not run_dir or not Path(run_dir).is_dir():
        return surface, None
    return surface, Path(run_dir)


def _bind_report(role: str, path: Path, run, dataset_hash: str, surface) -> Any:
    """``e2e_report_binding`` (§4.4): run id, dataset hash and surface id all named and this
    epoch's. Stricter than ``compare_runs``, which lets a null through."""
    from minegs.e2e.models import Phase2Report

    if not path.is_file():
        raise u_refusal("e2e_report_binding", f"epoch {role}: {path}: no e2e report there")
    try:
        report = Phase2Report.load(path)
    except ContractError as e:
        raise u_refusal("e2e_report_binding", f"epoch {role}: {e}") from e
    problems = []
    for what, got, want in (
        ("training.run_id", report.training.run_id, run.run_id),
        ("dataset.dataset_hash", report.dataset.dataset_hash, dataset_hash),
        ("reconstruction.surface_id", report.reconstruction.surface_id, surface.surface_id),
    ):
        if got is None:
            problems.append(f"{what} is null, and a null binds the report to nothing")
        elif got != want:
            problems.append(f"{what} is {got!r}, not this epoch's {want!r}")
    if problems:
        raise u_refusal(
            "e2e_report_binding",
            f"epoch {role}: {path} is not this epoch's report: " + "; ".join(problems),
        )
    return report


def load_epoch(role: str, epoch_input: EpochInput) -> EpochLoad:
    """§6 step 3 for one epoch; *epoch_input*'s paths are already resolved (§4.1).

    The ``EpochSide`` is not built here: it exists only after the cross-pair steps 4-6
    (:func:`load_pair`).
    """
    from minegs.eval.surface.depth import check_run

    inp = epoch_input
    for key in ("dataset_dir", "sections", "reference_sections", "e2e_report"):
        _resolve(None, getattr(inp, key))  # a relative path here would be the cwd's: refused
    dataset_dir = Path(inp.dataset_dir)
    try:
        manifest = Manifest.load_dataset(dataset_dir)
    except ContractError as e:
        # A directory that is not a readable dataset has no config_hash to verify against.
        raise u_refusal("build_config_verified", f"epoch {role}: {e}") from e
    dataset_hash = sha256_tree(dataset_dir, DATASET_HASH_PATTERNS)
    digest, config = _verified_config(role, dataset_dir, manifest)
    centerline = _dataset_centerline(role, dataset_dir, manifest)

    section = _load_record(role, Path(inp.sections), "sections")
    reference = (
        None
        if inp.reference_sections is None
        else _load_record(role, Path(inp.reference_sections), "reference_sections")
    )
    for what, rec in (("sections", section), ("reference_sections", reference)):
        if rec is None:
            continue
        try:
            check_section_record(
                rec, manifest.dataset_id, dataset_hash, dataset_dir, manifest, centerline
            )
        except ContractError as e:
            raise u_refusal("section_record", f"epoch {role} {what}: {e}") from e

    notes: list[str] = []
    surface, run_dir = _reached_run(role, section)
    run = report = report_sha = None
    if run_dir is not None:
        try:
            run = check_run(run_dir, manifest.dataset_id, dataset_hash)
        except ContractError as e:
            raise u_refusal("run_binding", f"epoch {role}: {e}") from e
        if run.run_id != surface.run_id:
            raise u_refusal(
                "run_binding",
                f"epoch {role}: surface {surface.surface_id} names run {surface.run_id!r}, but "
                f"its run_dir {run_dir} holds run {run.run_id!r}",
            )
        if inp.e2e_report is not None:
            path = Path(inp.e2e_report)
            report = _bind_report(role, path, run, dataset_hash, surface)
            report_sha = sha256_file(path)
    else:
        notes.append(
            f"epoch {role} reaches no run (compute=null: raw_cloud section, surface not on disk "
            "or its run_dir missing, §5.4-6)"
            + ("; its e2e report was not read" if inp.e2e_report is not None else "")
        )
    return EpochLoad(
        role=role,
        epoch_input=inp,
        dataset_dir=dataset_dir,
        manifest=manifest,
        dataset_hash=dataset_hash,
        config_hash=digest,
        config=config,
        centerline=centerline,
        section=section,
        reference_section=reference,
        surface=surface,
        run=run,
        run_dir=run_dir,
        e2e_report=report,
        e2e_report_sha256=report_sha,
        notes=tuple(notes),
    )


# --------------------------------------------------------------------------------------------
# Building the side (after steps 4-6)
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True, eq=False)
class LoadedEpoch:
    """One loaded epoch: its verified :class:`EpochSide` and what the measurements need."""

    side: EpochSide
    #: The epoch's unchanged ``judge(manifest)`` output (``ChangeJudgement.per_epoch``).
    judgement: Judgement
    manifest: Manifest
    dataset_dir: Path
    #: The dataset's own reference axis, TLS_GLOBAL (chainage projection).
    centerline: Centerline
    section: SectionRecord
    reference_section: SectionRecord | None
    grid: EpochGrid
    #: 4x4 float64.
    T_tls_from_local: np.ndarray
    #: ``init_points.ply``, inside the dataset hash (AD-4).
    init_points_path: Path
    init_points_sha256: str
    #: §4.3 ``DatumCheck.sampling`` for this epoch: ``voxel_m``/``max_points`` from
    #: ``config.initialization``, ``n_points`` from the manifest (``None`` only when the manifest
    #: records no ``initialization.n_points``, which the TLS builder always writes).
    sampling: SamplingSide | None
    run: Any
    surface: Any
    e2e_report: Any
    notes: tuple[str, ...]

    @property
    def series(self):
        return self.section.series

    @property
    def reference_series(self):
        return None if self.reference_section is None else self.reference_section.series


@dataclass(frozen=True, eq=False)
class LoadedPair:
    """Both epochs after §6 steps 3-6, and the (path-resolved) spec they were loaded for."""

    spec: ChangePairSpec
    a: LoadedEpoch
    b: LoadedEpoch


def _claim_evidence(load: EpochLoad, spec: ChangePairSpec) -> tuple[str | None, float | None]:
    """``check_claim_evidence`` over change ∪ stability ranges (§5.5): step 14's E evidence.

    Recorded, not raised. A ``ContractError`` the re-derivation raises (a depth manifest that no
    longer verifies, a run whose views cannot be decided) is that evidence refused, not a U.
    """
    from minegs.eval.sections.build import check_claim_evidence

    ranges = [tuple(r.range_m) for r in spec.change_ranges] + [
        tuple(r) for r in spec.stability_ranges_m
    ]
    try:
        ev = check_claim_evidence(
            load.section, load.manifest, load.centerline, load.dataset_dir, ranges
        )
    except ContractError as e:
        return f"claim evidence could not be re-derived: {e}", None
    return ev.refusal, ev.max_point_gap_m


def _remote_sync_reported(run_dir: Path) -> tuple[bool | None, str | None]:
    """``(artifact_sync_verified as the run directory's remote.json reports it, note)``.

    ``None`` without a ``remote.json`` (``compare_execution`` precedent: the pull verification
    lives there, not in ``run.json``). Information only — no check reads it — so an unreadable
    file reports nothing (``None``) and says so in a note rather than inventing a refusal.
    """
    path = run_dir / "remote.json"
    if not path.is_file():
        return None, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        return None, f"{path} is not readable JSON ({e}); artifact_sync_verified_reported is null"
    if not isinstance(data, dict):
        return None, f"{path} is not a mapping; artifact_sync_verified_reported is null"
    return bool(data.get("artifact_sync_verified")), None


def _depth_info(surface) -> tuple[str | None, RendererInfo | None]:
    """``(depth_manifest_id, renderer)`` from the surface and its depth_dir's DepthManifest,
    only when that manifest is there (§4.3). Information, not method identity (§5.8)."""
    from minegs.eval.surface.models import (
        CLAIM_CAPABLE_DEPTH_SOURCES,
        DepthManifest,
        find_depth_manifest,
    )

    depth_dir = surface.parameters.get("depth_dir")
    if surface.depth_source not in CLAIM_CAPABLE_DEPTH_SOURCES or not depth_dir:
        return None, None
    found = find_depth_manifest(depth_dir)
    if found is None:
        return None, None
    try:
        dm = DepthManifest.load(found)
    except ContractError:
        # Unreadable: the claim-evidence re-derivation refuses it (E); nothing to report here.
        return None, None
    name = dm.renderer.get("name")
    version = dm.renderer.get("version")
    renderer = (
        RendererInfo(name=name, version=version if isinstance(version, str) else None)
        if isinstance(name, str)
        else None
    )
    return surface.parameters.get("depth_manifest_id"), renderer


def _compute(load: EpochLoad, sync_reported: bool | None) -> ComputeIdentity:
    """§4.3 ``compute`` from the reached ``run.json`` (§5.8)."""
    run, run_dir = load.run, load.run_dir
    assert run is not None and run_dir is not None
    manifest_id, renderer = _depth_info(load.surface)
    return ComputeIdentity(
        run_id=run.run_id,
        run_dir=str(run_dir),
        runner=run.runner,
        image=run.image,
        docker_digest=run.docker_digest,
        git_commit=run.provenance.git_commit,
        status=run.status.value,
        backend=dict(run.backend),
        profile=dict(run.profile),
        # The fingerprint compares canonical_json(expected_trainer_config); its digest is the
        # same comparison stored in a fixed width.
        expected_trainer_config_sha256=config_hash(run.expected_trainer_config),
        max_steps=run.max_steps,
        depth_supervision_used=run.depth_supervision is not None,
        chunk=run.chunk,
        chunk_id=run.chunk_id,
        remote_provider_execution=run.runner == "runpod" and run.remote_execution is not None,
        artifact_sync_verified_reported=sync_reported,
        depth_manifest_id=manifest_id,
        renderer=renderer,
    )


def _finish(load: EpochLoad, spec: ChangePairSpec) -> LoadedEpoch:
    from minegs.train.runner.base import real_gpu_evidence

    m, role = load.manifest, load.role
    judgement = judge(m)
    shared, comparison = named_shared_inputs(m, load.config.centerline_file)
    refusal, gap = _claim_evidence(load, spec)
    notes = list(load.notes)
    compute = None
    if load.run_dir is not None:
        sync_reported, note = _remote_sync_reported(load.run_dir)
        notes.extend([note] if note else [])
        compute = _compute(load, sync_reported)
    report = load.e2e_report
    execution = EpochExecution(
        real_gpu_training=load.run is not None and real_gpu_evidence(load.run),
        real_renderer_execution=report is not None
        and report.reconstruction.real_renderer_execution is True,
        e2e_report_sha256=load.e2e_report_sha256,
    )
    ref = load.reference_section
    assert m.capture_epoch is not None and m.scale is not None  # admitted at steps 4-5
    try:
        side = EpochSide(
            role=role,  # type: ignore[arg-type]
            dataset_dir=str(load.dataset_dir.resolve()),
            dataset_id=m.dataset_id,
            dataset_hash=load.dataset_hash,
            capture_epoch=CaptureEpochSide(id=m.capture_epoch.id, date=m.capture_epoch.date),
            capture_parsed=canonical_capture(m.capture_epoch.date),
            source="tls",
            scale_basis="tls_pose",
            scale_factor=float(m.scale.factor),
            config_hash=load.config_hash,
            source_frame_mode=load.config.source_frame_mode,  # type: ignore[arg-type]
            T_tls_from_source=load.config.T_tls_from_source,
            T_tls_from_local=m.coordinate_frames.T_tls_from_local,
            raw_asset_sha256=list(comparison),
            shared_inputs=shared,
            holdout_ranges_m=list(judgement.holdout_ranges_m),
            section_id=load.section.section_id,
            section_source=load.section.source,
            reference_axis=load.section.reference_axis,
            reference_axis_sha256=load.section.reference_axis_sha256,
            claim_evidence_refusal=refusal,
            max_point_gap_m=gap,
            reference_section_id=None if ref is None else ref.section_id,
            reference_point_sha256=None if ref is None else ref.source.point_sha256,
            compute=compute,
            execution=execution,
        )
    except ValidationError as e:
        raise ContractError(f"epoch {role}: the loaded facts are not a valid EpochSide: {e}") from e
    init_path = load.dataset_dir / INIT_POINTS_FILE
    n_points = m.initialization.n_points
    sha = sha256_file(init_path)
    if n_points is None:
        notes.append(f"epoch {role}: the manifest records no initialization.n_points")
    return LoadedEpoch(
        side=side,
        judgement=judgement,
        manifest=m,
        dataset_dir=load.dataset_dir,
        centerline=load.centerline,
        section=load.section,
        reference_section=ref,
        grid=EpochGrid.from_series(load.section.series),
        T_tls_from_local=np.asarray(m.coordinate_frames.T_tls_from_local, dtype=np.float64),
        init_points_path=init_path,
        init_points_sha256=sha,
        sampling=None
        if n_points is None
        else SamplingSide(
            voxel_m=load.config.voxel_m,
            max_points=load.config.max_points,
            n_points=n_points,
            init_points_sha256=sha,
        ),
        run=load.run,
        surface=load.surface,
        e2e_report=report,
        notes=tuple(notes),
    )


def load_pair(spec: ChangePairSpec, spec_dir: str | Path | None) -> LoadedPair:
    """§6 steps 3-6 for a pair: load A, load B, admit the pair, then build both sides.

    Relative spec paths resolve against *spec_dir* (the spec file's directory, §4.1);
    ``spec_dir=None`` takes a spec whose paths are all absolute, as a record stores it. The
    first failing U check raises ``ContractError`` naming it; nothing here has a diagnostic
    mode (U is never exempt, §6).
    """
    spec = resolve_spec_paths(spec, spec_dir)
    load_a = load_epoch("a", spec.epoch_a)
    load_b = load_epoch("b", spec.epoch_b)
    admission_checks(load_a.facts(), load_b.facts(), spec)
    return LoadedPair(spec=spec, a=_finish(load_a, spec), b=_finish(load_b, spec))
