"""``minegs site reference-cloud DATASET_DIR --staging STAGING_DIR --out-root DIR``: the dense
TLS_GLOBAL reference cloud (docs/PHASE10_CONTRACT.md §6.8, §7.1, §8.1, AD-14, AD-32, P10-T51).

Order of work (§8.1: an existing output is refused once the sha256s that decide the output id
are known, before any input is parsed or anything is computed):

1. DATASET_DIR and STAGING_DIR are directories outside any Phase 8/9 tree.
2. The output id's inputs are the sha256s of the dataset's ``manifest.json`` and
   ``build_config.json`` and of the three staging artifacts, read as bytes and not parsed. Then
   ``ref_<id>/`` is refused when anything is there.
3. The dataset is read through :func:`minegs.site.consume.open_e57_dataset`: only its
   ``source_frame`` declaration is used, so an ``e57_spherical`` dataset is accepted too (§7.1).
4. The staging tree is read through ``load_staging``, which refuses a ``--raw`` and a ``--no-hash``
   tree. It runs before the binding, so such a tree is refused for what it is.
5. Binding (``staging_not_of_dataset``): the manifest's first four ``source_assets`` are the E57 and
   the three staging artifacts, by sha256 (paths move, digests do not).
6. Every extracted scan, each named once, in extraction order: its digest, frame, point count and
   colour are the extractor's, ``T_tls_from_source`` is applied in float64 and the rows are
   appended to one buffer. The cloud holds every scan of the staging tree, also those of stations
   the dataset did not select.
7. ``reference_TLS_GLOBAL.ply`` (every point), ``reference_TLS_GLOBAL_reg.ply`` (AD-32: at most
   2,000,000 of them) and then ``reference.json`` are published by ``publish_set`` after every
   input was hashed again (P10-T119).

The full cloud also carries the scans' RGB when every scan with points has it, because a person
finds the tag corners of a picked CSV in exactly that file (§6.7; PO 확인). The registration
subsample is xyz only. Nothing here reads the E57 itself, so pye57 is not needed (no exit 4).
"""

from __future__ import annotations

import io
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.frames import SE3
from minegs.core.pointcloud import PointCloud, read_ply
from minegs.core.provenance import sha256_file
from minegs.core.publish import Published, Rehash, publish_set, refuse_existing
from minegs.dataset.staging_input import ARTIFACTS, StagingTree, load_staging
from minegs.ingest.e57.extract import ScanOutput
from minegs.site import ids as site_ids
from minegs.site import records
from minegs.site.consume import (
    BUILD_CONFIG_FILE,
    MANIFEST_FILE,
    PLY_FRAME_COMMENT,
    E57Dataset,
    open_e57_dataset,
)
from minegs.site.guard import require_clean
from minegs.site.paths import refuse_phase9_workdir, refuse_visual_tree
from minegs.site.records import InputRef, ReferenceCloudRecord, current_provenance, record_bytes

RECORD_FILE = ReferenceCloudRecord.RECORD_FILE
PREFIX = ReferenceCloudRecord.PREFIX
FULL_PLY = "reference_TLS_GLOBAL.ply"
REG_PLY = "reference_TLS_GLOBAL_reg.ply"
#: The parameters of the output id.
PARAMETERS: dict[str, Any] = {
    "frame": "TLS_GLOBAL",
    "reg_method": "default_rng(0).choice sorted",
    "reg_cap": records.REG_SUBSAMPLE_CAP,
}
#: The ``inputs[]`` role of each staging artifact.
STAGING_ROLES = {
    "inventory.json": "staging_inventory",
    "pano_mapping.json": "staging_mapping",
    "extraction_manifest.json": "staging_extraction",
}

_RGB = ("red", "green", "blue")
_XYZ_ROW = np.dtype([(k, "<f8") for k in ("x", "y", "z")])
_XYZRGB_ROW = np.dtype([*_XYZ_ROW.descr, *((k, "u1") for k in _RGB)])


@dataclass(frozen=True)
class RefCloudResult:
    published: Published
    record: ReferenceCloudRecord
    lines: list[str]


#: Every console template of ``site reference-cloud``; each is checked by the AD-25 guard where
#: used.
TEMPLATES: dict[str, str] = {
    "wrote": "site reference-cloud: wrote {directory}",
    "dataset": (
        "  0C dataset {dataset_id} (camera_mode {camera_mode}, source_frame {mode}); "
        "frame TLS_GLOBAL"
    ),
    "scans": "  staging: {n} of {n_inventory} inventory scans, voxel {voxel}",
    "full": "  {file}: {n} points, float64 xyz{rgb}, sha256 {sha}",
    "reg": "  {file}: {n} points (at most {cap}, {method}), sha256 {sha}",
}


def _line(key: str, **values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], "site reference-cloud console")
    return template.format(**values)


def reg_rows(n: int) -> np.ndarray:
    """AD-32: the rows of an *n* point cloud that the registration subsample holds, ascending."""
    cap = records.REG_SUBSAMPLE_CAP
    if n <= cap:
        return np.arange(n)
    return np.sort(np.random.default_rng(0).choice(n, cap, replace=False))


def _header(n: int, row: np.dtype) -> bytes:
    ply_type = {"<f8": "double", "|u1": "uchar"}
    return "\n".join(
        [
            "ply",
            "format binary_little_endian 1.0",
            PLY_FRAME_COMMENT,
            f"element vertex {n}",
            *(f"property {ply_type[t]} {name}" for name, t in row.descr),
            "end_header\n",
        ]
    ).encode("ascii")


def _rows(xyz: np.ndarray, rgb: np.ndarray | None, row: np.dtype) -> bytes:
    out = np.empty(len(xyz), dtype=row)
    for i, k in enumerate(_XYZ_ROW.names):
        out[k] = xyz[:, i]
    if rgb is not None:
        for i, k in enumerate(_RGB):
            out[k] = rgb[:, i]
    return out.tobytes()


def _sha256s(directory: Path, what: str, names: tuple[str, ...], command: str) -> dict[str, str]:
    for name in names:
        if not (directory / name).is_file():
            raise ContractError(
                f"{what} {directory} has no {name}; give the directory `{command}` wrote"
            )
    return {name: sha256_file(directory / name) for name in names}


def _require_binding(
    dataset: E57Dataset, tree: StagingTree, artifact_shas: dict[str, str], given: str
) -> None:
    """The staging tree is the one the dataset was built from (0C ``_source_assets`` order)."""
    here = {"the source E57": tree.source_sha256, **artifact_shas}
    built_from = dict(zip(here, dataset.source_sha256s, strict=False))
    differ = [name for name, sha in here.items() if built_from.get(name) != sha]
    if differ:
        raise ContractError(
            f"staging_not_of_dataset: STAGING_DIR {given} is not the staging tree dataset "
            f"{dataset.dataset_id} was built from: not in the manifest's provenance.source_assets: "
            f"{', '.join(differ)}. A second extraction of the same E57 is another tree. Give the "
            "staging tree the dataset was built from, or rebuild the dataset from this staging "
            "tree (docs/PHASE10_CONTRACT.md §6.8, P10-T51)"
        )


def _has_rgb(scan: ScanOutput) -> bool:
    return set(_RGB) <= set(scan.attributes)


def _read_scan(tree: StagingTree, scan: ScanOutput) -> PointCloud:
    """One extracted scan, refused unless it is what the extraction manifest says it is."""
    tree.verify_scan(scan.scan_id)
    path = tree.scan_ply(scan.scan_id)
    try:
        cloud = read_ply(path)
    except (ValueError, LookupError, OverflowError, MemoryError) as e:  # a cut or damaged file
        raise ContractError(
            f"{path}: cannot be read as a PLY scan ({type(e).__name__}: {e})"
        ) from None
    if cloud.frame != "SOURCE":
        raise ContractError(f"{path}: frame {cloud.frame}, not SOURCE; it is not a registered scan")
    if len(cloud) != scan.point_count_output or (cloud.rgb is not None) != _has_rgb(scan):
        raise ContractError(
            f"{path}: {len(cloud)} points, rgb {cloud.rgb is not None}; the extraction manifest "
            f"says {scan.point_count_output} points, rgb {_has_rgb(scan)}"
        )
    return cloud


def write_reference_cloud(
    dataset_dir: str | Path, staging_dir: str | Path, out_root: str | Path
) -> RefCloudResult:
    """Write ``<out_root>/ref_<id>/`` from the scans of STAGING_DIR and the declaration of
    DATASET_DIR. An input that cannot be read is exit 2 (never a traceback)."""
    try:
        return _write(dataset_dir, staging_dir, out_root)
    except OSError as e:
        raise ContractError(f"an input cannot be read ({e}); nothing was written") from None


def _write(
    dataset_dir: str | Path, staging_dir: str | Path, out_root: str | Path
) -> RefCloudResult:
    ds_given, stg_given = str(dataset_dir), str(staging_dir)
    ds, stg = Path(dataset_dir), Path(staging_dir)
    for path, given, what in ((ds, ds_given, "DATASET_DIR"), (stg, stg_given, "STAGING_DIR")):
        if not path.is_dir():
            raise ContractError(f"{what} {given} is not a directory")
        refuse_visual_tree(path, what)
        refuse_phase9_workdir(path, what)
    ds_shas = _sha256s(
        ds, "DATASET_DIR", (MANIFEST_FILE, BUILD_CONFIG_FILE), "minegs dataset from-e57"
    )
    stg_shas = _sha256s(stg, "STAGING_DIR", ARTIFACTS, "minegs ingest e57 extract")

    provenance = current_provenance()
    ref_id = site_ids.output_id(
        PREFIX, [*ds_shas.values(), *stg_shas.values()], PARAMETERS, provenance=provenance
    )
    refuse_existing(out_root, PREFIX, ref_id, RECORD_FILE)

    dataset = open_e57_dataset(
        ds, ds_shas[MANIFEST_FILE], where="DATASET_DIR", modes=("e57_pinhole", "e57_spherical")
    )
    tree = load_staging(stg)
    _require_binding(dataset, tree, stg_shas, stg_given)

    # The header comes before the first row, so the count and the colour are the manifest's;
    # _read_scan then holds every scan to them.
    scans = tree.extraction.scan_outputs
    named = [s.scan_id for s in scans]
    odd = sorted({i for i in named if not i or named.count(i) > 1})
    if odd:
        raise ContractError(
            f"STAGING_DIR {stg_given}: {ARTIFACTS[2]} does not name each scan once: "
            f"{', '.join(map(repr, odd))}"
        )
    n = sum(s.point_count_output for s in scans)
    if n == 0:
        raise ContractError(f"STAGING_DIR {stg_given}: its {len(scans)} scan(s) hold no point")
    colour = all(_has_rgb(s) for s in scans if s.point_count_output)
    row = _XYZRGB_ROW if colour else _XYZ_ROW
    T = SE3.from_matrix(dataset.T_tls_from_source)
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    head = _header(n, row)
    buffer = io.BytesIO()
    buffer.write(head)
    for s in scans:
        cloud = _read_scan(tree, s)
        if len(cloud) == 0:
            continue
        with np.errstate(over="ignore", invalid="ignore"):
            xyz = T.apply(cloud.xyz)
        if not np.isfinite(xyz).all():  # as it is in the scan, or because it is too large to move
            raise ContractError(
                f"{tree.scan_ply(s.scan_id)}: a coordinate is not finite in TLS_GLOBAL"
            )
        lo, hi = np.minimum(lo, xyz.min(axis=0)), np.maximum(hi, xyz.max(axis=0))
        buffer.write(_rows(xyz, cloud.rgb if colour else None, row))
    full = buffer.getvalue()
    del buffer
    sample = np.frombuffer(full, dtype=row, offset=len(head))[reg_rows(n)]
    reg = _header(len(sample), _XYZ_ROW) + _rows(
        np.column_stack([sample[k] for k in _XYZ_ROW.names]), None, _XYZ_ROW
    )

    inputs = [
        InputRef(role="e57_dataset", path_as_given=ds_given, sha256=ds_shas[MANIFEST_FILE]),
        InputRef(
            role="build_config",
            path_as_given=os.path.join(ds_given, BUILD_CONFIG_FILE),
            sha256=ds_shas[BUILD_CONFIG_FILE],
        ),
        *(
            InputRef(
                role=STAGING_ROLES[name], path_as_given=os.path.join(stg_given, name), sha256=sha
            )
            for name, sha in stg_shas.items()
        ),
    ]
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def make(published: list[tuple[str, str]], method: str) -> bytes:
        shas = dict(published)
        record = ReferenceCloudRecord.model_validate(
            {
                "ref_id": ref_id,
                "created_at": created_at,
                "inputs": [i.model_dump(mode="json") for i in inputs],
                "members": [{"name": name, "sha256": sha} for name, sha in published],
                "publish_method": method,
                "provenance": provenance.model_dump(mode="json"),
                "dataset_id": dataset.dataset_id,
                "manifest_sha256": dataset.manifest_sha256,
                "build_config_sha256": dataset.build_config_sha256,
                # The extraction manifest names every scan with its digest (PO 확인).
                "staging_sha256": stg_shas["extraction_manifest.json"],
                "T_tls_from_source": dataset.T_tls_from_source,
                "per_scan": [
                    {"scan_id": s.scan_id, "n_points": s.point_count_output} for s in scans
                ],
                "n_points": n,
                "bbox_m": {"min": lo.tolist(), "max": hi.tolist()},
                "full": {"file": FULL_PLY, "sha256": shas[FULL_PLY], "n_points": n},
                "reg_subsample": {
                    "file": REG_PLY,
                    "sha256": shas[REG_PLY],
                    "n_points": len(sample),
                    "method": PARAMETERS["reg_method"],
                    "cap": PARAMETERS["reg_cap"],
                },
            }
        )
        return record_bytes(record)

    rehash = [
        *(Rehash(ds / name, sha, "dataset file") for name, sha in ds_shas.items()),
        *(Rehash(stg / name, sha, "staging artifact") for name, sha in stg_shas.items()),
        *(Rehash(tree.scan_ply(s.scan_id), tree.verify_scan(s.scan_id), "scan") for s in scans),
    ]
    published = publish_set(
        out_root, PREFIX, ref_id, [(FULL_PLY, full), (REG_PLY, reg)], RECORD_FILE, make, rehash
    )
    record = ReferenceCloudRecord.model_validate_json(
        (published.directory / RECORD_FILE).read_bytes()
    )
    return RefCloudResult(published, record, _summary(published, record, dataset, tree, colour))


def _summary(
    published: Published,
    rec: ReferenceCloudRecord,
    dataset: E57Dataset,
    tree: StagingTree,
    colour: bool,
) -> list[str]:
    voxels = sorted({s.voxel_m for s in tree.extraction.scan_outputs}, key=lambda v: v or 0.0)
    return [
        _line("wrote", directory=published.directory),
        _line(
            "dataset",
            dataset_id=rec.dataset_id,
            camera_mode=dataset.camera_mode,
            mode=dataset.source_frame_mode,
        ),
        _line(
            "scans",
            n=len(rec.per_scan),
            n_inventory=len(tree.inventory.scans),
            voxel=", ".join("none" if v is None else f"{v:g} m" for v in voxels),
        ),
        _line(
            "full",
            file=rec.full.file,
            n=rec.full.n_points,
            rgb=" and rgb" if colour else "",
            sha=rec.full.sha256,
        ),
        _line(
            "reg",
            file=rec.reg_subsample.file,
            n=rec.reg_subsample.n_points,
            cap=rec.reg_subsample.cap,
            method=rec.reg_subsample.method,
            sha=rec.reg_subsample.sha256,
        ),
    ]


__all__ = [
    "FULL_PLY",
    "PARAMETERS",
    "REG_PLY",
    "TEMPLATES",
    "RefCloudResult",
    "reg_rows",
    "write_reference_cloud",
]
