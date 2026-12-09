"""Bound distribution export of one run's 3DGS model (docs/PHASE8_CONTRACT.md §4.1, §5.4, AD-10–12).

``export_run`` binds the run to its dataset exactly as the viewer does (``scene.load_bound_run``),
writes one file per requested format into ``<root>/<export_id>.partial/``, reads every file back
with this package's own decoder, writes ``export.json`` last and renames the directory to
``<root>/<export_id>/``. A handled refusal removes the partial directory; a crash leaves it, and
``verify_export`` refuses it. Nothing in minegs evaluation reads an export.

Formats (no default, no "primary"): ``ply`` (canonical header + payload byte copy, lossless),
``splat`` (antimatter15, lossy), ``spz`` (version 4 native with zstd, or version 3 legacy gzip).
Coordinates are written as stored, in ``LOCAL_METRIC`` metres: nothing is rotated, flipped,
recentred or scaled; ``export.json`` declares the axes and each reader's own assumption.
"""

from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, ClassVar

import numpy as np
from pydantic import Field

from minegs.core.config import VersionedModel
from minegs.core.errors import ContractError, MinegsError
from minegs.core.provenance import (
    ProvenanceRecord,
    make_id,
    sha256_file,
    sha256_tree,
    source_asset,
    stamp,
)
from minegs.viz import wording

FORMATS = ("ply", "splat", "spz")
EXPORT_FILE = "export.json"
PARTIAL = ".partial"
CHUNK_NOTE = (
    "this model is one chunk of a chunk plan; its support region overlaps its neighbours' and "
    "nothing is deduplicated or cropped (Phase 5 AD-6)"
)


class ExportRecord(VersionedModel):
    """``export/<export_id>/export.json`` (schema 1.0). Write-once."""

    SCHEMA_VERSION: ClassVar[str] = "1.0"

    export_id: str
    created_at: str
    purpose: str = wording.EXPORT_PURPOSE
    dataset: dict[str, str]
    run: dict[str, Any]
    chunk_set: dict[str, Any] | None = None
    frame: str = "LOCAL_METRIC"
    unit: str = "m"
    transforms_applied: list[str] = Field(default_factory=list)
    T_tls_from_local: list[list[float]]
    axes: dict[str, Any]
    files: list[dict[str, Any]]
    compatibility: dict[str, str]
    notes: list[str] = Field(default_factory=list)
    claims: list[str] = Field(default_factory=list)
    provenance: ProvenanceRecord


def _antialias_witnesses(rec, run_dir: Path) -> list[dict[str, Any]]:
    from minegs.eval.surface.render import collect_render_witnesses

    found = collect_render_witnesses(
        rec, run_dir, cfg_files=("backend_out/cfg.yml", "trainer/cfg.yml")
    )
    out = [
        {"source": src, "value": True, "why": why}
        for opt, src, why in found
        if opt == "antialiased"
    ]
    tc = (rec.trainer_config or {}).get("antialiased")
    if tc is not None:
        out.append({"source": "run.json trainer_config.antialiased", "value": bool(tc)})
    return out


def _check_chunk_set(path: Path, rec, run_dir: Path, manifest, dataset_hash: str) -> dict:
    from minegs.chunks.compose import ChunkRunSet

    cs = ChunkRunSet.load(path)
    if cs.dataset_id != manifest.dataset_id or cs.dataset_hash != dataset_hash:
        raise ContractError(f"chunk set {cs.chunk_set_id} is bound to another dataset")
    chunk = rec.chunk or {}
    if not chunk:
        raise ContractError(f"run {rec.run_id} is not a chunk run; --chunk-set names chunk runs")
    if chunk.get("plan_digest") != cs.plan_digest:
        raise ContractError(f"run {rec.run_id} was not trained on plan {cs.plan_id}")
    entry = next((e for e in cs.chunks if e.chunk_id == chunk.get("chunk_id")), None)
    if entry is None or entry.run_id != rec.run_id:
        raise ContractError(
            f"run {rec.run_id} is not the set's run for chunk {chunk.get('chunk_id')}"
        )
    sha = (entry.model or {}).get("sha256")
    if not sha:
        raise ContractError(
            f"chunk set {cs.chunk_set_id}: chunk {entry.chunk_id} records no model digest"
        )
    if sha != sha256_file(run_dir / rec.final_model):
        raise ContractError(
            f"chunk set {cs.chunk_set_id}: chunk {entry.chunk_id}'s model is not the file in {run_dir}"
        )
    return {
        "chunk_set_id": cs.chunk_set_id,
        "plan_id": cs.plan_id,
        "plan_digest": cs.plan_digest,
        "entry_model_sha256": sha,
    }


def _spz_cloud(gs, antialiased: bool):
    from minegs.viz.formats.spz import SpzCloud

    w, x, y, z = gs.rot_wxyz.T
    return SpzCloud(
        positions=gs.xyz.astype(np.float32),
        rotations_xyzw=np.stack([x, y, z, w], axis=1),
        log_scales=gs.log_scale,
        logit_alphas=gs.opacity,
        dc=gs.f_dc,
        sh=gs.sh_coefficient_major() if gs.sh_dim else None,
        antialiased=antialiased,
    )


def _max_err(a, b) -> float:
    return float(np.max(np.abs(np.asarray(a, np.float64) - np.asarray(b, np.float64)), initial=0.0))


def _write_ply(gs, path: Path) -> dict:
    from minegs.viz.formats import ply3dgs

    path.write_bytes(ply3dgs.encode(gs))
    sha, n, names = ply3dgs.payload_sha256(path)
    if sha != gs.payload_sha256 or n != len(gs) or names != gs.property_names:
        raise ContractError(f"{path}: the written payload is not the source payload")
    return {
        "format_version": "binary_little_endian 1.0",
        "gaussian_count": n,
        "sh_degree_written": gs.sh_degree,
        "encoding": {"header": "canonical, no comment", "payload": "verbatim",
                     "payload_sha256": sha},
        "losses": [],
        "roundtrip": {"decoder": "minegs.viz.formats.ply3dgs", "count_equal": True,
                      "payload_equal": True, "within_format_quantum": True},
    }  # fmt: skip


def _write_splat(gs, path: Path) -> dict:
    from minegs.viz.formats import splat

    data, losses = splat.encode(gs)
    path.write_bytes(data)
    back = splat.read(path)
    if len(back) != len(gs):
        raise ContractError(f"{path}: decoded {len(back)} splats, wrote {len(gs)}")
    scale = np.exp(gs.log_scale.astype(np.float32))
    order = np.argsort(
        -(1.0 / (1.0 + np.exp(-gs.opacity.astype(np.float32))) * np.prod(scale, 1)), kind="stable"
    )
    pos_err = _max_err(back["pos"], gs.xyz.astype(np.float32)[order])
    return {
        "format_version": "antimatter15 32-byte",
        "gaussian_count": len(back),
        "sh_degree_written": 0,
        "encoding": {"sort_key": "sigmoid(opacity) * prod(exp(scale)), descending",
                     "sort_kind": "stable", "colour_rule": "truncate"},
        "losses": [{"name": "f_rest dropped", "count": losses["f_rest_dropped"], "note": f"SH degree {gs.sh_degree} -> 0"},
                   {"name": "colour clipped to 0..255", "count": losses["colour_clipped"], "note": "truncation, not rounding"},
                   {"name": "alpha and rotation quantised to 8 bits", "count": None, "note": "1/255 and 1/128 steps"}],
        "roundtrip": {"decoder": "minegs.viz.formats.splat", "count_equal": True,
                      "per_attribute_max_abs_error": {"position_m": pos_err},
                      "within_format_quantum": pos_err == 0.0},
    }  # fmt: skip


_SPZ_LOSS = {
    "alpha": "alpha byte clamped",
    "alpha_at_0_or_255": "alpha at byte 0 or 255 (saturated)",
    "colour": "colour byte clamped",
    "scale": "log-scale byte clamped",
    "sh": "SH byte clamped",
}


def _write_spz(gs, path: Path, version: int, antialiased: bool) -> dict:
    from minegs.viz.formats import spz

    cloud = _spz_cloud(gs, antialiased)
    data, info = spz.encode(cloud, version)
    path.write_bytes(data)
    back, rinfo, streams = spz.read(path)
    want, _ = spz.encode_streams(cloud)
    if [s for _, s in want] != streams:
        raise ContractError(f"{path}: the decoded streams are not the streams written")
    if rinfo.num_points != len(gs) or rinfo.sh_degree != gs.sh_degree:
        raise ContractError(
            f"{path}: decoded {rinfo.num_points} Gaussians of degree {rinfo.sh_degree}"
        )
    q = 0.5 / (1 << spz.FRACTIONAL_BITS)  # x*4096 is exact in float32; the decode is exact
    pos_err = _max_err(back.positions, cloud.positions)
    errs = {
        "position_m": pos_err,
        "log_scale": _max_err(
            np.clip(back.log_scales, -10, 5.9375), np.clip(cloud.log_scales, -10, 5.9375)
        ),
    }
    flags = info.flags
    return {
        "format_version": version,
        "gaussian_count": rinfo.num_points,
        "sh_degree_written": rinfo.sh_degree,
        "flags": flags,
        "encoding": {"version": version, "fractional_bits": spz.FRACTIONAL_BITS,
                     "color_scale": spz.COLOR_SCALE, "sh1_bucket": spz.SH1_BUCKET,
                     "sh_rest_bucket": spz.SH_REST_BUCKET,
                     "zstd_level": info.zstd_level, "container": "zstd streams" if version == 4 else "gzip"},
        "losses": [{"name": _SPZ_LOSS.get(k, k), "count": v, "note": "format quantisation"} for k, v in sorted(info.clamped.items())]
        + [{"name": "quantisation steps", "count": None,
            "note": "position 1/4096 m, log scale 1/16, alpha 1/255, colour 1/38.25, rotation smallest-three 9 bit, SH 1/16 or 1/8"}],
        "roundtrip": {"decoder": "minegs.viz.formats.spz", "count_equal": True,
                      "streams_equal": True, "per_attribute_max_abs_error": errs,
                      "within_format_quantum": bool(pos_err <= q)},
    }  # fmt: skip


def export_run(
    run_dir: str | Path,
    dataset_dir: str | Path,
    formats: list[str],
    *,
    spz_version: int = 4,
    out_root: str | Path | None = None,
    chunk_set: str | Path | None = None,
) -> tuple[Path, ExportRecord]:
    """Export one bound run's final model. Returns ``(export_dir, record)``."""
    from minegs.core.manifest import Manifest
    from minegs.train.runner.base import DATASET_HASH_PATTERNS, real_gpu_evidence
    from minegs.viz.scene import load_bound_run

    formats = list(formats)
    if not formats:
        raise ContractError("give at least one --format (ply, splat or spz); there is no default")
    unknown = sorted(set(formats) - set(FORMATS))
    if unknown:
        raise ContractError(f"unknown format(s) {unknown}; choose from {list(FORMATS)}")
    if len(set(formats)) != len(formats):
        raise ContractError("a format is given twice")
    if spz_version not in (3, 4):
        raise ContractError(f"--spz-version {spz_version}: 4 (native) or 3 (legacy gzip)")
    run_dir, ds = Path(run_dir), Path(dataset_dir)
    if not ds.is_dir():
        raise ContractError(f"dataset {ds} does not exist")
    if not run_dir.exists():
        raise ContractError(f"run {run_dir} does not exist")
    if chunk_set is not None and not Path(chunk_set).is_file():
        raise ContractError(f"--chunk-set {chunk_set} does not exist")

    manifest = Manifest.load_dataset(ds, strict_layout=False)
    dataset_hash = sha256_tree(ds, DATASET_HASH_PATTERNS)
    rec, gs = load_bound_run(run_dir, manifest, dataset_hash)
    cs = (
        _check_chunk_set(Path(chunk_set), rec, run_dir, manifest, dataset_hash)
        if chunk_set
        else None
    )
    run_json = run_dir / "run.json"
    witnesses = _antialias_witnesses(rec, run_dir)
    antialiased = any(w["value"] for w in witnesses)

    tools: dict[str, str] = {}
    if "spz" in formats:
        from minegs.viz.formats import spz

        bad = spz.positions_out_of_range(gs.xyz)
        if bad:
            raise ContractError(
                f"{bad} Gaussian(s) lie beyond ±2048 m of the LOCAL_METRIC origin, outside SPZ's "
                "24-bit fixed point at 12 fractional bits; nothing was written (.ply and .splat "
                "can carry them, PHASE8 §13 #4)"
            )
        if spz_version == 4:
            tools["zstandard"] = spz.require_zstandard().__version__

    root = Path(out_root) if out_root is not None else ds.resolve().parent / "export"
    export_id = make_id("export")
    final, partial = root / export_id, root / f"{export_id}{PARTIAL}"
    if final.exists() or partial.exists():
        raise ContractError(f"{final} already exists; an export is written once")
    partial.mkdir(parents=True)
    try:
        files = []
        for fmt in formats:
            path = partial / f"{rec.run_id}.{fmt}"
            if fmt == "ply":
                entry = _write_ply(gs, path)
            elif fmt == "splat":
                entry = _write_splat(gs, path)
            else:
                entry = _write_spz(gs, path, spz_version, antialiased)
            files.append({"path": path.name, "format": fmt, "sha256": sha256_file(path),
                          "size_bytes": path.stat().st_size, **entry})  # fmt: skip
        notes = [
            "gsplat antialiased mode <-> spz FlagAntialiased equivalence: NOT VERIFIED",
            ".ply and .splat cannot carry the antialiased flag",
        ]
        if rec.chunk:
            notes.append(CHUNK_NOTE)
        parents = [manifest.dataset_id, rec.run_id]
        if cs:
            parents += [cs["chunk_set_id"], cs["plan_id"]]
        record = ExportRecord(
            schema_version=ExportRecord.SCHEMA_VERSION,
            export_id=export_id,
            created_at=datetime.now(timezone.utc).isoformat(),
            dataset={"dataset_id": manifest.dataset_id, "dataset_hash": dataset_hash,
                     "manifest_sha256": sha256_file(ds / "manifest.json")},
            run={"run_id": rec.run_id, "run_dir": str(run_dir.resolve()),
                 "run_record_sha256": sha256_file(run_json), "status": rec.status.value,
                 "profile": (rec.profile or {}).get("name"), "runner": rec.runner,
                 "real_gpu_training": real_gpu_evidence(rec), "chunk": rec.chunk,
                 "final_model": rec.final_model, "source_sha256": gs.file_sha256,
                 "source_size_bytes": gs.size_bytes, "source_payload_sha256": gs.payload_sha256,
                 "gaussian_count_file": len(gs), "gaussian_count_run_json": rec.gaussian_count,
                 "sh_degree": gs.sh_degree, "property_names": gs.property_names,
                 "antialiased_witnesses": witnesses},
            chunk_set=cs,
            T_tls_from_local=manifest.T_tls_from_local.to_list(),
            axes={"source_frame": "LOCAL_METRIC (translation-only copy of the declared TLS_GLOBAL axes)",
                  "up_axis": "not contracted", "handedness": "not contracted", "conversion": "none",
                  "reader_assumption": {"spz": "RUB (spz reader storage default)",
                                        "ply": "RDF (spz reference PLY loader)",
                                        "splat": "none declared"}},
            files=files,
            compatibility={"supersplat": "NOT_VERIFIED", "antimatter15_viewer": "NOT_VERIFIED",
                           "spz_reference_loader": "NOT_VERIFIED"},
            notes=notes,
            claims=[],
            provenance=stamp(
                {"formats": formats, "spz_version": spz_version if "spz" in formats else None},
                parents=parents,
                assets=[source_asset(run_dir / rec.final_model, run_dir), source_asset(run_json, run_dir)],
                tools=tools,
            ),
        )  # fmt: skip
        record.save(partial / EXPORT_FILE)
    except MinegsError:
        shutil.rmtree(partial, ignore_errors=True)
        raise
    partial.rename(final)
    return final, record


def verify_export(export_dir: str | Path) -> ExportRecord:
    """Re-hash and decode every file an ``export.json`` lists; refuse anything that disagrees.

    It does not re-verify the run or the dataset (they may have moved since the export).
    """
    from minegs.viz.formats import ply3dgs, splat, spz

    d = Path(export_dir)
    if d.name.endswith(PARTIAL):
        raise ContractError(f"{d} is an unfinished export (a crash left it); it is not an export")
    if not (d / EXPORT_FILE).is_file():
        raise ContractError(f"{d}: no {EXPORT_FILE}; not an export directory")
    rec = ExportRecord.load(d / EXPORT_FILE)
    if rec.export_id != d.name:
        raise ContractError(f"{d}: export.json names {rec.export_id}")
    for f in rec.files:
        p = d / f["path"]
        if Path(f["path"]).name != f["path"] or not p.is_file():
            raise ContractError(f"{d}: listed file {f['path']} is missing")
        if p.stat().st_size != f["size_bytes"] or sha256_file(p) != f["sha256"]:
            raise ContractError(f"{p}: size or sha256 differs from export.json")
        if f["format"] == "ply":
            sha, n, _ = ply3dgs.payload_sha256(p)
            if sha != rec.run["source_payload_sha256"]:
                raise ContractError(f"{p}: payload is not the source payload")
        elif f["format"] == "splat":
            n = len(splat.read(p))
        elif f["format"] == "spz":
            _, info, _ = spz.read(p)
            n = info.num_points
        else:
            raise ContractError(f"{p}: unknown format {f['format']!r}")
        if n != f["gaussian_count"] or n != rec.run["gaussian_count_file"]:
            raise ContractError(
                f"{p}: decodes to {n} Gaussians, export.json says {f['gaussian_count']}"
            )
    listed = {f["path"] for f in rec.files} | {EXPORT_FILE}
    extra = sorted(p.name for p in d.iterdir() if p.name not in listed)
    if extra:
        raise ContractError(f"{d}: files not listed in export.json: {extra}")
    return rec


__all__ = ["EXPORT_FILE", "FORMATS", "ExportRecord", "export_run", "verify_export"]
