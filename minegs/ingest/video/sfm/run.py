"""Running SfM over a frame set and recording what came out (§Phase 3 C1).

The backend composes and executes commands. This module decides everything around them, and
each decision is one the audit found being made silently:

* the images are the frame set's ``images/``, after ``check_frameset`` has re-read them, so a
  rejected frame cannot get in and an edited one cannot pass as the original;
* the rig comes from the crop records rather than a directory listing, and the crops of a
  panorama have to stand in the finished model as those records say (docs/PHASE10_CONTRACT.md
  P10-36): COLMAP estimates that relation again on the way, and says nothing;
* the K of a 360 crop is known exactly, so COLMAP is not run to estimate it again, and the finished
  model has to hold the records' K;
* the masks come from the frame set, with every image-to-mask binding already checked, because
  COLMAP ignores a mask it cannot match and says nothing;
* whichever reconstructions COLMAP produced are enumerated, and more than one is a refusal
  rather than an unannounced choice of the first.

The executor is a seam for the structural gate, which has no COLMAP. It is a Python argument.
There is no flag for it, because a reconstruction nobody reconstructed must not be something an
operator can produce by accident.
"""

from __future__ import annotations

import math
import shutil
from collections.abc import Callable
from contextlib import suppress
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from minegs.core.errors import ContractError
from minegs.core.provenance import make_id, stamp, tool_versions
from minegs.ingest.video.models import check_frameset, load_frameset
from minegs.ingest.video.sfm.base import (
    FREE_RIG_DIR,
    MAPPER_DIR,
    SfMOptions,
    SfMRun,
    get_sfm_backend,
)
from minegs.ingest.video.sfm.models import (
    SFM_FILE,
    SPARSE_FILES,
    CameraSummary,
    ComponentSummary,
    FocalDiagnostic,
    FreeRigBA,
    RigRelation,
    RigTolerance,
    RigWorst,
    SfmRecord,
    check_sfm,
    model_digest,
)

if TYPE_CHECKING:
    from minegs.ingest.video.rig import RigMeasurement

#: (images_dir, work_dir, options) -> what ran. A substitute writes a model into
#: ``work_dir/sparse/0`` and returns a run with no commands, because none were executed. Its rig
#: relation is recorded and never judged, so it need not leave ``mapper/`` or ``free_rig/``.
SfmExecutor = Callable[[Path, Path, SfMOptions], SfMRun]

#: What the refusals of a rig relation cite.
_RIG_RULE = "docs/PHASE10_CONTRACT.md P10-36"

#: Of a 36 x 24 mm frame, in mm: the CIPA number COLMAP converts EXIF focal lengths with too.
_DIAGONAL_35MM = 43.27


def enumerate_components(sparse_root: Path) -> list[Path]:
    """Every reconstruction under ``sparse/``, in COLMAP's own numbering order."""
    if not sparse_root.is_dir():
        return []
    found = [
        d
        for d in sorted(sparse_root.iterdir(), key=lambda p: p.name)
        if d.is_dir() and all((d / n).is_file() for n in SPARSE_FILES)
    ]
    return found


def _unreadable(model_dir: Path, why: object) -> ContractError:
    return ContractError(
        f"cannot read the text model {model_dir.parent.name}/{model_dir.name} ({why}); no "
        f"{SFM_FILE} was written"
    )


def _summaries(components: list[Path]) -> list[ComponentSummary]:
    from minegs.ingest.common import colmap_io

    out = []
    for path in components:
        try:
            model = colmap_io.read_model(path)
        except (ValueError, LookupError, ArithmeticError) as e:
            # What the parser raises: not UTF-8 or no number, a line cut short, a colour over 255.
            raise _unreadable(path, e) from e
        out.append(
            ComponentSummary(
                name=path.name,
                registered_images=len(model.images),
                points=len(model.points3D),
                sha256=model_digest(path),
            )
        )
    return out


def _cameras(model_dir: Path) -> list[CameraSummary]:
    from minegs.ingest.common import colmap_io

    model = colmap_io.read_model(model_dir)
    for cam in model.cameras.values():
        # The parser takes these lines. A camera without a focal length is a line cut short.
        if min(cam.width, cam.height) < 1 or len(cam.params) < _n_focal(cam.model):
            raise _unreadable(
                model_dir,
                f"camera {cam.id}: {cam.model}, {cam.width} x {cam.height}, "
                f"{len(cam.params)} parameter(s)",
            )
    return [
        CameraSummary(
            camera_id=cam.id,
            model=cam.model,
            width=cam.width,
            height=cam.height,
            params=[float(v) for v in cam.params],
        )
        for cam in sorted(model.cameras.values(), key=lambda c: c.id)
    ]


def _require_one_model(out: Path, mapper: str) -> None:
    """Refuse a 360 run whose mapper left anything but one reconstruction named ``0`` (P10-36).

    ``enumerate_components`` cannot see this: COLMAP writes its models in binary, and only ``0``
    is written as text. A mapper that left no model is refused by the caller, as for any run.
    """
    root = out / (MAPPER_DIR if mapper == "global" else "sparse")
    found = root.iterdir() if root.is_dir() else ()
    names = sorted(
        d.name for d in found if any((d / n).is_file() for n in ("cameras.bin", "cameras.txt"))
    )
    if names and names != ["0"]:
        raise ContractError(
            f"COLMAP's {mapper} mapper left {len(names)} reconstruction(s) under {root.name}/: "
            f"{', '.join(names)}. A 360 frame set needs exactly one, named 0: the rig commands "
            "carry reconstruction 0 only, so naming another component does not help "
            f"({_RIG_RULE}); no {SFM_FILE} was written"
        )


def _measure_rig(crops: list, images: dict[str, Any], real: bool) -> RigMeasurement:
    """The rig relation of one model's ``images.txt`` against the crop records. In a real run an
    image without a record is refused: skipping it would hide where COLMAP put it."""
    from minegs.ingest.video.rig import crop_cam_from_rig, measure_rig_relation

    cam_from_rig = crop_cam_from_rig(crops)
    stray = sorted(set(images) - set(cam_from_rig))
    if real and stray:
        raise ContractError(
            f"COLMAP registered {len(stray)} image(s) the frame set has no crop record for: "
            f"{', '.join(stray[:3])}. Their place in the 360 rig is unknown ({_RIG_RULE}); no "
            f"{SFM_FILE} was written"
        )
    return measure_rig_relation(
        [(c.name, c.parent_frame) for c in crops],
        cam_from_rig,
        {name: image.cam_from_world for name, image in images.items()},
    )


def _require_unchanged(found: RigMeasurement, version: str | None) -> None:
    from minegs.ingest.video.rig import RIG_ROTATION_TOL_DEG, RIG_TRANSLATION_TOL_STEP

    if found.null_reasons:
        raise ContractError(
            "the 360 rig relation of the COLMAP result cannot be judged "
            f"({', '.join(sorted(set(found.null_reasons.values())))}): {found.n_parents} "
            f"registered panorama(s), {found.n_pairs} crop pair(s) ({_RIG_RULE}); no {SFM_FILE} "
            "was written"
        )
    rotation, offset = found.max_rotation_deg, found.max_translation_over_step
    if not (rotation <= RIG_ROTATION_TOL_DEG and offset <= RIG_TRANSLATION_TOL_STEP):
        raise ContractError(
            "the 360 rig relation in the COLMAP result differs from the crop records: rotation "
            f"max {rotation:.6g} deg at {found.worst_rotation} (tolerance "
            f"{RIG_ROTATION_TOL_DEG:g} deg), centre max {offset:.6g} of the median panorama step "
            f"at {found.worst_translation} (tolerance {RIG_TRANSLATION_TOL_STEP:g}); COLMAP "
            f"version: {version or 'unknown'} ({_RIG_RULE}); no {SFM_FILE} was written"
        )


def require_fixed_crop_k(rec_fs: Any, options: SfMOptions | None) -> None:
    """Refuse to have COLMAP estimate the K of 360 crops (P10-36, PO 2026-12-27).

    minegs cut the crops, so their K is exact. Estimated again it can come out wrong with nothing
    to show for it: on level panoramas a run ended with exit 0 and fy a quarter too short. The
    option is not switched on in silence, because the record would then state a run nobody asked
    for. For real runs and their ``--dry-run``; a substituted run estimates nothing.
    """
    if rec_fs.crops and not (options or SfMOptions()).fix_intrinsics:
        raise ContractError(
            f"frame set {rec_fs.frameset_id} holds 360 crops, whose K is known exactly, and "
            "fix_intrinsics is off: COLMAP would estimate K again and can return a wrong focal "
            "length without an error. Give `minegs ingest video sfm` the option --fix-intrinsics, "
            "or set sfm_options.fix_intrinsics: true in the phase3 block of an e2e configuration "
            f"({_RIG_RULE}); COLMAP was not run and no reconstruction was removed"
        )


def _require_crop_k(
    crops: list, images: dict[str, Any], cameras: list[CameraSummary], version: str | None
) -> None:
    """Refuse a real run whose model does not hold the K of the crop records (TH7's 1e-6)."""
    from minegs.ingest.video.rig import CROP_K_TOL, crop_k_deviation

    by_id = {c.camera_id: (c.model, c.params) for c in cameras}
    missing = ("missing from cameras.txt", ())
    found, crop, what = crop_k_deviation(
        crops, {name: by_id.get(image.camera_id, missing) for name, image in images.items()}
    )
    if not found <= CROP_K_TOL:
        raise ContractError(
            "the K of the COLMAP result differs from the crop records: max |K / K_crop - 1| "
            f"{found:.6g} at {crop} ({what}), tolerance {CROP_K_TOL:g}; COLMAP version: "
            f"{version or 'unknown'} ({_RIG_RULE}); no {SFM_FILE} was written"
        )


def _rig_relation(
    crops: list, images: dict[str, Any], out: Path, *, real: bool, mapper: str, version: str | None
) -> RigRelation:
    """How the crops stand to each other in the finished model (P10-36).

    ``images`` is the chosen model's ``images.txt``: every later stage reads that file, and the rig
    files COLMAP writes beside it are not evidence of it. A real run passes or is refused; a
    substituted one is recorded as it is.
    """
    from minegs.ingest.common.colmap_io import read_images_by_name
    from minegs.ingest.video.rig import RIG_ROTATION_TOL_DEG, RIG_TRANSLATION_TOL_STEP

    found = _measure_rig(crops, images, real)
    if real:
        _require_unchanged(found, version)
        free = _measure_rig(crops, read_images_by_name(out / FREE_RIG_DIR / "0"), real)
        method = "global_rerig_ba" if mapper == "global" else "incremental_fixed"
        free_ba = FreeRigBA(
            max_rotation_deg=free.max_rotation_deg,
            max_translation_over_step=free.max_translation_over_step,
        )
        null_reasons = {
            f"free_ba.{k}": v for k, v in free.null_reasons.items() if k in FreeRigBA.model_fields
        }
    else:
        method, free_ba = "substituted", None
        null_reasons = {**found.null_reasons, "free_ba": "substituted_execution"}
    return RigRelation(
        method=method,
        n_parents=found.n_parents,
        n_pairs=found.n_pairs,
        max_rotation_deg=found.max_rotation_deg,
        max_translation_over_step=found.max_translation_over_step,
        worst=RigWorst(rotation=found.worst_rotation, translation=found.worst_translation),
        tolerance=RigTolerance(
            rotation_deg=RIG_ROTATION_TOL_DEG, translation_step=RIG_TRANSLATION_TOL_STEP
        ),
        free_ba=free_ba,
        verdict="unchanged" if real else "not_judged",
        null_reasons=null_reasons,
    )


def _n_focal(model: str) -> int:
    """How many focal lengths a COLMAP camera model has. They are its first parameters."""
    return 1 if model.startswith(("SIMPLE_", "RADIAL")) else 2


def _focal_px(camera: CameraSummary) -> float:
    """f, or √|fx·fy| of a model with two focal lengths."""
    if _n_focal(camera.model) == 1:
        return camera.params[0]
    # COLMAP's bundle adjustment does not keep a focal length above 0. An error for one below it
    # would throw away a finished reconstruction; its sign stays in ``cameras[].params``.
    return math.sqrt(abs(camera.params[0] * camera.params[1]))


def _focal_diagnostics(
    rec_fs: Any, images_dir: Path, model_dir: Path, cameras: list[CameraSummary]
) -> list[FocalDiagnostic]:
    """Each camera's focal length beside the one its source states (P10-38): the video's own
    metadata, which the frame set recorded, or the EXIF of the photos the camera registered.

    It is recorded only. There is no limit for the ratio, and nothing here refuses a run.
    """
    from minegs.ingest.common.colmap_io import read_images_by_name
    from minegs.ingest.common.focal35 import exif_focal_35mm

    from_video = rec_fs.source_sha256 is not None
    photos: dict[str, Any] = {}
    if not rec_fs.crops and not from_video:
        # A model that names an image twice, say, is for the steps that use the model to refuse.
        with suppress(ContractError):
            photos = read_images_by_name(model_dir)
    out = []
    for cam in cameras:
        focal, focal_35mm, source, expected = _focal_px(cam), None, None, None
        if rec_fs.crops:
            status = "synthetic_crop_K"  # minegs cut the crop with a K of its own
        else:
            if from_video:
                metadata = rec_fs.camera_metadata
                stated = {metadata.focal_35mm if metadata else None}
                source = "quicktime_mdta"
            else:
                stated = {
                    exif_focal_35mm(images_dir / name)
                    for name, photo in photos.items()
                    if photo.camera_id == cam.camera_id
                }
                source = "exif"
            if stated <= {None}:
                status, source = "no_35mm_value", None
            elif len(stated) > 1:
                status = "mixed_35mm"
            else:
                status, focal_35mm = "compared", stated.pop()
                expected = focal_35mm * math.hypot(cam.width, cam.height) / _DIAGONAL_35MM
        out.append(
            FocalDiagnostic(
                camera_id=cam.camera_id,
                part=None,
                model=cam.model,
                width=cam.width,
                height=cam.height,
                focal_px=focal,
                focal_35mm=focal_35mm,
                focal_35mm_source=source,
                expected_focal_px=expected,
                ratio=None if expected is None else focal / expected,
                status=status,
            )
        )
    return out


def run_sfm(
    frameset_dir: str | Path,
    out_dir: str | Path,
    *,
    backend: str = "colmap",
    mapper: str = "global",
    options: SfMOptions | None = None,
    component: str | None = None,
    executor: SfmExecutor | None = None,
    overwrite: bool = False,
) -> tuple[SfmRecord, Path]:
    """Reconstruct the frame set and write the artifact that says what was reconstructed."""
    rec_fs, fs_dir = load_frameset(frameset_dir)
    check_frameset(rec_fs, fs_dir)
    if rec_fs.crops:
        from minegs.ingest.video.rig import rig_config_from_crops

        # The record alone decides whether the rig can bind its crops (P10-14): a frame set
        # with crop names from before P10-14 is refused here, before --overwrite removes a
        # previous reconstruction. _reconstruct derives the same rig again to write it.
        rig_config_from_crops(rec_fs.crops)
        if executor is None:
            require_fixed_crop_k(rec_fs, options)
    elif options is not None and options.rig_config is not None:
        raise ContractError(
            f"rig_config {options.rig_config} was given, but frame set {rec_fs.frameset_id} has no "
            "crops. The rig comes from the crop records alone, because the result is checked "
            f"against them ({_RIG_RULE}); nothing was run"
        )

    out = Path(out_dir)
    if out.exists() and any(out.iterdir()) and not overwrite:
        raise ContractError(
            f"{out} is not empty. A reconstruction writes a database and a model tree; mixing "
            "two runs there leaves a model nobody can attribute. Use a new directory."
        )
    if overwrite and out.exists():
        shutil.rmtree(out)
    started_empty = not out.exists() or not any(out.iterdir())
    out.mkdir(parents=True, exist_ok=True)

    try:
        return _reconstruct(rec_fs, fs_dir, out, backend, mapper, options, component, executor)
    except BaseException:
        # A reconstruction that never happened must not leave a directory that refuses the
        # retry. The rig config is written before the backend runs, so a missing COLMAP used
        # to leave exactly enough behind for the next attempt to be refused for "mixing two
        # runs" — when there had been no run at all. Only a directory this call created, and
        # only after a failure, and the exception goes on.
        if started_empty:
            shutil.rmtree(out, ignore_errors=True)
        raise


def _reconstruct(
    rec_fs: Any,
    fs_dir: Path,
    out: Path,
    backend: str,
    mapper: str,
    options: SfMOptions | None,
    component: str | None,
    executor: SfmExecutor | None,
) -> tuple[SfmRecord, Path]:
    # A copy: options kept by the caller must not carry this frame set's rig into the next run.
    opts = replace(options or SfMOptions())
    images_dir = rec_fs.image_root(fs_dir)

    if rec_fs.crops:
        from minegs.ingest.video.rig import RIG_CONFIG_FILE, write_rig_config_from_crops

        opts.rig_config = write_rig_config_from_crops(rec_fs.crops, out / RIG_CONFIG_FILE)
    if rec_fs.masks:
        mask_root = rec_fs.mask_root(fs_dir)
        opts.masks_dir = mask_root

    if executor is None:
        run = get_sfm_backend(backend, mapper).run(images_dir, out, opts)
        real, backend_name = True, f"{backend}_{mapper}"
        version = tool_versions().get("colmap")
    else:
        run = executor(images_dir, out, opts)
        real, backend_name, version = False, f"substituted_{backend}_{mapper}", None

    if real and rec_fs.crops:
        _require_one_model(out, mapper)
    components = enumerate_components(run.sparse_root)
    if not components:
        raise ContractError(
            f"SfM produced no reconstruction under {run.sparse_root}. Nothing registered, so "
            "there is no model to record; the command log is beside it."
        )
    summaries = _summaries(components)
    if component is None:
        if len(components) > 1:
            names = [s.name for s in summaries]
            sizes = {s.name: s.registered_images for s in summaries}
            raise ContractError(
                f"SfM produced {len(components)} separate reconstructions ({names}, registered "
                f"images {sizes}). They are disconnected pieces of the survey in unrelated "
                "coordinate frames, and taking the first is a choice, not a default. Name the "
                "one to use explicitly."
            )
        chosen = components[0]
    else:
        match = [c for c in components if c.name == component]
        if not match:
            raise ContractError(
                f"no reconstruction named {component!r} under {run.sparse_root}; COLMAP "
                f"produced {[c.name for c in components]}"
            )
        chosen = match[0]

    rig_relation = None
    if rec_fs.crops:
        from minegs.ingest.common.colmap_io import read_images_by_name

        images = read_images_by_name(chosen)
        rig_relation = _rig_relation(
            rec_fs.crops, images, out, real=real, mapper=mapper, version=version
        )
    cameras = _cameras(chosen)
    if real and rec_fs.crops:
        _require_crop_k(rec_fs.crops, images, cameras, version)

    summary = next(s for s in summaries if s.name == chosen.name)
    model_rel = chosen.relative_to(out).as_posix()
    options_dump: dict[str, Any] = {
        "fix_intrinsics": opts.fix_intrinsics,
        "camera_model": opts.camera_model,
        "camera_params": opts.camera_params,
        "matcher": opts.matcher,
        "use_gpu": opts.use_gpu,
        "rig_config": opts.rig_config.name if opts.rig_config else None,
        "masks": bool(opts.masks_dir),
        "vocab_tree": opts.vocab_tree.name if opts.vocab_tree else None,
        "extra": dict(opts.extra),
    }
    if rec_fs.crops:
        # Also for a substituted run: `visual run` compares this key when it resumes.
        options_dump["rig_relation"] = "fixed"
    record = SfmRecord(
        sfm_id=make_id("sfm"),
        frameset_id=rec_fs.frameset_id,
        images_sha256=rec_fs.images_sha256,
        backend=backend_name,
        backend_version=version,
        commands=run.commands,
        options=options_dump,
        intrinsics_source=opts.intrinsics_source,
        model_dir=model_rel,
        model_sha256=summary.sha256,
        components=summaries,
        selected_component=chosen.name,
        registered_images=summary.registered_images,
        points=summary.points,
        cameras=cameras,
        real_sfm_execution=real,
        rig_relation=rig_relation,
        focal_diagnostics=_focal_diagnostics(rec_fs, images_dir, chosen, cameras),
        provenance=stamp(options_dump, parents=[rec_fs.frameset_id]),
    )
    check_sfm(record, out, images_sha256=rec_fs.images_sha256)
    (out / SFM_FILE).write_text(record.model_dump_json(indent=2), encoding="utf-8")
    return record, out


__all__ = ["SfmExecutor", "enumerate_components", "require_fixed_crop_k", "run_sfm"]
