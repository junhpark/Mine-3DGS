"""Phase 10 M2 ``minegs ingest k2 register`` (docs/PHASE10_CONTRACT.md §13.9 "P10-39", §6.11, §7.1).

P10-T65 to P10-T68, P10-T155, P10-T156, the LAS part of G1-M2 (§10.2) and the k2reg_ part of
P10-T117 to P10-T120 and P10-T122 to P10-T124. The datum of every scene is made by ``site
datum-check`` from synthetic inputs; the K2 cloud and the picked corners are made up here.

Unless a test says otherwise the datum inputs carry no noise, so what is measured is the K2 side.
Only the tests that import a LAS need laspy, and they import it inside the command.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from minegs.core.errors import ProtocolViolation
from minegs.core.frames import SE3
from minegs.core.publish import Published
from minegs.site import k2_las, k2_register
from minegs.site.csvio import points_csv_bytes, read_points_csv
from minegs.site.fit import rotation_angle_rad
from minegs.site.guard import minegs_strings
from minegs.site.k2_records import SOURCE_PLY, TLS_PLY, K2ImportRecord, MetricRegistrationRecord
from minegs.site.records import DatumRecord, load_set
from minegs.viz.wording import ranking_violations

import phase10_k2 as k2
import phase10_scene as ps
from phase10_k2 import plain, run
from test_phase10_exit_codes import DAMAGE, _child, _damage, _deny
from test_phase10_records import MATURITY_KEY, _keys, _nulls_without_reason

CONTROL_CSV, CHECK_CSV = DatumRecord.CONTROL_CSV, DatumRecord.CHECK_CSV
real_publish_set = k2_register.publish_set


@pytest.fixture(scope="module")
def base(tmp_path_factory, dataset_small):
    return k2.K2Scene(tmp_path_factory.mktemp("k2scene") / "s", dataset_small.dataset_dir)


@pytest.fixture
def scene(base, tmp_path):
    return base.copy(tmp_path / "s")


def accepted(scene, out: str = "reg"):
    r = scene.register(out)
    assert r.code == 0, r.err
    assert sorted(p.name for p in r.directory.iterdir()) == [TLS_PLY, "metric_registration.json"]
    return r


def refused(scene, *fragments: str, code: int = 2, out: str = "reg") -> str:
    r = scene.register(out)
    assert r.code == code, r.out + r.err
    assert r.out == "" and not (scene.root / out).exists()
    for f in fragments:
        assert f in r.err, (f, r.err)
    return r.err


def validate(scene):
    return run("site", "validate", scene.write())


def pin_registration(scene, r) -> None:
    scene.sensor["artifacts"]["k2_registration"] = {
        "path": r.directory.relative_to(scene.root).as_posix(),
        "record_sha256": ps.bsha((r.directory / "metric_registration.json").read_bytes()),
    }


def datum_ctr(scene, name: str) -> dict[str, np.ndarray]:
    rows = read_points_csv(scene.datum_dir / name, frame="TLS_GLOBAL", kind="ctr")
    return {pid.split(".")[0]: np.array(xyz) for pid, xyz in rows.items()}


def ctr(corners: dict[str, np.ndarray], tag: str) -> np.ndarray:
    return np.mean([corners[f"{tag}.c{i}"] for i in range(4)], axis=0)


def by_tag(rows: list[dict]) -> dict[str, dict]:
    return {r["tag_id"]: r for r in rows}


def orthogonal_fit(src: np.ndarray, dst: np.ndarray, det: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """``(R, t)`` of the least-squares map with ``det(R) = det``, worked out apart from minegs."""
    a, b = src - src.mean(axis=0), dst - dst.mean(axis=0)
    U, _, Vt = np.linalg.svd(a.T @ b)
    R = (U @ np.diag([1.0, 1.0, det * np.sign(np.linalg.det(U @ Vt))]) @ Vt).T
    return R, dst.mean(axis=0) - R @ src.mean(axis=0)


# ---------------------------------------------------------------- P10-T65: the only door


def test_t65_the_import_is_source_and_the_registration_is_measured(scene, monkeypatch):
    """P10-T65: the import of a LAS writes frame SOURCE only, and neither command asks the
    declaration of the 0C dataset (``resolve_tls_from_source``) for a transform."""

    def declared(*a, **kw):
        raise AssertionError("the declaration door is used")

    monkeypatch.setattr("minegs.dataset.frames.resolve_tls_from_source", declared)
    monkeypatch.setattr("minegs.dataset.materialize.resolve_tls_from_source", declared)
    las = k2.write_las(scene.root / "map.las", 50)
    out = scene.root / "k2"
    assert run("ingest", "k2", "cloud", las, "--unit", "m", "--out-root", out).code == 0
    (directory,) = out.iterdir()
    assert k2.read_cloud(directory / SOURCE_PLY).frame == "SOURCE"
    for p in directory.iterdir():
        assert b"TLS_GLOBAL" not in p.read_bytes()
    r = accepted(scene)
    assert r.record["source_frame"] == "SOURCE" and r.record["target_frame"] == "TLS_GLOBAL"
    assert k2.read_cloud(r.directory / TLS_PLY).frame == "TLS_GLOBAL"


def test_t65_an_import_record_in_tls_global_is_refused(scene):
    path = scene.import_dir / "k2_import.json"
    text = path.read_text(encoding="utf-8")
    assert text.count('"frame": "SOURCE"') == 1
    path.write_text(text.replace('"frame": "SOURCE"', '"frame": "TLS_GLOBAL"'), encoding="utf-8")
    pin = scene.sensor["artifacts"]["k2_import"]
    pin["record_sha256"] = ps.bsha(path.read_bytes())
    refused(scene, "not a valid K2ImportRecord", "Input should be 'SOURCE'")


def test_t65_a_tls_global_cloud_without_its_record_is_never_read(scene):
    """P10-T65: a ``k2reg_`` directory with the cloud alone is 미완료, as a pin and as K2_DIR."""
    r = accepted(scene)
    pin_registration(scene, r)
    (r.directory / "metric_registration.json").unlink()
    done = validate(scene)
    assert done.code == 2 and "incomplete (미완료)" in done.err
    argv = ("--site", scene.write(), "--picked", scene.picked, "--out-root", scene.root / "x")
    done = run("ingest", "k2", "register", r.directory, *argv)
    assert done.code == 2 and "incomplete (미완료): it has no k2_import.json" in done.err
    assert [p.name for p in r.directory.iterdir()] == [TLS_PLY]


# ---------------------------------------------------------------- P10-T66: what is measured


@pytest.mark.parametrize(("drift", "slope"), [(0.005, 5.0), (-0.005, -5.0)])
def test_t66_a_drift_is_measured_and_not_corrected(scene, drift, slope):
    """P10-T66: 5 mm/m comes back within 0.5, positive when the K2 cloud is the longer one. The
    residuals are |T p - q| of the picked and the datum ``.ctr`` under the recorded T."""
    corners = scene.pick(noise=0.005, drift=drift, seed=3)
    r = accepted(scene)
    rec = r.record
    assert abs(rec["along_axis_drift_slope_mm_per_m"] - slope) <= 0.5
    assert 0.0 < rec["along_axis_drift_slope_se_mm_per_m"] < 0.2
    T = SE3.from_matrix(rec["T"])
    assert np.linalg.det(np.array(rec["T"])[:3, :3]) == pytest.approx(1.0, abs=1e-12)  # no scale
    for part, name in (("control", CONTROL_CSV), ("check", CHECK_CSV)):
        truth, rows = datum_ctr(scene, name), by_tag(rec[part])
        assert set(rows) == set(truth) == set(ps.CONTROL if part == "control" else ps.CHECK)
        for tag, q in truth.items():
            want = np.linalg.norm(T.apply(ctr(corners, tag)) - q)
            assert rows[tag]["residual_m"] == pytest.approx(want, abs=1e-9)
            assert rows[tag]["chainage_m"] == pytest.approx(ps.DATUM_TAGS[tag][0][0], abs=1e-6)
    assert max(row["residual_m"] for row in rec["check"]) > 0.05  # what a corrected fit would hide
    assert f"drift along the axis {rec['along_axis_drift_slope_mm_per_m']:+.4g} mm/m" in r.out


def test_t66_the_numbers_are_those_of_a_second_calculation(scene):
    """P10-T66, AD-20: one SE3 on every control ``.ctr`` and on nothing else, and each number of
    the record worked out here from the picks and the CSVs of the datum."""
    corners = scene.pick(noise=0.005, drift=0.005, seed=3)
    rec = accepted(scene).record
    truth = {**datum_ctr(scene, CONTROL_CSV), **datum_ctr(scene, CHECK_CSV)}
    src, dst = np.array([ctr(corners, t) for t in truth]), np.array(list(truth.values()))
    n = len(ps.CONTROL)
    p, q = src[:n], dst[:n]
    R, t = orthogonal_fit(p, q)
    assert np.abs(np.array(rec["T"])[:3] - np.column_stack([R, t])).max() <= 1e-9

    centred = p - p.mean(axis=0)
    scale = np.sum(centred @ R.T * (q - q.mean(axis=0))) / np.sum(centred**2)
    assert rec["sim3_diag"]["scale"] == pytest.approx(scale, abs=1e-12)
    for det, name in ((1, "rms_proper"), (-1, "rms_reflect")):
        S, u = orthogonal_fit(p, q, det)
        rms = np.sqrt(np.mean(np.sum((p @ S.T + u - q) ** 2, axis=1)))
        assert rec["reflection_test"][name] == pytest.approx(rms, abs=1e-9), name
    for i, tag in enumerate(ps.CONTROL):
        S, u = orthogonal_fit(np.delete(p, i, axis=0), np.delete(q, i, axis=0))
        loo = np.linalg.norm(S @ p[i] + u - q[i])
        assert by_tag(rec["control"])[tag]["loo_residual_m"] == pytest.approx(loo, abs=1e-9)

    x = dst[:, 0]  # the centerline runs along x from 0 to 70 m
    (slope, _), cov = np.polyfit(x, (src @ R.T + t - dst)[:, 0], 1, cov=True)
    assert rec["along_axis_drift_slope_mm_per_m"] == pytest.approx(1000 * slope, abs=1e-6)
    se = 1000 * np.sqrt(cov[0, 0])
    assert rec["along_axis_drift_slope_se_mm_per_m"] == pytest.approx(se, abs=1e-6)

    layout = rec["gates"]["layout"]
    sigma = np.sqrt(np.linalg.eigvalsh(np.cov(q.T, bias=True)))[::-1]
    assert layout["sigma_m"] == pytest.approx(sigma, abs=1e-9)
    assert layout["s2_s1"] == pytest.approx(sigma[1] / sigma[0], abs=1e-9)
    assert layout["s3_s1"] == pytest.approx(sigma[2] / sigma[0], abs=1e-9)
    assert layout["coverage"] == pytest.approx(np.ptp(x[:n]) / 70.0, abs=1e-9)


def test_t66_the_check_tags_never_touch_the_fit(scene):
    """AD-20: a check tag picked 0.3 m aside shows in its own residual and in the drift only."""

    def aside(rows):
        for i in range(4):
            rows[f"T3.c{i}"] = rows[f"T3.c{i}"] + [0.3, 0.0, 0.0]

    scene.pick(noise=0.005, seed=3)
    first = accepted(scene, "first").record
    scene.pick(noise=0.005, seed=3, edit=aside)
    second = accepted(scene, "second").record
    for key in ("T", "control", "sim3_diag", "reflection_test", "gates"):
        assert second[key] == first[key], key
    a, b = by_tag(first["check"]), by_tag(second["check"])
    assert b.pop("T3")["residual_m"] == pytest.approx(0.3, abs=0.02)
    assert a.pop("T3")["residual_m"] < 0.02 and a == b
    slope = "along_axis_drift_slope_mm_per_m"
    assert second[slope] != first[slope]


def test_the_drift_has_its_slope_and_standard_error():
    """The regression against numbers worked out by hand: y = 1, 2, 2 on x = 0, 1, 2."""
    slope, se = k2_register._drift(np.array([0.0, 1.0, 2.0]), np.array([1.0, 2.0, 2.0]))
    assert slope == pytest.approx(0.5) and se == pytest.approx(np.sqrt(1.0 / 12.0))


# ---------------------------------------------------------------- P10-T67: what refuses


def test_t67_one_percent_is_measured_and_not_refused(scene):
    """P10-T67: TH16 (LOO < 0.10 m, |s - 1| <= 0.01) belongs to the datum, not to a K2 cloud."""
    scene.pick(noise=0.005, scale=1.01, seed=1)
    r = accepted(scene)
    assert abs(abs(r.record["sim3_diag"]["scale"] - 1.0) - 0.0099) <= 0.0002
    assert r.record["sim3_diag"]["scale"] < 1.0  # K2 -> TLS_GLOBAL
    gate = r.record["gates"]["unit_sanity_abs_s_minus_1"]
    assert gate == abs(r.record["sim3_diag"]["scale"] - 1.0)
    assert 0.35 < max(row["loo_residual_m"] for row in r.record["control"]) < 0.45


def test_t67_millimetres_read_as_metres_name_the_unit(scene):
    scene.pick(scale=1000.0)
    refused(scene, "unit check", "|s - 1| 0.999 > 0.10 (TH20)", "mm, cm, ft or inch")


def one_wall(scene) -> None:
    """Every control tag on the left wall at one height, in the datum (digests bound again) and
    in the picks. The ``layout`` numbers of datum.json stay those of the real, spread layout."""
    truth = dict(scene.truth)
    for t in ps.CONTROL:
        truth[t] = ps.tag_square((ps.DATUM_TAGS[t][0][0], -2.5, 1.5), "left", 0.2)
    rows = {f"{t}.ctr": ctr({f"{t}.{c}": p for c, p in truth[t].items()}, t) for t in ps.CONTROL}
    csv = points_csv_bytes(rows, "TLS_GLOBAL", "ctr")
    scene.edit_datum_csv(CONTROL_CSV, lambda _: csv, bind=True)
    scene.pick(truth=truth)


def test_t67_one_wall_control_is_refused_from_the_coordinates(scene):
    """P10-T67: TH15 is computed again; the passing ``layout`` of the pinned record is not taken."""
    one_wall(scene)
    layout = json.loads((scene.datum_dir / "datum.json").read_text(encoding="utf-8"))["layout"]
    assert layout["verdict"] == "pass"
    err = refused(scene, "near_coplanar", "near_collinear")
    assert "mirror:" not in err  # a flat layout says nothing about a mirror image


def test_the_datum_csvs_name_exactly_the_tags_of_the_split(scene):
    """AD-27: a control tag that is gone from the datum is not dropped in silence."""

    def without_t4(csv: bytes) -> bytes:
        return b"".join(r for r in csv.splitlines(keepends=True) if not r.startswith(b"T4."))

    scene.edit_datum_csv(CONTROL_CSV, without_t4, bind=True)
    refused(scene, "its rows are T0.ctr, T2.ctr, T6.ctr, T8.ctr, not the tags of the split")


@pytest.mark.parametrize("form", ["minegs", "id_quoted", "all_quoted", "id_last"])
@pytest.mark.parametrize("bind", [False, True], ids=["edited in place", "bound again"])
def test_t67_a_check_tag_in_the_control_csv_is_exit_3(scene, bind, form):
    """P10-T67: a leak is exit 3 whether the CSV still has its digest or not, and also in a CSV that
    another program saved: the id of ``T3`` or every cell in quotes, or the id column last."""
    check = (scene.datum_dir / CHECK_CSV).read_text(encoding="utf-8").splitlines()
    (leak,) = [line for line in check if line.startswith("T3.ctr")]

    def leaky(csv: bytes) -> bytes:
        table = [ln.split(",") for ln in [*csv.decode("ascii").splitlines(), leak]]
        if form == "id_quoted":
            table[-1][0] = f'"{table[-1][0]}"'
        elif form == "all_quoted":
            table = [[f'"{cell}"' for cell in row] for row in table]
        elif form == "id_last":
            table = [[*row[1:], row[0]] for row in table]
        return ("\n".join(",".join(row) for row in table) + "\n").encode("ascii")

    scene.edit_datum_csv(CONTROL_CSV, leaky, bind=bind)
    refused(scene, "check_tag_in_control", "holds T3, check tag(s)", code=3)


def test_t67_the_leak_check_reads_whole_tag_ids(tmp_path):
    """T1 is not T10, T11 or the T of TLS_GLOBAL: a sound control CSV beside a check tag T1 is not a
    leak, and one row more is."""
    loaded = SimpleNamespace(site=SimpleNamespace(split=SimpleNamespace(check=["T1", "T2"])))
    rows = {f"T{n}.ctr": (float(n), 0.0, 1.0) for n in (0, 10, 11, 21)}
    csv = tmp_path / CONTROL_CSV
    csv.write_bytes(points_csv_bytes(rows, "TLS_GLOBAL", "ctr"))
    k2_register._refuse_leak(loaded, csv)
    csv.write_bytes(points_csv_bytes({**rows, "T1.ctr": (1.0, 0.0, 1.0)}, "TLS_GLOBAL", "ctr"))
    with pytest.raises(ProtocolViolation, match=r"holds T1, check tag\(s\)"):
        k2_register._refuse_leak(loaded, csv)


def test_t67_another_split_than_the_datum_s_is_exit_3(scene):
    scene.site["tags"]["ids"].append("T9")
    scene.site["split"]["photo"] = ["T9"]
    refused(scene, "the split differs from the pinned DatumRecord", code=3)


# ---------------------------------------------------------------- P10-T68: the picked CSV


def test_t68_corners_picked_in_another_cloud_are_refused(scene):
    """P10-T68: the digest is that of ``k2_SOURCE.ply``, not of the record or the LAS."""
    r = accepted(scene)
    assert r.record["tag_origin"] == "picked_by_human" and r.record["source_frame"] == "SOURCE"
    picked = scene.sensor["artifacts"]["tags"]["picked"]
    for sha in (ps.sha("another cloud"), ps.sha("map.las")):
        picked["picked_in_sha256"] = sha
        refused(scene, f"picked_in_sha256 {sha}", "picked in another cloud", out="other")


def test_t68_the_csv_is_the_one_site_yaml_pins(scene):
    scene.picked.write_bytes(scene.picked.read_bytes() + b"T9.c0,1,2,3\n")
    refused(scene, "--picked", "artifacts.tags.picked of sensor 'k2' pins")


@pytest.mark.parametrize(
    ("edit", "message"),
    [
        (lambda s: s["sensors"].pop(), "0 sensors pin this K2 import"),
        (
            lambda s: s["sensors"][-1]["artifacts"]["k2_import"].update(record_sha256="0" * 64),
            "0 sensors pin this K2 import",
        ),
        (
            lambda s: s["sensors"].append({**s["sensors"][-1], "sensor_id": "k2_again"}),
            "2 sensors pin this K2 import",
        ),
        (
            lambda s: s["sensors"][-1]["artifacts"].pop("tags"),
            "sensor 'k2' has no artifacts.tags.picked",
        ),
        (lambda s: s["datum"].pop("record"), "are not: datum.record"),
        (lambda s: s["datum"].pop("centerline"), "are not: datum.centerline"),
    ],
    ids=[
        "no sensor",
        "another import",
        "two sensors",
        "no picked pin",
        "no datum",
        "no centerline",
    ],
)
def test_what_site_yaml_has_to_pin(scene, edit, message):
    edit(scene.site)
    refused(scene, message)


def test_a_1_0_file_cannot_pin_the_csv(scene):
    scene.site["schema_version"] = "1.0"
    del scene.sensor["artifacts"]["tags"]
    refused(scene, 'the key needs schema_version "1.1"')


# ---------------------------------------------------------------- the picked corners (TH14)


def _without(*names: str):
    def edit(rows):
        for name in names:
            del rows[name]

    return edit


def _one_diagonal_aside(rows):
    """Both diagonals of T4 keep their length, and their midpoints are 60 mm apart."""
    for name in ("T4.c1", "T4.c3"):
        rows[name] = rows[name] + [0.06, 0.0, 0.0]


def _misnumbered(rows):
    """T4.c1 was written down as c2, the diagonal partner of c0."""
    rows["T4.c2"] = rows.pop("T4.c1")
    del rows["T4.c3"]


@pytest.mark.parametrize(
    ("edit", "message"),
    [
        (_without("T2.c0", "T2.c1"), "no complete diagonal (c0+c2 or c1+c3) of control tag(s) T2"),
        (_without(*(f"T8.c{i}" for i in range(4))), "of control tag(s) T8"),
        (_without("T3.c0", "T3.c1"), "no_complete_diagonal: picked T3"),
        (_without(*(f"T5.c{i}" for i in range(4))), "has no check tag(s) T5"),
        (_misnumbered, "diagonal_length_mismatch: picked T4 c0c2"),
        (_one_diagonal_aside, "diagonal_midpoint_mismatch: picked T4"),
        (lambda rows: rows.update({"T77.c0": rows["T0.c0"]}), "rows T77.c0 name tags"),
    ],
    ids=[
        "control half",
        "control gone",
        "check half",
        "check gone",
        "misnumbered",
        "one diagonal aside",
        "unknown",
    ],
)
def test_the_picked_corners_are_complete_and_consistent(scene, edit, message):
    scene.pick(edit=edit)
    refused(scene, message)


def test_one_diagonal_is_enough_and_photo_tags_are_optional(tmp_path, dataset_small):
    """A tag needs one complete diagonal, and only the control and check tags have to be picked. A
    corner without its partner and a photo tag that was picked are named on the console. The datum
    has its usual noise here."""
    scene = k2.K2Scene(
        tmp_path / "s",
        dataset_small.dataset_dir,
        tags={**ps.DATUM_TAGS, "T9": ((22.0, 2.5, 1.5), "right")},
        photo=("T9",),
        survey_noise=0.002,
        e57_noise=0.003,
    )
    corners = scene.pick(edit=_without("T1.c1", "T2.c0", "T2.c2"))
    r = accepted(scene)
    assert "picked and not used: T1.c3, T9 (" in r.out
    T = SE3.from_matrix(r.record["T"])
    mid = (corners["T1.c0"] + corners["T1.c2"]) / 2.0
    want = np.linalg.norm(T.apply(mid) - datum_ctr(scene, CHECK_CSV)["T1"])
    assert by_tag(r.record["check"])["T1"]["residual_m"] == pytest.approx(want, abs=1e-9)
    scene.pick(edit=_without(*(f"T9.c{i}" for i in range(4))))
    assert "not used" not in accepted(scene, "without").out


def _mirrored(rows):
    for name in rows:
        rows[name] = rows[name] * [1.0, -1.0, 1.0]


def test_a_mirrored_cloud_is_refused(scene):
    scene.pick(edit=_mirrored)
    refused(scene, "mirror: a reflection fits the control tags better")


def test_a_mirrored_cloud_of_a_short_section_is_asked_about_too(tmp_path, dataset_small):
    """In 10 m of drift the tags spread almost as far across as along, so a mirror image lowers the
    scale below TH20, which is judged first: its refusal has to name the mirror as well."""
    tags = {
        "T0": ((0.5, -2.5, 1.0), "left"),
        "T1": ((1.5, 2.5, 1.5), "right"),
        "T2": ((2.5, 2.5, 2.6), "right"),
        "T3": ((3.5, -2.5, 2.0), "left"),
        "T4": ((5.0, 0.3, 4.0), "ceiling"),
        "T5": ((6.0, 2.5, 1.2), "right"),
        "T6": ((7.5, -2.5, 2.4), "left"),
        "T7": ((8.5, -2.5, 1.4), "left"),
        "T8": ((9.5, 2.5, 1.0), "right"),
    }
    centerline = ((0.0, 0.0, 2.0), (10.0, 0.0, 2.0))
    scene = k2.K2Scene(tmp_path / "s", dataset_small.dataset_dir, tags=tags, centerline=centerline)
    accepted(scene, "right")
    scene.pick(edit=_mirrored)
    refused(scene, "unit check", "(TH20)", "are its axes mirrored")


@pytest.mark.parametrize("value", [1e308, 8e307, 1e200, 0.0])
def test_coordinates_without_a_scale_are_refused(scene, value):
    """No traceback of the SVD or the similarity from numbers nobody can pick (P10-T124)."""
    rng = np.random.default_rng(0)

    def edit(rows):
        for name in rows:
            rows[name] = np.sign(rng.normal(size=3)) * value

    scene.pick(edit=edit)
    refused(scene, "unit check: no scale can be measured", "TH20")


# ---------------------------------------------------------------- P10-T155: the unit


def import_las(scene, unit_per_metre: float = 1.0, n: int = 200) -> Published:
    """Import a LAS whose numbers are *unit_per_metre* times the metres, declared as metres."""
    las = k2.write_las(scene.root / "map.las", n, scale=(k2.SCALE * unit_per_metre,) * 3)
    out = scene.root / "k2"
    r = run("ingest", "k2", "cloud", las, "--unit", "m", "--out-root", out)
    assert r.code == 0, r.err
    (directory,) = out.iterdir()
    loaded = load_set(directory, K2ImportRecord)
    return Published(
        directory,
        loaded.record.publish_method,
        tuple(loaded.record.member_shas().items()),
        K2ImportRecord.RECORD_FILE,
        loaded.record_sha256,
    )


@pytest.mark.parametrize(
    ("unit_per_metre", "deviation"),
    [(1 / 0.3048, 0.6952), (1000.0, 0.999), (100.0, 0.99), (1.12, 0.107143)],
    ids=["ft", "mm", "cm", "12 percent"],
)
def test_t155_a_wrong_unit_is_found_by_the_tags(scene, unit_per_metre, deviation):
    """P10-T155: the declaration lets the file in; the scale of the tags refuses it, before their
    diagonals (which a wrong unit breaks as well) and whatever the evidence for the unit was."""
    scene.bring(import_las(scene, unit_per_metre))
    corners = scene.pick(scale=unit_per_metre)
    diagonal = np.linalg.norm(corners["T0.c0"] - corners["T0.c2"])
    assert (abs(diagonal - 0.2 * np.sqrt(2)) <= 0.040) == (unit_per_metre == 1.12)
    err = refused(
        scene,
        "unit check",
        f"|s - 1| {deviation:g} > 0.10 (TH20)",
        "declared_by_human (사람이 선언한 단위)",
    )
    assert "diagonal" not in err


# ---------------------------------------------------------------- P10-T156: the written set


def test_t156_the_cloud_is_moved_once_and_the_import_is_copied(scene, monkeypatch):
    """P10-T156: the TLS_GLOBAL cloud is the recorded T applied once to the SOURCE cloud, in
    blocks, colours and order kept; the record says which file was imported on what evidence."""
    monkeypatch.setattr(k2_las, "CHUNK_POINTS", 64)

    def whole(*a, **kw):
        raise AssertionError("the whole cloud is read at once")

    monkeypatch.setattr("minegs.core.pointcloud.read_ply", whole)
    scene.bring(import_las(scene, n=200))
    scene.pick(noise=0.005)
    blocks = []
    real_block = k2_register.ply_block
    monkeypatch.setattr(
        k2_register, "ply_block", lambda xyz, rgb: blocks.append(len(xyz)) or real_block(xyz, rgb)
    )
    r = accepted(scene)
    assert blocks == [64, 64, 64, 8]
    source = k2.read_cloud(scene.import_dir / SOURCE_PLY)
    moved = k2.read_cloud(r.directory / TLS_PLY)
    M = np.array(r.record["T"])
    assert np.abs(moved.xyz - (source.xyz @ M[:3, :3].T + M[:3, 3])).max() <= 1e-9
    assert np.array_equal(moved.rgb, source.rgb) and moved.frame == "TLS_GLOBAL"
    imported = json.loads((scene.import_dir / "k2_import.json").read_text(encoding="utf-8"))
    assert r.record["k2_import"] == {
        "record_sha256": ps.bsha((scene.import_dir / "k2_import.json").read_bytes()),
        "cloud_sha256": ps.bsha((scene.import_dir / SOURCE_PLY).read_bytes()),
        "files": [
            {"sha256": ps.bsha((scene.root / "map.las").read_bytes()), "format": "las"},
        ],
        "unit_evidence": {"kind": "declared_by_human", "value": "m", "note": "사람이 선언한 단위"},
    }
    assert r.record["k2_import"]["unit_evidence"] == imported["unit_evidence"]
    assert "unit m: declared_by_human (사람이 선언한 단위)" in r.out
    assert r.record["datum_record_sha256"] == scene.site["datum"]["record"]["record_sha256"]
    datum, centerline = (scene.site["datum"][k] for k in ("record", "centerline"))
    assert [(i["role"], i["path_as_given"], i["sha256"]) for i in r.record["inputs"]] == [
        ("k2_import", str(scene.import_dir), r.record["k2_import"]["record_sha256"]),
        ("picked", str(scene.picked), ps.bsha(scene.picked.read_bytes())),
        ("datum", datum["path"], datum["record_sha256"]),
        ("centerline", centerline["file"], centerline["sha256"]),
    ]


@pytest.mark.parametrize("which", [SOURCE_PLY, TLS_PLY, "k2_import.json"])
def test_t156_an_edited_artifact_of_the_chain_is_refused(scene, which):
    r = accepted(scene)
    pin_registration(scene, r)
    done = validate(scene)
    assert done.code == 0, done.err
    assert "its split, import, picked CSV and datum agree with site.yaml" in done.out
    path = (r.directory if which == TLS_PLY else scene.import_dir) / which
    with open(path, "r+b") as f:
        f.seek(-1, 2)
        last = f.read(1)
        f.seek(-1, 2)
        f.write(b" " if which.endswith(".json") else bytes([last[0] ^ 1]))
    done = validate(scene)
    assert done.code == 2 and "sha256 mismatch" in done.err


def test_t156_a_scale_edited_into_the_record_is_refused_on_read(scene):
    """P10-T156: TH20 holds when the record is read, also after site.yaml was pinned to the edit."""
    r = accepted(scene)
    path = r.directory / "metric_registration.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["sim3_diag"]["scale"] = 0.3048
    path.write_text(json.dumps(record), encoding="utf-8")
    pin_registration(scene, r)
    done = validate(scene)
    assert done.code == 2 and "sim3_diag.scale 0.3048" in done.err and "TH20" in done.err


# ---------------------------------------------------------------- G1-M2 (§10.2), the LAS part


@pytest.mark.parametrize("seed", range(6))
def test_g1_m2_a_known_transform_comes_back(base, tmp_path, seed):
    """G1-M2 at 5 mm per picked corner and axis: rotation <= 4 mrad, <= 15 mm at the control
    centroid, every leave-one-out < 0.10 m, no better reflection (the tolerances of G1-M1a-datum)."""
    scene = base.copy(tmp_path / "s")
    scene.T = k2.k2_frame(100 + seed)
    scene.pick(noise=0.005, seed=seed)
    rec = accepted(scene).record
    T = SE3.from_matrix(rec["T"])
    assert rotation_angle_rad(T.R, scene.T.R) <= 4e-3
    centroid = np.mean([ps.DATUM_TAGS[t][0] for t in ps.CONTROL], axis=0)
    assert np.linalg.norm(T.apply(scene.T.inverse().apply(centroid)) - centroid) <= 0.015
    assert max(row["loo_residual_m"] for row in rec["control"]) < 0.10
    assert rec["reflection_test"]["verdict"] == "proper"


def test_g1_m2_without_noise_from_the_las_to_tls_global(scene):
    """G1-M2 without noise: T within 1e-6 m at every tag point, and the points of the LAS where
    the true transform puts them. 1 % of scale and the drift: P10-T66 and P10-T67."""
    scene.bring(import_las(scene))
    corners = scene.pick()
    r = accepted(scene)
    T = SE3.from_matrix(r.record["T"])
    picked = np.array(list(corners.values()))
    assert np.linalg.norm(T.apply(picked) - scene.T.apply(picked), axis=1).max() <= 1e-6
    xyz, _ = k2.read_las(scene.root / "map.las")
    moved = k2.read_cloud(r.directory / TLS_PLY).xyz
    assert np.linalg.norm(moved - scene.T.apply(xyz), axis=1).max() <= 1e-6


def test_a_cloud_cut_while_it_is_read_is_refused(scene, monkeypatch):
    """Inside a point, after the first block: no traceback and nothing left (P10-T124)."""
    monkeypatch.setattr(k2_las, "CHUNK_POINTS", 1000)
    scene.bring(k2.publish_import(scene.root / "large", *k2.small_cloud(2500)))
    scene.pick()
    source = scene.import_dir / SOURCE_PLY
    real_block = k2_register.ply_block

    def cut(xyz, rgb):
        os.truncate(source, source.stat().st_size - 40)
        return real_block(xyz, rgb)

    monkeypatch.setattr(k2_register, "ply_block", cut)
    refused(scene, "k2_SOURCE.ply: it changed while it was read")


def test_g1_m2_a_cloud_without_its_frame_is_refused(scene):
    """G1-M2: an import set whose PLY names no frame, or another one, ends as exit 2 while the
    cloud is read, with nothing left. (A header without a unit and a 3DGS PLY: P10-T63, T64.)"""
    xyz, rgb = k2.small_cloud(20)
    good = k2.ply_head("SOURCE", 20) + k2.ply_block(xyz, rgb)
    for i, ply in enumerate(
        (
            good.replace(b"comment minegs frame=SOURCE\n", b""),
            good.replace(b"frame=SOURCE", b"frame=TLS_GLOBAL"),
        )
    ):
        scene.bring(k2.publish_import(scene.root / f"bad{i}", xyz, rgb, ply=ply))
        scene.pick()
        refused(scene, "not the 20 points in frame SOURCE its record names")


# ---------------------------------------------------------------- write once


def _state(directory: Path) -> dict[str, tuple[bytes, int]]:
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in sorted(directory.iterdir())}


def test_t117_an_existing_output_is_refused_before_the_cloud_is_read(scene):
    """P10-T117: the damaged cloud, CSV of the datum and datum pin are not looked at."""
    r = accepted(scene)
    complete = _state(r.directory)
    (scene.import_dir / SOURCE_PLY).write_bytes(b"")
    (scene.datum_dir / CONTROL_CSV).write_bytes(b"")
    done = scene.register()
    assert done.code == 2 and f"already computed at {r.directory}" in done.err
    assert _state(r.directory) == complete
    for name in complete:
        (r.directory / name).unlink()
    mtime = r.directory.stat().st_mtime_ns
    done = scene.register()
    assert done.code == 2 and "미완료" in done.err
    assert list(r.directory.iterdir()) == [] and r.directory.stat().st_mtime_ns == mtime


def test_the_output_id_follows_every_input(scene, base, tmp_path):
    """AD-14: the same inputs give the same id; another CSV, import, sensor id or datum another
    one."""
    names = [accepted(scene).directory.name, accepted(scene, "again").directory.name]
    assert names[0] == names[1]
    scene.pick(noise=0.001)
    names.append(accepted(scene, "picks").directory.name)
    other = base.copy(tmp_path / "o")
    other.sensor["sensor_id"] = "k2_b"
    names.append(accepted(other).directory.name)
    other = base.copy(tmp_path / "p")
    other.bring(k2.publish_import(other.root / "out", *k2.small_cloud(21)))
    other.pick()
    names.append(accepted(other).directory.name)
    other = base.copy(tmp_path / "q")
    rows = {f"{t}.ctr": q for t, q in datum_ctr(other, CHECK_CSV).items()}
    rows["T1.ctr"] = rows["T1.ctr"] + [0.001, 0.0, 0.0]
    csv = points_csv_bytes(rows, "TLS_GLOBAL", "ctr")
    other.edit_datum_csv(CHECK_CSV, lambda _: csv, bind=True)
    names.append(accepted(other).directory.name)
    assert len(set(names[1:])) == 5


def _with_hook(monkeypatch, **hooks):
    monkeypatch.setattr(
        k2_register, "publish_set", lambda *a, **kw: real_publish_set(*a, **kw, **hooks)
    )


def test_t118_an_exception_while_publishing_leaves_nothing(scene, monkeypatch):
    def boom(name):
        raise RuntimeError(f"injected after {name}")

    _with_hook(monkeypatch, _after_member=boom)
    with pytest.raises(RuntimeError, match=r"injected after k2_TLS_GLOBAL\.ply"):
        scene.register()
    assert not (scene.root / "reg").exists()


@pytest.mark.parametrize(
    "which",
    [
        "k2_import.json",
        SOURCE_PLY,
        "picked.csv",
        "datum.json",
        CONTROL_CSV,
        CHECK_CSV,
        "centerline",
    ],
)
def test_t119_an_input_changed_after_it_was_read_is_refused(scene, monkeypatch, which):
    path = {
        "k2_import.json": scene.import_dir / which,
        SOURCE_PLY: scene.import_dir / which,
        "picked.csv": scene.picked,
        "centerline": scene.root / "centerline.csv",
    }.get(which, scene.datum_dir / which)

    def edit():
        with open(path, "ab") as f:
            f.write(b"\n")

    _with_hook(monkeypatch, _before_rehash=edit)
    refused(scene, "changed after it was read")


# ---------------------------------------------------------------- records, texts, damaged inputs


def test_t120_t122_t123_the_record_and_the_console(scene):
    """No ordering word, NaN token, null without a reason or maturity field; the rows stand in
    ascending chainage and the console shows no coordinate of a picked tag."""
    corners = scene.pick(noise=0.005)
    r = accepted(scene)
    keys = MetricRegistrationRecord.VERBATIM_KEYS
    text = (r.directory / "metric_registration.json").read_text(encoding="utf-8")
    assert "NaN" not in text and "Infinity" not in text
    assert _nulls_without_reason(r.record, keys) == []
    assert [k for k in _keys(r.record) if MATURITY_KEY.search(k)] == []
    assert ranking_violations(minegs_strings(r.record, keys)) == []
    assert ranking_violations(k2_register.TEMPLATES.values()) == []
    lines = r.out.splitlines()
    assert ranking_violations(line.replace(str(scene.root), "") for line in lines) == []
    rows = [line.split(":")[0].strip() for line in lines[1:10]]
    assert rows == [f"control {t}" for t in ps.CONTROL] + [f"check {t}" for t in ps.CHECK]
    for part in ("control", "check"):
        chainage = [row["chainage_m"] for row in r.record[part]]
        assert chainage == sorted(chainage)
    assert lines[-1] == f"ingest k2 register: wrote {r.directory}"
    for tag in scene.truth:
        for v in ctr(corners, tag):
            assert f"{abs(v):.3f}"[:-1] not in r.out, (tag, v)


def test_the_rows_follow_the_chainage_and_not_the_tag_number(tmp_path, dataset_small):
    """§6.11 "chainage 순": the centerline runs from the far end, so the tag order turns round.
    The datum is one of basis e57."""
    back = ps.DATUM_CENTERLINE[::-1]
    scene = k2.K2Scene(tmp_path / "s", dataset_small.dataset_dir, basis="e57", centerline=back)
    scene.pick(drift=0.005)
    r = accepted(scene)
    assert [row["tag_id"] for row in r.record["control"]] == ps.CONTROL[::-1]
    assert [row["tag_id"] for row in r.record["check"]] == ps.CHECK[::-1]
    assert r.record["along_axis_drift_slope_mm_per_m"] == pytest.approx(5.0, abs=0.01)


def damage_bound(scene, which: str, how: str) -> bool:
    """Damage an input and bind its digest to the damage, so that its reader meets it; whether
    its bytes changed."""
    path = input_path(scene, which)
    before = path.read_bytes()
    after = DAMAGE[how](before)
    if after is None:
        path.unlink()
    elif which == CONTROL_CSV:
        scene.edit_datum_csv(CONTROL_CSV, lambda _: after, bind=True)
    elif which == SOURCE_PLY:
        scene.bring(k2.publish_import(scene.root / "bad", *k2.small_cloud(20), ply=after))
        scene.pick()
    elif which == "picked.csv":
        scene.pin_picked(after)
    else:
        path.write_bytes(after)
        scene.sensor["artifacts"]["k2_import"]["record_sha256"] = ps.bsha(after)
    return after != before


def input_path(scene, which: str) -> Path:
    return {"picked.csv": scene.picked, CONTROL_CSV: scene.datum_dir / which}.get(
        which, scene.import_dir / which
    )


INPUTS = ["k2_import.json", SOURCE_PLY, "picked.csv", CONTROL_CSV]


@pytest.mark.parametrize("how", list(DAMAGE))
@pytest.mark.parametrize("which", INPUTS)
def test_t124_a_damaged_input_is_exit_2(scene, which, how):
    """P10-T124. The import record holds no bare number, and a JSON key given twice with one value
    reads as one; nothing else gets through."""
    changed = damage_bound(scene, which, how)
    if changed and (which, how) != ("k2_import.json", "line-doubled"):
        refused(scene)
    else:
        assert which == "k2_import.json"
        accepted(scene)


@pytest.mark.parametrize("how", list(DAMAGE))
@pytest.mark.parametrize("which", [TLS_PLY, "metric_registration.json"])
def test_t124_a_damaged_registration_is_refused_by_site_validate(scene, which, how):
    r = accepted(scene)
    pin_registration(scene, r)
    _damage(r.directory / which, how)
    done = validate(scene)
    assert done.code == 2, (done.code, done.err)


@pytest.mark.parametrize("which", INPUTS)
def test_t124_an_unreadable_input_is_exit_2(scene, monkeypatch, which):
    _deny(monkeypatch, input_path(scene, which), "open")
    refused(scene, "cannot be read")


def test_t124_a_child_process_shows_no_traceback(scene):
    scene.pick(scale=1000.0)
    argv = ("--site", scene.write(), "--picked", scene.picked, "--out-root", scene.root / "reg")
    done = _child("ingest", "k2", "register", scene.import_dir, *argv)
    assert done.returncode == 2 and "Traceback" not in done.stderr + done.stdout
    assert "unit check" in plain(done.stderr)


def test_t158_the_registration_needs_no_laspy(scene):
    """P10-T158: exit 0 in a process that cannot import laspy, neither at a module head nor later."""
    argv = ("--site", scene.write(), "--picked", scene.picked, "--out-root", scene.root / "reg")
    done = k2.run_without_laspy("ingest", "k2", "register", scene.import_dir, *argv)
    assert done.returncode == 0, done.stderr


def test_t159_a_dark_masks_pin_is_refused_by_every_command(scene):
    """§13.9: nothing can verify the pin before M3-b, so no command reads past it."""
    scene.site["dark_masks"] = ps.artifact_dir(scene.root, "dark", "dark_masks.json")
    refused(scene, "the dark_masks record is defined by M3-b")
    r = run("site", "datum-check", scene.write(), "--out-root", scene.root / "datum")
    assert r.code == 2 and "the dark_masks record is defined by M3-b" in r.err
    assert not (scene.root / "datum").exists()


@pytest.mark.parametrize("which", ["K2_DIR", "--picked", "--out-root"])
def test_a_path_that_is_no_utf_8_is_refused_before_any_work(scene, monkeypatch, which):
    cp949 = scene.root / os.fsdecode("스캔".encode("cp949"))
    cp949.mkdir()
    paths = {"K2_DIR": scene.import_dir, "--picked": scene.picked, "--out-root": scene.root / "reg"}
    if which != "--out-root":
        paths[which].rename(cp949 / paths[which].name)
    paths[which] = cp949 / paths[which].name

    def work(*a):
        raise AssertionError("an input is read")

    monkeypatch.setattr(k2_register, "load_site", work)
    options = [x for name in ("--picked", "--out-root") for x in (name, paths[name])]
    r = run("ingest", "k2", "register", paths["K2_DIR"], "--site", scene.write(), *options)
    assert r.code == 2 and f"{which} '" in r.err and "not valid UTF-8" in r.err
    assert not paths["--out-root"].exists()


def test_ad26_inputs_inside_a_phase_8_or_9_tree_are_refused(scene):
    argv = ("--site", scene.write(), "--out-root", scene.root / "reg")
    inside = scene.root / "tree"
    inside.mkdir()
    (inside / "picked.csv").write_bytes(scene.picked.read_bytes())
    scene.import_dir.rename(inside / scene.import_dir.name)
    (inside / "visual.json").write_text("{}", encoding="utf-8")
    for k2_dir, picked, what in (
        (inside / scene.import_dir.name, scene.picked, "the K2 import"),
        (scene.root / "out", inside / "picked.csv", "the picked CSV"),
    ):
        r = run("ingest", "k2", "register", k2_dir, "--picked", picked, *argv)
        assert r.code == 2 and what in r.err and "inside a Phase 8/9 output tree" in r.err


def test_t120_the_help_names_the_outputs_and_exits(scene):
    r = run("ingest", "k2", "register", "--help")
    text = plain(r.out)
    assert r.code == 0 and ranking_violations([text]) == []
    for name in (
        "k2_<id>/",
        "OUT_ROOT/k2reg_<id>/k2_TLS_GLOBAL.ply",
        "metric_registration.json",
        "artifacts.tags.picked",
    ):
        assert name in text, name
