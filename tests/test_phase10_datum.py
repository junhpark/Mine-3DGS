"""``minegs site datum-check`` (docs/PHASE10_CONTRACT.md §6.6–§6.9, §7.1, §8.1, §8.3, AD-5, AD-8,
AD-13, AD-14, AD-22, TH12–TH19; P10-T30, P10-T31, P10-T39–P10-T50, P10-T117–P10-T124 for
``datum_``, G1-M1a-datum, the §1.5 pilot expectation).

Every site is synthetic (``tests/phase10_scene.py`` ``datum_scene``): a 70 m drift in TLS_GLOBAL,
the session's synthetic 0C e57_pinhole dataset (``dataset_small``, read only; tests that change a
dataset copy it), an E57 tag set in TLS_GLOBAL and a reference cloud published with the M1a models
on top of it (the stand-ins for M1b's producers, §1.5), and a survey at a national-grid offset.
No real coordinates. Every CLI run asserts its exit code, that no traceback reached the console
and that the exit is never 1, 3 or 4 (P10-T124, §7.1 "exit 4 없음").
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
import typer
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.frames import SE3
from minegs.core.publish import publish_set as real_publish_set
from minegs.eval.register.initial_alignment import load_targets_csv
from minegs.eval.register.target_frame import require_role_frame
from minegs.site import datum as datum_mod
from minegs.site import ids
from minegs.site.csvio import points_csv_bytes, read_points_csv
from minegs.site.datum import datum_check, register_template, target_ranges
from minegs.site.fit import LAYOUT_GUIDANCE, rotation_angle_rad
from minegs.site.guard import minegs_strings
from minegs.site.records import DatumRecord, ReferenceCloudRecord, TagSetRecord, load_datum
from minegs.viz.wording import ranking_violations
from typer.testing import CliRunner

import phase10_scene as ps

CSVS = (DatumRecord.CONTROL_CSV, DatumRecord.CHECK_CSV, DatumRecord.PNP_CSV)
#: The §6.0 fields a producer sets; the rest of a record is its body.
COMMON = {
    "schema_version",
    "created_at",
    "contract",
    "inputs",
    "members",
    "publish_method",
    "provenance",
}


def _runner() -> CliRunner:
    try:
        return CliRunner(mix_stderr=False)
    except TypeError:
        return CliRunner()


def _flat(text: str) -> str:
    return " ".join(text.split())


#: SGR colour codes. Typer forces a colour terminal when GITHUB_ACTIONS / FORCE_COLOR / PY_COLORS
#: is set (as in CI) and then splits option names such as "--out-root" with these codes.
_SGR = re.compile(r"\x1b\[[0-9;]*m")


def run(*argv: str):
    res = _runner().invoke(app, list(argv), env={"COLUMNS": "400"})
    err = res.stderr if res.stderr_bytes is not None else ""
    assert "Traceback" not in res.output and "Traceback" not in err, res.output + err
    assert res.exit_code in (0, 2), (res.exit_code, res.output + err)  # never 1, 3 or 4
    return res, err


def check(site_yaml: Path, out: Path | None = None, *, code: int = 0) -> tuple[str, str]:
    """Run ``site datum-check``; (stdout, flattened stderr)."""
    argv = ["site", "datum-check", str(site_yaml)]
    if out is not None:
        argv += ["--out-root", str(out)]
    res, err = run(*argv)
    assert res.exit_code == code, res.stdout + err
    return res.stdout, _flat(err)


def refused(site_yaml: Path, out: Path | None = None, *fragments: str) -> tuple[str, str]:
    stdout, err = check(site_yaml, out, code=2)
    for f in fragments:
        assert f in err, (f, err)
    if out is not None:
        assert not any(out.glob("datum_*")), "a refusal writes nothing"
    return stdout, err


def scene(tmp_path: Path, dataset_small, name: str = "s", **kw):
    return ps.datum_scene(tmp_path / name, dataset_small.dataset_dir, **kw)


def only_set(out: Path) -> Path:
    sets = sorted(out.glob("datum_*"))
    assert len(sets) == 1, sets
    return sets[0]


def published(out: Path) -> DatumRecord:
    return load_datum(only_set(out)).record


def body_of(cls, directory: Path, id_field: str):
    """The body and member bytes of a published set (to publish a changed copy)."""
    rec = cls.model_validate_json((directory / cls.RECORD_FILE).read_bytes())
    body = rec.model_dump(mode="json", exclude={*COMMON, id_field})
    members = [(m.name, (directory / m.name).read_bytes()) for m in rec.members]
    return body, members


def _nulls_have_reasons(data):
    """§6.0: every null of a record is named in its object's null_reasons."""
    if isinstance(data, dict):
        reasons = data.get("null_reasons", {})
        for k, v in data.items():
            if v is None:
                assert k in reasons, (k, data)
            _nulls_have_reasons(v)
    elif isinstance(data, list):
        for v in data:
            _nulls_have_reasons(v)


def _shift_rows(rows: dict, tag: str, corners: tuple[str, ...], d) -> None:
    for c in corners:
        rows[f"{tag}.{c}"] = rows[f"{tag}.{c}"] + np.asarray(d, dtype=float)


def _survey_ctr(rows: dict, tag: str) -> np.ndarray:
    mids = [(rows[f"{tag}.c0"] + rows[f"{tag}.c2"]) / 2]
    if f"{tag}.c1" in rows:
        mids.append((rows[f"{tag}.c1"] + rows[f"{tag}.c3"]) / 2)
    return np.mean(mids, axis=0)


# ---------------------------------------------------------------- the pass path


def test_a_survey_datum_passes_and_publishes_its_record(tmp_path, dataset_small):
    """Basis survey (P10-1 (a)): the three CSVs, then datum.json. The control and check CSVs are
    the survey ``.ctr`` moved by the SE3 into TLS_GLOBAL (``load_targets_csv`` reads them, their
    frame column is TLS_GLOBAL for P10-19); every control residual and LOO is recorded; the
    register template is ``known_target`` with the ``_reg`` cloud and no ICP or gate flag (AD-32,
    P10-17); the TLS_GLOBAL definition is the dataset's."""
    sc = scene(tmp_path, dataset_small)
    out = tmp_path / "out"
    stdout, _ = check(sc.write(), out)
    d = only_set(out)
    rec = published(out)
    assert sorted(p.name for p in d.iterdir()) == sorted([*CSVS, "datum.json"])
    assert rec.basis == "survey" and rec.frame == "TLS_GLOBAL" and rec.target_ranges_m is None
    assert rec.null_reasons == {"target_ranges_m": "basis_survey"}
    T = SE3.from_matrix(rec.fit.T_tls_from_survey)
    control = load_targets_csv(d / DatumRecord.CONTROL_CSV)
    assert list(control) == [f"{t}.ctr" for t in ps.CONTROL]
    assert require_role_frame(d / DatumRecord.CONTROL_CSV, "targets_tls") == "TLS_GLOBAL"
    for t in ps.CONTROL:
        want = T.apply(_survey_ctr(sc.survey_rows, t))
        assert np.allclose(control[f"{t}.ctr"], want, rtol=0, atol=1e-9)
    check_rows = read_points_csv(d / DatumRecord.CHECK_CSV, frame="TLS_GLOBAL", kind="ctr")
    assert list(check_rows) == [f"{t}.ctr" for t in ps.CHECK]
    assert set(rec.fit.control_residual_m) == set(rec.fit.loo_residual_m) == set(ps.CONTROL)
    assert set(rec.fit.check_residual_m) == set(ps.CHECK)
    assert max(rec.fit.loo_residual_m.values()) < 0.10
    assert rec.fit.reflection_test.verdict == "proper"
    template = rec.register_command_template
    assert template == register_template("survey", rec.datum_id, None)
    assert "--basis known_target" in template and "--target-ranges-m" not in template
    assert "--reference-ply REF_DIR/reference_TLS_GLOBAL_reg.ply" in template
    assert not re.search(r"--icp|--max-|--min-|--overwrite", template)
    assert f"SITE_DIR/out/registration/SENSOR_ID_{rec.datum_id}/" in template
    tls = rec.tls_global_definition
    assert tls.dataset_id == sc.binding["dataset_id"]
    assert tls.manifest_sha256 == sc.binding["manifest_sha256"]
    assert tls.build_config_sha256 == sc.binding["build_config_sha256"]
    assert tls.camera_mode == "e57_pinhole" and tls.source_frame_mode == "explicit_identity"
    assert rec.survey.frame_label == "SITE_DATUM" and rec.survey.k is None
    assert rec.survey.null_reasons == {"k": "local_ground"}
    assert rec.e57_tags.origin == "triangulated"
    assert rec.e57_tags.tags_json_sha256 == sc.e57.record_sha256
    assert rec.reference_cloud.reference_json_sha256 == sc.ref.record_sha256
    assert [i.role for i in rec.inputs] == [
        "e57_dataset",
        "build_config",
        "reference_cloud",
        "e57_tags",
        "survey",
        "centerline",
    ]
    assert rec.inputs[4].path_as_given == "survey/측량.csv"
    assert f"datum id {rec.datum_id}" in stdout and "site datum-check: pass; wrote" in stdout


def test_read_only_without_out_root_writes_nothing(tmp_path, dataset_small):
    """§7.1: without ``--out-root`` the command prints the layout and fit report and writes
    nothing (the tree is the same before and after)."""
    sc = scene(tmp_path, dataset_small)
    site_yaml = sc.write()
    before = sorted((p.relative_to(tmp_path), p.stat().st_mtime_ns) for p in tmp_path.rglob("*"))
    stdout, _ = check(site_yaml)
    after = sorted((p.relative_to(tmp_path), p.stat().st_mtime_ns) for p in tmp_path.rglob("*"))
    assert before == after
    assert "out-root none (read only; nothing is written)" in stdout
    assert "fit SE3 survey -> TLS_GLOBAL on 5 control .ctr" in stdout
    assert "layout of the control .ctr: n_control 5" in stdout
    assert stdout.rstrip().endswith("site datum-check: pass; no --out-root, so nothing was written")


def test_pilot_without_e57_pins_is_exit_2_naming_every_pin(tmp_path):
    """§1.5 / AC-2: before M1b the pilot's datum-check is the refusal of the missing E57 side,
    every missing pin named in one message, nothing computed or written."""
    root = tmp_path / "pilot"
    site_yaml = ps.write_site(root)  # e57_dataset, survey, centerline; no E57 side
    stdout, err = refused(
        site_yaml,
        tmp_path / "out",
        "ingest tags triangulate --e57-dataset",
        "site reference-cloud",
    )
    missing = err.split("and they are not: ")[1].split(". The E57 side")[0]
    assert "datum.reference_cloud" in missing and "datum.e57_tags" in missing
    for pinned in ("datum.e57_dataset", "datum.survey", "datum.centerline"):
        assert pinned not in missing
    assert stdout == ""
    bare = ps.site_dict(root)
    bare["datum"] = {"basis": "survey"}
    _, err = refused(ps.dump_site(root / "bare.yaml", bare), None)
    missing = err.split("and they are not: ")[1].split(". The E57 side")[0]
    for pin in (
        "datum.e57_dataset",
        "datum.reference_cloud",
        "datum.e57_tags",
        "datum.survey",
        "datum.centerline",
    ):
        assert pin in missing, pin


def test_a_datum_input_changed_after_its_pin_is_sha256_mismatch(tmp_path, dataset_small):
    """P10-T34 for datum-check: a survey CSV or centerline changed after site.yaml pinned it is
    exit 2 "sha256 mismatch"; only the datum inputs are verified (a sensor pin that no longer
    holds does not concern the datum)."""
    sc = scene(tmp_path, dataset_small)
    site_yaml = sc.write()
    with open(sc.root / "centerline.csv", "ab") as fh:
        fh.write(b"70.0,0.0,2.5\n")
    refused(site_yaml, tmp_path / "out", "datum.centerline: sha256 mismatch")
    sc = scene(tmp_path, dataset_small, "sensor")
    sc.site["sensors"][1]["artifacts"]["frameset"] = ps.artifact_dir(
        sc.root, "theta/fs", "frameset.json"
    )
    site_yaml = sc.write()
    (sc.root / "theta" / "fs" / "frameset.json").write_bytes(b"{} changed\n")
    check(site_yaml, tmp_path / "out_sensor")


# ---------------------------------------------------------------- the survey CSV (§6.6)


@pytest.mark.parametrize(
    "bad", ["T01.c0", "t1.C0", "T1.ctr ", "T1.ctr"], ids=["zero_padded", "case", "space", "ctr"]
)
def test_t30_survey_id_variants_through_datum_check(tmp_path, dataset_small, bad):
    """P10-T30: ``T01.c0``, ``t1.C0``, ``T1.ctr `` in the survey CSV (the detector writes
    ``T1.c0``): exit 2 naming the id; never a silent drop."""
    sc = scene(tmp_path, dataset_small)
    rows = dict(sc.survey_rows)
    rows[bad] = rows.pop("T1.c0")
    sc.repin("survey", ps.corner_csv(rows))
    refused(sc.write(), tmp_path / "out", repr(bad))


def test_t31_cp949_survey_is_exit_2(tmp_path, dataset_small):
    """P10-T31 (survey part): a cp949 survey CSV is exit 2 without a traceback; the same rows as
    UTF-8 with a BOM and CRLF lines under ``…/현장 1/`` read."""
    sc = scene(tmp_path, dataset_small)
    text = ps.corner_csv(sc.survey_rows).decode("utf-8") + "T1.c9,측량,,\n"
    sc.repin("survey", text.encode("cp949"))
    refused(sc.write(), tmp_path / "out", "is not UTF-8 text", "CSV UTF-8")
    ok = scene(tmp_path, dataset_small, "현장 1")
    ok.repin("survey", ps.corner_csv(ok.survey_rows, newline="\r\n", bom=True))
    check(ok.write(), tmp_path / "ok")


def test_survey_rows_of_tags_outside_the_site_are_refused(tmp_path, dataset_small):
    sc = scene(tmp_path, dataset_small)
    rows = {**sc.survey_rows, "T42.c0": np.array([1.0, 2.0, 3.0])}
    sc.repin("survey", ps.corner_csv(rows))
    refused(sc.write(), None, "T42.c0", "not in site.yaml tags.ids")


def test_t39_adjacent_corner_diagonal_and_midpoint_disagreement(tmp_path, dataset_small):
    """P10-T39 / TH13: an adjacent corner named as the diagonal partner →
    ``diagonal_length_mismatch``; two surveyed diagonals whose midpoints are 15 mm apart → exit 2
    (``diagonal_midpoint_mismatch``); a tag with no complete diagonal → exit 2. Every computed
    diagonal is printed."""

    def swap(rows):
        rows["T1.c1"], rows["T1.c2"] = rows["T1.c2"], rows["T1.c1"]

    sc = scene(tmp_path, dataset_small, "adj", survey_edit=swap)
    stdout, err = refused(sc.write(), tmp_path / "out", "diagonal_length_mismatch: survey T1")
    assert "an adjacent corner named as its diagonal partner" in err
    assert re.search(r"T1: diagonals c0c2,c1c3; length error c0c2 -8\d\.\d+ mm", stdout), stdout

    def offset(rows):
        _shift_rows(rows, "T3", ("c1", "c3"), (0.015, 0.0, 0.0))

    sc = scene(tmp_path, dataset_small, "mid", survey_edit=offset)
    stdout, err = refused(sc.write(), tmp_path / "out", "diagonal_midpoint_mismatch: survey T3")
    assert "limit 10 mm" in err
    m = re.search(r"T3: .*midpoint disagreement ([0-9.]+) mm", stdout)
    assert m is not None and float(m.group(1)) > 10.0, stdout

    def lone(rows):
        del rows["T0.c2"]

    sc = scene(tmp_path, dataset_small, "lone", survey_edit=lone)
    refused(sc.write(), None, "no_complete_diagonal: survey T0")


def test_t40_neu_declared_enu_is_the_axis_message(tmp_path, dataset_small):
    """P10-T40: a NEU survey declared ENU is exit 2 with the reflection test's axis message
    (X=북/Y=동), not only a residual; the same file declared NEU is accepted and the swap
    recorded."""
    sc = scene(tmp_path, dataset_small, "enu", axis_order="NEU", declared_axis_order="ENU")
    stdout, _ = refused(sc.write(), tmp_path / "out", "axis_order:", "X=북/Y=동")
    assert "reflection test: rms proper" in stdout and ": mirror" in stdout
    sc = scene(tmp_path, dataset_small, "neu", axis_order="NEU", declared_axis_order="NEU")
    out = tmp_path / "ok"
    stdout, _ = check(sc.write(), out)
    assert "axis_order NEU (columns x and y swapped to ENU)" in stdout
    rec = published(out)
    assert rec.survey.axis_order == "NEU" and rec.fit.reflection_test.verdict == "proper"


def test_t41_unit_coordinate_kind_and_grid_scale(tmp_path, dataset_small):
    """P10-T41: feet and mm surveys are exit 2 naming the unit (|s − 1| > 0.01); a missing
    coordinate_kind is exit 2; a projected_grid survey with k = 0.9996 is converted and k
    recorded; the same coordinates declared local_ground are accepted with the ≈ 400 ppm Sim(3)
    scale recorded (the documented limit); a declared k outside (0.99, 1.01) is exit 2."""
    for name, scale in (("feet", 1 / 0.3048), ("mm", 1000.0)):
        sc = scene(tmp_path, dataset_small, name, unit_scale=scale)
        refused(sc.write(), tmp_path / "out", "unit_or_grid_scale:", "feet or mm")
    sc = scene(tmp_path, dataset_small, "nokind")
    del sc.site["datum"]["survey"]["coordinate_kind"]
    refused(sc.write(), None, "datum.survey.coordinate_kind")

    grid = scene(
        tmp_path,
        dataset_small,
        "grid",
        grid_k=0.9996,
        coordinate_kind="projected_grid",
        declared_k=0.9996,
    )
    check(grid.write(), tmp_path / "grid_out")
    rec = published(tmp_path / "grid_out")
    assert rec.survey.coordinate_kind == "projected_grid" and rec.survey.k == 0.9996
    assert abs(rec.fit.sim3_diag.scale - 1.0) < 2e-4

    local = scene(tmp_path, dataset_small, "local", grid_k=0.9996)
    check(local.write(), tmp_path / "local_out")
    rec = published(tmp_path / "local_out")
    assert rec.survey.coordinate_kind == "local_ground" and rec.survey.k is None
    assert 3.0e-4 < abs(rec.fit.sim3_diag.scale - 1.0) < 5.0e-4

    wide = scene(
        tmp_path,
        dataset_small,
        "wide",
        grid_k=1.02,
        coordinate_kind="projected_grid",
        declared_k=1.02,
    )
    refused(wide.write(), None, "grid_scale_out_of_range", "(0.99, 1.01)")


def test_t42_one_control_moved_0_15_m_fails_loo_by_name(tmp_path, dataset_small):
    """P10-T42 / TH16: the survey of control T8 moved 0.15 m (scene seed 7): its in-fit residual is
    under 0.10 m, so only the leave-one-out residual names it (exit 2); nothing is dropped."""

    def move(rows):
        _shift_rows(rows, "T8", ("c0", "c2"), (0.0, 0.0, 0.15))

    sc = scene(tmp_path, dataset_small, survey_edit=move)
    stdout, err = refused(sc.write(), tmp_path / "out", "loo_residual: T8")
    m = re.search(r"T8: residual ([0-9.e-]+) m, leave-one-out ([0-9.e-]+) m", stdout)
    assert m is not None, stdout
    assert float(m.group(1)) < 0.10 <= float(m.group(2))
    assert "nothing is dropped" in err


# ---------------------------------------------------------------- the E57 side


def test_t43_rejected_e57_control_tag_is_not_intersected_away(tmp_path, dataset_small):
    """P10-T43: a control tag the E57 tag set rejected is exit 2 by name; the datum is not fitted
    on the tags both sides happen to have. A split tag missing from the tag set likewise."""
    sc = scene(tmp_path, dataset_small, e57_rejected=("T2",))
    stdout, _ = refused(sc.write(), tmp_path / "out", "missing_split_tag", "T2 (too_few_centres)")
    assert "T2: rejected on the E57 side (too_few_centres)" in stdout
    assert "fit SE3" not in stdout

    def drop(corners):
        del corners["T5"]

    sc = scene(tmp_path, dataset_small, "drop", e57_edit=drop)
    refused(sc.write(), None, "missing_split_tag: the E57 side has no T5")


def test_t44_sfm_internal_tags_json_as_e57_side(tmp_path, dataset_small):
    """P10-T44: an SFM_INTERNAL tags.json pinned as the E57 side is exit 2 (frame check)."""
    sc = scene(tmp_path, dataset_small, e57_form="sfm_internal")
    refused(sc.write(), tmp_path / "out", "frame SFM_INTERNAL", "TLS_GLOBAL tag set")


def test_t49_e57_side_25_mm_long(tmp_path, dataset_small):
    """P10-T49 / TH12: an E57 tag whose triangulated side is 25 mm longer than declared is exit 2
    naming it."""

    def stretch(corners):
        u = np.array([0.0125, 0.0, 0.0])
        for c, sign in (("c0", -1), ("c3", -1), ("c1", 1), ("c2", 1)):
            corners["T6"][c] = corners["T6"][c] + sign * u

    sc = scene(tmp_path, dataset_small, e57_edit=stretch)
    stdout, _ = refused(sc.write(), tmp_path / "out", "e57_side_length: T6 +25 mm")
    assert re.search(r"T6: side error \+25 mm \(limit 20 mm\) over", stdout), stdout


def test_t48_picked_csv_binding(tmp_path, dataset_small):
    """P10-T48 / §6.7: a picked CSV whose picked_in_sha256 is not the bound reference cloud's is
    exit 2; the right one records TLS_GLOBAL and origin picked_by_human; an adjacent-pair
    mislabel is exit 2 even at the 40 mm picked tolerance (TH14)."""
    wrong = scene(
        tmp_path, dataset_small, "wrong", basis="e57", e57_form="picked", picked_in="ab" * 32
    )
    refused(wrong.write(), tmp_path / "out", "picked_in_sha256", "reference_TLS_GLOBAL.ply")
    good = scene(tmp_path, dataset_small, "good", basis="e57", e57_form="picked")
    out = tmp_path / "good_out"
    check(good.write(), out)
    rec = published(out)
    full = ps.bsha((good.ref.directory / "reference_TLS_GLOBAL.ply").read_bytes())
    assert rec.frame == "TLS_GLOBAL" and rec.e57_tags.origin == "picked_by_human"
    assert rec.e57_tags.tags_json_sha256 is None
    assert rec.e57_tags.picked.picked_in_sha256 == full == rec.reference_cloud.full_sha256
    assert rec.e57_tags.picked.sha256 == ps.bsha((good.root / "picked.csv").read_bytes())
    assert {p.origin for p in rec.pnp_points.per_tag.values()} == {"picked_by_human"}
    assert [i.role for i in rec.inputs][3] == "picked"

    def mislabel(rows):
        rows["T3.c1"], rows["T3.c2"] = rows["T3.c2"], rows["T3.c1"]

    bad = scene(
        tmp_path, dataset_small, "bad", basis="e57", e57_form="picked", picked_edit=mislabel
    )
    refused(bad.write(), None, "diagonal_length_mismatch: picked T3", "limit 40 mm")


# ---------------------------------------------------------------- layout and centerline


def test_t45_centerline_moved_50_m(tmp_path, dataset_small):
    """P10-T45 / TH19: a centerline 50 m off the tags (a wrong frame) is exit 2
    ``centerline_not_in_tag_frame`` naming the tags."""
    sc = scene(tmp_path, dataset_small, centerline=((0.0, 50.0, 2.0), (70.0, 50.0, 2.0)))
    stdout, _ = refused(sc.write(), tmp_path / "out", "centerline_not_in_tag_frame:", "T0 5")
    assert re.search(r"T4: 5\d\.\d+ m from the centerline", stdout), stdout


def test_t46_layout_through_datum_check(tmp_path, dataset_small):
    """P10-T46 through the command (the full letter set is tests/test_phase10_fit.py): control on
    both walls at one height → near_coplanar; control within 0.3 m of one line → near_collinear;
    both messages carry the AD-5 guidance and every layout number is printed."""
    flat = {
        **ps.DATUM_TAGS,
        "T0": ((2.0, -2.5, 1.5), "left"),
        "T2": ((18.0, 2.5, 1.5), "right"),
        "T4": ((35.0, -2.5, 1.5), "left"),
        "T6": ((52.0, 2.5, 1.5), "right"),
        "T8": ((68.0, -2.5, 1.5), "left"),
    }
    sc = scene(tmp_path, dataset_small, "flat", tags=flat, survey_noise=0.0005, e57_noise=0.0005)
    stdout, err = refused(sc.write(), tmp_path / "out", "near_coplanar:", LAYOUT_GUIDANCE)
    assert "near_collinear" not in err
    assert re.search(
        r"layout of the control \.ctr: n_control 5, .*refused \(near_coplanar\)", stdout
    )
    line = {
        **ps.DATUM_TAGS,
        "T0": ((2.0, -0.3, 1.8), "left"),
        "T2": ((18.0, 0.2, 2.0), "left"),
        "T4": ((35.0, -0.1, 1.9), "left"),
        "T6": ((52.0, 0.3, 2.1), "left"),
        "T8": ((68.0, 0.0, 1.8), "left"),
    }
    sc = scene(tmp_path, dataset_small, "line", tags=line)
    _, err = refused(sc.write(), tmp_path / "out", "near_collinear:", LAYOUT_GUIDANCE)
    for word in ("opposite wall", "another height", "ceiling"):
        assert word in err


def test_target_ranges_are_the_merged_union_of_control_chainage_half_metres():
    """TH18 / D21: ``lo:hi`` pairs of ``[ch − 0.5, ch + 0.5]``, overlapping or touching ones
    merged (the DatumRecord needs ascending, disjoint ``lo < hi`` pairs)."""
    assert target_ranges([10.0, 2.0], 0.5) == "1.5:2.5,9.5:10.5"
    assert target_ranges([2.0, 2.6, 3.0], 0.5) == "1.5:3.5"
    assert target_ranges([2.0, 3.0], 0.5) == "1.5:3.5"


# ---------------------------------------------------------------- basis e57, PnP


def test_t47_basis_e57_ranges_ids_shas_and_no_site_yaml_binding(tmp_path, dataset_small):
    """P10-T47: basis e57 → ``target_ranges_m`` is exactly the control chainages ± 0.5 m; the
    control/check CSV ids are the split; datum.json records both CSV sha256s, the split_sha256
    (AD-13, recomputed here by hand) and the tag_spec_sha256, and has no ``site_yaml_sha256``.
    Pinned into site.yaml, ``site validate`` sees it valid after a new description and a new
    sensor pin, and a datum-check rerun gives the same id (the site.yaml sha256 is no id input)."""
    sc = scene(tmp_path, dataset_small, basis="e57")
    out = sc.root / "out"
    site_yaml = sc.write()
    check(site_yaml, out)
    d = only_set(out)
    raw = (d / "datum.json").read_text(encoding="utf-8")
    assert "site_yaml_sha256" not in raw
    rec = published(out)
    ch = rec.layout.chainage_m
    assert list(ch) == ps.CONTROL
    want = ",".join(f"{c - 0.5!r}:{c + 0.5!r}" for c in sorted(ch.values()))
    assert rec.target_ranges_m == want
    assert f"--target-ranges-m {want}" in rec.register_command_template
    assert "--basis sim3_to_tls" in rec.register_command_template
    assert list(load_targets_csv(d / DatumRecord.CONTROL_CSV)) == [f"{t}.ctr" for t in ps.CONTROL]
    assert list(load_targets_csv(d / DatumRecord.CHECK_CSV)) == [f"{t}.ctr" for t in ps.CHECK]
    for name, key in zip(
        CSVS, ("control_csv_sha256", "check_csv_sha256", "pnp_points_csv_sha256"), strict=True
    ):
        assert getattr(rec.outputs, key) == hashlib.sha256((d / name).read_bytes()).hexdigest()
    by_hand = json.dumps(
        {"control": ps.CONTROL, "check": ps.CHECK, "photo": []},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    assert rec.split_sha256 == hashlib.sha256(by_hand).hexdigest()
    spec = {"family": "tag36h11", "side_m": dict.fromkeys(ps.SPLIT_IDS, 0.2), "ids": ps.SPLIT_IDS}
    assert rec.tag_spec_sha256 == hashlib.sha256(ids.canonical_bytes(spec)).hexdigest()
    assert rec.survey is None and rec.fit is None
    assert rec.null_reasons == {"survey": "basis_e57", "fit": "basis_e57"}
    rows = read_points_csv(d / DatumRecord.CONTROL_CSV, frame="TLS_GLOBAL", kind="ctr")
    for t in ps.CONTROL:
        e57_ctr = np.mean([sc.e57_corners[t][k] for k in ids.CORNERS], axis=0)
        assert np.allclose(rows[f"{t}.ctr"], e57_ctr, rtol=0, atol=1e-9)

    sc.site["datum"]["record"] = {
        "path": d.relative_to(sc.root).as_posix(),
        "record_sha256": load_datum(d).record_sha256,
    }
    sc.site["description"] = "다른 설명 (edited after datum-check)"
    sc.site["sensors"][1]["artifacts"]["frameset"] = ps.artifact_dir(
        sc.root, "theta/fs", "frameset.json"
    )
    site_yaml = sc.write()
    res, err = run("site", "validate", str(site_yaml))
    assert res.exit_code == 0, res.stdout + err
    assert "split_sha256, tag_spec_sha256, basis and datum inputs agree" in res.stdout
    _, err = check(site_yaml, out, code=2)
    assert f"already computed at {d}" in err


def test_t50_pnp_points(tmp_path, dataset_small):
    """P10-T50 / AD-22: (a) survey: a tag surveyed on one diagonal has 2 corner rows, one with
    four corners 4, never a ``.ctr`` row and never an invented corner (the rows are the surveyed
    corners of complete diagonals moved by the SE3; a third corner without its diagonal partner
    is reported and not used, AD-22 "대각 하나면 2 개"); a photo tag missing from the survey is
    exit 2 by name. (b) basis e57: the E57 tag set's triangulated corners; datum.json names each
    tag's corners and origin."""
    tags = {**ps.DATUM_TAGS, "T9": ((30.0, 2.5, 1.8), "right")}
    sc = scene(
        tmp_path,
        dataset_small,
        "a",
        tags=tags,
        photo=("T9",),
        survey_corners={"T1": ("c0", "c1", "c2")},
    )
    out = tmp_path / "a_out"
    stdout, _ = check(sc.write(), out)
    assert "T1.c1: surveyed without its diagonal partner; not used" in stdout
    d = only_set(out)
    rec = published(out)
    rows = read_points_csv(d / DatumRecord.PNP_CSV, frame="TLS_GLOBAL", kind="corner")
    assert not any(pid.endswith(".ctr") for pid in rows)
    T = SE3.from_matrix(rec.fit.T_tls_from_survey)
    for t in [*ps.SPLIT_IDS, "T9"]:
        given = sorted(pid for pid in sc.survey_rows if pid.startswith(f"{t}."))
        if t == "T1":
            given = ["T1.c0", "T1.c2"]
        assert sorted(pid for pid in rows if pid.startswith(f"{t}.")) == given
        assert rec.pnp_points.per_tag[t].corners == [p.split(".")[1] for p in given]
        assert rec.pnp_points.per_tag[t].origin == "survey"
        for pid in given:
            assert np.allclose(rows[pid], T.apply(sc.survey_rows[pid]), rtol=0, atol=1e-9)
    assert len([p for p in rows if p.startswith("T0.")]) == 2  # control: one diagonal
    assert len([p for p in rows if p.startswith("T3.")]) == 4  # check: four corners
    assert rec.survey.per_tag["T1"].diagonals_used == ["c0c2"]
    assert rec.split.photo == ["T9"] and "T9" in rec.survey.per_tag

    missing = scene(
        tmp_path, dataset_small, "m", tags=tags, photo=("T9",), survey_corners={"T9": ()}
    )
    refused(missing.write(), None, "missing_split_tag: the survey has no T9")

    e57 = scene(tmp_path, dataset_small, "b", basis="e57")
    out = tmp_path / "b_out"
    check(e57.write(), out)
    d = only_set(out)
    rec = published(out)
    rows = read_points_csv(d / DatumRecord.PNP_CSV, frame="TLS_GLOBAL", kind="corner")
    assert len(rows) == 4 * len(ps.SPLIT_IDS)
    for t in ps.SPLIT_IDS:
        assert rec.pnp_points.per_tag[t].corners == list(ids.CORNERS)
        assert rec.pnp_points.per_tag[t].origin == "e57_triangulated"
        for c in ids.CORNERS:
            assert rows[f"{t}.{c}"] == tuple(float(v) for v in e57.e57_corners[t][c])


# ---------------------------------------------------------------- the consumed records


def _set_config(ds: Path, edit) -> None:
    """Edit build_config.json's config and re-bind the manifest's config_hash to it."""
    from minegs.core.config import config_hash

    bc = json.loads((ds / "build_config.json").read_text(encoding="utf-8"))
    edit(bc["config"])
    (ds / "build_config.json").write_text(json.dumps(bc, indent=2) + "\n", encoding="utf-8")
    man = json.loads((ds / "manifest.json").read_text(encoding="utf-8"))
    man["provenance"]["config_hash"] = config_hash(bc["config"])
    (ds / "manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")


def test_the_tls_global_dataset_must_be_a_verified_e57_pinhole_declaration(tmp_path, dataset_small):
    """AD-7 / §6.9 ``tls_global_definition``: an e57_spherical declaration and a build_config that
    is not the manifest's are exit 2."""
    ds = tmp_path / "sph" / "dataset"
    shutil.copytree(dataset_small.dataset_dir, ds)
    _set_config(ds, lambda c: c["camera"].update(mode="e57_spherical"))
    sc = ps.datum_scene(tmp_path / "sph", ds)
    refused(sc.write(), None, "camera.mode is 'e57_spherical'")
    ds = tmp_path / "foreign" / "dataset"
    shutil.copytree(dataset_small.dataset_dir, ds)
    sc = ps.datum_scene(tmp_path / "foreign", ds)
    bc = json.loads((ds / "build_config.json").read_text(encoding="utf-8"))
    bc["config"]["dataset_id"] = "another"
    (ds / "build_config.json").write_text(json.dumps(bc) + "\n", encoding="utf-8")
    refused(sc.write(), None, "config_hash")


def test_the_reference_cloud_is_the_datasets_float64_tls_global_cloud(tmp_path, dataset_small):
    """§6.8 / §8.3: a reference cloud of another dataset, one without its frame comment and one
    in float32 are each exit 2."""
    sc = scene(tmp_path, dataset_small)
    body, members = body_of(ReferenceCloudRecord, sc.ref.directory, "ref_id")
    other = ps.publish_record(
        sc.root / "in_other", ReferenceCloudRecord, {**body, "dataset_id": "another_ds"}, members
    )
    sc.pin_dir("reference_cloud", other)
    refused(sc.write(), None, "not the reference cloud of datum.e57_dataset", "'another_ds'")
    ply = members[0][1]
    for name, bad, fragment in (
        ("nocomment", ply.replace(b"comment minegs frame=TLS_GLOBAL\n", b""), "frame comment"),
        ("float", ply.replace(b"property double", b"property float"), "float64"),
    ):
        changed = {
            **body,
            "full": {**body["full"], "sha256": ps.bsha(bad)},
            "reg_subsample": {**body["reg_subsample"], "sha256": ps.bsha(bad)},
        }
        pub = ps.publish_record(
            sc.root / f"in_{name}",
            ReferenceCloudRecord,
            changed,
            [(n, bad) for n, _ in members],
        )
        sc.pin_dir("reference_cloud", pub)
        refused(sc.write(), None, "datum.reference_cloud", fragment)


def test_the_e57_tag_set_is_triangulated_in_the_datum_dataset(tmp_path, dataset_small):
    """§6.9: an E57 tag set of another dataset (manifest sha256) is exit 2; so is one whose CSVs
    do not hold its tags.json values."""
    sc = scene(tmp_path, dataset_small)
    body, members = body_of(TagSetRecord, sc.e57.directory, "tagset_id")
    body["pose_source"]["manifest_sha256"] = "cd" * 32
    pub = ps.publish_record(sc.root / "in_other", TagSetRecord, body, members)
    sc.pin_dir("e57_tags", pub)
    refused(sc.write(), None, "was not triangulated in datum.e57_dataset", "manifest_sha256")

    body, members = body_of(TagSetRecord, sc.e57.directory, "tagset_id")
    rows = read_points_csv(dict(members)["targets_TLS_GLOBAL.csv"], frame="TLS_GLOBAL", kind="ctr")
    rows["T0.ctr"] = (rows["T0.ctr"][0] + 1.0, *rows["T0.ctr"][1:])
    targets = points_csv_bytes(rows, "TLS_GLOBAL", "ctr")  # canonical, but not tags.json's T0
    members = [(n, targets if n == "targets_TLS_GLOBAL.csv" else b) for n, b in members]
    body["outputs"] = [
        {**o, "sha256": ps.bsha(targets)} if o["file"] == "targets_TLS_GLOBAL.csv" else o
        for o in body["outputs"]
    ]
    pub = ps.publish_record(sc.root / "in_csv", TagSetRecord, body, members)
    sc.pin_dir("e57_tags", pub)
    refused(sc.write(), None, "does not hold the values of tags.json")


# ---------------------------------------------------------------- G1-M1a-datum (end to end)


@pytest.mark.parametrize("seed", [7, 8, 9])
def test_g1_m1a_datum(tmp_path, dataset_small, seed):
    """G1-M1a-datum through the command: survey at a national-grid offset (~5e5 m) with a random
    azimuth, corners 2 mm/axis, E57 ``.ctr`` 3 mm/axis. Recorded fit: rotation ≤ 4 mrad, the fit
    at the control centroid ≤ 15 mm, every control LOO < 0.10 m, reflection test negative."""
    sc = scene(tmp_path, dataset_small, seed=seed)
    survey_xy = np.abs(np.array(list(sc.survey_rows.values()))[:, :2])
    assert survey_xy.min() > 4e5  # national-grid size
    out = tmp_path / "out"
    check(sc.write(), out)
    rec = published(out)
    T = SE3.from_matrix(rec.fit.T_tls_from_survey)
    truth = sc.T_tls_from_survey
    assert rotation_angle_rad(T.R, truth.R) <= 4e-3
    centroid = np.array([_survey_ctr(sc.survey_rows, t) for t in ps.CONTROL]).mean(axis=0)
    assert np.linalg.norm(T.apply(centroid) - truth.apply(centroid)) <= 0.015
    assert max(rec.fit.loo_residual_m.values()) < 0.10
    assert rec.fit.reflection_test.verdict == "proper"
    assert rec.fit.reflection_test.rms_reflect > rec.fit.reflection_test.rms_proper


# ---------------------------------------------------------------- P10-T117–T124 for datum_


def test_datum_outputs_pass_ranking_and_write_once(tmp_path, dataset_small):
    """P10-T117: a rerun, an empty ``datum_<id>/`` and a rerun after a non-id input changed (a
    reference PLY, bound only through reference.json) are exit 2 "already computed" before any
    input is read; bytes and mtime unchanged. P10-T120: record strings, CSVs and console pass
    AD-25. P10-T122: no NaN/Infinity token, every null with its reason. P10-T123: no maturity
    field, no G2 with PASS, ``contract`` exactly its two keys, the M0 thresholds."""
    sc = scene(tmp_path, dataset_small, frame_label=None)
    site_yaml = sc.write()
    out = tmp_path / "out"
    stdout, _ = check(site_yaml, out)
    d = only_set(out)
    rec_file = d / "datum.json"
    before = (rec_file.read_bytes(), rec_file.stat().st_mtime_ns)
    _, err = check(site_yaml, out, code=2)
    assert f"already computed at {d}" in err
    empty = tmp_path / "out_empty"
    (empty / d.name).mkdir(parents=True)
    _, err = check(site_yaml, empty, code=2)
    assert "already computed at" in err and list((empty / d.name).iterdir()) == []
    with open(sc.ref.directory / "reference_TLS_GLOBAL.ply", "ab") as fh:
        fh.write(b"\0")  # not an id input: the refusal comes before the cloud is read
    _, err = check(site_yaml, out, code=2)
    assert "already computed at" in err and "mismatch" not in err and "changed" not in err
    assert (rec_file.read_bytes(), rec_file.stat().st_mtime_ns) == before

    raw = rec_file.read_text(encoding="utf-8")
    assert "NaN" not in raw and "Infinity" not in raw
    data = json.loads(raw)
    _nulls_have_reasons(data)
    assert data["survey"]["frame_label"] is None
    assert data["survey"]["null_reasons"] == {"k": "local_ground", "frame_label": "not_declared"}
    assert ranking_violations(minegs_strings(data, DatumRecord.VERBATIM_KEYS)) == []
    assert ranking_violations(stdout.splitlines()) == []
    for name in CSVS:
        assert ranking_violations([(d / name).read_text(encoding="utf-8")]) == []
    assert data["contract"] == {
        "document": "docs/PHASE10_CONTRACT.md",
        "thresholds_id": "phase10-m0",
    }
    assert not re.search(r"maturity|g1_|g2_|validated", raw, re.IGNORECASE)
    assert not ("G2" in raw and "PASS" in raw)
    th = data["thresholds"]
    assert th["thresholds_id"] == "phase10-m0" and th["max_loo_m"] == 0.1
    assert th["min_s3_s1"] == 0.005 and th["min_sigma3_m"] == 0.1 and th["max_side_err_mm"] == 20.0
    assert data["publish_method"] in ("link", "exclusive_create")
    assert [m["name"] for m in data["members"]] == list(CSVS)


#: The M0 values of every DatumRecord threshold (TH12–TH16, TH18, TH19, TH24; docs/PHASE10_CONTRACT.md
#: §5.1 at b8814fe :1575-1587), written out here so a changed constant fails (COORD A3).
M0_DATUM_THRESHOLDS = {
    "thresholds_id": "phase10-m0",
    "max_side_err_mm": 20.0,
    "survey_max_diag_err_m": 0.015,
    "survey_max_midpoint_m": 0.01,
    "picked_max_diag_err_m": 0.04,
    "picked_max_midpoint_m": 0.04,
    "min_control": 5,
    "min_check": 4,
    "min_coverage": 0.8,
    "min_s2_s1": 0.03,
    "min_s3_s1": 0.005,
    "min_sigma3_m": 0.1,
    "max_loo_m": 0.1,
    "max_scale_deviation": 0.01,
    "grid_k_open_interval": [0.99, 1.01],
    "target_half_width_m": 0.5,
    "max_centerline_distance_m": 10.0,
}


def test_t123_datum_record_names_every_m0_threshold(tmp_path, dataset_small):
    """P10-T123 (thresholds): the DatumRecord ``datum-check`` writes names every M0 value, and the
    layout and SE3 gates of ``minegs.site.fit`` use those same values."""
    from minegs.site import fit as sitefit

    out = tmp_path / "out"
    check(scene(tmp_path, dataset_small).write(), out)
    data = json.loads((only_set(out) / "datum.json").read_text(encoding="utf-8"))
    assert data["thresholds"] == M0_DATUM_THRESHOLDS
    assert (
        sitefit.MIN_CONTROL,
        sitefit.MIN_COVERAGE,
        sitefit.MIN_S2_S1,
        sitefit.MIN_S3_S1,
        sitefit.MIN_SIGMA3_M,
        sitefit.MAX_LOO_M,
        sitefit.MAX_SCALE_DEVIATION,
    ) == (5, 0.80, 0.03, 0.005, 0.10, 0.10, 0.01)


def test_free_text_never_reaches_the_console(tmp_path, dataset_small):
    """Critic should 5 / AD-25: site.yaml free text (frame_label, the picked CSV's tool and
    operator, the description) is kept verbatim where §6.9 names it and never printed, even when
    it holds ordering words."""
    sc = scene(tmp_path, dataset_small, frame_label="best route 최고")
    sc.site["description"] = "우수 현장 1위"
    out = tmp_path / "out"
    stdout, err = check(sc.write(), out)
    for text in ("best route", "최고", "우수", "1위"):
        assert text not in stdout and text not in err
    assert published(out).survey.frame_label == "best route 최고"
    picked = scene(tmp_path, dataset_small, "p", basis="e57", e57_form="picked")
    picked.site["datum"]["e57_tags"]["picked"]["tool"] = "the best picker"
    picked.site["datum"]["e57_tags"]["picked"]["operator"] = "우수한 작업자"
    stdout, err = check(picked.write(), tmp_path / "p_out")
    for text in ("best picker", "우수한"):
        assert text not in stdout and text not in err


def test_a_ranking_word_in_a_console_template_is_a_bug(tmp_path, dataset_small, monkeypatch):
    """P10-T120: a fixed template holding 'best' raises AssertionError (a bug, never exit 2)."""
    sc = scene(tmp_path, dataset_small)
    monkeypatch.setitem(
        datum_mod.TEMPLATES, "layout_tag", "    {tag}: best chainage {ch:.6g} m {lat:+.6g}"
    )
    with pytest.raises(AssertionError, match="best"):
        datum_check(sc.write(), tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_t118_recordless_e57_tags_and_reference_directories_are_incomplete(tmp_path, dataset_small):
    """P10-T118 (consumer half): a pinned ``tags_`` or ``ref_`` directory without its record is
    exit 2 naming it 미완료; nothing is read, written or deleted."""
    for key, record in (("e57", "tags.json"), ("ref", "reference.json")):
        sc = scene(tmp_path, dataset_small, key)
        directory = getattr(sc, key).directory
        (directory / record).unlink()
        refused(sc.write(), tmp_path / "out", "incomplete (미완료)", record)
        assert directory.is_dir()
    assert not (tmp_path / "out").exists()


def test_t118_an_exception_while_publishing_leaves_nothing(tmp_path, dataset_small, monkeypatch):
    """P10-T118 (a) for datum_: an exception after the first CSV leaves no record, no CSV and no
    directory."""

    def failing(*a, **kw):
        def boom(name):
            raise RuntimeError(f"injected after {name}")

        return real_publish_set(*a, **kw, _after_member=boom)

    sc = scene(tmp_path, dataset_small)
    monkeypatch.setattr(datum_mod, "publish_set", failing)
    with pytest.raises(
        RuntimeError, match=re.escape("injected after targets_TLS_GLOBAL_control.csv")
    ):
        datum_check(sc.write(), tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("which", ["survey", "ply", "e57_csv", "build_config"])
def test_t119_an_input_changed_before_publication_is_refused(
    tmp_path, dataset_small, monkeypatch, which
):
    """P10-T119 for datum_: the survey CSV, a reference PLY, an E57 tag set CSV or the dataset's
    build_config changed between their reading and the publication: exit 2, nothing published."""
    ds = tmp_path / "ds" / "dataset"
    shutil.copytree(dataset_small.dataset_dir, ds)
    sc = ps.datum_scene(tmp_path / "s", ds)
    target = {
        "survey": sc.root / "survey" / "측량.csv",
        "ply": sc.ref.directory / "reference_TLS_GLOBAL_reg.ply",
        "e57_csv": sc.e57.directory / "targets_TLS_GLOBAL.csv",
        "build_config": ds / "build_config.json",
    }[which]

    def editing(*a, **kw):
        def edit():
            with open(target, "ab") as fh:
                fh.write(b"\n")

        return real_publish_set(*a, **kw, _before_rehash=edit)

    monkeypatch.setattr(datum_mod, "publish_set", editing)
    with pytest.raises(ContractError, match="changed after it was read"):
        datum_check(sc.write(), tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_datum_check_needs_no_cv2_and_never_exits_4(tmp_path, dataset_small, monkeypatch):
    """§7.1 "exit 4 없음" (critic nit): with cv2 unimportable a passing datum is exit 0 and a
    refused one exit 2, never 4 (``run`` also asserts the exit is never 4)."""
    monkeypatch.setitem(sys.modules, "cv2", None)
    sc = scene(tmp_path, dataset_small)
    check(sc.write(), tmp_path / "out")
    sc = scene(tmp_path, dataset_small, "bad", e57_rejected=("T2",))
    refused(sc.write(), None, "missing_split_tag")
    refused(ps.write_site(tmp_path / "pilot"), None, "datum.reference_cloud")


def test_datum_check_cli_surface_and_help():
    """§7.1, §8.1 / P10-T117: ``site datum-check SITE.yaml [--out-root DIR]`` and nothing else (no
    --overwrite, --no-hash, --diagnostic or threshold option); the help passes AD-25."""
    cmd = typer.main.get_command(app).commands["site"].commands["datum-check"]
    assert sorted(p.name for p in cmd.params) == ["out_root", "site_yaml"]
    res, _ = run("site", "datum-check", "--help")
    plain = _SGR.sub("", res.output)
    assert res.exit_code == 0 and "--out-root" in plain
    assert ranking_violations([plain]) == []
    res, _ = run("site", "--help")
    assert "datum-check" in _SGR.sub("", res.output)
    res, err = run("site", "datum-check", "/nonexistent/site.yaml")
    assert res.exit_code == 2 and "no site.yaml there" in _flat(err)


def test_library_refusals_are_contract_errors(tmp_path):
    """P10-T124 at the library level: refusals are ContractError (exit 2), never a bare error."""
    with pytest.raises(ContractError):
        datum_check(tmp_path / "missing.yaml")
    with pytest.raises(ContractError, match=re.escape("datum.reference_cloud")):
        datum_check(ps.write_site(tmp_path / "pilot"))
