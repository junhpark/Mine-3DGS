"""site.yaml loader and ``minegs site validate`` (docs/PHASE10_CONTRACT.md §6.1, §7.1, AD-13, AD-25,
AD-26, AD-27, §8.3; P10-T12, P10-T28–P10-T37, P10-T47 (validate half), P10-T117 (CLI surface),
P10-T118 (consumer half), P10-T120, P10-T121, P10-T124, P10-T127 (first half), P10-T128).

Every site tree is synthetic and made in the test (``tests/phase10_scene.py``): no real
coordinates, survey or capture. Every CLI run asserts its exit code and that no traceback
reached the console (P10-T124); refusals also assert that nothing was printed on stdout.
"""

from __future__ import annotations

import copy
import hashlib
import os
import re
import sys
from pathlib import Path

import pytest
import typer
from minegs.cli.main import app
from minegs.core.errors import ContractError, ProtocolViolation
from minegs.site import ids
from minegs.site import load as site_load
from minegs.site import validate as site_validate
from minegs.site.load import load_site, verify_pins
from minegs.viz.wording import ranking_violations
from typer.testing import CliRunner

import phase10_scene as ps


def _runner() -> CliRunner:
    """stderr apart from stdout on both Click APIs (``tests/test_change_pair_cli.py`` precedent)."""
    try:
        return CliRunner(mix_stderr=False)
    except TypeError:
        return CliRunner()


def _flat(text: str) -> str:
    return " ".join(text.split())


def run(*argv: str):
    res = _runner().invoke(app, list(argv), env={"COLUMNS": "400"})
    err = res.stderr if res.stderr_bytes is not None else ""
    assert "Traceback" not in res.output and "Traceback" not in err, res.output + err
    return res, err


def ok(site_yaml: Path) -> str:
    res, err = run("site", "validate", str(site_yaml))
    assert res.exit_code == 0, res.output + err
    return res.stdout


def refused(site_yaml: Path, *fragments: str, code: int = 2) -> str:
    res, err = run("site", "validate", str(site_yaml))
    assert res.exit_code == code, res.output + err
    assert res.stdout == "", res.stdout  # nothing printed but the refusal
    flat = _flat(err)
    for f in fragments:
        assert f in flat, (f, flat)
    return flat


def write(tmp_path: Path, name: str = "site.yaml", **over) -> Path:
    return ps.write_site(tmp_path, name, **over)


def with_(tmp_path: Path, edit, name: str = "site.yaml") -> Path:
    """A valid site dict edited by *edit(site)* and written."""
    site = ps.site_dict(tmp_path)
    edit(site)
    return ps.dump_site(tmp_path / name, site)


def raw_site(tmp_path: Path, text: str, name: str = "site.yaml") -> Path:
    p = tmp_path / name
    p.write_text(text, encoding="utf-8", newline="\n")
    return p


def valid_text(tmp_path: Path) -> str:
    return ps.dump_site(tmp_path / "base.yaml", ps.site_dict(tmp_path)).read_text(encoding="utf-8")


# ---------------------------------------------------------------- the valid site


def test_a_valid_site_prints_the_normalised_site_and_writes_nothing(tmp_path):
    site_yaml = write(tmp_path)
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    out = ok(site_yaml)
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*")) == before
    loaded = load_site(site_yaml)
    lines = out.splitlines()
    assert lines[0] == f"site {site_yaml} (read only; nothing is written)"
    assert f"split_sha256: {loaded.site.split_sha256()}" in lines
    assert f"tag_spec_sha256: {loaded.site.tag_spec_sha256()}" in lines
    survey = tmp_path / "survey" / "측량.csv"
    assert any(str(survey) in line and "verified" in line for line in lines)
    assert lines[-1] == "site.yaml is valid: SiteRecord 1.0, every pin verified"
    # AD-13: the split digest is the canonical JSON of the T<n> lists ascending in n
    canon = b'{"check":["T1","T3","T5","T7"],"control":["T0","T2","T4","T6","T8"],"photo":[]}'
    assert loaded.site.split_sha256() == hashlib.sha256(canon).hexdigest()


def test_record_file_names_are_those_the_writers_use():
    from minegs.core.manifest import MANIFEST_FILE
    from minegs.eval.register.models import REGISTRATION_FILE
    from minegs.eval.surface.models import SURFACE_FILE
    from minegs.ingest.video.models import FRAMESET_FILE
    from minegs.ingest.video.sfm.models import SFM_FILE
    from minegs.site.records import (
        DatumRecord,
        ReferenceCloudRecord,
        TagDetectionRecord,
        TagSetRecord,
    )

    assert site_load.RECORD_FILES == {
        "frameset": FRAMESET_FILE,
        "sfm": SFM_FILE,
        "detections": TagDetectionRecord.RECORD_FILE,
        "tags": TagSetRecord.RECORD_FILE,
        "registration": REGISTRATION_FILE,
        "dataset": MANIFEST_FILE,
        "run": "run.json",
        "surface": SURFACE_FILE,
        "e57_dataset": MANIFEST_FILE,
        "reference_cloud": ReferenceCloudRecord.RECORD_FILE,
        "e57_tags": TagSetRecord.RECORD_FILE,
        "datum": DatumRecord.RECORD_FILE,
    }
    from minegs.train.runner import base

    assert '"run.json"' in Path(base.__file__).read_text(encoding="utf-8")


# ---------------------------------------------------------------- ids (P10-T12, T29)


def test_t0_is_a_tag_and_t00_t587_are_refused(tmp_path):
    """P10-T12 (site part): T0 and T586 are tags; T00 (zero padding) and T587 (outside the
    tag36h11 dictionary 0–586) are refused by name."""
    out = ok(write(tmp_path))
    assert "T0,T1,T2" in out
    good = with_(tmp_path, lambda s: s["tags"]["ids"].append("T586"), "good.yaml")
    assert "T586" in ok(good)
    refused(
        with_(tmp_path, lambda s: s["tags"]["ids"].append("T00"), "t00.yaml"),
        "tags.ids[9]",
        "'T00' is not a tag id T<n>",
    )
    refused(
        with_(tmp_path, lambda s: s["tags"]["ids"].append("T587"), "t587.yaml"),
        "'T587' is outside the tag36h11 dictionary",
    )
    for bad in ("t1", "T1 ", " T1", "T-1", "T1.ctr"):
        refused(
            with_(tmp_path, lambda s, b=bad: s["tags"]["ids"].append(b), "variant.yaml"),
            "tags.ids[9]",
        )


def test_unquoted_ids_are_refused(tmp_path):
    """P10-T29: YAML reads unquoted 07, 010, no as 7, 8 (octal) and False."""
    text = valid_text(tmp_path)
    text = text.replace(
        "  check:\n  - T1\n  - T3\n  - T5\n  - T7\n", "  check: [07, 010, no, T7]\n"
    )
    assert "[07, 010, no, T7]" in text
    flat = refused(raw_site(tmp_path, text), "split.check[0]: tag id must be a quoted string")
    assert "split.check[1]: tag id must be a quoted string" in flat and "int 8" in flat
    assert "split.check[2]: tag id must be a quoted string" in flat and "bool False" in flat
    # the same rule for a key of side_m_by_id and an entry of tags.ids
    text2 = valid_text(tmp_path).replace(
        "  side_m: 0.2\n", "  side_m: 0.2\n  side_m_by_id: {7: 0.15}\n"
    )
    refused(raw_site(tmp_path, text2, "key.yaml"), "tags.side_m_by_id", "must be a quoted string")
    text3 = valid_text(tmp_path).replace("  ids:\n  - T0\n", "  ids:\n  - 0\n")
    refused(raw_site(tmp_path, text3, "ids.yaml"), "tags.ids[0]: tag id must be a quoted string")


# ---------------------------------------------------------------- YAML (P10-T28, T31, T32)


def test_duplicate_split_check_key_is_refused_by_name(tmp_path):
    """P10-T28: ``split.check`` stated twice (second list differs) is refused naming the key;
    yaml.safe_load would keep the last list silently. Also at another depth and at the top."""
    text = valid_text(tmp_path)
    dup = text.replace(
        "  check:\n  - T1\n", "  check:\n  - T1\n  - T3\n  - T5\n  - T7\n  check:\n  - T1\n", 1
    )
    assert dup.count("  check:") == 2
    refused(raw_site(tmp_path, dup), "the key 'check' is stated twice", "line ")
    deep = text.replace("  kind: theta360\n", "  kind: theta360\n  kind: iphone\n", 1)
    refused(raw_site(tmp_path, deep, "deep.yaml"), "the key 'kind' is stated twice")
    top = text + "site_id: pilot_20m\n"
    refused(raw_site(tmp_path, top, "top.yaml"), "the key 'site_id' is stated twice")
    merge = text.replace(
        "check_camera:\n", "anchor_holder: &a {same_device_as: []}\ncheck_camera:\n  <<: *a\n", 1
    )
    refused(raw_site(tmp_path, merge, "merge.yaml"), "merge key '<<'")


def test_a_yaml_error_says_where_not_what(tmp_path):
    text = valid_text(tmp_path).replace(
        "description: 합성 현장 (synthetic site)\n", 'description: "secret best route\n'
    )
    flat = refused(raw_site(tmp_path, text), "YAML error at line", "content not shown")
    assert "secret" not in flat and "best route" not in flat


def test_cp949_site_yaml_is_refused_and_bom_utf8_in_a_korean_path_reads(tmp_path):
    """P10-T31 (site part): cp949 → exit 2 with a sentence; UTF-8 with BOM under
    ``…/KIGAM자료/현장 1/`` reads (positive control)."""
    text = valid_text(tmp_path)
    bad = tmp_path / "cp949.yaml"
    bad.write_bytes(text.encode("cp949"))
    refused(bad, "not UTF-8 text", "CSV UTF-8")
    korean = tmp_path / "KIGAM자료" / "현장 1"
    site_yaml = ps.write_site(korean)
    site_yaml.write_bytes(b"\xef\xbb\xbf" + site_yaml.read_bytes())
    out = ok(site_yaml)
    assert str(korean / "survey" / "측량.csv") in out


def test_upper_case_suffix_is_refused(tmp_path):
    """P10-T32: ``site.YAML`` is refused naming the accepted suffixes (load_structured would
    have parsed it as JSON); ``.yml`` is accepted."""
    text = valid_text(tmp_path)
    for name in ("site.YAML", "site.Yml", "site.json", "site.yaml.txt", "site"):
        refused(raw_site(tmp_path, text, name), "ends in .yaml or .yml (lower case)")
    assert ok(raw_site(tmp_path, text, "site.yml"))
    refused(tmp_path / "missing.yaml", "no site.yaml there")


def test_schema_version_and_top_level_shape(tmp_path):
    text = valid_text(tmp_path)
    refused(
        raw_site(tmp_path, text.replace("schema_version: '1.0'", "schema_version: 1.0")),
        'schema_version is the quoted string "1.0"',
    )
    refused(raw_site(tmp_path, "- a\n- b\n", "list.yaml"), "a mapping of keys at its top level")
    refused(
        raw_site(tmp_path, text + "unknown_key: 1\n", "extra.yaml"),
        "unknown_key: Extra inputs are not permitted",
    )
    refused(
        raw_site(
            tmp_path,
            text.replace("thresholds_id: phase10-m0", "thresholds_id: phase10-m1"),
            "th.yaml",
        ),
        "thresholds_id",
    )
    refused(
        raw_site(
            tmp_path, text.replace("family: tag36h11", "family: tagStandard41h12"), "fam.yaml"
        ),
        "tag36h11 only",
    )


# ---------------------------------------------------------------- paths (P10-T33, AD-26)


def test_windows_drive_path_is_refused_with_mnt_hint_and_output_is_cwd_independent(
    tmp_path, monkeypatch
):
    """P10-T33: ``D:\\KIGAM자료\\현장 1\\ref.ply`` is refused naming ``/mnt/d/…``; the same site
    gives the same output from two working folders, and a relative path is read against the
    site.yaml folder even where the working folder holds a file of the same name."""
    site_root = tmp_path / "site"
    for raw, fragment in (
        ("D:\\KIGAM자료\\현장 1\\ref.ply", "/mnt/d/KIGAM자료/현장 1/ref.ply"),
        ("D:/KIGAM자료/현장 1/survey.csv", "/mnt/d/KIGAM자료/현장 1/survey.csv"),
        ("\\\\server\\share\\survey.csv", "network (UNC) path"),
        ("//server/share/survey.csv", "network (UNC) path"),
        ("~/survey.csv", "starts with '~'"),
        (" survey.csv", "starts or ends with a space"),
        ("survey.csv ", "starts or ends with a space"),
        ("survey\tx.csv", "control character"),
        ("survey\\측량.csv", "holds a backslash"),
    ):

        def edit(s, raw=raw):
            s["datum"]["survey"]["file"] = raw

        refused(with_(site_root, edit, "bad.yaml"), "datum.survey.file", fragment)
    site_yaml = ps.write_site(site_root)
    a, b = tmp_path / "cwd_a", tmp_path / "cwd_b"
    a.mkdir()
    b.mkdir()
    (b / "survey").mkdir()
    (b / "survey" / "측량.csv").write_bytes(b"another file with the same relative path")
    monkeypatch.chdir(a)
    out_a = ok(site_yaml)
    monkeypatch.chdir(b)
    out_b = ok(site_yaml)
    assert out_a == out_b
    monkeypatch.chdir(site_root)
    assert ok(Path("site.yaml")) == out_a  # the site path itself is reported absolute


def test_paths_inside_a_phase8_or_phase9_tree_are_refused(tmp_path):
    """AD-26 and P10-T27 on site.yaml paths: a survey file in a folder that holds
    ``export.json`` (Phase 8) or ``visual.json``, and an artifact inside a Phase 9 WORKDIR
    (``visual/<id>/visual.json``, or the lock file it takes first)."""
    root = tmp_path / "s"
    ps.write_site(root)
    for marker in ("export.json", "visual.json", "visual_export.json"):
        (root / "survey" / marker).write_bytes(b"{}")
        refused(root / "site.yaml", "datum.survey.file", "inside a Phase 8/9 output tree", marker)
        (root / "survey" / marker).unlink()
    work = root / "work"
    (work / "visual" / "v1").mkdir(parents=True)
    (work / "visual" / "v1" / "visual.json").write_bytes(b"{}")

    def edit(s):
        s["sensors"][1]["artifacts"]["frameset"] = ps.artifact_dir(root, "work/fs", "frameset.json")

    refused(
        with_(root, edit, "wd.yaml"), "sensors[1].artifacts.frameset.path", "phase9_visual_workdir"
    )
    (work / "visual" / "v1" / "visual.json").unlink()
    (work / ".minegs-write.lock").write_bytes(b"")
    refused(root / "wd.yaml", "phase9_visual_workdir", ".minegs-write.lock")
    (work / ".minegs-write.lock").unlink()
    assert ok(root / "wd.yaml")


# ---------------------------------------------------------------- pins (P10-T34, T118)


def test_reference_cloud_changed_after_pin_is_sha256_mismatch(tmp_path):
    """P10-T34: a reference cloud changed after site.yaml pinned it → "sha256 mismatch"; the same
    for a file pin and for a directory pin whose record changed."""
    site, pubs = ps.pinned_datum_site(tmp_path)
    site_yaml = ps.dump_site(tmp_path / "site.yaml", site)
    assert "datum_id" in ok(site_yaml)
    ref = pubs["reference"].directory
    full = ref / "reference_TLS_GLOBAL.ply"
    original = full.read_bytes()
    full.chmod(0o644)
    full.write_bytes(original + b"another cloud")
    refused(site_yaml, "datum.reference_cloud", "sha256 mismatch")
    full.write_bytes(original)
    assert ok(site_yaml)
    survey = tmp_path / "survey" / "측량.csv"
    survey.write_bytes(b"survey.csv, edited")
    refused(site_yaml, "datum.survey: sha256 mismatch", str(survey))
    survey.write_bytes(b"survey.csv")
    other = copy.deepcopy(site)
    other["datum"]["reference_cloud"]["record_sha256"] = "0" * 64
    refused(ps.dump_site(tmp_path / "pin.yaml", other), "datum.reference_cloud: sha256 mismatch")
    other["datum"]["reference_cloud"]["record_sha256"] = "A" * 64
    refused(ps.dump_site(tmp_path / "pin.yaml", other), "64 lower-case hex digits")


def test_every_failing_pin_is_named_in_one_refusal(tmp_path):
    def edit(s):
        s["datum"]["centerline"]["sha256"] = "1" * 64
        s["distances"]["file"] = "nowhere.csv"
        s["sensors"][1]["artifacts"]["sfm"] = {"path": "no_sfm", "record_sha256": "2" * 64}

    flat = refused(with_(tmp_path, edit), "3 pin(s) do not hold")
    assert "datum.centerline: sha256 mismatch" in flat
    assert "distances: no file at" in flat
    assert "sensors[1].artifacts.sfm: no directory at" in flat


def test_directory_pins_name_their_record(tmp_path):
    """A non-Phase-10 directory is pinned by the sha256 of its record JSON (AD-27)."""

    def edit(s):
        a = s["sensors"][1]["artifacts"]
        a["frameset"] = ps.artifact_dir(tmp_path, "theta/fs", "frameset.json")
        a["sfm"] = ps.artifact_dir(tmp_path, "theta/sfm", "sfm.json")
        a["registration"] = ps.artifact_dir(tmp_path, "theta/reg", "registration.json")
        a["dataset"] = ps.artifact_dir(tmp_path, "theta/ds", "manifest.json")
        a["run"] = ps.artifact_dir(tmp_path, "theta/run", "run.json")

    out = ok(with_(tmp_path, edit))
    for where in ("frameset", "sfm", "registration", "dataset", "run"):
        assert re.search(rf"^     {where}: .*\(sha256 [0-9a-f]{{64}}, verified\)$", out, re.M), (
            where
        )
    (tmp_path / "theta" / "sfm" / "sfm.json").unlink()
    refused(tmp_path / "site.yaml", "sensors[1].artifacts.sfm", "has no sfm.json")


def test_pinned_phase10_directories_without_their_record_are_incomplete(tmp_path):
    """P10-T118 (consumer half): a pinned ``tags_``/``ref_``/``datum_`` directory without its
    record is reported as incomplete (미완료) and refused; minegs does not read its members."""
    site, pubs = ps.pinned_datum_site(tmp_path)
    site_yaml = ps.dump_site(tmp_path / "site.yaml", site)
    assert ok(site_yaml)
    for key, record in (
        ("e57_tags", "tags.json"),
        ("reference", "reference.json"),
        ("datum", "datum.json"),
    ):
        path = pubs[key].directory / record
        data = path.read_bytes()
        path.unlink()
        refused(site_yaml, "incomplete (미완료)", record)
        path.write_bytes(data)
    assert ok(site_yaml)


def test_sensor_phase10_pins_are_read_as_records(tmp_path):
    """A sensor's ``detections`` and ``tags`` pins are Phase 10 records: read with ``load_set``
    (members re-hashed), so a member removed after the pin is refused."""
    out_root = tmp_path / "out"
    out_root.mkdir()
    det = ps.publish_record(out_root, ps.TagDetectionRecord, ps.detection_body())
    tags = [ps.accepted_tag("T0", 2.0), ps.rejected_tag("T5")]
    members = ps.tag_csvs("SFM_INTERNAL", tags)
    tagset = ps.publish_record(out_root, ps.TagSetRecord, ps.tagset_body(members, tags), members)

    def edit(s):
        a = s["sensors"][1]["artifacts"]
        a["detections"] = {"path": f"out/{det.directory.name}", "record_sha256": det.record_sha256}
        a["tags"] = {"path": f"out/{tagset.directory.name}", "record_sha256": tagset.record_sha256}

    out = ok(with_(tmp_path, edit))
    assert f"detections: {det.directory} (sha256 {det.record_sha256}, verified)" in out
    (tagset.directory / "corners_SFM_INTERNAL.csv").unlink()
    refused(
        tmp_path / "site.yaml",
        "sensors[1].artifacts.tags",
        "member corners_SFM_INTERNAL.csv is missing",
    )


def test_k2_pins_are_verified(tmp_path):
    """M2 (§13.9, named change): a K2 sensor's import is read as its record; an edited record and
    the same pin on a sensor of another kind are refused."""
    import phase10_k2 as k2

    pub = k2.publish_import(tmp_path / "out", *k2.small_cloud())
    pin = {"path": f"out/{pub.directory.name}", "record_sha256": pub.record_sha256}
    site = with_(tmp_path, lambda s: s["sensors"].append(k2.k2_sensor(k2_import=pin)))
    assert f"k2_import: {pub.directory} (sha256 {pub.record_sha256}, verified)" in ok(site)
    with (pub.directory / "k2_import.json").open("ab") as f:
        f.write(b"\n")
    refused(site, "sensors[3].artifacts.k2_import: sha256 mismatch", "k2_import.json")

    def on_the_iphone(s):
        s["sensors"][2]["artifacts"]["k2_import"] = pin

    refused(with_(tmp_path, on_the_iphone), "sensors[2]: artifacts.k2_import", "kind xgrids_k2")


# ---------------------------------------------------------------- split (P10-T35)


def test_split_overlap_and_minimum_counts_name_the_ids(tmp_path):
    """P10-T35: control ∩ check, a photo tag also in check, 4 control (the directive's ≥ 4 is not
    enough, AD-12), 3 check, and a split id outside tags.ids — each names its ids."""
    cases = [
        (
            {"control": ["T0", "T1", "T2", "T4", "T6"], "check": ["T1", "T3", "T5", "T7"]},
            ["split.control and split.check overlap: ['T1']"],
        ),
        (
            {"check": ["T1", "T3", "T5", "T7"], "photo": ["T7"]},
            ["split.check and split.photo overlap: ['T7']"],
        ),
        (
            {"control": ["T0", "T2", "T4", "T6"]},
            ["split.control has 4 tags", "at least 5 control tags"],
        ),
        ({"check": ["T1", "T3", "T5"]}, ["split.check has 3 tags", "at least 4 check tags"]),
        (
            {"control": ["T0", "T2", "T4", "T6", "T9"]},
            ["split names tags that are not in tags.ids: ['T9']"],
        ),
        ({"control": ["T0", "T2", "T4", "T6", "T6"]}, ["split.control names ['T6'] twice"]),
    ]
    for i, (change, fragments) in enumerate(cases):

        def edit(s, change=change):
            s["split"].update(change)

        refused(with_(tmp_path, edit, f"split{i}.yaml"), *fragments)
    # the photo list is optional and, when given, disjoint
    ok(with_(tmp_path, lambda s: s["split"].pop("photo"), "nophoto.yaml"))
    ok(
        with_(
            tmp_path,
            lambda s: s["tags"]["ids"].append("T9") or s["split"].update(photo=["T9"]),
            "photo.yaml",
        )
    )


# ---------------------------------------------------------------- sensors (P10-T36, T37)


def test_ranking_and_upper_case_sensor_ids_are_refused(tmp_path):
    """P10-T36: ``best_iphone`` (AD-25) and ``iPhone`` (upper case) are refused; the same rule
    for site_id and combined_id."""
    for bad, fragment in (
        ("best_iphone", "holds an ordering word"),
        ("iPhone", "is not ^[a-z0-9][a-z0-9_-]{0,31}$"),
        ("theta_rank2", "holds an ordering word"),
        ("x" * 33, "at most 32 characters"),
        ("_theta", "is not ^[a-z0-9]"),
    ):

        def edit(s, bad=bad):
            s["sensors"][2]["sensor_id"] = bad

        refused(with_(tmp_path, edit, "id.yaml"), "sensors[2].sensor_id", fragment)
    refused(with_(tmp_path, lambda s: s.update(site_id="최고_site"), "site.yaml"), "site_id")
    refused(
        with_(tmp_path, lambda s: s.update(site_id="winning-site"), "site2.yaml"),
        "site_id",
        "ordering word",
    )
    refused(
        with_(tmp_path, lambda s: s["sensors"][2].update(sensor_id="theta"), "dup.yaml"),
        "sensor_id 'theta' appears twice",
    )


def test_sensor_field_rules(tmp_path):
    """P10-T37: capture_time_min NaN or negative; repeat_of an unknown sensor, another kind, the
    sensor itself or a repeat; 0 or 2 reference sensors; exclude without a reason. A valid
    ``capture_time_min: 35`` and ``repeat_of`` are accepted."""
    text = valid_text(tmp_path)
    nan = text.replace("  capture_time_min: 35\n", "  capture_time_min: .nan\n")
    refused(raw_site(tmp_path, nan, "nan.yaml"), "sensors[0].capture_time_min", "not finite")
    cases = [
        (
            lambda s: s["sensors"][0].update(capture_time_min=-1),
            ["sensors[0].capture_time_min", "greater than or equal to 0"],
        ),
        (
            lambda s: s["sensors"][0].update(capture_time_min="35"),
            ["sensors[0].capture_time_min", "a number is expected"],
        ),
        (
            lambda s: s["sensors"][0].update(capture_time_min=True),
            ["sensors[0].capture_time_min", "a number is expected"],
        ),
        (
            lambda s: s["sensors"][1].update(repeat_of="nobody"),
            ["repeat_of 'nobody' is not a sensor_id"],
        ),
        (
            lambda s: s["sensors"][1].update(repeat_of="iphone"),
            ["repeat_of 'iphone' is a iphone, not a theta360"],
        ),
        (
            lambda s: s["sensors"][1].update(repeat_of="theta"),
            ["repeat_of names the sensor itself"],
        ),
        (
            lambda s: s["sensors"][1].update(role="reference"),
            ["exactly one sensor has role reference", "found 2"],
        ),
        (
            lambda s: s["sensors"][0].update(role="measured"),
            ["exactly one sensor has role reference", "found 0"],
        ),
        (
            lambda s: s["sensors"][1].update(exclude={}),
            ["sensors[1].exclude.reason: Field required"],
        ),
        (lambda s: s["sensors"][1].update(exclude={"reason": "  "}), ["exclude needs a reason"]),
        (lambda s: s["sensors"][1].update(exclude=True), ["sensors[1].exclude"]),
        (lambda s: s["sensors"][1].update(kind="gopro"), ["sensors[1].kind"]),
        (lambda s: s["sensors"][1].update(geometry="mesh"), ["sensors[1].geometry"]),
        (lambda s: s["sensors"][1].pop("view_model"), ["sensors[1].view_model: Field required"]),
        (lambda s: s.update(sensors=[]), ["sensors"]),
        (
            lambda s: s["check_camera"].update(same_device_as=["nobody"]),
            ["check_camera.same_device_as names 'nobody'"],
        ),
    ]
    for i, (edit, fragments) in enumerate(cases):
        refused(with_(tmp_path, edit, f"f{i}.yaml"), *fragments)

    def chain(s):
        s["sensors"].append(
            {**copy.deepcopy(s["sensors"][1]), "sensor_id": "theta_b", "repeat_of": "theta"}
        )
        s["sensors"].append(
            {**copy.deepcopy(s["sensors"][1]), "sensor_id": "theta_c", "repeat_of": "theta_b"}
        )

    refused(with_(tmp_path, chain, "chain.yaml"), "repeat_of 'theta_b', which is itself a repeat")

    def good(s):
        s["sensors"][1]["capture_time_min"] = 35
        s["sensors"][1]["exclude"] = {"reason": "렌즈 오염"}
        s["sensors"].append(
            {
                **copy.deepcopy(s["sensors"][1]),
                "sensor_id": "theta_b",
                "repeat_of": "theta",
                "exclude": None,
            }
        )
        s["check_camera"]["same_device_as"] = ["iphone"]

    out = ok(with_(tmp_path, good, "good.yaml"))
    assert "theta_b: kind theta360, role measured, capture_time_min 35, repeat_of theta" in out
    assert "excluded yes (reason kept verbatim, not shown)" in out and "렌즈" not in out


# ---------------------------------------------------------------- combined and surfaces (P10-T127, T128)


def _combined(**over):
    row = {
        "combined_id": "theta_iphone",
        "components": ["theta", "iphone"],
        "geometry": "minegs_surface",
        "view_model": "minegs_run_ply",
    }
    row.update(over)
    return row


def test_combined_structure(tmp_path):
    """P10-T127 (first half): components not exactly one theta360 + one iphone sensor of
    ``sensors``, an id in both lists, role not measured (the row's own or a component's) → exit 2.
    The kind-combined half (triangulate) is added by the later of M1a and V1 follow-up 2."""
    out = ok(with_(tmp_path, lambda s: s.update(combined=[_combined(capture_time_min=12)])))
    assert "1. theta_iphone: components theta,iphone, role measured, capture_time_min 12" in out

    def extra_theta(s):
        s["sensors"].append({**copy.deepcopy(s["sensors"][1]), "sensor_id": "theta_b"})

    cases = [
        (
            lambda s: s.update(combined=[_combined(components=["theta", "matterport"])]),
            ["one theta360 sensor and one iphone sensor"],
        ),
        (
            lambda s: (
                extra_theta(s),
                s.update(combined=[_combined(components=["theta", "theta_b"])]),
            ),
            ["one theta360 sensor and one iphone sensor"],
        ),
        (
            lambda s: s.update(combined=[_combined(components=["theta", "iphone", "matterport"])]),
            ["one theta360 sensor and one iphone sensor"],
        ),
        (
            lambda s: s.update(combined=[_combined(components=["theta"])]),
            ["one theta360 sensor and one iphone sensor"],
        ),
        (
            lambda s: s.update(combined=[_combined(components=["theta", "android"])]),
            ["components ['android'] are not sensor_ids"],
        ),
        (
            lambda s: s.update(combined=[_combined(combined_id="theta")]),
            ["combined_id 'theta' is also a sensor_id"],
        ),
        (
            lambda s: s.update(combined=[_combined(), _combined()]),
            ["combined_id 'theta_iphone' appears twice"],
        ),
        (lambda s: s.update(combined=[_combined(role="reference")]), ["combined[0].role"]),
        (
            lambda s: (
                s["sensors"][0].update(role="measured"),
                s["sensors"][1].update(role="reference"),
                s.update(combined=[_combined()]),
            ),
            ["has role reference"],
        ),
        (
            lambda s: s.update(combined=[_combined(combined_id="best_pair")]),
            ["combined[0].combined_id", "ordering word"],
        ),
        (
            lambda s: s.update(combined=[_combined(repeat_of="theta")]),
            ["combined[0].repeat_of: Extra inputs are not permitted"],
        ),
    ]
    for i, (edit, fragments) in enumerate(cases):
        refused(with_(tmp_path, edit, f"c{i}.yaml"), *fragments)


def test_surfaces_need_both_steps(tmp_path):
    """P10-T128: a minegs_surface sensor or combined row pins ``surfaces`` with exactly the keys
    "15000" and "30000"; one key, another key, the singular ``surface`` or surfaces on another
    geometry → exit 2."""
    root = tmp_path

    def surf(step):
        return ps.artifact_dir(root, f"theta/surf_{step}", "surface.json", step.encode())

    both = {"15000": surf("15000"), "30000": surf("30000")}
    out = ok(with_(root, lambda s: s["sensors"][1]["artifacts"].update(surfaces=both), "ok.yaml"))
    assert re.search(r"^     surfaces\.15000: .*verified\)$", out, re.M)
    assert re.search(r"^     surfaces\.30000: .*verified\)$", out, re.M)
    ok(
        with_(
            root,
            lambda s: s.update(combined=[_combined(artifacts={"surfaces": both})]),
            "comb.yaml",
        )
    )
    cases = [
        ({"surfaces": {"30000": both["30000"]}}, 1, ['exactly the keys "15000" and "30000"']),
        (
            {"surfaces": {**both, "7000": both["15000"]}},
            1,
            ['exactly the keys "15000" and "30000"'],
        ),
        (
            {"surface": both["30000"]},
            1,
            ["artifacts.surface (one surface) is replaced by surfaces"],
        ),
        (
            {"surfaces": both},
            0,
            ["artifacts.surfaces belongs to geometry minegs_surface", "sensor_point_cloud"],
        ),
    ]
    for i, (artifacts, idx, fragments) in enumerate(cases):

        def edit(s, artifacts=artifacts, idx=idx):
            s["sensors"][idx]["artifacts"].update(artifacts)

        refused(with_(root, edit, f"s{i}.yaml"), *fragments)
    text = valid_text(root).replace(
        "  artifacts: {}\n  geometry: minegs_surface\n",
        "  artifacts:\n    surfaces:\n      15000: {path: theta/surf_15000, record_sha256: "
        + both["15000"]["record_sha256"]
        + "}\n      30000: {path: theta/surf_30000, record_sha256: "
        + both["30000"]["record_sha256"]
        + "}\n  geometry: minegs_surface\n",
        1,
    )
    refused(
        raw_site(root, text, "unquoted.yaml"),
        'surfaces keys are the quoted steps "15000" and "30000"',
    )


# ---------------------------------------------------------------- order and wording (P10-T120, T121)


def test_validate_output_follows_site_order(tmp_path):
    """P10-T121: the sensors appear in site.yaml order (never sorted by a value), reversed when
    the list is reversed; no bold or emphasis marks."""
    out = ok(write(tmp_path))
    order = re.findall(r"^  \d+\. ([a-z0-9_-]+): kind", out, re.M)
    assert order == ["matterport", "theta", "iphone"]
    rev = with_(tmp_path, lambda s: s["sensors"].reverse(), "rev.yaml")
    out_rev = ok(rev)
    assert re.findall(r"^  \d+\. ([a-z0-9_-]+): kind", out_rev, re.M) == [
        "iphone",
        "theta",
        "matterport",
    ]
    for text in (out, out_rev):
        assert "**" not in text and "__" not in text and "\x1b[" not in text


FREE = {
    "description": "best route 최고",
    "reason": "우수 구간이라 제외 (best effort)",
    "frame_label": "best SITE_DATUM 가장 정확",
    "tool": "winner-tool 1위",
    "operator": "superior 일위 operator",
}


def _free_text_site(root: Path) -> Path:
    def edit(s):
        s["description"] = FREE["description"]
        s["sensors"][1]["exclude"] = {"reason": FREE["reason"]}
        s["datum"]["survey"]["frame_label"] = FREE["frame_label"]
        s["datum"]["e57_tags"] = {
            "picked": {
                "file": "picked.csv",
                "sha256": ps._file(root / "picked.csv", b"id,x,y,z\n"),
                "picked_in_sha256": "3" * 64,
                "tool": FREE["tool"],
                "operator": FREE["operator"],
            }
        }

    return with_(root, edit)


def test_free_text_never_reaches_the_console(tmp_path):
    """AD-25/§11 (critic): site.yaml's free sentences (description, exclude.reason, frame_label,
    picked tool and operator) are kept verbatim and never printed — not on a valid run, not in a
    refusal of the same site, and not through a pydantic error message."""
    site_yaml = _free_text_site(tmp_path)
    loaded = load_site(site_yaml)
    assert loaded.site.description == FREE["description"]
    assert loaded.site.sensors[1].exclude.reason == FREE["reason"]
    res, err = run("site", "validate", str(site_yaml))
    assert res.exit_code == 0, res.output + err
    shown = res.stdout + err
    for text in FREE.values():
        for word in text.split():
            if len(word) > 2 and word not in ("SITE_DATUM", "operator"):
                assert word not in shown, word
    digest = hashlib.sha256(FREE["description"].encode("utf-8")).hexdigest()
    assert f"description: verbatim text, not shown (sha256 {digest})" in res.stdout
    # the same free text in a site refused for another rule, and next to a bad field
    text = site_yaml.read_text(encoding="utf-8")
    for i, bad in enumerate(
        (
            text.replace("  - T8\n  check:", "  check:", 1),  # 4 control tags
            text.replace("  exclude:\n", "  exclude:\n    note: 1\n", 1),  # beside the reason
            text.replace("- sensor_id: theta\n", "- sensor_id: Theta\n", 1),
            text.replace(
                f"description: {FREE['description']}\n", "description: [best, route 최고]\n"
            ),
            text.replace("  role: measured\n", "  role: reference\n", 1),  # a site-wide rule
            text.replace("  geometry: minegs_surface\n", "  geometry: mesh\n", 1),  # the sensor
        )
    ):
        assert bad != text
        flat = refused(raw_site(tmp_path, bad, f"bad{i}.yaml"))
        for value in FREE.values():
            for word in value.split():
                if len(word) > 2 and word not in ("SITE_DATUM", "operator"):
                    assert word not in flat, (word, flat)


def test_validate_console_passes_the_ad25_guard(tmp_path, monkeypatch):
    """P10-T120 (validate): every console line minegs writes passes RANKING (the user's own paths
    aside), and a template holding an ordering word is a bug (``AssertionError``), not output."""
    site, _ = ps.pinned_datum_site(tmp_path)
    site["description"] = FREE["description"]
    out = ok(ps.dump_site(tmp_path / "site.yaml", site))
    lines = [line.replace(str(tmp_path), "<site>") for line in out.splitlines()]
    assert ranking_violations(lines) == []
    assert ranking_violations(site_validate.TEMPLATES.values()) == []
    monkeypatch.setitem(site_validate.TEMPLATES, "valid", "site.yaml is the best site")
    res = _runner().invoke(app, ["site", "validate", str(tmp_path / "site.yaml")])
    assert res.exit_code == 1 and isinstance(res.exception, AssertionError)
    assert "AD-25" in str(res.exception)


# ---------------------------------------------------------------- the pinned datum (§7.1 exit 3, P10-T47)


def test_validate_split_differs_from_pinned_datum_is_exit_3(tmp_path):
    """§7.1: the split of site.yaml differing from the pinned DatumRecord's is exit 3; a
    different tag_spec, basis or datum input is exit 2; the agreeing site is exit 0."""
    site, pubs = ps.pinned_datum_site(tmp_path)
    out = ok(ps.dump_site(tmp_path / "site.yaml", site))
    datum_id = pubs["datum"].directory.name.removeprefix("datum_")
    assert (
        f"datum.record: datum_id {datum_id}; split_sha256, tag_spec_sha256, basis and datum inputs agree"
        in out
    )

    swapped = copy.deepcopy(site)
    swapped["split"]["control"] = ["T1", "T2", "T4", "T6", "T8"]
    swapped["split"]["check"] = ["T0", "T3", "T5", "T7"]
    flat = refused(
        ps.dump_site(tmp_path / "swap.yaml", swapped),
        "the split differs from the pinned DatumRecord",
        code=3,
    )
    assert ids.split_sha256(swapped["split"]) in flat

    side = copy.deepcopy(site)
    side["tags"]["side_m_by_id"] = {"T3": 0.15}
    refused(ps.dump_site(tmp_path / "side.yaml", side), "tag_spec_sha256: site.yaml")

    basis = copy.deepcopy(site)
    basis["datum"]["basis"] = "e57"
    basis["datum"].pop("survey")
    refused(ps.dump_site(tmp_path / "basis.yaml", basis), "basis: site.yaml e57, datum.json survey")

    moved = copy.deepcopy(site)
    moved["datum"]["centerline"] = {
        "file": "centerline_b.csv",
        "sha256": ps._file(tmp_path / "centerline_b.csv", b"another line"),
    }
    refused(
        ps.dump_site(tmp_path / "cl.yaml", moved),
        "datum.centerline: site.yaml pins",
        "the datum binds",
    )

    unpinned = copy.deepcopy(site)
    unpinned["datum"].pop("e57_dataset")
    refused(
        ps.dump_site(tmp_path / "unpinned.yaml", unpinned),
        "the datum binds datum.e57_dataset",
        "which site.yaml does not pin",
    )

    with pytest.raises(ProtocolViolation):
        loaded = load_site(tmp_path / "swap.yaml")
        site_validate.check_pinned_datum(loaded, {v.pin.where: v for v in verify_pins(loaded)})


def test_validate_survey_declaration_differs_from_pinned_datum_is_exit_2(tmp_path):
    """The survey declaration the pinned datum was fitted under (axis_order, coordinate_kind and
    k, which its datum id hashes) is a datum input: site.yaml declaring another one is exit 2
    naming each difference (M1a reading, PO 확인), never "agree"; frame_label is not shown."""
    site, _ = ps.pinned_datum_site(tmp_path)
    ok(ps.dump_site(tmp_path / "site.yaml", site))

    neu = copy.deepcopy(site)
    neu["datum"]["survey"]["axis_order"] = "NEU"
    flat = refused(
        ps.dump_site(tmp_path / "neu.yaml", neu),
        "is not the datum of this site.yaml",
        "datum.survey.axis_order: site.yaml NEU, datum.json ENU",
    )
    assert "coordinate_kind" not in flat and "SITE_DATUM" not in flat

    grid = copy.deepcopy(site)
    grid["datum"]["survey"].update(coordinate_kind="projected_grid", combined_scale_factor=0.9996)
    flat = refused(
        ps.dump_site(tmp_path / "grid.yaml", grid),
        "datum.survey.coordinate_kind: site.yaml projected_grid, datum.json local_ground",
        "datum.survey.combined_scale_factor: site.yaml 0.9996, datum.json none",
    )
    assert "axis_order" not in flat


def _rebound(site_yaml: Path, where: str, pinned: str, bound: str) -> None:
    """Refused (exit 2) naming the one datum input *where* that disagrees, never "agree"."""
    flat = refused(
        site_yaml,
        "is not the datum of this site.yaml",
        f"{where}: site.yaml pins {pinned}, the datum binds {bound}",
    )
    assert "agree" not in flat, flat


def test_validate_each_bound_datum_input_differs_from_pinned_datum_is_exit_2(tmp_path):
    """§12.2 M1a 15: each datum input sha the pinned DatumRecord binds is compared with the pin of
    site.yaml (survey CSV, reference.json, the E57 tags.json; a picked E57 side's CSV and its
    picked_in_sha256): a site.yaml that pins another one is exit 2 naming it, never "agree".
    (The centerline and an unpinned e57_dataset are in the exit-3 test above.)"""
    from minegs.site.records import ReferenceCloudRecord, TagSetRecord

    site, pubs = ps.pinned_datum_site(tmp_path)
    ok(ps.dump_site(tmp_path / "site.yaml", site))
    d = site["datum"]

    survey = copy.deepcopy(site)
    new = ps._file(tmp_path / "survey_b.csv", b"another survey")
    survey["datum"]["survey"].update(file="survey_b.csv", sha256=new)
    _rebound(ps.dump_site(tmp_path / "sv.yaml", survey), "datum.survey", new, d["survey"]["sha256"])

    ref = copy.deepcopy(site)
    body = ps.reference_body(ps.reference_members())
    body["staging_sha256"] = ps.sha("another staging")
    other = ps.publish_record(
        tmp_path / "other", ReferenceCloudRecord, body, ps.reference_members()
    )
    assert other.record_sha256 != pubs["reference"].record_sha256
    ref["datum"]["reference_cloud"] = {
        "path": other.directory.relative_to(tmp_path).as_posix(),
        "record_sha256": other.record_sha256,
    }
    bound_ref = pubs["reference"].record_sha256
    _rebound(
        ps.dump_site(tmp_path / "ref.yaml", ref),
        "datum.reference_cloud",
        other.record_sha256,
        bound_ref,
    )

    unpinned = copy.deepcopy(site)
    unpinned["datum"].pop("reference_cloud")
    refused(
        ps.dump_site(tmp_path / "noref.yaml", unpinned),
        f"the datum binds datum.reference_cloud {bound_ref}, which site.yaml does not pin",
    )

    tags = copy.deepcopy(site)
    e57_tags = [ps.accepted_tag("T0", 3.0, elevation=False)]
    members = ps.tag_csvs("TLS_GLOBAL", e57_tags)
    other_tags = ps.publish_record(
        tmp_path / "other", TagSetRecord, ps.e57_tagset_body(members, e57_tags), members
    )
    assert other_tags.record_sha256 != pubs["e57_tags"].record_sha256
    tags["datum"]["e57_tags"] = {
        "path": other_tags.directory.relative_to(tmp_path).as_posix(),
        "record_sha256": other_tags.record_sha256,
    }
    _rebound(
        ps.dump_site(tmp_path / "tags.yaml", tags),
        "datum.e57_tags",
        other_tags.record_sha256,
        pubs["e57_tags"].record_sha256,
    )


def test_validate_picked_e57_side_differs_from_pinned_datum_is_exit_2(tmp_path):
    """§12.2 M1a 15, picked E57 side: the picked CSV sha and picked_in_sha256 the DatumRecord
    binds are compared with site.yaml's ``datum.e57_tags.picked``; either differing is exit 2,
    and a site.yaml that pins a triangulated tag set in its place does not pin the picked CSV."""
    picked = b"id,x,y,z,frame\n"  # any bytes: validate reads the digest only
    e57 = {
        "origin": "picked_by_human",
        "tags_json_sha256": None,
        "picked": {"sha256": ps.bsha(picked), "picked_in_sha256": "3" * 64},
        "side_err_mm": {},
        "null_reasons": {"tags_json_sha256": "origin_picked_by_human"},
    }
    site, _ = ps.pinned_datum_site(tmp_path, e57_tags=e57)
    tagset_pin = site["datum"]["e57_tags"]
    site["datum"]["e57_tags"] = {
        "picked": {
            "file": "picked.csv",
            "sha256": ps._file(tmp_path / "picked.csv", picked),
            "picked_in_sha256": "3" * 64,
            "tool": "CloudCompare",
            "operator": "PO",
        }
    }
    out = ok(ps.dump_site(tmp_path / "site.yaml", site))
    assert "basis and datum inputs agree" in out

    moved = copy.deepcopy(site)
    new = ps._file(tmp_path / "picked_b.csv", b"id,x,y,z,frame\nT0.c0,1,2,3,TLS_GLOBAL\n")
    moved["datum"]["e57_tags"]["picked"].update(file="picked_b.csv", sha256=new)
    _rebound(
        ps.dump_site(tmp_path / "pk.yaml", moved), "datum.e57_tags.picked", new, ps.bsha(picked)
    )

    other_in = copy.deepcopy(site)
    other_in["datum"]["e57_tags"]["picked"]["picked_in_sha256"] = "4" * 64
    flat = refused(
        ps.dump_site(tmp_path / "in.yaml", other_in),
        "is not the datum of this site.yaml",
        f"datum.e57_tags.picked.picked_in_sha256: site.yaml {'4' * 64}, the datum binds {'3' * 64}",
    )
    assert "agree" not in flat, flat

    form = copy.deepcopy(site)
    form["datum"]["e57_tags"] = tagset_pin
    refused(
        ps.dump_site(tmp_path / "form.yaml", form),
        f"the datum binds datum.e57_tags.picked {ps.bsha(picked)}, which site.yaml does not pin",
    )


def test_t47_validate_half_description_and_sensor_pins_keep_the_datum(tmp_path):
    """P10-T47 (validate half): the DatumRecord binds split_sha256, tag_spec_sha256 and the datum
    inputs only, so a new description and new sensor pins keep it valid."""
    site, _ = ps.pinned_datum_site(tmp_path)
    ok(ps.dump_site(tmp_path / "site.yaml", site))
    site["description"] = "다른 설명 (edited after datum-check)"
    site["sensors"][1]["artifacts"]["frameset"] = ps.artifact_dir(
        tmp_path, "theta/fs", "frameset.json"
    )
    site["sensors"][1]["artifacts"]["sfm"] = ps.artifact_dir(tmp_path, "theta/sfm", "sfm.json")
    site["sensors"][2]["capture_time_min"] = 20
    out = ok(ps.dump_site(tmp_path / "site.yaml", site))
    assert "split_sha256, tag_spec_sha256, basis and datum inputs agree" in out


# ---------------------------------------------------------------- CLI surface (P10-T117, T124)


def _params(group: str):
    cmd = typer.main.get_command(app)
    for name in group.split():
        cmd = cmd.commands[name]
    out = []
    for sub_name, sub in sorted(cmd.commands.items()):
        for p in sub.params:
            out.append((sub_name, p.name, tuple(getattr(p, "opts", ()))))
    return out


@pytest.mark.parametrize("group", ["site", "ingest tags"])
def test_no_overwrite_no_hash_diagnostic_or_threshold_option(group):
    """P10-T117 / §7.1, §8.1: no Phase 10 command takes --overwrite, --no-hash, --diagnostic or a
    threshold override (the ``site`` and ``ingest tags`` groups)."""
    params = _params(group)
    assert params, group
    for sub, name, opts in params:
        flat = " ".join((name, *opts)).lower().replace("-", "_")
        for word in ("overwrite", "no_hash", "diagnostic", "threshold"):
            assert word not in flat, (group, sub, name)


def test_site_group_is_listed_and_imports_no_phase10_code_at_startup():
    res, _ = run("--help")
    assert res.exit_code == 0 and re.search(r"\bsite\b", res.output)
    res, _ = run("site", "--help")
    assert res.exit_code == 0 and "validate" in res.output
    res, _ = run("site", "validate", "--help")
    assert res.exit_code == 0
    assert ranking_violations([res.output]) == []
    import subprocess

    code = (
        "import sys\n"
        "import minegs.cli.main\n"
        "bad = [m for m in sys.modules if m.startswith(('minegs.site', 'cv2'))]\n"
        "print(bad)\n"
        "sys.exit(1 if bad else 0)\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])},
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_validate_needs_no_cv2_and_never_exits_4(tmp_path, monkeypatch):
    """Critic nit: ``site validate`` is numpy and YAML only — with cv2 made unimportable the
    valid site is exit 0 and a refused one exit 2, never 4."""
    monkeypatch.setitem(sys.modules, "cv2", None)
    ok(write(tmp_path))
    refused(
        with_(tmp_path, lambda s: s["split"].update(check=["T1"]), "bad.yaml"),
        "split.check has 1 tags",
    )


def test_library_refusals_are_contract_errors(tmp_path):
    """P10-T124 at the library level: every refusal of the loader is a ContractError (exit 2)."""
    for text in ("", "a: [", "- 1\n", "schema_version: '1.0'\n"):
        with pytest.raises(ContractError):
            load_site(raw_site(tmp_path, text, "x.yaml"))
    # VersionedModel.load would go through load_structured (JSON for .YAML): it is the loader too
    from minegs.site.load import SiteRecord

    upper = raw_site(tmp_path, valid_text(tmp_path), "site.YAML")
    with pytest.raises(ContractError, match=re.escape("ends in .yaml or .yml")):
        SiteRecord.load(upper)
    site = SiteRecord.load(write(tmp_path))
    with pytest.raises(TypeError):
        site.save(tmp_path / "copy.yaml")
