"""The m1a_360_real hooks of ``tests/conftest.py`` (docs/PHASE10_CONTRACT.md §10.2
G1-M1a-360-real; the precedent is ``tests/test_visual_real_hooks.py``).

Each case runs a child ``python -m pytest -p no:cacheprovider … tests/test_phase10_360_real.py``
from the repository root, so ``tests/conftest.py`` and ``pyproject.toml`` load as they do in real
use. The child's PATH is a ``tmp_path`` folder holding only the stand-in ``colmap`` a case
installs (``visual_fakes``), and the first entry of its PYTHONPATH is a ``tmp_path`` folder with a
stand-in ``cv2`` package (OpenCV 4.11.0 with ``aruco``, another version, one without ``aruco``, or
one that fails to import): what the host has installed never decides a result.

* With ``MINEGS_REQUIRE_M1A_360_REAL=1``, collection fails (exit 4, a usage error naming the
  reason) when colmap is missing, its banner names no version or one that is not 4.0.4 (older or
  newer), ``colmap help`` lists no ``global_mapper``, or OpenCV fails the M1a gate; with all of
  them it collects.
* Without ``-m`` naming ``m1a_360_real`` positively the item is deselected (the summary says
  "deselected") and never skipped, whatever the tools: also under the core job's
  ``-m "not viz and not visual_real"`` and the visual-real job's ``-m visual_real``.
* ``-m m1a_360_real`` collects the item (run without the tools, it would fail).
* Without the variable, collection never imports cv2 (a stand-in that raises on import stays
  unimported).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from visual_fakes import COLMAP_391_BANNER, COLMAP_404_BANNER, fake_colmap_script, install_fake_tool

ROOT = Path(__file__).resolve().parents[1]
REAL = "tests/test_phase10_360_real.py"
ITEM = f"{REAL}::test_g1_m1a_360_real"
COLMAP_403_BANNER = "COLMAP 4.0.3 -- Structure-from-Motion and Multi-View Stereo"
COLMAP_410_BANNER = "COLMAP 4.1.0 -- Structure-from-Motion and Multi-View Stereo"
NO_VERSION_BANNER = "COLMAP -- Structure-from-Motion and Multi-View Stereo"
#: pytest's exit codes: a usage error (``pytest.UsageError`` from a hook), and "no tests ran".
USAGE_ERROR = 4
NO_TESTS_RAN = 5
#: Stand-in ``cv2`` packages: the source of ``cv2/__init__.py``.
CV2_411 = '__version__ = "4.11.0"\naruco = object()\n'
CV2_410 = '__version__ = "4.10.0"\naruco = object()\n'
CV2_NO_ARUCO = '__version__ = "4.11.0"\n'
CV2_BROKEN = 'raise ImportError("stand-in: no OpenCV here")\n'
#: A stand-in that must never be imported: it leaves a mark and fails.
CV2_TRIPWIRE = (
    "import os, pathlib\n"
    'pathlib.Path(os.environ["CV2_TRIPWIRE"]).write_text("imported", encoding="utf-8")\n'
    'raise ImportError("stand-in: cv2 was imported")\n'
)


def _tools(tmp_path: Path, *, colmap: str | None, global_mapper: bool = True) -> Path:
    """A PATH folder with a stand-in colmap whose ``-h`` banner is *colmap* (when given)."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    if colmap is not None:
        install_fake_tool(
            bin_dir, "colmap", fake_colmap_script(colmap, has_global_mapper=global_mapper)
        )
    return bin_dir


def _cv2(tmp_path: Path, source: str) -> Path:
    """A folder holding a stand-in ``cv2`` package with *source* as its ``__init__.py``."""
    pkg = tmp_path / "cv2_stand_in" / "cv2"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(source, encoding="utf-8")
    return pkg.parent


def _pytest(
    bin_dir: Path,
    cv2_dir: Path,
    *args: str,
    require: bool,
    collect_only: bool = True,
    extra_env: dict[str, str] | None = None,
) -> tuple[int, str]:
    """Run a child pytest on ``tests/test_phase10_360_real.py`` from the repository root with
    PATH = *bin_dir* alone and *cv2_dir* first on PYTHONPATH; ``MINEGS_REQUIRE_M1A_360_REAL=1``
    when *require*. Returns (exit, output)."""
    assert (ROOT / "tests" / "conftest.py").is_file() and (ROOT / "pyproject.toml").is_file()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("MINEGS_REQUIRE_", "PYTEST_"))}
    env["PATH"] = str(bin_dir)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    outer = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    env["PYTHONPATH"] = os.pathsep.join([str(cv2_dir), str(ROOT), *outer])
    env.update(extra_env or {})
    if require:
        env["MINEGS_REQUIRE_M1A_360_REAL"] = "1"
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


def test_a_missing_colmap_fails_collection(tmp_path):
    code, out = _pytest(
        _tools(tmp_path, colmap=None), _cv2(tmp_path, CV2_411), "-m", "m1a_360_real", require=True
    )
    assert code == USAGE_ERROR, out
    assert "MINEGS_REQUIRE_M1A_360_REAL=1 but colmap is not on PATH" in _folded(out), out
    assert "test_g1_m1a_360_real" not in out, out


@pytest.mark.parametrize(
    ("banner", "named"),
    [(COLMAP_403_BANNER, "4.0.3"), (COLMAP_391_BANNER, "3.9.1"), (COLMAP_410_BANNER, "4.1.0")],
)
def test_a_colmap_that_is_not_4_0_4_fails_collection(tmp_path, banner, named):
    """Older and newer alike: G1-M1a-360-real is pinned to the Phase 9 V1 job's 4.0.4."""
    code, out = _pytest(
        _tools(tmp_path, colmap=banner), _cv2(tmp_path, CV2_411), "-m", "m1a_360_real", require=True
    )
    assert code == USAGE_ERROR, out
    assert f"colmap is COLMAP {named}, not 4.0.4" in _folded(out), out
    assert "test_g1_m1a_360_real" not in out, out


def test_a_colmap_banner_without_a_version_fails_collection(tmp_path):
    code, out = _pytest(
        _tools(tmp_path, colmap=NO_VERSION_BANNER),
        _cv2(tmp_path, CV2_411),
        "-m",
        "m1a_360_real",
        require=True,
    )
    assert code == USAGE_ERROR, out
    assert "`colmap -h` names no COLMAP version" in _folded(out), out


def test_a_colmap_without_global_mapper_fails_collection(tmp_path):
    code, out = _pytest(
        _tools(tmp_path, colmap=COLMAP_404_BANNER, global_mapper=False),
        _cv2(tmp_path, CV2_411),
        "-m",
        "m1a_360_real",
        require=True,
    )
    assert code == USAGE_ERROR, out
    assert "`colmap help` lists no global_mapper" in _folded(out), out


@pytest.mark.parametrize(
    ("source", "named"),
    [
        (CV2_BROKEN, "cv2 could not be imported: ImportError"),
        (CV2_410, "found cv2 '4.10.0'"),
        (CV2_NO_ARUCO, "has no aruco module"),
    ],
)
def test_an_opencv_outside_the_m1a_gate_fails_collection(tmp_path, source, named):
    code, out = _pytest(
        _tools(tmp_path, colmap=COLMAP_404_BANNER),
        _cv2(tmp_path, source),
        "-m",
        "m1a_360_real",
        require=True,
    )
    assert code == USAGE_ERROR, out
    text = _folded(out)
    assert "MINEGS_REQUIRE_M1A_360_REAL=1 but" in text and named in text, out
    assert "minegs[tags]" in text, out
    assert "test_g1_m1a_360_real" not in out, out


def test_with_colmap_4_0_4_and_opencv_4_11_collection_goes_ahead(tmp_path):
    code, out = _pytest(
        _tools(tmp_path, colmap=COLMAP_404_BANNER),
        _cv2(tmp_path, CV2_411),
        "-m",
        "m1a_360_real",
        require=True,
    )
    assert code == 0, out
    assert ITEM in out, out


@pytest.mark.parametrize(
    "markexpr", [None, "not viz", "not viz and not visual_real", "visual_real", "not m1a_360_real"]
)
def test_the_item_is_deselected_never_skipped(tmp_path, markexpr):
    """A run (not a collection) without the tools and without the variable: nothing runs, the
    item is counted as deselected, and nothing is skipped (the core job's and the visual-real
    job's expressions included)."""
    args = () if markexpr is None else ("-m", markexpr)
    code, out = _pytest(
        _tools(tmp_path, colmap=None),
        _cv2(tmp_path, CV2_BROKEN),
        *args,
        require=False,
        collect_only=False,
    )
    assert code == NO_TESTS_RAN, out
    assert "1 deselected" in out, out
    for word in ("skipped", "passed", "failed", "error"):
        assert word not in out.lower(), (word, out)


def test_naming_m1a_360_real_collects_the_item(tmp_path):
    """``-m m1a_360_real`` without the variable: the item is collected, so run on a machine
    without the tools it fails rather than vanishes."""
    code, out = _pytest(
        _tools(tmp_path, colmap=None),
        _cv2(tmp_path, CV2_BROKEN),
        "-m",
        "m1a_360_real",
        require=False,
    )
    assert code == 0, out
    assert ITEM in out, out
    assert "deselected" not in out, out


def test_without_the_variable_collection_never_imports_cv2(tmp_path):
    mark = tmp_path / "cv2_was_imported"
    code, out = _pytest(
        _tools(tmp_path, colmap=None),
        _cv2(tmp_path, CV2_TRIPWIRE),
        "-m",
        "m1a_360_real",
        require=False,
        extra_env={"CV2_TRIPWIRE": str(mark)},
    )
    assert code == 0, out
    assert ITEM in out, out
    assert not mark.exists(), out
