"""``visual run``: frame set → SfM → visual training in one WORKDIR, with resume
(docs/PHASE9_CONTRACT.md §6, §4.1, AD-10, AD-14, AD-15).

``visual_run(SOURCE, WORKDIR, kind=…)`` calls Phase 3's ``build_frameset`` and ``run_sfm`` as they
are (#18) and then the training gate (``minegs.visual.train``), into the layout of §4.1::

    WORKDIR/
      .minegs-write.lock    the write lock of WORKDIR (held for the whole run)
      frameset/             Phase 3 FrameSetRecord, written as frameset.partial/ and renamed
      sfm/                  Phase 3 SfmRecord, written as sfm.partial/ and renamed
      visual/               the training gate's OUT_ROOT, with its own write lock

Order (every refusal of the first three steps comes with nothing written):

1. ``check_run_args``: the request alone (kind, camera, nadir, SOURCE, fps, max frames, data
   factor, profile, SOURCE vs WORKDIR). With ``--camera theta`` (§5.5), SOURCE's projection
   evidence is read (``minegs.visual.theta``: a contrary or unreadable one is refused) and a
   panorama folder's images must be 2:1; the evidence line is printed then, ahead of any stage
   (#23), so a run that fails later still shows it.
2. A run that reaches the train stage with the native trainer: CUDA (``NoGpuError``) and the
   pinned trainer file, so the frame and SfM stages are never spent on a run that must stop at
   training (D24).
3. WORKDIR is created and its write lock taken (``another minegs process is writing in``).
4. Under that lock the stale ``frameset.partial/`` and ``sfm.partial/`` (a dead process's, §4.1)
   are removed and printed; ``visual/*.partial`` is not touched here (``visual/`` has its own
   lock). A folder SOURCE's tree digest is read; a SOURCE this run cannot read (a file it may
   not open, a name that is not valid UTF-8) is refused with no stage written, as is a video
   SOURCE that cannot be read again when its frame set is judged.
5. Each stage is judged (AD-14): **done** (the record passes its checker and the comparison of
   §6 is equal) → skipped; **differs** (done, comparison not equal) → ``ContractError`` "differs
   from this request"; **damaged** (a stage directory under the final name whose record is
   missing, truncated or fails its checker) → ``ContractError`` naming it, "move or delete it,
   then run again", never removed; **absent** → the stage runs in ``<stage>.partial/`` and is
   renamed (AD-10). A handled failure (``MinegsError``, ffmpeg's ``CalledProcessError``,
   ``KeyboardInterrupt``) removes the ``.partial``; a failed rename leaves it. A 360 frame set's
   frames must be 2:1 (§5.5): checked in ``frameset.partial/`` ahead of its rename, and in a
   complete ``frameset/`` that is skipped.
6. The train stage reads and checks (``prepare_visual_training``), then takes the lock of
   ``WORKDIR/visual``, removes stale ``visual/<id>.partial`` there, and judges: a run of the same
   ``sfm_id``, profile and data factor that passes ``check_visual`` is done (the newest
   ``created_at``); any directory under a visual-run name that fails ``check_visual`` is damaged.
   Otherwise one new ``visual/<visual_id>/`` is written (``run_prepared_training``). A refusal
   there that says "nothing was written" says it of the train stage, and that ``frameset/`` and
   ``sfm/`` (perhaps written by this same run) are kept.

The extractor, SfM executor and trainer executor are Python seams for tests (§5.3 8, §9 (a));
the ``visual run`` command has no option or environment variable that substitutes any of them.

The lock and the processes a stage starts (§4.1: a ``.partial`` the lock holder sees is a dead
process's). The native trainer is handed every write lock this process holds (``NativeTrainer``,
``held_lock_fds``): WORKDIR's and ``visual/``'s. Phase 3 starts ffmpeg and COLMAP itself
(``subprocess`` defaults, ``close_fds=True``) and is not changed (#18), so on POSIX a frame or SfM
stage that starts one of them runs in a stage process (``minegs.visual.stage_process``): this
interpreter calling Phase 3 unchanged, handed WORKDIR's lock, waiting for its tool. Either way a
``visual run`` killed by SIGKILL keeps its directories locked until every process that writes
there has exited. A substituted extractor or SfM, a directory SOURCE (its images are copied; no
tool runs) and native Windows run the stage in this process. What stays open is recorded
(docs/PHASE9_CONTRACT.md §12; ``minegs.visual.stage_process``): a SIGKILL of the stage process
itself leaves its tool running without the lock, and on an interrupt ``subprocess.run`` (a
``--kind video360`` file's extraction, COLMAP) kills its tool without waiting for it to be gone.
The sample decoder of a ``--kind video`` file (Phase 10 P10-33) kills ffmpeg and waits for it.

How a video file's frames are chosen is Phase 3's resolver (``resolve_selection``, Phase 10
P10-33, PO Q48 (b) of 2026-12-22), which ``visual run`` follows and never overrides: a
``--kind video`` file keeps one frame per 0.5 s window out of a fixed 10 per second sample, so it
takes no ``--fps``; a ``--kind video360`` file keeps the threshold method at ``--fps`` (default
``DEFAULT_FPS``). A substituted extraction of a ``--kind video`` file has its frames spaced at
``DEFAULT_FPS`` (``synthetic_fps``, P10-33 ③).
"""

from __future__ import annotations

import dataclasses
import inspect
import math
import os
import re
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from minegs.core.errors import ContractError, MinegsError
from minegs.core.provenance import sha256_file
from minegs.ingest.common.equirect import RingCropSpec
from minegs.ingest.common.geometry import PanoConvention
from minegs.ingest.video.build import (
    CANDIDATE_FPS,
    DEFAULT_INTERVAL_S,
    FRAMES_DIRNAME,
    INTERVAL_METHOD,
    THRESHOLD_BLUR,
    THRESHOLD_HAMMING,
    Extractor,
    SelectionPlan,
    build_frameset,
    find_images,
    resolve_selection,
)
from minegs.ingest.video.frames import extract_command
from minegs.ingest.video.models import FrameSetRecord, check_frameset, load_frameset
from minegs.ingest.video.sfm.base import SfMOptions
from minegs.ingest.video.sfm.models import SfmRecord, check_sfm, load_sfm
from minegs.ingest.video.sfm.run import SfmExecutor, run_sfm
from minegs.visual.lock import write_lock
from minegs.visual.profiles import load_visual_profile, resolve_data_factor
from minegs.visual.records import PARTIAL_SUFFIX, VISUAL_ID_RE, VisualRunRecord, check_visual
from minegs.visual.stage_process import run_stage_process
from minegs.visual.theta import (
    PRESET_UNVERIFIED,
    THETA_CAMERA_PRESET,
    THETA_PRESET,
    check_two_to_one,
    describe_evidence,
    source_projection_evidence,
)
from minegs.visual.train import (
    PreparedTraining,
    SourceFacts,
    TrainerExecutor,
    clean_stale_visual_partials,
    executor_runner,
    pinned_trainer,
    prepare_visual_training,
    require_cuda,
    run_prepared_training,
    tree_digest,
)

_REF = "docs/PHASE9_CONTRACT.md"

KINDS: tuple[str, ...] = ("video", "video360", "image_set")
CAMERAS: tuple[str, ...] = (THETA_CAMERA_PRESET,)
#: The stages in order; ``stop_after`` names the last one to run (§6).
STAGES: tuple[str, ...] = ("frameset", "sfm", "train")

FRAMESET_DIR = "frameset"
SFM_DIR = "sfm"
VISUAL_DIR = "visual"
STAGE_DIRS = {"frameset": FRAMESET_DIR, "sfm": SFM_DIR}
#: What a stage's line says when it was skipped (done) or ran (written).
SKIPPED = "skipped"
WRITTEN = "written"


def _default(fn: Callable[..., Any], name: str) -> Any:
    return inspect.signature(fn).parameters[name].default


#: Phase 3's extraction default, passed explicitly for a ``--kind video360`` file so that
#: ``ExtractionRecord.fps`` is the value that ran (§5.9; ``ingest/video/frames.py:15``). For a
#: ``--kind video`` file it is the spacing of a substituted extraction's frames
#: (``synthetic_fps``, Phase 10 P10-33 ③); ffmpeg's own sample there is ``CANDIDATE_FPS``.
DEFAULT_FPS: float = _default(extract_command, "fps")
#: Phase 3's threshold-method defaults (a ``--kind video360`` file, any directory SOURCE), the
#: window method's window length and candidate rate (a ``--kind video`` file, Phase 10 P10-33),
#: and the frame pattern; ``visual run`` never sets them, so a frame set made with other values
#: differs from a ``visual run`` request (D16).
BLUR_THRESHOLD: float = THRESHOLD_BLUR
HAMMING_THRESHOLD: int = THRESHOLD_HAMMING
INTERVAL_S: float = DEFAULT_INTERVAL_S
FRAME_PATTERN: str = _default(build_frameset, "pattern")
#: Phase 3's CLI ring for 360 crops (``cli/ingest.py`` ``video frameset``: 8 yaws, FOV 90°, size
#: 1200, pitch 0, yaw offset 0; §5.5 "crop 값").
VISUAL_RING = RingCropSpec(
    n_yaw=8, fov_deg=90.0, width=1200, height=1200, pitches_deg=[0.0], yaw_offset_deg=0.0
)
#: The SfM backend and mapper of the visual path (§5.4): COLMAP's global mapper, never another.
SFM_BACKEND = "colmap"
SFM_MAPPER = "global"

Echo = Callable[[str], None]


# ---------------------------------------------------------------- options


def visual_sfm_options(kind: str, sfm_cpu: bool = False) -> SfMOptions:
    """The ``SfMOptions`` of §5.4 for ``kind``. ``run_sfm`` works on a copy and leaves it as it is.

    video360 fixes the crop intrinsics and skips retriangulation; video and image_set estimate one
    focal (``SIMPLE_PINHOLE``). Phase 3's sequential matcher, no vocabulary tree. ``sfm_cpu`` turns
    COLMAP's GPU SIFT off; it is not compared on resume (§6)."""
    if kind == "video360":
        opts = SfMOptions(fix_intrinsics=True, extra={"GlobalMapper.skip_retriangulation": "1"})
    elif kind in ("video", "image_set"):
        opts = SfMOptions(camera_model="SIMPLE_PINHOLE")
    else:
        raise ContractError(f"unknown kind {kind!r} (one of: {', '.join(KINDS)})")
    opts.use_gpu = not sfm_cpu
    return opts


def _sfm_compared(kind: str, opts: SfMOptions) -> dict[str, Any]:
    """The SfM options that change the reconstruction, as ``SfmRecord.options`` records them
    (§6: ``use_gpu`` is not one of them). ``rig_relation`` is a 360 run's only: Phase 3 writes no
    such key for the other kinds, whose SfM stages from before Phase 10 P10-36 stay done."""
    want = {
        "camera_model": opts.camera_model,
        "fix_intrinsics": opts.fix_intrinsics,
        "camera_params": opts.camera_params,
        "matcher": opts.matcher,
        "extra": dict(opts.extra),
        "vocab_tree": None,
    }
    if kind == "video360":
        want["rig_relation"] = "fixed"
    return want


# ---------------------------------------------------------------- the request


@dataclass(frozen=True)
class RunRequest:
    """A ``visual run`` request after ``check_run_args``: every value checked and resolved."""

    source: Path
    workdir: Path
    kind: str
    source_is_file: bool
    camera: str | None
    #: The extraction rate passed to Phase 3 (a ``--kind video360`` file: given or
    #: ``DEFAULT_FPS``); None for a ``--kind video`` file (Phase 3's window method samples at a
    #: fixed ``CANDIDATE_FPS``, Phase 10 P10-33) and for a directory SOURCE (no extraction).
    fps: float | None
    max_frames: int | None
    nadir_el_deg: float | None
    profile: str | None
    data_factor: int
    sfm_cpu: bool
    stop_after: str

    def runs(self, stage: str) -> bool:
        return STAGES.index(stage) <= STAGES.index(self.stop_after)


def _number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _nested(a: Path, b: Path) -> bool:
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


def check_run_args(
    source: str | Path,
    workdir: str | Path,
    *,
    kind: str,
    camera: str | None = None,
    fps: float | None = None,
    max_frames: int | None = None,
    nadir_el_deg: float | None = None,
    profile: str | None = None,
    data_factor: int | None = None,
    sfm_cpu: bool = False,
    stop_after: str = "train",
) -> RunRequest:
    """Check a ``visual run`` request on its own; write nothing (§6, §7).

    Order: kind and last stage; ``--camera`` (theta, video360 only; a video360 run needs it,
    D21); ``--nadir-el-deg`` (video360 only, §2.9); SOURCE (exists; image_set takes a folder,
    D22); ``--fps`` (a video file only, and not a ``--kind video`` one, which keeps one frame
    per 0.5 s window of Phase 3's fixed 10 per second sample, Phase 10 P10-33; finite and > 0,
    default ``DEFAULT_FPS``, §5.9); ``--max-frames`` (≥ 1); ``--data-factor`` (the kind's set,
    §5.7); ``--profile`` (one of the two, needed when the train stage runs; a given value is
    checked either way); a directory SOURCE neither is WORKDIR nor holds it nor lies in it
    (resolved, §6); WORKDIR is not a file.
    """
    if kind not in KINDS:
        raise ContractError(f"unknown --kind {kind!r} (one of: {', '.join(KINDS)})")
    if stop_after not in STAGES:
        raise ContractError(f"unknown last stage {stop_after!r} (one of: {', '.join(STAGES)})")
    if camera is not None and camera not in CAMERAS:
        raise ContractError(f"unknown --camera {camera!r} (one of: {', '.join(CAMERAS)})")
    if camera is not None and kind != "video360":
        raise ContractError(
            f"--camera {camera} is only for --kind video360, not {kind} ({_REF} §5.5); "
            "nothing was written"
        )
    if kind == "video360" and camera is None:
        raise ContractError(
            f"a 360 run needs --camera theta: it is the one panorama convention a visual run "
            f"knows ({_REF} §5.5, D21); nothing was written"
        )
    if nadir_el_deg is not None:
        if kind != "video360":
            raise ContractError(
                f"--nadir-el-deg is only for --kind video360, not {kind} (Phase 3 would ignore "
                f"it without a word; {_REF} §6, §2.9); nothing was written"
            )
        if not _number(nadir_el_deg) or not math.isfinite(nadir_el_deg):
            raise ContractError(
                f"--nadir-el-deg must be a finite number of degrees, got {nadir_el_deg!r}; "
                "nothing was written"
            )

    src = Path(source).absolute()
    if not src.exists():
        raise ContractError(f"SOURCE {src} does not exist; nothing was written")
    is_file = src.is_file()
    if not is_file and not src.is_dir():
        raise ContractError(f"SOURCE {src} is neither a file nor a directory; nothing was written")
    if kind == "image_set" and is_file:
        raise ContractError(
            f"--kind image_set takes a folder of photos, and SOURCE {src} is a file; nothing "
            "was written"
        )
    if fps is not None:
        if not is_file:
            raise ContractError(
                f"--fps is only for a video file; SOURCE {src} is a directory, whose images are "
                f"taken as they are ({_REF} §5.9); nothing was written"
            )
        if kind == "video":
            raise ContractError(
                "--fps is not taken for a --kind video file: Phase 3 keeps one frame per 0.5 s "
                f"window out of a fixed {CANDIDATE_FPS:g} per second sample "
                "(docs/PHASE10_CONTRACT.md §13.6 P10-33, Q48 b); nothing was written"
            )
        if not _number(fps) or not math.isfinite(fps) or fps <= 0:
            raise ContractError(f"--fps must be a finite number > 0, got {fps!r}")
    # A --kind video file: Phase 3's window method takes no rate (its sample is CANDIDATE_FPS).
    takes_rate = is_file and kind != "video"
    rate = (float(fps) if fps is not None else DEFAULT_FPS) if takes_rate else None
    if max_frames is not None and (
        isinstance(max_frames, bool) or not isinstance(max_frames, int) or max_frames < 1
    ):
        raise ContractError(f"--max-frames must be an integer of at least 1, got {max_frames!r}")
    factor = resolve_data_factor(kind, data_factor)
    if profile is not None:
        load_visual_profile(profile)  # refuses any other name
    elif stop_after == "train":
        raise ContractError(
            "this run reaches the train stage, which needs --profile (preview or full); "
            "nothing was written"
        )
    if not isinstance(sfm_cpu, bool):
        raise ContractError(f"sfm_cpu is true or false, got {sfm_cpu!r}")

    wd = Path(workdir).absolute()
    if not is_file and _nested(src.resolve(), wd.resolve()):
        raise ContractError(
            f"SOURCE {src} and WORKDIR {wd} are the same directory or one holds the other: the "
            "SOURCE tree digest walks sub-folders, so every resume would read WORKDIR's own "
            f"frames as part of SOURCE ({_REF} §6); nothing was written"
        )
    if (wd.exists() or wd.is_symlink()) and not wd.is_dir():
        raise ContractError(f"WORKDIR {wd} exists and is not a directory; nothing was written")
    return RunRequest(
        source=src,
        workdir=wd,
        kind=kind,
        source_is_file=is_file,
        camera=camera,
        fps=rate,
        max_frames=max_frames,
        nadir_el_deg=None if nadir_el_deg is None else float(nadir_el_deg),
        profile=profile,
        data_factor=factor,
        sfm_cpu=sfm_cpu,
        stop_after=stop_after,
    )


# ---------------------------------------------------------------- judging a stage


def _damaged(path: Path, stage: str, why: str) -> ContractError:
    return ContractError(
        f"{path}: {why}. The {stage} stage there is damaged, so it is neither used nor removed: "
        f"move or delete it, then run again ({_REF} §6, AD-14)"
    )


def _differs(path: Path, what: str, diffs: list[str]) -> ContractError:
    return ContractError(
        f"{path}: {what} differs from this request ({'; '.join(diffs)}). One WORKDIR holds one "
        f"input and one setting; give this request another WORKDIR ({_REF} §6)"
    )


def _unreadable_source(source: Path, e: BaseException) -> ContractError:
    """SOURCE that this run cannot read: a file it may not open, or a name that is not valid
    UTF-8 (the tree digest encodes names). A refusal (exit 2), never a traceback (§6, §7)."""
    why = "a file name in it is not valid UTF-8: " if isinstance(e, UnicodeError) else ""
    return ContractError(
        f"cannot read SOURCE {source} ({why}{type(e).__name__}: {e}); no stage was written"
    )


def _entry(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def _stage_dir(path: Path, stage: str) -> None:
    if path.is_symlink() or not path.is_dir():
        raise _damaged(path, stage, "not a directory a visual run wrote (a file or a symlink)")


def _compare(diffs: list[str], name: str, recorded: Any, requested: Any) -> None:
    if recorded != requested:
        diffs.append(f"{name}: recorded {recorded!r}, requested {requested!r}")


def _convention(pc: PanoConvention | None) -> dict[str, Any] | None:
    return None if pc is None else dataclasses.asdict(pc)


def _recorded_nadir(rec: FrameSetRecord) -> float | str | None:
    """The nadir mask the frame set carries: None (no masks), its elevation (one nadir mask per
    image, all with that one value), or a description of any other masking."""
    if not rec.masks:
        return None
    other = "masks other than one nadir mask per image"
    if any(m.method != "nadir_crop" or set(m.parameters) != {"nadir_el_deg"} for m in rec.masks):
        return other
    values = [m.parameters["nadir_el_deg"] for m in rec.masks]
    covered = sorted(m.image for m in rec.masks) == sorted(e.name for e in rec.images)
    if not covered or not _number(values[0]) or any(v != values[0] for v in values):
        return other
    return float(values[0])


def _requested_selection(req: RunRequest) -> SelectionPlan:
    """The selection Phase 3's resolver gives this request (Phase 10 P10-33 ①: one resolver
    decides it for the CLI, the library, e2e and ``visual run``): the window method for a
    ``--kind video`` file (0.5 s windows, the switched-off rules recorded as 0.0 and -1), the
    threshold method with its defaults for every other input. Pure; ``check_run_args`` has
    already refused what the resolver would (``--fps`` for a ``--kind video`` file)."""
    file = req.source_is_file
    return resolve_selection(
        req.kind,
        video=req.source if file else None,
        image_dir=None if file else req.source,
        fps=req.fps,
    )


def _requested_rate(req: RunRequest, plan: SelectionPlan, method: str) -> float | None:
    """The ``ExtractionRecord.fps`` this request asks for: a ``--kind video`` file's candidate
    rate (``CANDIDATE_FPS`` when ffmpeg ran, ``DEFAULT_FPS`` for a substituted extraction,
    whose frames ``visual run`` spaces at it), else ``req.fps``."""
    if plan.method != INTERVAL_METHOD:
        return req.fps
    return CANDIDATE_FPS if method == "ffmpeg" else DEFAULT_FPS


def _frameset_diffs(
    rec: FrameSetRecord, root: Path, req: RunRequest, source_digest: str | None
) -> list[str]:
    """§6 "비교" for the frame set stage: common values, D16 extras, then the input's own.

    The selection is compared with what Phase 3's resolver gives this request: its method
    first (a ``--kind video`` frame set written before Phase 10 P10-33 records the threshold
    method and so differs), then its thresholds and window length."""
    diffs: list[str] = []
    video360 = req.kind == "video360"
    plan = _requested_selection(req)
    _compare(diffs, "kind", rec.kind, req.kind)
    sel = rec.selection
    if sel is None:
        diffs.append("selection: none recorded")
    else:
        _compare(diffs, "selection.method", sel.method, plan.method)
        _compare(diffs, "selection.max_frames", sel.max_frames, req.max_frames)
        _compare(diffs, "selection.blur_threshold", sel.blur_threshold, plan.blur_threshold)
        _compare(
            diffs, "selection.hamming_threshold", sel.hamming_threshold, plan.hamming_threshold
        )
        _compare(diffs, "selection.interval_s", sel.interval_s, plan.interval_s)
    _compare(
        diffs,
        "pano_convention",
        _convention(rec.pano_convention),
        _convention(THETA_PRESET if video360 else None),
    )
    _compare(
        diffs,
        "crop_spec",
        rec.crop_spec,
        VISUAL_RING.model_dump(mode="json") if video360 else None,
    )
    _compare(diffs, "nadir_el_deg", _recorded_nadir(rec), req.nadir_el_deg)
    ex = rec.extraction
    if req.source_is_file:
        if rec.source_sha256 is None:
            diffs.append("SOURCE: recorded a directory, requested a file")
        else:
            try:
                source_sha256 = sha256_file(req.source)
            except OSError as e:
                raise _unreadable_source(req.source, e) from e
            _compare(diffs, "source_sha256", rec.source_sha256, source_sha256)
        _compare(diffs, "extraction.fps", ex.fps, _requested_rate(req, plan, ex.method))
        _compare(diffs, "extraction.scale_width", ex.scale_width, None)
        _compare(diffs, "extraction.start_s", ex.start_s, None)
        _compare(diffs, "extraction.duration_s", ex.duration_s, None)
        _compare(diffs, "extraction.pattern", ex.pattern, FRAME_PATTERN)
    else:
        if rec.source_sha256 is not None:
            diffs.append("SOURCE: recorded a file, requested a directory")
        _compare(diffs, "extraction.method", ex.method, "none")
        frames = root / FRAMES_DIRNAME
        if not frames.is_dir():
            raise _damaged(
                root,
                "frameset",
                f"frame set {rec.frameset_id} has no {FRAMES_DIRNAME}/ to compare with SOURCE "
                f"{req.source} (the SOURCE tree digest, §6)",
            )
        try:
            frames_digest = tree_digest(frames)
        except (OSError, UnicodeError) as e:
            raise _damaged(
                root,
                "frameset",
                f"cannot read frame set {rec.frameset_id}'s {FRAMES_DIRNAME}/ "
                f"({type(e).__name__}: {e})",
            ) from e
        _compare(diffs, "SOURCE tree digest", frames_digest, source_digest)
    return diffs


def judge_frameset(
    workdir: Path, req: RunRequest, source_digest: str | None
) -> FrameSetRecord | None:
    """The frame set stage (AD-14): its record when done, None when absent; differs and damaged
    raise ``ContractError`` and leave the directory as it is."""
    d = workdir / FRAMESET_DIR
    if not _entry(d):
        return None
    _stage_dir(d, "frameset")
    try:
        rec, root = load_frameset(d)
        check_frameset(rec, root)
    except (ContractError, OSError) as e:
        raise _damaged(d, "frameset", str(e)) from e
    diffs = _frameset_diffs(rec, root, req, source_digest)
    if diffs:
        raise _differs(d, f"frame set {rec.frameset_id}", diffs)
    if req.kind == "video360":
        frames = root / FRAMES_DIRNAME
        if not frames.is_dir():
            raise _damaged(
                d, "frameset", f"frame set {rec.frameset_id} has no {FRAMES_DIRNAME}/ to check 2:1"
            )
        try:
            check_two_to_one(find_images(frames))
        except ContractError as e:
            raise ContractError(f"{e}; the frame set {d} is kept as it is") from e
    return rec


def judge_sfm(workdir: Path, req: RunRequest, rec_fs: FrameSetRecord | None) -> SfmRecord | None:
    """The SfM stage (AD-14): its record when done, None when absent. ``rec_fs`` is the frame set
    it must be bound to (§5.3 1), or None when the frame set stage has yet to run (then an
    existing SfM cannot be bound to it)."""
    d = workdir / SFM_DIR
    if not _entry(d):
        return None
    _stage_dir(d, "sfm")
    try:
        rec, root = load_sfm(d)
        check_sfm(rec, root)
    except (ContractError, OSError) as e:
        raise _damaged(d, "sfm", str(e)) from e
    diffs: list[str] = []
    if rec_fs is None:
        diffs.append(
            f"frameset_id: recorded {rec.frameset_id!r}, requested the frame set this run "
            f"writes ({FRAMESET_DIR}/ is absent)"
        )
    else:
        _compare(diffs, "frameset_id", rec.frameset_id, rec_fs.frameset_id)
        _compare(diffs, "images_sha256", rec.images_sha256, rec_fs.images_sha256)
    if not rec.backend.endswith(f"{SFM_BACKEND}_{SFM_MAPPER}"):
        diffs.append(f"backend: recorded {rec.backend!r}, requested {SFM_BACKEND}_{SFM_MAPPER}")
    want = _sfm_compared(req.kind, visual_sfm_options(req.kind, req.sfm_cpu))
    for key, value in want.items():
        _compare(diffs, f"options.{key}", rec.options.get(key, "(missing)"), value)
    if diffs:
        raise _differs(d, f"SfM {rec.sfm_id}", diffs)
    return rec


def _created(child: Path, rec: VisualRunRecord) -> datetime:
    """``created_at`` as the training gate writes it: an ISO time with its UTC offset. Anything
    else was not written by the gate, and times with and without an offset cannot be ordered."""
    try:
        when = datetime.fromisoformat(rec.created_at)
    except ValueError as e:
        raise _damaged(child, "train", f"created_at {rec.created_at!r} is not an ISO time") from e
    if when.tzinfo is None or when.utcoffset() is None:
        raise _damaged(child, "train", f"created_at {rec.created_at!r} has no UTC offset")
    return when


def judge_train(visual_root: Path, prep: PreparedTraining) -> tuple[VisualRunRecord, Path] | None:
    """The train stage, judged by the holder of ``visual_root``'s lock (AD-14, D26): the newest
    run of this SfM, profile and data factor that passes ``check_visual``, or None. A directory
    or symlink under a visual-run name that is not such a run is damaged; files (failed logs,
    the lock) and other names are not stage directories."""
    if not visual_root.is_dir():
        return None
    found: list[tuple[datetime, str, VisualRunRecord, Path]] = []
    for child in sorted(visual_root.iterdir()):
        if not VISUAL_ID_RE.fullmatch(child.name):
            continue
        if child.is_symlink():
            raise _damaged(child, "train", "a symlink, not a visual run directory")
        if not child.is_dir():
            continue
        try:
            rec = check_visual(child)
        except ContractError as e:
            raise _damaged(child, "train", str(e)) from e
        if (
            rec.sfm.sfm_id == prep.rec_sfm.sfm_id
            and rec.trainer.profile.name == prep.profile.name
            and rec.trainer_input.data_factor == prep.data_factor
        ):
            found.append((_created(child, rec), child.name, rec, child))
    if not found:
        return None
    _, _, rec, child = max(found, key=lambda t: (t[0], t[1]))
    return rec, child


# ---------------------------------------------------------------- running a stage


def _clean_stale_stage_partials(workdir: Path, echo: Echo) -> list[str]:
    """Remove ``frameset.partial/`` and ``sfm.partial/`` (real directories only); the caller
    holds WORKDIR's lock, so they are a dead process's leftovers (§4.1)."""
    removed: list[str] = []
    for stage, name in STAGE_DIRS.items():
        p = workdir / f"{name}{PARTIAL_SUFFIX}"
        if p.is_symlink() or not p.is_dir():
            continue
        try:
            shutil.rmtree(p)
        except OSError as e:
            raise ContractError(f"could not remove the unfinished {stage} stage {p} ({e})") from e
        echo(f"removed {p}: an unfinished {stage} stage left by a process that no longer runs")
        removed.append(p.name)
    return removed


def _require_free(partial: Path, stage: str) -> None:
    if _entry(partial):
        raise ContractError(
            f"{partial} is in the way (a file or a symlink, not an unfinished stage this run "
            f"removes): move or delete it, then run again; the {stage} stage did not run"
        )


def _discard(partial: Path, echo: Echo) -> None:
    if not _entry(partial):
        return
    try:
        shutil.rmtree(partial)
    except OSError as e:
        echo(
            f"could not remove {partial} ({e}); it is not a stage result, and the next process "
            "that takes the write lock removes it"
        )


def _publish(partial: Path, final: Path, stage: str) -> None:
    """Rename a complete ``<stage>.partial/`` to its final name; a failure leaves it (AD-10)."""
    try:
        os.replace(partial, final)
    except OSError as e:
        raise ContractError(
            f"could not rename {partial} to {final} ({e}); {partial} is left in place and is not "
            f"a {stage} stage result; the next process that takes the write lock removes it "
            "(AD-10)"
        ) from e


def _phase3_frameset(req: RunRequest, extractor: Extractor | None) -> FrameSetRecord:
    """Phase 3's ``build_frameset`` into ``frameset.partial/``, as it is (#18).

    A ``--kind video`` file gets no ``fps`` (Phase 3's window method samples at its fixed
    ``CANDIDATE_FPS``); a substituted extraction of it gets ``synthetic_fps=DEFAULT_FPS``, the
    spacing of the frames the substitute returns (Phase 10 P10-33 ③). A ``--kind video360``
    file gets ``fps=req.fps``."""
    kw: dict[str, Any] = {
        "kind": req.kind,
        "max_frames": req.max_frames,
        "nadir_el_deg": req.nadir_el_deg,
    }
    if req.source_is_file and req.kind == "video":
        kw.update(video=req.source, extractor=extractor)
        if extractor is not None:
            kw.update(synthetic_fps=DEFAULT_FPS)
    elif req.source_is_file:
        kw.update(video=req.source, fps=req.fps, extractor=extractor)
    else:
        kw.update(image_dir=req.source)
    if req.kind == "video360":
        kw.update(ring=VISUAL_RING.model_copy(deep=True), pano_convention=THETA_PRESET)
    rec, _ = build_frameset(req.workdir / f"{FRAMESET_DIR}{PARTIAL_SUFFIX}", **kw)
    return rec


def _phase3_sfm(req: RunRequest, sfm_executor: SfmExecutor | None) -> SfmRecord:
    """Phase 3's ``run_sfm`` of ``frameset/`` into ``sfm.partial/``, as it is (#18)."""
    rec, _ = run_sfm(
        req.workdir / FRAMESET_DIR,
        req.workdir / f"{SFM_DIR}{PARTIAL_SUFFIX}",
        backend=SFM_BACKEND,
        mapper=SFM_MAPPER,
        options=visual_sfm_options(req.kind, req.sfm_cpu),
        executor=sfm_executor,
    )
    return rec


def _in_stage_process(stage: str, req: RunRequest, substitute: object | None) -> bool:
    """Whether ``stage`` runs in a stage process: on POSIX, when it starts a tool (ffmpeg for a
    video file, COLMAP) because nothing substitutes it (see the module text)."""
    if os.name == "nt" or substitute is not None:
        return False
    return req.source_is_file if stage == "frameset" else True


def request_payload(req: RunRequest) -> dict[str, Any]:
    """``req`` as JSON-ready values, for a stage process (``request_from_payload`` reads it)."""
    out: dict[str, Any] = {}
    for f in dataclasses.fields(req):
        value = getattr(req, f.name)
        out[f.name] = str(value) if isinstance(value, Path) else value
    return out


def request_from_payload(payload: dict[str, Any]) -> RunRequest:
    names = {f.name for f in dataclasses.fields(RunRequest)}
    if set(payload) != names:
        raise ContractError(
            f"a stage request names {sorted(payload)}, not the fields {sorted(names)}"
        )
    return RunRequest(
        **{**payload, "source": Path(payload["source"]), "workdir": Path(payload["workdir"])}
    )


def run_stage_in_child(stage: str, payload: dict[str, Any]) -> None:
    """The stage process's work (``minegs.visual.stage_process.child_main``): Phase 3's
    ``build_frameset`` or ``run_sfm`` for this request, writing its ``.partial``; the ``visual
    run`` process that started it renames or removes that."""
    req = request_from_payload(payload)
    if stage == "frameset":
        _phase3_frameset(req, None)
    elif stage == "sfm":
        _phase3_sfm(req, None)
    else:
        raise ContractError(f"unknown stage {stage!r} (one of: {FRAMESET_DIR}, {SFM_DIR})")


def _run_frameset_stage(
    req: RunRequest,
    source_digest: str | None,
    extractor: Extractor | None,
    echo: Echo,
) -> FrameSetRecord:
    wd = req.workdir
    partial, final = wd / f"{FRAMESET_DIR}{PARTIAL_SUFFIX}", wd / FRAMESET_DIR
    _require_free(partial, "frameset")
    try:
        try:
            if _in_stage_process("frameset", req, extractor):
                run_stage_process("frameset", request_payload(req))
                rec, _ = load_frameset(partial)
            else:
                rec = _phase3_frameset(req, extractor)
            if req.kind == "video360":
                try:
                    check_two_to_one(find_images(partial / FRAMES_DIRNAME))
                except ContractError as e:
                    raise ContractError(f"{e}; no frame set was written") from e
            if not req.source_is_file:
                copied = tree_digest(partial / FRAMES_DIRNAME)
                if copied != source_digest:
                    raise ContractError(
                        f"the images copied from SOURCE {req.source} do not digest to SOURCE's "
                        "tree digest read at the start of this run (SOURCE was edited while it "
                        "was read); no frame set was written"
                    )
        except subprocess.CalledProcessError as e:
            raise ContractError(
                f"ffmpeg exited with code {e.returncode} while extracting frames from "
                f"{req.source}; no frame set was written ({_REF} §6)"
            ) from e
        except OSError as e:
            raise ContractError(f"{partial}: cannot write the frame set ({e})") from e
        if _entry(final):
            raise ContractError(f"{final} already exists; a stage is written once (AD-10)")
    except (MinegsError, KeyboardInterrupt):
        _discard(partial, echo)
        raise
    _publish(partial, final, "frameset")
    return rec


def _run_sfm_stage(req: RunRequest, sfm_executor: SfmExecutor | None, echo: Echo) -> SfmRecord:
    wd = req.workdir
    partial, final = wd / f"{SFM_DIR}{PARTIAL_SUFFIX}", wd / SFM_DIR
    _require_free(partial, "sfm")
    try:
        try:
            if _in_stage_process("sfm", req, sfm_executor):
                run_stage_process("sfm", request_payload(req))
                rec, _ = load_sfm(partial)
            else:
                rec = _phase3_sfm(req, sfm_executor)
        except subprocess.CalledProcessError as e:
            raise ContractError(
                f"{e.cmd!r} exited with code {e.returncode}; no SfM was written ({_REF} §6)"
            ) from e
        except OSError as e:
            raise ContractError(f"{partial}: cannot write the SfM ({e})") from e
        if _entry(final):
            raise ContractError(f"{final} already exists; a stage is written once (AD-10)")
    except (MinegsError, KeyboardInterrupt):
        _discard(partial, echo)  # run_sfm may have removed it already
        raise
    _publish(partial, final, "sfm")
    return rec


#: The ending of a refusal that writes nothing (the gate's, the lock's): true of the train stage
#: only, once ``frameset/`` and ``sfm/`` exist (``_train_stage``).
_NOTHING_WRITTEN = re.compile(r"nothing was written(?: or deleted)?(?=\.?\s*\Z)")


def _of_the_train_stage(e: MinegsError, workdir: Path) -> None:
    """A train-stage refusal ending "nothing was written" says it of the train stage: the
    ``frameset/`` and ``sfm/`` it follows, which this same run may have written, are kept."""
    if len(e.args) != 1 or not isinstance(e.args[0], str):
        return
    m = _NOTHING_WRITTEN.search(e.args[0])
    if m is not None:
        e.args = (
            f"{e.args[0][: m.end()]} in the train stage; {FRAMESET_DIR}/ and {SFM_DIR}/ in "
            f"{workdir} are kept as they are",
        )


def _train_stage(
    req: RunRequest,
    facts: SourceFacts,
    trainer_executor: TrainerExecutor | None,
    echo: Echo,
) -> tuple[str, VisualRunRecord, Path]:
    try:
        return _train_stage_in(req, facts, trainer_executor, echo)
    except MinegsError as e:
        _of_the_train_stage(e, req.workdir)
        raise


def _train_stage_in(
    req: RunRequest,
    facts: SourceFacts,
    trainer_executor: TrainerExecutor | None,
    echo: Echo,
) -> tuple[str, VisualRunRecord, Path]:
    wd = req.workdir
    assert req.profile is not None  # check_run_args: the train stage needs a profile
    prep = prepare_visual_training(
        wd / FRAMESET_DIR,
        wd / SFM_DIR,
        profile=req.profile,
        data_factor=req.data_factor,
        trainer_executor=trainer_executor,
    )
    vis = wd / VISUAL_DIR
    if vis.is_symlink() or (vis.exists() and not vis.is_dir()):
        raise ContractError(
            f"{vis} is not a directory a visual run writes (a file or a symlink): move or "
            "delete it, then run again; the train stage did not run"
        )
    try:
        vis.mkdir(exist_ok=True)
    except OSError as e:
        raise ContractError(f"cannot create {vis} ({e}); the train stage did not run") from e
    with write_lock(vis):
        clean_stale_visual_partials(vis, echo)
        done = judge_train(vis, prep)
        if done is not None:
            rec, d = done
            return SKIPPED, rec, d
        rec, d = run_prepared_training(prep, vis, source=facts, echo=echo)
        return WRITTEN, rec, d


# ---------------------------------------------------------------- the command's library


@dataclass
class VisualRunResult:
    """What ``visual_run`` did: each stage it reached, ``"skipped"`` (done) or ``"written"``, and
    the visual run of the train stage (None when the run stopped earlier)."""

    workdir: Path
    stages: dict[str, str] = field(default_factory=dict)
    visual_dir: Path | None = None
    record: VisualRunRecord | None = None
    #: SOURCE's projection evidence for a ``--camera theta`` run (§5.5), else None.
    projection_evidence: str | None = None
    #: Whether SOURCE is a video file (else a folder of images): the evidence line says what
    #: was looked for in it.
    source_is_file: bool = False


def source_facts(
    req: RunRequest, source_digest: str | None, evidence: str | None = None
) -> SourceFacts:
    """``VisualRunRecord.source`` values only ``visual run`` knows (it sees SOURCE): the tree
    digest of a folder, and for ``--camera theta`` the preset and SOURCE's projection evidence."""
    theta = req.camera == THETA_CAMERA_PRESET
    return SourceFacts(
        source_type="file" if req.source_is_file else "directory",
        source_tree_sha256=source_digest,
        camera_preset=THETA_CAMERA_PRESET if theta else None,
        preset_status=PRESET_UNVERIFIED if theta else None,
        projection_evidence=evidence if theta else None,
    )


def theta_checks(req: RunRequest) -> str | None:
    """``--camera theta`` on SOURCE, writing nothing (§5.5, D17): the projection evidence of
    the video file or of the panorama folder's images, and every image of a folder 2:1 (a video
    file's frames are checked once extracted). None for a run without the preset."""
    if req.camera != THETA_CAMERA_PRESET:
        return None
    try:
        evidence = source_projection_evidence(req.source, is_file=req.source_is_file)
        if not req.source_is_file:
            check_two_to_one(find_images(req.source))
    except ContractError as e:
        raise ContractError(f"{e}; nothing was written") from e
    return evidence


def visual_run(
    source: str | Path,
    workdir: str | Path,
    *,
    kind: str,
    camera: str | None = None,
    fps: float | None = None,
    max_frames: int | None = None,
    nadir_el_deg: float | None = None,
    profile: str | None = None,
    data_factor: int | None = None,
    sfm_cpu: bool = False,
    stop_after: str = "train",
    extractor: Extractor | None = None,
    sfm_executor: SfmExecutor | None = None,
    trainer_executor: TrainerExecutor | None = None,
    echo: Echo = print,
) -> VisualRunResult:
    """``visual run SOURCE WORKDIR``: the stages up to ``stop_after``, resumed (see the module
    text). ``extractor``, ``sfm_executor`` and ``trainer_executor`` substitute ffmpeg, COLMAP and
    the trainer from Python only (§5.3 8)."""
    req = check_run_args(
        source,
        workdir,
        kind=kind,
        camera=camera,
        fps=fps,
        max_frames=max_frames,
        nadir_el_deg=nadir_el_deg,
        profile=profile,
        data_factor=data_factor,
        sfm_cpu=sfm_cpu,
        stop_after=stop_after,
    )
    if extractor is not None and not req.source_is_file:
        raise ContractError(
            "an extractor stands in for ffmpeg on a video file; SOURCE is a directory, whose "
            "images are copied as they are; nothing was written"
        )
    evidence = theta_checks(req)  # data refusals of §5.5, ahead of CUDA (D24)
    if evidence is not None:
        # #23: what SOURCE carries (and, when absent, that a dual-fisheye input cannot be told
        # apart) is said before any stage, so a run that fails later still shows it.
        echo(describe_evidence(evidence, is_file=req.source_is_file))
    if trainer_executor is not None:
        executor_runner(trainer_executor)
    elif req.runs("train"):
        require_cuda()  # D24: before WORKDIR exists, not hours into SfM
        pinned_trainer()
    wd = req.workdir
    try:
        wd.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise ContractError(f"cannot create WORKDIR {wd} ({e}); nothing was written") from e

    result = VisualRunResult(
        workdir=wd, projection_evidence=evidence, source_is_file=req.source_is_file
    )
    with write_lock(wd):
        _clean_stale_stage_partials(wd, echo)
        try:
            digest = None if req.source_is_file else tree_digest(req.source)
        except (OSError, UnicodeError) as e:
            raise _unreadable_source(req.source, e) from e

        rec_fs = judge_frameset(wd, req, digest)
        if rec_fs is None:
            judge_sfm(wd, req, None)  # an SfM left without its frame set is refused first
            rec_fs = _run_frameset_stage(req, digest, extractor, echo)
            result.stages["frameset"] = WRITTEN
            echo(
                f"frameset: {WRITTEN} {wd / FRAMESET_DIR} (frame set {rec_fs.frameset_id}, "
                f"{len(rec_fs.images)} images)"
            )
        else:
            result.stages["frameset"] = SKIPPED
            echo(
                f"frameset: {SKIPPED}, {wd / FRAMESET_DIR} is complete for this request "
                f"(frame set {rec_fs.frameset_id})"
            )
        if not req.runs("sfm"):
            return result

        rec_sfm = judge_sfm(wd, req, rec_fs)
        if rec_sfm is None:
            rec_sfm = _run_sfm_stage(req, sfm_executor, echo)
            result.stages["sfm"] = WRITTEN
            echo(
                f"sfm: {WRITTEN} {wd / SFM_DIR} (SfM {rec_sfm.sfm_id}, "
                f"{rec_sfm.registered_images} registered images, {rec_sfm.points} points)"
            )
        else:
            result.stages["sfm"] = SKIPPED
            echo(
                f"sfm: {SKIPPED}, {wd / SFM_DIR} is complete for this request "
                f"(SfM {rec_sfm.sfm_id})"
            )
        if not req.runs("train"):
            return result

        facts = source_facts(req, digest, evidence)
        outcome, rec, d = _train_stage(req, facts, trainer_executor, echo)
        result.stages["train"] = outcome
        result.visual_dir, result.record = d, rec
        if outcome == WRITTEN:
            echo(f"train: {WRITTEN} {d} (visual run {rec.visual_id})")
        else:
            echo(f"train: {SKIPPED}, {d} is complete for this request (visual run {rec.visual_id})")
        return result


__all__ = [
    "BLUR_THRESHOLD",
    "CAMERAS",
    "CANDIDATE_FPS",
    "DEFAULT_FPS",
    "FRAMESET_DIR",
    "FRAME_PATTERN",
    "HAMMING_THRESHOLD",
    "INTERVAL_S",
    "KINDS",
    "SFM_DIR",
    "SKIPPED",
    "STAGES",
    "VISUAL_DIR",
    "VISUAL_RING",
    "WRITTEN",
    "RunRequest",
    "VisualRunResult",
    "check_run_args",
    "judge_frameset",
    "judge_sfm",
    "judge_train",
    "request_from_payload",
    "request_payload",
    "run_stage_in_child",
    "source_facts",
    "theta_checks",
    "visual_run",
    "visual_sfm_options",
]
