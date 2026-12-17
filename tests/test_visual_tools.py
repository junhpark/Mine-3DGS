"""Tool probes of the visual path (docs/PHASE9_CONTRACT.md §4.2, §5.9, #20).

``ffmpeg_version_probe`` reads the first line of ``ffmpeg -version``: ``None`` without ffmpeg
on PATH, ``"unknown"`` when it gives no line, never the ``-h`` banner ("Hyper fast Audio and Video
encoder") that ``core.provenance._cli_version`` records. The other probes answer ``None`` when
torch or gsplat is absent and never raise. Every case runs against stand-ins on an isolated
PATH or a stand-in module, so the result does not depend on what the host has installed.
"""

from __future__ import annotations

import importlib.abc
import sys
import types
from importlib import metadata
from pathlib import Path

import pytest
from minegs.visual import tools
from minegs.visual.tools import (
    cuda_gpu_model,
    ffmpeg_version_probe,
    gsplat_version,
    torch_cuda_available,
    torch_version,
)

FAKE_LINE = "ffmpeg version 0.0-minegs-fake Copyright (c) the stand-in"


def _fake_ffmpeg(tmp_path: Path, monkeypatch, body: str) -> Path:
    """An ``ffmpeg`` shell script alone on PATH; it appends its arguments to ``calls.txt``."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "calls.txt"
    script = bin_dir / "ffmpeg"
    script.write_text(
        f"#!/bin/sh\nprintf '%s|' \"$@\" >> '{calls}'\nprintf '\\n' >> '{calls}'\n{body}\n",
        encoding="utf-8",
    )
    script.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    return calls


def test_no_ffmpeg_on_path_is_none(tmp_path, monkeypatch):
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    assert ffmpeg_version_probe() is None


def test_the_first_line_of_ffmpeg_dash_version(tmp_path, monkeypatch):
    calls = _fake_ffmpeg(
        tmp_path, monkeypatch, f"printf '{FAKE_LINE}\\nbuilt with nothing\\nconfiguration: none\\n'"
    )
    assert ffmpeg_version_probe() == FAKE_LINE
    assert calls.read_text(encoding="utf-8") == "-version|\n"  # asked once, with -version only


def test_the_help_banner_is_never_the_version(tmp_path, monkeypatch):
    """V-T28's stand-in: ``--version`` fails and ``-h`` prints the banner; the probe asks neither."""
    calls = _fake_ffmpeg(
        tmp_path,
        monkeypatch,
        'case "$1" in\n'
        "  --version) exit 1 ;;\n"
        "  -h) echo 'Hyper fast Audio and Video encoder'; exit 0 ;;\n"
        f"  -version) echo '{FAKE_LINE}'; exit 0 ;;\n"
        "esac\nexit 2",
    )
    got = ffmpeg_version_probe()
    assert got == FAKE_LINE
    assert "Hyper fast" not in got
    assert calls.read_text(encoding="utf-8") == "-version|\n"


@pytest.mark.parametrize(
    "body",
    [
        f"echo '{FAKE_LINE}'; exit 1",  # a failed probe establishes nothing
        "exit 0",  # no output
        "printf '  \\n\\t\\n'; exit 0",  # blank lines only
        f"echo '{FAKE_LINE}' >&2; exit 0",  # stderr is not the version output
    ],
)
def test_ffmpeg_on_path_without_a_version_line_is_unknown(tmp_path, monkeypatch, body):
    _fake_ffmpeg(tmp_path, monkeypatch, body)
    assert ffmpeg_version_probe() == "unknown"


def test_the_first_non_blank_line_is_taken_and_stripped(tmp_path, monkeypatch):
    _fake_ffmpeg(tmp_path, monkeypatch, f"printf '\\n   \\n  {FAKE_LINE}  \\r\\nsecond\\n'")
    assert ffmpeg_version_probe() == FAKE_LINE


def test_output_that_is_not_utf8_does_not_crash(tmp_path, monkeypatch):
    _fake_ffmpeg(tmp_path, monkeypatch, r"printf 'ffmpeg version \377\376-cp949\n'")
    assert ffmpeg_version_probe() == "ffmpeg version ��-cp949"


def test_a_probe_that_hangs_is_unknown(tmp_path, monkeypatch):
    _fake_ffmpeg(tmp_path, monkeypatch, "while :; do :; done")
    monkeypatch.setattr(tools, "FFMPEG_PROBE_TIMEOUT", 0.5)
    assert ffmpeg_version_probe() == "unknown"


def test_the_probe_timeout_is_thirty_seconds():
    assert tools.FFMPEG_PROBE_TIMEOUT == 30.0


# ---------------------------------------------------------------- torch, gsplat


def _fake_torch(monkeypatch, *, available, name="Stand-in GPU 10GB") -> list[int]:
    asked: list[int] = []

    def is_available() -> bool:
        if isinstance(available, Exception):
            raise available
        return available

    def get_device_name(i: int) -> str:
        asked.append(i)
        if isinstance(name, Exception):
            raise name
        return name

    fake = types.ModuleType("torch")
    fake.cuda = types.SimpleNamespace(is_available=is_available, get_device_name=get_device_name)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "torch", fake)
    return asked


def test_without_torch_the_cuda_answers_are_none(monkeypatch):
    monkeypatch.setitem(sys.modules, "torch", None)  # import torch raises ImportError
    assert torch_cuda_available() is None
    assert cuda_gpu_model() is None


def test_a_torch_whose_import_fails_is_absent(monkeypatch):
    """A broken install (missing CUDA libraries) raises OSError on import: reported as absent."""

    class Broken(importlib.abc.MetaPathFinder):
        def find_spec(self, name, path=None, target=None):
            if name == "torch":
                raise OSError("libcudart.so.12: cannot open shared object file")
            return None

    monkeypatch.delitem(sys.modules, "torch", raising=False)
    monkeypatch.setattr(sys, "meta_path", [Broken(), *sys.meta_path])
    assert torch_cuda_available() is None
    assert cuda_gpu_model() is None


def test_cuda_available_and_the_device_zero_name(monkeypatch):
    asked = _fake_torch(monkeypatch, available=True)
    assert torch_cuda_available() is True
    assert cuda_gpu_model() == "Stand-in GPU 10GB"
    assert asked == [0]


def test_cuda_not_available(monkeypatch):
    asked = _fake_torch(monkeypatch, available=False)
    assert torch_cuda_available() is False
    assert cuda_gpu_model() is None
    assert asked == []


def test_a_cuda_probe_that_raises_is_not_available(monkeypatch):
    _fake_torch(monkeypatch, available=RuntimeError("CUDA driver initialization failed"))
    assert torch_cuda_available() is False
    assert cuda_gpu_model() is None
    _fake_torch(monkeypatch, available=True, name=RuntimeError("no device 0"))
    assert torch_cuda_available() is True
    assert cuda_gpu_model() is None
    _fake_torch(monkeypatch, available=True, name="")
    assert cuda_gpu_model() is None


def _fake_versions(monkeypatch, versions: dict[str, str]) -> None:
    def version(name: str) -> str:
        if name in versions:
            return versions[name]
        raise metadata.PackageNotFoundError(name)

    monkeypatch.setattr(metadata, "version", version)


def test_versions_come_from_distribution_metadata(monkeypatch):
    _fake_versions(monkeypatch, {"gsplat": "1.5.3+pt24cu124", "torch": "2.4.0+cu124"})
    assert gsplat_version() == "1.5.3+pt24cu124"  # as installed, not normalised (§2.4 W1a)
    assert torch_version() == "2.4.0+cu124"


def test_absent_packages_have_no_version(monkeypatch):
    _fake_versions(monkeypatch, {})
    assert gsplat_version() is None
    assert torch_version() is None


def test_the_gsplat_probe_never_imports_gsplat(monkeypatch):
    monkeypatch.setitem(sys.modules, "gsplat", None)  # an import would raise ImportError
    _fake_versions(monkeypatch, {"gsplat": "1.5.3"})
    assert gsplat_version() == "1.5.3"
