"""``minegs ingest tags triangulate DET_DIR --sfm SFM_DIR --out-root DIR``: tag corners in the SfM
frame (docs/PHASE10_CONTRACT.md §6.4, §6.5, §7.1, §8.1, §8.2, AD-2–AD-4, AD-14, TH2–TH4,
TH7–TH10, Q47, Q49, Q51).

Order of work (§8.1: an existing output is refused once the sha256s that decide the output id
are known, before any input is parsed or anything is computed):

1. DET_DIR and SFM_DIR are directories outside any Phase 8/9 output tree (AD-26) and outside a
   Phase 9 visual WORKDIR (P10-T27, ``phase9_visual_workdir``); DET_DIR has its record (a
   ``det_`` directory without ``tag_detections.json`` is incomplete, 미완료, and refused).
2. The output id's inputs are the sha256s of the two record files, read as bytes and not parsed:
   ``tag_detections.json`` and ``sfm.json`` (M1a reading of AD-14 and §8.1, recorded in Phase 10
   §12.2, PO 확인). The detection record names its frame set's ``frameset.json`` sha256 and
   ``images_sha256``; the SfM record names ``frameset_id``, ``images_sha256`` and
   ``model_sha256``. Then ``tags_<id>/`` is refused when anything is there.
3. Binding (D6, PQ3): the frame set is the one the detections were made from, found through the
   detection record's ``inputs[role=source].path_as_given`` (absolute as is; relative against the
   current folder, as ``tags detect`` was given it) and refused unless its ``frameset.json``
   hashes to ``source.record_sha256``; it is checked by ``check_frameset`` (every image
   re-hashed) and must be outside a Phase 8/9 tree or Phase 9 WORKDIR too. The detections,
   the frame set and the SfM record must name one frame set (id and ``images_sha256``), and
   ``check_sfm`` re-hashes the model.
4. Frame-set kinds are enumerated (Q47, fail closed): ``video`` and ``image_set`` (an optical
   centre per image), ``video360`` (an optical centre per panorama, with the 360
   preconditions). ``combined`` is refused (its rules are M3-b's, P10-32) and so is any kind not
   listed.
5. Every camera of ``cameras.txt`` is PINHOLE or SIMPLE_PINHOLE (P10-T22), before any K is read.
6. 360 only: TH7–TH10 from ``images.txt``, ``cameras.txt`` and the CropRecords
   (:mod:`minegs.tags.rig360`), before any detection is processed. The one line with every
   measured value is printed first, pass or not (Q51 (a)); a failure is one exit-2 message with
   every value and limit (Q49 (a)).
7. Each registered image's size equals its camera's (P10-T23).
8. Detections → corners → gates (:mod:`minegs.tags.triangulate`) → ``targets_SFM_INTERNAL.csv``
   and ``corners_SFM_INTERNAL.csv`` when at least one tag is accepted, then ``tags.json``,
   published by ``publish_set`` after every input was hashed again (P10-T119). With no tag
   accepted the command still writes ``tags.json`` (every tag with its reasons, ``outputs []``)
   and exits 0 (§7.1 "받은 태그 ≥ 1 일 때"; D9: Q51's "0 검출 … 로 뒤에서 exit 2 가 되어도" is
   conditional and does not change §7.1, and the 360 line is printed before either way).

The E57 pose source (``--e57-dataset``, M1b) is :mod:`minegs.tags.e57pose`; it shares steps 7 and 8
with this module.

The frame is SFM_INTERNAL, from the pose source only (§6.4); no option sets it. Only accepted
detections in registered images are observations; a tag with accepted detections but no
registered image stays in ``tags[]`` with ``n_centres 0``.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.publish import Published, Rehash, publish_set, refuse_existing
from minegs.site import ids as site_ids
from minegs.site.csvio import points_csv_bytes
from minegs.site.guard import require_clean
from minegs.site.paths import refuse_phase9_workdir, refuse_visual_tree
from minegs.site.records import (
    InputRef,
    Phase10Provenance,
    TagDetectionRecord,
    TagSetRecord,
    current_provenance,
    load_detections,
    record_bytes,
    record_path,
)
from minegs.tags.colmap_text import TextModel, k_matrix, read_text_model, require_pinhole
from minegs.tags.rig360 import Preconditions360, rig_preconditions
from minegs.tags.triangulate import (
    MAX_RMS_MRAD,
    MIN_ANGLE_DEG,
    MIN_CENTRES,
    Observation,
    triangulate_tag,
)

RECORD_FILE = TagSetRecord.RECORD_FILE
PREFIX = TagSetRecord.PREFIX
FRAME = "SFM_INTERNAL"
FRAMESET_FILE = "frameset.json"
SFM_FILE = "sfm.json"
#: The parameters of the output id (the thresholds enter through ``thresholds_id``).
PARAMETERS: dict[str, Any] = {
    "pose_source": "colmap_sfm",
    "frame": FRAME,
    "corner_fit": "per corner: rays least squares, then Gauss-Newton px least squares",
    "corner_sigma_px": 0.5,
}

CentreRule = Literal["image", "parent"]


@dataclass(frozen=True)
class TriangulateResult:
    published: Published
    record: TagSetRecord
    #: The 360 line (Q51), also given to ``emit`` as soon as it was measured; None otherwise.
    preconditions_line: str | None
    lines: list[str]


#: Every console template of ``tags triangulate``; each is checked by the AD-25 guard where used.
TEMPLATES: dict[str, str] = {
    "wrote": "tags triangulate: wrote {directory}",
    "pose": (
        "  pose source: SfM {sfm_id} of frame set {frameset_id} ({kind}); frame SFM_INTERNAL "
        "(the SfM model's units and scale)"
    ),
    "detections": (
        "  detections {detection_id}: {n_obs} accepted detections in {n_reg} registered images "
        "({n_unreg} images not registered)"
    ),
    "accepted": "  accepted: {n} tags: {tags}",
    "rejected": "  rejected: {n} tags",
    "tag": "    {tag_id}: {reasons}",
    "too_few_centres": "too_few_centres (seen from {n} optical centres, needs {limit})",
    "intersection_angle_below_min": (
        "intersection_angle_below_min (max angle {angle:.4g} deg, needs {limit:g})"
    ),
    "reprojection_rms_exceeded": (
        "reprojection_rms_exceeded (rms {rms:.4g} mrad over {limit:g}: id 중복 또는 자세 불일치 의심)"
    ),
    "outputs": "  outputs: {files}",
    "no_outputs": "  outputs: none (no tag accepted; tags.json records every tag with its reasons)",
}


def _line(key: str, **values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], "tags triangulate console")
    return template.format(**values)


# ---------------------------------------------------------------- inputs


def _read(path: Path, what: str) -> bytes:
    try:
        return path.read_bytes()
    except OSError as e:
        raise ContractError(f"{what} {path} cannot be read ({e})") from None


def _parse(cls: Any, path: Path, data: bytes) -> Any:
    """A Phase 3 record from the bytes that were hashed (never a second read)."""
    try:
        raw = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ContractError(f"{path}: not readable as {cls.__name__} ({e})") from None
    if not isinstance(raw, dict):
        raise ContractError(f"{path}: not readable as {cls.__name__} (not a JSON object)")
    try:
        return cls.from_dict(raw)
    except ContractError as e:
        raise ContractError(f"{path}: {e}") from None
    except Exception as e:  # pydantic ValidationError and the like: the record is refused
        raise ContractError(f"{path}: not a valid {cls.__name__}: {e}") from None


def centre_rule(rec: Any) -> CentreRule:
    """Q47 (fail closed): the optical-centre rule (TH2) of a frame set kind; others are refused."""
    kind = rec.kind
    if kind == "video360":
        return "parent"
    if kind in ("video", "image_set"):
        return "image"
    if kind == "combined":
        raise ContractError(
            f"frame set {rec.frameset_id}: kind 'combined' is refused by `tags triangulate --sfm`; "
            "the rules for a combined frame set (optical centres per part, TH7-TH10 on the crops "
            "only) are M3-b's (docs/PHASE10_CONTRACT.md P10-32, Q47)"
        )
    raise ContractError(
        f"frame set {rec.frameset_id}: kind {kind!r} is not one `tags triangulate --sfm` knows "
        "(video, image_set, video360); its optical centres and preconditions are not defined, so "
        "it is refused (docs/PHASE10_CONTRACT.md Q47)"
    )


def _check_tree(path: Path, what: str) -> None:
    refuse_visual_tree(path, what)
    refuse_phase9_workdir(path, what)


def triangulate_tags(
    det_dir: str | Path,
    sfm_dir: str | Path,
    out_root: str | Path,
    *,
    emit: Callable[[str], None] | None = None,
) -> TriangulateResult:
    """Triangulate the tags of DET_DIR with the poses of SFM_DIR into ``<out_root>/tags_<id>/``.

    *emit* receives the 360 precondition line as soon as it is measured, before any detection
    is processed and before a refusal (the CLI prints it; Q51). An input that cannot be read is
    exit 2 (never a traceback).
    """
    try:
        return _triangulate(det_dir, sfm_dir, out_root, emit)
    except OSError as e:
        raise ContractError(f"an input cannot be read ({e}); nothing was written") from None


def _triangulate(
    det_dir: str | Path,
    sfm_dir: str | Path,
    out_root: str | Path,
    emit: Callable[[str], None] | None,
) -> TriangulateResult:
    from minegs.ingest.video.models import FrameSetRecord, check_frameset
    from minegs.ingest.video.sfm.models import SfmRecord, check_sfm, model_digest

    det_given, sfm_given = str(det_dir), str(sfm_dir)
    det_path, sfm_path = Path(det_dir), Path(sfm_dir)
    for path, given, what in ((det_path, det_given, "DET_DIR"), (sfm_path, sfm_given, "SFM_DIR")):
        if not path.is_dir():
            raise ContractError(f"{what} {given} is not a directory")
        _check_tree(path, what)
    det_file = record_path(det_path, TagDetectionRecord)
    sfm_file = sfm_path / SFM_FILE
    if not sfm_file.is_file():
        raise ContractError(
            f"SFM_DIR {sfm_given} is not a Phase 3 SfM output (no {SFM_FILE}); give the "
            "directory `minegs ingest video sfm` wrote"
        )
    det_sha = site_ids.sha256_hex(_read(det_file, "detection record"))
    sfm_bytes = _read(sfm_file, "SfM record")
    sfm_sha = site_ids.sha256_hex(sfm_bytes)

    provenance = current_provenance()
    tags_id = site_ids.output_id(PREFIX, [det_sha, sfm_sha], PARAMETERS, provenance=provenance)
    refuse_existing(out_root, PREFIX, tags_id, RECORD_FILE)

    # ---- parse and bind (D6)
    det = load_detections(det_path)
    if det.record_sha256 != det_sha:
        raise ContractError(f"{det_file} changed while it was read; nothing was written")
    sfm_rec = _parse(SfmRecord, sfm_file, sfm_bytes)
    src = det.record.source
    if src.kind != "frameset":
        raise ContractError(
            f"DET_DIR {det_given}: its detections are of the 0C dataset {src.id}, not of a Phase 3 "
            "frame set; detections of a 0C e57_pinhole dataset are triangulated with the poses of "
            "that dataset (`--e57-dataset`, stage M1b), not with --sfm"
        )
    sources = [i for i in det.record.inputs if i.role == "source"]
    if len(sources) != 1 or sources[0].sha256 != src.record_sha256:
        raise ContractError(
            f"DET_DIR {det_given}: its record does not name one source input with the sha256 of "
            "its source record; it is not a `tags detect` record"
        )
    fs_given = sources[0].path_as_given
    fs_path = Path(fs_given)
    if not (fs_path / FRAMESET_FILE).is_file():
        raise ContractError(
            f"the frame set the detections were made from ({fs_given!r}, as `tags detect` was "
            f"given it) is not a frame set from {os.getcwd()}; a relative SOURCE_DIR is read "
            "against the current folder, so run triangulate from the folder `tags detect` ran "
            "in, or give `tags detect` an absolute path (docs/PHASE10_CONTRACT.md §6.0)"
        )
    _check_tree(fs_path, "the detections' frame set")
    fs_file = fs_path / FRAMESET_FILE
    fs_bytes = _read(fs_file, "frame set record")
    if site_ids.sha256_hex(fs_bytes) != src.record_sha256:
        raise ContractError(
            f"the frame set at {fs_given} is not the one the detections were made from: its "
            f"{FRAMESET_FILE} hashes to {site_ids.sha256_hex(fs_bytes)[:12]}, the detections name "
            f"{src.record_sha256[:12]}"
        )
    rec_fs = _parse(FrameSetRecord, fs_file, fs_bytes)
    check_frameset(rec_fs, fs_path)
    if rec_fs.frameset_id != src.id or rec_fs.images_sha256 != src.images_sha256:
        raise ContractError(
            f"the frame set at {fs_given} ({rec_fs.frameset_id}) is not the one the detections "
            f"name ({src.id}, images_sha256 {src.images_sha256[:12]})"
        )
    if sfm_rec.frameset_id != rec_fs.frameset_id or sfm_rec.images_sha256 != rec_fs.images_sha256:
        raise ContractError(
            f"the detections and the SfM are of different frame sets: the detections are of "
            f"{rec_fs.frameset_id} (images_sha256 {rec_fs.images_sha256[:12]}), SfM "
            f"{sfm_rec.sfm_id} reconstructed {sfm_rec.frameset_id} (images_sha256 "
            f"{sfm_rec.images_sha256[:12]}); triangulate needs the SfM of the frame set the "
            "detections were made from (docs/PHASE10_CONTRACT.md §8.2)"
        )
    model_dir = check_sfm(sfm_rec, sfm_path, images_sha256=rec_fs.images_sha256)
    fs_sha = {e.name: e.sha256 for e in rec_fs.images}
    det_images = {im.name: im for im in det.record.images}
    if set(det_images) != set(fs_sha) or any(det_images[n].sha256 != s for n, s in fs_sha.items()):
        raise ContractError(
            f"DET_DIR {det_given}: its images are not those of frame set {rec_fs.frameset_id}"
        )

    # ---- kinds (Q47) and optical centres (TH2)
    rule = centre_rule(rec_fs)
    if rule == "parent":
        parent_of = {c.name: c.parent_frame for c in rec_fs.crops}
        missing = [n for n in fs_sha if n not in parent_of]
        if missing:
            raise ContractError(
                f"frame set {rec_fs.frameset_id} (video360): {len(missing)} image(s) have no crop "
                f"record (e.g. {missing[:3]}), so their panorama (optical centre) is unknown"
            )
        centre_of = {n: parent_of[n] for n in fs_sha}
    else:
        centre_of = {n: n for n in fs_sha}
    wrong = [n for n, im in det_images.items() if im.centre_group != centre_of[n]]
    if wrong:
        raise ContractError(
            f"DET_DIR {det_given}: the optical centres it records differ from the frame set's "
            f"(e.g. {wrong[:3]})"
        )

    # ---- the model: cameras.txt and images.txt only (P10-T20), pinhole cameras (P10-T22)
    model = read_text_model(model_dir)
    by_name = model.by_name()
    stray = sorted(set(by_name) - set(fs_sha))
    if stray:
        raise ContractError(
            f"the SfM model at {model_dir} registers {len(stray)} image(s) frame set "
            f"{rec_fs.frameset_id} does not have (e.g. {stray[:3]})"
        )
    models_used = require_pinhole(model)

    # ---- 360 preconditions before any detection is processed (Q51), every value (Q49)
    pre: Preconditions360 | None = None
    line: str | None = None
    if rule == "parent":
        pano = json.loads(fs_bytes.decode("utf-8-sig")).get("pano_convention")  # verbatim
        if not isinstance(pano, dict):
            raise ContractError(f"frame set {rec_fs.frameset_id} (video360) has no pano_convention")
        pre = rig_preconditions(rec_fs.crops, model, pano)
        line = pre.one_line()
        if emit is not None:
            emit(line)
        if not pre.passed:
            raise ContractError(pre.refusal_message())

    # ---- image size = camera size (P10-T23)
    require_image_sizes(model, det.record)

    # ---- detections → observations → tags
    if pre is not None:
        positions = {p: par.centre for p, par in pre.parents.items()}
        pano_frames: dict[str, np.ndarray] | None = {
            p: par.R_world_from_pano for p, par in pre.parents.items()
        }
    else:
        positions = {n: im.center for n, im in by_name.items()}
        pano_frames = None
    tags, n_obs = triangulate_detections(det.record, model, positions, pano_frames)
    null_reasons = {"e57": "pose_source_colmap_sfm"}
    if pre is None:
        null_reasons["360"] = "not_360"
    inputs = [
        InputRef(role="detections", path_as_given=det_given, sha256=det_sha),
        InputRef(role="sfm", path_as_given=sfm_given, sha256=sfm_sha),
        InputRef(
            role="sfm_model",
            path_as_given=os.path.join(sfm_given, sfm_rec.model_dir),
            sha256=sfm_rec.model_sha256,
        ),
        InputRef(role="frameset", path_as_given=fs_given, sha256=src.record_sha256),
    ]
    image_root = rec_fs.image_root(fs_path)
    rehash = [
        Rehash(det_file, det_sha, "detection record"),
        Rehash(sfm_file, sfm_sha, "SfM record"),
        Rehash(fs_file, src.record_sha256, "frame set record"),
        Rehash(model_dir, sfm_rec.model_sha256, "SfM model", digest=model_digest),
        *(Rehash(image_root / e.name, e.sha256, "frame set image") for e in rec_fs.images),
    ]
    published, record = write_tagset(
        out_root,
        tags_id,
        frame=FRAME,
        pose_source={
            "kind": "colmap_sfm",
            "sfm_id": sfm_rec.sfm_id,
            "model_sha256": sfm_rec.model_sha256,
            "frameset_id": rec_fs.frameset_id,
        },
        detection={"detection_id": det.record.detection_id, "record_sha256": det_sha},
        preconditions={
            "camera_model": {"models": models_used, "verdict": "pass"},
            "image_size": {"n_images": len(by_name), "verdict": "pass"},
            "360": None if pre is None else pre.record_block(),
            "e57": None,
            "null_reasons": null_reasons,
        },
        tags=tags,
        inputs=inputs,
        rehash=rehash,
        provenance=provenance,
    )
    pose = _line("pose", sfm_id=sfm_rec.sfm_id, frameset_id=rec_fs.frameset_id, kind=rec_fs.kind)
    lines = summary_lines(published, record, [pose], n_obs, len(by_name), len(fs_sha))
    return TriangulateResult(published, record, line, lines)


# ---------------------------------------------------------------- shared by both pose sources


def require_image_sizes(model: TextModel, det: TagDetectionRecord) -> None:
    """P10-T23: each image of *model* has the size of its camera, as it was detected."""
    size_of = {im.name: (im.width, im.height) for im in det.images}
    mismatched = []
    for name, im in model.by_name().items():
        cam = model.cameras[im.camera_id]
        w, h = size_of[name]
        if (w, h) != (cam.width, cam.height):
            mismatched.append(f"{name} {w}x{h} (camera {cam.id} {cam.width}x{cam.height})")
    if mismatched:
        raise ContractError(
            f"{len(mismatched)} registered image(s) differ in size from their camera in "
            f"cameras.txt: {', '.join(mismatched[:5])}; corners measured in one image size "
            "cannot be projected with another's K (docs/PHASE10_CONTRACT.md §8.2, P10-T23)"
        )


def triangulate_detections(
    det: TagDetectionRecord,
    model: TextModel,
    centre_positions: dict[str, np.ndarray],
    pano_frames: dict[str, np.ndarray] | None,
) -> tuple[list[dict[str, Any]], int]:
    """The ``tags[]`` entries, in the frame of *model*, and the number of observations used.

    *centre_positions* maps each optical centre (``centre_group``, TH2) to its position.
    """
    by_name = model.by_name()
    centre_of = {im.name: im.centre_group for im in det.images}
    observations: dict[str, list[Observation]] = {}
    for d in det.detections:
        if d.status != "accepted":
            continue
        observations.setdefault(d.tag_id, [])
        im = by_name.get(d.image)
        if im is None:
            continue
        cfw = im.cam_from_world
        observations[d.tag_id].append(
            Observation(
                image=d.image,
                centre=centre_of[d.image],
                K=k_matrix(model.cameras[im.camera_id]),
                R=cfw.R,
                t=cfw.t,
                uv=np.asarray(d.corners_uv, dtype=float),
            )
        )
    tags = [
        triangulate_tag(t, observations[t], centre_positions, pano_frames)
        for t in site_ids.sorted_tag_ids(observations)
    ]
    return tags, sum(len(o) for o in observations.values())


def write_tagset(
    out_root: str | Path,
    tags_id: str,
    *,
    frame: str,
    pose_source: dict[str, Any],
    detection: dict[str, Any],
    preconditions: dict[str, Any],
    tags: list[dict[str, Any]],
    inputs: list[InputRef],
    rehash: list[Rehash],
    provenance: Phase10Provenance,
) -> tuple[Published, TagSetRecord]:
    """Publish ``tags_<id>/``: the two CSVs when a tag is accepted (§6.5), then ``tags.json``."""
    accepted = [t for t in tags if t["status"] == "accepted"]
    members: list[tuple[str, bytes]] = []
    if accepted:
        members = [
            (
                f"targets_{frame}.csv",
                points_csv_bytes({f"{t['tag_id']}.ctr": t["ctr"] for t in accepted}, frame, "ctr"),
            ),
            (
                f"corners_{frame}.csv",
                points_csv_bytes(
                    {
                        f"{t['tag_id']}.{c}": t["corners"][c]
                        for t in accepted
                        for c in site_ids.CORNERS
                    },
                    frame,
                    "corner",
                ),
            ),
        ]
    outputs = [
        {
            "file": name,
            "sha256": site_ids.sha256_hex(data),
            "frame": frame,
            "point_kind": "ctr" if name.startswith("targets_") else "corner",
            "n_rows": data.count(b"\n") - 1,
        }
        for name, data in members
    ]
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def make(published: list[tuple[str, str]], method: str) -> bytes:
        record = TagSetRecord.model_validate(
            {
                "tagset_id": tags_id,
                "created_at": created_at,
                "inputs": [i.model_dump(mode="json") for i in inputs],
                "members": [{"name": n, "sha256": s} for n, s in published],
                "publish_method": method,
                "provenance": provenance.model_dump(mode="json"),
                "frame": frame,
                "pose_source": pose_source,
                "detection": detection,
                "preconditions": preconditions,
                "tags": tags,
                "outputs": outputs,
            }
        )
        return record_bytes(record)

    published = publish_set(out_root, PREFIX, tags_id, members, RECORD_FILE, make, rehash)
    return published, TagSetRecord.model_validate_json(
        (published.directory / RECORD_FILE).read_bytes()
    )


def _reason_text(tag: Any, reason: str) -> str:
    if reason == "too_few_centres":
        return _line(reason, n=tag.n_centres, limit=MIN_CENTRES)
    if reason == "intersection_angle_below_min":
        return _line(reason, angle=tag.max_angle_deg, limit=MIN_ANGLE_DEG)
    return _line(reason, rms=tag.rms_mrad, limit=MAX_RMS_MRAD)


def summary_lines(
    published: Published,
    rec: TagSetRecord,
    pose_lines: list[str],
    n_obs: int,
    n_reg: int,
    n_images: int,
) -> list[str]:
    acc = [t.tag_id for t in rec.tags if t.status == "accepted"]
    rejected = [t for t in rec.tags if t.status == "rejected"]
    lines = [
        _line("wrote", directory=published.directory),
        *pose_lines,
        _line(
            "detections",
            detection_id=rec.detection.detection_id,
            n_obs=n_obs,
            n_reg=n_reg,
            n_unreg=n_images - n_reg,
        ),
        _line("accepted", n=len(acc), tags=", ".join(acc) if acc else "none"),
        _line("rejected", n=len(rejected)),
    ]
    for t in rejected:
        lines.append(
            _line("tag", tag_id=t.tag_id, reasons="; ".join(_reason_text(t, r) for r in t.reasons))
        )
    if rec.outputs:
        files = ", ".join(f"{o.file} ({o.n_rows} rows)" for o in rec.outputs)
        lines.append(_line("outputs", files=files))
    else:
        lines.append(_line("no_outputs"))
    return lines


__all__ = [
    "PARAMETERS",
    "TEMPLATES",
    "TriangulateResult",
    "centre_rule",
    "require_image_sizes",
    "summary_lines",
    "triangulate_detections",
    "triangulate_tags",
    "write_tagset",
]
