"""``minegs site register-check SITE.yaml --sensor ID [--out-root DIR]`` and its library
(docs/PHASE10_CONTRACT.md §6.10, §7.1, §8.4, AD-8, AD-9, AD-16, AD-17, P10-18, P10-25; P10-T53–T56,
P10-T58–T62 and P10-T117–T124 for ``regchk_``; P10-T121 has no list of sensors here).

Every site is synthetic (``tests/phase10_m1b_scene.py`` :class:`RegisterScene`): a real ``site
datum-check`` output, a stand-in SfM model, a tag set in its frame and a real ``register_sfm``
output. Every CLI run asserts its exit code and that no traceback was printed (P10-T124).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import typer
from minegs.cli.main import app
from minegs.core.errors import ContractError, ProtocolViolation
from minegs.core.frames import Sim3
from minegs.core.publish import publish_set as real_publish_set
from minegs.eval.register.initial_alignment import align_correspondences
from minegs.eval.register.models import RegistrationRecord, decide_claim
from minegs.eval.register.sim3 import umeyama
from minegs.site import fit, records, regcheck
from minegs.site.csvio import points_csv_bytes, read_points_csv
from minegs.site.guard import minegs_strings
from minegs.site.load import load_site
from minegs.site.records import (
    DatumRecord,
    TagRegistrationCheckRecord,
    TagSetRecord,
    load_register_check,
    record_bytes,
)
from minegs.site.regcheck import check_sensor, register_check, verify_site
from minegs.viz.wording import ranking_violations
from pydantic import ValidationError

import phase10_m1b_scene as ms
import phase10_scene as ps
import test_phase10_exit_codes as codes
from test_phase10_records import MATURITY_KEY, _bare_floats, _keys, _nulls_without_reason

REPO = Path(__file__).resolve().parents[1]
CONTROL_CSV, CHECK_CSV = DatumRecord.CONTROL_CSV, DatumRecord.CHECK_CSV
CONTROL = [f"{t}.ctr" for t in ps.CONTROL]
CHECK = [f"{t}.ctr" for t in ps.CHECK]
_SGR = re.compile(r"\x1b\[[0-9;]*m")


def run(s: ms.RegisterScene, out: Path | None = None, *, sensor: str = "theta", code: int = 0):
    """Run ``site register-check``; its console text on one line."""
    argv = ["site", "register-check", s.write(), "--sensor", sensor]
    r = codes.invoke(*argv, *([] if out is None else ["--out-root", out]))
    codes.assert_no_bug(r, {0, 2, 3}, "register-check")
    text = " ".join((r.out + r.err).split())
    assert r.code == code, text
    return text


def refused(s: ms.RegisterScene, *fragments: str, code: int = 2, sensor: str = "theta") -> str:
    out = s.root / "refused"
    text = run(s, out, sensor=sensor, code=code)
    for f in fragments:
        assert f in text, (f, text)
    assert not out.exists(), "a refusal writes nothing"
    return text


def reasons(text: str) -> set[str]:
    """The reason codes of a refusal (the numbers printed before it hold layout codes too)."""
    known = (
        "registration_model_mismatch|reference_mismatch|basis_mismatch|target_ranges_mismatch|"
        "icp_used|ransac_fallback|rederive_mismatch|too_few_control_tags|near_collinear|"
        "chainage_coverage_below_min|near_coplanar|mirror|registration_inconsistent"
    )
    return set(re.findall(rf"\b({known}): ", text.split("register-check refused", 1)[1]))


def passed(s: ms.RegisterScene, out: Path) -> TagRegistrationCheckRecord:
    """The record a passing run writes under *out* (a new folder)."""
    run(s, out)
    (d,) = out.glob("regchk_*")
    return load_register_check(d).record


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    return ms.e57_survey(tmp_path_factory.mktemp("regcheck_ds")).ds


@pytest.fixture(scope="module")
def e57(dataset, tmp_path_factory):
    """A sound site of basis e57, read only."""
    return ms.register_scene(tmp_path_factory.mktemp("e57"), dataset)


@pytest.fixture(scope="module")
def survey(dataset, tmp_path_factory):
    """A sound site of basis survey, read only."""
    return ms.register_scene(tmp_path_factory.mktemp("survey"), dataset, basis="survey")


@pytest.fixture
def scene(e57, tmp_path):
    """A private copy of the e57 site."""
    return e57.copy(tmp_path / "s")


# ---------------------------------------------------------------- a sound registration


@pytest.mark.parametrize("basis", ["e57", "survey"])
def test_a_sound_registration_passes_and_is_recorded(request, tmp_path, basis):
    """§6.10: the fit made again agrees bit for bit with ``registration.json``; the record holds the
    support, each tag's residual with its place on the centerline, the leave-one-out residuals and
    the check errors, all compared here with values computed from the two CSVs and the recorded
    matrix, and it is bound to five files, not to site.yaml."""
    s = request.getfixturevalue(basis)
    rec = passed(s, tmp_path / "out")
    reg = s.registration
    datum = s.datum
    truth = s.truth
    sfm = read_points_csv(s.dir("tags") / regcheck.SFM_CSV, frame="SFM_INTERNAL", kind="ctr")
    M = np.array(reg["T_tls_from_sfm"])
    moved = {k: M[:3, :3] @ np.array(p) + M[:3, 3] for k, p in sfm.items()}

    assert rec.rederive.max_point_diff_m == 0.0 and rec.scale == reg["scale"]
    assert abs(rec.scale * ms.SFM_FROM_TLS.s - 1) < 1e-4, "premise: the true scale is found"
    assert rec.support.declared == rec.support.used == CONTROL
    assert rec.support.excluded_by_ransac == []
    assert rec.rederive.inlier_mask == dict.fromkeys(CONTROL, True)
    assert [t.id for t in rec.residuals.control] == CONTROL
    assert [t.id for t in rec.residuals.check] == CHECK
    for t in [*rec.residuals.control, *rec.residuals.check]:
        np.testing.assert_allclose(t.xyz, moved[t.id], rtol=0, atol=1e-9)
        x, y = truth[t.id][:2]
        assert abs(t.chainage_m - x) < 1e-6
        assert t.wall_side == ("left" if y >= 0 else "right"), "left of the drift's +x axis is +y"
    for t in rec.residuals.control:
        assert t.residual_m == pytest.approx(np.linalg.norm(moved[t.id] - truth[t.id]), abs=1e-9)
        rest = [k for k in CONTROL if k != t.id]
        T = umeyama(np.array([sfm[k] for k in rest]), np.array([truth[k] for k in rest]))
        loo = np.linalg.norm(T.apply(np.array(sfm[t.id])) - truth[t.id])
        assert rec.residuals.control_loo_m[t.id] == pytest.approx(loo, abs=1e-9)
    for t in rec.residuals.check:
        np.testing.assert_allclose(t.error_xyz_m, moved[t.id] - truth[t.id], rtol=0, atol=1e-9)
        assert t.error_m == pytest.approx(np.linalg.norm(t.error_xyz_m)) and 0 < t.error_m < 0.01
    pts = np.array([truth[k] for k in CONTROL])
    lay = fit.layout(pts, pts[:, 0], 70.0)
    assert rec.support.layout.sigma_m == pytest.approx(lay.sigma_m)
    assert rec.support.layout.coverage == pytest.approx(lay.coverage, abs=1e-6)
    r = rec.reflection_test
    assert r.rms_proper == pytest.approx(
        np.sqrt(np.mean([t.residual_m**2 for t in rec.residuals.control])), rel=1e-6
    ), "the reflection test is made at the fitted scale, in metres"
    assert r.rms_reflect > 100 * r.rms_proper

    assert rec.bindings.model_dump(mode="json") == {
        "datum_record_sha256": ps.bsha((s.dir("datum") / "datum.json").read_bytes()),
        "split_sha256": datum.split_sha256,
        "tags_json_sha256": ps.bsha((s.dir("tags") / "tags.json").read_bytes()),
        "sfm_csv_sha256": ps.bsha((s.dir("tags") / regcheck.SFM_CSV).read_bytes()),
        "control_csv_sha256": ps.bsha((s.dir("datum") / CONTROL_CSV).read_bytes()),
    }
    got = {i.role: (i.path_as_given, i.sha256) for i in rec.inputs}
    b = rec.bindings
    assert got == {
        "datum": (s.dirs["datum"], b.datum_record_sha256),
        "tags": (s.dirs["tags"], b.tags_json_sha256),
        "registration": (s.dirs["registration"], rec.registration.record_sha256),
        "sfm_targets": (f"{s.dirs['tags']}/{regcheck.SFM_CSV}", b.sfm_csv_sha256),
        "control_targets": (f"{s.dirs['datum']}/{CONTROL_CSV}", b.control_csv_sha256),
    }
    assert rec.registration.record_sha256 == s.artifacts["registration"]["record_sha256"]
    support = rec.registration.initial_support
    assert support.sha256 == rec.bindings.control_csv_sha256 and support.n_points == 5
    if basis == "e57":
        assert rec.registration.basis == "sim3_to_tls"
        spans = [f"{lo!r}:{hi!r}" for lo, hi in support.ranges_m]
        assert ",".join(spans) == datum.target_ranges_m
    else:
        assert rec.registration.basis == "known_target"
        assert support.ranges_m is None
        assert support.null_reasons == {"ranges_m": "basis_known_target"}


def test_the_library_gives_the_block_m3_and_m4_embed(e57, tmp_path):
    """AD-9: ``verify_site`` once and ``check_sensor`` per sensor, without a site.yaml command or a
    file written; the block is the record's, field for field, and names its own sensor."""
    s = e57.copy(tmp_path / "s")
    s.site["sensors"][2]["artifacts"] = dict(s.artifacts)
    rec = passed(s, tmp_path / "out")
    inputs = verify_site(load_site(s.write()), ["theta", "iphone"])
    lines: list[str] = []
    theta, iphone = (check_sensor(inputs, x, lines.append) for x in ("theta", "iphone"))
    assert theta.block.model_dump() == {
        k: v for k, v in rec.model_dump().items() if k in records.RegisterCheck.model_fields
    }
    assert iphone.block.sensor_id == "iphone" and iphone.block.support == theta.block.support
    assert theta.T.to_list() == s.registration["T_tls_from_sfm"]
    assert [i.model_dump() for i in theta.inputs] == [i.model_dump() for i in rec.inputs]
    assert any("check T1.ctr: error" in line for line in lines)


# ---------------------------------------------------------------- P10-T53: leaks, exit 3


def test_t53_a_registration_fitted_to_another_control_csv_is_exit_3(scene):
    """The registration was made with a check tag among its targets: its support is not the datum's
    control CSV, exit 3 (also when the CSV holds the control tags only, with other bytes)."""
    rows = {k: scene.truth[k] for k in [*CONTROL, "T1.ctr"]}
    leaky = scene.root / "leaky.csv"
    leaky.write_bytes(points_csv_bytes(rows, "TLS_GLOBAL", "ctr"))
    scene.register("leaky", targets_tls=leaky)
    scene.pin()
    refused(scene, "support_not_datum_control", "protocol violation", "P10-T53", code=3)
    leaky.write_bytes((scene.dir("datum") / CONTROL_CSV).read_bytes().replace(b"\n", b"\r\n"))
    scene.register("crlf", targets_tls=leaky)
    scene.pin()
    refused(scene, "support_not_datum_control", code=3)
    scene.edit_registration(lambda d: d["initial_support"].update(sha256=None))
    refused(scene, "support_not_datum_control", "sha256 None", code=3)


def saved_as(rows: dict, form: str) -> bytes:
    """The points of a control CSV as a program saves them: minegs itself, one that quotes the id of
    ``T1`` or every cell, one that moves the ``id`` column to the end."""
    data = points_csv_bytes(rows, "TLS_GLOBAL", "ctr")
    table = [ln.split(",") for ln in data.decode("ascii").splitlines()]
    if form == "id_quoted":
        table = [['"T1.ctr"' if cell == "T1.ctr" else cell for cell in row] for row in table]
    elif form == "all_quoted":
        table = [[f'"{cell}"' for cell in row] for row in table]
    elif form == "id_last":
        table = [[*row[1:], row[0]] for row in table]
    return ("\n".join(",".join(row) for row in table) + "\n").encode("ascii")


@pytest.mark.parametrize("form", ["minegs", "id_quoted", "all_quoted", "id_last"])
@pytest.mark.parametrize("how", ["in_place", "bound_again"])
def test_t53_a_check_tag_in_the_control_csv_is_exit_3(scene, how, form):
    """The control CSV of the datum was edited to hold a check tag: exit 3 naming it, also when the
    edit already breaks the datum's digests (in place), and when ``datum.json``, the pin and the
    registration were all made again on it. ``eval register`` finds the tag by column name and
    through quotes, so it is seen in every form that command reads."""
    path = scene.dir("datum") / CONTROL_CSV
    leaky = saved_as({k: scene.truth[k] for k in [*CONTROL, "T1.ctr"]}, form)
    if how == "in_place":
        path.write_bytes(leaky)
    else:
        scene.edit_datum_csv(CONTROL_CSV, lambda _: leaky)
        scene.register("leaky")
        scene.pin()
        n = scene.registration["initial_support"]["n_points"]
        assert n == len(CONTROL) + 1, "premise: `eval register` fitted the check tag"
    text = refused(scene, "check_tag_in_support", "protocol violation", code=3)
    assert f"{path} holds T1, check tag(s)" in text


def test_t53_the_leak_check_reads_whole_tag_ids(tmp_path):
    """T1 is not T10, T11 or the T of TLS_GLOBAL: a sound control CSV beside a check tag T1 is not a
    leak, and one row more is."""
    split = SimpleNamespace(check=["T1", "T2"])
    loaded = SimpleNamespace(site=SimpleNamespace(split=split))
    rows = {f"T{n}.ctr": (float(n), 0.0, 1.0) for n in (0, 10, 11, 21)}
    csv = tmp_path / CONTROL_CSV
    csv.write_bytes(points_csv_bytes(rows, "TLS_GLOBAL", "ctr"))
    regcheck._refuse_leak(loaded, tmp_path)
    csv.write_bytes(points_csv_bytes({**rows, "T1.ctr": (1.0, 0.0, 1.0)}, "TLS_GLOBAL", "ctr"))
    with pytest.raises(ProtocolViolation, match=r"holds T1, check tag\(s\)"):
        regcheck._refuse_leak(loaded, tmp_path)


def test_a_split_that_is_not_the_datums_is_exit_3(scene):
    """§7.2: the split of site.yaml changed after the datum. A control tag that became a check tag
    is in the control CSV; a new photo tag changes the digest only."""
    split = scene.site["split"]
    split["control"][0], split["check"][0] = split["check"][0], split["control"][0]
    refused(scene, "check_tag_in_support", "holds T0, check tag(s)", "the split changed", code=3)
    split["control"][0], split["check"][0] = split["check"][0], split["control"][0]
    scene.site["tags"]["ids"].append("T20")
    split["photo"] = ["T20"]
    refused(scene, "the split differs from the pinned DatumRecord", code=3)


@pytest.mark.parametrize("name", [CONTROL_CSV, CHECK_CSV])
def test_a_datum_csv_without_one_of_the_split_tags_is_refused(scene, name):
    """A row gone from a datum CSV that was bound again would be a tag nobody misses: exit 2 naming
    the rows."""
    lost = "T2.ctr" if name == CONTROL_CSV else "T3.ctr"

    def drop(data: bytes) -> bytes:
        lines = data.splitlines(keepends=True)
        kept = [ln for ln in lines if not ln.startswith(lost.encode("ascii"))]
        assert len(kept) == len(lines) - 1
        return b"".join(kept)

    scene.edit_datum_csv(name, drop)
    role = "control" if name == CONTROL_CSV else "check"
    text = refused(scene, name, f"not the {role} tags of the split")
    assert lost not in text.split("its rows are", 1)[1].split("not the", 1)[0]


@pytest.mark.parametrize("name", [CONTROL_CSV, CHECK_CSV, regcheck.SFM_CSV])
def test_t124_a_coordinate_too_large_to_compute_with_is_refused(scene, name):
    """P10-T124: a finite coordinate whose square is not (1e160) has no fit, distance or chainage:
    exit 2 naming the CSV, never an IndexError or an SVD that does not end."""
    if name == regcheck.SFM_CSV:
        ctr = {k: ms.SFM_FROM_TLS.apply(p) for k, p in scene.truth.items()}
        scene.publish_tags({**ctr, "T500.ctr": np.full(3, 1e160)})
    else:
        rows = {k: scene.truth[k] for k in (CONTROL if name == CONTROL_CSV else CHECK)}
        rows[next(iter(rows))] = np.full(3, 1e160)
        scene.edit_datum_csv(name, lambda _: points_csv_bytes(rows, "TLS_GLOBAL", "ctr"))
    with np.errstate(all="ignore"):
        scene.register("again")  # takes it: RANSAC drops a control tag, the others are not fitted
    scene.pin()
    refused(scene, f"{name}: its coordinates are too large to compute with")


# ---------------------------------------------------------------- P10-T54: the fit made again


def test_t54_another_triangulation_after_the_registration_is_refused(scene):
    """The tag set was made again after ``eval register``: the recorded transform is not the fit of
    the pinned CSVs."""
    rng = np.random.default_rng(8)
    ctr = {k: ms.SFM_FROM_TLS.apply(p + rng.normal(0, 0.001, 3)) for k, p in scene.truth.items()}
    scene.publish_tags(ctr)
    scene.pin()
    assert reasons(refused(scene)) == {"rederive_mismatch"}


@pytest.mark.parametrize(
    ("move", "ok"), [(1e-3, False), (2e-9, False), (5e-10, True)], ids=["1mm", "over", "under"]
)
def test_t54_the_recorded_transform_is_compared_never_trusted(scene, move, ok):
    """TH17: ``T_tls_from_sfm`` of ``registration.json`` moved and pinned again is refused above
    1e-9 m on a tag point; the difference below it is recorded."""
    scene.edit_registration(
        lambda d: d["T_tls_from_sfm"][1].__setitem__(3, d["T_tls_from_sfm"][1][3] + move)
    )
    if ok:
        assert passed(scene, scene.root / "o").rederive.max_point_diff_m == pytest.approx(
            move, rel=1e-3
        )
    else:
        assert reasons(refused(scene, "limit 1e-09 m, TH17")) == {"rederive_mismatch"}


def test_t54_every_tag_point_is_compared_not_only_the_split(dataset, tmp_path):
    """A tag of the SfM set that is in no split list, far from the control tags, shows a rotation
    the split tags hardly feel."""
    extra = {**ps.DATUM_TAGS, "T30": ((35.0, 900.0, 2.0), "left")}
    s = ms.register_scene(tmp_path / "s", dataset, tags=extra)
    sfm = {k: ms.SFM_FROM_TLS.apply(p) for k, p in s.truth.items()}
    sfm["T30.ctr"] = ms.SFM_FROM_TLS.apply(np.array([35.0, 900.0, 2.0]))
    s.publish_tags(sfm)
    s.register("again")
    s.pin()
    run(s)
    tilt = Sim3(1.0, ps.rot_axis((0, 0, 1), np.degrees(1e-11)), np.zeros(3)).matrix()

    def rotate(d) -> None:
        d["T_tls_from_sfm"] = (tilt @ np.array(d["T_tls_from_sfm"])).tolist()

    s.edit_registration(rotate)
    M = np.array(s.registration["T_tls_from_sfm"])
    T = umeyama(np.array([sfm[k] for k in CONTROL]), np.array([s.truth[k] for k in CONTROL]))
    move = {k: np.linalg.norm(M[:3, :3] @ p + M[:3, 3] - T.apply(p)) for k, p in sfm.items()}
    assert max(v for k, v in move.items() if k != "T30.ctr") < 1e-9 < move["T30.ctr"], "premise"
    assert reasons(refused(s)) == {"rederive_mismatch"}


@pytest.mark.parametrize("form", ["3x4", "ragged", "last_row", "nan"])
def test_t54_a_damaged_matrix_is_refused_by_name(scene, form):
    """``RegistrationRecord`` 1.0 takes any list of lists: a 3 x 4 or ragged matrix, another last
    row (which ``Sim3.from_matrix`` never reads) and a NaN are exit 2, not a traceback."""

    def edit(d) -> None:
        T = d["T_tls_from_sfm"]
        if form == "3x4":
            del T[3]
        elif form == "ragged":
            T[2].append(0.0)
        elif form == "last_row":
            T[3] = [9.0, 9.0, 9.0, 9.0]
        else:
            T[0][0] = float("nan")

    scene.edit_registration(edit)
    text = refused(scene, "not a finite 4 x 4 matrix with last row 0 0 0 1")
    assert reasons(text) == {"rederive_mismatch"}


def test_t54_the_recorded_scale_is_the_scale_of_the_fit(scene):
    """``dataset from-sfm`` reads ``scale``, not the matrix: one edited and pinned again is refused
    with the tolerance of the matrix, at the tag points."""
    scale = scene.registration["scale"]
    far = max(np.linalg.norm(ms.SFM_FROM_TLS.apply(p)) for p in scene.truth.values())
    for value, ok in ((2 * scale, False), (scale + 2e-9 / far, False), (scale + 5e-10 / far, True)):
        scene.edit_registration(lambda d, v=value: d.update(scale=v))
        if ok:
            run(scene)
        else:
            text = refused(scene, "is not the scale of the fit")
            assert reasons(text) == {"rederive_mismatch"}


# ---------------------------------------------------------------- P10-T55, T56, T61: support


def drift_layout(form: str) -> dict[str, tuple[tuple[float, float, float], str]]:
    """The M0 layouts A (walls alternate) and I (one tag on the other wall) of ``probe_layout``:
    controls T0–T6 between 4 and 66 m, and check tags T10–T13."""
    tags = {}
    for i, x in enumerate(np.linspace(4.0, 66.0, 7)):
        near = i % 2 == 0 if form == "A" else i != 3
        tags[f"T{i}"] = ((float(x), -2.5 if near else 2.5, (0.9, 2.0, 3.1)[i % 3]), "left")
    for j, x in enumerate((12.0, 28.0, 44.0, 58.0)):
        tags[f"T{10 + j}"] = ((x, 2.5 if j % 2 else -2.5, 1.5 + 0.3 * j), "left")
    return tags


SEVEN = {"control": [f"T{i}" for i in range(7)], "check": [f"T{10 + j}" for j in range(4)]}


#: Nine control tags on alternating walls, and the check tags of :func:`drift_layout`.
NINE = {"control": [f"T{i}" for i in range(9)], "check": SEVEN["check"]}
NINE_TAGS = {
    **{
        f"T{i}": ((float(x), 2.5 if i % 2 else -2.5, (0.9, 2.0, 3.1)[i % 3]), "left")
        for i, x in enumerate(np.linspace(4.0, 66.0, 9))
    },
    **{t: place for t, place in drift_layout("A").items() if t in SEVEN["check"]},
}


def moved_tag(s: ms.RegisterScene, tag: str, by: tuple[float, float, float]) -> None:
    """Move one tag of the SfM side by *by* (TLS metres) and register again."""
    S = ms.SFM_FROM_TLS
    ctr = {k: S.apply(p) for k, p in s.truth.items()}
    ctr[f"{tag}.ctr"] = S.apply(s.truth[f"{tag}.ctr"] + np.array(by))
    s.publish_tags(ctr)
    s.register("moved")
    s.pin()


def test_t55_a_tag_ransac_dropped_is_listed_and_the_rest_accepted(dataset, tmp_path):
    """The points of the M0 probe ``probe_rederive`` (seed 3): one of 7 control tags 0.2 m off in
    the SfM model. The registration is accepted, ``T4.ctr`` is excluded with 0.198 m, and it is in
    neither the control nor the check statistics (P10-18 (b))."""
    rng = np.random.default_rng(3)
    centre = {
        i: np.array([10.0 * k, 2.5 if k % 2 else -2.5, 1.0 + k % 3]) + rng.normal(0, 0.003, 3)
        for k, i in enumerate(f"T{n}" for n in range(1, 8))
    }
    sfm = {f"{i}.ctr": (p - 3.0) * 0.41 + rng.normal(0, 0.002, 3) for i, p in centre.items()}
    sfm["T4.ctr"] += np.array([0.0, 0.2, 0.0]) * 0.41
    centre |= {f"T{11 + j}": np.array([8.0 + 14 * j, -2.5, 1.5 + 0.4 * j]) for j in range(4)}
    sfm |= {f"{i}.ctr": (p - 3.0) * 0.41 for i, p in centre.items() if f"{i}.ctr" not in sfm}
    s = ms.register_scene(
        tmp_path / "s",
        dataset,
        tags={i: (tuple(p), "left") for i, p in centre.items()},
        control=[f"T{n}" for n in range(1, 8)],
        check=[f"T{n}" for n in range(11, 15)],
        e57_noise=0.0,
        sfm_ctr=sfm,
        sfm_from_tls=Sim3(0.41, np.eye(3), np.full(3, -3.0 * 0.41)),
    )
    rec = passed(s, tmp_path / "out")
    (out,) = rec.support.excluded_by_ransac
    assert out.id == "T4.ctr" and round(1000 * out.residual_m, 2) == 197.58
    assert f"T4.ctr: dropped by RANSAC, residual {out.residual_m:.6g} m" in run(s)
    assert abs(out.chainage_m - 30.0) < 0.02 and out.wall_side == "left"
    rest = [f"T{n}.ctr" for n in (1, 2, 3, 5, 6, 7)]
    assert rec.support.used == rest and rec.support.declared == sorted([*rest, "T4.ctr"])
    assert rec.rederive.inlier_mask == {**dict.fromkeys(rest, True), "T4.ctr": False}
    assert [t.id for t in rec.residuals.control] == rest == list(rec.residuals.control_loo_m)
    assert [t.id for t in rec.residuals.check] == [f"T{n}.ctr" for n in range(11, 15)]
    assert max(t.residual_m for t in rec.residuals.control) < 0.01
    rms = np.sqrt(np.mean([t.residual_m**2 for t in rec.residuals.control]))
    assert rec.reflection_test.rms_proper == pytest.approx(rms), "of the tags the fit used"
    assert rec.registration.initial_support.n_points == 7, "register counts the dropped tag"


def test_t55_a_drop_that_leaves_a_weak_support_is_refused(scene, dataset, tmp_path):
    """One of 5 control tags dropped leaves 4; on layout I the only tag of the other wall dropped
    leaves one plane: exit 2, with every number printed first (§6.10)."""
    moved_tag(scene, "T4", (0.0, 0.2, 0.0))
    text = refused(scene, "T4.ctr: dropped by RANSAC", "4 control tags, at least 5")
    assert reasons(text) == {"too_few_control_tags"}
    assert all(f"check {k}: error" in text for k in CHECK), "every number is printed first"

    s = ms.register_scene(
        tmp_path / "i", dataset, tags=drift_layout("I"), noise_m=0.0, e57_noise=0.0, **SEVEN
    )
    run(s)
    moved_tag(s, "T3", (0.0, 0.3, 0.0))
    text = refused(s, "T3.ctr: dropped by RANSAC", "sigma3", "of 7 control tags used")
    assert reasons(text) == {"near_coplanar"}


@pytest.mark.parametrize(
    ("form", "kept", "why"),
    [("A", 5, {"near_coplanar", "chainage_coverage_below_min"}), ("I", 6, {"near_coplanar"})],
)
def test_t56_the_layout_of_the_support_alone_refuses_a_mirrored_model(
    dataset, tmp_path, monkeypatch, form, kept, why
):
    """P10-T56: a mirrored reconstruction with the reflection test switched off. RANSAC keeps the
    tags of one plane, so the layout rule on the tags it kept refuses the model; the split's own
    layout passed the datum check."""
    s = ms.register_scene(tmp_path / "s", dataset, tags=drift_layout(form), mirrored=True, **SEVEN)
    monkeypatch.setattr(fit, "reflection_test", lambda *_: fit.ReflectionResult(0.0, 1.0, "proper"))
    assert reasons(refused(s, f"{kept} of 7 control tags used")) == why


def test_the_reflection_test_refuses_a_mirrored_support(dataset, tmp_path, monkeypatch):
    """AD-16 (2): with the layout rule switched off, the reflection test names the mirror image. On
    one plane both fits differ by the noise only, so with the layout rule on ``mirror`` is not
    given as a reason."""
    s = ms.register_scene(
        tmp_path / "s", dataset, tags=drift_layout("I"), mirrored=True, seed=7, **SEVEN
    )
    text = refused(s, "reflection test at the fitted scale")
    assert reasons(text) == {"near_coplanar"}
    real = fit.reflection_test
    seen = []
    monkeypatch.setattr(fit, "reflection_test", lambda a, b: seen.append(real(a, b)) or seen[-1])
    real_layout = fit.layout

    def lenient(*a):
        lay = real_layout(*a)
        return type(lay)(lay.n_control, lay.sigma_m, lay.s2_s1, lay.s3_s1, lay.coverage, [], [])

    monkeypatch.setattr(fit, "layout", lenient)
    text = refused(s, "the SfM model is a mirror image (AD-16)")
    assert reasons(text) == {"mirror"}
    assert seen[-1].rms_reflect < 0.5 * seen[-1].rms_proper, "premise: not rounding noise"


def test_the_fit_repeats_the_ransac_draws_of_eval_register(dataset, tmp_path):
    """AD-9: the seed and the number of draws are ``eval register``'s. With 50 mm of noise on 9
    control tags the tags RANSAC keeps depend on both, and the fit made again is still the same."""
    p = {f"{t}.ctr": np.array(c) for t, (c, _) in NINE_TAGS.items()}
    rng = np.random.default_rng(32)
    sfm = {
        k: ms.SFM_FROM_TLS.apply(v + (rng.normal(0.0, 0.05, 3) if k[:-4] in NINE["control"] else 0))
        for k, v in p.items()
    }
    names = [f"{t}.ctr" for t in NINE["control"]]
    src, dst = (np.array([side[k] for k in names]) for side in (sfm, p))
    kept = {
        tuple(align_correspondences(src, dst, seed=seed, ransac_iters=n)[1])
        for seed, n in ((0, 200), (3, 200), (0, 3))
    }
    assert len(kept) == 3, "premise: other draws keep other tags"
    s = ms.register_scene(
        tmp_path / "s", dataset, tags=NINE_TAGS, e57_noise=0.0, sfm_ctr=sfm, **NINE
    )
    rec = passed(s, tmp_path / "out")
    assert rec.rederive.max_point_diff_m == 0.0 and len(rec.support.used) == 8


def test_t61_the_layout_is_of_the_tags_the_sensor_saw(dataset, tmp_path):
    """P10-T61: 9 control tags on two walls, a sensor that saw the 5 of one wall: the split passes,
    this sensor is ``near_coplanar``; the tags it did not see are named (they are accepted as such:
    the no-intersection rule of §6.9 is the datum's)."""
    one_wall = [f"T{i}" for i in range(0, 9, 2)]
    s = ms.register_scene(
        tmp_path / "s", dataset, tags=NINE_TAGS, seen=[*one_wall, *NINE["check"]], **NINE
    )
    text = refused(s, "5 of 9; not there: T1.ctr, T3.ctr, T5.ctr, T7.ctr", "5 of 5 control tags")
    assert reasons(text) == {"near_coplanar"}
    s.publish_tags(
        {k: ms.SFM_FROM_TLS.apply(p) for k, p in s.truth.items() if k not in ("T4.ctr", "T10.ctr")}
    )
    s.register("eight")
    s.pin()
    rec = passed(s, tmp_path / "out")
    undetected = set(rec.support.declared) - set(rec.support.used)
    assert undetected == {"T4.ctr"} and rec.support.excluded_by_ransac == []


def test_a_sensor_with_too_few_control_tags_or_no_check_tag(scene):
    """Two control tags give no fit (``match_by_id`` needs three): exit 2 naming them. A sensor
    that saw no check tag passes and the missing ones are named: how many a comparison needs is
    not decided here."""
    scene.publish_tags({k: ms.SFM_FROM_TLS.apply(scene.truth[k]) for k in ("T0.ctr", "T6.ctr")})
    scene.pin()
    text = refused(scene, "the sensor has 2 control tag(s) of the split (T0.ctr, T6.ctr)")
    assert reasons(text) == {"too_few_control_tags"}
    scene.publish_tags({k: ms.SFM_FROM_TLS.apply(scene.truth[k]) for k in CONTROL})
    scene.register("no_check")
    scene.pin()
    assert f"0 of 4; not there: {', '.join(CHECK)}" in run(scene)
    assert passed(scene, scene.root / "o").residuals.check == []


# ---------------------------------------------------------------- P10-T58–T60, T62: bindings


def test_t58_the_basis_and_the_ranges_are_the_datums(e57, survey, tmp_path):
    """AD-8: basis e57 needs sim3_to_tls with exactly the datum's ranges, basis survey known_target.
    Every registration here is a real one, sound in all else."""
    s = e57.copy(tmp_path / "e57")
    s.register("known", basis="known_target")
    s.pin()
    assert reasons(refused(s, "datum of basis e57 needs sim3_to_tls")) == {
        "basis_mismatch",
        "target_ranges_mismatch",
    }
    ranges = [tuple(map(float, r.split(":"))) for r in s.datum.target_ranges_m.split(",")]
    ranges[1] = (ranges[1][0], ranges[1][1] + 0.001)
    s.register("ranges", target_ranges_m=ranges)
    s.pin()
    assert reasons(refused(s)) == {"target_ranges_mismatch"}

    s = survey.copy(tmp_path / "survey")
    s.register("tls", basis="sim3_to_tls")
    s.pin()
    assert reasons(refused(s, "datum of basis survey needs known_target")) == {"basis_mismatch"}


def consistent(d: dict) -> None:
    """The claim fields a Phase 3 record of these values has, so that only the edit is wrong."""
    rec = RegistrationRecord.model_validate(d)
    allowed, refusals, support = decide_claim(
        basis=rec.basis,
        initial_support=rec.initial_support,
        icp_support=rec.icp_support,
        icp=rec.icp,
        gate=rec.quality_gate,
        ransac_fallback_used=rec.ransac_fallback_used,
    )
    d.update(claim_allowed=allowed, claim_refusals=refusals, support_ranges_m=support)


def test_t59_icp_and_the_ransac_fallback_are_refused(scene, tmp_path):
    """P10-25: a registration refined by ICP, and one whose robust fit fell back to every tag, each
    by its own reason; and a tag set on which the fit made again falls back."""
    s = scene.copy(tmp_path / "fallback")
    s.edit_registration(lambda d: (d.update(ransac_fallback_used=True), consistent(d)))
    assert reasons(refused(s, "the registration found no three")) == {"ransac_fallback"}

    s = scene.copy(tmp_path / "icp")
    ply = s.dir("reference") / ms.REG_PLY
    s.register("icp", icp_target_ply=ply, icp_ranges_m=[(0.0, 70.0)])
    s.pin()
    assert reasons(refused(s)) == {"icp_used", "rederive_mismatch"}
    s.register("reg_again")
    s.pin()
    s.edit_registration(lambda d: (d["icp"].update(used=True, converged=True), consistent(d)))
    assert reasons(refused(s)) == {"icp_used"}

    rng = np.random.default_rng(1)
    scene.publish_tags({k: rng.uniform(-20, 20, 3) for k in scene.truth})
    scene.pin()
    text = refused(scene, "the fit made again found no three", "fell back to every tag: True")
    assert reasons(text) == {"ransac_fallback", "rederive_mismatch"}


@pytest.mark.parametrize("basis", ["e57", "survey"])
def test_t59_a_recorded_icp_target_is_refused_whatever_icp_says(request, tmp_path, basis):
    """P10-25 (b): a registration whose record names an ICP target (``icp_support``) is refused also
    when ``icp.used`` is false. The rest of the record agrees with it, so ``check_registration``
    has nothing against it."""
    s = request.getfixturevalue(basis).copy(tmp_path / "s")
    target = {"kind": "tls_subset", "sha256": ps.sha("an ICP target"), "n_points": 100}

    def edit(d) -> None:
        d["icp_support"] = {**target, "ranges_m": [[0.0, 70.0]]}
        consistent(d)

    s.edit_registration(edit)
    reg = s.registration
    assert not reg["icp"]["used"] and [0.0, 70.0] in reg["support_ranges_m"], "premise"
    assert reasons(refused(s, "icp_support")) == {"icp_used"}


def test_t60_the_reference_and_the_model_are_bound_unconditionally(scene, tmp_path):
    """P10-T60: diagnostics against the full reference PLY instead of the registration one, a null
    ``reference_sha256`` and a registration of another SfM model are each exit 2."""
    ref = scene.datum.reference_cloud
    assert ref.full_sha256 != ref.reg_sha256, "premise: the two references are told apart"
    s = scene.copy(tmp_path / "full")
    s.register("full", reference_ply=s.dir("reference") / ms.FULL_PLY)
    s.pin()
    text = refused(s, f"reference_sha256 is {ref.full_sha256}", ref.reg_sha256)
    assert reasons(text) == {"reference_mismatch"}
    s.edit_registration(lambda d: d.update(reference_sha256=None))
    assert reasons(refused(s, "reference_sha256 is None")) == {"reference_mismatch"}

    other = ps.sha("another SfM model")
    scene.edit_registration(lambda d: d.update(sfm_model_sha256=other))
    assert reasons(refused(scene, other)) == {"registration_model_mismatch"}


def test_t62_the_claim_is_copied_and_never_required(e57, tmp_path):
    """AD-17: a registration without thresholds (claim_allowed false) passes, its claim fields equal
    to registration.json's; so do those of one whose gate passed. A verdict that does not follow
    from the record's own evidence is refused (``check_registration``)."""
    s = e57.copy(tmp_path / "s")
    rec = passed(s, tmp_path / "a").registration
    reg = s.registration
    assert (rec.claim_allowed, rec.claim_refusals) == (reg["claim_allowed"], reg["claim_refusals"])
    assert not rec.claim_allowed and "no registration quality thresholds" in rec.claim_refusals[0]
    s.edit_registration(lambda d: d.update(claim_allowed=True, claim_refusals=[]))
    assert reasons(refused(s, "The verdict was not derived")) == {"registration_inconsistent"}
    s.register(
        "gated",
        thresholds={"max_rmse_m": 1.0, "min_inlier_ratio": 0.01, "min_correspondences": 1},
    )
    s.pin()
    rec = passed(s, tmp_path / "b").registration
    assert (rec.claim_allowed, rec.claim_refusals) == (True, [])
    assert s.registration["claim_allowed"] is True


# ---------------------------------------------------------------- what is checked, and what not


def test_the_sensor_and_its_pins(scene):
    """The reference and a K2 are bound elsewhere (AD-11); every missing pin is named; only this
    sensor's pins are verified, and an excluded sensor is checked like any other."""
    refused(scene, "is the matterport_e57 reference: it has no registration", sensor="matterport")
    refused(scene, "no sensor 'theta2' in site.yaml", sensor="theta2")
    refused(
        scene,
        "sensors[2].artifacts.tags, sensors[2].artifacts.registration (docs",
        sensor="iphone",
    )
    k2 = {"sensor_id": "k2", "kind": "xgrids_k2", "geometry": "sensor_point_cloud"}
    k2 |= {"view_model": "none", "artifacts": {}}
    scene.site["sensors"].append({**scene.site["sensors"][1], **k2})
    refused(scene, "`ingest k2 register` (stage M2) binds it", sensor="k2")

    iphone = scene.site["sensors"][2]
    iphone["artifacts"] = {"tags": {"path": "gone", "record_sha256": "0" * 64}}
    scene.site["sensors"][1]["exclude"] = {"reason": "합성 사유"}
    assert "합성 사유" not in run(scene)
    record = scene.site["datum"].pop("record")
    refused(scene, "they are not: datum.record (docs")
    scene.site["datum"]["record"] = record
    scene.artifacts["registration"]["record_sha256"] = "0" * 64
    refused(scene, "sensors[1].artifacts.registration: sha256 mismatch")


def test_the_tag_set_is_the_sensors_own_and_its_csvs_its_values(scene, tmp_path):
    """A TLS_GLOBAL tag set, one without an accepted tag, and one whose CSV was edited and bound
    again (§6.5: the CSV and the record agree bit for bit) are exit 2."""
    s = scene.copy(tmp_path / "e57")
    s.artifacts["tags"] = dict(s.site["datum"]["e57_tags"])
    refused(s, "is in frame TLS_GLOBAL (pose source e57_dataset)")
    s = scene.copy(tmp_path / "none")
    tags = [ps.rejected_tag("T0")]
    pub = ps.publish_record(s.root / "out", TagSetRecord, ps.tagset_body([], tags), [])
    s.dirs["tags"] = pub.directory.relative_to(s.root).as_posix()
    s.pin()
    refused(s, "with 0 accepted tag(s)")

    csv = scene.dir("tags") / regcheck.SFM_CSV
    rows = read_points_csv(csv, frame="SFM_INTERNAL", kind="ctr")
    x, y, z = rows["T2.ctr"]
    csv.write_bytes(points_csv_bytes({**rows, "T2.ctr": (x + 1e-6, y, z)}, "SFM_INTERNAL", "ctr"))

    def rebind(record) -> None:
        for block, key in (("outputs", "file"), ("members", "name")):
            next(m for m in record[block] if m[key] == csv.name)["sha256"] = ps.bsha(
                csv.read_bytes()
            )

    ms.edit_json(scene.dir("tags") / "tags.json", rebind)
    scene.pin()
    refused(scene, "does not hold the values of tags.json")


def test_a_registration_word_no_record_holds_is_exit_2(scene):
    """A value Phase 3's reader takes and a Phase 10 record does not (a count that is null) is a
    refusal, not a traceback."""
    scene.edit_registration(lambda d: d["initial_support"].update(n_points=None))
    refused(scene, "registration.json: ", "n_points")


# ---------------------------------------------------------------- P10-T117 … T120, T122 … T124


def test_regchk_outputs_write_once_and_pass_ranking(scene, tmp_path):
    """P10-T117: a rerun, an empty ``regchk_<id>/`` and a rerun after an input was damaged are exit
    2 "already computed" before anything is parsed, bytes and mtime unchanged; without --out-root
    nothing is written. P10-T120: console and record strings pass AD-25."""
    scene.write()
    before = sorted(scene.root.rglob("*"))
    text = run(scene)
    assert "nothing was written" in text and sorted(scene.root.rglob("*")) == before
    out = tmp_path / "out"
    first = run(scene, out)
    (d,) = out.glob("regchk_*")
    assert f"wrote {out}/{d.name}" in first
    kept = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in d.iterdir()}
    assert list(kept) == ["register_check.json"]
    assert "already computed at" in run(scene, out, code=2)
    empty = tmp_path / "empty"
    (empty / d.name).mkdir(parents=True)
    assert "already computed at" in run(scene, empty, code=2)
    assert list((empty / d.name).iterdir()) == []
    (scene.dir("datum") / CONTROL_CSV).write_bytes(b"T1.ctr")
    (scene.dir("tags") / "tags.json").write_bytes(b"not JSON")
    assert "already computed at" in run(scene, out, code=2)
    assert kept == {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in d.iterdir()}
    assert ranking_violations([first, text]) == []
    data = json.loads((d / "register_check.json").read_text(encoding="utf-8"))
    cls = TagRegistrationCheckRecord
    assert ranking_violations(minegs_strings(data, cls.VERBATIM_KEYS)) == []


def test_the_output_id_is_of_the_pins_the_sensor_and_the_split(e57, tmp_path):
    """AD-14: another sensor or another pinned record gives another id; another description of the
    site does not (§6.1: no site.yaml sha256)."""

    def regchk_id(edit=lambda s: None, sensor: str = "theta") -> str:
        s = e57.copy(tmp_path / str(len(list(tmp_path.iterdir()))))
        s.site["sensors"][2]["artifacts"] = dict(s.artifacts)
        edit(s)
        return register_check(s.write(), sensor).regchk_id

    first = regchk_id()
    assert regchk_id(lambda s: s.site.update(description="다른 설명")) == first
    assert regchk_id(sensor="iphone") != first
    # a JSON file written again with the same content is another file
    assert regchk_id(lambda s: s.edit_registration(lambda d: None)) != first


def test_a_ranking_word_in_a_console_template_is_a_bug(e57, monkeypatch):
    """P10-T120: a fixed console template holding 'best' raises AssertionError (a bug)."""
    site = e57.root / "site.yaml"
    monkeypatch.setitem(regcheck.TEMPLATES, "head", "the best {sensor} of {site}")
    with pytest.raises(AssertionError, match="best"):
        register_check(site, "theta")


def test_an_ordering_word_of_the_registration_is_kept_verbatim(scene):
    """AD-25: ``registration.json``'s own words are copied, never judged as minegs' text."""
    scene.edit_registration(lambda d: d.update(registration_id="reg_best"))
    assert passed(scene, scene.root / "o").registration.registration_id == "reg_best"


def test_t118_a_failed_or_killed_run(e57, tmp_path, monkeypatch):
    """P10-T118 for regchk_: an exception before the record leaves nothing; a killed process leaves
    a directory without its record, which is named (미완료), refused and never deleted."""
    site = e57.root / "site.yaml"

    def failing(*a, **kw):
        def boom():
            raise RuntimeError("injected")

        return real_publish_set(*a, **kw, _before_rehash=boom)

    monkeypatch.setattr(regcheck, "publish_set", failing)
    with pytest.raises(RuntimeError, match="injected"):
        register_check(site, "theta", tmp_path / "failed")
    assert not (tmp_path / "failed").exists()
    monkeypatch.undo()

    out = tmp_path / "out"
    child = textwrap.dedent(
        f"""
        import os
        from minegs.core.publish import publish_set
        from minegs.site import regcheck as m

        m.publish_set = lambda *a, **kw: publish_set(*a, **kw, _before_rehash=lambda: os._exit(9))
        m.register_check({str(site)!r}, "theta", {str(out)!r})
        """
    )
    done = subprocess.run(
        [sys.executable, "-c", child], capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "PYTHONPATH": str(REPO)}, check=False,
    )  # fmt: skip
    assert done.returncode == 9, done.stdout + done.stderr
    (left,) = out.glob("regchk_*")
    assert list(left.iterdir()) == []
    with pytest.raises(ContractError, match="미완료"):
        load_register_check(left)
    with pytest.raises(ContractError, match="미완료"):
        register_check(site, "theta", out)
    assert left.is_dir()


@pytest.mark.parametrize(
    "which",
    [
        "datum/datum.json",
        f"datum/{CONTROL_CSV}",
        f"datum/{CHECK_CSV}",
        "tags/tags.json",
        f"tags/{regcheck.SFM_CSV}",
        "registration/registration.json",
        "centerline.csv",
    ],
)
def test_t119_an_input_changed_before_publication_is_refused(scene, monkeypatch, which):
    """P10-T119 for regchk_: every file a number of the record came from, changed between its
    reading and the publication, is exit 2 and nothing is published."""
    key, _, name = which.rpartition("/")
    target = (scene.dir(key) if key else scene.root) / name

    def editing(*a, **kw):
        def edit():
            with open(target, "ab") as fh:
                fh.write(b"\n")

        return real_publish_set(*a, **kw, _before_rehash=edit)

    monkeypatch.setattr(regcheck, "publish_set", editing)
    with pytest.raises(ContractError, match="changed after it was read"):
        register_check(scene.write(), "theta", scene.root / "o")
    assert not (scene.root / "o").exists()


def test_a_registration_changed_while_it_is_read_is_refused(scene, monkeypatch):
    """The bytes that are parsed are the ones the pin was held to."""
    real = regcheck.load_registration

    def load(path):
        found = real(path)
        with open(path / "registration.json", "ab") as fh:
            fh.write(b"\n")
        return found

    monkeypatch.setattr(regcheck, "load_registration", load)
    refused(scene, "sensors[1].artifacts.registration", "changed while it was read")


@pytest.fixture(scope="module")
def record(e57, tmp_path_factory) -> TagRegistrationCheckRecord:
    out = tmp_path_factory.mktemp("record")
    d = register_check(e57.root / "site.yaml", "theta", out).published.directory
    return load_register_check(d).record


def test_t122_t123_the_record_model(record, survey, tmp_path):
    """P10-T122/T123 for the new model: every float strict and finite, no NaN token, every null with
    its reason, no maturity field, ``contract`` exactly its two keys."""
    out: list[str] = []
    seen: set[type] = set()
    _bare_floats(TagRegistrationCheckRecord, [], "TagRegistrationCheckRecord", seen, out)
    assert out == [] and records.CheckResidual in seen
    for rec in (record, passed(survey, tmp_path / "out")):
        text = record_bytes(rec).decode("utf-8")
        data = json.loads(text)
        assert "NaN" not in text and "Infinity" not in text
        assert _nulls_without_reason(data, rec.VERBATIM_KEYS) == []
        assert [k for k in _keys(data) if MATURITY_KEY.search(k)] == []
        assert data["contract"] == {
            "document": "docs/PHASE10_CONTRACT.md",
            "thresholds_id": "phase10-m0",
        }
        assert "site_yaml_sha256" not in text
    assert '"ranges_m": null' in text, "premise: the survey record holds a null"


def _set(path: str, value):
    def edit(d) -> None:
        *head, last = path.split(".")
        for k in head:
            d = d[int(k)] if isinstance(d, list) else d[k]
        d[last] = value(d[last]) if callable(value) else value

    return edit


@pytest.mark.parametrize(
    ("edit", "message"),
    [
        (_set("rederive.max_point_diff_m", 1.1e-9), "less than or equal to 0.000000001"),
        (_set("rederive.fell_back", True), "Input should be False"),
        (_set("registration.icp_used", True), "Input should be False"),
        (_set("registration.ransac_fallback_used", True), "Input should be False"),
        (_set("rederive.inlier_mask", lambda m: {**m, "T0.ctr": False}), "inlier_mask names"),
        (_set("support.used", lambda u: [*u, u[0]]), "inlier_mask names"),
        (_set("support.declared", lambda u: u[1:]), "made of declared control tags"),
        (_set("support.used", lambda u: u[1:]), "every TH15 rule"),
        (_set("support.layout.s3_s1", 0.004), "every TH15 rule"),
        (_set("support.layout.sigma_m", [1.0, 2.0, 0.5]), "descending order"),
        (_set("residuals.control", lambda r: r[1:]), "name the used tags"),
        (_set("residuals.control_loo_m", lambda r: {}), "name the used tags"),
        (
            lambda d: d["residuals"]["check"][0].update(id="T0.ctr"),
            "never a check tag",
        ),
        (_set("reflection_test.rms_reflect", 0.0), "reflection fit is not better"),
        (_set("bindings.split_sha256", None), "split_sha256"),
        (lambda d: d["residuals"]["check"][0].update(id="T1.c0"), "not a tag centre"),
        (lambda d: d["residuals"]["check"][0].update(wall_side="roof"), "'left' or 'right'"),
    ],
)
def test_a_written_record_always_passed(record, edit, message):
    """The model refuses, also when read back, what register-check never writes."""
    data = json.loads(record_bytes(record))
    TagRegistrationCheckRecord.from_dict(data)
    edit(data)
    with pytest.raises(ValidationError, match=re.escape(message)):
        TagRegistrationCheckRecord.from_dict(data)


# ---------------------------------------------------------------- P10-T124


TARGETS = {
    "registration.json": ("registration", "registration.json"),
    "tags.json": ("tags", "tags.json"),
    "sfm csv": ("tags", regcheck.SFM_CSV),
    "datum.json": ("datum", "datum.json"),
    "control csv": ("datum", CONTROL_CSV),
    "check csv": ("datum", CHECK_CSV),
}


@pytest.mark.parametrize("how", sorted(codes.DAMAGE))
@pytest.mark.parametrize("target", [*TARGETS, "centerline"])
def test_t124_a_damaged_input_is_never_exit_1(scene, target, how):
    """P10-T124: each file the command parses, damaged and, where its digest is pinned or bound,
    bound again so that the damage reaches the parser: exit 2 or 3 and no traceback."""
    if target == "centerline":
        path = scene.root / "centerline.csv"
    else:
        key, name = TARGETS[target]
        path = scene.dir(key) / name
    codes._damage(path, how)
    if path.exists():
        sha = ps.bsha(path.read_bytes())
        if target == "centerline":
            scene.site["datum"]["centerline"]["sha256"] = sha
        elif path.suffix == ".csv":
            holder = path.parent / {"tags": "tags.json", "datum": "datum.json"}[TARGETS[target][0]]

            def rebind(record) -> None:
                next(m for m in record["members"] if m["name"] == path.name)["sha256"] = sha
                for out in record["outputs"] if isinstance(record["outputs"], list) else []:
                    if out["file"] == path.name:
                        out["sha256"] = sha
                if path.name in (CONTROL_CSV, CHECK_CSV):
                    role = "control" if path.name == CONTROL_CSV else "check"
                    record["outputs"][f"{role}_csv_sha256"] = sha

            ms.edit_json(holder, rebind)
        if target != "centerline":
            scene.pin()
    r = codes.invoke(
        "site", "register-check", scene.write(), "--sensor", "theta", "--out-root", scene.root / "o"
    )
    codes.assert_no_bug(r, {0, 2, 3}, f"{target} {how}")
    if r.code == 0:  # a doubled line of JSON is a key stated twice with one value
        assert how == "line-doubled" and target.endswith(".json"), (target, how, r.out)
    else:
        assert not (scene.root / "o").exists()


@pytest.mark.parametrize("target", [*TARGETS, "centerline"])
@pytest.mark.parametrize("how", ["open", "read_bytes"])
def test_t124_an_unreadable_input_is_exit_2(e57, tmp_path, monkeypatch, target, how):
    """P10-T124: an input that is there and cannot be read is exit 2, nothing written."""
    s = e57
    key, name = TARGETS.get(target, (None, None))
    path = s.root / "centerline.csv" if key is None else s.dir(key) / name
    site = s.root / "site.yaml"
    codes._deny(monkeypatch, path, how)
    out = tmp_path / "o"
    r = codes.invoke("site", "register-check", site, "--sensor", "theta", "--out-root", out)
    codes.assert_no_bug(r, {0, 2}, f"{target} {how}")
    if how == "open" or r.code == 2:
        assert r.code == 2 and "cannot be read" in " ".join((r.out + r.err).split()), r.out + r.err
        assert not out.exists()


# ---------------------------------------------------------------- the CLI surface


def test_register_check_cli_surface_and_help():
    """§7.1, §8.1: exactly SITE.yaml, --sensor and --out-root (no overwrite, no-hash, diagnostic or
    threshold option); the help names the output with its placeholder and passes AD-25; both
    group lines list the command. (``run_guarded`` and the literals of ``cli/site_tls.py`` are
    scanned in ``tests/test_phase10_refcloud.py``.)"""
    cmd = typer.main.get_command(app).commands["site"].commands["register-check"]
    assert sorted(p.name for p in cmd.params) == ["out_root", "sensor", "site_yaml"]
    r = codes.invoke("site", "register-check", "--help")
    text = _SGR.sub("", r.out)
    assert r.code == 0 and "OUT_ROOT/regchk_<id>/register_check.json" in text, text
    assert ranking_violations([text]) == []
    for argv in (["site", "--help"], ["--help"]):
        group = " ".join(_SGR.sub("", codes.invoke(*argv).out).split())
        assert "register-check" in group, group
