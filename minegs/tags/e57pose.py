"""``minegs ingest tags triangulate DET_DIR --e57-dataset DATASET_DIR --out-root DIR``: tag corners
in TLS_GLOBAL from the poses of a 0C ``e57_pinhole`` dataset (docs/PHASE10_CONTRACT.md §6.4,
§6.5, §7.1, §8.1, §8.2, AD-3, AD-6, AD-7, AD-14, TH2–TH4, TH11, P10-T24, P10-T25).

Order of work (§8.1: an existing output is refused once the sha256s that decide the output id
are known, before any input is parsed or anything is computed):

1. DET_DIR and DATASET_DIR are directories outside any Phase 8/9 tree. A Phase 0B staging tree is
   refused by name (AD-7), and so is a Phase 3 frame set (its poses are an SfM's, ``--sfm``).
2. The output id's inputs are the sha256s of ``tag_detections.json``, ``manifest.json`` and
   ``build_config.json`` and the digest of the three ``sparse/0`` files, which no 0C record
   names (PO 확인). Then ``tags_<id>/`` is refused when anything is there.
3. The dataset is read through :func:`minegs.site.consume.open_e57_dataset` (build declaration,
   ``camera.mode`` ``e57_pinhole``) before the detections: no detection record of an
   ``e57_spherical`` dataset exists, so its mode is the reason to give.
4. Binding: the detections name this dataset (id, manifest, build_config, ``images_sha256``, every
   image's sha256 and capture group), and every dataset image is re-hashed.
5. ``sparse/0`` holds the dataset's images with PINHOLE or SIMPLE_PINHOLE cameras (P10-T22).
6. TH11: every coordinate of every camera centre in the E57's SOURCE frame is under 4096 m, else
   ``pose_precision_unknown_at_magnitude`` (P10-T25).
7. Each image's size equals its camera's (P10-T23).
8. The tags are triangulated in LOCAL_METRIC, where ``sparse/0`` is written, with one optical centre
   per capture group (TH2: a station's six faces are one centre). The corners are then moved by
   the manifest's ``T_tls_from_local``, a translation, so the angles, lengths and residuals stay.
   ``.ctr`` is the mean of the moved corners (AD-4).
9. ``targets_TLS_GLOBAL.csv`` and ``corners_TLS_GLOBAL.csv`` when a tag is accepted, then
   ``tags.json`` (:func:`minegs.tags.tagset.write_tagset`).

The frame is TLS_GLOBAL because the pose source is the dataset; no option sets it (§6.4). A tag CSV
in the SOURCE frame is never written (§4 D26).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.frames import SE3
from minegs.core.provenance import sha256_file
from minegs.core.publish import Rehash, refuse_existing
from minegs.site import ids as site_ids
from minegs.site.consume import BUILD_CONFIG_FILE, MANIFEST_FILE, E57Dataset, open_e57_dataset
from minegs.site.guard import require_clean
from minegs.site.paths import refuse_phase9_workdir, refuse_visual_tree
from minegs.site.records import (
    TAGSET_THRESHOLDS,
    InputRef,
    LoadedSet,
    TagDetectionRecord,
    current_provenance,
    load_detections,
    record_path,
)
from minegs.tags import tagset
from minegs.tags.colmap_text import read_text_model, require_pinhole
from minegs.tags.detect import STAGING_FILE, identify_source, open_dataset

FRAME = "TLS_GLOBAL"
PARAMETERS: dict[str, Any] = {**tagset.PARAMETERS, "pose_source": "e57_dataset", "frame": FRAME}
MAX_SOURCE_ABS_M: float = TAGSET_THRESHOLDS["max_source_abs_m"]

#: The console lines of the E57 pose source (the others are ``tagset.TEMPLATES``).
TEMPLATES: dict[str, str] = {
    "pose": "  pose source: 0C dataset {dataset_id} (e57_pinhole); frame TLS_GLOBAL",
    "source_abs": (
        "  largest SOURCE coordinate of a camera centre: {value:.6g} m (limit < {limit:g} m, TH11)"
    ),
    "principal_point": (
        "  the E57 principalPoint is read as a continuous pixel position (assumed, not measured; "
        "docs/PHASE10_CONTRACT.md AD-6)"
    ),
}


def _line(key: str, **values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], "tags triangulate console")
    return template.format(**values)


def largest_source_coordinate(centres_tls: np.ndarray, T_tls_from_source: SE3) -> float:
    """TH11: the largest |SOURCE coordinate| of the camera centres, refused from 4096 m on."""
    largest = float(np.abs(T_tls_from_source.inverse().apply(centres_tls)).max())
    if not largest < MAX_SOURCE_ABS_M:
        raise ContractError(
            f"pose_precision_unknown_at_magnitude: a camera centre has the SOURCE coordinate "
            f"{largest:.6g} m, limit < {MAX_SOURCE_ABS_M:g} m (TH11). An E57 may store its poses "
            "in single precision, whose step is 0.49 mm or more there, and the extraction does "
            "not record the precision (docs/PHASE10_CONTRACT.md AD-7, P10-28)"
        )
    return largest


def triangulate_e57(
    det_dir: str | Path, dataset_dir: str | Path, out_root: str | Path
) -> tagset.TriangulateResult:
    """Triangulate the tags of DET_DIR with the poses of DATASET_DIR into ``<out_root>/tags_<id>/``.
    An input that cannot be read is exit 2 (never a traceback)."""
    try:
        return _triangulate(det_dir, dataset_dir, out_root)
    except OSError as e:
        raise ContractError(f"an input cannot be read ({e}); nothing was written") from None


def _bind_detections(
    det: LoadedSet[TagDetectionRecord], dataset: E57Dataset, given: str
) -> dict[str, Path]:
    """The detections are of *dataset* as it is now; ``{image name: path}``, every image hashed."""
    src = det.record.source
    if src.kind != "e57_dataset":
        raise ContractError(
            f"DET_DIR {given}: its detections are of the Phase 3 frame set {src.id}, not of a 0C "
            "dataset; triangulate them with that frame set's SfM (`--sfm`)"
        )
    build_config = [i.sha256 for i in det.record.inputs if i.role == "build_config"]
    problems = []
    if src.id != dataset.dataset_id:
        problems.append(f"dataset_id {src.id!r}, not {dataset.dataset_id!r}")
    if src.record_sha256 != dataset.manifest_sha256:
        problems.append(f"{MANIFEST_FILE} sha256")
    if build_config != [dataset.build_config_sha256]:
        problems.append(f"{BUILD_CONFIG_FILE} sha256")
    if problems:
        raise ContractError(
            f"DET_DIR {given}: its detections were not made from DATASET_DIR {dataset.directory} "
            f"({dataset.dataset_id}) as it is now; different: {'; '.join(problems)}. Detect the "
            "tags of this dataset again"
        )
    opened = open_dataset(dataset.directory, dataset.manifest_sha256)
    detected = {im.name: (im.sha256, im.centre_group) for im in det.record.images}
    if opened.images_sha256 != src.images_sha256 or detected != {
        im.name: (im.sha256, im.centre_group) for im in opened.images
    }:
        raise ContractError(
            f"DET_DIR {given}: its images are not those of dataset {dataset.dataset_id} (sha256 or "
            "capture group)"
        )
    return {im.name: im.path for im in opened.images}


def _to_tls(tag: dict[str, Any], T_tls_from_local: SE3) -> dict[str, Any]:
    """A ``tags[]`` entry with its corners and ``.ctr`` in TLS_GLOBAL (a rejected tag's too)."""
    if tag["corners"] is None:
        return tag
    moved = T_tls_from_local.apply([tag["corners"][c] for c in site_ids.CORNERS])
    return {
        **tag,
        "corners": dict(zip(site_ids.CORNERS, map(tuple, moved.tolist()), strict=True)),
        "ctr": tuple(moved.mean(axis=0).tolist()),
    }


def _triangulate(
    det_dir: str | Path, dataset_dir: str | Path, out_root: str | Path
) -> tagset.TriangulateResult:
    from minegs.ingest.video.sfm.models import SPARSE_FILES, model_digest

    det_given, ds_given = str(det_dir), str(dataset_dir)
    det_path, ds = Path(det_dir), Path(dataset_dir)
    for path, given, what in ((det_path, det_given, "DET_DIR"), (ds, ds_given, "DATASET_DIR")):
        if not path.is_dir():
            raise ContractError(f"{what} {given} is not a directory")
        refuse_visual_tree(path, what)
        refuse_phase9_workdir(path, what)
    det_file = record_path(det_path, TagDetectionRecord)
    if (ds / STAGING_FILE).is_file() and not (ds / MANIFEST_FILE).is_file():
        raise ContractError(
            f"DATASET_DIR {ds_given} is a Phase 0B staging tree: its image poses are in the E57's "
            "SOURCE frame and nothing there declares TLS_GLOBAL. Build a 0C dataset from it "
            "(`minegs dataset from-e57`, camera.mode e57_pinhole; docs/PHASE10_CONTRACT.md AD-7)"
        )
    kind, record_files = identify_source(ds, "DATASET_DIR")
    if kind != "e57_dataset":
        raise ContractError(
            f"DATASET_DIR {ds_given} is a Phase 3 frame set, not a 0C dataset; its poses are those "
            "of its SfM (`--sfm`)"
        )
    ds_shas = {path.name: sha for _role, path, sha in record_files}
    model_dir = ds / "sparse" / "0"
    for name in SPARSE_FILES:
        if not (model_dir / name).is_file():
            raise ContractError(f"DATASET_DIR {ds_given} has no sparse/0/{name}")
    det_sha = sha256_file(det_file)
    model_sha = model_digest(model_dir)

    provenance = current_provenance()
    tags_id = site_ids.output_id(
        tagset.PREFIX, [det_sha, *ds_shas.values(), model_sha], PARAMETERS, provenance=provenance
    )
    refuse_existing(out_root, tagset.PREFIX, tags_id, tagset.RECORD_FILE)

    dataset = open_e57_dataset(ds, ds_shas[MANIFEST_FILE], where="DATASET_DIR")
    T_tls_from_local = SE3.from_matrix(dataset.T_tls_from_local)
    if not np.array_equal(
        dataset.T_tls_from_local, SE3.from_translation(T_tls_from_local.t).matrix()
    ):
        raise ContractError(
            f"DATASET_DIR {ds_given}: coordinate_frames.T_tls_from_local is not a translation; 0C "
            f"writes only a translation, so its {MANIFEST_FILE} was edited"
        )
    det = load_detections(det_path)
    images = _bind_detections(det, dataset, det_given)

    model = read_text_model(model_dir)
    by_name = model.by_name()
    if set(by_name) != set(images):
        odd = sorted(set(by_name) ^ set(images))
        raise ContractError(
            f"DATASET_DIR {ds_given}: sparse/0 and {MANIFEST_FILE} name different images "
            f"({len(odd)}, e.g. {odd[:3]})"
        )
    models_used = require_pinhole(model)
    max_source_abs = largest_source_coordinate(
        T_tls_from_local.apply([im.center for im in by_name.values()]),
        SE3.from_matrix(dataset.T_tls_from_source),
    )
    tagset.require_image_sizes(model, det.record)

    station: dict[str, list[np.ndarray]] = {}
    for im in det.record.images:
        station.setdefault(im.centre_group, []).append(by_name[im.name].center)
    positions = {group: np.mean(centres, axis=0) for group, centres in station.items()}
    tags, n_obs = tagset.triangulate_detections(det.record, model, positions, None)

    published, record = tagset.write_tagset(
        out_root,
        tags_id,
        frame=FRAME,
        pose_source={
            "kind": "e57_dataset",
            "dataset_id": dataset.dataset_id,
            "manifest_sha256": dataset.manifest_sha256,
            "build_config_sha256": dataset.build_config_sha256,
            "camera_mode": dataset.camera_mode,
            "T_tls_from_local": dataset.T_tls_from_local,
        },
        detection={"detection_id": det.record.detection_id, "record_sha256": det_sha},
        preconditions={
            "camera_model": {"models": models_used, "verdict": "pass"},
            "image_size": {"n_images": len(by_name), "verdict": "pass"},
            "360": None,
            "e57": {"max_source_abs_m": max_source_abs, "verdict": "pass"},
            "null_reasons": {"360": "pose_source_e57_dataset"},
        },
        tags=[_to_tls(t, T_tls_from_local) for t in tags],
        inputs=[
            InputRef(role="detections", path_as_given=det_given, sha256=det_sha),
            InputRef(role="e57_dataset", path_as_given=ds_given, sha256=ds_shas[MANIFEST_FILE]),
            InputRef(
                role="build_config",
                path_as_given=os.path.join(ds_given, BUILD_CONFIG_FILE),
                sha256=ds_shas[BUILD_CONFIG_FILE],
            ),
            InputRef(
                role="sparse_model",
                path_as_given=os.path.join(ds_given, "sparse", "0"),
                sha256=model_sha,
            ),
        ],
        rehash=[
            Rehash(det_file, det_sha, "detection record"),
            *(Rehash(path, sha, "dataset file") for _role, path, sha in record_files),
            Rehash(model_dir, model_sha, "dataset sparse model", digest=model_digest),
            *(Rehash(images[im.name], im.sha256, "dataset image") for im in det.record.images),
        ],
        provenance=provenance,
    )
    pose_lines = [
        _line("pose", dataset_id=dataset.dataset_id),
        _line("source_abs", value=max_source_abs, limit=MAX_SOURCE_ABS_M),
        _line("principal_point"),
    ]
    lines = tagset.summary_lines(published, record, pose_lines, n_obs, len(by_name), len(images))
    return tagset.TriangulateResult(published, record, None, lines)


__all__ = [
    "PARAMETERS",
    "TEMPLATES",
    "largest_source_coordinate",
    "triangulate_e57",
]
