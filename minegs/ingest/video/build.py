"""Building a frame set: extraction, selection, 360 crops, masks (§Phase 3 C1).

One function assembles the whole thing — ``build_frameset`` — and the layout it writes is the
point of the module:

    <frameset_dir>/
      frameset.json     the record (minegs/ingest/video/models.py)
      frames/           what came out of the video, before selection (the window method of a
                        --kind video file writes only the frame each window keeps)
      images/           *exactly* what SfM is given
      masks/            optional, one per image, named the way COLMAP looks for them

``images/`` is not a filtered view of ``frames/`` that a caller is trusted to respect; it is a
separate directory holding only the frames selection kept, or their crops. The SfM backend is
pointed at it. That is what makes "a rejected frame cannot reach the reconstruction" a
property of the layout rather than of everyone remembering to pass the right flag.

The extractor is a seam. On a machine without ffmpeg the frames can be produced by copying an
existing directory, and the record says so (``real_execution: false``). There is no CLI flag
for it: substituting the decoder is something a test does to exercise the rest of the chain,
not something an operator should be able to do to a survey.

How the kept frames are chosen is decided by one resolver, ``resolve_selection`` (Phase 10
P10-33, the PO's Q48 (b) of 2026-12-22). A ``--kind video`` video file keeps one frame per 0.5 s
window: of the candidates a fixed 10 per second sample puts in the window, the one with the
largest ``blur_score``, the earlier on a tie, with no blur floor and no duplicate removal. Every
other input (a ``--kind video360`` file, any directory SOURCE, an ``image_set``) keeps the
threshold method, a blur floor of 60 and a dHash distance of 6 by default. A ``--kind video360``
video file's own projection evidence is read before anything is written, and a file whose
metadata says it is not a stitched equirectangular panorama (a dual-fisheye video) is refused
(Phase 3 §17.10, PO 2026-12-22).
"""

from __future__ import annotations

import math
import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from minegs.core.errors import ContractError, MissingDependencyError
from minegs.core.provenance import make_id, sha256_file, source_asset, stamp
from minegs.ingest.common.equirect import CropView, RingCropSpec, crop_equirect
from minegs.ingest.common.focal35 import QUICKTIME_KEY, quicktime_focal_35mm
from minegs.ingest.common.geometry import PanoConvention
from minegs.ingest.common.projection_evidence import PHASE3_WORDING, mp4_projection_evidence
from minegs.ingest.video.frames import CANDIDATE_FPS, FFMPEG_MISSING
from minegs.ingest.video.models import (
    FRAMESET_FILE,
    # Matched case-insensitively. The old selector globbed `*.png` and `*.jpg` literally and
    # non-recursively, so a `.jpeg` from a phone and every crop under a view directory vanished
    # without a word. Shared with the record's own check, which enumerates this same set.
    IMAGE_SUFFIXES,
    INTERVAL_METHOD,
    CameraMetadata,
    CropRecord,
    ExtractionRecord,
    FrameDecision,
    FrameSetKind,
    FrameSetRecord,
    ImageEntry,
    MaskRecord,
    SelectionMethod,
    SelectionRecord,
    check_frameset,
    expected_mask_name,
    images_digest,
)

FRAMES_DIRNAME = "frames"
IMAGES_DIRNAME = "images"
MASKS_DIRNAME = "masks"

_OWNED = frozenset({FRAMESET_FILE, FRAMES_DIRNAME, IMAGES_DIRNAME, MASKS_DIRNAME})

#: Signature of the frame-extraction seam: (video, out_dir, settings) -> the frames written.
Extractor = Callable[[Path, Path, dict[str, Any]], list[Path]]

#: The threshold method's defaults (a ``--kind video360`` file, any directory SOURCE, an
#: ``image_set``): the blur floor and the dHash distance ``build_frameset`` has always taken.
THRESHOLD_BLUR: float = 60.0
THRESHOLD_HAMMING: int = 6
#: The window method's window length: a PO constant (Phase 10 P10-33 ⑩), not a threshold row
#: and not tuned on field data. Its candidates come from a ``CANDIDATE_FPS`` per second sample
#: (the PO constant of Q48 (b), 2026-12-22, re-exported here).
DEFAULT_INTERVAL_S: float = 0.5

#: The CLI names of the threshold method's options that a ``--kind video`` file refuses, by
#: ``build_frameset`` keyword.
_THRESHOLD_OPTIONS = (
    ("fps", "--fps"),
    ("blur_threshold", "--blur (blur_threshold)"),
    ("hamming_threshold", "--hamming (hamming_threshold)"),
)
_NOTHING = "no frame set was written"


@dataclass(frozen=True)
class SelectionPlan:
    """What ``resolve_selection`` decided for one request.

    ``method`` is ``"threshold"`` or ``INTERVAL_METHOD``. The window method records its switched
    off rules as ``blur_threshold`` 0.0 and ``hamming_threshold`` -1 (AD-24); ``interval_s`` is
    its window length and ``rate`` its candidate rate (``CANDIDATE_FPS`` for ffmpeg, the
    ``synthetic_fps`` spacing for a substituted extraction). Both are None for the threshold
    method."""

    method: SelectionMethod
    blur_threshold: float
    hamming_threshold: int
    interval_s: float | None = None
    rate: float | None = None


def _positive_number(value: object) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
        and value > 0
    )


def _input_words(kind: str, video: object, image_dir: object) -> str:
    if image_dir is not None:
        return "a directory SOURCE"
    if video is None:
        return "a request without a video file"
    return f"a --kind {kind} file"


def _check_window_pattern(pattern: str) -> None:
    """The window method names each kept frame ``pattern % (window + 1)`` itself (ffmpeg names
    the threshold method's files), so the pattern must give one image file name per number,
    inside ``frames/``."""
    try:
        first, second = pattern % 1, pattern % 2
    except (TypeError, ValueError) as e:
        why = f"pattern % 1 fails: {e}"
    else:
        name = Path(first)
        if first == second:
            why = "it gives the same name to every window"
        elif name.suffix.lower() not in IMAGE_SUFFIXES:
            why = f"{first!r} is not an image file name ({sorted(IMAGE_SUFFIXES)})"
        elif name.is_absolute() or ".." in name.parts:
            why = f"{first!r} lies outside the frame set's {FRAMES_DIRNAME}/"
        else:
            return
    raise ContractError(
        f"pattern {pattern!r} does not name one image file per window ({why}); {_NOTHING}"
    )


def resolve_selection(
    kind: str,
    *,
    video: str | Path | None,
    image_dir: str | Path | None,
    fps: float | None = None,
    blur_threshold: float | None = None,
    hamming_threshold: int | None = None,
    interval_s: float | None = None,
    synthetic_fps: float | None = None,
    extractor: Extractor | None = None,
    pattern: str = "v_%06d.png",
    max_frames: int | None = None,
) -> SelectionPlan:
    """The Phase 3 resolver (Phase 10 P10-33 ①, ⑨): which selection a request gets, and the
    refusals of what that selection does not take. Pure; it writes and reads nothing.

    The window method applies when SOURCE is a video file and ``kind`` is ``"video"``
    (``image_dir is None and video is not None and kind == "video"``). It refuses ``fps``,
    ``blur_threshold`` and ``hamming_threshold`` given (the sample is a fixed 10 per second and
    there is no floor and no duplicate removal), an ``interval_s`` that is not a finite number
    of seconds above 0 (None is ``DEFAULT_INTERVAL_S``), ``synthetic_fps`` with the real ffmpeg,
    a substituted extraction without ``synthetic_fps`` (its frames' spacing; fail closed), a
    ``pattern`` that does not name one image file per window, and a ``max_frames`` that is not
    a whole number of at least 1 (0 keeps no window's frame, so that selection is certain to be
    refused; refusing it here keeps an existing frame set under ``overwrite``).

    Every other request keeps the threshold method with the given thresholds or
    ``THRESHOLD_BLUR`` / ``THRESHOLD_HAMMING``, and refuses ``interval_s`` and ``synthetic_fps``
    (never silently ignored). Both ``video`` and ``image_dir`` given is refused for every kind."""
    if video is not None and image_dir is not None:
        raise ContractError(
            f"a frame set is cut from one SOURCE, and this request names both a video file "
            f"({video}) and an image directory ({image_dir}); which one it is of would be "
            f"undecided; {_NOTHING}"
        )
    if not (image_dir is None and video is not None and kind == "video"):
        what = _input_words(kind, video, image_dir)
        for name, value in (
            ("--interval-s (interval_s)", interval_s),
            ("synthetic_fps", synthetic_fps),
        ):
            if value is not None:
                raise ContractError(
                    f"{name} is only for a --kind video file, and this is {what}, which keeps "
                    "the threshold method (a blur floor and duplicate removal; "
                    f"docs/PHASE10_CONTRACT.md §13.6 P10-33 ①); {_NOTHING}"
                )
        return SelectionPlan(
            method="threshold",
            blur_threshold=THRESHOLD_BLUR if blur_threshold is None else blur_threshold,
            hamming_threshold=THRESHOLD_HAMMING if hamming_threshold is None else hamming_threshold,
        )

    values = {"fps": fps, "blur_threshold": blur_threshold, "hamming_threshold": hamming_threshold}
    given = [flag for key, flag in _THRESHOLD_OPTIONS if values[key] is not None]
    if given:
        raise ContractError(
            f"{', '.join(given)} {'is' if len(given) == 1 else 'are'} not taken for a --kind "
            f"video file: Phase 3 keeps one frame per --interval-s window (default "
            f"{DEFAULT_INTERVAL_S:g} s), the candidate with the largest blur_score out of a fixed "
            f"{CANDIDATE_FPS:g} per second sample, with no blur floor and no duplicate removal "
            f"(docs/PHASE10_CONTRACT.md §13.6 P10-33 ⑨, PO Q48 (b)); {_NOTHING}"
        )
    if interval_s is None:
        interval_s = DEFAULT_INTERVAL_S
    elif not _positive_number(interval_s):
        raise ContractError(
            f"--interval-s (interval_s) must be a finite number of seconds above 0, got "
            f"{interval_s!r}; {_NOTHING}"
        )
    if max_frames is not None and (
        isinstance(max_frames, bool) or not isinstance(max_frames, int) or max_frames < 1
    ):
        raise ContractError(
            f"--max-frames (max_frames) must be a whole number of at least 1 for a --kind video "
            f"file, got {max_frames!r}: the window method keeps the first max_frames windows' "
            f"frames, and this would keep none (docs/PHASE10_CONTRACT.md §13.6 P10-33 ⑦); "
            f"{_NOTHING}"
        )
    if extractor is None:
        if synthetic_fps is not None:
            raise ContractError(
                "synthetic_fps is the spacing of a substituted extraction's frames, and this "
                f"request runs ffmpeg, whose sample is a fixed {CANDIDATE_FPS:g} per second; "
                f"{_NOTHING}"
            )
        rate = CANDIDATE_FPS
    elif synthetic_fps is None:
        raise ContractError(
            "a substituted extraction of a --kind video file needs synthetic_fps, the spacing "
            "of the frames it returns (per second): without it they cannot be placed in "
            f"windows (docs/PHASE10_CONTRACT.md §13.6 P10-33 ③); {_NOTHING}"
        )
    elif not _positive_number(synthetic_fps):
        raise ContractError(
            f"synthetic_fps must be a finite number above 0, got {synthetic_fps!r}; {_NOTHING}"
        )
    else:
        rate = float(synthetic_fps)
    _check_window_pattern(pattern)
    return SelectionPlan(
        method=INTERVAL_METHOD,
        blur_threshold=0.0,
        hamming_threshold=-1,
        interval_s=float(interval_s),
        rate=rate,
    )


def find_images(root: str | Path) -> list[Path]:
    """Every image under *root*, recursively, sorted by path relative to it.

    Recursive because a 360 crop set lives in per-view subdirectories, and sorted so that a
    sequential matcher sees frames in a stable order.
    """
    root = Path(root)
    if not root.is_dir():
        raise ContractError(f"{root}: not a directory")
    found = [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES]
    return sorted(found, key=lambda p: p.relative_to(root).as_posix())


def prepare_frameset_dir(out_dir: str | Path, overwrite: bool) -> None:
    """Refuse to write into a directory that is not ours, or is ours and already occupied.

    Same rule as the E57 extractor (§0B): a foreign file is refused whatever the flags say,
    because this never deletes anything it did not write; an occupied frame set of our own is
    refused unless the caller asked for a replacement, because two extractions mixed in one
    directory cannot be told apart afterwards.
    """
    out = Path(out_dir)
    if out.is_symlink():
        raise ContractError(
            f"{out} is a symlink. A frame set is published by writing a directory tree, so "
            "point this at the real directory."
        )
    if out.exists() and not out.is_dir():
        raise ContractError(f"{out} exists and is not a directory")
    if not out.exists() or not any(out.iterdir()):
        return
    foreign = sorted(e.name for e in out.iterdir() if e.name not in _OWNED or e.is_symlink())
    if foreign:
        raise ContractError(
            f"{out} holds files this command did not write ({foreign[:5]}). It replaces a "
            "whole frame set and will not delete anything else. Use a directory of its own."
        )
    if not overwrite:
        raise ContractError(
            f"{out} already holds a frame set. Writing into it would mix two extractions whose "
            "frames cannot be told apart afterwards. Use a new directory, or pass --overwrite."
        )
    for name in sorted(_OWNED):
        path = out / name
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        elif path.is_file():
            path.unlink()


def _ffmpeg_extract(video: Path, out_dir: Path, settings: dict[str, Any]) -> list[Path]:
    from minegs.ingest.video.frames import extract_frames

    return extract_frames(video, out_dir, **settings)


def copy_extractor(source_dir: str | Path) -> Extractor:
    """A substitution: take the frames from a directory that already holds them.

    For the structural gate, which has no ffmpeg and no video. Recorded as
    ``real_execution: false`` by :func:`extract_frames_recorded`, so nothing downstream can
    mistake the result for evidence that a real decode happened.
    """
    src = Path(source_dir)

    def _copy(_video: Path, out_dir: Path, _settings: dict[str, Any]) -> list[Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        for image in find_images(src):
            target = out_dir / image.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(image, target)
        return find_images(out_dir)

    return _copy


def extract_frames_recorded(
    video: str | Path | None,
    frames_dir: Path,
    *,
    fps: float | None = None,
    scale_width: int | None = None,
    start_s: float | None = None,
    duration_s: float | None = None,
    pattern: str = "v_%06d.png",
    extractor: Extractor | None = None,
) -> tuple[list[Path], ExtractionRecord]:
    """Produce the frames and say exactly how, including whether the real decoder ran."""
    frames_dir.mkdir(parents=True, exist_ok=True)
    if video is None:
        frames = find_images(frames_dir)
        return frames, ExtractionRecord(method="none", real_execution=True)

    settings: dict[str, Any] = {"pattern": pattern}
    if fps is not None:
        settings["fps"] = fps
    if scale_width is not None:
        settings["scale_width"] = scale_width
    if start_s is not None:
        settings["start_s"] = start_s
    if duration_s is not None:
        settings["duration_s"] = duration_s

    from minegs.ingest.video.frames import extract_command

    argv = extract_command(video, frames_dir, **settings)
    if extractor is None:
        frames = _ffmpeg_extract(Path(video), frames_dir, settings)
        method, real = "ffmpeg", True
        from minegs.core.provenance import _cli_version

        tool = _cli_version("ffmpeg")
    else:
        frames = extractor(Path(video), frames_dir, settings)
        method, real, tool = "copy", False, None
    if not frames:
        raise ContractError(
            f"extraction produced no frames in {frames_dir}. A frame set with nothing in it is "
            "not a smaller reconstruction, it is no reconstruction; check the input and the "
            "extraction settings."
        )
    return frames, ExtractionRecord(
        method=method,  # type: ignore[arg-type]
        argv=[str(a) for a in argv],
        fps=fps,
        scale_width=scale_width,
        start_s=start_s,
        duration_s=duration_s,
        pattern=pattern,
        tool_version=tool,
        real_execution=real,
    )


def select_frames_recorded(
    frames: list[Path],
    frames_root: Path,
    *,
    blur_threshold: float,
    hamming_threshold: int,
    max_frames: int | None,
) -> SelectionRecord:
    """Score the frames and record every decision, kept or not.

    Refuses an empty input rather than reporting that it kept none of none. "kept 0 / 0" with a
    success exit is how a mistyped directory used to look exactly like a clean run.
    """
    if not frames:
        raise ContractError(
            f"no images found under {frames_root} (looked for {sorted(IMAGE_SUFFIXES)}, "
            "recursively). Nothing to select from."
        )
    from minegs.ingest.video.dedup_blur import select_frames

    decisions = select_frames(frames, blur_threshold, hamming_threshold, max_frames)
    recorded = [
        FrameDecision(
            name=Path(d.path).relative_to(frames_root).as_posix(),
            blur=d.blur,
            phash=f"{d.hash:016x}",
            keep=d.keep,
            reason=d.reason,
        )
        for d in decisions
    ]
    kept = sum(1 for d in recorded if d.keep)
    if kept == 0:
        raise ContractError(
            f"selection kept none of {len(recorded)} frames (blur < {blur_threshold}, or all "
            "near-duplicates). Loosen the thresholds rather than reconstructing from nothing."
        )
    return SelectionRecord(
        blur_threshold=blur_threshold,
        hamming_threshold=hamming_threshold,
        max_frames=max_frames,
        considered=len(recorded),
        kept=kept,
        decisions=recorded,
    )


def extract_select_interval(
    video: str | Path,
    frames_dir: Path,
    *,
    rate: float,
    interval_s: float,
    scale_width: int | None = None,
    start_s: float | None = None,
    duration_s: float | None = None,
    pattern: str = "v_%06d.png",
    max_frames: int | None = None,
    extractor: Extractor | None = None,
) -> tuple[ExtractionRecord, SelectionRecord]:
    """The window method of a ``--kind video`` file (Phase 10 P10-33, PO Q48 (b)): extract,
    choose one frame per ``interval_s`` window and record every candidate.

    Real path (``extractor`` None): ffmpeg's ``rate`` per second sample (``CANDIDATE_FPS``) is
    read through a pipe (``sample_command``, ``open_samples``) and scored in memory; only the
    frame each window keeps is written, as ``frames/<pattern % (window + 1)>``, so frame k is the
    choice of window k - 1. A candidate not kept is never written, and its row is named
    ``sample_<k + 1>`` with no image suffix. Whatever ends the reading (ffmpeg's exit, a failed
    write, an interrupt), ffmpeg is killed and waited for when it still runs; its non-zero exit
    is ``subprocess.CalledProcessError``, as on the threshold path.

    Substituted extraction: ``extractor`` writes its frames with the settings ``pattern``,
    ``synthetic_fps`` (= ``rate``, the spacing the frames are read at) and the trims; they are
    the candidates in the order returned, under their own names, and stay in ``frames/``.
    Recorded as ``method "copy"``, ``real_execution false``, with the argv the real path would
    run.

    ``ExtractionRecord.fps`` is ``rate``: ``check_frameset`` counts the windows in it. On the real
    path ``rate`` must be ``CANDIDATE_FPS``, the rate ffmpeg samples at, so that the record says
    the rate that ran; another is refused before anything is started. Refuses (``ContractError``)
    a sample with no candidate, a selection that kept none (``max_frames`` 0), and a kept frame
    whose name is longer than the file system takes (an ``interval_s`` so short that the window
    number has hundreds of digits)."""
    from minegs.ingest.video.dedup_blur import select_by_interval
    from minegs.ingest.video.frames import open_samples, sample_command

    video = Path(video)
    if extractor is None and (
        isinstance(rate, bool) or not isinstance(rate, (int, float)) or rate != CANDIDATE_FPS
    ):
        raise ContractError(
            f"the real sample is ffmpeg's fixed {CANDIDATE_FPS:g} per second, and rate {rate!r} "
            "would record another rate than the one that ran (ExtractionRecord.fps); rate is "
            "CANDIDATE_FPS for ffmpeg, and another spacing is a substituted extraction's "
            f"synthetic_fps; {_NOTHING}"
        )
    frames_dir.mkdir(parents=True, exist_ok=True)
    argv = sample_command(
        video,
        fps=CANDIDATE_FPS,
        scale_width=scale_width,
        start_s=start_s,
        duration_s=duration_s,
    )
    if extractor is None:
        written: dict[int, str] = {}
        name_max = _name_max(frames_dir)

        def on_keep(window: int, sample: int, array: np.ndarray) -> None:
            name = pattern % (window + 1)
            longest = max(len(os.fsencode(part)) for part in Path(name).parts)
            if longest > name_max:
                raise ContractError(
                    f"--interval-s (interval_s) {interval_s!r} s puts candidate {sample} in window "
                    f"{window}, and the name of that window's frame ({name[:24]}…) is {longest} "
                    f"bytes long, more than this file system takes ({name_max}); a window this "
                    f"short cannot be written; {_NOTHING}"
                )
            _write_image(array, frames_dir / name)
            written[sample] = name

        with open_samples(argv) as samples:
            chosen = select_by_interval(
                samples, rate=rate, interval_s=interval_s, max_frames=max_frames, on_keep=on_keep
            )
        names = [
            written[d.sample] if d.keep else f"sample_{d.sample + 1:06d}" for d in chosen.decisions
        ]
        from minegs.core.provenance import _cli_version

        method, real, tool = "ffmpeg", True, _cli_version("ffmpeg")
    else:
        settings: dict[str, Any] = {"pattern": pattern, "synthetic_fps": rate}
        for key, value in (
            ("scale_width", scale_width),
            ("start_s", start_s),
            ("duration_s", duration_s),
        ):
            if value is not None:
                settings[key] = value
        frames = [Path(p) for p in extractor(video, frames_dir, settings)]
        names = [p.relative_to(frames_dir).as_posix() for p in frames]
        chosen = select_by_interval(
            (_read_image(p) for p in frames),
            rate=rate,
            interval_s=interval_s,
            max_frames=max_frames,
        )
        method, real, tool = "copy", False, None

    if not chosen.decisions:
        raise ContractError(
            f"extraction produced no candidate from {video}: the {rate:g} per second sample is "
            "empty. A frame set with nothing in it is not a smaller reconstruction, it is no "
            "reconstruction; check the input and the extraction settings."
        )
    if chosen.kept == 0:
        raise ContractError(
            f"selection kept none of {len(chosen.decisions)} candidates in {chosen.windows} "
            f"windows (max_frames {max_frames}). Reconstructing from nothing is not a result."
        )
    decisions = [
        FrameDecision(
            name=name,
            blur=d.blur,
            phash=f"{d.hash:016x}",
            keep=d.keep,
            reason=d.reason,
            sample=d.sample,
            window=d.window,
        )
        for name, d in zip(names, chosen.decisions, strict=True)
    ]
    selection = SelectionRecord(
        blur_threshold=0.0,
        hamming_threshold=-1,
        max_frames=max_frames,
        method=INTERVAL_METHOD,
        interval_s=interval_s,
        windows=chosen.windows,
        empty_windows=chosen.empty_windows,
        max_gap_s=chosen.max_gap_s,
        considered=len(decisions),
        kept=chosen.kept,
        decisions=decisions,
    )
    extraction = ExtractionRecord(
        method=method,  # type: ignore[arg-type]
        argv=[str(a) for a in argv],
        fps=rate,
        scale_width=scale_width,
        start_s=start_s,
        duration_s=duration_s,
        pattern=pattern,
        tool_version=tool,
        real_execution=real,
    )
    return extraction, selection


def _name_max(directory: Path) -> int:
    """The longest file name ``directory``'s file system takes, in bytes (255 where it cannot
    say: the common limit)."""
    try:
        return int(os.pathconf(directory, "PC_NAME_MAX"))
    except (AttributeError, OSError, ValueError):
        return 255


def _read_image(path: Path) -> np.ndarray:
    from PIL import Image

    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"))


def _write_image(arr: np.ndarray, path: Path) -> None:
    from PIL import Image

    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr).save(path)


def cut_ring_crops(
    kept: list[Path],
    frames_root: Path,
    images_dir: Path,
    spec: RingCropSpec,
    convention: PanoConvention,
) -> list[CropRecord]:
    """Cut every kept panorama into the ring's views, recording each crop's own geometry.

    The crop's yaw, pitch and intrinsics are written next to its digest. A path like
    ``p0y03/p0y03_v_000007.png`` is convenient and is not evidence: the rig is derived from
    these records, and a crop whose bytes change stops matching the orientation it was cut at.
    """
    views = spec.crops()
    K = spec.K()
    out: list[CropRecord] = []
    for pano_path in kept:
        pano = _read_image(pano_path)
        parent = pano_path.relative_to(frames_root).as_posix()
        stem = Path(parent).stem
        for view in views:
            arr = crop_equirect(pano, view, convention)
            # The view is in the file name and not only in the directory. Downstream, a depth
            # map is named after an image's *stem* (§Phase 1B), so `p0y00/v_07.png` and
            # `p0y01/v_07.png` would both want `v_07.npy`: one render would overwrite the
            # other and both views would then back-project the same map. Repeating the view
            # here is redundant to a reader and is the thing that keeps the stems distinct.
            # It is a *prefix* (Phase 10 P10-14 b): the rig's image_prefix for this view is
            # `p0y00/p0y00_`, and COLMAP puts the images whose names are equal once their
            # prefix is removed into one rig frame. Here that remainder is the panorama's
            # stem, so the crops of one panorama form one frame. With the view as a suffix
            # every crop was a frame of its own and the rig bound nothing.
            name = f"{view.name}/{view.name}_{stem}.png"
            target = images_dir / name
            _write_image(arr, target)
            out.append(
                CropRecord(
                    name=name,
                    parent_frame=parent,
                    view=view.name,
                    yaw_deg=view.yaw_deg,
                    pitch_deg=view.pitch_deg,
                    width=spec.width,
                    height=spec.height,
                    fx=float(K[0, 0]),
                    fy=float(K[1, 1]),
                    cx=float(K[0, 2]),
                    cy=float(K[1, 2]),
                    sha256=sha256_file(target),
                )
            )
    return out


def _copy_kept(kept: list[Path], frames_root: Path, images_dir: Path) -> list[str]:
    names: list[str] = []
    for path in kept:
        rel = path.relative_to(frames_root).as_posix()
        target = images_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        names.append(rel)
    return names


def write_masks(
    frameset_dir: Path,
    images: list[str],
    crops: list[CropRecord],
    spec: RingCropSpec | None,
    *,
    nadir_el_deg: float | None = None,
    boxes: list[tuple[int, int, int, int]] | None = None,
) -> list[MaskRecord]:
    """Write one mask per image, named the way COLMAP looks for it, and record the binding.

    COLMAP ignores a mask whose name does not match an image, without complaining, so the
    names are produced here from the image list rather than assembled by hand somewhere else.
    """
    if nadir_el_deg is None and not boxes:
        return []
    from minegs.ingest.video.masks import box_mask, nadir_mask_for_crop, write_mask

    masks_dir = frameset_dir / MASKS_DIRNAME
    by_name = {c.name: c for c in crops}
    out: list[MaskRecord] = []
    for name in images:
        crop = by_name.get(name)
        if nadir_el_deg is not None and crop is not None and spec is not None:
            view = CropView(crop.view, crop.yaw_deg, crop.pitch_deg, spec)
            arr = nadir_mask_for_crop(view, nadir_el_deg)
            method: Any = "nadir_crop"
            params: dict[str, Any] = {"nadir_el_deg": nadir_el_deg}
        elif boxes:
            sample = _read_image(frameset_dir / IMAGES_DIRNAME / name)
            arr = box_mask(sample.shape[1], sample.shape[0], boxes)
            method, params = "box", {"boxes": [list(b) for b in boxes]}
        else:
            continue
        mask_name = expected_mask_name(name)
        target = masks_dir / mask_name
        write_mask(arr, name, masks_dir)
        out.append(
            MaskRecord(
                image=name,
                mask_file=mask_name,
                method=method,
                parameters=params,
                sha256=sha256_file(target),
            )
        )
    return out


def _camera_metadata(video: str | Path) -> CameraMetadata | None:
    focal = quicktime_focal_35mm(video)
    if focal is None:
        return None
    return CameraMetadata(focal_35mm=focal, source="quicktime_mdta", key=QUICKTIME_KEY)


def build_frameset(
    out_dir: str | Path,
    *,
    kind: FrameSetKind,
    video: str | Path | None = None,
    image_dir: str | Path | None = None,
    fps: float | None = None,
    scale_width: int | None = None,
    start_s: float | None = None,
    duration_s: float | None = None,
    pattern: str = "v_%06d.png",
    blur_threshold: float | None = None,
    hamming_threshold: int | None = None,
    max_frames: int | None = None,
    ring: RingCropSpec | None = None,
    pano_convention: PanoConvention | None = None,
    nadir_el_deg: float | None = None,
    mask_boxes: list[tuple[int, int, int, int]] | None = None,
    overwrite: bool = False,
    extractor: Extractor | None = None,
    interval_s: float | None = None,
    synthetic_fps: float | None = None,
) -> tuple[FrameSetRecord, Path]:
    """Extract, select, crop, mask, and write the artifact that says what SfM will be fed.

    ``resolve_selection`` decides the selection: the window method for a ``--kind video`` video
    file (``interval_s``, default 0.5 s; ``synthetic_fps`` is the spacing of a substituted
    extraction's frames), the threshold method for every other input (``blur_threshold`` and
    ``hamming_threshold``, default 60 and 6). What a request's selection does not take is
    refused before anything is written, and so is a ``--kind video360`` video file whose own
    metadata says it is not a stitched equirectangular panorama, or whose metadata is there and
    cannot be read: with ``overwrite`` an existing frame set is then left as it is. Nothing is
    printed for that evidence; ``"absent"`` evidence goes on (Phase 3 §17.10)."""
    out = Path(out_dir)
    # Every refusal of the request itself comes before prepare_frameset_dir, which deletes an
    # existing frame set under overwrite.
    plan = resolve_selection(
        kind,
        video=video,
        image_dir=image_dir,
        fps=fps,
        blur_threshold=blur_threshold,
        hamming_threshold=hamming_threshold,
        interval_s=interval_s,
        synthetic_fps=synthetic_fps,
        extractor=extractor,
        pattern=pattern,
        max_frames=max_frames,
    )
    if kind == "video360" and video is not None:
        # The PO's answer of 2026-12-22 (Phase 3 §17.10): the THETA projection evidence of
        # visual run --camera theta, read the same way. The label is not recorded (no field).
        try:
            mp4_projection_evidence(video, wording=PHASE3_WORDING)
        except ContractError as e:
            raise ContractError(f"{e}; {_NOTHING}") from e
    if plan.method == INTERVAL_METHOD and extractor is None and shutil.which("ffmpeg") is None:
        # The window method's sample cannot start without ffmpeg: say so (exit 4, the text of
        # extract_frames) before prepare_frameset_dir deletes an existing set under overwrite.
        raise MissingDependencyError(*FFMPEG_MISSING)
    prepare_frameset_dir(out, overwrite)
    out.mkdir(parents=True, exist_ok=True)
    frames_dir = out / FRAMES_DIRNAME
    images_dir = out / IMAGES_DIRNAME

    if kind == "video360" and ring is None:
        raise ContractError("a 360 frame set needs a ring crop spec")
    if kind == "video360" and pano_convention is None:
        raise ContractError(
            "a 360 video frame set needs an explicit panorama convention. The library default "
            "names E57 as its source, which is a statement about a scanner's panorama and not "
            "about this camera's; leaving it implicit would make an unmeasured azimuth sign "
            "and elevation flip into a fixed geometric constraint on the reconstruction."
        )
    if pano_convention is not None and pano_convention.source == "E57Embedded":
        raise ContractError(
            "the panorama convention for this frame set claims source 'E57Embedded'. That is "
            "the scanner path's convention, carried by the file a scanner wrote; a camera's "
            "has to be calibrated or configured and named as what it is."
        )

    if plan.method == INTERVAL_METHOD:
        assert video is not None and plan.rate is not None and plan.interval_s is not None
        extraction, selection = extract_select_interval(
            video,
            frames_dir,
            rate=plan.rate,
            interval_s=plan.interval_s,
            scale_width=scale_width,
            start_s=start_s,
            duration_s=duration_s,
            pattern=pattern,
            max_frames=max_frames,
            extractor=extractor,
        )
    elif image_dir is not None:
        frames_dir.mkdir(parents=True, exist_ok=True)
        for image in find_images(image_dir):
            target = frames_dir / image.relative_to(Path(image_dir))
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(image, target)
        frames, extraction = (
            find_images(frames_dir),
            ExtractionRecord(method="none", real_execution=True),
        )
        if not frames:
            raise ContractError(f"no images found under {image_dir}")
    else:
        frames, extraction = extract_frames_recorded(
            video,
            frames_dir,
            fps=fps,
            scale_width=scale_width,
            start_s=start_s,
            duration_s=duration_s,
            pattern=pattern,
            extractor=extractor,
        )

    if plan.method != INTERVAL_METHOD:
        selection = select_frames_recorded(
            frames,
            frames_dir,
            blur_threshold=plan.blur_threshold,
            hamming_threshold=plan.hamming_threshold,
            max_frames=max_frames,
        )
    # The kept rows name the files in frames/ on both methods.
    kept = [frames_dir / d.name for d in selection.decisions if d.keep]

    images_dir.mkdir(parents=True, exist_ok=True)
    if kind == "video360":
        assert ring is not None and pano_convention is not None
        crops = cut_ring_crops(kept, frames_dir, images_dir, ring, pano_convention)
        names = [c.name for c in crops]
    else:
        crops = []
        names = _copy_kept(kept, frames_dir, images_dir)

    masks = write_masks(out, names, crops, ring, nadir_el_deg=nadir_el_deg, boxes=mask_boxes)
    entries = [ImageEntry(name=n, sha256=sha256_file(images_dir / n)) for n in names]
    record = FrameSetRecord(
        schema_version=FrameSetRecord.SCHEMA_VERSION,
        frameset_id=make_id("frameset"),
        kind=kind,
        source_name=Path(video).name if video is not None else None,
        source_sha256=sha256_file(video) if video is not None else None,
        camera_metadata=_camera_metadata(video) if video is not None else None,
        extraction=extraction,
        selection=selection,
        pano_convention=pano_convention,
        crop_spec=ring.model_dump(mode="json") if ring is not None else None,
        crops=crops,
        masks=masks,
        images_dir=IMAGES_DIRNAME,
        masks_dir=MASKS_DIRNAME if masks else None,
        images=entries,
        images_sha256=images_digest(entries),
        provenance=stamp(
            {
                "kind": kind,
                "method": plan.method,
                "blur": plan.blur_threshold,
                "hamming": plan.hamming_threshold,
                "interval_s": plan.interval_s,
            },
            assets=[source_asset(video)] if video is not None else None,
        ),
    )
    check_frameset(record, out)
    (out / FRAMESET_FILE).write_text(record.model_dump_json(indent=2), encoding="utf-8")
    return record, out


__all__ = [
    "CANDIDATE_FPS",
    "DEFAULT_INTERVAL_S",
    "FRAMES_DIRNAME",
    "IMAGES_DIRNAME",
    "IMAGE_SUFFIXES",
    "INTERVAL_METHOD",
    "MASKS_DIRNAME",
    "THRESHOLD_BLUR",
    "THRESHOLD_HAMMING",
    "SelectionPlan",
    "build_frameset",
    "copy_extractor",
    "cut_ring_crops",
    "extract_frames_recorded",
    "extract_select_interval",
    "find_images",
    "prepare_frameset_dir",
    "resolve_selection",
    "select_frames_recorded",
    "write_masks",
]
