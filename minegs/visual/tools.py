"""What the machine says about the tools a visual run used (docs/PHASE9_CONTRACT.md §4.2, §5.9).

Best-effort probes that never raise: each answers ``None`` when the tool or package is absent,
so the record says "not there" instead of guessing. They describe; the decisions built on them
(``NoGpuError`` when CUDA is not available, ``real_training_execution``) are made by their
callers.

``ffmpeg_version_probe`` exists because the shared ``core.provenance._cli_version("ffmpeg")``
records ``"Hyper fast Audio and Video encoder"`` (ffmpeg rejects ``--version`` and prints its
banner for ``-h``). Changing that shared function would change every record's
``tool_versions`` bytes, so the visual path reads ``ffmpeg -version`` itself and passes the
result to ``stamp(tools={"ffmpeg": …})`` (§5.9, #20).
"""

from __future__ import annotations

import shutil
import subprocess
from importlib import metadata

#: Seconds ``ffmpeg -version`` may take before the probe gives up.
FFMPEG_PROBE_TIMEOUT = 30.0
#: ``ffmpeg_version_probe`` when ffmpeg is on PATH but ``-version`` gave no line.
UNKNOWN = "unknown"


def ffmpeg_version_probe() -> str | None:
    """The first line of ``ffmpeg -version`` (§5.9).

    ``None`` when no ``ffmpeg`` is on PATH; ``"unknown"`` when one is but ``-version`` exits
    non-zero, times out or prints no line on stdout; otherwise the first non-blank stdout line,
    stripped (for example ``"ffmpeg version 6.1.1-3ubuntu5 Copyright (c) 2000-2023 the FFmpeg
    developers"``). Output that is not UTF-8 is decoded with replacement characters.
    """
    exe = shutil.which("ffmpeg")
    if exe is None:
        return None
    try:
        out = subprocess.run(
            [exe, "-version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=FFMPEG_PROBE_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return UNKNOWN
    if out.returncode != 0:
        return UNKNOWN
    line = next((ln.strip() for ln in (out.stdout or "").splitlines() if ln.strip()), "")
    return line or UNKNOWN


def torch_cuda_available() -> bool | None:
    """``torch.cuda.is_available()``; ``None`` when torch cannot be imported.

    A ``torch.cuda`` that raises is reported as not available: the question is whether the
    trainer could use a CUDA device, and it could not.
    """
    try:
        import torch
    except Exception:  # absent, or an install whose import fails (missing native libraries)
        return None
    try:
        return bool(torch.cuda.is_available())
    except Exception:
        return False


def cuda_gpu_model() -> str | None:
    """The name of CUDA device 0 as torch sees it, or ``None`` (no torch, no CUDA, an error).

    Device 0 of this process is the first entry of its ``CUDA_VISIBLE_DEVICES``, which is the
    one device the trainer is given.
    """
    try:
        import torch

        if not torch.cuda.is_available():
            return None
        name = torch.cuda.get_device_name(0)
    except Exception:
        return None
    return name if isinstance(name, str) and name else None


def _dist_version(name: str) -> str | None:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def gsplat_version() -> str | None:
    """The installed gsplat distribution's version (``importlib.metadata``), or ``None``.

    Read from metadata so the probe never imports gsplat (whose CUDA code may compile on first
    use). A release wheel reports ``1.5.3+pt…``, which is not ``PINNED_GSPLAT`` (§2.4 W1a).
    """
    return _dist_version("gsplat")


def torch_version() -> str | None:
    """The installed torch distribution's version (``importlib.metadata``), or ``None``."""
    return _dist_version("torch")


__all__ = [
    "FFMPEG_PROBE_TIMEOUT",
    "UNKNOWN",
    "cuda_gpu_model",
    "ffmpeg_version_probe",
    "gsplat_version",
    "torch_cuda_available",
    "torch_version",
]
