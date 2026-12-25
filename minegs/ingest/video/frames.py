"""Frame extraction with ffmpeg (command builder is pure; execution needs ffmpeg on PATH)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from minegs.core.errors import MissingDependencyError


def extract_command(
    video: str | Path,
    out_dir: str | Path,
    fps: float = 2.0,
    pattern: str = "v_%06d.png",
    scale_width: int | None = None,
    start_s: float | None = None,
    duration_s: float | None = None,
) -> list[str]:
    vf = [f"fps={fps}"]
    if scale_width:
        vf.append(f"scale={scale_width}:-2")
    argv = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    if start_s is not None:
        argv += ["-ss", str(start_s)]
    argv += ["-i", str(video)]
    if duration_s is not None:
        argv += ["-t", str(duration_s)]
    argv += ["-vf", ",".join(vf), "-qscale:v", "2", str(Path(out_dir) / pattern)]
    return argv


def extract_frames(video: str | Path, out_dir: str | Path, **kw) -> list[Path]:
    if shutil.which("ffmpeg") is None:
        raise MissingDependencyError(
            "ffmpeg", "video", "frame extraction (system package, not pip)"
        )
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(extract_command(video, out_dir, **kw), check=True)
    return sorted(out_dir.glob("*.png")) + sorted(out_dir.glob("*.jpg"))


def probe_command(video: str | Path) -> list[str]:
    return [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,r_frame_rate,nb_frames,duration",
        "-of",
        "json",
        str(video),
    ]


# ---------------------------------------------------------------- the window method's sample
#
# Phase 10 P10-33 under the PO's Q48 (b) of 2026-12-22: a ``--kind video`` file keeps one frame
# per 0.5 s window, chosen from a fixed 10 per second sample of the same ``fps=`` filter as
# ``extract_command``. The sample is decoded through a pipe and scored in memory, so only the
# frame each window keeps is ever written (Q21 (a)). The functions above are the threshold
# path's and are left exactly as they were.

#: The candidate rate of the window method: a PO constant (Q48 (b), 2026-12-22) beside the
#: window length 0.5 s. It is not a threshold row and not a CLI option.
CANDIDATE_FPS: float = 10.0

#: ``MissingDependencyError``'s arguments when ffmpeg is not on PATH. They are the ones
#: ``extract_frames`` passes, so the window path and the threshold path say the same thing.
FFMPEG_MISSING: tuple[str, str, str] = (
    "ffmpeg",
    "video",
    "frame extraction (system package, not pip)",
)

#: PPM's largest sample value for 8-bit channels; ``-pix_fmt rgb24`` asks ffmpeg for it.
_PPM_MAXVAL = 255
#: A header field longer than this is not a number ffmpeg wrote.
_PPM_TOKEN_LIMIT = 16


def sample_command(
    video: str | Path,
    *,
    fps: float = CANDIDATE_FPS,
    scale_width: int | None = None,
    start_s: float | None = None,
    duration_s: float | None = None,
) -> list[str]:
    """ffmpeg's argv for the window method's sample: the same ``-ss``, ``-t`` and
    ``-vf fps=…[,scale=…:-2]`` as ``extract_command``, written as 8-bit RGB PPM images to
    standard output (``-pix_fmt rgb24 -f image2pipe -c:v ppm pipe:1``) instead of to files.

    ``-pix_fmt rgb24`` matters for a 10-bit video: without it ffmpeg's PPM encoder picks 16-bit
    samples (maxval 65535), which ``iter_samples`` refuses."""
    vf = [f"fps={fps}"]
    if scale_width:
        vf.append(f"scale={scale_width}:-2")
    argv = ["ffmpeg", "-hide_banner", "-loglevel", "error"]
    if start_s is not None:
        argv += ["-ss", str(start_s)]
    argv += ["-i", str(video)]
    if duration_s is not None:
        argv += ["-t", str(duration_s)]
    argv += ["-vf", ",".join(vf), "-pix_fmt", "rgb24", "-f", "image2pipe", "-c:v", "ppm"]
    argv.append("pipe:1")
    return argv


class _StreamEndedError(Exception):
    """End of the pipe inside a PPM image: ffmpeg stopped part-way, or wrote a short image."""


class _NotPpmError(Exception):
    """The bytes on the pipe are not an 8-bit RGB PPM image."""


def _ppm_token(stream, *, first: bool) -> bytes | None:
    """The next whitespace-separated header field. ``None`` only at a clean end of the stream,
    which is legal before the first field of an image and nowhere else."""
    token = b""
    while True:
        c = stream.read(1)
        if not c:
            if token:
                raise _StreamEndedError
            if first:
                return None
            raise _StreamEndedError
        if c.isspace():
            if token:
                return token
            continue
        if c == b"#":
            raise _NotPpmError("a comment in the header, which ffmpeg does not write")
        token += c
        if len(token) > _PPM_TOKEN_LIMIT:
            raise _NotPpmError(f"a header field longer than {_PPM_TOKEN_LIMIT} bytes")


def _ppm_number(stream, what: str) -> int:
    token = _ppm_token(stream, first=False)
    assert token is not None
    if not token.isdigit():
        raise _NotPpmError(f"its {what} is {token[:_PPM_TOKEN_LIMIT]!r}, not a number")
    return int(token)


def _ppm_header(stream) -> tuple[int, int] | None:
    """``(width, height)`` of the next image, or ``None`` at a clean end of the stream.

    The header is ``P6 <width> <height> <maxval>`` and one whitespace byte. The maxval must be
    255 (8-bit RGB): a fixed byte count is never read without that check, because a 16-bit
    image read as 8-bit would be scored as a different picture."""
    magic = _ppm_token(stream, first=True)
    if magic is None:
        return None
    if magic != b"P6":
        raise _NotPpmError(f"it starts with {magic[:8]!r}, not b'P6'")
    width = _ppm_number(stream, "width")
    height = _ppm_number(stream, "height")
    maxval = _ppm_number(stream, "maxval")
    if width <= 0 or height <= 0:
        raise _NotPpmError(f"its size is {width}x{height}")
    if maxval != _PPM_MAXVAL:
        raise _NotPpmError(
            f"its maxval is {maxval}, not {_PPM_MAXVAL}: it is not 8-bit RGB, and the window "
            "method scores 8-bit RGB only"
        )
    # _ppm_token consumed the single whitespace byte that ends the header.
    return width, height


#: The most one read of a sample's raster asks for. A header's size is only a promise: asking
#: for all of it at once makes the reader allocate it first, so a header that promises more
#: than memory holds would fail there (MemoryError, OverflowError) and not as a short stream.
_READ_CHUNK = 1 << 20


def _read_exact(stream, size: int) -> bytes:
    chunks: list[bytes] = []
    remaining = size
    while remaining:
        chunk = stream.read(min(remaining, _READ_CHUNK))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def iter_samples(argv: list[str]):
    """Run ``argv`` (``sample_command``'s) and yield each sample as an RGB ``uint8`` array of
    shape ``(height, width, 3)``.

    Read it inside ``with contextlib.closing(iter_samples(argv)) as samples:`` (or
    ``open_samples``). Whatever ends the reading — the end of the stream, an exception in this
    generator or in the code that consumes it, a ``KeyboardInterrupt`` — ffmpeg is then killed
    if it still runs and always waited for, so no decoder outlives the call.

    Fails closed:

    * no ffmpeg on PATH: ``MissingDependencyError`` (exit 4), before anything is started, with
      the same text as ``extract_frames``;
    * ffmpeg exits non-zero (at the end of the stream or inside an image):
      ``subprocess.CalledProcessError``, as ``subprocess.run(check=True)`` raises on the
      threshold path;
    * ffmpeg exits 0 and the stream is short, or the stream is not 8-bit RGB PPM:
      ``ContractError`` (exit 2), never a partial image.
    """
    import numpy as np

    from minegs.core.errors import ContractError

    if shutil.which("ffmpeg") is None:
        raise MissingDependencyError(*FFMPEG_MISSING)
    proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
    try:
        stream = proc.stdout
        assert stream is not None
        index = 0
        while True:
            try:
                header = _ppm_header(stream)
                if header is None:
                    break
                width, height = header
                size = width * height * 3
                raster = _read_exact(stream, size)
                if len(raster) != size:
                    raise _StreamEndedError
            except _StreamEndedError:
                rc = proc.wait()
                if rc != 0:
                    raise subprocess.CalledProcessError(rc, argv) from None
                raise ContractError(
                    f"ffmpeg's 10 per second sample stream ends inside sample {index + 1} "
                    "(a short image), though ffmpeg exited 0; nothing is selected from a "
                    "partial image"
                ) from None
            except _NotPpmError as e:
                proc.kill()
                proc.wait()
                raise ContractError(
                    f"sample {index + 1} of ffmpeg's 10 per second sample stream is not an 8-bit "
                    f"RGB PPM image: {e}"
                ) from None
            yield np.frombuffer(raster, dtype=np.uint8).reshape(height, width, 3)
            index += 1
        rc = proc.wait()
        if rc != 0:
            raise subprocess.CalledProcessError(rc, argv)
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        if proc.stdout is not None:
            proc.stdout.close()


def open_samples(argv: list[str]):
    """``with open_samples(argv) as samples:`` — ``iter_samples`` closed on every exit of the
    block, which kills and waits for ffmpeg if it still runs (``contextlib.closing``)."""
    import contextlib

    return contextlib.closing(iter_samples(argv))
