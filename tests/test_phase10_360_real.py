"""G1-M1a-360-real (m1a_360_real): the real COLMAP 4.0.4 (CPU) on a synthetic 360 ring set, then
the M1a 360 preconditions (docs/PHASE10_CONTRACT.md §10.2 ``:2498-2501``, §13.6 "TH10" ``:3262``).

Marker ``m1a_360_real``: this test runs in the CI ``m1a-360-real`` job
(``MINEGS_REQUIRE_M1A_360_REAL=1 pytest -m m1a_360_real``). ``tests/conftest.py`` deselects it
unless the marker expression names ``m1a_360_real`` positively, and with
``MINEGS_REQUIRE_M1A_360_REAL=1`` fails collection when colmap is missing, is not exactly COLMAP
4.0.4 or lists no ``global_mapper``, or when OpenCV is outside [4.11, 4.12). Nothing here is ever
skipped: a tool that is not there fails the test.

The set: 30 panoramas of the Phase 9 V-T50 room (``tests/visual_scene.py``, used unmodified: its
GPano renders on ``pano_path(30)``), written as a **folder** of PNG files, and the Phase 3 CLI path
of Q5/Q51 with the crop-rig names (P10-14 (b)), each command a child process as a user runs it:

1. ``minegs ingest video frameset PANOS FS --kind video360 --hamming -1 --blur 0 --size 400`` with
   the Theta preset convention (``minegs.visual.theta.THETA_PRESET``: the convention the V-T50
   room's GPano panoramas match), the default ring (8 yaws, FOV 90°, pitch 0): 240 crops 400².
2. ``minegs ingest video sfm FS SFM --fix-intrinsics --no-gpu`` (real COLMAP, global mapper).
3. ``minegs ingest tags detect FS --family tag36h11 --out-root DET`` (OpenCV; the room has no tag,
   so the record holds no detection).
4. ``minegs ingest tags triangulate DET --sfm SFM --out-root TAGS``.

What is asserted (structural only; no accuracy tolerance, critic should 6, COORD E-g):

* the test itself reads ``frames.txt`` and ``images.txt`` of the model: 30 rig frames, each of
  size 8, each the 8 crops of one panorama, the 30 panoramas all present;
* the SfM is real, by COLMAP exactly 4.0.4, with ``--fix-intrinsics``;
* TH7: every ``k_check`` value of the record is exactly 0 (K exactly equal);
* the TH7–TH10 line (Q51) is the first line triangulate prints, and the 360 preconditions pass
  (exit 0, verdict ``pass``, ``preconditions.360.verdict == "pass"``);
* ``rot_disagreement_deg`` {p50, p95, max} is recorded, with the TH8 and TH9 values: recorded,
  printed in the numbers line, never judged by a new tolerance (``:3262``);
* P10-36: COLMAP kept the relation between the crops of a panorama (``rig_relation.verdict
  "unchanged"``), ``rig_configurator`` and then ``bundle_adjuster`` ran next after
  ``global_mapper``, and both ``free_ba`` values are recorded, never judged.

**STOP** (report; never a tolerance, never a threshold change): rig frames not of size 8, K not
exactly equal, TH8, TH9 or TH10 refusing on real COLMAP 4.0.4, or a relation that is not
``unchanged`` (S11: the SfM step then exits 2). The failure message says so and carries every
number. Every check is computed before any is asserted.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import minegs
import pytest
from PIL import Image

import visual_scene

pytestmark = pytest.mark.m1a_360_real

N_PANO = 30
CROPS_PER_PANO = 8
CROP_SIZE = 400
PINNED_COLMAP = (4, 0, 4)
COLMAP_BANNER_RE = re.compile(r"COLMAP\s+v?(\d+)\.(\d+)(?:\.(\d+))?")
#: Seconds one command may take (the SfM of 240 crops on a CPU runner: minutes in practice).
CLI_TIMEOUT = 3600.0
#: The Q51 line (``minegs.tags.rig360``), as ``tests/test_phase10_rig360.py`` reads it.
LINE = re.compile(
    r"360 preconditions \(TH7-TH10\): TH7 max \|K/K_crop - 1\| (?P<th7>\S+) \(limit 1e-06\); "
    r"TH8 min view completeness (?P<th8>\S+) \(limit 0\.9\); TH9 max panorama centre spread "
    r"(?P<th9>\S+) \(limit 0\.05\); TH10 rot_disagreement_deg p50 (?P<p50>\S+) p95 (?P<p95>\S+) "
    r"max (?P<max>\S+) \(limit 0\.5\); registered (?P<n_reg>\d+)/(?P<n_crops>\d+) crops, "
    r"(?P<n_par_reg>\d+)/(?P<n_par>\d+) panoramas; (?P<verdict>pass|refused)"
)
STOP = (
    "STOP (docs/PHASE10_CONTRACT.md §10.2 G1-M1a-360-real on real COLMAP 4.0.4; report, never a "
    "tolerance, never a threshold change)"
)


def _child_env() -> dict[str, str]:
    """The CLI children import the same minegs tree as this test run."""
    root = str(Path(minegs.__file__).resolve().parents[1])
    path = [root, *filter(None, [os.environ.get("PYTHONPATH")])]
    return {**os.environ, "PYTHONPATH": os.pathsep.join(path), "PYTHONDONTWRITEBYTECODE": "1"}


def minegs_cli(*argv: str | Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "minegs.cli.main", *map(str, argv)],
        env=_child_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=CLI_TIMEOUT,
        check=False,
    )


def write_panoramas(folder: Path) -> list[str]:
    """The 30 V-T50 room panoramas (GPano, 2048 × 1024) as ``pano_<k>.png``."""
    folder.mkdir(parents=True)
    centres, headings = visual_scene.pano_path(N_PANO)
    names = []
    for k, (c, heading) in enumerate(zip(centres, headings, strict=True)):
        name = f"pano_{k:03d}.png"
        Image.fromarray(visual_scene.render_pano(c, float(heading))).save(folder / name)
        names.append(name)
    return names


def read_text_images(model_dir: Path) -> dict[int, str]:
    """``images.txt``: image id → name (COLMAP's ``ReadImagesText``: after each image line the
    next line is its POINTS2D, which may be empty)."""
    out: dict[int, str] = {}
    lines = (model_dir / "images.txt").read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line or line.startswith("#"):
            continue
        tok = line.split(maxsplit=9)
        out[int(tok[0])] = tok[9]
        i += 1  # POINTS2D
    return out


def read_text_frames(model_dir: Path) -> list[list[int]]:
    """``frames.txt``: per frame the image (data) ids of its camera sensors."""
    frames = []
    for raw in (model_dir / "frames.txt").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        tok = line.split()
        n = int(tok[9])
        data = [tok[10 + 3 * j : 13 + 3 * j] for j in range(n)]
        frames.append([int(d[2]) for d in data if d[0] == "CAMERA"])
    return frames


def rig_frame_check(model_dir: Path, crops) -> dict:
    """The rig frames of the model, read by this test (never by triangulate, P10-T20): sizes,
    and whether each frame is exactly the crops of one panorama."""
    names = read_text_images(model_dir)
    parent_of = {c.name: c.parent_frame for c in crops}
    frames = read_text_frames(model_dir)
    sizes = [len(f) for f in frames]
    one_parent, parents = [], set()
    for f in frames:
        ps = {parent_of.get(names.get(i, "")) for i in f}
        one_parent.append(len(ps) == 1 and None not in ps)
        parents |= ps
    return {
        "n_frames": len(frames),
        "sizes": sorted(set(sizes)),
        "all_size_8": bool(frames) and all(s == CROPS_PER_PANO for s in sizes),
        "each_frame_one_panorama": bool(frames) and all(one_parent),
        "panoramas": len(parents - {None}),
    }


def test_g1_m1a_360_real(tmp_path):
    from minegs.ingest.video.models import load_frameset
    from minegs.ingest.video.sfm.models import load_sfm
    from minegs.visual.theta import THETA_PRESET

    numbers: dict = {"timings_s": {}}
    timings = numbers["timings_s"]

    t0 = time.perf_counter()
    panos = write_panoramas(tmp_path / "panoramas")
    timings["render"] = time.perf_counter() - t0

    fs, sfm, det_root, tags_root = (tmp_path / n for n in ("fs", "sfm", "det", "tags"))
    steps = {
        "frameset": [
            "ingest",
            "video",
            "frameset",
            tmp_path / "panoramas",
            fs,
            "--kind",
            "video360",
            "--hamming",
            "-1",
            "--blur",
            "0",
            "--size",
            str(CROP_SIZE),
            "--pano-source",
            THETA_PRESET.source,
            "--pano-vendor",
            THETA_PRESET.vendor,
            "--pano-az-sign",
            str(THETA_PRESET.az_sign),
            "--pano-az-offset-deg",
            repr(THETA_PRESET.az_offset_deg),
        ],
        "sfm": ["ingest", "video", "sfm", fs, sfm, "--fix-intrinsics", "--no-gpu"],
        "detect": ["ingest", "tags", "detect", fs, "--family", "tag36h11", "--out-root", det_root],
    }
    for step, argv in steps.items():
        t0 = time.perf_counter()
        done = minegs_cli(*argv)
        timings[step] = time.perf_counter() - t0
        output = done.stdout + done.stderr
        print(f"G1-M1a-360-real {step} exit {done.returncode}:\n{output}", flush=True)
        assert done.returncode == 0, f"{step}: {output}"
        assert "Traceback" not in output, output

    (det,) = sorted(det_root.glob("det_*"))
    t0 = time.perf_counter()
    tri = minegs_cli("ingest", "tags", "triangulate", det, "--sfm", sfm, "--out-root", tags_root)
    timings["triangulate"] = time.perf_counter() - t0
    print(f"G1-M1a-360-real triangulate exit {tri.returncode}:\n{tri.stdout}{tri.stderr}")

    rec_fs, _ = load_frameset(fs)
    rec_sfm, sfm_dir = load_sfm(sfm)
    model_dir = rec_sfm.model_path(sfm_dir)
    rig = rig_frame_check(model_dir, rec_fs.crops)
    banner = COLMAP_BANNER_RE.search(rec_sfm.backend_version or "")
    version = None if banner is None else tuple(int(g or 0) for g in banner.groups())
    relation = rec_sfm.rig_relation
    free_ba = None if relation is None else relation.free_ba
    ran = [c[1] for c in rec_sfm.commands]
    after_mapper = ran[ran.index("global_mapper") + 1 :] if "global_mapper" in ran else []
    lines = tri.stdout.splitlines()
    first = LINE.fullmatch(lines[0]) if lines else None
    tag_dirs = sorted(tags_root.glob("tags_*")) if tags_root.is_dir() else []
    pre360 = None
    if len(tag_dirs) == 1:
        record = json.loads((tag_dirs[0] / "tags.json").read_text(encoding="utf-8"))
        pre360 = record["preconditions"]["360"]
    k_values = (
        [row[p] for row in pre360["k_check"] for p in ("fx", "fy", "cx", "cy")] if pre360 else []
    )
    numbers.update(
        {
            "panoramas": len(panos),
            "crops": len(rec_fs.crops),
            "sfm": {
                "backend": rec_sfm.backend,
                "backend_version": rec_sfm.backend_version,
                "version": version,
                "real_sfm_execution": rec_sfm.real_sfm_execution,
                "registered_images": rec_sfm.registered_images,
                "options": rec_sfm.options,
                "commands": ran,
                "rig_relation": None if relation is None else relation.model_dump(),
            },
            "rig_frames": rig,
            "triangulate_exit": tri.returncode,
            "line": lines[0] if lines else None,
            "line_values": None if first is None else first.groupdict(),
            "th7_k_check_max": max(k_values) if k_values else None,
            "record_360": None
            if pre360 is None
            else {
                "verdict": pre360["verdict"],
                "completeness": pre360["completeness"],
                "spread": pre360["spread"],
                "rot_disagreement_deg": pre360["rot_disagreement_deg"],
                "unregistered_parents": pre360["unregistered_parents"],
            },
        }
    )
    print(f"G1-M1a-360-real numbers: {json.dumps(numbers, default=str)}", flush=True)

    checks = {
        "SfM real, COLMAP 4.0.4, fix_intrinsics": rec_sfm.real_sfm_execution is True
        and version == PINNED_COLMAP
        and bool((rec_sfm.options or {}).get("fix_intrinsics")),
        "frame set: 30 panoramas x 8 crops": len(panos) == N_PANO
        and len(rec_fs.crops) == N_PANO * CROPS_PER_PANO,
        "30 rig frames of size 8, one panorama each": rig["n_frames"] == N_PANO
        and rig["all_size_8"]
        and rig["each_frame_one_panorama"]
        and rig["panoramas"] == N_PANO,
        "the TH7-TH10 line comes first": first is not None,
        "TH7: K exactly equal": bool(k_values) and max(k_values) == 0.0,
        "360 preconditions pass (TH8-TH10 included)": tri.returncode == 0
        and first is not None
        and first["verdict"] == "pass"
        and pre360 is not None
        and pre360["verdict"] == "pass",
        "rot_disagreement_deg recorded": pre360 is not None
        and all(
            isinstance(pre360["rot_disagreement_deg"].get(k), float) for k in ("p50", "p95", "max")
        ),
        "P10-36: the rig relation is unchanged": relation is not None
        and relation.verdict == "unchanged",
        "P10-36: rig_configurator, bundle_adjuster next after global_mapper": after_mapper[:2]
        == ["rig_configurator", "bundle_adjuster"],
        "P10-36: free_ba recorded": free_ba is not None
        and isinstance(free_ba.max_rotation_deg, float)
        and isinstance(free_ba.max_translation_over_step, float),
    }
    failed = [name for name, ok in checks.items() if not ok]
    assert not failed, f"{STOP}: {failed}; numbers: {json.dumps(numbers, default=str)}"
