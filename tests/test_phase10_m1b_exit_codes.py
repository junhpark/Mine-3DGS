"""P10-T124, the common meta test, for the three commands of M1b (docs/PHASE10_CONTRACT.md §7.1,
§7.2, §9 row P10-T124): every negative path ends in the exit code §7.2 gives it, never in exit 1 or
a traceback. ``tests/test_phase10_exit_codes.py`` is the same test for M1a and holds the helpers.

=============================================  =======
``site reference-cloud``                       0, 2
``ingest tags triangulate --e57-dataset``      0, 2
``site register-check``                        0, 2, 3
=============================================  =======

The table of §7.1 gives ``site reference-cloud`` exit 4 for a missing ``pye57``. The command reads
the staging tree and never the E57, so no optional dependency can be missing: all three commands
pass here with ``pye57`` and ``cv2`` blocked.

:data:`CASES` has one case per refusal family of §7.1. Damaged and unreadable inputs are in the
test files of the commands (``test_t124_…``); the two files only ``triangulate`` parses are here.
"""

from __future__ import annotations

import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest

import phase10_m1b_scene as ms
import phase10_scene as ps
import test_phase10_exit_codes as codes

ALLOWED = {"reference-cloud": {0, 2}, "triangulate": {0, 2}, "register-check": {0, 2, 3}}


@pytest.fixture(scope="module")
def made(tmp_path_factory) -> SimpleNamespace:
    """A survey with three tags and its detections, and a site with a registered sensor; read
    only."""
    root = tmp_path_factory.mktemp("m1b_codes")
    s = ms.tag_survey(root / "survey")
    return SimpleNamespace(
        ds=s.ds,
        staging=s.staging,
        det=ms.detect_survey(s, root / "det"),
        site=ms.register_scene(root / "site", s.ds),
    )


def ref(ds: Path, staging: Path) -> list:
    return ["site", "reference-cloud", ds, "--staging", staging]


def tri(det: Path, *source) -> list:
    return ["ingest", "tags", "triangulate", det, *source]


def check(s: ms.RegisterScene, sensor: str = "theta") -> list:
    return ["site", "register-check", s.write(), "--sensor", sensor]


# ---------------------------------------------------------------- one case per refusal family


def ref_other_staging(m, t):
    other = ms.make_staging(t / "other", points_per_m=61, station_spacing_m=2.0)
    return ref(m.ds, other.staging_dir)


def _staging(m, t, **edit) -> list:
    tree = Path(shutil.copytree(m.staging, t / "tree"))
    ms.edit_json(tree / "extraction_manifest.json", lambda d: d.update(edit))
    return ref(m.ds, tree)


def ref_raw(m, t):
    return _staging(m, t, registration="unregistered", output_frame="SCANNER")


def ref_no_hash(m, t):
    return _staging(m, t, source_sha256=None)


def _spherical(t: Path) -> SimpleNamespace:
    return ms.e57_survey(t / "sph", image_mode="spherical", camera=ms.SPHERICAL)


def ref_spherical(m, t):
    s = _spherical(t)
    return ref(s.ds, s.staging)


def tri_far(m, t):
    s = ms.tag_survey(t / "far", offset=(4.15e6, 100.0, 5.0))
    return tri(ms.detect_survey(s, t / "det"), "--e57-dataset", s.ds)


def tri_other_dataset(m, t):
    ds = ms.copy_dataset(m.ds, t)
    ms.edit_json(ds / "manifest.json", lambda d: d.update(dataset_id="another"))
    return tri(m.det, "--e57-dataset", ds)


def _site(edit: Callable[[ms.RegisterScene], None]) -> Callable:
    def build(m, t):
        s = m.site.copy(t / "site")
        edit(s)
        return check(s)

    return build


def _other_control_csv(s: ms.RegisterScene) -> None:
    csv = s.root / "crlf.csv"
    control = s.dir("datum") / s.datum.CONTROL_CSV
    csv.write_bytes(control.read_bytes().replace(b"\n", b"\r\n"))
    s.register("other", targets_tls=csv)
    s.pin()


def _check_tag_in_csv(s: ms.RegisterScene) -> None:
    with open(s.dir("datum") / s.datum.CONTROL_CSV, "ab") as fh:
        fh.write(b"T1.ctr,10.0,2.5,1.5,TLS_GLOBAL\n")


def _moved_transform(s: ms.RegisterScene) -> None:
    def edit(d) -> None:
        d["T_tls_from_sfm"][0][3] += 1e-3

    s.edit_registration(edit)


#: case -> (command, exit code, words of its refusal, builder of the arguments)
CASES: dict[str, tuple[str, int, str, Callable]] = {
    "ref-no-dataset": ("reference-cloud", 2, "is not a directory", lambda m, t: ref(t, t / "no")),
    "ref-no-0c-dataset": (
        "reference-cloud",
        2,
        "has no manifest.json",
        lambda m, t: ref(m.staging, m.staging),
    ),
    "ref-other-staging": ("reference-cloud", 2, "staging_not_of_dataset", ref_other_staging),
    "ref-raw-staging": ("reference-cloud", 2, "unregistered", ref_raw),
    "ref-no-hash-staging": ("reference-cloud", 2, "--no-hash", ref_no_hash),
    "ref-spherical-dataset": ("reference-cloud", 0, "", ref_spherical),
    "tri-no-pose-source": ("triangulate", 2, "exactly one pose source", lambda m, t: tri(m.det)),
    "tri-two-pose-sources": (
        "triangulate",
        2,
        "exactly one pose source",
        lambda m, t: tri(m.det, "--e57-dataset", m.ds, "--sfm", t),
    ),
    "tri-staging-tree": (
        "triangulate",
        2,
        "Phase 0B staging tree",
        lambda m, t: tri(m.det, "--e57-dataset", m.staging),
    ),
    "tri-spherical-dataset": (
        "triangulate",
        2,
        "e57_spherical",
        lambda m, t: tri(m.det, "--e57-dataset", _spherical(t).ds),
    ),
    "tri-other-dataset": ("triangulate", 2, "dataset_id 'syn_m1b'", tri_other_dataset),
    "tri-4096-m": ("triangulate", 2, "pose_precision_unknown_at_magnitude", tri_far),
    "reg-no-site": (
        "register-check",
        2,
        "nowhere.yaml",
        lambda m, t: ["site", "register-check", t / "nowhere.yaml", "--sensor", "theta"],
    ),
    "reg-reference-sensor": (
        "register-check",
        2,
        "matterport_e57 reference",
        lambda m, t: check(m.site, "matterport"),
    ),
    "reg-no-pins": ("register-check", 2, "they are not", lambda m, t: check(m.site, "iphone")),
    "reg-moved-transform": ("register-check", 2, "rederive_mismatch", _site(_moved_transform)),
    "reg-other-control-csv-3": (
        "register-check",
        3,
        "support_not_datum_control",
        _site(_other_control_csv),
    ),
    "reg-check-tag-in-csv-3": (
        "register-check",
        3,
        "check_tag_in_support",
        _site(_check_tag_in_csv),
    ),
    "reg-split-3": (
        "register-check",
        3,
        "check_tag_in_support",
        _site(lambda s: s.site["split"].update(control=[*ps.CHECK, "T0"], check=ps.CONTROL[1:])),
    ),
}


@pytest.mark.parametrize("case", CASES)
def test_every_m1b_negative_path_has_its_exit_code(case, made, tmp_path):
    command, expected, words, build = CASES[case]
    r = codes.invoke(*build(made, tmp_path), "--out-root", tmp_path / "out")
    codes.assert_no_bug(r, ALLOWED[command], case)
    text = " ".join((r.out + r.err).split())
    assert r.code == expected and words in text, (r.code, text)
    assert (tmp_path / "out").exists() == (expected == 0)


@pytest.mark.parametrize("command", ALLOWED)
def test_a_second_run_is_exit_2_and_no_extra_is_needed(command, made, tmp_path, monkeypatch):
    """With ``pye57`` and ``cv2`` not importable each command writes its set (never exit 4); the
    same run again is refused."""
    for name in ("cv2", "pye57"):
        monkeypatch.setitem(sys.modules, name, None)
    argv = {
        "reference-cloud": lambda: ref(made.ds, made.staging),
        "triangulate": lambda: tri(made.det, "--e57-dataset", made.ds),
        "register-check": lambda: check(made.site),
    }[command]()
    for expected in (0, 2):
        r = codes.invoke(*argv, "--out-root", tmp_path / "out")
        codes.assert_no_bug(r, ALLOWED[command], command)
        assert r.code == expected, r.out + r.err
    assert "already computed at" in r.err


@pytest.mark.parametrize("how", codes.DAMAGE)
@pytest.mark.parametrize("target", ["tag_detections.json", "cameras.txt"])
def test_a_damaged_detection_record_or_camera_file_is_never_exit_1(made, tmp_path, target, how):
    det = Path(shutil.copytree(made.det, tmp_path / made.det.name))
    ds = ms.copy_dataset(made.ds, tmp_path)
    path = det / target
    if target == "cameras.txt":
        path = ds / "sparse" / "0" / target
        path.write_bytes(path.read_bytes().replace(b" 200", b" 200.0"))  # a decimal to damage
    intact = path.read_bytes()
    codes._damage(path, how)
    assert not path.exists() or path.read_bytes() != intact, "premise: the damage changes the file"
    out = tmp_path / "out"
    r = codes.invoke(*tri(det, "--e57-dataset", ds), "--out-root", out)
    codes.assert_no_bug(r, ALLOWED["triangulate"], f"{target} {how}")
    # COLMAP's first lines are comments; a JSON line stated twice is one key with one value
    harmless = how == "line-doubled" or (target, how) == ("cameras.txt", "first-line-dropped")
    assert (r.code == 2 and not out.exists()) or harmless, (r.code, r.out)


@pytest.mark.parametrize("command", ALLOWED)
def test_a_child_process_shows_no_traceback(command, tmp_path):
    """One refusal per command in a real process, so the real stderr is read."""
    no = tmp_path / "no"
    argv = {
        "reference-cloud": [*ref(no, no), "--out-root", no],
        "triangulate": [*tri(no, "--e57-dataset", no), "--out-root", no],
        "register-check": ["site", "register-check", no / "site.yaml", "--sensor", "theta"],
    }[command]
    done = codes._child(*argv)
    assert done.returncode == 2 and done.stderr.strip(), done.stdout + done.stderr
    assert "Traceback" not in done.stdout + done.stderr, done.stderr
