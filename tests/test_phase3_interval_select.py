"""Phase 3 window selection of a ``--kind video`` file (Phase 10 P10-33 under the PO's Q48 (b)).

A ``--kind video`` file keeps one frame per 0.5 s window: of the candidates a fixed 10 per second
sample puts in the window, the one with the largest ``blur_score``, the earlier on a tie. There
is no blur floor and no dHash removal. Windows are half-open in exact rational time, a window
with no candidate is recorded and not filled, and ``max_frames`` keeps the first windows'
choices. FrameSetRecord 1.1 carries the method and every candidate's row, a 1.0 record migrates
as the threshold method, and ``check_frameset`` re-derives the choice from the record.

The sample decoder is exercised against a stand-in ``ffmpeg`` on an isolated PATH that writes
bytes the test chose to its standard output, so nothing here depends on the host's ffmpeg. The
same stand-in drives ``build_frameset`` and the Phase 3 CLI through the window method (T43, T49),
beside the resolver's refusals before anything is written (T45), the threshold method of every
other input (T46) and e2e (T50). Each test names, in its docstring, the rule whose removal must
make it fail.
"""

from __future__ import annotations

import base64
import fcntl
import json
import math
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError, MissingDependencyError
from minegs.core.provenance import sha256_file, stamp
from minegs.dataset.from_sfm import SfmDatasetConfig
from minegs.e2e.models import Phase3Inputs
from minegs.ingest.video import build as build_mod
from minegs.ingest.video.build import (
    DEFAULT_INTERVAL_S,
    THRESHOLD_BLUR,
    THRESHOLD_HAMMING,
    SelectionPlan,
    build_frameset,
    copy_extractor,
    extract_select_interval,
    find_images,
    resolve_selection,
)
from minegs.ingest.video.dedup_blur import (
    MAX_FRAMES_REACHED,
    IntervalSelection,
    blur_score,
    dhash,
    empty_window_runs,
    max_gap_s,
    samples_per_window,
    select_by_interval,
    window_of,
)
from minegs.ingest.video.frames import (
    CANDIDATE_FPS,
    FFMPEG_MISSING,
    extract_command,
    extract_frames,
    iter_samples,
    open_samples,
    sample_command,
)
from minegs.ingest.video.models import (
    FRAMESET_FILE,
    INTERVAL_METHOD,
    ExtractionRecord,
    FrameDecision,
    FrameSetRecord,
    ImageEntry,
    SelectionRecord,
    check_frameset,
    images_digest,
    load_frameset,
)
from PIL import Image
from typer.testing import CliRunner

from visual_fakes import (
    FFMPEG_HELP_BANNER,
    STAND_IN_CONVENTION,
    STAND_IN_RING,
    install_fake_tool,
    isolated_path,
    textured_frames,
)

SHAPE = (24, 32)  # height, width of the test candidates


def texture(amplitude: float, seed: int = 0) -> np.ndarray:
    """A fixed random texture around grey 128, scaled by ``amplitude``: its ``blur_score`` grows
    with the amplitude, so a smaller one stands for a blurrier candidate."""
    rng = np.random.default_rng(seed)
    base = rng.integers(0, 256, (*SHAPE, 3)).astype(np.float64) - 128.0
    return np.clip(128.0 + amplitude * base, 0, 255).astype(np.uint8)


def kept_samples(sel: IntervalSelection) -> list[int]:
    return [d.sample for d in sel.decisions if d.keep]


# ---------------------------------------------------------------- T39–T42, T44: the selector


def test_t39_each_window_keeps_the_candidate_with_the_largest_blur_score():
    """Three 0.5 s windows of a 10 per second sample (5, 5 and 2 candidates). The sharp
    candidate of each window sits at a known place; window 1 also holds an exact tie, which goes
    to the earlier sample. Rules that must make this fail: the smallest score instead of the
    largest; the later sample on a tie."""
    amps = [0.3, 0.5, 1.0, 0.4, 0.2]  # window 0: sample 2
    amps += [0.4, 0.9, 0.9, 0.3, 0.5]  # window 1: samples 6 and 7 tie, sample 6 is kept
    amps += [0.6, 0.2]  # window 2 (short): sample 10
    arrays = [texture(a) for a in amps]
    scores = [blur_score(a) for a in arrays]
    assert scores[6] == scores[7] and scores[2] > max(scores[:2] + scores[3:5])  # the fixture

    events: list[tuple[str, int]] = []
    written: list[tuple[int, int]] = []

    def read():
        for k, array in enumerate(arrays):
            events.append(("read", k))
            yield array

    def on_keep(window: int, sample: int, array: np.ndarray) -> None:
        events.append(("keep", sample))
        written.append((window, sample))
        assert np.array_equal(array, arrays[sample])

    sel = select_by_interval(read(), rate=10.0, interval_s=0.5, on_keep=on_keep)
    assert kept_samples(sel) == [2, 6, 10]
    assert written == [(0, 2), (1, 6), (2, 10)]
    assert [d.window for d in sel.decisions] == [0] * 5 + [1] * 5 + [2] * 2
    assert [d.blur for d in sel.decisions] == scores
    assert [d.hash for d in sel.decisions] == [dhash(a) for a in arrays]
    assert sel.decisions[7].reason == "sample 6 of window 1 has the same blur_score and comes first"
    assert sel.decisions[0].reason == "sample 2 of window 0 has a larger blur_score"
    assert all(d.reason == "" for d in sel.decisions if d.keep)
    # Streaming: a window's choice is written when the next window's first candidate arrives,
    # before any later candidate is read.
    assert events.index(("keep", 2)) == events.index(("read", 5)) + 1
    assert events.index(("keep", 6)) == events.index(("read", 10)) + 1
    assert events[-1] == ("keep", 10)
    assert (sel.windows, sel.empty_windows, sel.kept) == (3, [], 3)


@pytest.mark.parametrize(
    ("interval_s", "windows"),
    [
        (0.5, [0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 2, 2]),
        (0.25, [0, 0, 0, 1, 1, 2, 2, 2, 3, 3, 4, 4]),  # 2.5 candidates a window: 3, 2, 3, 2, …
        (0.1, list(range(12))),
        (0.2, [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5]),
        (0.3, [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3]),
    ],
)
def test_t40_windows_are_half_open_in_exact_rational_time(interval_s, windows):
    """Candidate k of a 10 per second sample has the nominal time k / 10 and lies in window
    floor(k / (10·Δ)), computed in exact rationals: at Δ 0.5 candidate 4 is in window 0 and
    candidate 5 (t = 0.5 s, the boundary) in window 1, and the last window counts though it is
    short. Rules that must make this fail: binary-float arithmetic (it puts candidate 3 into
    window 2 at Δ 0.1, and candidate 6 into window 2 at Δ 0.2); a window closed on the right."""
    per_window = samples_per_window(10.0, interval_s)
    assert [window_of(k, per_window) for k in range(12)] == windows
    arrays = [texture(0.5, seed=k) for k in range(12)]
    sel = select_by_interval(arrays, rate=10.0, interval_s=interval_s)
    assert [d.window for d in sel.decisions] == windows
    assert sel.windows == windows[-1] + 1
    assert sel.kept == len(set(windows))
    assert sel.empty_windows == []


def test_t40_binary_floats_misplace_the_windows_this_selector_places_exactly():
    """The trap T40 guards (P3 of the plan): float division gives the wrong window."""
    assert math.floor(3 / 10 / 0.1) == 2 and window_of(3, samples_per_window(10.0, 0.1)) == 3
    assert math.floor(6 / 10 / 0.2) == 2 and window_of(6, samples_per_window(10.0, 0.2)) == 3
    # 30000/1001 per second is not a terminating decimal; its printed value is what is exact.
    per_window = samples_per_window(30000 / 1001, 0.5)
    assert per_window == Fraction(str(30000 / 1001)) / 2
    assert [window_of(k, per_window) for k in (14, 15)] == [0, 1]  # 14.985… candidates a window


def test_t41_a_window_without_a_candidate_is_recorded_not_filled_or_refused():
    """With Δ shorter than the sample spacing, some windows have no candidate. They are not
    filled, the request is not refused, every candidate is its window's choice, and the empty
    windows are recorded as inclusive runs computed from the gaps between candidates, so the
    record stays as small as the candidate count however short Δ is. Rules that must make this
    fail: filling an empty window; refusing it; listing every empty window one by one."""
    arrays = [texture(0.5, seed=k) for k in range(5)]
    sel = select_by_interval(arrays, rate=10.0, interval_s=0.05)  # half a candidate a window
    assert [d.window for d in sel.decisions] == [0, 2, 4, 6, 8]
    assert all(d.keep for d in sel.decisions)
    assert sel.windows == 9
    assert sel.empty_windows == [(1, 1), (3, 3), (5, 5), (7, 7)]
    assert sel.max_gap_s == 0.1

    tiny = select_by_interval(arrays[:3], rate=10.0, interval_s=1e-6)
    assert [d.window for d in tiny.decisions] == [0, 100_000, 200_000]
    assert tiny.windows == 200_001
    assert tiny.empty_windows == [(1, 99_999), (100_001, 199_999)]
    assert empty_window_runs([0, 0, 1, 3, 3, 7]) == [(2, 2), (4, 6)]
    assert empty_window_runs([]) == []


#: The checkout under test: a child process started here imports its ``minegs``.
ROOT = Path(__file__).resolve().parents[1]

_FAR_APART = """\
import minegs
import numpy as np
from minegs.ingest.video.dedup_blur import empty_window_runs, select_by_interval

assert empty_window_runs([0, 10**15]) == [(1, 10**15 - 1)]
arrays = [np.full((8, 8, 3), 40 * k, np.uint8) for k in range(3)]
sel = select_by_interval(arrays, rate=10.0, interval_s=1e-12)
assert [d.window for d in sel.decisions] == [0, 10**11, 2 * 10**11]
assert sel.windows == 2 * 10**11 + 1
assert sel.empty_windows == [(1, 10**11 - 1), (10**11 + 1, 2 * 10**11 - 1)]
print(minegs.__file__)
"""


def test_t41_the_empty_windows_cost_follows_the_candidates_not_the_windows():
    """``empty_window_runs`` and ``select_by_interval`` work from the gaps between candidates
    (COORD D-d): 10^15 windows between two candidates, or 2·10^11 windows of 1e-12 s over three
    candidates, take as long as two or three windows. It runs in a child process with a
    timeout, so that a loop over every window number fails the test rather than hanging it.
    Rule that must make this fail: counting the empty windows one window at a time."""
    res = subprocess.run(
        [sys.executable, "-c", _FAR_APART],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    assert Path(res.stdout.strip()).resolve().is_relative_to(ROOT / "minegs")


def test_t42_no_blur_floor_and_no_duplicate_removal_in_the_window_method():
    """A window whose candidates all score below the old floor 60 still keeps one, and two
    windows holding byte-identical candidates (a frozen stretch, or a timestamp hole the fps
    filter fills with repeats) both keep theirs. Rules that must make this fail: a blur floor
    of 60; a dHash removal at Hamming distance 6."""
    flat = texture(0.02)
    assert blur_score(flat) < 60.0
    same = texture(0.7, seed=3)
    arrays = [flat] * 5 + [same] * 5 + [same] * 5
    sel = select_by_interval(arrays, rate=10.0, interval_s=0.5)
    assert kept_samples(sel) == [0, 5, 10]
    assert sel.decisions[0].blur < 60.0
    assert sel.decisions[5].hash == sel.decisions[10].hash
    assert sel.decisions[5].blur == sel.decisions[10].blur


def test_t44_max_frames_keeps_the_first_windows_choices():
    """``max_frames`` keeps its meaning: once N windows have kept a frame, each later window's
    choice is not kept and says ``max_frames reached``; ``on_keep`` writes only the N frames, and
    ``max_gap_s`` reads only them. Rule that must make this fail: ignoring ``max_frames``."""
    arrays = [texture(0.3 + 0.1 * (k % 5), seed=k // 5) for k in range(20)]  # sample 4 of each
    written: list[int] = []
    sel = select_by_interval(
        arrays,
        rate=10.0,
        interval_s=0.5,
        max_frames=2,
        on_keep=lambda _w, k, _a: written.append(k),
    )
    assert written == kept_samples(sel) == [4, 9]
    assert [d.reason for d in sel.decisions if d.sample in (14, 19)] == [MAX_FRAMES_REACHED] * 2
    assert not any(d.keep for d in sel.decisions[10:])
    assert (sel.windows, sel.kept, sel.max_gap_s) == (4, 2, 0.5)

    none = select_by_interval(arrays, rate=10.0, interval_s=0.5, max_frames=0)
    assert none.kept == 0 and none.max_gap_s is None
    assert max_gap_s([4], 10.0) is None and max_gap_s([], 10.0) is None


@pytest.mark.parametrize(
    "bad",
    [
        {"rate": 0.0},
        {"rate": -10.0},
        {"rate": math.nan},
        {"rate": math.inf},
        {"rate": True},
        {"interval_s": 0.0},
        {"interval_s": -0.5},
        {"interval_s": math.nan},
        {"interval_s": math.inf},
        {"interval_s": "0.5"},
        {"max_frames": -1},
        {"max_frames": True},
    ],
)
def test_t40_a_rate_or_window_that_is_not_a_finite_positive_number_is_refused(bad):
    """The selector fails closed on its own inputs (the Phase 3 resolver refuses them first, with
    the user-facing message)."""
    kw = {"rate": 10.0, "interval_s": 0.5, "max_frames": None, **bad}
    with pytest.raises(ContractError):
        select_by_interval([texture(0.5)], **kw)


def test_t39_a_candidate_too_small_to_score_is_refused():
    """A blur score that is not finite (an image under 3×3 pixels) cannot be compared; it is
    refused rather than kept or dropped by an undefined comparison."""
    for shape in ((2, 2, 3), (2, 40, 3), (40, 2, 3)):
        with pytest.raises(ContractError, match="too small to score"):
            select_by_interval([np.zeros(shape, np.uint8)], rate=10.0, interval_s=0.5)


# ---------------------------------------------------------------- T49: the sample decoder

_STAND_IN = """\
import base64
import fcntl
import sys
import time
from pathlib import Path

HERE = Path({here!r})
PAYLOAD = base64.b64decode({payload!r})
EXIT = {exit_code!r}
BLOCK = {block!r}

with open(HERE / "calls.txt", "a", encoding="utf-8") as f:
    f.write(repr(sys.argv[1:]) + "\\n")
alive = open(HERE / "alive", "ab")
fcntl.flock(alive.fileno(), fcntl.LOCK_EX)
sys.stdout.buffer.write(PAYLOAD)
sys.stdout.buffer.flush()
if BLOCK:
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        time.sleep(0.02)
    (HERE / "ended").write_text("ran to its end, nobody killed it", encoding="utf-8")
sys.exit(EXIT)
"""


def ppm(array: np.ndarray, *, maxval: int = 255) -> bytes:
    h, w, _ = array.shape
    return b"P6\n%d %d\n%d\n" % (w, h, maxval) + array.tobytes()


class StandIn:
    """``ffmpeg`` on an isolated PATH: it takes a lock on ``alive`` (held while it runs), writes
    ``payload`` to its standard output, and exits with ``exit_code``. With ``block`` it first
    keeps running for 20 s and then leaves the file ``ended``, which a killed stand-in never
    writes."""

    def __init__(self, root: Path, monkeypatch) -> None:
        self.here = root / "stand_in"
        self.here.mkdir(parents=True)
        self.bin = isolated_path(monkeypatch, root / "bin")

    def install(self, payload: bytes, *, exit_code: int = 0, block: bool = False) -> None:
        script = _STAND_IN.format(
            here=str(self.here),
            payload=base64.b64encode(payload).decode("ascii"),
            exit_code=exit_code,
            block=block,
        )
        install_fake_tool(self.bin, "ffmpeg", script)

    def alive(self) -> bool:
        with open(self.here / "alive", "ab") as fh:
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            return False

    def killed(self) -> bool:
        return not self.alive() and not (self.here / "ended").exists()

    def calls(self) -> list[str]:
        return (self.here / "calls.txt").read_text(encoding="utf-8").splitlines()


@pytest.fixture
def stand_in(tmp_path, monkeypatch) -> StandIn:
    return StandIn(tmp_path, monkeypatch)


def test_t49_the_sample_command_is_the_fps_filter_at_ten_per_second_to_an_rgb24_ppm_pipe():
    """The window method's argv: the threshold path's ``-ss``/``-t``/``-vf`` at 10 per second,
    to 8-bit RGB PPM on standard output. Rules that must make this fail: another rate; no
    ``-pix_fmt rgb24`` (a 10-bit video would then arrive as 16-bit samples)."""
    assert CANDIDATE_FPS == 10.0
    assert sample_command("v.mp4") == [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        "v.mp4",
        "-vf",
        "fps=10.0",
        "-pix_fmt",
        "rgb24",
        "-f",
        "image2pipe",
        "-c:v",
        "ppm",
        "pipe:1",
    ]
    kw = {"scale_width": 640, "start_s": 1.5, "duration_s": 3.0}
    argv = sample_command("v.mp4", **kw)
    files = extract_command("v.mp4", "out", fps=CANDIDATE_FPS, **kw)
    # The same input options and filter as the file extraction, which stays as it was.
    assert files[:5] == ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    assert (
        argv[4:12]
        == files[5:13]
        == [
            "-ss",
            "1.5",
            "-i",
            "v.mp4",
            "-t",
            "3.0",
            "-vf",
            "fps=10.0,scale=640:-2",
        ]
    )
    assert argv[12:] == ["-pix_fmt", "rgb24", "-f", "image2pipe", "-c:v", "ppm", "pipe:1"]
    assert extract_command("v.mp4", "out")[-5:-3] == ["-vf", "fps=2.0"]


def test_t49_no_ffmpeg_on_path_is_the_extract_frames_refusal(tmp_path, monkeypatch):
    """No ffmpeg: ``MissingDependencyError`` (exit 4) with exactly the threshold path's text,
    raised before anything is started (not ``FileNotFoundError`` from starting it). Rule that
    must make this fail: other arguments for the error, or no PATH check."""
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    with pytest.raises(MissingDependencyError) as window_path:
        next(iter_samples(sample_command(tmp_path / "v.mp4")))
    with pytest.raises(MissingDependencyError) as threshold_path:
        extract_frames(tmp_path / "v.mp4", tmp_path / "frames")
    assert (
        str(window_path.value)
        == str(threshold_path.value)
        == (
            "'ffmpeg' is required for frame extraction (system package, not pip). "
            "Install with: pip install 'minegs[video]'"
        )
    )
    assert FFMPEG_MISSING == ("ffmpeg", "video", "frame extraction (system package, not pip)")


def test_t49_the_stand_in_s_samples_arrive_as_rgb_arrays(stand_in, tmp_path):
    """Every PPM image on the pipe is one RGB ``uint8`` array, in order, and nothing else is
    yielded; the decoder ran exactly the argv it was given."""
    arrays = [texture(0.2 + 0.2 * k, seed=k) for k in range(4)]
    stand_in.install(b"".join(ppm(a) for a in arrays))
    argv = sample_command(tmp_path / "v.mp4")
    with open_samples(argv) as samples:
        got = list(samples)
    assert len(got) == 4
    assert all(g.dtype == np.uint8 and g.shape == (*SHAPE, 3) for g in got)
    assert all(np.array_equal(g, a) for g, a in zip(got, arrays, strict=True))
    assert stand_in.calls() == [repr(argv[1:])]
    assert not stand_in.alive()


def test_t49_the_decoder_starts_ffmpeg_with_its_standard_input_closed(
    stand_in, tmp_path, monkeypatch
):
    """ffmpeg reads its standard input as commands, and a ``q`` typed on the operator's
    terminal ends the sample early with exit 0, so the frame set would be silently short
    (Phase 10 §12.2, V1 후속 1 3). The decoder starts ffmpeg once, with standard input from
    ``subprocess.DEVNULL``, and still reads every sample. Rule that must make this fail:
    starting ffmpeg without ``stdin=subprocess.DEVNULL`` (it then inherits the terminal)."""
    import minegs.ingest.video.frames as frames_mod

    started: list[dict] = []
    real_popen = subprocess.Popen

    def recording_popen(*args, **kwargs):
        started.append(kwargs)
        return real_popen(*args, **kwargs)

    monkeypatch.setattr(frames_mod.subprocess, "Popen", recording_popen)
    arrays = [texture(0.2 + 0.2 * k, seed=k) for k in range(3)]
    stand_in.install(b"".join(ppm(a) for a in arrays))
    with open_samples(sample_command(tmp_path / "v.mp4")) as samples:
        got = list(samples)
    assert len(started) == 1
    assert started[0].get("stdin") is subprocess.DEVNULL
    assert started[0].get("stdout") is subprocess.PIPE
    assert all(np.array_equal(g, a) for g, a in zip(got, arrays, strict=True))
    assert not stand_in.alive()


@pytest.mark.parametrize("inside_an_image", [False, True])
def test_t49_ffmpeg_exiting_non_zero_is_called_process_error(stand_in, tmp_path, inside_an_image):
    """ffmpeg's failure, at the end of the stream or part-way through an image, is
    ``subprocess.CalledProcessError`` with its exit code (what ``subprocess.run(check=True)``
    raises on the threshold path, and what ``visual run`` maps to exit 2), never a parse error.
    Rule that must make this fail: ignoring the exit code, or reading the short image first."""
    arrays = [texture(0.5, seed=k) for k in range(2)]
    payload = b"".join(ppm(a) for a in arrays)
    if inside_an_image:
        payload += ppm(arrays[0])[:40]
    stand_in.install(payload, exit_code=3)
    got = []
    with (
        pytest.raises(subprocess.CalledProcessError) as e,
        open_samples(sample_command(tmp_path / "v.mp4")) as samples,
    ):
        got.extend(samples)
    assert e.value.returncode == 3
    assert len(got) == 2
    assert not stand_in.alive()


_IMAGE = texture(0.5)


@pytest.mark.parametrize(
    ("payload", "words"),
    [
        (ppm(_IMAGE, maxval=65535), "maxval is 65535, not 255"),
        (ppm(_IMAGE, maxval=254), "maxval is 254, not 255"),
        (ppm(_IMAGE, maxval=1), "maxval is 1, not 255"),
        (ppm(_IMAGE).replace(b"P6", b"P5", 1), "not b'P6'"),
        (b"P6\n# made by hand\n" + ppm(_IMAGE)[3:], "a comment"),
        (b"P6\n32x 24\n255\n" + _IMAGE.tobytes(), "width is b'32x'"),
        (b"P6\n0 24\n255\n", "size is 0x24"),
        (b"P6\n" + b"9" * 40, "longer than 16 bytes"),
        (ppm(_IMAGE)[:-1], "ends inside sample 1"),
        (b"P6\n32 2", "ends inside sample 1"),
        (ppm(_IMAGE) + b"P6\n32", "ends inside sample 2"),
        (b"P6\n9999999999999999 9999999999999999\n255\n" + bytes(100), "ends inside sample 1"),
        (b"P6\n200000 200000\n255\n" + bytes(100), "ends inside sample 1"),
    ],
    ids=[
        "16-bit",
        "8-bit-low",
        "1-bit",
        "magic",
        "comment",
        "width",
        "size",
        "long-field",
        "short-raster",
        "short-header",
        "second-short",
        "huge-header",
        "large-header",
    ],
)
def test_t49_a_malformed_stream_is_refused_with_exit_2(stand_in, tmp_path, payload, words):
    """A stream that is not 8-bit RGB PPM, or ends inside an image while ffmpeg exits 0, is a
    ``ContractError`` (exit 2), not a ``ValueError`` and not a partial image. The 16-bit case is
    what a 10-bit video gives without ``-pix_fmt rgb24``; a maxval below 255 is refused too, not
    read as 8-bit. A header that promises more than memory holds (16-digit sizes) is read in
    bounded chunks, so the stream's end is a short image, not a MemoryError or OverflowError.
    Rules that must make this fail: reading a fixed byte count without checking the header's
    maxval; refusing only a maxval above 255; asking the pipe for the whole promised raster at
    once."""
    stand_in.install(payload)
    got = []
    with (
        pytest.raises(ContractError, match=words),
        open_samples(sample_command(tmp_path / "v.mp4")) as samples,
    ):
        got.extend(samples)
    assert len(got) == (1 if words.endswith("sample 2") else 0)
    assert not stand_in.alive()


def test_t49_a_malformed_stream_from_a_running_ffmpeg_kills_it(stand_in, tmp_path):
    """A bad header while ffmpeg still runs and writes: the decoder kills ffmpeg and waits for
    it, then refuses (waiting first would hang on a full pipe)."""
    stand_in.install(ppm(_IMAGE, maxval=65535), block=True)
    with (
        pytest.raises(ContractError, match="not 8-bit RGB"),
        open_samples(sample_command(tmp_path / "v.mp4")) as samples,
    ):
        next(samples)
    assert stand_in.killed()


@pytest.mark.parametrize("raised", [OSError(28, "No space left on device"), KeyboardInterrupt()])
def test_t49_the_decoder_is_killed_when_its_consumer_raises(stand_in, tmp_path, raised):
    """ffmpeg is still running and writing when the code that reads the samples raises (writing
    a kept frame fails, or the operator interrupts while a 4K candidate is scored): leaving the
    ``open_samples`` block kills ffmpeg and waits for it, at once and not when the traceback is
    freed. Rules that must make this fail: no ``closing`` of the generator; a ``finally`` that
    waits without killing."""
    arrays = [texture(0.5, seed=k) for k in range(6)]
    stand_in.install(b"".join(ppm(a) for a in arrays), block=True)

    def on_keep(_window: int, _sample: int, _array: np.ndarray) -> None:
        assert stand_in.alive()
        raise raised

    with pytest.raises(type(raised)), open_samples(sample_command(tmp_path / "v.mp4")) as samples:
        select_by_interval(samples, rate=10.0, interval_s=0.5, on_keep=on_keep)
    assert stand_in.killed()

    stand_in.install(b"".join(ppm(a) for a in arrays), block=True)
    with pytest.raises(type(raised)), open_samples(sample_command(tmp_path / "v.mp4")) as samples:
        for _ in samples:
            assert stand_in.alive()
            raise raised
    assert stand_in.killed()


# ---------------------------------------------------------------- T47, T48: FrameSetRecord 1.1


def window_frameset(
    root: Path,
    arrays: list[np.ndarray],
    *,
    rate: float = 10.0,
    interval_s: float = 0.5,
    max_frames: int | None = None,
) -> tuple[FrameSetRecord, Path]:
    """A ``--kind video`` frame set of the window method, written by hand: the kept frame of
    window w is ``images/v_<w+1>.png``, a candidate not kept is the row ``sample_<k+1>``."""
    out = root / "fs"
    images = out / "images"
    images.mkdir(parents=True)
    names: dict[int, str] = {}

    def on_keep(window: int, sample: int, array: np.ndarray) -> None:
        names[sample] = f"v_{window + 1:06d}.png"
        Image.fromarray(array).save(images / names[sample])

    sel = select_by_interval(
        arrays, rate=rate, interval_s=interval_s, max_frames=max_frames, on_keep=on_keep
    )
    decisions = [
        FrameDecision(
            name=names.get(d.sample, f"sample_{d.sample + 1:06d}"),
            blur=d.blur,
            phash=f"{d.hash:016x}",
            keep=d.keep,
            reason=d.reason,
            sample=d.sample,
            window=d.window,
        )
        for d in sel.decisions
    ]
    video = root / "clip.mp4"
    video.write_bytes(b"a stand-in video")
    entries = [ImageEntry(name=n, sha256=sha256_file(images / n)) for n in sorted(names.values())]
    rec = FrameSetRecord(
        frameset_id="frameset_t48",
        kind="video",
        source_name=video.name,
        source_sha256=sha256_file(video),
        extraction=ExtractionRecord(
            method="ffmpeg",
            argv=sample_command(video, fps=rate),
            fps=rate,
            pattern="v_%06d.png",
            real_execution=True,
        ),
        selection=SelectionRecord(
            blur_threshold=0.0,
            hamming_threshold=-1,
            max_frames=max_frames,
            method=INTERVAL_METHOD,
            interval_s=interval_s,
            windows=sel.windows,
            empty_windows=sel.empty_windows,
            max_gap_s=sel.max_gap_s,
            considered=len(decisions),
            kept=sel.kept,
            decisions=decisions,
        ),
        images=entries,
        images_sha256=images_digest(entries),
        provenance=stamp({"kind": "video", "method": INTERVAL_METHOD}),
    )
    (out / FRAMESET_FILE).write_text(rec.model_dump_json(indent=2), encoding="utf-8")
    return rec, out


#: Twelve candidates in three windows (5, 5, 2); the kept samples are 2, 7 and 10, so window 0
#: and window 1 each have a candidate before their choice.
WINDOW_AMPS = [0.3, 0.5, 1.0, 0.4, 0.2, 0.4, 0.6, 0.9, 0.3, 0.5, 0.6, 0.2]


@pytest.fixture
def window_set(tmp_path) -> tuple[FrameSetRecord, Path]:
    return window_frameset(tmp_path, [texture(a, seed=i) for i, a in enumerate(WINDOW_AMPS)])


def test_t47_frameset_1_1_round_trip_and_a_1_0_record_migrates(tmp_path, window_set):
    """A record built in code is 1.2 and loads back unchanged; a threshold frame set is written
    as 1.2; a 1.0 file loads as the threshold method with none of the window fields and passes
    ``check_frameset``; a newer file is refused. Rules that must make this fail: no migration
    1.0→1.1 (a 1.0 file is then refused, which ``visual run`` calls damaged); a field default
    left at 1.0 (a record built in code then says 1.0)."""
    assert FrameSetRecord.SCHEMA_VERSION == "1.2"
    rec, out = window_set
    assert rec.schema_version == FrameSetRecord.SCHEMA_VERSION
    loaded, _ = load_frameset(out)
    assert loaded == rec
    assert loaded.selection.empty_windows == [] and loaded.selection.max_gap_s == 0.5
    check_frameset(loaded, out)

    src = tmp_path / "src"
    textured_frames(src, 3, (64, 48))
    rec_t, out_t = build_frameset(tmp_path / "threshold", kind="video", image_dir=src)
    on_disk = json.loads((out_t / FRAMESET_FILE).read_text(encoding="utf-8"))
    assert on_disk["schema_version"] == FrameSetRecord.SCHEMA_VERSION
    assert on_disk["selection"]["method"] == "threshold"
    assert rec_t.selection.interval_s is None and rec_t.selection.empty_windows is None

    old = json.loads((out_t / FRAMESET_FILE).read_text(encoding="utf-8"))
    old["schema_version"] = "1.0"
    for key in ("method", "interval_s", "windows", "empty_windows", "max_gap_s"):
        del old["selection"][key]
    for row in old["selection"]["decisions"]:
        del row["sample"], row["window"]
    (out_t / FRAMESET_FILE).write_text(json.dumps(old, indent=2), encoding="utf-8")
    migrated, _ = load_frameset(out_t)
    assert migrated.schema_version == FrameSetRecord.SCHEMA_VERSION
    assert migrated.selection.method == "threshold"
    assert (migrated.selection.blur_threshold, migrated.selection.hamming_threshold) == (60.0, 6)
    assert migrated.model_dump(exclude={"schema_version"}) == rec_t.model_dump(
        exclude={"schema_version"}
    )
    check_frameset(migrated, out_t)

    newer = {**old, "schema_version": "1.3"}
    with pytest.raises(ContractError, match="newer than supported"):
        FrameSetRecord.from_dict(newer)


def _add_image(d: dict, out: Path, row: dict) -> None:
    """Put the image of a row that a tamper marked kept into the set, so that only the window
    check can tell."""
    name = f"extra_{row['sample']:06d}.png"
    kept = next(r for r in d["selection"]["decisions"] if r["keep"] and r is not row)
    (out / "images" / name).write_bytes((out / "images" / kept["name"]).read_bytes())
    row["name"] = name
    entries = [ImageEntry(**e) for e in d["images"]]
    entries.append(ImageEntry(name=name, sha256=sha256_file(out / "images" / name)))
    d["images"] = [e.model_dump() for e in entries]
    d["images_sha256"] = images_digest(entries)


def _rows(d: dict) -> list[dict]:
    return d["selection"]["decisions"]


def _raise_blur(d, out):  # a candidate before window 0's choice scores higher than it
    _rows(d)[1]["blur"] = _rows(d)[2]["blur"] + 1.0


def _tie_before(d, out):  # an earlier candidate ties window 1's choice
    _rows(d)[6]["blur"] = _rows(d)[7]["blur"]


def _two_keeps(d, out):
    _rows(d)[3]["keep"] = True
    _rows(d)[3]["reason"] = ""
    d["selection"]["kept"] += 1
    _add_image(d, out, _rows(d)[3])


def _wrong_window(d, out):
    _rows(d)[4]["window"] = 1


def _sample_order(d, out):
    _rows(d)[0]["sample"], _rows(d)[1]["sample"] = 1, 0


def _missing_sample(d, out):
    _rows(d)[5]["sample"] = None


def _windows(d, out):
    d["selection"]["windows"] = 4


def _empty_windows(d, out):
    d["selection"]["empty_windows"] = [[3, 3]]


def _max_gap(d, out):  # the kept samples 2, 7, 10 give 0.5
    d["selection"]["max_gap_s"] = 0.3


def _no_max_gap(d, out):
    d["selection"]["max_gap_s"] = None


def _thresholds(d, out):
    d["selection"]["blur_threshold"], d["selection"]["hamming_threshold"] = 60.0, 6


def _considered(d, out):
    d["selection"]["considered"] += 1


def _not_a_file(d, out):
    d["source_sha256"] = None


def _other_kind(d, out):  # the source digest is kept: only the kind says it is not a video file
    d["kind"] = "image_set"


def _no_rate(d, out):
    d["extraction"]["fps"] = None


def _other_rate(d, out):  # 5 per second: every window then holds 2.5 candidates
    d["extraction"]["fps"] = 5.0


def _no_interval(d, out):
    d["selection"]["interval_s"] = None


def _no_empty_record(d, out):
    d["selection"]["empty_windows"] = None


TAMPERS = [
    _raise_blur,
    _tie_before,
    _two_keeps,
    _wrong_window,
    _sample_order,
    _missing_sample,
    _windows,
    _empty_windows,
    _max_gap,
    _no_max_gap,
    _thresholds,
    _considered,
    _not_a_file,
    _other_kind,
    _no_rate,
    _other_rate,
    _no_interval,
    _no_empty_record,
]


@pytest.mark.parametrize("tamper", TAMPERS, ids=lambda f: f.__name__.lstrip("_"))
def test_t48_check_frameset_rederives_the_window_choice(window_set, tamper):
    """``check_frameset`` re-derives a window record from its own rows: a ``kind="video"`` set
    with a source digest (either half alone is refused), windows from sample indices, one keep
    per window at the largest blur (earliest on a tie), the window counts, the empty windows,
    the longest gap, the switched-off thresholds and the counts. Each tamper
    here leaves the digests and the kept-set binding intact, so only that re-derivation can
    refuse it. Rules that must make this fail: no ``_check_window_choice``; a check of the
    source digest without the kind (``other_kind``)."""
    rec, out = window_set
    check_frameset(rec, out)
    d = rec.model_dump(mode="json")
    tamper(d, out)
    with pytest.raises(ContractError, match="does not re-derive from its own rows"):
        check_frameset(FrameSetRecord.from_dict(d), out)


def test_t48_max_frames_and_empty_windows_rederive(tmp_path):
    """A record cut by ``max_frames`` and one with empty windows (Δ 0.05 s, and Δ 1e-6 s whose
    three runs stand for about 3·10⁵ windows) pass; a choice past ``max_frames`` that is kept,
    or that does not say so, is refused."""
    arrays = [texture(0.3 + 0.1 * (k % 5), seed=k // 5) for k in range(20)]
    rec, out = window_frameset(tmp_path / "max", arrays, max_frames=2)
    check_frameset(rec, out)
    for row, change in ((19, {"reason": ""}), (14, {"keep": True, "reason": ""})):
        d = rec.model_dump(mode="json")
        _rows(d)[row].update(change)
        if change.get("keep"):
            d["selection"]["kept"] += 1
            _add_image(d, out, _rows(d)[row])
        with pytest.raises(ContractError, match="past max_frames"):
            check_frameset(FrameSetRecord.from_dict(d), out)

    for name, interval_s in (("half", 0.05), ("tiny", 1e-6)):
        rec, out = window_frameset(tmp_path / name, arrays[:4], interval_s=interval_s)
        check_frameset(rec, out)
        assert len(rec.selection.empty_windows) == 3


@pytest.mark.parametrize(
    "stray",
    [
        {"interval_s": 0.5},
        {"windows": 3},
        {"empty_windows": []},
        {"max_gap_s": 0.5},
        "row",
    ],
    ids=["interval_s", "windows", "empty_windows", "max_gap_s", "row"],
)
def test_t48_a_threshold_record_with_window_fields_is_refused(tmp_path, stray):
    """The two methods' records cannot mix: a threshold selection carrying any window field, or
    a row with a sample or window, is refused."""
    src = tmp_path / "src"
    textured_frames(src, 3, (64, 48))
    rec, out = build_frameset(tmp_path / "fs", kind="video", image_dir=src)
    d = rec.model_dump(mode="json")
    if stray == "row":
        _rows(d)[0]["sample"] = 0
    else:
        d["selection"].update(stray)
    with pytest.raises(ContractError, match="also carries the window method's fields"):
        check_frameset(FrameSetRecord.from_dict(d), out)


# ---------------------------------------------------------------- T43, T45, T46, T49, T50: the build
#
# What ``build_frameset`` and the Phase 3 CLI do with the resolver's choice: the window method's
# real path against a stand-in ffmpeg that answers the sample pipe (and the version probes, so
# the record's ``tool_version`` is read as on the threshold path), every refusal before anything
# is written, the threshold method for every other input, and e2e.

_PIPE_FFMPEG = """\
import base64
import fcntl
import sys
import time
from pathlib import Path

HERE = Path({here!r})
PAYLOAD = base64.b64decode({payload!r})
EXIT = {exit_code!r}
BLOCK = {block!r}
BANNER = {banner!r}
ARGS = sys.argv[1:]

with open(HERE / "calls.txt", "a", encoding="utf-8") as f:
    f.write(repr(ARGS) + "\\n")
if ARGS == ["--version"]:  # ffmpeg 6.1.1 rejects it (exit 8)
    sys.stderr.write("Unrecognized option '-version'.\\n")
    sys.exit(8)
if ARGS == ["-h"]:
    print(BANNER)
    sys.exit(0)
alive = open(HERE / "alive", "ab")
fcntl.flock(alive.fileno(), fcntl.LOCK_EX)
sys.stdout.buffer.write(PAYLOAD)
sys.stdout.buffer.flush()
if BLOCK:
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        time.sleep(0.02)
    (HERE / "ended").write_text("ran to its end, nobody killed it", encoding="utf-8")
sys.exit(EXIT)
"""


class PipeFfmpeg(StandIn):
    """``StandIn`` that also answers ``--version`` (exit 8) and ``-h`` (the help banner) as
    ffmpeg 6.1.1 does, so ``_cli_version`` reads the banner; any other call writes ``payload``."""

    def install(self, payload: bytes, *, exit_code: int = 0, block: bool = False) -> None:
        script = _PIPE_FFMPEG.format(
            here=str(self.here),
            payload=base64.b64encode(payload).decode("ascii"),
            exit_code=exit_code,
            block=block,
            banner=FFMPEG_HELP_BANNER,
        )
        install_fake_tool(self.bin, "ffmpeg", script)


@pytest.fixture
def pipe_ffmpeg(tmp_path, monkeypatch) -> PipeFfmpeg:
    return PipeFfmpeg(tmp_path, monkeypatch)


def stand_in_video(path: Path) -> Path:
    """A video file for a stand-in tool (or for a refusal that comes before any tool runs)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"a stand-in video: the stand-in ffmpeg answers the sample pipe\n")
    return path


def tree(root: Path) -> dict[str, str]:
    """Every file under ``root`` by relative path, with its digest."""
    return {
        p.relative_to(root).as_posix(): sha256_file(p)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def flat(text: str) -> str:
    return " ".join(text.split())


def cli(*argv: str):
    return CliRunner().invoke(app, ["ingest", "video", "frameset", *map(str, argv)])


def window_arrays() -> list[np.ndarray]:
    return [texture(a, seed=i) for i, a in enumerate(WINDOW_AMPS)]


def test_t43_every_candidate_is_a_row_and_only_kept_frames_are_written_by_window(
    pipe_ffmpeg, tmp_path
):
    """The real path of a ``--kind video`` file: ffmpeg's 10 per second sample arrives through
    the pipe; ``frames/`` (and ``images/``) hold exactly one file per window, named by the window
    number (``v_000001.png`` for window 0, so frame k is window k-1's choice); every candidate is
    a row with its sample, window, blur and phash, a candidate not kept is ``sample_<k+1>`` with
    no image suffix, and each kept PNG re-derives its recorded blur and phash exactly. The record
    says the sample rate 10.0, ffmpeg's argv and version, and loads back as it was written. Rules
    that must make this fail: writing every candidate; naming a kept frame by its sample number;
    recording another rate."""
    arrays = window_arrays()
    pipe_ffmpeg.install(b"".join(ppm(a) for a in arrays))
    video = stand_in_video(tmp_path / "clip.mp4")
    rec, out = build_frameset(tmp_path / "fs", kind="video", video=video)

    sel = rec.selection
    assert (sel.method, sel.blur_threshold, sel.hamming_threshold) == (INTERVAL_METHOD, 0.0, -1)
    assert (sel.interval_s, sel.windows, sel.empty_windows, sel.max_gap_s) == (0.5, 3, [], 0.5)
    assert (sel.considered, sel.kept, sel.max_frames) == (12, 3, None)
    keep = {2: 0, 7: 1, 10: 2}  # sample -> window
    assert [d.sample for d in sel.decisions] == list(range(12))
    assert [d.window for d in sel.decisions] == [0] * 5 + [1] * 5 + [2] * 2
    assert [d.name for d in sel.decisions] == [
        f"v_{keep[k] + 1:06d}.png" if k in keep else f"sample_{k + 1:06d}" for k in range(12)
    ]
    assert [d.keep for d in sel.decisions] == [k in keep for k in range(12)]
    assert all(len(d.phash) == 16 for d in sel.decisions)
    assert [d.blur for d in sel.decisions] == [blur_score(a) for a in arrays]
    assert [d.phash for d in sel.decisions] == [f"{dhash(a):016x}" for a in arrays]

    written = ["v_000001.png", "v_000002.png", "v_000003.png"]
    assert sorted(p.name for p in (out / "frames").iterdir()) == written
    assert [e.name for e in rec.images] == written
    for d in sel.decisions:
        if d.keep:
            with Image.open(out / "images" / d.name) as im:
                kept = np.asarray(im.convert("RGB"))
            assert np.array_equal(kept, arrays[d.sample])
            assert (blur_score(kept), f"{dhash(kept):016x}") == (d.blur, d.phash)

    ex = rec.extraction
    assert (ex.method, ex.real_execution, ex.fps, ex.pattern) == (
        "ffmpeg",
        True,
        10.0,
        "v_%06d.png",
    )
    assert ex.argv == sample_command(video)
    assert ex.tool_version == FFMPEG_HELP_BANNER
    calls = pipe_ffmpeg.calls()  # the sample, then the version probes (_cli_version, stamp)
    assert calls[0] == repr(sample_command(video)[1:])
    assert set(calls[1:]) == {"['--version']", "['-h']"}
    assert rec.schema_version == FrameSetRecord.SCHEMA_VERSION and rec.kind == "video"
    loaded, root = load_frameset(out)
    assert loaded == rec
    check_frameset(loaded, root)


def test_t43_the_cli_takes_interval_s_and_says_what_the_window_method_did(pipe_ffmpeg, tmp_path):
    """``--interval-s`` reaches the selection (1 s windows of 10 candidates: two windows from 12
    candidates), and the console line says candidates, windows and the sample rate. Rule that
    must make this fail: not passing ``--interval-s`` through."""
    pipe_ffmpeg.install(b"".join(ppm(a) for a in window_arrays()))
    video = stand_in_video(tmp_path / "clip.mp4")
    res = cli(video, tmp_path / "fs", "--kind", "video", "--interval-s", "1")
    assert res.exit_code == 0, res.output
    assert (
        "selected 2 / 12 candidates, one per 1 s window (2 windows, 0 empty), from a 10 per "
        "second sample"
    ) in flat(res.output)
    rec, _ = load_frameset(tmp_path / "fs")
    assert (rec.selection.interval_s, rec.selection.windows, rec.selection.kept) == (1.0, 2, 2)


def test_t43_a_substituted_extraction_is_spaced_at_synthetic_fps(tmp_path, monkeypatch):
    """A substituted extraction of a ``--kind video`` file: the substitute is handed
    ``synthetic_fps`` (and no ``fps``), its frames are the candidates under their own names at
    that spacing (2 per second: one per 0.5 s window, so 3 frames give 3 windows), and the record
    says ``copy``, ``real_execution false`` and the spacing as its rate. No ffmpeg runs. Rule
    that must make this fail: reading the substitute's frames as a 10 per second sample (3 frames
    in one window)."""
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    src = tmp_path / "src"
    textured_frames(src, 3, (64, 48))
    seen: list[dict] = []
    copy = copy_extractor(src)

    def spy(video, out_dir, settings):
        seen.append(dict(settings))
        return copy(video, out_dir, settings)

    video = stand_in_video(tmp_path / "clip.mp4")
    rec, out = build_frameset(
        tmp_path / "fs", kind="video", video=video, extractor=spy, synthetic_fps=2.0
    )
    assert seen == [{"pattern": "v_%06d.png", "synthetic_fps": 2.0}]
    sel, ex = rec.selection, rec.extraction
    assert (ex.method, ex.real_execution, ex.fps, ex.tool_version) == ("copy", False, 2.0, None)
    assert ex.argv == sample_command(video)  # what the real path would have run
    assert [d.window for d in sel.decisions] == [0, 1, 2] and sel.kept == 3
    assert [d.name for d in sel.decisions] == [p.name for p in find_images(src)]
    check_frameset(*load_frameset(out))


#: Library refusals of a ``--kind video`` file: (keywords, words of the message).
VIDEO_FILE_REFUSALS = [
    ({"fps": 2.0}, "--fps is not taken for a --kind video file"),
    ({"blur_threshold": 60.0}, "--blur (blur_threshold) is not taken for a --kind video file"),
    ({"hamming_threshold": 6}, "--hamming (hamming_threshold) is not taken for a --kind video"),
    (
        {"fps": 2.0, "blur_threshold": 0.0, "hamming_threshold": 0},
        "--fps, --blur (blur_threshold), --hamming (hamming_threshold) are not taken",
    ),
    ({"interval_s": 0.0}, "seconds above 0, got 0.0"),
    ({"interval_s": -1.0}, "seconds above 0, got -1.0"),
    ({"interval_s": math.nan}, "seconds above 0, got nan"),
    ({"interval_s": math.inf}, "seconds above 0, got inf"),
    ({"interval_s": True}, "seconds above 0, got True"),
    ({"interval_s": "0.5"}, "seconds above 0, got '0.5'"),
    ({"synthetic_fps": 2.0}, "this request runs ffmpeg, whose sample is a fixed 10 per second"),
    ({"extractor": "copy"}, "a substituted extraction of a --kind video file needs synthetic_fps"),
    ({"extractor": "copy", "synthetic_fps": 0.0}, "synthetic_fps must be a finite number above 0"),
    ({"extractor": "copy", "synthetic_fps": math.nan}, "above 0, got nan"),
    ({"pattern": "v.png"}, "pattern % 1 fails"),
    ({"pattern": "v_%d_%d.png"}, "pattern % 1 fails"),
    ({"pattern": "v_%.0s.png"}, "it gives the same name to every window"),
    ({"pattern": "v_%06d.txt"}, "'v_000001.txt' is not an image file name"),
    ({"pattern": "../v_%06d.png"}, "lies outside the frame set's frames/"),
    ({"max_frames": 0}, "--max-frames (max_frames) must be a whole number of at least 1"),
    ({"max_frames": -1}, "for a --kind video file, got -1"),
    ({"max_frames": True}, "for a --kind video file, got True"),
    ({"max_frames": 1.5}, "for a --kind video file, got 1.5"),
]


def _existing_set(root: Path) -> Path:
    """A frame set of this command's own, to be replaced under ``overwrite``."""
    src = root / "existing_src"
    textured_frames(src, 2, (64, 48))
    _, out = build_frameset(root / "fs", kind="video", image_dir=src)
    return out


@pytest.mark.parametrize(
    ("kw", "words"),
    VIDEO_FILE_REFUSALS,
    ids=[f"{i}-{'-'.join(map(str, kw))}" for i, (kw, _) in enumerate(VIDEO_FILE_REFUSALS)],
)
def test_t45_a_kind_video_file_s_refusals_come_before_anything_is_written(
    tmp_path, monkeypatch, kw, words
):
    """``fps``, ``blur_threshold`` or ``hamming_threshold`` given, an ``interval_s`` that is not
    a finite number of seconds above 0, ``synthetic_fps`` with ffmpeg, a substitute without a
    usable ``synthetic_fps``, a pattern that does not name one image file per window and a
    ``max_frames`` that is not a whole number of at least 1 (0 would keep none): each is
    a ``ContractError`` (exit 2) before anything is written and before any tool is looked for
    (no ffmpeg on PATH: still not exit 4). With ``overwrite`` an existing frame set stays byte
    for byte. Rules that must make this fail: removing a refusal; moving the checks after
    ``prepare_frameset_dir``."""
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    src = tmp_path / "src"
    textured_frames(src, 2, (64, 48))
    kw = dict(kw)
    if kw.get("extractor") == "copy":
        kw["extractor"] = copy_extractor(src)
    video = stand_in_video(tmp_path / "clip.mp4")

    fresh = tmp_path / "fresh"
    with pytest.raises(ContractError) as e:
        build_frameset(fresh, kind="video", video=video, **kw)
    assert words in str(e.value) and str(e.value).endswith("no frame set was written")
    assert not fresh.exists()

    existing = _existing_set(tmp_path / "old")
    before = tree(existing)
    with pytest.raises(ContractError, match=re.escape(words)):
        build_frameset(existing, kind="video", video=video, overwrite=True, **kw)
    assert tree(existing) == before


#: Library refusals of the window method's settings on every other input: (input, keywords).
OTHER_INPUT_REFUSALS = [
    ("video360 file", {"interval_s": 0.5}),
    ("video360 file", {"synthetic_fps": 2.0}),
    ("kind video directory", {"interval_s": 0.5}),
    ("kind video directory", {"synthetic_fps": 2.0}),
    ("image_set directory", {"interval_s": 1.0}),
    ("image_set directory", {"synthetic_fps": 2.0}),
]


def _other_input(name: str, root: Path) -> dict:
    if name == "video360 file":
        panos = root / "panos"
        textured_frames(panos, 2, (256, 128), equirect=True)
        return {
            "kind": "video360",
            "video": stand_in_video(root / "clip360.mp4"),
            "extractor": copy_extractor(panos),
            "ring": STAND_IN_RING,
            "pano_convention": STAND_IN_CONVENTION,
        }
    src = root / "dir_src"
    textured_frames(src, 2, (64, 48))
    return {"kind": "video" if name.startswith("kind video") else "image_set", "image_dir": src}


@pytest.mark.parametrize(
    ("name", "kw"),
    OTHER_INPUT_REFUSALS,
    ids=[f"{n}-{next(iter(kw))}" for n, kw in OTHER_INPUT_REFUSALS],
)
def test_t45_interval_s_and_synthetic_fps_on_another_input_are_refused_not_ignored(
    tmp_path, name, kw
):
    """The window method's settings on an input that keeps the threshold method (a video360
    file, any directory, an image_set): refused before anything is written, never silently
    ignored; an existing frame set stays under ``overwrite``. Rule that must make this fail:
    ignoring them."""
    args = _other_input(name, tmp_path)
    fresh = tmp_path / "fresh"
    with pytest.raises(ContractError) as e:
        build_frameset(fresh, **args, **kw)
    msg = str(e.value)
    assert "is only for a --kind video file" in msg and "keeps the threshold method" in msg
    assert msg.endswith("no frame set was written") and not fresh.exists()
    existing = _existing_set(tmp_path / "old")
    before = tree(existing)
    with pytest.raises(ContractError, match="is only for a --kind video file"):
        build_frameset(existing, overwrite=True, **args, **kw)
    assert tree(existing) == before


#: CLI refusals: (SOURCE, options, words). SOURCE "file" is a video file, "dir" a directory.
CLI_REFUSALS = [
    ("file", ["--kind", "video", "--fps", "2"], "--fps is not taken for a --kind video file"),
    ("file", ["--kind", "video", "--blur", "60"], "--blur (blur_threshold) is not taken"),
    ("file", ["--kind", "video", "--hamming", "6"], "--hamming (hamming_threshold) is not taken"),
    ("file", ["--kind", "video", "--interval-s", "0"], "seconds above 0, got 0.0"),
    ("file", ["--kind", "video", "--interval-s", "nan"], "seconds above 0, got nan"),
    ("file", ["--kind", "video", "--interval-s", "-1"], "seconds above 0, got -1.0"),
    ("file", ["--kind", "video", "--max-frames", "0"], "a whole number of at least 1"),
    ("file", ["--kind", "video", "--max-frames", "-1"], "for a --kind video file, got -1"),
    (
        "file",
        ["--kind", "video360", "--pano-source", "configured", "--interval-s", "1"],
        "this is a --kind video360 file",
    ),
    ("dir", ["--kind", "video", "--interval-s", "1"], "this is a directory SOURCE"),
    ("dir", ["--kind", "image_set", "--interval-s", "0.5"], "this is a directory SOURCE"),
]


@pytest.mark.parametrize(
    ("source", "options", "words"),
    CLI_REFUSALS,
    ids=[f"{i}-{s}-{o[1]}-{o[-2]}" for i, (s, o, _) in enumerate(CLI_REFUSALS)],
)
def test_t45_the_cli_refuses_with_exit_2_and_writes_nothing(
    tmp_path, monkeypatch, source, options, words
):
    """``minegs ingest video frameset``: each refusal is exit 2 with the message and no
    traceback, before anything is written (no ffmpeg on PATH: not exit 4); with
    ``--overwrite`` an existing frame set stays byte for byte."""
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    if source == "file":
        src = stand_in_video(tmp_path / "clip.mp4")
    else:
        src = tmp_path / "dir_src"
        textured_frames(src, 2, (64, 48))
    fresh = tmp_path / "fresh"
    res = cli(src, fresh, *options)
    assert res.exit_code == 2, res.output
    assert words in flat(res.output) and "Traceback" not in res.output
    assert not fresh.exists()
    existing = _existing_set(tmp_path / "old")
    before = tree(existing)
    res = cli(src, existing, *options, "--overwrite")
    assert res.exit_code == 2, res.output
    assert words in flat(res.output) and tree(existing) == before


def test_t46_other_inputs_keep_the_threshold_method_and_its_defaults(tmp_path, monkeypatch):
    """A video360 file, a ``--kind video`` directory and an image_set keep the threshold method:
    60 and 6 when nothing is given (the CLI's defaults are None now, so the defaults come from
    the resolver), the given values otherwise, and none of the window method's fields. Rules
    that must make this fail: the resolver widened to video360 or to directories; other
    defaults."""
    for name in ("video360 file", "kind video directory", "image_set directory"):
        args = _other_input(name, tmp_path / name.replace(" ", "_"))
        rec, out = build_frameset(tmp_path / name.replace(" ", "_") / "fs", **args)
        sel = rec.selection
        assert sel.method == "threshold", name
        assert (sel.blur_threshold, sel.hamming_threshold) == (THRESHOLD_BLUR, THRESHOLD_HAMMING)
        assert (sel.interval_s, sel.windows, sel.empty_windows, sel.max_gap_s) == (None,) * 4
        assert all(d.sample is None and d.window is None for d in sel.decisions)
        check_frameset(*load_frameset(out))
    assert (THRESHOLD_BLUR, THRESHOLD_HAMMING, DEFAULT_INTERVAL_S) == (60.0, 6, 0.5)

    src = tmp_path / "given"
    textured_frames(src, 2, (64, 48))
    rec, _ = build_frameset(
        tmp_path / "given_fs", kind="video", image_dir=src, blur_threshold=1.0, hamming_threshold=2
    )
    assert (rec.selection.blur_threshold, rec.selection.hamming_threshold) == (1.0, 2)

    isolated_path(monkeypatch, tmp_path / "empty_bin")
    res = cli(src, tmp_path / "cli_fs", "--kind", "video")
    assert res.exit_code == 0, res.output
    assert "selected 2 / 2 frames" in flat(res.output)
    rec, _ = load_frameset(tmp_path / "cli_fs")
    assert (rec.selection.method, rec.selection.blur_threshold) == ("threshold", 60.0)
    assert rec.selection.hamming_threshold == 6


def test_t46_the_resolver_picks_the_window_method_for_a_kind_video_file_only():
    """``resolve_selection`` is pure: the window method (0.0, -1, 0.5 s, 10 per second, or the
    substitute's spacing) exactly when SOURCE is a video file and the kind is ``video``."""
    copy = copy_extractor("unused")
    assert resolve_selection("video", video="v.mp4", image_dir=None) == SelectionPlan(
        INTERVAL_METHOD, 0.0, -1, 0.5, CANDIDATE_FPS
    )
    assert resolve_selection(
        "video", video="v.mp4", image_dir=None, interval_s=2, extractor=copy, synthetic_fps=4
    ) == SelectionPlan(INTERVAL_METHOD, 0.0, -1, 2.0, 4.0)
    for kind, video, image_dir in (
        ("video360", "v.mp4", None),
        ("image_set", "v.mp4", None),
        ("video", None, "frames/"),
        ("video360", None, "frames/"),
        ("image_set", None, "frames/"),
        ("video", None, None),
    ):
        plan = resolve_selection(kind, video=video, image_dir=image_dir)
        assert plan == SelectionPlan("threshold", 60.0, 6), (kind, video, image_dir)
    plan = resolve_selection(
        "video360", video="v.mp4", image_dir=None, fps=3.0, blur_threshold=0.0, hamming_threshold=0
    )
    assert plan == SelectionPlan("threshold", 0.0, 0)


@pytest.mark.parametrize("kind", ["video", "video360", "image_set"])
def test_t46_a_request_with_both_a_video_and_an_image_directory_is_refused(tmp_path, kind):
    """A library call that names both a video file and an image directory is refused for every
    kind (the build used the directory and recorded the video's name and digest), before
    anything is written (COORD D-e). Rule that must make this fail: the window method chosen
    from ``video`` alone, or the directory taken silently."""
    src = tmp_path / "src"
    textured_frames(src, 2, (256, 128), equirect=True)
    extra = (
        {"ring": STAND_IN_RING, "pano_convention": STAND_IN_CONVENTION}
        if kind == "video360"
        else {}
    )
    out = tmp_path / "fs"
    with pytest.raises(ContractError, match="names both a video file") as e:
        build_frameset(
            out, kind=kind, video=stand_in_video(tmp_path / "v.mp4"), image_dir=src, **extra
        )
    assert str(e.value).endswith("no frame set was written") and not out.exists()


@pytest.mark.parametrize("inside_an_image", [False, True])
def test_t49_ffmpeg_failing_in_the_build_raises_its_exit_code_and_publishes_no_frame_set(
    pipe_ffmpeg, tmp_path, inside_an_image
):
    """ffmpeg exiting non-zero while ``build_frameset`` reads the sample: the library raises
    ``subprocess.CalledProcessError`` with its code (``visual run`` maps it to exit 2; the Phase
    3 CLI's exit 1 for it predates P10-33 and is not changed here), and no ``frameset.json`` is
    written. Rule that must make this fail: ignoring the exit code."""
    payload = b"".join(ppm(a) for a in window_arrays()[:6])
    if inside_an_image:
        payload += ppm(_IMAGE)[:50]
    pipe_ffmpeg.install(payload, exit_code=5)
    out = tmp_path / "fs"
    with pytest.raises(subprocess.CalledProcessError) as e:
        build_frameset(out, kind="video", video=stand_in_video(tmp_path / "clip.mp4"))
    assert e.value.returncode == 5
    assert not (out / FRAMESET_FILE).exists() and not (out / "images").exists()
    assert not pipe_ffmpeg.alive()


@pytest.mark.parametrize("raised", [OSError(28, "No space left on device"), KeyboardInterrupt()])
def test_t49_a_failed_write_or_an_interrupt_in_the_build_kills_ffmpeg(
    pipe_ffmpeg, tmp_path, monkeypatch, raised
):
    """Writing a window's kept frame fails (the disk is full) or the operator interrupts while
    ffmpeg still runs: ``build_frameset`` raises it, ffmpeg is killed and waited for at once, and
    nothing is published. Rule that must make this fail: reading the sample outside
    ``open_samples``."""
    pipe_ffmpeg.install(b"".join(ppm(a) for a in window_arrays()), block=True)

    def failing_write(array, path):
        assert pipe_ffmpeg.alive()
        raise raised

    monkeypatch.setattr(build_mod, "_write_image", failing_write)
    out = tmp_path / "fs"
    with pytest.raises(type(raised)):
        build_frameset(out, kind="video", video=stand_in_video(tmp_path / "clip.mp4"))
    assert pipe_ffmpeg.killed()
    assert not (out / FRAMESET_FILE).exists() and not (out / "images").exists()


def test_t49_no_ffmpeg_for_a_kind_video_file_is_exit_4(tmp_path, monkeypatch):
    """No ffmpeg on PATH: the window method's CLI says the threshold path's
    ``MissingDependencyError`` (exit 4, no traceback) and writes no frame set. It says so before
    anything is written, so ``--overwrite`` leaves an existing frame set byte for byte. Rule
    that must make this fail: finding ffmpeg missing only after ``prepare_frameset_dir``."""
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    out = tmp_path / "fs"
    video = stand_in_video(tmp_path / "clip.mp4")
    res = cli(video, out, "--kind", "video")
    assert res.exit_code == 4, res.output
    assert "'ffmpeg' is required for frame extraction" in flat(res.output)
    assert "Traceback" not in res.output and not out.exists()
    existing = _existing_set(tmp_path / "old")
    before = tree(existing)
    res = cli(video, existing, "--kind", "video", "--overwrite")
    assert res.exit_code == 4, res.output
    assert tree(existing) == before
    with pytest.raises(MissingDependencyError):
        build_frameset(existing, kind="video", video=video, overwrite=True)
    assert tree(existing) == before


def test_t49_a_sample_with_no_candidate_or_a_selection_that_kept_none_is_refused(
    pipe_ffmpeg, tmp_path
):
    """ffmpeg exits 0 and writes nothing (a ``start_s`` past the end), or ``max_frames`` 0: a
    ``ContractError``, not an empty frame set. ``build_frameset`` refuses ``max_frames`` 0
    before anything is written (T45), so the kept-none refusal is the library's
    ``extract_select_interval``'s."""
    pipe_ffmpeg.install(b"")
    video = stand_in_video(tmp_path / "clip.mp4")
    with pytest.raises(ContractError, match="produced no candidate"):
        build_frameset(tmp_path / "a", kind="video", video=video, start_s=99.0)
    pipe_ffmpeg.install(b"".join(ppm(a) for a in window_arrays()))
    with pytest.raises(ContractError, match="selection kept none of 12 candidates in 3 windows"):
        extract_select_interval(
            video, tmp_path / "b" / "frames", rate=10.0, interval_s=0.5, max_frames=0
        )


@pytest.mark.parametrize("rate", [5.0, 2.0, 20.0, True, math.nan])
def test_t49_the_real_path_records_only_the_rate_ffmpeg_samples_at(pipe_ffmpeg, tmp_path, rate):
    """``extract_select_interval`` without a substitute runs ffmpeg's fixed 10 per second sample,
    so another ``rate`` (which would count the windows and fill ``ExtractionRecord.fps`` with a
    rate that did not run) is refused before ffmpeg starts and before ``frames/`` is made.
    Rule that must make this fail: sampling at 10 per second while recording ``rate``."""
    pipe_ffmpeg.install(b"".join(ppm(a) for a in window_arrays()))
    frames = tmp_path / "fs" / "frames"
    with pytest.raises(ContractError, match="the real sample is ffmpeg's fixed 10 per second"):
        extract_select_interval(
            stand_in_video(tmp_path / "clip.mp4"), frames, rate=rate, interval_s=0.5
        )
    assert not frames.exists()
    assert not (pipe_ffmpeg.here / "calls.txt").exists()


def test_t49_a_window_too_short_to_name_is_refused_not_a_traceback(pipe_ffmpeg, tmp_path):
    """An ``interval_s`` so short (1e-300 s) that the second candidate's window number has 300
    digits: its frame's name is longer than the file system takes. The library refuses it
    (``ContractError`` naming ``--interval-s``) and kills ffmpeg, and the CLI says exit 2 with no
    traceback; no ``frameset.json`` is written. Rule that must make this fail: writing the name
    without checking its length (an ``OSError`` traceback, exit 1)."""
    pipe_ffmpeg.install(b"".join(ppm(a) for a in window_arrays()))
    video = stand_in_video(tmp_path / "clip.mp4")
    out = tmp_path / "fs"
    with pytest.raises(ContractError, match="a window this short cannot be written") as e:
        build_frameset(out, kind="video", video=video, interval_s=1e-300)
    assert "--interval-s (interval_s) 1e-300 s" in str(e.value)
    assert not pipe_ffmpeg.alive() and not (out / FRAMESET_FILE).exists()
    res = cli(video, tmp_path / "cli", "--kind", "video", "--interval-s", "1e-300")
    assert res.exit_code == 2, res.output
    assert "a window this short cannot be written" in flat(res.output)
    assert "Traceback" not in res.output and not (tmp_path / "cli" / FRAMESET_FILE).exists()


def test_t50_e2e_follows_the_new_defaults_and_fingerprints_interval_s(tmp_path):
    """e2e (Q23 (a)): ``Phase3Inputs`` leaves the thresholds and ``interval_s`` None, so a
    ``kind="video"`` video file is not refused for thresholds it did not set; the INGEST
    fingerprint carries ``interval_s``; a kind-video file with a substituted extractor (which
    e2e cannot give a ``synthetic_fps``) is refused at INGEST before a frame set is written; a
    video360 block with explicit thresholds (as the Phase 3 gate's) is fingerprinted as before
    plus ``interval_s`` None. Rule that must make this fail: dropping ``interval_s`` from the
    fingerprint or from the call."""
    from minegs.e2e.phase3 import _video_ingest_inputs, _video_ingest_run

    dataset = SfmDatasetConfig(dataset_id="t50")
    p3 = Phase3Inputs(dataset=dataset)
    assert (p3.blur_threshold, p3.hamming_threshold, p3.interval_s) == (None, None, None)
    src = tmp_path / "src"
    textured_frames(src, 3, (64, 48))
    video = stand_in_video(tmp_path / "clip.mp4")

    def ctx(**fields):
        block = Phase3Inputs(dataset=dataset, **fields)
        return SimpleNamespace(
            config=SimpleNamespace(require_phase3=lambda: block, tls_reference_ply=None),
            work_dir=tmp_path / "wf",
            rebuilding=False,
            frame_extractor=copy_extractor(src),
            sfm=None,
        )

    plain = _video_ingest_inputs(ctx(kind="video", video=str(video)))["selection"]
    assert plain == {
        "fps": None,
        "scale_width": None,
        "start_s": None,
        "duration_s": None,
        "frame_pattern": "v_%06d.png",
        "blur_threshold": None,
        "hamming_threshold": None,
        "interval_s": None,
        "max_frames": None,
    }
    longer = _video_ingest_inputs(ctx(kind="video", video=str(video), interval_s=1.0))
    assert longer["selection"] == {**plain, "interval_s": 1.0}

    gate = _video_ingest_inputs(
        ctx(kind="video360", video=str(video), blur_threshold=1.0, hamming_threshold=2)
    )["selection"]
    assert gate == {**plain, "blur_threshold": 1.0, "hamming_threshold": 2}

    with pytest.raises(ContractError, match="needs synthetic_fps"):
        _video_ingest_run(ctx(kind="video", video=str(video), interval_s=1.0))
    assert not (tmp_path / "wf").exists()


def test_t50_the_ingest_stage_passes_interval_s_to_the_frame_set(pipe_ffmpeg, tmp_path):
    """The INGEST stage hands ``interval_s`` to ``build_frameset``: with 1 s windows the 12
    candidates of the stand-in's sample make 2 windows, not 3 (SfM is a stand-in that stops the
    stage once the frame set is written). Rule that must make this fail: dropping ``interval_s``
    from the call."""
    from minegs.e2e.phase3 import _video_ingest_run

    class StopError(Exception):
        pass

    def stop_sfm(*_args, **_kwargs):
        raise StopError

    pipe_ffmpeg.install(b"".join(ppm(a) for a in window_arrays()))
    block = Phase3Inputs(
        kind="video",
        video=str(stand_in_video(tmp_path / "clip.mp4")),
        interval_s=1.0,
        dataset=SfmDatasetConfig(dataset_id="t50"),
    )
    ctx = SimpleNamespace(
        config=SimpleNamespace(require_phase3=lambda: block, tls_reference_ply=None),
        work_dir=tmp_path / "wf",
        rebuilding=False,
        frame_extractor=None,
        sfm=stop_sfm,
    )
    with pytest.raises(StopError):
        _video_ingest_run(ctx)
    rec, _ = load_frameset(tmp_path / "wf" / "artifacts" / "frameset")
    assert rec.selection.method == INTERVAL_METHOD
    assert (rec.selection.interval_s, rec.selection.windows, rec.selection.kept) == (1.0, 2, 2)


#: (kind, the phase3 thresholds the config gives, what the reopened workflow reads them as).
BEFORE_P10_33 = [
    ("video", {}, (None, None)),
    ("video360", {}, (None, None)),
    ("video360", {"blur_threshold": 60.0, "hamming_threshold": 6}, (None, None)),
    ("video360", {"blur_threshold": 1.0, "hamming_threshold": 2}, (1.0, 2)),
    ("image_set", {}, (None, None)),
]


@pytest.mark.parametrize(
    ("kind", "given", "read_as"),
    BEFORE_P10_33,
    ids=["kind-video-file", "video360", "video360-60-6", "video360-gate", "image-set"],
)
def test_t50_a_workflow_written_before_p10_33_reopens_and_its_ingest_is_stale_once(
    tmp_path, kind, given, read_as
):
    """Q23 (a): an existing e2e workflow follows the new defaults and is stale once. A ledger
    written before P10-33 holds the phase3 thresholds' defaults of that time written out (60.0
    and 6) and no ``interval_s``. Reopened with its unchanged config it is not refused as
    another config: those 60.0 and 6 read as None (a ``kind="video"`` video file then takes the
    window method, every other input the same 60 and 6), a config that writes 60 and 6 out for
    a threshold input is the same settings, and the INGEST stage it completed is stale (so
    ``--rebuild-from ingest`` is the answer, not a new ``--work-dir``). A real difference is
    still refused, and so is a kind-video file's config that writes the thresholds out (the
    window method refuses them at INGEST too). Rules that must make this fail: comparing the
    stored 60.0 and 6 with the new None; reading them as given."""
    from minegs.e2e.models import WORKFLOW_STATE_FILE, Stage, StageRecord, StageStatus
    from minegs.e2e.phase3 import video_ingest_spec
    from minegs.e2e.runner import E2EConfig, Workflow, fingerprint

    block: dict = {"kind": kind, "dataset": {"dataset_id": "t50"}, **given}
    if kind == "image_set":
        textured_frames(tmp_path / "src", 3, (64, 48))
        block["image_dir"] = str(tmp_path / "src")
    else:
        block["video"] = str(stand_in_video(tmp_path / "clip.mp4"))
    config = E2EConfig.from_dict({"phase3": block})
    work = tmp_path / "wf"
    specs = {Stage.INGEST: video_ingest_spec()}
    inputs = Workflow(work, config).resolve_inputs(Stage.INGEST, specs)

    # The ledger as b8814fe wrote it: no interval_s, and the thresholds written out.
    before = {k: given.get(k, v) for k, v in (("blur_threshold", 60.0), ("hamming_threshold", 6))}
    state = json.loads((work / WORKFLOW_STATE_FILE).read_text(encoding="utf-8"))
    del state["config"]["phase3"]["interval_s"]
    state["config"]["phase3"].update(before)
    old_inputs = json.loads(json.dumps(inputs))
    del old_inputs["selection"]["interval_s"]
    old_inputs["selection"].update(before)
    state["stages"]["ingest"] = StageRecord(
        stage=Stage.INGEST,
        status=StageStatus.SUCCEEDED,
        input_fingerprint=fingerprint(old_inputs),
        inputs=old_inputs,
    ).model_dump(mode="json")
    (work / WORKFLOW_STATE_FILE).write_text(json.dumps(state), encoding="utf-8")

    reopened = Workflow(work, config)
    p3 = reopened.config.require_phase3()
    assert (p3.blur_threshold, p3.hamming_threshold, p3.interval_s) == (*read_as, None)
    assert reopened.stale_stages(specs) == [Stage.INGEST]
    if kind == "video360":
        written_out = E2EConfig.from_dict(
            {"phase3": {**block, "blur_threshold": 60.0, "hamming_threshold": 6}}
        )
        if given.get("blur_threshold", 60.0) == 60.0:
            assert Workflow(work, written_out).stale_stages(specs) == [Stage.INGEST]
    with pytest.raises(ContractError, match="different workflow config"):
        Workflow(work, E2EConfig.from_dict({"phase3": {**block, "blur_threshold": 30.0}}))
    if kind == "video":
        with pytest.raises(ContractError, match="different workflow config"):
            Workflow(
                work,
                E2EConfig.from_dict(
                    {"phase3": {**block, "blur_threshold": 60.0, "hamming_threshold": 6}}
                ),
            )


#: (kind, the thresholds a config of this version writes out). The 60.0 and 6 are the defaults
#: before P10-33, which a config copied from that time is the likely one to carry.
WRITTEN_OUT = [
    ("video", {"blur_threshold": 60.0, "hamming_threshold": 6}),
    ("video", {"blur_threshold": 60.0}),
    ("video360", {"blur_threshold": 60.0, "hamming_threshold": 6}),
]


@pytest.mark.parametrize(
    ("kind", "given"),
    WRITTEN_OUT,
    ids=["kind-video-file-60-6", "kind-video-file-60", "video360-60-6"],
)
def test_t50_a_workflow_of_this_version_reads_the_thresholds_its_config_gave(
    tmp_path, monkeypatch, kind, given
):
    """A ledger written by this version stores ``interval_s`` (None when the config left it
    unset), and that key is what tells it from a ledger written before P10-33: its 60.0 and 6
    are what the config gave, not the defaults of that time, and they are read as given. So a
    kind video file whose config writes the old defaults out is refused at INGEST before a frame
    set is written (P10-33 ⑨), not given the window method, and a video360 config that writes
    them out reopens with them and its completed INGEST is not stale. Rule that must make this
    fail: reading every stored 60.0 and 6 as None (``Phase3Inputs.read_stored`` without its
    ``interval_s`` test)."""
    from minegs.e2e.models import WORKFLOW_STATE_FILE, Stage, StageRecord, StageStatus
    from minegs.e2e.phase3 import _video_ingest_run, video_ingest_spec
    from minegs.e2e.runner import E2EConfig, Workflow, fingerprint

    block: dict = {
        "kind": kind,
        "video": str(stand_in_video(tmp_path / "clip.mp4")),
        "dataset": {"dataset_id": "t50"},
        **given,
    }
    config = E2EConfig.from_dict({"phase3": block})
    work = tmp_path / "wf"
    specs = {Stage.INGEST: video_ingest_spec()}
    wf = Workflow(work, config)
    state = json.loads((work / WORKFLOW_STATE_FILE).read_text(encoding="utf-8"))
    assert state["config"]["phase3"]["interval_s"] is None
    want = (given.get("blur_threshold"), given.get("hamming_threshold"))
    p3 = wf.config.require_phase3()
    assert (p3.blur_threshold, p3.hamming_threshold, p3.interval_s) == (*want, None)

    if kind == "video":
        reopened = Workflow(work, config)
        p3 = reopened.config.require_phase3()
        assert (p3.blur_threshold, p3.hamming_threshold) == want
        isolated_path(monkeypatch, tmp_path / "empty_bin")
        with pytest.raises(ContractError, match="not taken for a --kind video file"):
            _video_ingest_run(reopened._context(Stage.INGEST))
        assert not (work / "artifacts" / "frameset").exists()
        return

    inputs = wf.resolve_inputs(Stage.INGEST, specs)
    assert (inputs["selection"]["blur_threshold"], inputs["selection"]["hamming_threshold"]) == want
    wf.state.stages[Stage.INGEST] = StageRecord(
        stage=Stage.INGEST,
        status=StageStatus.SUCCEEDED,
        input_fingerprint=fingerprint(inputs),
        inputs=inputs,
    )
    wf.save()
    reopened = Workflow(work, config)
    p3 = reopened.config.require_phase3()
    assert (p3.blur_threshold, p3.hamming_threshold, p3.interval_s) == (*want, None)
    assert reopened.stale_stages(specs) == []
    # Left unset they are the same 60 and 6: the same settings, and the stored config is read.
    plain = {k: v for k, v in block.items() if k not in given}
    assert Workflow(work, E2EConfig.from_dict({"phase3": plain})).stale_stages(specs) == []


@pytest.mark.parametrize(
    ("first", "then"),
    [({}, {"interval_s": 0.5}), ({"interval_s": 0.5}, {})],
    ids=["unset-then-0.5", "0.5-then-unset"],
)
def test_t50_interval_s_unset_and_written_out_as_its_default_are_the_same_settings(
    tmp_path, first, then
):
    """``interval_s`` left unset is the resolver's ``DEFAULT_INTERVAL_S`` (0.5 s), so a kind
    video workflow created with one and reopened with the other is the same workflow, as a
    threshold input's unset and written-out 60 and 6 are (Phase 10 §12.2, V1 후속 1 12): the
    stored config is the one read, and the completed INGEST is not stale. Another window is
    still another config. Rule that must make this fail: comparing a window-method input's
    ``interval_s`` as written (None against 0.5) in ``Phase3Inputs.same_settings``."""
    from minegs.e2e.models import Stage, StageRecord, StageStatus
    from minegs.e2e.phase3 import video_ingest_spec
    from minegs.e2e.runner import E2EConfig, Workflow, fingerprint

    assert DEFAULT_INTERVAL_S == 0.5
    block: dict = {
        "kind": "video",
        "video": str(stand_in_video(tmp_path / "clip.mp4")),
        "dataset": {"dataset_id": "t50"},
    }
    work = tmp_path / "wf"
    specs = {Stage.INGEST: video_ingest_spec()}
    wf = Workflow(work, E2EConfig.from_dict({"phase3": {**block, **first}}))
    inputs = wf.resolve_inputs(Stage.INGEST, specs)
    wf.state.stages[Stage.INGEST] = StageRecord(
        stage=Stage.INGEST,
        status=StageStatus.SUCCEEDED,
        input_fingerprint=fingerprint(inputs),
        inputs=inputs,
    )
    wf.save()
    reopened = Workflow(work, E2EConfig.from_dict({"phase3": {**block, **then}}))
    assert reopened.config.require_phase3().interval_s == first.get("interval_s")
    assert reopened.stale_stages(specs) == []
    with pytest.raises(ContractError, match="different workflow config"):
        Workflow(work, E2EConfig.from_dict({"phase3": {**block, "interval_s": 1.0}}))
