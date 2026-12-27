"""SiteRecord 1.1 and the registration record of a K2 sensor (docs/PHASE10_CONTRACT.md §6.11,
§13.9 "P10-39" and the record versions; P10-T159, and the K2 half of P10-T118, T121–T124).

Every site, cloud and record is made up in the test. No test here needs laspy.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest
from minegs.site import ids
from minegs.site import load as site_load
from minegs.site.guard import minegs_strings
from minegs.site.k2_records import K2ImportRecord, MetricRegistrationRecord
from minegs.site.load import load_site
from minegs.site.records import load_set
from minegs.viz.wording import ranking_violations
from pydantic import ValidationError

import phase10_k2 as k2
import phase10_scene as ps
from test_phase10_records import MATURITY_KEY, _keys, _nulls_without_reason
from test_phase10_site import ok, refused

K2_AT = "sensors[3].artifacts"


@pytest.fixture
def pinned(tmp_path):
    site, pubs = k2.pinned_k2_site(tmp_path)
    return tmp_path, site, pubs


def dump(root: Path, site: dict) -> Path:
    return ps.dump_site(root / "site.yaml", site)


def edited(root: Path, site: dict, edit) -> Path:
    site = copy.deepcopy(site)
    edit(site)
    return dump(root, site)


def repinned(root: Path, site: dict, pubs: dict, **over) -> Path:
    """*site* with another registration in place of its own: the fields of *over* differ."""
    picked = site["sensors"][3]["artifacts"]["tags"]["picked"]["sha256"]
    pub = k2.publish_registration(
        root / "again", pubs["import"], picked, pubs["datum"].record_sha256, **over
    )

    def edit(s):
        s["sensors"][3]["artifacts"]["k2_registration"] = k2.set_pin(root, pub)

    return edited(root, site, edit)


# ---------------------------------------------------------------- P10-T159: the valid site


def test_t159_a_1_1_site_with_every_new_key_is_valid(pinned):
    root, site, pubs = pinned
    lines = ok(dump(root, site)).splitlines()
    assert lines[-1] == "site.yaml is valid: SiteRecord 1.1, every pin verified"
    art = site["sensors"][3]["artifacts"]
    picked = art["tags"]["picked"]
    k2reg_id = pubs["registration"].directory.name.removeprefix("k2reg_")
    at = lines.index(
        f"     tags.picked: {root / 'picked.csv'} (sha256 {picked['sha256']}, verified)"
    )
    assert lines[at + 1 : at + 7] == [
        f"       tags.picked: picked_in_sha256 {picked['picked_in_sha256']}",
        f"       tags.picked.tool: verbatim text, not shown (sha256 {ps.sha('CloudCompare 2.13')})",
        f"       tags.picked.operator: verbatim text, not shown (sha256 {ps.sha('홍길동')})",
        f"     k2_import: {pubs['import'].directory} (sha256 {pubs['import'].record_sha256}, "
        "verified)",
        f"     k2_registration: {pubs['registration'].directory} (sha256 "
        f"{pubs['registration'].record_sha256}, verified)",
        f"       k2_registration: k2reg_id {k2reg_id}; its split, import, picked CSV and datum "
        "agree with site.yaml",
    ]
    at = lines.index("scanner_assisted, in site.yaml order: 1")
    assert lines[at + 1] == (
        "  1. theta_k2depth: base theta, supervised_by k2, excluded no, geometry minegs_surface, "
        "view_model minegs_run_ply"
    )
    assert [line.split(":")[0].strip() for line in lines[at + 2 : at + 5]] == [
        "run",
        "surfaces.15000",
        "surfaces.30000",
    ]
    assert ranking_violations([line.replace(str(root), "<site>") for line in lines]) == []


def test_t159_a_1_0_site_is_read_as_before(tmp_path):
    out = ok(ps.write_site(tmp_path))
    assert out.splitlines()[-1] == "site.yaml is valid: SiteRecord 1.0, every pin verified"
    assert "scanner_assisted" not in out and "dark_masks" not in out
    assert load_site(tmp_path / "site.yaml").site.schema_version == "1.0"
    # a 1.0 file may hold what 1.1 refuses for a K2 sensor, and its K2 import is verified
    pub = k2.publish_import(tmp_path / "out", *k2.small_cloud())
    sensor = k2.k2_sensor(k2_import=k2.set_pin(tmp_path, pub)) | {"view_model": "k2_3dgs_import"}
    site = ps.site_dict(tmp_path)
    site["sensors"].append(sensor)
    assert "view_model k2_3dgs_import" in ok(dump(tmp_path, site))
    site["schema_version"] = "1.1"
    refused(dump(tmp_path, site), "sensor 'k2': the view_model of an xgrids_k2 sensor is none")


def test_the_version_refusal_names_both_versions(tmp_path):
    for version in ("1.2", 1.1, ["1.1"], None):
        refused(
            ps.write_site(tmp_path, schema_version=version),
            'schema_version is the quoted string "1.0" (SiteRecord 1.0, '
            'docs/PHASE10_CONTRACT.md §6.1) or "1.1"',
        )


@pytest.mark.parametrize("key", ["scanner_assisted", "dark_masks", "dark_masks null", "picked"])
def test_t159_a_1_1_key_in_a_1_0_file_is_refused_by_name(pinned, key):
    root, site, _ = pinned
    del site["scanner_assisted"]
    sensor = site["sensors"].pop()
    site["schema_version"] = "1.0"
    ok(dump(root, site))  # without the three keys the file is a good 1.0 file
    if key == "picked":
        sensor["artifacts"] = {"tags": sensor["artifacts"]["tags"]}
        site["sensors"].append(sensor)
        name = f"{K2_AT}.tags.picked"
    else:
        name = key.split()[0]
        site[name] = {
            "scanner_assisted": [],  # also an empty list is the key
            "dark_masks": ps.artifact_dir(root, "dark", "dark_masks.json"),
            "dark_masks null": None,
        }[key]
    refused(dump(root, site), f'says schema_version "1.0" and holds {name}, which only', '"1.1"')


def test_t159_a_dark_masks_pin_is_refused_until_m3b(pinned):
    root, site, _ = pinned
    ok(edited(root, site, lambda s: s.update(dark_masks=None)))
    pin = ps.artifact_dir(root, "dark", "dark_masks.json")
    refused(
        edited(root, site, lambda s: s.update(dark_masks=pin)),
        "not a valid site.yaml: site.yaml: dark_masks: the dark_masks record is defined by M3-b",
    )
    refused(
        edited(root, site, lambda s: s.update(dark_masks={**pin, "level": 128})),
        "dark_masks.level: Extra inputs are not permitted",
    )


# ---------------------------------------------------------------- P10-T159: the K2 pins


@pytest.mark.parametrize("entry", ["sensors[0]", "sensors[1]", "sensors[2]", "combined[0]"])
@pytest.mark.parametrize("key", ["k2_import", "k2_registration", "tags"])
def test_t159_only_a_k2_sensor_has_the_k2_pins(pinned, key, entry):
    root, site, _ = pinned
    pin = site["sensors"][3]["artifacts"][key]
    name = "tags.picked" if key == "tags" else key

    def edit(s):
        if entry == "combined[0]":
            row = {
                "combined_id": "both",
                "components": ["theta", "iphone"],
                "geometry": "none",
                "view_model": "none",
            }
            s["combined"] = [{**row, "artifacts": {key: pin}}]
        else:
            s["sensors"][int(entry[8])]["artifacts"][key] = pin

    refused(
        edited(root, site, edit),
        f"{entry}: artifacts.{name}: only a sensor of kind xgrids_k2 has such a pin",
    )


def test_t159_an_edited_k2_artifact_is_refused(pinned):
    """P10-T159, and P10-T118 for the two sets: every file under a K2 pin is hashed again."""
    root, site, pubs = pinned
    site_yaml = dump(root, site)
    ok(site_yaml)
    imported, registration = pubs["import"].directory, pubs["registration"].directory
    for path, where, message in (
        (imported / "k2_import.json", "k2_import", "sha256 mismatch"),
        (imported / "k2_SOURCE.ply", "k2_import", "member k2_SOURCE.ply changed"),
        (registration / "metric_registration.json", "k2_registration", "sha256 mismatch"),
        (registration / "k2_TLS_GLOBAL.ply", "k2_registration", "member k2_TLS_GLOBAL.ply changed"),
        (root / "picked.csv", "tags.picked", "sha256 mismatch"),
    ):
        data = path.read_bytes()
        path.chmod(0o644)
        path.write_bytes(data + b"\n")
        refused(site_yaml, f"1 pin(s) do not hold: {K2_AT}.{where}: ", message)
        path.write_bytes(data)
    for path in (imported / "k2_import.json", registration / "metric_registration.json"):
        data = path.read_bytes()
        path.unlink()
        refused(site_yaml, "incomplete (미완료)", f"it has no {path.name}")
        path.write_bytes(data)
    ok(site_yaml)


def test_the_k2_pins_of_one_sensor_belong_together(pinned):
    """§13.9 "P10-39": what the registration was made from is what site.yaml pins, and every
    disagreement is named in one refusal."""
    root, site, pubs = pinned
    k2reg_id = pubs["registration"].directory.name.removeprefix("k2reg_")
    who = f"the registration {k2reg_id}"

    def artifacts(edit):
        return edited(root, site, lambda s: edit(s["sensors"][3]["artifacts"]))

    refused(
        artifacts(lambda a: a["tags"]["picked"].update(picked_in_sha256="4" * 64)),
        f"{K2_AT}.tags.picked.picked_in_sha256: site.yaml {'4' * 64}, the k2_SOURCE.ply of the",
    )
    refused(
        artifacts(lambda a: a.pop("k2_import")),
        f"{who} binds {K2_AT}.k2_import {pubs['import'].record_sha256}, which site.yaml does not",
    )
    refused(
        artifacts(lambda a: a.pop("tags")),
        f"{who} binds {K2_AT}.tags.picked",
        "which site.yaml does not pin",
    )
    refused(
        edited(root, site, lambda s: s["datum"].pop("record")),
        f"{who} binds datum.record {pubs['datum'].record_sha256}, which site.yaml does not pin",
    )

    # another import, another picked CSV and another sensor, all in one message
    other = k2.publish_import(root / "other", *k2.small_cloud(4))
    csv = b"id,x,y,z\nT0.ctr,0,0,1\n"
    (root / "picked_b.csv").write_bytes(csv)

    def everything(s):
        s["sensors"][3]["sensor_id"] = s["scanner_assisted"][0]["supervised_by"] = "k2_b"
        a = s["sensors"][3]["artifacts"]
        a["k2_import"] = k2.set_pin(root, other)
        a["tags"]["picked"].update(
            file="picked_b.csv",
            sha256=ps.bsha(csv),
            picked_in_sha256=dict(other.members)["k2_SOURCE.ply"],
        )

    refused(
        edited(root, site, everything),
        "the pinned K2 artifacts do not belong together: ",
        f"site.yaml pins it at sensor k2_b, {who} is of sensor k2",
        f"{K2_AT}.k2_import: site.yaml pins {other.record_sha256}, {who} binds",
        f"{K2_AT}.tags.picked: site.yaml pins {ps.bsha(csv)}, {who} binds",
        f"{K2_AT}.k2_registration: k2_import.cloud_sha256 is not what the pinned import says",
    )


@pytest.mark.parametrize(
    "name, value",
    [
        ("cloud_sha256", "5" * 64),
        ("files", [{"sha256": "5" * 64, "format": "las"}]),
        ("files", [{"sha256": ps.sha("map.las"), "format": "laz"}]),
        (
            "unit_evidence",
            {"kind": "las_geokey", "value": "m", "note": k2.UNIT_NOTES["las_geokey"]},
        ),
    ],
)
def test_what_a_registration_copied_from_its_import_is_compared(pinned, name, value):
    root, site, pubs = pinned
    copied = k2.registration_body(pubs["import"], "0" * 64)["k2_import"]
    flat = refused(
        repinned(root, site, pubs, k2_import={**copied, name: value}),
        f"{K2_AT}.k2_registration: k2_import.{name} is not what the pinned import says",
    )
    assert flat.count("is not what the pinned import says") == 1


@pytest.mark.parametrize("sensor_id", ["k2", "k2_b"])
def test_a_registration_of_another_split_is_exit_3(pinned, sensor_id):
    """§7.2 "split_sha256 불일치": exit 3 for the K2 registration too, also when something else
    about it is wrong."""
    root, site, pubs = pinned
    other = ids.split_sha256({"control": ["T1", *ps.CONTROL[1:]], "check": ps.CHECK, "photo": []})
    site_yaml = repinned(root, site, pubs, split_sha256=other, sensor_id=sensor_id)
    refused(site_yaml, "the split differs from the one the registration", other, code=3)


# ---------------------------------------------------------------- scanner_assisted (structure)


def test_t121_scanner_assisted_rows_keep_the_order_of_the_file(pinned):
    root, site, _ = pinned
    first = site["scanner_assisted"][0]
    second = {**first, "row_id": "a_iphone_k2depth", "base": "iphone", "artifacts": {}}

    def rows(order):
        out = ok(edited(root, site, lambda s: s.update(scanner_assisted=order)))
        return re.findall(r"^  \d\. (\w+): base", out, re.M)

    assert rows([first, second]) == ["theta_k2depth", "a_iphone_k2depth"]
    assert rows([second, first]) == ["a_iphone_k2depth", "theta_k2depth"]


@pytest.mark.parametrize(
    "over, message",
    [
        ({"base": "nobody"}, "base 'nobody' is not a theta360 or iphone sensor of this site"),
        ({"base": "k2"}, "base 'k2' is not a theta360 or iphone sensor"),
        ({"base": "both"}, "base 'both' is not a theta360 or iphone sensor"),
        ({"supervised_by": "nobody"}, "supervised_by 'nobody' is not an xgrids_k2 sensor"),
        ({"supervised_by": "iphone"}, "supervised_by 'iphone' is not an xgrids_k2 sensor"),
        ({"supervised_by": 2}, "scanner_assisted[0].supervised_by: a sensor id must be a quoted"),
        ({"row_id": "theta"}, "row_id 'theta' is already the id of another row"),
        ({"row_id": "both"}, "row_id 'both' is already the id of another row"),
        ({"row_id": "best_theta"}, "row_id 'best_theta' holds an ordering word"),
        ({"row_id": "Theta K2"}, "row_id 'Theta K2' is not ^[a-z0-9]"),
        ({"row_id": 7}, "scanner_assisted[0].row_id: row_id must be a quoted string"),
        ({"exclude": {"reason": " "}}, "scanner_assisted[0].exclude: exclude needs a reason"),
        ({"geometry": "sensor_point_cloud"}, "geometry: Input should be 'minegs_surface'"),
        ({"view_model": "none"}, "view_model: Input should be 'minegs_run_ply'"),
        ({"kind": "theta360"}, "scanner_assisted[0].kind: Extra inputs are not permitted"),
        ({"artifacts": {"sfm": {}}}, "artifacts.sfm: Extra inputs are not permitted"),
        ({"artifacts": {"surface": {}}}, "artifacts.surface (one surface) is replaced"),
        ({"artifacts": {"surfaces": {"15000": {}}}}, 'exactly the keys "15000" and "30000"'),
    ],
    ids=lambda v: "-".join(v) if isinstance(v, dict) else "",
)
def test_t159_a_scanner_assisted_row_is_checked(pinned, over, message):
    root, site, _ = pinned

    def edit(s):
        s["combined"] = [
            {
                "combined_id": "both",
                "components": ["theta", "iphone"],
                "geometry": "none",
                "view_model": "none",
            }
        ]
        s["scanner_assisted"][0].update(over)

    refused(edited(root, site, edit), message)


def test_t159_a_row_twice_and_a_reference_as_base_are_refused(pinned):
    root, site, _ = pinned
    refused(
        edited(root, site, lambda s: s["scanner_assisted"].append(s["scanner_assisted"][0])),
        "row_id 'theta_k2depth' is already the id of another row",
    )

    def theta_is_the_reference(s):
        s["sensors"][0]["role"], s["sensors"][1]["role"] = "measured", "reference"

    refused(
        edited(root, site, theta_is_the_reference), "base 'theta' is not a theta360", "measured"
    )


def test_a_changed_scanner_assisted_artifact_is_refused(pinned):
    root, site, _ = pinned
    site_yaml = dump(root, site)
    (root / "sa" / "run" / "run.json").write_bytes(b"{ }\n")
    refused(site_yaml, "scanner_assisted[0].artifacts.run: sha256 mismatch")


def test_a_refusal_names_the_key_as_the_file_writes_it(pinned):
    """The two forms of a tag pin add nothing to the place of an error."""
    root, site, _ = pinned
    for block, key, where in (
        (lambda s: s["sensors"][1]["artifacts"], "tags", "sensors[1].artifacts.tags"),
        (lambda s: s["datum"], "e57_tags", "datum.e57_tags"),
    ):
        for value, name in (({"path": "a"}, "record_sha256"), ({"picked": {}}, "picked.sha256")):
            site_yaml = edited(root, site, lambda s, b=block, k=key, v=value: b(s).update({k: v}))
            refused(site_yaml, f"{where}.{name}: Field required")
    refused(
        edited(root, site, lambda s: s["tags"].update(picked={})),
        "tags.picked: Extra inputs are not permitted",
    )


def test_free_text_of_the_new_keys_never_reaches_the_console(pinned):
    """AD-25, §11: tool, operator and reason may hold any word and are shown nowhere."""
    root, site, _ = pinned
    words = {"tool": "best 뷰어", "operator": "최고의 측량사", "reason": "우수하지 않은 촬영"}

    def edit(s, **bad):
        picked = s["sensors"][3]["artifacts"]["tags"]["picked"]
        picked.update(tool=words["tool"], operator=words["operator"], **bad)
        s["scanner_assisted"][0]["exclude"] = {"reason": words["reason"]}

    shown = ok(edited(root, site, edit))
    assert "excluded yes (reason kept verbatim, not shown)" in shown
    shown += refused(
        edited(root, site, lambda s: edit(s, picked_in_sha256="7")),
        f"{K2_AT}.tags.picked.picked_in_sha256: a pin is a sha256",
    )
    shown += refused(
        edited(root, site, lambda s: edit(s, operator_id=1)),
        f"{K2_AT}.tags.picked.operator_id: Extra inputs are not permitted",
    )
    for text in words.values():
        assert text not in shown and text.split()[0] not in shown


# ---------------------------------------------------------------- MetricRegistrationRecord


def test_t122_t123_the_registration_record(pinned):
    _, _, pubs = pinned
    directory = pubs["registration"].directory
    text = (directory / "metric_registration.json").read_text(encoding="utf-8")
    data = json.loads(text, parse_constant=lambda t: pytest.fail(t))
    assert _nulls_without_reason(data, MetricRegistrationRecord.VERBATIM_KEYS) == []
    assert [k for k in _keys(data) if MATURITY_KEY.search(k)] == []
    strings = minegs_strings(data, MetricRegistrationRecord.VERBATIM_KEYS)
    assert ranking_violations(strings) == []
    assert data["k2_import"]["unit_evidence"]["kind"] == "declared_by_human"
    assert site_load.K2_RECORD_FILES == {
        "k2_import": K2ImportRecord.RECORD_FILE,
        "k2_registration": MetricRegistrationRecord.RECORD_FILE,
    }


def test_th20_is_judged_on_every_read(pinned):
    """§5 TH20 and the record versions of §13.9: a scale edited into a pinned record is refused
    although its new sha256 is pinned."""
    root, site, pubs = pinned
    path = pubs["registration"].directory / "metric_registration.json"
    good = json.loads(path.read_text(encoding="utf-8"))
    path.chmod(0o644)

    def with_scale(scale: float, gate: float) -> Path:
        data = copy.deepcopy(good)
        data["sim3_diag"]["scale"] = scale
        data["gates"]["unit_sanity_abs_s_minus_1"] = gate
        path.write_text(json.dumps(data), encoding="utf-8")
        sha = ps.bsha(path.read_bytes())
        pin = "k2_registration"
        return edited(
            root, site, lambda s: s["sensors"][3]["artifacts"][pin].update(record_sha256=sha)
        )

    ok(with_scale(1.0625, 0.0625))
    th20 = "sim3_diag.scale 0.3048: |s - 1| 0.6952 > 0.10 (unit check, TH20)"
    refused(with_scale(0.3048, 0.0), th20)
    refused(with_scale(0.3048, 1.0 - 0.3048), th20)
    refused(with_scale(1.12, 1.12 - 1.0), "sim3_diag.scale 1.12: |s - 1| 0.12 > 0.10")
    refused(with_scale(1.0625, 0.0), "unit_sanity_abs_s_minus_1 is not |sim3_diag.scale - 1|")


def test_the_registration_record_refuses_what_the_command_never_writes(pinned):
    root, _, pubs = pinned
    body = k2.registration_body(pubs["import"], "0" * 64)
    layout = body["gates"]["layout"]
    control, check = body["control"], body["check"]
    mirror = ((-1.0, 0.0, 0.0, 0.0), *ps.IDENTITY[1:])
    scaled = ((1.01, 0.0, 0.0, 0.0), *ps.IDENTITY[1:])
    one_wall = {**layout, "s3_s1": 0.001}
    for i, (over, message) in enumerate(
        [
            ({"T": mirror}, "T is a reflection"),
            ({"T": scaled}, "T is not a rigid transform"),
            ({"source_frame": "TLS_GLOBAL"}, "Input should be 'SOURCE'"),
            ({"tag_origin": "triangulated"}, "Input should be 'picked_by_human'"),
            ({"check": [*check, {**check[0], "tag_id": "T0", "chainage_m": 90.0}]}, "tag twice"),
            ({"control": control[1:]}, "control.. and gates.layout.chainage_m differ"),
            ({"control": control[::-1]}, "ascending chainage"),
            ({"check": check[::-1]}, "ascending chainage"),
            ({"gates": {**body["gates"], "layout": one_wall}}, "meets every TH15 rule"),
            ({"k2_import": {**body["k2_import"], "files": []}}, "at least 1 item"),
            ({"along_axis_drift_slope_mm_per_m": float("nan")}, "finite number"),
        ]
    ):
        with pytest.raises(ValidationError, match=message):
            k2.publish_registration(root / f"bad{i}", pubs["import"], "0" * 64, "0" * 64, **over)
    record = load_set(pubs["registration"].directory, MetricRegistrationRecord).record
    for over, message in (
        ({"members": []}, "members.. of a K2 registration is k2_TLS_GLOBAL.ply alone"),
        ({"inputs": []}, "one picked CSV"),
    ):
        with pytest.raises(ValidationError, match=message):
            MetricRegistrationRecord.model_validate(record.model_dump(mode="json") | over)
