from __future__ import annotations

import re

import numpy as np
import pytest
from minegs.core.synthetic import SyntheticResult, SyntheticSpec, generate

from e57_fakes import FakeHeader, FakeNode, install_fake_pye57


def pytest_configure(config):
    """``MINEGS_REQUIRE_VIZ=1`` (the CI viz job): viser must import, or collection fails (no skip)."""
    import os

    if os.environ.get("MINEGS_REQUIRE_VIZ") == "1":
        try:
            import viser  # noqa: F401
        except ImportError as e:
            raise pytest.UsageError(
                "MINEGS_REQUIRE_VIZ=1 but viser is not importable; install minegs[viz]"
            ) from e


def pytest_collection_modifyitems(config, items):
    """A billable live test runs only when the marker is asked for by name (Phase 6 §7).

    ``MINEGS_RUNPOD_LIVE=1`` alone never starts one: without ``-m runpod_live`` (and not
    ``not runpod_live``) every ``runpod_live`` item is skipped here, whatever its own guards say.
    """
    expr = config.getoption("markexpr") or ""
    asked = re.search(r"\brunpod_live\b", expr) and not re.search(r"\bnot\s+runpod_live\b", expr)
    if asked:
        return
    skip = pytest.mark.skip(
        reason="billable: runs only with -m runpod_live and MINEGS_RUNPOD_LIVE=1"
    )
    for item in items:
        if item.get_closest_marker("runpod_live") is not None:
            item.add_marker(skip)


# ---------------------------------------------------------------- Phase 9: visual_real
#
# docs/PHASE9_CONTRACT.md §5.10: the visual_real tests (V-T50, tests/test_visual_real.py) run the
# real ffmpeg and COLMAP 4.0.4. They are deselected (never skipped) unless the marker expression
# names visual_real positively, so the developer command ``pytest -m "not viz"`` stays honest on
# a machine without COLMAP; asked for, a missing tool fails. With MINEGS_REQUIRE_VISUAL_REAL=1
# (the CI visual-real job) a missing or older tool fails collection before any test runs. These
# two hook implementations sit beside the ones above, which they do not change.

#: The COLMAP the visual-real job pins (#10) and how its ``-h`` banner names a version.
_VISUAL_REAL_COLMAP = (4, 0, 4)
_COLMAP_BANNER = re.compile(r"COLMAP\s+v?(\d+)\.(\d+)(?:\.(\d+))?")
_TOOL_TIMEOUT_S = 120


def _names_visual_real(expr: str) -> bool:
    """Whether a ``-m`` expression names visual_real other than as ``not visual_real``."""
    return bool(re.search(r"\bvisual_real\b", expr)) and not re.search(
        r"\bnot\s+visual_real\b", expr
    )


@pytest.hookimpl(specname="pytest_collection_modifyitems")
def pytest_collection_modifyitems_visual_real(config, items):
    """Deselect every visual_real item unless ``-m`` names the marker positively (§5.10)."""
    if _names_visual_real(config.getoption("markexpr") or ""):
        return
    keep, drop = [], []
    for item in items:
        (drop if item.get_closest_marker("visual_real") is not None else keep).append(item)
    if drop:
        config.hook.pytest_deselected(items=drop)
        items[:] = keep


def _visual_real_tool_output(argv: list[str]) -> str:
    import subprocess

    try:
        done = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=_TOOL_TIMEOUT_S,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise pytest.UsageError(
            f"MINEGS_REQUIRE_VISUAL_REAL=1 but {' '.join(argv)} could not run ({e})"
        ) from e
    return done.stdout + done.stderr


@pytest.hookimpl(specname="pytest_configure")
def pytest_configure_visual_real(config):
    """``MINEGS_REQUIRE_VISUAL_REAL=1`` (the CI visual-real job): ffmpeg and colmap on PATH, a
    COLMAP banner of at least 4.0.4 and a ``global_mapper`` command, or collection fails (no
    skip, no silent fallback to another mapper; §5.10, §9 (b) 7)."""
    import os
    import shutil

    if os.environ.get("MINEGS_REQUIRE_VISUAL_REAL") != "1":
        return
    for tool in ("ffmpeg", "colmap"):
        if shutil.which(tool) is None:
            raise pytest.UsageError(f"MINEGS_REQUIRE_VISUAL_REAL=1 but {tool} is not on PATH")
    colmap = shutil.which("colmap")
    banner = _visual_real_tool_output([colmap, "-h"])
    m = _COLMAP_BANNER.search(banner)
    if m is None:
        first = next((ln.strip() for ln in banner.splitlines() if ln.strip()), "")
        raise pytest.UsageError(
            "MINEGS_REQUIRE_VISUAL_REAL=1 but `colmap -h` names no COLMAP version "
            f"(first line {first!r}); the visual-real job needs COLMAP 4.0.4"
        )
    version = tuple(int(g or 0) for g in m.groups())
    if version < _VISUAL_REAL_COLMAP:
        pinned = ".".join(map(str, _VISUAL_REAL_COLMAP))
        raise pytest.UsageError(
            f"MINEGS_REQUIRE_VISUAL_REAL=1 but colmap is COLMAP {'.'.join(map(str, version))}, "
            f"older than {pinned}; the visual-real job needs COLMAP {pinned}"
        )
    commands = _visual_real_tool_output([colmap, "help"])
    if not re.search(r"^\s*global_mapper\s*$", commands, flags=re.MULTILINE):
        raise pytest.UsageError(
            "MINEGS_REQUIRE_VISUAL_REAL=1 but `colmap help` lists no global_mapper; the "
            "visual path never falls back to another mapper"
        )


@pytest.fixture(scope="session")
def synthetic(tmp_path_factory: pytest.TempPathFactory) -> SyntheticResult:
    """One small synthetic tunnel shared by the session (Phase 0A gate fixture)."""
    root = tmp_path_factory.mktemp("syn")
    return generate(
        root, SyntheticSpec(length_m=90.0, station_spacing_m=15.0, image_size=48, points_per_m=1500)
    )


@pytest.fixture
def rng() -> np.random.Generator:
    return np.random.default_rng(42)


@pytest.fixture
def fake_e57(tmp_path, monkeypatch):
    """Install a fake pye57 whose E57 class is built from the headers a test supplies.

    Returns an installer: ``path, opened = fake_e57(headers, root=..., name=...)``. Because
    every reader opens files through ``_nodes.open_e57``, one install covers the inventory,
    the mapper and the extractor alike.
    """

    def install(headers: list[FakeHeader], root: FakeNode | None = None, name: str = "f.e57"):
        return install_fake_pye57(monkeypatch, tmp_path, headers, root, name)

    return install


# ---------------------------------------------------------------- Phase 0C fixtures


@pytest.fixture(scope="session")
def staging_small(tmp_path_factory: pytest.TempPathFactory):
    """A small synthetic Phase 0B.3 staging tree (pinhole cube faces, Matterport-like axes)."""
    from minegs.core.synthetic_staging import StagingSpec, generate_staging

    root = tmp_path_factory.mktemp("stg")
    return generate_staging(
        root,
        StagingSpec(length_m=60.0, station_spacing_m=12.0, points_per_m=3000, image_size=64),
    )


@pytest.fixture(scope="session")
def calibration_small(staging_small):
    from minegs.dataset.calibrate import calibrate_camera_convention
    from minegs.dataset.staging_input import load_staging

    cal = calibrate_camera_convention(load_staging(staging_small.staging_dir))
    path = staging_small.root / "camera_convention.json"
    cal.save(path)
    return cal, path


@pytest.fixture(scope="session")
def build_config_small(staging_small, calibration_small):
    """Identity SOURCE→TLS, design centerline, every-3rd test station, one holdout range."""
    from minegs.dataset.build_config import DatasetBuildConfig

    _, conv_path = calibration_small
    cl_path = staging_small.root / "centerline_source.csv"
    staging_small.centerline_source.to_csv(cl_path)
    return DatasetBuildConfig.model_validate(
        {
            "dataset_id": "syn_0c_small",
            "source_frame": {"mode": "explicit_identity", "note": "synthetic survey frame"},
            "camera": {"mode": "e57_pinhole", "convention_file": str(conv_path)},
            "split": {"test_every": 3},
            "centerline": {"file": str(cl_path), "frame": "SOURCE"},
            "geometry_holdout": {"ranges_m": [[20.0, 26.0]]},
            "initialization": {"voxel_m": 0.05, "max_points": 120_000, "sparse_max_points": 20_000},
            "capture_epoch": {"id": "ep1"},
        }
    )


@pytest.fixture(scope="session")
def dataset_small(staging_small, build_config_small, tmp_path_factory):
    from minegs.dataset.materialize import build_dataset

    out = tmp_path_factory.mktemp("ds") / "dataset"
    return build_dataset(staging_small.staging_dir, out, build_config_small)


@pytest.fixture(scope="session")
def golden_gate_small(dataset_small, staging_small, tmp_path_factory):
    from minegs.dataset.golden_gate import run_golden_gate

    out = tmp_path_factory.mktemp("gg")
    return run_golden_gate(dataset_small.dataset_dir, staging_small.staging_dir, out), out


@pytest.fixture
def pod_env(tmp_path, monkeypatch):
    """Phase 6: a temp network volume, a fake provider, a trainer stand-in (tests/phase6_fakes)."""
    from phase6_fakes import make_pod_env

    return make_pod_env(tmp_path, monkeypatch)


# ---------------------------------------------------------------- Phase 10 M1a: m1a_360_real
#
# docs/PHASE10_CONTRACT.md §10.2 G1-M1a-360-real (tests/test_phase10_360_real.py) runs the real
# COLMAP 4.0.4 (CPU) in its own CI job (m1a-360-real, §14.1). The same rule as visual_real above,
# whose hooks this section leaves as they are: the m1a_360_real items are deselected (never
# skipped) unless the marker expression names m1a_360_real positively, so ``pytest -m "not viz
# and not visual_real"`` (the core job) and ``pytest -m visual_real`` never run them; asked for,
# a missing tool fails. With MINEGS_REQUIRE_M1A_360_REAL=1 (the m1a-360-real job) collection
# fails before any test runs when colmap is missing, is not exactly COLMAP 4.0.4 or lists no
# global_mapper, or when OpenCV fails the M1a gate (minegs[tags]: [4.11, 4.12) with cv2.aruco).
# OpenCV is imported only when that variable is set.

#: The COLMAP G1-M1a-360-real is pinned to (the Phase 9 V1 job's build, §10.2).
_M1A_360_REAL_COLMAP = (4, 0, 4)


def _names_m1a_360_real(expr: str) -> bool:
    """Whether a ``-m`` expression names m1a_360_real other than as ``not m1a_360_real``."""
    return bool(re.search(r"\bm1a_360_real\b", expr)) and not re.search(
        r"\bnot\s+m1a_360_real\b", expr
    )


@pytest.hookimpl(specname="pytest_collection_modifyitems")
def pytest_collection_modifyitems_m1a_360_real(config, items):
    """Deselect every m1a_360_real item unless ``-m`` names the marker positively."""
    if _names_m1a_360_real(config.getoption("markexpr") or ""):
        return
    keep, drop = [], []
    for item in items:
        (drop if item.get_closest_marker("m1a_360_real") is not None else keep).append(item)
    if drop:
        config.hook.pytest_deselected(items=drop)
        items[:] = keep


def _m1a_360_real_tool_output(argv: list[str]) -> str:
    import subprocess

    try:
        done = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=_TOOL_TIMEOUT_S,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise pytest.UsageError(
            f"MINEGS_REQUIRE_M1A_360_REAL=1 but {' '.join(argv)} could not run ({e})"
        ) from e
    return done.stdout + done.stderr


@pytest.hookimpl(specname="pytest_configure")
def pytest_configure_m1a_360_real(config):
    """``MINEGS_REQUIRE_M1A_360_REAL=1`` (the CI m1a-360-real job): colmap on PATH with a
    COLMAP 4.0.4 banner and a ``global_mapper`` command, and OpenCV through the M1a gate, or
    collection fails (no skip, no other COLMAP; docs/PHASE10_CONTRACT.md §10.2)."""
    import os
    import shutil

    if os.environ.get("MINEGS_REQUIRE_M1A_360_REAL") != "1":
        return
    colmap = shutil.which("colmap")
    if colmap is None:
        raise pytest.UsageError("MINEGS_REQUIRE_M1A_360_REAL=1 but colmap is not on PATH")
    banner = _m1a_360_real_tool_output([colmap, "-h"])
    m = _COLMAP_BANNER.search(banner)
    pinned = ".".join(map(str, _M1A_360_REAL_COLMAP))
    if m is None:
        first = next((ln.strip() for ln in banner.splitlines() if ln.strip()), "")
        raise pytest.UsageError(
            "MINEGS_REQUIRE_M1A_360_REAL=1 but `colmap -h` names no COLMAP version "
            f"(first line {first!r}); G1-M1a-360-real needs COLMAP {pinned}"
        )
    version = tuple(int(g or 0) for g in m.groups())
    if version != _M1A_360_REAL_COLMAP:
        raise pytest.UsageError(
            f"MINEGS_REQUIRE_M1A_360_REAL=1 but colmap is COLMAP {'.'.join(map(str, version))}, "
            f"not {pinned}; G1-M1a-360-real is pinned to COLMAP {pinned}"
        )
    commands = _m1a_360_real_tool_output([colmap, "help"])
    if not re.search(r"^\s*global_mapper\s*$", commands, flags=re.MULTILINE):
        raise pytest.UsageError(
            "MINEGS_REQUIRE_M1A_360_REAL=1 but `colmap help` lists no global_mapper; the "
            "SfM of G1-M1a-360-real is the global mapper"
        )
    from minegs.core.errors import MissingDependencyError
    from minegs.tags.cv2gate import require_cv2

    try:
        require_cv2()
    except MissingDependencyError as e:
        raise pytest.UsageError(f"MINEGS_REQUIRE_M1A_360_REAL=1 but {e}") from e
