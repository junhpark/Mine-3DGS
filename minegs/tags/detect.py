"""``minegs ingest tags detect``: tag36h11 detections of a frame set or a 0C dataset
(docs/PHASE10_CONTRACT.md §6.2, §7.1, §8.1, §8.2, AD-6, AD-14, AD-16, AD-26, TH5, TH6).

Order of work (§8.1: an existing output is refused once the sha256s that decide the output id
are known, before any input is parsed or anything is computed):

1. ``--family`` (tag36h11 only, P10-31) and ``--ids`` (dictionary ids, each once);
2. the OpenCV gate (4.11.x, exit 4) unless a backend is given (Python API only, D7);
3. SOURCE_DIR is a directory outside any Phase 8/9 output tree (AD-26) and outside a Phase 9
   visual WORKDIR (P10-T27, ``phase9_visual_workdir``);
4. which record SOURCE_DIR holds, and the sha256 of that record file, read as bytes and not
   parsed: ``frameset.json`` (Phase 3 frame set) or ``manifest.json`` + ``build_config.json``
   (0C dataset). These shas are the output id's inputs (M1a reading of AD-14 and §8.1, recorded
   in Phase 10 §12.2): the frame set record names ``images_sha256`` and every image's sha256,
   and the dataset's build config is bound to its manifest by ``config_hash``, so no parsed value
   is needed for the id. Then ``det_<id>/`` is refused when anything is there;
5. the source, verified through its record: a frame set by ``load_frameset`` + ``check_frameset``
   (every image re-hashed, no image file the record does not name, crops bound); a 0C dataset by
   ``Manifest.load_dataset``, ``config_hash(build_config.config) == manifest.provenance.config_hash``,
   ``camera.mode == "e57_pinhole"`` (``e57_spherical`` is refused), every manifest image on disk,
   no other image in ``images/``, and every image's bytes among those the build recorded;
6. every image is read once: its bytes are hashed against the verified sha256 and decoded from
   those same bytes (8-bit gray); detection on the image (tag36h11 and the other dictionaries)
   and on its left-right flip (AD-16);
7. a set whose mirrored detections are ≥ 1 and ≥ the normal ones is refused (``mirrored_input``,
   exit 2) and nothing is written;
8. ``det_<id>/tag_detections.json`` is published by ``publish_set`` after the record files and
   every image were hashed again (P10-T119).

Detection rules (§6.2): corners are c0..c3 in cv2.aruco pattern order, stored as ``corners_cv``
(OpenCV integer-centre) and ``corners_uv = corners_cv + 0.5`` (continuous, AD-6, once). Reasons,
first that applies: ``out_of_dictionary`` (an id the 587-id dictionary has not), ``undeclared_id``
(``--ids`` given and the id not in it), ``duplicate_in_image`` (the id appears more than once in
the image: every one is dropped), ``below_min_side`` (shortest side < 20 px, TH5). Other
families' quads are ``other_family`` and the flipped image's quads ``mirrored``; both are recorded
and never accepted. ``centre_group`` is the optical centre of TH2: a 360 crop's
``CropRecord.parent_frame``, a 0C image's capture group (station), a video or image-set image
itself.
"""

from __future__ import annotations

import io
import json
import os
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file, sha256_tree_of
from minegs.core.publish import Published, Rehash, publish_set, refuse_existing
from minegs.site import ids as site_ids
from minegs.site.guard import require_clean
from minegs.site.paths import refuse_phase9_workdir, refuse_visual_tree
from minegs.site.records import (
    DETECTION_REASONS,
    InputRef,
    TagDetectionRecord,
    current_provenance,
    record_bytes,
)
from minegs.tags.detector import (
    MIN_SIDE_PX,
    ArucoBackend,
    Backend,
    Quad,
    detect_image,
    in_dictionary,
    perimeter_rate,
    sorted_quads,
)
from minegs.tags.idlist import require_family, require_ids

RECORD_FILE = TagDetectionRecord.RECORD_FILE
PREFIX = TagDetectionRecord.PREFIX
#: The record files that make SOURCE_DIR a source (Phase 3, Phase 0C, Phase 0B).
FRAMESET_FILE = "frameset.json"
MANIFEST_FILE = "manifest.json"
BUILD_CONFIG_FILE = "build_config.json"
STAGING_FILE = "extraction_manifest.json"
#: Image modes PIL decodes to 8-bit gray without losing range (16-bit and float are refused).
_EIGHT_BIT_MODES = frozenset({"1", "L", "LA", "P", "PA", "RGB", "RGBA", "RGBX", "CMYK", "YCbCr"})

SourceKind = Literal["frameset", "e57_dataset"]


@dataclass(frozen=True)
class _Image:
    name: str
    path: Path
    sha256: str
    centre_group: str


@dataclass(frozen=True)
class _Source:
    kind: SourceKind
    id: str
    record_sha256: str
    images_sha256: str
    images: tuple[_Image, ...]
    what: str  # e.g. "frame set fs_… (video360)"


@dataclass(frozen=True)
class DetectResult:
    published: Published
    record: TagDetectionRecord
    lines: list[str]


#: Every console line of ``tags detect``; each is checked by the AD-25 guard where it is used.
TEMPLATES: dict[str, str] = {
    "wrote": "tags detect: wrote {directory}",
    "source": "  source: {what}, {n_images} images (images_sha256 {images_sha256})",
    "detector": (
        "  detector: {family} ({dictionary}), cv2 {cv2_version}, maxCorrectionBits "
        "{max_correction_bits}, errorCorrectionRate {error_correction_rate}, {corner_refinement}, "
        "min side {min_side_px} px, minMarkerPerimeterRate 80/max(W,H)"
    ),
    "accepted": "  accepted: {n} detections of {n_tags} tags: {tags}",
    "rejected": "  rejected: {n} ({counts})",
    "mirrored": "  mirrored check: {n_mirrored} mirrored, {n_normal} normal detections",
}


def _line(key: str, **values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], "tags detect console")
    return template.format(**values)


# ---------------------------------------------------------------- source


def _sha(path: Path, what: str) -> str:
    try:
        return sha256_file(path)
    except OSError as e:
        raise ContractError(f"{what} {path} cannot be read ({e})") from None


def identify_source(
    src: Path, what: str = "SOURCE_DIR"
) -> tuple[SourceKind, list[tuple[str, Path, str]]]:
    """The source kind and its record files ``(role, path, sha256)``, hashed without parsing.
    *what* names the directory in the messages."""
    fs = src / FRAMESET_FILE
    mf = src / MANIFEST_FILE
    has_fs, has_mf = fs.is_file(), mf.is_file()
    if has_fs and has_mf:
        raise ContractError(
            f"{what} {src} holds both {FRAMESET_FILE} and {MANIFEST_FILE}; it is neither one "
            "Phase 3 frame set nor one 0C dataset"
        )
    if has_fs:
        return "frameset", [("source", fs, _sha(fs, "frame set record"))]
    if has_mf:
        bc = src / BUILD_CONFIG_FILE
        if not bc.is_file():
            raise ContractError(
                f"{what} {src} has a {MANIFEST_FILE} but no {BUILD_CONFIG_FILE}: only a 0C "
                "dataset built by `minegs dataset from-e57` (camera.mode e57_pinhole) is a tag "
                "source; an image-only dataset has no build declaration to verify"
            )
        return "e57_dataset", [
            ("source", mf, _sha(mf, "dataset manifest")),
            ("build_config", bc, _sha(bc, "dataset build config")),
        ]
    if (src / STAGING_FILE).is_file():
        raise ContractError(
            f"{what} {src} is a Phase 0B staging tree; tags are detected in a 0C dataset "
            "(build it with `minegs dataset from-e57`, camera.mode e57_pinhole) or a Phase 3 "
            "frame set (docs/PHASE10_CONTRACT.md §7.1, AD-7)"
        )
    raise ContractError(
        f"{what} {src} is neither a Phase 3 frame set ({FRAMESET_FILE}) nor a 0C dataset "
        f"({MANIFEST_FILE} + {BUILD_CONFIG_FILE})"
    )


def centre_groups(rec: Any) -> dict[str, str]:
    """``image name → centre_group`` of a frame set (TH2): enumerated kinds only, fail closed."""
    names = [e.name for e in rec.images]
    if rec.kind == "video360":
        by_crop = {c.name: c.parent_frame for c in rec.crops}
        missing = [n for n in names if n not in by_crop]
        if missing:
            raise ContractError(
                f"frame set {rec.frameset_id} (video360): {len(missing)} image(s) have no crop "
                f"record (e.g. {missing[:3]}), so their panorama (optical centre) is unknown"
            )
        return {n: by_crop[n] for n in names}
    if rec.kind in ("video", "image_set"):
        return {n: n for n in names}
    raise ContractError(
        f"frame set {rec.frameset_id}: kind {rec.kind!r} is not one `tags detect` knows "
        "(video, video360, image_set); its optical centres are not defined here"
    )


def _open_frameset(src: Path, record_sha: str) -> _Source:
    from minegs.ingest.video.models import check_frameset, load_frameset

    rec, fs_dir = load_frameset(src)
    check_frameset(rec, fs_dir)
    groups = centre_groups(rec)
    root = rec.image_root(fs_dir)
    images = tuple(_Image(e.name, root / e.name, e.sha256, groups[e.name]) for e in rec.images)
    return _Source(
        kind="frameset",
        id=rec.frameset_id,
        record_sha256=record_sha,
        images_sha256=rec.images_sha256,
        images=images,
        what=f"frame set {rec.frameset_id} ({rec.kind})",
    )


def open_dataset(src: Path, manifest_sha: str) -> _Source:
    """A 0C ``e57_pinhole`` dataset as a source: its declaration and every image verified."""
    from minegs.core.config import config_hash
    from minegs.core.manifest import Manifest
    from minegs.ingest.video.models import IMAGE_SUFFIXES

    manifest = Manifest.load_dataset(src)
    bc_path = src / BUILD_CONFIG_FILE
    try:
        data = json.loads(bc_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ContractError(f"{bc_path} is not readable JSON ({e})") from None
    config = data.get("config") if isinstance(data, dict) else None
    if not isinstance(config, dict):
        raise ContractError(f"{bc_path} has no config block; it is not a 0C build declaration")
    if config_hash(config) != manifest.provenance.config_hash:
        raise ContractError(
            f"{bc_path}: its config hashes to {config_hash(config)[:12]}, but the manifest's "
            f"provenance.config_hash is {manifest.provenance.config_hash[:12]!r}; this is not the "
            "declaration the dataset was built from"
        )
    camera = config.get("camera")
    mode = camera.get("mode") if isinstance(camera, dict) else None
    if mode != "e57_pinhole":
        raise ContractError(
            f"dataset {manifest.dataset_id}: camera.mode is {mode!r}; tags are detected only in "
            "an e57_pinhole dataset (pinhole faces with known K). An e57_spherical dataset's "
            "panorama convention enters every distance directly and is refused "
            "(docs/PHASE10_CONTRACT.md AD-7, AD-16)"
        )
    image_root = src / "images"
    names = manifest.all_images()
    on_disk = {
        p.relative_to(image_root).as_posix()
        for p in image_root.rglob("*")
        if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES
    }
    surplus = sorted(on_disk - set(names))
    if surplus:
        raise ContractError(
            f"dataset {manifest.dataset_id}: {len(surplus)} image(s) in {image_root} are not in "
            f"the manifest (e.g. {surplus[:3]})"
        )
    recorded = {a.sha256 for a in manifest.provenance.source_assets}
    images: list[_Image] = []
    for name in names:
        path = image_root / name
        if not path.is_file():
            raise ContractError(f"dataset {manifest.dataset_id}: manifest image {name} is missing")
        sha = _sha(path, "dataset image")
        if sha not in recorded:
            raise ContractError(
                f"dataset {manifest.dataset_id}: {name} hashes to {sha[:12]}, which is not an image "
                "this dataset was built from (manifest provenance.source_assets)"
            )
        images.append(_Image(name, path, sha, manifest.group_of(name)))
    return _Source(
        kind="e57_dataset",
        id=manifest.dataset_id,
        record_sha256=manifest_sha,
        images_sha256=sha256_tree_of({im.name: im.sha256 for im in images}),
        images=tuple(images),
        what=f"0C dataset {manifest.dataset_id} (e57_pinhole)",
    )


def _decode(data: bytes, name: str) -> np.ndarray:
    """8-bit gray pixels of an image file's bytes, refused when PIL cannot read them as such."""
    from PIL import Image

    try:
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            if im.mode not in _EIGHT_BIT_MODES:
                raise ContractError(
                    f"image {name}: mode {im.mode!r} is not an 8-bit image; tags are detected in "
                    "8-bit gray (a frame set or dataset image is 8-bit)"
                )
            gray = np.asarray(im.convert("L"), dtype=np.uint8)
    except ContractError:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as e:
        raise ContractError(f"image {name} cannot be decoded ({type(e).__name__}: {e})") from None
    return np.ascontiguousarray(gray)


# ---------------------------------------------------------------- detection records


def _detection(image: str, tag: int, q: Quad, reason: str | None) -> dict[str, Any]:
    cv = [list(c) for c in q.corners]
    uv = [[x + 0.5, y + 0.5] for x, y in q.corners]  # AD-6, the only conversion
    d: dict[str, Any] = {
        "image": image,
        "tag_id": f"T{tag}",
        "corners_cv": cv,
        "corners_uv": uv,
        "side_px_min": q.side_px_min(),
        "status": "accepted" if reason is None else "rejected",
        "reason": reason,
    }
    if reason is None:
        d["null_reasons"] = {"reason": "accepted"}
    return d


def _classify(
    normal: Sequence[Quad], declared: frozenset[int] | None
) -> list[tuple[Quad, str | None]]:
    counts = Counter(q.marker_id for q in normal)
    out: list[tuple[Quad, str | None]] = []
    for q in sorted_quads(normal):
        if not in_dictionary(q.marker_id):
            reason: str | None = "out_of_dictionary"
        elif declared is not None and q.marker_id not in declared:
            reason = "undeclared_id"
        elif counts[q.marker_id] > 1:
            reason = "duplicate_in_image"
        elif q.side_px_min() < MIN_SIDE_PX:
            reason = "below_min_side"
        else:
            reason = None
        out.append((q, reason))
    return out


def _parameters(family: str, declared: list[int] | None, config: dict[str, Any], kind: str) -> dict:
    """The parameters of the output id: everything that decides the detections but the inputs."""
    return {
        "family": family,
        "ids": None if declared is None else [f"T{n}" for n in declared],
        "source_kind": kind,
        "detector": {k: v for k, v in config.items() if k != "numpy_version"},
        "perimeter_rule": "80/max(W,H)",
    }


def detect_tags(
    source: str | Path,
    out_root: str | Path,
    *,
    family: str,
    ids: Sequence[int] | None = None,
    backend: Backend | None = None,
) -> DetectResult:
    """Detect tags in SOURCE_DIR and publish ``<out_root>/det_<id>/tag_detections.json``.

    ``source`` is kept verbatim as ``inputs[].path_as_given`` (a triangulation finds the frame set
    through it). ``backend`` replaces OpenCV in tests (Python API only; the CLI always uses the
    gated cv2 backend).
    """
    family = require_family(family)
    declared = None if ids is None else sorted(require_ids(ids))
    if backend is None:
        from minegs.tags.cv2gate import require_cv2

        backend = ArucoBackend(require_cv2())
    config = backend.config()

    as_given = str(source)
    src = Path(source)
    if not src.is_dir():
        raise ContractError(f"SOURCE_DIR {as_given} is not a directory")
    refuse_visual_tree(src, "SOURCE_DIR")
    refuse_phase9_workdir(src, "SOURCE_DIR")
    kind, record_files = identify_source(src)

    provenance = current_provenance(cv2_version=backend.version)
    det_id = site_ids.output_id(
        PREFIX,
        [sha for _, _, sha in record_files],
        _parameters(family, declared, config, kind),
        provenance=provenance,
    )
    refuse_existing(out_root, PREFIX, det_id, RECORD_FILE)

    record_sha = record_files[0][2]
    try:
        if kind == "frameset":
            opened = _open_frameset(src, record_sha)
        else:
            opened = open_dataset(src, record_sha)
    except OSError as e:
        raise ContractError(f"SOURCE_DIR {as_given}: an input cannot be read ({e})") from None
    # The record files once more: the source was parsed from the bytes these name.
    for _role, path, sha in record_files:
        if _sha(path, "source record") != sha:
            raise ContractError(f"{path} changed while it was read; nothing was written")

    allowed = None if declared is None else frozenset(declared)
    images: list[dict[str, Any]] = []
    detections: list[dict[str, Any]] = []
    rates: dict[str, float] = {}
    for im in opened.images:
        try:
            data = im.path.read_bytes()
        except OSError as e:
            raise ContractError(f"image {im.name} cannot be read ({e})") from None
        if site_ids.sha256_hex(data) != im.sha256:
            raise ContractError(
                f"image {im.name} changed after its record was verified (sha256 "
                f"{site_ids.sha256_hex(data)[:12]}, record {im.sha256[:12]}); nothing was written"
            )
        gray = _decode(data, im.name)
        h, w = gray.shape
        rates[f"{w}x{h}"] = perimeter_rate(w, h)
        normal, others, mirrored = detect_image(backend, gray)
        rows = [_detection(im.name, q.marker_id, q, r) for q, r in _classify(normal, allowed)]
        rows += [
            _detection(im.name, q.marker_id, q, "other_family")
            for _fam, q in sorted(others, key=lambda fq: (fq[0], fq[1].marker_id, fq[1].corners))
        ]
        rows += [_detection(im.name, q.marker_id, q, "mirrored") for q in sorted_quads(mirrored)]
        n_acc = sum(1 for r in rows if r["status"] == "accepted")
        images.append(
            {
                "name": im.name,
                "sha256": im.sha256,
                "width": int(w),
                "height": int(h),
                "centre_group": im.centre_group,
                "n_accepted": n_acc,
                "n_rejected": len(rows) - n_acc,
            }
        )
        detections.extend(rows)

    reasons = Counter(d["reason"] for d in detections if d["reason"] is not None)
    by_id = Counter(d["tag_id"] for d in detections if d["reason"] == "mirrored")
    n_mirrored = reasons["mirrored"]
    n_normal = sum(1 for d in detections if d["reason"] not in ("mirrored", "other_family"))
    if n_mirrored >= 1 and n_mirrored >= n_normal:
        raise ContractError(
            f"mirrored_input: {n_mirrored} tag36h11 detections in the left-right flipped images "
            f"and {n_normal} in the images as given; a mirrored image set (a flipped export or "
            "a mirrored panorama convention) is refused and nothing was written "
            "(docs/PHASE10_CONTRACT.md AD-16)"
        )

    body: dict[str, Any] = {
        "source": {
            "kind": opened.kind,
            "id": opened.id,
            "record_sha256": opened.record_sha256,
            "images_sha256": opened.images_sha256,
        },
        "detector": {**config, "perimeter_rate_by_size": dict(sorted(rates.items()))},
        "images": images,
        "detections": detections,
        "reason_counts": {r: reasons.get(r, 0) for r in DETECTION_REASONS},
        "mirrored_check": {
            "n_mirrored": n_mirrored,
            "n_normal": n_normal,
            "by_id": dict(sorted(by_id.items(), key=lambda kv: int(kv[0][1:]))),
        },
    }
    inputs = [
        InputRef(
            role=role,
            path_as_given=as_given if role == "source" else os.path.join(as_given, path.name),
            sha256=sha,
        )
        for role, path, sha in record_files
    ]
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def make(published: list[tuple[str, str]], method: str) -> bytes:
        record = TagDetectionRecord.model_validate(
            {
                "detection_id": det_id,
                "created_at": created_at,
                "inputs": [i.model_dump(mode="json") for i in inputs],
                "members": [],
                "publish_method": method,
                "provenance": provenance.model_dump(mode="json"),
                **body,
            }
        )
        return record_bytes(record)

    rehash = [Rehash(path, sha, "source record") for _, path, sha in record_files]
    rehash += [Rehash(im.path, im.sha256, "image") for im in opened.images]
    published = publish_set(out_root, PREFIX, det_id, [], RECORD_FILE, make, rehash)
    record = TagDetectionRecord.model_validate_json(
        (published.directory / RECORD_FILE).read_bytes()
    )
    return DetectResult(published, record, _summary(published, record, opened))


def _summary(published: Published, rec: TagDetectionRecord, src: _Source) -> list[str]:
    accepted = [d for d in rec.detections if d.status == "accepted"]
    tags = site_ids.sorted_tag_ids({d.tag_id for d in accepted})
    counts = rec.reason_counts.model_dump(exclude={"null_reasons"})
    det = rec.detector
    return [
        _line("wrote", directory=published.directory),
        _line("source", what=src.what, n_images=len(rec.images), images_sha256=src.images_sha256),
        _line(
            "detector",
            family=det.family,
            dictionary=det.dictionary,
            cv2_version=det.cv2_version,
            max_correction_bits=det.max_correction_bits,
            error_correction_rate=det.error_correction_rate,
            corner_refinement=det.corner_refinement,
            min_side_px=det.min_side_px,
        ),
        _line(
            "accepted",
            n=len(accepted),
            n_tags=len(tags),
            tags=", ".join(tags) if tags else "none",
        ),
        _line(
            "rejected",
            n=sum(counts.values()),
            counts=", ".join(f"{k} {v}" for k, v in counts.items()),
        ),
        _line(
            "mirrored",
            n_mirrored=rec.mirrored_check.n_mirrored,
            n_normal=rec.mirrored_check.n_normal,
        ),
    ]


__all__ = [
    "TEMPLATES",
    "DetectResult",
    "centre_groups",
    "detect_tags",
    "identify_source",
    "open_dataset",
]
