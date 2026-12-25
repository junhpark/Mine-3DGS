"""The window method with the real ffmpeg (visual_real; Phase 10 P10-33, PO Q48 (b)).

* V-T70: each window keeps its one unblurred frame. V-T71: a blurred stretch still keeps one
  frame per window (no blur floor, no empty window). V-T72: the candidates are exactly the
  images the same ``fps=10.0`` filter writes as files (a 30000/1001 clip, ``-ss``, ``-t``, a
  10-bit clip). V-T73: a timestamp hole gives repeated candidates, not empty windows. V-T74:
  per-candidate decode, blur and dHash time at 1080p and 4K, printed for the record. V-T75: a
  10-bit clip is sampled as 8-bit RGB at the decoder.

Marker ``visual_real``: these tests run in the CI visual-real job (``MINEGS_REQUIRE_VISUAL_REAL=1
pytest -m visual_real``) and locally with ``pytest -m visual_real``. ``tests/conftest.py``
deselects them unless the marker expression names ``visual_real`` positively. Nothing here is
ever skipped: without ffmpeg on PATH the decoder raises and the test fails.

They are in this file rather than in ``tests/test_visual_real.py`` because
``tests/test_visual_real_hooks.py`` counts that file's items. Clips are encoded into
``tmp_path`` at test time and never committed.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pytest
from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.ingest.video.build import (
    DEFAULT_INTERVAL_S,
    THRESHOLD_BLUR,
    build_frameset,
    find_images,
)
from minegs.ingest.video.dedup_blur import blur_score, dhash, select_by_interval
from minegs.ingest.video.frames import (
    CANDIDATE_FPS,
    extract_command,
    open_samples,
    sample_command,
)
from minegs.ingest.video.models import INTERVAL_METHOD, FrameSetRecord
from PIL import Image, ImageFilter

pytestmark = pytest.mark.visual_real


def _encode(directory: Path, *, n: int, rate: int, size: tuple[int, int], pix_fmt: str) -> Path:
    """An H.264 clip of ``n`` random block textures at ``rate`` frames per second."""
    directory.mkdir(parents=True)
    w, h = size
    rng = np.random.default_rng(7)
    for i in range(n):
        blocks = rng.integers(0, 256, (h // 8, w // 8, 3), dtype=np.uint8)
        Image.fromarray(np.kron(blocks, np.ones((8, 8, 1), np.uint8))).save(
            directory / f"r_{i + 1:04d}.png"
        )
    clip = directory / "clip.mp4"
    profile = ["-profile:v", "high10"] if pix_fmt.endswith("10le") else []
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-framerate",
            str(rate),
            "-i",
            str(directory / "r_%04d.png"),
            "-c:v",
            "libx264",
            *profile,
            "-pix_fmt",
            pix_fmt,
            str(clip),
        ],
        check=True,
    )
    return clip


def test_vt75_a_ten_bit_video_is_sampled_as_eight_bit_rgb(tmp_path):
    """A 10-bit clip (yuv420p10le, H.264 High 10): ffmpeg's PPM encoder alone gives 16-bit
    samples (maxval 65535), which the decoder refuses (exit 2) rather than reading a fixed byte
    count; with the sample command's ``-pix_fmt rgb24`` every candidate is an 8-bit RGB image,
    one per file the same ``fps=10.0`` filter writes, and a kept candidate written as PNG
    re-derives its recorded blur score and dHash exactly. Rules that must make this fail: no
    ``-pix_fmt rgb24``; no maxval check; another rate than the file extraction's."""
    clip = _encode(tmp_path / "ten_bit", n=36, rate=30, size=(96, 64), pix_fmt="yuv420p10le")

    without = [a for a in sample_command(clip) if a not in ("-pix_fmt", "rgb24")]
    assert len(without) == len(sample_command(clip)) - 2
    with (
        pytest.raises(ContractError, match="maxval is 65535, not 255"),
        open_samples(without) as samples,
    ):
        next(samples)

    with open_samples(sample_command(clip)) as samples:
        arrays = list(samples)
    assert arrays and all(a.dtype == np.uint8 and a.shape == (64, 96, 3) for a in arrays)

    files = tmp_path / "files"
    files.mkdir()
    subprocess.run(extract_command(clip, files, fps=CANDIDATE_FPS), check=True)
    assert len(arrays) == len(sorted(files.glob("*.png")))

    kept = tmp_path / "kept"
    kept.mkdir()

    def on_keep(window: int, _sample: int, array: np.ndarray) -> None:
        Image.fromarray(array).save(kept / f"v_{window + 1:06d}.png")

    sel = select_by_interval(arrays, rate=CANDIDATE_FPS, interval_s=0.5, on_keep=on_keep)
    rows = {d.window: d for d in sel.decisions if d.keep}
    assert sel.kept == sel.windows == len(rows) >= 2 and sel.empty_windows == []
    for window, row in rows.items():
        with Image.open(kept / f"v_{window + 1:06d}.png") as im:
            back = np.asarray(im.convert("RGB"))
        assert (blur_score(back), dhash(back)) == (row.blur, row.hash)
    print(
        "V-T75 numbers:",
        {"candidates": len(arrays), "windows": sel.windows, "kept": sel.kept},
    )


# ---------------------------------------------------------------- V-T70–V-T74: the window method
#
# Each clip is piped to the real ffmpeg as raw RGB frames of known content (block textures, some
# Gaussian-blurred) and encoded with libx264; ``build_frameset`` then runs Phase 3's window method
# on it with the real ffmpeg (no substitute). The expectations come from the clip's design and
# from the same ``fps`` filter's file extraction, never from a tolerance. There are no timing
# assertions (V-T74 prints its numbers).


def _blocks(seed: int, size: tuple[int, int], block: int = 8) -> np.ndarray:
    """A random block texture of ``size`` = (width, height): its own image per seed."""
    w, h = size
    rng = np.random.default_rng(seed)
    cells = rng.integers(0, 256, (-(-h // block), -(-w // block), 3), dtype=np.uint8)
    return np.kron(cells, np.ones((block, block, 1), np.uint8))[:h, :w]


def _blurred(array: np.ndarray, radius: float) -> np.ndarray:
    return np.asarray(Image.fromarray(array).filter(ImageFilter.GaussianBlur(radius)))


def _encode_raw(
    path: Path,
    frames: Iterable[np.ndarray],
    *,
    rate: str,
    size: tuple[int, int],
    vf: str | None = None,
    pix_fmt: str = "yuv420p",
    preset: str = "medium",
) -> Path:
    """Encode ``frames`` (RGB, ``size``) given at ``rate`` frames per second to ``path`` with
    libx264 (crf 12); ``vf`` is applied before the encoder, ``pix_fmt`` is the stream's."""
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = size
    argv = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "rawvideo"]
    argv += ["-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-framerate", rate, "-i", "-"]
    argv += ["-vf", vf] if vf else []
    argv += ["-c:v", "libx264", "-preset", preset, "-crf", "12"]
    argv += ["-profile:v", "high10"] if pix_fmt.endswith("10le") else []
    argv += ["-pix_fmt", pix_fmt, str(path)]
    proc = subprocess.Popen(argv, stdin=subprocess.PIPE)
    try:
        for frame in frames:
            assert frame.shape == (h, w, 3) and frame.dtype == np.uint8
            proc.stdin.write(np.ascontiguousarray(frame).tobytes())
    finally:
        proc.stdin.close()
        rc = proc.wait()
    assert rc == 0, f"ffmpeg could not encode {path.name} (exit {rc})"
    return path


def _file_count(clip: Path, out: Path, **trims: float) -> int:
    """How many images the same ``fps`` filter writes as files (``extract_command`` at
    ``CANDIDATE_FPS``, the threshold path's extraction) for this clip and trims."""
    out.mkdir(parents=True)
    subprocess.run(extract_command(clip, out, fps=CANDIDATE_FPS, **trims), check=True)
    return len(find_images(out))


def _rederives(rec: FrameSetRecord, root: Path) -> None:
    """Every kept frame, read back from ``images/``, gives its recorded blur score and dHash."""
    for d in rec.selection.decisions:
        if d.keep:
            with Image.open(root / "images" / d.name) as im:
                back = np.asarray(im.convert("RGB"))
            assert (blur_score(back), f"{dhash(back):016x}") == (d.blur, d.phash), d.name


def _check_real(rec: FrameSetRecord) -> None:
    ex, sel = rec.extraction, rec.selection
    assert (ex.method, ex.real_execution, ex.fps) == ("ffmpeg", True, CANDIDATE_FPS)
    assert (sel.method, sel.interval_s, sel.blur_threshold, sel.hamming_threshold) == (
        INTERVAL_METHOD,
        DEFAULT_INTERVAL_S,
        0.0,
        -1,
    )
    assert [d.sample for d in sel.decisions] == list(range(sel.considered))


#: V-T70: the sharp frame's place in each of six windows (five candidates each).
SHARP_AT = [1, 4, 2, 0, 3, 1]


def test_vt70_the_sharp_frame_of_each_window_is_kept(tmp_path):
    """A 10 per second clip of six 0.5 s windows: in each window one frame is the plain texture
    and the other four are the same kind of texture Gaussian-blurred (radius 2), at a place that
    differs between windows (``SHARP_AT``). The 10 per second sample has one candidate per frame,
    and each window keeps exactly its unblurred frame, written as ``v_%06d`` (window + 1). Rules
    that must make this fail: keeping the smallest blur score; keeping a window's first or last
    candidate; choosing over another span than the window."""
    size = (320, 240)
    frames = [
        _blocks(i, size) if i % 5 == SHARP_AT[i // 5] else _blurred(_blocks(i, size), 2)
        for i in range(5 * len(SHARP_AT))
    ]
    clip = _encode_raw(tmp_path / "sharp.mp4", frames, rate="10", size=size)
    rec, root = build_frameset(tmp_path / "fs", kind="video", video=clip)
    _check_real(rec)
    sel = rec.selection
    assert (sel.considered, sel.windows, sel.kept, sel.empty_windows) == (30, 6, 6, [])
    kept = [d.sample for d in sel.decisions if d.keep]
    assert kept == [5 * w + at for w, at in enumerate(SHARP_AT)]
    assert [d.name for d in sel.decisions if d.keep] == [f"v_{w + 1:06d}.png" for w in range(6)]
    _rederives(rec, root)
    print("V-T70 numbers:", {"kept_samples": kept, "windows": sel.windows})


def test_vt71_a_blurred_stretch_still_keeps_one_frame_per_window(tmp_path):
    """A 30 fps clip of 4 s whose middle 2 s (four windows) are all Gaussian-blurred (radius 3)
    far below the threshold method's blur floor: the window method has no floor, so every
    window keeps a frame, the blurred windows too (their kept blur scores are under
    ``THRESHOLD_BLUR``), no window is empty, and the longest gap between kept frames is at most
    (2·f·Δ − 1) / f = 0.9 s (two neighbouring windows of five candidates; derived from the
    windows, not a threshold). Rules that must make this fail: a blur floor (windows without a
    kept frame); empty windows recorded for a stretch that has candidates."""
    size = (320, 240)
    frames = (
        _blurred(_blocks(i, size), 3) if 30 <= i < 90 else _blocks(i, size) for i in range(120)
    )
    clip = _encode_raw(tmp_path / "stretch.mp4", frames, rate="30", size=size)
    rec, root = build_frameset(tmp_path / "fs", kind="video", video=clip)
    _check_real(rec)
    sel = rec.selection
    per_window = int(CANDIDATE_FPS * DEFAULT_INTERVAL_S)
    assert sel.empty_windows == [] and sel.kept == sel.windows == -(-sel.considered // per_window)
    assert sel.considered == _file_count(clip, tmp_path / "files")
    # Samples 11-28 lie inside the blurred 2 s (1.0 s to 3.0 s) with a sample to spare on each
    # side; windows 3 and 4 (samples 15-24) lie wholly inside it.
    stretch = [d for d in sel.decisions if 11 <= d.sample <= 28]
    assert len(stretch) == 18 and all(d.blur < THRESHOLD_BLUR for d in stretch)
    blurred = [d for d in sel.decisions if d.keep and d.window in (3, 4)]
    assert len(blurred) == 2 and all(d.blur < THRESHOLD_BLUR for d in blurred)
    assert sel.max_gap_s is not None
    assert sel.max_gap_s <= (2 * per_window - 1) / CANDIDATE_FPS
    _rederives(rec, root)
    print(
        "V-T71 numbers:",
        {
            "considered": sel.considered,
            "windows": sel.windows,
            "max_gap_s": sel.max_gap_s,
            "blurred_kept": [round(d.blur, 2) for d in blurred],
        },
    )


@pytest.mark.parametrize(
    ("rate", "pix_fmt", "trims"),
    [
        ("30000/1001", "yuv420p", {}),
        ("30000/1001", "yuv420p", {"start_s": 0.35}),
        ("30000/1001", "yuv420p", {"start_s": 0.35, "duration_s": 1.2}),
        ("30", "yuv420p10le", {}),
    ],
    ids=["ntsc", "ntsc_start", "ntsc_start_duration", "ten_bit"],
)
def test_vt72_candidates_are_the_fps_filter_s_samples(tmp_path, rate, pix_fmt, trims):
    """The candidates are exactly the images the same ``fps=10.0`` filter writes as files for
    the same clip and trims: a 30000/1001 clip (time base 1/30000), the same with a non-zero
    ``-ss`` and with ``-t``, and a 10-bit clip (yuv420p10le, H.264 High 10, read as 8-bit RGB
    through ``-pix_fmt rgb24``). The windows are ⌈candidates / 5⌉ with none empty, the trims are
    recorded, and every kept frame read back from ``images/`` re-derives its recorded blur score
    and dHash. Rules that must make this fail: a sample at another rate than the windows are
    counted in; every decoded frame as a candidate (no ``fps`` filter); trims not passed to the
    sample; no ``-pix_fmt rgb24`` (the 10-bit clip)."""
    size = (160, 128)
    clip = _encode_raw(
        tmp_path / "clip.mp4",
        (_blocks(i, size) for i in range(66)),
        rate=rate,
        size=size,
        pix_fmt=pix_fmt,
    )
    rec, root = build_frameset(tmp_path / "fs", kind="video", video=clip, **trims)
    _check_real(rec)
    sel, ex = rec.selection, rec.extraction
    assert (ex.start_s, ex.duration_s) == (trims.get("start_s"), trims.get("duration_s"))
    assert ex.argv == sample_command(clip, **trims)
    files = _file_count(clip, tmp_path / "files", **trims)
    per_window = int(CANDIDATE_FPS * DEFAULT_INTERVAL_S)
    assert sel.considered == files and sel.windows == -(-files // per_window)
    assert sel.empty_windows == [] and sel.kept == sel.windows
    _rederives(rec, root)
    print("V-T72 numbers:", {"rate": rate, "pix_fmt": pix_fmt, **trims, "considered": files})


def test_vt73_a_timestamp_hole_repeats_candidates_and_leaves_no_empty_window(tmp_path):
    """A clip with a timestamp hole: 30 frames at 30 fps, then 2 s with no frame, then 30
    frames (``setpts``; Matroska keeps variable timestamps, where MP4's default would fill the
    hole with copies). The ``fps`` filter fills the hole with copies of the frame before it, so
    the 10 per second sample has candidates there: more than the 20 the 60 frames span alone,
    exactly as many as the same filter writes as files, and no empty window. The candidates
    inside the hole (1.1 s to 2.8 s) are byte-identical: they carry equal blur scores and
    dHashes, and the windows wholly inside it keep byte-identical images. Nothing is dropped
    or refused (recorded only; PO Q20 (a)). Elsewhere neighbouring candidates differ. Rules
    that must make this fail: an empty window reported for the hole; a repeat removed."""
    size = (160, 128)
    frames = (_blocks(100 + i, size) for i in range(60))
    clip = _encode_raw(
        tmp_path / "hole.mkv", frames, rate="30", size=size, vf=r"setpts=PTS+gte(N\,30)*2/TB"
    )
    rec, root = build_frameset(tmp_path / "fs", kind="video", video=clip)
    _check_real(rec)
    sel = rec.selection
    per_window = int(CANDIDATE_FPS * DEFAULT_INTERVAL_S)
    assert sel.considered > 60 // 3 and sel.considered == _file_count(clip, tmp_path / "files")
    assert sel.empty_windows == [] and sel.kept == sel.windows == -(-sel.considered // per_window)

    rows = sel.decisions
    scores = [(d.blur, d.phash) for d in rows]
    same = [k for k in range(len(rows) - 1) if scores[k] == scores[k + 1]]
    inside = range(11, 28)  # sample k and k + 1 both lie in (1.0 s, 2.9 s): inside the hole
    assert set(inside) <= set(same) and set(same) <= set(range(9, 30))
    assert same == list(range(same[0], same[-1] + 1))  # one run: the hole
    held = [d for d in rows if d.keep and 15 <= d.sample < 25]  # windows 3 and 4
    assert [d.window for d in held] == [3, 4]
    assert len({sha256_file(root / "images" / d.name) for d in held}) == 1
    _rederives(rec, root)
    print(
        "V-T73 numbers:",
        {"considered": sel.considered, "windows": sel.windows, "repeats": [same[0], same[-1]]},
    )


@pytest.mark.parametrize(("label", "size"), [("1080p", (1920, 1080)), ("4K", (3840, 2160))])
def test_vt74_per_candidate_time_at_1080p_and_4k_is_printed(tmp_path, label, size):
    """For the record (docs/PHASE10_CONTRACT.md §13.6 P10-33 tests, "1080p·4K 프레임당 시간"):
    a 1 s 30 fps clip at 1080p and at 4K, and per candidate of the 10 per second sample the
    time to decode it through the pipe, to score its blur and its dHash, and of the whole
    window-method build. Printed as one JSON line; nothing about the times is asserted. The run
    completes: the build keeps one frame per window of the decoded candidates."""
    w, h = size
    clip = _encode_raw(
        tmp_path / f"{label}.mp4",
        (_blocks(i, size, block=16) for i in range(30)),
        rate="30",
        size=size,
        preset="ultrafast",
    )
    argv = sample_command(clip)
    t0 = time.perf_counter()
    with open_samples(argv) as samples:
        decoded = sum(1 for _ in samples)
    decode_s = time.perf_counter() - t0
    blur_s = dhash_s = 0.0
    with open_samples(argv) as samples:
        for array in samples:
            assert array.shape == (h, w, 3)
            t1 = time.perf_counter()
            blur_score(array)
            t2 = time.perf_counter()
            dhash(array)
            blur_s += t2 - t1
            dhash_s += time.perf_counter() - t2
    t3 = time.perf_counter()
    rec, _ = build_frameset(tmp_path / "fs", kind="video", video=clip)
    build_s = time.perf_counter() - t3
    _check_real(rec)
    sel = rec.selection
    per_window = int(CANDIDATE_FPS * DEFAULT_INTERVAL_S)
    assert decoded >= 1 and sel.considered == decoded
    assert sel.empty_windows == [] and sel.kept == sel.windows == -(-decoded // per_window)
    ms = 1000.0 / decoded
    print(
        "V-T74 numbers:",
        json.dumps(
            {
                "size": label,
                "candidates": decoded,
                "decode_ms": round(decode_s * ms, 1),
                "blur_ms": round(blur_s * ms, 1),
                "dhash_ms": round(dhash_s * ms, 1),
                "build_ms": round(build_s * ms, 1),
                "cpus": os.cpu_count(),
            }
        ),
    )
