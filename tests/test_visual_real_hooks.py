"""The visual_real hooks of ``tests/conftest.py`` (docs/PHASE9_CONTRACT.md §5.10; V-T50's gate).

Each case runs a child ``python -m pytest -p no:cacheprovider … tests/test_visual_real.py`` from
the repository root, so ``tests/conftest.py`` and ``pyproject.toml`` load as they do in real use.
The child's PATH is a ``tmp_path`` folder holding only the stand-in ``ffmpeg`` / ``colmap`` a case
installs (``visual_fakes``): what the host has installed never decides a result.

* With ``MINEGS_REQUIRE_VISUAL_REAL=1``, collection fails (exit 4, a usage error naming the
  reason) when ffmpeg or colmap is missing, when the COLMAP banner names no version or one older
  than 4.0.4, or when ``colmap help`` lists no ``global_mapper``; with all of them it collects.
* Without ``-m`` naming ``visual_real`` positively, the visual_real items are deselected (the
  summary says "deselected") and never skipped, whatever the tools.
* ``-m visual_real`` collects both V-T50 items (and, run without the tools, they would fail).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from visual_fakes import (
    COLMAP_391_BANNER,
    COLMAP_404_BANNER,
    fake_colmap_script,
    fake_ffmpeg_script,
    install_fake_tool,
)

ROOT = Path(__file__).resolve().parents[1]
REAL = "tests/test_visual_real.py"
VT50_IDS = (
    f"{REAL}::test_vt50_real_ffmpeg_and_colmap_then_the_library_trains_in_the_same_workdir[video]",
    f"{REAL}::test_vt50_real_ffmpeg_and_colmap_then_the_library_trains_in_the_same_workdir[video360]",
)
COLMAP_403_BANNER = "COLMAP 4.0.3 -- Structure-from-Motion and Multi-View Stereo"
COLMAP_410_BANNER = "COLMAP 4.1.0 -- Structure-from-Motion and Multi-View Stereo"
NO_VERSION_BANNER = "COLMAP -- Structure-from-Motion and Multi-View Stereo"
#: pytest's exit codes: a usage error (``pytest.UsageError`` from a hook), and "no tests ran".
USAGE_ERROR = 4
NO_TESTS_RAN = 5


def _tools(tmp_path: Path, *, ffmpeg: bool, colmap: str | None, global_mapper: bool = True) -> Path:
    """A PATH folder with a stand-in ffmpeg (when *ffmpeg*) and a stand-in colmap whose ``-h``
    banner is *colmap* (when given), listing ``global_mapper`` in ``colmap help`` when asked."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    if ffmpeg:
        install_fake_tool(bin_dir, "ffmpeg", fake_ffmpeg_script([]))
    if colmap is not None:
        script = fake_colmap_script(colmap, has_global_mapper=global_mapper)
        install_fake_tool(bin_dir, "colmap", script)
    return bin_dir


def _pytest(bin_dir: Path, *args: str, require: bool, collect_only: bool = True) -> tuple[int, str]:
    """Run a child pytest on ``tests/test_visual_real.py`` from the repository root with PATH =
    *bin_dir* alone; ``MINEGS_REQUIRE_VISUAL_REAL=1`` when *require*. Returns (exit, output)."""
    assert (ROOT / "tests" / "conftest.py").is_file() and (ROOT / "pyproject.toml").is_file()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("MINEGS_REQUIRE_", "PYTEST_"))}
    env["PATH"] = str(bin_dir)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT), *filter(None, [os.environ.get("PYTHONPATH")])])
    if require:
        env["MINEGS_REQUIRE_VISUAL_REAL"] = "1"
    argv = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"]  # pyproject adds -q
    argv += ["--collect-only"] if collect_only else []
    done = subprocess.run(
        [*argv, *args, REAL],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
    )
    return done.returncode, done.stdout + done.stderr


def _folded(text: str) -> str:
    return " ".join(text.split())


@pytest.mark.parametrize("missing", ["ffmpeg", "colmap"])
def test_a_missing_tool_fails_collection(tmp_path, missing):
    bin_dir = _tools(
        tmp_path,
        ffmpeg=missing != "ffmpeg",
        colmap=None if missing == "colmap" else COLMAP_404_BANNER,
    )
    code, out = _pytest(bin_dir, "-m", "visual_real", require=True)
    assert code == USAGE_ERROR, out
    assert f"MINEGS_REQUIRE_VISUAL_REAL=1 but {missing} is not on PATH" in _folded(out), out
    assert "test_vt50" not in out, out


@pytest.mark.parametrize(
    ("banner", "named"), [(COLMAP_403_BANNER, "4.0.3"), (COLMAP_391_BANNER, "3.9.1")]
)
def test_a_colmap_older_than_4_0_4_fails_collection(tmp_path, banner, named):
    bin_dir = _tools(tmp_path, ffmpeg=True, colmap=banner, global_mapper=True)
    code, out = _pytest(bin_dir, "-m", "visual_real", require=True)
    assert code == USAGE_ERROR, out
    text = _folded(out)
    assert f"colmap is COLMAP {named}, older than 4.0.4" in text, out
    assert "test_vt50" not in out, out


def test_a_colmap_banner_without_a_version_fails_collection(tmp_path):
    bin_dir = _tools(tmp_path, ffmpeg=True, colmap=NO_VERSION_BANNER)
    code, out = _pytest(bin_dir, "-m", "visual_real", require=True)
    assert code == USAGE_ERROR, out
    assert "`colmap -h` names no COLMAP version" in _folded(out), out


def test_a_colmap_without_global_mapper_fails_collection(tmp_path):
    bin_dir = _tools(tmp_path, ffmpeg=True, colmap=COLMAP_404_BANNER, global_mapper=False)
    code, out = _pytest(bin_dir, "-m", "visual_real", require=True)
    assert code == USAGE_ERROR, out
    assert "`colmap help` lists no global_mapper" in _folded(out), out
    assert "test_vt50" not in out, out


@pytest.mark.parametrize("banner", [COLMAP_404_BANNER, COLMAP_410_BANNER])
def test_with_both_tools_collection_goes_ahead(tmp_path, banner):
    """4.0.4 and anything newer passes the hook; the test itself asserts exactly 4.0.4 (§9 (b) 2)."""
    bin_dir = _tools(tmp_path, ffmpeg=True, colmap=banner, global_mapper=True)
    code, out = _pytest(bin_dir, "-m", "visual_real", require=True)
    assert code == 0, out
    for node in VT50_IDS:
        assert node in out, out


@pytest.mark.parametrize("markexpr", [None, "not viz", "not viz and not visual_real"])
def test_visual_real_items_are_deselected_never_skipped(tmp_path, markexpr):
    """A run (not a collection) without the tools and without the variable: nothing runs, the two
    items are counted as deselected, and nothing is skipped."""
    bin_dir = _tools(tmp_path, ffmpeg=False, colmap=None)
    args = () if markexpr is None else ("-m", markexpr)
    code, out = _pytest(bin_dir, *args, require=False, collect_only=False)
    assert code == NO_TESTS_RAN, out
    assert f"{len(VT50_IDS)} deselected" in out, out
    for word in ("skipped", "passed", "failed", "error"):
        assert word not in out.lower(), (word, out)


def test_naming_visual_real_collects_the_vt50_items(tmp_path):
    """``-m visual_real`` without the variable: the items are collected, so run on a machine
    without the tools they fail rather than vanish."""
    bin_dir = _tools(tmp_path, ffmpeg=False, colmap=None)
    code, out = _pytest(bin_dir, "-m", "visual_real", require=False)
    assert code == 0, out
    for node in VT50_IDS:
        assert node in out, out
    assert "deselected" not in out, out
