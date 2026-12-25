"""Blur scoring (variance of Laplacian) and near-duplicate removal (dHash Hamming distance).
Pure numpy so it runs in CI; fast enough for a few thousand frames."""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image

from minegs.core.errors import ContractError


def gray(img: np.ndarray) -> np.ndarray:
    img = np.asarray(img)
    if img.ndim == 3:
        return (0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]).astype(np.float64)
    return img.astype(np.float64)


def blur_score(img: np.ndarray) -> float:
    """Variance of the Laplacian; lower = blurrier. Threshold ~60-100 for 1080p tunnel video."""
    g = gray(img)
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())


def dhash(img: np.ndarray, size: int = 8) -> int:
    g = np.asarray(
        Image.fromarray(gray(img).astype(np.uint8)).resize((size + 1, size), Image.BILINEAR),
        dtype=np.int16,
    )
    bits = (g[:, 1:] > g[:, :-1]).ravel()
    return int("".join("1" if b else "0" for b in bits), 2)


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


@dataclass
class FrameDecision:
    path: str
    blur: float
    hash: int
    keep: bool
    reason: str = ""


def select_frames(
    paths: list[Path],
    blur_threshold: float = 60.0,
    dedup_hamming: int = 6,
    max_frames: int | None = None,
) -> list[FrameDecision]:
    out: list[FrameDecision] = []
    last_kept: int | None = None
    kept = 0
    for p in paths:
        with Image.open(p) as im:
            arr = np.asarray(im.convert("RGB"))
        b = blur_score(arr)
        h = dhash(arr)
        keep, reason = True, ""
        if b < blur_threshold:
            keep, reason = False, f"blur {b:.1f} < {blur_threshold}"
        elif last_kept is not None and hamming(h, last_kept) <= dedup_hamming:
            keep, reason = False, "duplicate of previous kept frame"
        elif max_frames is not None and kept >= max_frames:
            keep, reason = False, "max_frames reached"
        if keep:
            last_kept = h
            kept += 1
        out.append(FrameDecision(str(p), b, h, keep, reason))
    return out


# ---------------------------------------------------------------- the window method (P10-33)
#
# Phase 10 P10-33 under the PO's Q48 (b) of 2026-12-22: candidate k of a fixed-rate sample
# (rate f, 0-based in decoder order) has the nominal time k / f, and window i is the half-open
# span [i·Δ, (i+1)·Δ), so candidate k lies in window floor(k / (f·Δ)). Each window keeps the
# candidate with the largest ``blur_score``, the earlier one on a tie. There is no blur floor
# and no dHash removal (Q20 (a)); the dHash is computed for every candidate and recorded only
# (Q21 (a)). A window no candidate falls in is recorded, not filled and not refused (⑦).
#
# The arithmetic is exact: f and Δ are read as the decimal numbers they print as
# (``Fraction(str(x))``), never as binary floats, which put candidate 3 of a 10 per second sample
# into window 2 at Δ = 0.1 s (floor(3 / 10 / 0.1) == 2). ``check_frameset`` re-derives a
# record with these same functions.

#: The reason a window's choice carries when ``max_frames`` windows have already kept a frame:
#: the same text as ``select_frames``. ``check_frameset`` reads it.
MAX_FRAMES_REACHED = "max_frames reached"


def exact_positive(name: str, value: float) -> Fraction:
    """``value`` as an exact rational, read from its decimal form. Refuses (``ContractError``) a
    bool, a non-number, a non-finite number and one that is not above 0."""
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ContractError(f"{name} must be a finite number above 0, got {value!r}")
    return Fraction(str(value))


def samples_per_window(rate: float, interval_s: float) -> Fraction:
    """f·Δ, exactly: how many candidates of a ``rate`` per second sample a window of
    ``interval_s`` seconds spans (any positive rational; below 1, some windows hold none)."""
    return exact_positive("the candidate rate", rate) * exact_positive("interval_s", interval_s)


def window_of(sample: int, per_window: Fraction) -> int:
    """floor(sample / per_window), in integers: the window of 0-based candidate ``sample``."""
    return (sample * per_window.denominator) // per_window.numerator


def empty_window_runs(windows: Iterable[int]) -> list[tuple[int, int]]:
    """The windows no candidate falls in, as inclusive runs ``(first, last)``, from the
    candidates' window numbers in candidate order (non-decreasing).

    It works from the gaps between consecutive candidates' windows, so its cost and its size
    are bounded by the number of candidates however short the window is: a run stands for every
    number in it. Windows past the last candidate's do not exist (the last window counts even
    when it is short, and nothing comes after it)."""
    runs: list[tuple[int, int]] = []
    previous = -1
    for w in windows:
        if w < previous:
            raise ValueError(f"window numbers must not decrease ({previous} then {w})")
        if w > previous + 1:
            runs.append((previous + 1, w - 1))
        previous = w
    return runs


def max_gap_s(kept_samples: Sequence[int], rate: float) -> float | None:
    """The longest nominal time between two consecutive kept candidates, in seconds, or None
    when fewer than two are kept (there is no gap then, which is not a gap of 0)."""
    if len(kept_samples) < 2:
        return None
    gap = max(b - a for a, b in itertools.pairwise(kept_samples))
    return float(Fraction(gap) / exact_positive("the candidate rate", rate))


def other_candidate_reason(choice: int, window: int, tie: bool) -> str:
    """Why a candidate that is not its window's choice is not kept."""
    if tie:
        return f"sample {choice} of window {window} has the same blur_score and comes first"
    return f"sample {choice} of window {window} has a larger blur_score"


@dataclass
class WindowDecision:
    """One candidate of the window method: its 0-based sample index, its window, its scores
    and whether it is the frame its window keeps."""

    sample: int
    window: int
    blur: float
    hash: int
    keep: bool = False
    reason: str = ""


@dataclass
class IntervalSelection:
    """What ``select_by_interval`` decided: every candidate's row, and the window counts."""

    decisions: list[WindowDecision] = field(default_factory=list)
    #: The number of windows from window 0 to the last candidate's, empty ones included.
    windows: int = 0
    #: Inclusive runs ``(first, last)`` of the windows with no candidate.
    empty_windows: list[tuple[int, int]] = field(default_factory=list)
    #: ``max_gap_s`` over the kept candidates (None with fewer than two).
    max_gap_s: float | None = None

    @property
    def kept(self) -> int:
        return sum(1 for d in self.decisions if d.keep)


def select_by_interval(
    arrays: Iterable[np.ndarray],
    *,
    rate: float,
    interval_s: float,
    max_frames: int | None = None,
    on_keep: Callable[[int, int, np.ndarray], None] | None = None,
) -> IntervalSelection:
    """Keep one candidate per ``interval_s`` window of a ``rate`` per second sample: the one with
    the largest ``blur_score``, the earlier one on a tie.

    ``arrays`` is read once, in order, as RGB images; at most the current window's choice and
    the incoming candidate are held. When a window closes and its choice is kept,
    ``on_keep(window, sample, array)`` is called, before the next window's rows are decided.
    ``max_frames`` keeps its meaning (the first N frames): once N windows have kept a frame,
    each later window's choice is not kept and carries ``MAX_FRAMES_REACHED``.

    Refuses (``ContractError``) a non-finite or non-positive ``rate`` or ``interval_s``, a
    negative ``max_frames`` and a candidate whose ``blur_score`` is not finite (an image too
    small to score). An empty ``arrays`` gives an empty selection; the caller refuses it."""
    per_window = samples_per_window(rate, interval_s)
    if max_frames is not None and (
        isinstance(max_frames, bool) or not isinstance(max_frames, int) or max_frames < 0
    ):
        raise ContractError(f"max_frames must be a whole number of 0 or more, got {max_frames!r}")

    rows: list[WindowDecision] = []
    kept_samples: list[int] = []
    start = 0  # index of the current window's first row
    choice: tuple[float, int, np.ndarray] | None = None

    def close() -> None:
        nonlocal choice
        if choice is None:
            return
        blur, k, array = choice
        window = rows[k].window
        if max_frames is not None and len(kept_samples) >= max_frames:
            rows[k].reason = MAX_FRAMES_REACHED
        else:
            rows[k].keep = True
            rows[k].reason = ""
            kept_samples.append(k)
            if on_keep is not None:
                on_keep(window, k, array)
        for row in rows[start:]:
            if row.sample != k:
                row.reason = other_candidate_reason(k, window, tie=row.blur == blur)
        choice = None

    for k, array in enumerate(arrays):
        w = window_of(k, per_window)
        if rows and w != rows[-1].window:
            close()
            start = k
        shape = np.shape(array)
        b = blur_score(array) if len(shape) >= 2 and min(shape[:2]) >= 3 else math.nan
        if not math.isfinite(b):
            raise ContractError(
                f"sample {k}: an image of shape {shape} is too small to score (the Laplacian "
                "needs 3x3 pixels), so no window choice can be made from it"
            )
        rows.append(WindowDecision(sample=k, window=w, blur=b, hash=dhash(array)))
        if choice is None or b > choice[0]:
            choice = (b, k, array)
    close()

    return IntervalSelection(
        decisions=rows,
        windows=rows[-1].window + 1 if rows else 0,
        empty_windows=empty_window_runs(d.window for d in rows),
        max_gap_s=max_gap_s(kept_samples, rate),
    )
