"""P10-T124, the common meta test, for every M1a command (docs/PHASE10_CONTRACT.md §7.2, §8.1,
§9 head ``:2309``, row ``:2442``; COORD E-a).

Rule: every negative path of an M1a command ends in the exit code §7.2 gives it, 0 (a record
that names its refusals), 2 (ContractError), 3 (ProtocolViolation) or 4 (MissingDependencyError),
and never in exit 1 or a Python traceback. Exit 1 is a bug: a bare KeyError/ValueError reached
the user (``load_targets_csv`` is the known one, §2.1 A1, which is why no M1a command reads a
survey CSV with it). The codes each command may return (§7.1):

=============================  ==========
``site validate``              0, 2, 3
``site tag-sheet``             0, 2, 4
``site datum-check``           0, 2 (no 4)
``ingest tags detect``         0, 2, 4
``ingest tags triangulate``    0, 2 (no 4)
``eval register`` (P10-19)     0, 2
=============================  ==========

Five parts, each run in this process through the Typer app (an uncaught exception there is
``exit 1`` with ``res.exception`` set, which the helper turns into a failure that shows it):

1. :data:`NEGATIVE` — one case per refusal family of §7.1 and the WP tables, each with its exact
   expected code (the commands' own test files hold the detailed assertions).
2. :func:`test_damaged_inputs_never_exit_1` — every file a command reads, damaged by each of
   :data:`DAMAGE` (emptied, cut in half, binary bytes, a number made ``nan``, a number made a
   quoted word, the first line dropped, a line doubled, deleted), and re-pinned or re-bound
   where a pin would stop it earlier, so the damage reaches the parser: the code is one the
   command may return.
3. :func:`test_a_child_process_shows_no_traceback` — one refusal per command in a real child
   process, so the real stderr is read.
4. Static: every M1a command body runs inside ``run_guarded``; every ``--help`` of the ``site``
   and ``ingest tags`` groups passes the AD-25 guard (the literal scan of their code is
   ``tests/test_phase10_infra.py``).
5. :func:`test_an_unreadable_input_is_exit_2_never_a_traceback` — site.yaml, a pinned file, a
   pinned record or member, and each file ``site datum-check`` parses, there but not readable
   (``PermissionError``): exit 2 naming the file, nothing written.

Mutation it must catch (row ``:2442``): a survey CSV read with ``load_targets_csv`` (KeyError →
exit 1) in ``site datum-check``.
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import traceback
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import minegs
import numpy as np
import pytest
from minegs.cli.main import app
from minegs.viz.wording import ranking_violations
from typer.testing import CliRunner

import phase10_scene as ps

PKG = Path(minegs.__file__).resolve().parent
ALLOWED = {
    "validate": {0, 2, 3},
    "tag-sheet": {0, 2, 4},
    "datum-check": {0, 2},
    "detect": {0, 2, 4},
    "triangulate": {0, 2},
    "register": {0, 2},
}
#: Four cameras 4 units from three wall tags (``tests/test_phase10_triangulate.py``'s scene).
XS4 = (-2.0, -0.7, 0.7, 2.0)
TAGS3 = {0: ps.wall_tag(-0.4, 0.2), 5: ps.wall_tag(0.3, -0.3), 12: ps.wall_tag(0.6, 0.4)}


def _runner() -> CliRunner:
    try:
        return CliRunner(mix_stderr=False)
    except TypeError:
        return CliRunner()


def invoke(*argv) -> SimpleNamespace:
    res = _runner().invoke(app, [str(a) for a in argv], env={"COLUMNS": "400"})
    err = res.stderr if res.stderr_bytes is not None else ""
    return SimpleNamespace(
        code=res.exit_code, out=res.stdout, err=err, exception=res.exception, info=res.exc_info
    )


def assert_no_bug(r: SimpleNamespace, allowed: set[int], what: str) -> None:
    """Exit in *allowed*, never 1, no traceback, no exception that escaped ``run_guarded``."""
    if r.exception is not None and not isinstance(r.exception, SystemExit):
        shown = "".join(traceback.format_exception(*r.info))
        raise AssertionError(f"{what}: exit {r.code} by an uncaught exception:\n{shown}")
    text = r.out + r.err
    assert "Traceback" not in text, (what, text)
    assert r.code != 1 and r.code in allowed, (what, r.code, text)


def _flat(text: str) -> str:
    return " ".join(text.split())


@pytest.fixture(scope="module")
def cv2():
    """OpenCV 4.11 through the gate the commands use (an error, never a skip, without it)."""
    from minegs.tags.cv2gate import require_cv2

    return require_cv2()


@pytest.fixture
def no_cv2(monkeypatch):
    """cv2 not importable in this process (``sys.modules['cv2'] = None``)."""
    monkeypatch.setitem(sys.modules, "cv2", None)


@pytest.fixture
def cv2_510(monkeypatch):
    import types

    fake = types.ModuleType("cv2")
    fake.__version__ = "5.1.0"
    fake.aruco = types.SimpleNamespace()
    monkeypatch.setitem(sys.modules, "cv2", fake)


# ---------------------------------------------------------------- scenes


def wall(root: Path) -> SimpleNamespace:
    root.mkdir(parents=True, exist_ok=True)
    return ps.wall_scene(root, XS4, TAGS3)


def tag_images(cv2) -> dict:
    return {
        "a.png": ps.render_tags((200, 240), [(ps.marker_cells(cv2, 3), ps.square(60, 40, 80))]),
        "b.png": ps.render_tags((200, 240), [(ps.marker_cells(cv2, 7), ps.square(90, 60, 70))]),
    }


def site_yaml(root: Path, edit: Callable[[dict], None] | None = None, **over) -> Path:
    site = ps.site_dict(root, **over)
    if edit is not None:
        edit(site)
    return ps.dump_site(root / "site.yaml", site)


def datum(root: Path, dataset_dir: Path, **kw) -> ps.DatumScene:
    return ps.datum_scene(root, dataset_dir, **kw)


def five_col(path: Path, rows: dict, frame: str, header: str = "id,x,y,z,frame") -> Path:
    lines = [header] + [f"{k},{x!r},{y!r},{z!r},{frame}" for k, (x, y, z) in rows.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------- 1. the negative paths, one each


def _v(fn):
    return ("validate", fn)


def v_missing(t, _):
    return ["site", "validate", t / "nowhere.yaml"], 2


def v_suffix(t, _):
    p = site_yaml(t)
    return ["site", "validate", p.rename(t / "site.YAML")], 2


def v_cp949(t, _):
    p = site_yaml(t)
    p.write_bytes(p.read_text(encoding="utf-8").encode("cp949"))
    return ["site", "validate", p], 2


def v_duplicate_key(t, _):
    p = site_yaml(t)
    p.write_text(p.read_text(encoding="utf-8") + "site_id: again\n", encoding="utf-8")
    return ["site", "validate", p], 2


def v_unquoted_id(t, _):
    p = site_yaml(t)
    text = p.read_text(encoding="utf-8").replace("- T0\n", "- 0\n", 1)
    p.write_text(text, encoding="utf-8")
    return ["site", "validate", p], 2


def v_yaml_syntax(t, _):
    p = t / "site.yaml"
    p.write_text("schema_version: '1.0'\nsensors: [\n", encoding="utf-8")
    return ["site", "validate", p], 2


def v_split_overlap(t, _):
    def edit(s):
        s["split"]["check"] = ["T0", *s["split"]["check"][1:]]

    return ["site", "validate", site_yaml(t, edit)], 2


def v_pin_mismatch(t, _):
    p = site_yaml(t)
    (t / "centerline.csv").write_bytes(b"changed after the pin")
    return ["site", "validate", p], 2


def v_windows_path(t, _):
    def edit(s):
        s["datum"]["centerline"]["file"] = "D:\\survey\\centerline.csv"

    return ["site", "validate", site_yaml(t, edit)], 2


def v_split_differs_from_datum(t, _):
    site, _pubs = ps.pinned_datum_site(t)
    site["split"]["control"] = ["T1", "T2", "T4", "T6", "T8"]
    site["split"]["check"] = ["T0", "T3", "T5", "T7"]
    return ["site", "validate", ps.dump_site(t / "site.yaml", site)], 3


def v_recordless_datum(t, _):
    site, pubs = ps.pinned_datum_site(t)
    (pubs["datum"].directory / "datum.json").unlink()
    return ["site", "validate", ps.dump_site(t / "site.yaml", site)], 2


def s_args(*extra):
    return ["site", "tag-sheet", "--family", "tag36h11", *extra]


def ts_family(t, _):
    return [
        "site",
        "tag-sheet",
        "--family",
        "tag16h5",
        "--ids",
        "0-3",
        "--side-mm",
        "100",
        "--out-root",
        t / "o",
    ], 2


def ts_id_600(t, _):
    return [*s_args("--ids", "0,600", "--side-mm", "100", "--out-root", t / "o")], 2


def ts_duplicate(t, _):
    return [*s_args("--ids", "1,1", "--side-mm", "100", "--out-root", t / "o")], 2


def ts_junk_ids(t, _):
    return [*s_args("--ids", "0-", "--side-mm", "100", "--out-root", t / "o")], 2


def ts_page(t, _):
    return [*s_args("--ids", "0", "--side-mm", "168", "--page", "A4", "--out-root", t / "o")], 2


def ts_side_nan(t, _):
    return [*s_args("--ids", "0", "--side-mm", "nan", "--out-root", t / "o")], 2


def ts_side_zero(t, _):
    return [*s_args("--ids", "0", "--side-mm", "0", "--out-root", t / "o")], 2


def ts_out_exists(t, _):
    argv = [*s_args("--ids", "0", "--side-mm", "100", "--out-root", t / "o")]
    assert invoke(*argv).code == 0
    return argv, 2


def ts_no_cv2(t, ctx):
    ctx.need("no_cv2")
    return [*s_args("--ids", "0", "--side-mm", "100", "--out-root", t / "o")], 4


def ts_cv2_5(t, ctx):
    ctx.need("cv2_510")
    return [*s_args("--ids", "0", "--side-mm", "100", "--out-root", t / "o")], 4


def d_args(src, out, *extra):
    return ["ingest", "tags", "detect", src, "--family", "tag36h11", "--out-root", out, *extra]


def d_family(t, _):
    return ["ingest", "tags", "detect", t, "--family", "tagStandard41h12", "--out-root", t / "o"], 2


def d_ids(t, _):
    return d_args(t, t / "o", "--ids", "3-a"), 2


def d_no_source(t, ctx):
    ctx.need("cv2")
    return d_args(t / "nowhere", t / "o"), 2


def d_no_record(t, ctx):
    ctx.need("cv2")
    (t / "empty").mkdir()
    return d_args(t / "empty", t / "o"), 2


def _fs(t, ctx) -> Path:
    return ps.tag_frameset(t, tag_images(ctx.need("cv2")))


def d_broken_record(t, ctx):
    fs = _fs(t, ctx)
    (fs / "frameset.json").write_text("{not json", encoding="utf-8")
    return d_args(fs, t / "o"), 2


def d_edited_image(t, ctx):
    fs = _fs(t, ctx)
    img = sorted((fs / "images").glob("*.png"))[0]
    img.write_bytes(img.read_bytes()[:-8] + b"\0" * 8)
    return d_args(fs, t / "o"), 2


def d_stowaway(t, ctx):
    fs = _fs(t, ctx)
    shutil.copy(sorted((fs / "images").glob("*.png"))[0], fs / "images" / "extra.png")
    return d_args(fs, t / "o"), 2


def d_phase9_lock(t, ctx):
    ctx.need("cv2")
    wd = t / "wd"
    wd.mkdir()
    (wd / ".minegs-write.lock").write_bytes(b"")
    fs = ps.tag_frameset(wd, tag_images(ctx.need("cv2")))
    return d_args(fs, t / "o"), 2


def d_mirrored(t, ctx):
    cv2 = ctx.need("cv2")
    flipped = {k: np.ascontiguousarray(v[:, ::-1]) for k, v in tag_images(cv2).items()}
    return d_args(ps.tag_frameset(t, flipped), t / "o"), 2


def d_out_exists(t, ctx):
    fs = _fs(t, ctx)
    assert invoke(*d_args(fs, t / "o")).code == 0
    return d_args(fs, t / "o"), 2


def d_no_cv2(t, ctx):
    ctx.need("no_cv2")
    return d_args(t, t / "o"), 4


def tr_args(det, sfm, out):
    return ["ingest", "tags", "triangulate", det, "--sfm", sfm, "--out-root", out]


def tr_no_det(t, _):
    s = wall(t / "s")
    return tr_args(t / "nowhere", s.sfm, t / "o"), 2


def tr_recordless_det(t, _):
    s = wall(t / "s")
    (s.det / "tag_detections.json").unlink()
    return tr_args(s.det, s.sfm, t / "o"), 2


def tr_no_sfm_json(t, _):
    s = wall(t / "s")
    (s.sfm / "sfm.json").unlink()
    return tr_args(s.det, s.sfm, t / "o"), 2


def tr_other_frameset(t, _):
    a, b = wall(t / "a"), ps.wall_scene((t / "b").resolve(), (-2.0, -0.6, 0.8, 2.1), TAGS3)
    return tr_args(a.det, b.sfm, t / "o"), 2


def tr_distorted_camera(t, _):
    t.mkdir(exist_ok=True)
    s = ps.wall_scene(t / "s", XS4, TAGS3, model="SIMPLE_RADIAL")
    return tr_args(s.det, s.sfm, t / "o"), 2


def tr_out_exists(t, _):
    s = wall(t / "s")
    assert invoke(*tr_args(s.det, s.sfm, t / "o")).code == 0
    return tr_args(s.det, s.sfm, t / "o"), 2


def tr_no_cv2_is_not_4(t, ctx):
    ctx.need("no_cv2")
    s = wall(t / "s")
    return tr_args(s.det, s.sfm, t / "o"), 0


def dc_pilot(t, _):
    return ["site", "datum-check", site_yaml(t)], 2


def _survey(sc: ps.DatumScene, data: bytes) -> Path:
    sc.repin("survey", data)
    return sc.write()


def dc_survey_upper_header(t, ctx):
    sc = datum(t / "s", ctx.need("dataset_small").dataset_dir)
    text = (sc.root / "survey" / "측량.csv").read_text(encoding="utf-8")
    return ["site", "datum-check", _survey(sc, text.replace("id,x,y,z", "ID,X,Y,Z", 1).encode())], 2


def dc_survey_nan(t, ctx):
    sc = datum(t / "s", ctx.need("dataset_small").dataset_dir)
    lines = (sc.root / "survey" / "측량.csv").read_text(encoding="utf-8").splitlines()
    first = lines[1].split(",")
    lines[1] = ",".join([first[0], "nan", *first[2:]])
    return ["site", "datum-check", _survey(sc, ("\n".join(lines) + "\n").encode())], 2


def dc_survey_cp949(t, ctx):
    sc = datum(t / "s", ctx.need("dataset_small").dataset_dir)
    text = (sc.root / "survey" / "측량.csv").read_text(encoding="utf-8")
    return ["site", "datum-check", _survey(sc, (text + "T8.c0,1,2,3,측량\n").encode("cp949"))], 2


def dc_centerline(t, ctx):
    sc = datum(t / "s", ctx.need("dataset_small").dataset_dir)
    sc.repin("centerline", b"x,y,z\n0,0,abc\n")
    return ["site", "datum-check", sc.write()], 2


def dc_out_exists(t, ctx):
    sc = datum(t / "s", ctx.need("dataset_small").dataset_dir)
    p = sc.write()
    assert invoke("site", "datum-check", p, "--out-root", t / "o").code == 0
    return ["site", "datum-check", p, "--out-root", t / "o"], 2


def dc_no_cv2_is_not_4(t, ctx):
    ctx.need("no_cv2")
    sc = datum(t / "s", ctx.need("dataset_small").dataset_dir)
    return ["site", "datum-check", sc.write()], 0


def _register(t, rows_frame: str, header: str = "id,x,y,z,frame", mixed: bool = False):
    s = wall(t / "s")
    pts = {f"T{n}.ctr": tuple(map(float, X.mean(axis=0))) for n, X in TAGS3.items()}
    sfm_csv = five_col(t / "targets_sfm.csv", pts, rows_frame, header)
    if mixed:
        text = sfm_csv.read_text(encoding="utf-8").replace("SFM_INTERNAL", "TLS_GLOBAL", 1)
        sfm_csv.write_text(text, encoding="utf-8")
    tls_csv = five_col(t / "targets_tls.csv", pts, "TLS_GLOBAL")
    return [
        "eval",
        "register",
        s.sfm,
        t / "reg",
        "--basis",
        "known_target",
        "--targets",
        sfm_csv,
        "--targets-tls",
        tls_csv,
    ], 2


def r_tls_as_sfm(t, _):
    return _register(t, "TLS_GLOBAL")


def r_mixed(t, _):
    return _register(t, "SFM_INTERNAL", mixed=True)


def r_frame_header(t, _):
    return _register(t, "SFM_INTERNAL", header="id,x,y,z,Frame")


#: case -> (command, builder, "cv2" when the case needs OpenCV to build or to pass its gate)
NEGATIVE: dict[str, tuple[str, Callable, str]] = {
    "validate-missing-file": ("validate", v_missing, ""),
    "validate-upper-case-suffix": ("validate", v_suffix, ""),
    "validate-cp949": ("validate", v_cp949, ""),
    "validate-duplicate-key": ("validate", v_duplicate_key, ""),
    "validate-unquoted-id": ("validate", v_unquoted_id, ""),
    "validate-yaml-syntax": ("validate", v_yaml_syntax, ""),
    "validate-split-overlap": ("validate", v_split_overlap, ""),
    "validate-pin-mismatch": ("validate", v_pin_mismatch, ""),
    "validate-windows-path": ("validate", v_windows_path, ""),
    "validate-split-differs-from-datum-3": ("validate", v_split_differs_from_datum, ""),
    "validate-recordless-datum": ("validate", v_recordless_datum, ""),
    "tag-sheet-family": ("tag-sheet", ts_family, ""),
    "tag-sheet-id-600": ("tag-sheet", ts_id_600, ""),
    "tag-sheet-duplicate-id": ("tag-sheet", ts_duplicate, ""),
    "tag-sheet-junk-ids": ("tag-sheet", ts_junk_ids, ""),
    "tag-sheet-page-too-small": ("tag-sheet", ts_page, ""),
    "tag-sheet-side-nan": ("tag-sheet", ts_side_nan, ""),
    "tag-sheet-side-zero": ("tag-sheet", ts_side_zero, ""),
    "tag-sheet-out-exists": ("tag-sheet", ts_out_exists, "cv2"),
    "tag-sheet-no-cv2-4": ("tag-sheet", ts_no_cv2, ""),
    "tag-sheet-cv2-5-4": ("tag-sheet", ts_cv2_5, ""),
    "detect-family": ("detect", d_family, ""),
    "detect-junk-ids": ("detect", d_ids, ""),
    "detect-no-source": ("detect", d_no_source, "cv2"),
    "detect-no-record": ("detect", d_no_record, "cv2"),
    "detect-broken-record": ("detect", d_broken_record, "cv2"),
    "detect-edited-image": ("detect", d_edited_image, "cv2"),
    "detect-stowaway-image": ("detect", d_stowaway, "cv2"),
    "detect-phase9-workdir": ("detect", d_phase9_lock, "cv2"),
    "detect-mirrored-input": ("detect", d_mirrored, "cv2"),
    "detect-out-exists": ("detect", d_out_exists, "cv2"),
    "detect-no-cv2-4": ("detect", d_no_cv2, ""),
    "triangulate-no-det-dir": ("triangulate", tr_no_det, ""),
    "triangulate-recordless-det": ("triangulate", tr_recordless_det, ""),
    "triangulate-no-sfm-json": ("triangulate", tr_no_sfm_json, ""),
    "triangulate-other-frame-set": ("triangulate", tr_other_frameset, ""),
    "triangulate-distorted-camera": ("triangulate", tr_distorted_camera, ""),
    "triangulate-out-exists": ("triangulate", tr_out_exists, ""),
    "triangulate-no-cv2-never-4": ("triangulate", tr_no_cv2_is_not_4, ""),
    "datum-check-pilot-without-e57-pins": ("datum-check", dc_pilot, ""),
    "datum-check-survey-upper-case-header": ("datum-check", dc_survey_upper_header, ""),
    "datum-check-survey-nan": ("datum-check", dc_survey_nan, ""),
    "datum-check-survey-cp949": ("datum-check", dc_survey_cp949, ""),
    "datum-check-centerline-not-numbers": ("datum-check", dc_centerline, ""),
    "datum-check-out-exists": ("datum-check", dc_out_exists, ""),
    "datum-check-no-cv2-never-4": ("datum-check", dc_no_cv2_is_not_4, ""),
    "register-tls-targets-as-sfm-targets": ("register", r_tls_as_sfm, ""),
    "register-mixed-frame-column": ("register", r_mixed, ""),
    "register-frame-header-case": ("register", r_frame_header, ""),
}


class Ctx:
    """Fixtures a case asks for while it builds (cv2, no_cv2, cv2_510, dataset_small)."""

    def __init__(self, request):
        self.request = request

    def need(self, name: str):
        return self.request.getfixturevalue(name)


def _negative(case: str, tmp_path: Path, request) -> None:
    command, build, _ = NEGATIVE[case]
    argv, expected = build(tmp_path, Ctx(request))
    r = invoke(*argv)
    assert_no_bug(r, ALLOWED[command], case)
    assert r.code == expected, (case, r.code, r.out + r.err)


@pytest.mark.parametrize("case", [c for c, (_, _, need) in NEGATIVE.items() if not need])
def test_every_m1a_negative_path_has_its_exit_code(case, tmp_path, request):
    _negative(case, tmp_path, request)


@pytest.mark.parametrize("case", [c for c, (_, _, need) in NEGATIVE.items() if need == "cv2"])
def test_every_m1a_negative_path_past_the_opencv_gate_has_its_exit_code(
    case, tmp_path, request, cv2
):
    _negative(case, tmp_path, request)


def test_the_table_covers_every_m1a_command_and_code():
    """Every M1a command has refusals in the table, and every code §7.2 allows is exercised."""
    commands = {c for c, _, _ in NEGATIVE.values()}
    assert commands == set(ALLOWED)
    names = " ".join(NEGATIVE)
    for marker in ("-3", "-4", "never-4"):
        assert marker in names


# ---------------------------------------------------------------- 2. damaged inputs


#: The first decimal number of a file (a JSON, YAML, CSV or COLMAP text value).
_DECIMAL = re.compile(rb"(?<![\w.\"'-])-?\d+\.\d+(?:e-?\d+)?(?![\w.\"'])")


def _nan(data: bytes) -> bytes:
    return _DECIMAL.sub(b"nan", data, count=1)


def _text(data: bytes) -> bytes:
    """The first decimal number turned into a quoted word: the file still parses as JSON or YAML,
    so the schema (pydantic) or the reader's own number rule has to refuse it."""
    return _DECIMAL.sub(b'"x"', data, count=1)


DAMAGE: dict[str, Callable[[bytes], bytes | None]] = {
    "empty": lambda b: b"",
    "half": lambda b: b[: len(b) // 2],
    "binary": lambda b: b"\xff\xfe\x00\x81" + b[4:],
    "nan": _nan,
    "number-to-text": _text,
    "first-line-dropped": lambda b: b"\n".join(b.split(b"\n")[1:]),
    "line-doubled": lambda b: b"\n".join([*b.split(b"\n")[:2], *b.split(b"\n")[1:]]),
    "deleted": lambda b: None,
}


def _damage(path: Path, how: str) -> None:
    out = DAMAGE[how](path.read_bytes())
    if out is None:
        path.unlink()
    else:
        path.write_bytes(out)


def _rebind_model(sfm: Path) -> None:
    """Re-bind sfm.json's model digest to the (damaged) text model, so triangulate parses it."""
    from minegs.ingest.video.sfm.models import model_digest

    rec = json.loads((sfm / "sfm.json").read_text(encoding="utf-8"))
    rec["model_sha256"] = model_digest(sfm / rec.get("model_dir", "sparse/0"))
    (sfm / "sfm.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")


def tri_damaged(t: Path, target: str, how: str, _ctx) -> list:
    s = wall(t / "s")
    files = {
        "tag_detections.json": s.det / "tag_detections.json",
        "sfm.json": s.sfm / "sfm.json",
        "frameset.json": s.fs / "frameset.json",
        "cameras.txt": s.sfm / "sparse" / "0" / "cameras.txt",
        "images.txt": s.sfm / "sparse" / "0" / "images.txt",
    }
    _damage(files[target], how)
    if target in ("cameras.txt", "images.txt") and how != "deleted":
        _rebind_model(s.sfm)
    return tr_args(s.det, s.sfm, t / "o")


def datum_damaged(t: Path, target: str, how: str, ctx) -> list:
    ds = ctx.need("dataset_small").dataset_dir
    if target == "manifest.json":  # a private copy: the session's dataset is read only
        ds = Path(shutil.copytree(ds, t / "dataset"))
    sc = datum(t / "s", ds)
    d = sc.site["datum"]
    if target in ("survey", "centerline"):
        path = sc.root / d[target]["file"]
        _damage(path, how)
        if path.exists():
            d[target]["sha256"] = ps.bsha(path.read_bytes())
    elif target in ("tags.json", "reference.json"):
        key = "e57_tags" if target == "tags.json" else "reference_cloud"
        path = sc.root / d[key]["path"] / target
        _damage(path, how)
        if path.exists():
            d[key]["record_sha256"] = ps.bsha(path.read_bytes())
    elif target == "manifest.json":
        path = ds / "manifest.json"
        _damage(path, how)
        if path.exists():
            d["e57_dataset"]["record_sha256"] = ps.bsha(path.read_bytes())
    p = sc.write()
    if target == "site.yaml":
        _damage(p, how)
    return ["site", "datum-check", p, "--out-root", t / "o"]


def validate_damaged(t: Path, target: str, how: str, ctx) -> list:
    site, pubs = ps.pinned_datum_site(t)
    d = site["datum"]
    if target == "datum.json":
        path = pubs["datum"].directory / "datum.json"
        _damage(path, how)
        if path.exists():
            d["record"]["record_sha256"] = ps.bsha(path.read_bytes())
    p = ps.dump_site(t / "site.yaml", site)
    if target == "site.yaml":
        _damage(p, how)
    return ["site", "validate", p]


def detect_damaged(t: Path, target: str, how: str, ctx) -> list:
    fs = _fs(t, ctx)
    path = fs / "frameset.json" if target == "frameset.json" else sorted(fs.glob("images/*"))[0]
    _damage(path, how)
    return d_args(fs, t / "o")


FUZZ = {
    "triangulate": (
        tri_damaged,
        ["tag_detections.json", "sfm.json", "frameset.json", "cameras.txt", "images.txt"],
    ),
    "datum-check": (
        datum_damaged,
        ["site.yaml", "survey", "centerline", "tags.json", "reference.json", "manifest.json"],
    ),
    "validate": (validate_damaged, ["site.yaml", "datum.json"]),
    "detect": (detect_damaged, ["frameset.json", "image"]),
}
FUZZ_CASES = [
    (command, target, how)
    for command, (_, targets) in FUZZ.items()
    for target in targets
    for how in DAMAGE
]


def _damaged(command: str, target: str, how: str, tmp_path: Path, request) -> None:
    build, _ = FUZZ[command]
    argv = build(tmp_path, target, how, Ctx(request))
    r = invoke(*argv)
    assert_no_bug(r, ALLOWED[command], f"{command} {target} {how}")


@pytest.mark.parametrize(
    ("command", "target", "how"),
    [c for c in FUZZ_CASES if c[0] != "detect"],
    ids=["-".join(c) for c in FUZZ_CASES if c[0] != "detect"],
)
def test_damaged_inputs_never_exit_1(command, target, how, tmp_path, request):
    _damaged(command, target, how, tmp_path, request)


@pytest.mark.parametrize(
    ("command", "target", "how"),
    [c for c in FUZZ_CASES if c[0] == "detect"],
    ids=["-".join(c) for c in FUZZ_CASES if c[0] == "detect"],
)
def test_damaged_detect_inputs_never_exit_1(command, target, how, tmp_path, request, cv2):
    _damaged(command, target, how, tmp_path, request)


#: Command-line values no M1a command may answer with exit 1 (tag-sheet has no input file).
ARG_FUZZ = [
    ("--ids", ""),
    ("--ids", "-"),
    ("--ids", "5-3"),
    ("--ids", "0,,1"),
    ("--ids", "99999999999999999999"),
    ("--ids", "T3"),
    ("--ids", "0x10"),
    ("--side-mm", "inf"),
    ("--side-mm", "-0"),
    ("--side-mm", "1e309"),
    ("--side-mm", "abc"),
    ("--page", "A5"),
    ("--page", "a4"),
    ("--page", ""),
    ("--family", "TAG36H11"),
    ("--family", ""),
]


@pytest.mark.parametrize(("option", "value"), ARG_FUZZ, ids=[f"{o}={v}" for o, v in ARG_FUZZ])
def test_tag_sheet_arguments_never_exit_1(option, value, tmp_path, cv2):
    args = {"--family": "tag36h11", "--ids": "0-2", "--side-mm": "100", "--page": None}
    args[option] = value
    argv = ["site", "tag-sheet", "--out-root", tmp_path / "o"]
    for k, v in args.items():
        if v is not None:
            argv += [k, v]
    r = invoke(*argv)
    assert_no_bug(r, {2}, f"tag-sheet {option}={value!r}")


@pytest.mark.parametrize("value", ["", "-1", "0-", "a", "1,,2", "3-1", "586-590"])
def test_detect_ids_never_exit_1(value, tmp_path):
    """``--ids`` is read before the OpenCV gate and before SOURCE_DIR (detect's order)."""
    r = invoke(*d_args(tmp_path, tmp_path / "o", "--ids", value))
    assert_no_bug(r, {2}, f"detect --ids {value!r}")


# ---------------------------------------------------------------- 3. a real child process


def _child(*argv) -> subprocess.CompletedProcess:
    root = str(PKG.parent)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "COLUMNS": "400"}
    env["PYTHONPATH"] = os.pathsep.join([root, *filter(None, [os.environ.get("PYTHONPATH")])])
    return subprocess.run(
        [sys.executable, "-m", "minegs.cli.main", *map(str, argv)],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
    )


CHILD = {
    "validate": lambda t: ["site", "validate", t / "nowhere.yaml"],
    "tag-sheet": lambda t: s_args("--ids", "600", "--side-mm", "100", "--out-root", t / "o"),
    "datum-check": lambda t: ["site", "datum-check", t / "nowhere.yaml"],
    "detect": lambda t: d_family(t, None)[0],
    "triangulate": lambda t: tr_args(t / "no_det", t / "no_sfm", t / "o"),
    "register": lambda t: r_tls_as_sfm(t, None)[0],
}


@pytest.mark.parametrize("command", list(CHILD))
def test_a_child_process_shows_no_traceback(command, tmp_path):
    done = _child(*CHILD[command](tmp_path))
    assert done.returncode == 2, done.stdout + done.stderr
    assert "Traceback" not in done.stderr and "Traceback" not in done.stdout, done.stderr
    assert done.stderr.strip(), "a refusal says why on stderr"


# ---------------------------------------------------------------- 4. static


def _commands(path: Path) -> list[ast.FunctionDef]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            for dec in node.decorator_list:
                f = dec.func if isinstance(dec, ast.Call) else dec
                if isinstance(f, ast.Attribute) and f.attr == "command":
                    out.append(node)
    return out


@pytest.mark.parametrize("module", ["cli/site.py", "cli/tags.py"])
def test_every_m1a_command_runs_inside_run_guarded(module):
    """The exit-code map is ``run_guarded``'s (§7.2): a command body outside it would turn a
    ContractError into a traceback."""
    commands = _commands(PKG / module)
    assert commands, module
    for fn in commands:
        calls = [
            n
            for n in ast.walk(fn)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id == "run_guarded"
        ]
        assert calls, f"{module}:{fn.name} does not call run_guarded"
    names = {fn.name for fn in commands}
    expected = {"cli/site.py": 3, "cli/tags.py": 2}[module]
    assert len(names) == expected, names


def _help_tree(group: str) -> list[list[str]]:
    import typer.main

    cmd = typer.main.get_command(app)
    for part in group.split():
        cmd = cmd.commands[part]
    out = [group.split()]
    for name in sorted(cmd.commands):
        out.append([*group.split(), name])
    return out


@pytest.mark.parametrize("group", ["site", "ingest tags", "eval register"])
def test_every_m1a_help_passes_ranking(group):
    """P10-T120 (help part): the ``--help`` of each group and each of its commands, and of
    ``eval register`` (whose target options M1a describes, P10-19)."""
    paths = _help_tree(group) if group != "eval register" else [group.split()]
    assert len(paths) >= (3 if group != "eval register" else 1), paths
    for path in paths:
        r = invoke(*path, "--help")
        assert r.code == 0, (path, r.out + r.err)
        lines = [ln for ln in (r.out + r.err).splitlines() if ln.strip()]
        assert ranking_violations(lines) == [], (path, ranking_violations(lines))


#: The §7.1/AD-14 output names each new command's help gives, placeholders included.
HELP_NAMES = {
    "ingest tags detect": ["OUT_ROOT/det_<id>/tag_detections.json"],
    "ingest tags triangulate": ["det_<id>/", "OUT_ROOT/tags_<id>/targets_SFM_INTERNAL.csv"],
    "site tag-sheet": ["OUT_ROOT/sheet_<id>/page_<k>.svg", "T<n>.c0..c3"],
    "site datum-check": ["OUT_ROOT/datum_<id>/"],
}


@pytest.mark.parametrize("command", sorted(HELP_NAMES))
def test_every_m1a_help_keeps_its_output_placeholders(command):
    """The help's markdown mode drops a bare ``<id>``; each output name keeps its placeholder."""
    r = invoke(*command.split(), "--help")
    assert r.code == 0, r.out + r.err
    text = r.out + r.err
    for name in HELP_NAMES[command]:
        assert name in text, (command, name, text)


# ---------------------------------------------------------------- 5. inputs that cannot be read


def _deny(monkeypatch, target: Path, how: str) -> None:
    """*target* cannot be read in this process: the ``PermissionError`` a chmod 000 file gives a
    user who is not root (root reads through any mode, so the test patches instead of chmod).

    ``open`` denies every read (``open`` and ``Path.open``, which ``Path.read_bytes`` and
    ``sha256_file`` use); ``read_bytes`` denies ``Path.read_bytes`` only, so the digest taken
    with ``sha256_file`` still holds and the later parse is the read that fails.
    """
    import builtins
    import pathlib

    denied = os.path.realpath(target)
    assert os.path.isfile(denied), denied

    def hit(p) -> bool:
        return not isinstance(p, int) and os.path.realpath(os.fspath(p)) == denied

    def refuse(p):
        return PermissionError(13, "Permission denied", os.fspath(p))

    if how == "open":
        real_open, real_path_open = builtins.open, pathlib.Path.open

        def fake_open(file, *a, **kw):
            if hit(file):
                raise refuse(file)
            return real_open(file, *a, **kw)

        def fake_path_open(self, *a, **kw):
            if hit(self):
                raise refuse(self)
            return real_path_open(self, *a, **kw)

        monkeypatch.setattr(builtins, "open", fake_open)
        monkeypatch.setattr(pathlib.Path, "open", fake_path_open)
    else:
        assert how == "read_bytes", how
        real_read_bytes = pathlib.Path.read_bytes

        def fake_read_bytes(self):
            if hit(self):
                raise refuse(self)
            return real_read_bytes(self)

        monkeypatch.setattr(pathlib.Path, "read_bytes", fake_read_bytes)


def ur_validate(t: Path, target: str, _ctx) -> tuple[list, Path]:
    if target in ("datum.json", "datum member"):
        site, pubs = ps.pinned_datum_site(t)
        p = ps.dump_site(t / "site.yaml", site)
        directory = pubs["datum"].directory
        name = "datum.json" if target == "datum.json" else pubs["datum"].members[0][0]
        return ["site", "validate", p], directory / name
    p = site_yaml(t)
    path = {
        "site.yaml": p,
        "centerline": t / "centerline.csv",  # a pinned file (sha256 of the file)
        "e57_ds manifest": t / "e57_ds" / "manifest.json",  # a directory pin's record file
    }[target]
    return ["site", "validate", p], path


def ur_datum(t: Path, target: str, ctx) -> tuple[list, Path]:
    from minegs.site.records import ReferenceCloudRecord, TagSetRecord

    sc = datum(t / "s", ctx.need("dataset_small").dataset_dir)
    p = sc.write()
    d = sc.site["datum"]
    dataset = Path(d["e57_dataset"]["path"])
    path = {
        "site.yaml": p,
        "survey": sc.root / d["survey"]["file"],
        "centerline": sc.root / d["centerline"]["file"],
        "manifest.json": dataset / "manifest.json",
        "build_config.json": dataset / "build_config.json",
        "reference.json": sc.root / d["reference_cloud"]["path"] / ReferenceCloudRecord.RECORD_FILE,
        "tags.json": sc.root / d["e57_tags"]["path"] / TagSetRecord.RECORD_FILE,
    }[target]
    return ["site", "datum-check", p, "--out-root", t / "o"], path


#: (command, the file that cannot be read, how): ``open`` stops the first read (the site.yaml
#: parse, a pin's digest, a consumed record), ``read_bytes`` the parse after the digest held.
UNREADABLE = [
    ("validate", "site.yaml", "open"),
    ("validate", "centerline", "open"),
    ("validate", "e57_ds manifest", "open"),
    ("validate", "datum.json", "open"),
    ("validate", "datum member", "open"),
    ("datum-check", "site.yaml", "open"),
    ("datum-check", "survey", "open"),
    ("datum-check", "survey", "read_bytes"),
    ("datum-check", "centerline", "read_bytes"),
    ("datum-check", "manifest.json", "open"),
    ("datum-check", "build_config.json", "open"),
    ("datum-check", "reference.json", "read_bytes"),
    ("datum-check", "tags.json", "read_bytes"),
]


@pytest.mark.parametrize(
    ("command", "target", "how"), UNREADABLE, ids=["-".join(c) for c in UNREADABLE]
)
def test_an_unreadable_input_is_exit_2_never_a_traceback(
    command, target, how, tmp_path, request, monkeypatch
):
    """An input that exists but cannot be read (``PermissionError``, EIO) is exit 2 naming the
    file, never exit 1 with a traceback (§7.2, §8.1; ``tags triangulate`` and ``tags detect``
    already map it, ``tagset.py``, ``detect.py``), and ``site datum-check`` writes nothing."""
    build = {"validate": ur_validate, "datum-check": ur_datum}[command]
    argv, path = build(tmp_path, target, Ctx(request))
    _deny(monkeypatch, path, how)
    r = invoke(*argv)
    what = f"{command} {target} {how}"
    assert_no_bug(r, ALLOWED[command], what)
    assert r.code == 2, (what, r.code, r.out + r.err)
    err = _flat(r.err)
    assert "cannot be read" in err and "Permission denied" in err, (what, err)
    assert str(path) in err or path.name in err, (what, err)
    assert not (tmp_path / "o").exists(), what
