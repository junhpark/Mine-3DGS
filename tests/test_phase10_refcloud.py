"""``minegs site reference-cloud DATASET_DIR --staging STAGING_DIR --out-root DIR``
(docs/PHASE10_CONTRACT.md §6.8, §7.1, §8.1, AD-14, AD-32; P10-T51 and P10-T117–T124 for ``ref_``).

The surveys are synthetic Phase 0B staging trees and the 0C datasets built from them
(``tests/phase10_m1b_scene.py``). Every CLI run asserts its exit code and that no traceback was
printed (P10-T124).
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
import pytest
import typer
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.pointcloud import PointCloud, read_ply, write_ply
from minegs.core.provenance import sha256_file
from minegs.core.publish import publish_set as real_publish_set
from minegs.dataset.staging_input import ARTIFACTS
from minegs.site import records
from minegs.site import refcloud as refcloud_mod
from minegs.site.consume import check_reference_cloud, open_e57_dataset
from minegs.site.guard import minegs_strings
from minegs.site.records import ReferenceCloudRecord, load_reference_cloud
from minegs.site.refcloud import reg_rows, write_reference_cloud
from minegs.viz.wording import ranking_violations

import phase10_m1b_scene as ms
import phase10_scene as ps
import test_phase10_exit_codes as codes
from test_phase10_infra import _message_literals

REPO = Path(__file__).resolve().parents[1]
FULL, REG = "reference_TLS_GLOBAL.ply", "reference_TLS_GLOBAL_reg.ply"
_SGR = re.compile(r"\x1b\[[0-9;]*m")


def ref(ds: Path, staging: Path, out: Path, *, code: int = 0) -> str:
    """Run ``site reference-cloud``; its console text on one line."""
    r = codes.invoke("site", "reference-cloud", ds, "--staging", staging, "--out-root", out)
    codes.assert_no_bug(r, {0, 2}, "reference-cloud")
    text = " ".join((r.out + r.err).split())
    assert r.code == code, text
    return text


def refused(ds: Path, staging: Path, out: Path, *fragments: str) -> None:
    text = ref(ds, staging, out, code=2)
    for f in fragments:
        assert f in text, (f, text)
    assert not out.exists(), "a refusal writes nothing"


def only_set(out: Path) -> Path:
    (d,) = out.glob("ref_*")
    return d


def vertices(path: Path) -> tuple[list[str], np.ndarray]:
    """The header lines and the vertex rows of a binary PLY, read without minegs."""
    data = path.read_bytes()
    head, body = data.split(b"end_header\n", 1)
    lines = head.decode("ascii").split("\n")
    kinds = {"double": "<f8", "uchar": "u1"}
    row = [(ln.split()[2], kinds[ln.split()[1]]) for ln in lines if ln.startswith("property ")]
    return lines, np.frombuffer(body, dtype=row)


def xyz(path: Path) -> np.ndarray:
    rows = vertices(path)[1]
    return np.column_stack([rows["x"], rows["y"], rows["z"]])


@pytest.fixture(scope="module")
def survey(tmp_path_factory):
    """One survey, read only."""
    return ms.e57_survey(tmp_path_factory.mktemp("refcloud"))


def private(survey, root: Path):
    """The survey's staging tree and dataset, copied to edit."""
    staging = Path(shutil.copytree(survey.staging, root / "staging"))
    return staging, ms.copy_dataset(survey.ds, root)


def rebind(staging: Path, ds: Path) -> None:
    """The dataset's manifest names the staging artifacts as they are now: a dataset built from
    the edited tree, so an edit is not refused as another tree."""

    def edit(manifest) -> None:
        for name, asset in zip(
            ARTIFACTS, manifest["provenance"]["source_assets"][1:4], strict=True
        ):
            assert Path(asset["path"]).name == name
            asset["sha256"] = sha256_file(staging / name)

    ms.edit_json(ds / "manifest.json", edit)


# ---------------------------------------------------------------- P10-T51: values


def test_t51_the_cloud_is_every_scan_moved_in_float64(survey, tmp_path):
    """The full cloud is ``T_tls_from_source`` applied to every scan's float64 points, bit for bit
    and in scan order, with one ``frame=TLS_GLOBAL`` comment and double xyz; the record names its
    counts, extent and inputs, and ``site datum-check``'s consumer accepts it (§6.8)."""
    ref(survey.ds, survey.staging, tmp_path / "out")
    d = only_set(tmp_path / "out")
    scans = sorted((survey.staging / "scans").glob("*.ply"))
    source = [read_ply(p).xyz for p in scans]
    moved = np.concatenate([ms.T_TLS.apply(p) for p in source])
    got = xyz(d / FULL)
    assert got.dtype == np.float64 and np.array_equal(got, moved)
    by_hand = np.array([ms.T_TLS.R @ p + ms.T_TLS.t for p in np.concatenate(source)])
    np.testing.assert_allclose(got, by_hand, rtol=0, atol=1e-9)
    assert np.abs(got).max() > 1000.0, "premise: float32 would move these points by 0.1 mm"
    for name in (FULL, REG):
        lines, _ = vertices(d / name)
        assert [ln for ln in lines if ln.startswith("comment")] == [
            "comment minegs frame=TLS_GLOBAL"
        ]
        assert [ln for ln in lines if ln.startswith("property")][:3] == [
            f"property double {k}" for k in "xyz"
        ]
    assert np.array_equal(xyz(d / REG), got), "under the cap the subsample is every point"

    loaded = load_reference_cloud(d)
    rec = loaded.record
    n = len(moved)
    assert (rec.n_points, rec.full.n_points, rec.reg_subsample.n_points) == (n, n, n)
    assert [(s.scan_id, s.n_points) for s in rec.per_scan] == [
        (p.stem, len(x)) for p, x in zip(scans, source, strict=True)
    ]
    assert [list(r) for r in rec.T_tls_from_source] == ms.T_TLS.to_list()
    assert rec.bbox_m.min == tuple(moved.min(axis=0)) and rec.bbox_m.max == tuple(moved.max(axis=0))
    shas = {name: sha256_file(survey.staging / name) for name in ARTIFACTS}
    assert rec.staging_sha256 == shas["extraction_manifest.json"]
    assert [(i.role, i.path_as_given, i.sha256) for i in rec.inputs] == [
        ("e57_dataset", str(survey.ds), sha256_file(survey.ds / "manifest.json")),
        (
            "build_config",
            os.path.join(survey.ds, "build_config.json"),
            sha256_file(survey.ds / "build_config.json"),
        ),
        *(
            (role, os.path.join(survey.staging, name), shas[name])
            for role, name in zip(
                ("staging_inventory", "staging_mapping", "staging_extraction"),
                ARTIFACTS,
                strict=True,
            )
        ),
    ]
    dataset = open_e57_dataset(survey.ds, rec.manifest_sha256)
    assert check_reference_cloud(loaded, dataset).record.ref_id == d.name.removeprefix("ref_")


def test_t51_reg_rows_are_the_contract_draw():
    """AD-32: above 2,000,000 points the rows are ``default_rng(0).choice(n, 2_000_000,
    replace=False)`` in ascending order; at or below, every row."""
    n = 2_000_003
    rows = reg_rows(n)
    want = np.random.default_rng(0).choice(n, 2_000_000, replace=False)
    want.sort()
    assert np.array_equal(rows, want) and np.all(np.diff(rows) > 0)
    assert np.array_equal(reg_rows(2_000_000), np.arange(2_000_000))


def test_t51_the_subsample_is_the_same_in_every_out_root(survey, tmp_path, monkeypatch):
    """P10-T51: the same inputs give the same ``_reg`` bytes in two out-roots, and its points are
    those of the full cloud at ``reg_rows`` (the cap lowered below this cloud's size)."""
    monkeypatch.setattr(records, "REG_SUBSAMPLE_CAP", 200)
    for name in ("a", "b"):
        write_reference_cloud(survey.ds, survey.staging, tmp_path / name)
    a, b = only_set(tmp_path / "a"), only_set(tmp_path / "b")
    assert a.name == b.name
    for name in (FULL, REG):
        assert sha256_file(a / name) == sha256_file(b / name)
    full = xyz(a / FULL)
    assert len(full) > 200, "premise: the cap applies"
    assert np.array_equal(xyz(a / REG), full[reg_rows(len(full))])
    assert load_reference_cloud(a).record.reg_subsample.n_points == 200


def test_the_full_cloud_has_rgb_only_when_every_scan_with_points_has_it(survey, tmp_path):
    """The default of a reading the contract leaves open (a person picks tag corners in the full
    cloud, §6.7): its rows also hold the scans' RGB when every scan with points has it. The
    subsample never does. No other test depends on it."""
    d = write_reference_cloud(survey.ds, survey.staging, tmp_path / "rgb").published.directory
    rows = vertices(d / FULL)[1]
    assert rows.dtype.names == ("x", "y", "z", "red", "green", "blue")
    want = np.concatenate(
        [read_ply(p).rgb for p in sorted((survey.staging / "scans").glob("*.ply"))]
    )
    assert np.array_equal(np.column_stack([rows[k] for k in ("red", "green", "blue")]), want)
    assert vertices(d / REG)[1].dtype.names == ("x", "y", "z")

    staging, ds = private(survey, tmp_path / "p")
    first = staging / "scans" / "scan_000.ply"
    write_ply(PointCloud(read_ply(first).xyz, frame="SOURCE"), first, xyz_dtype="f8")

    def edit(data) -> None:
        data["scan_outputs"][0].update(attributes=[], sha256=sha256_file(first))

    ms.edit_json(staging / "extraction_manifest.json", edit)
    rebind(staging, ds)
    plain = write_reference_cloud(ds, staging, tmp_path / "plain").published.directory
    assert vertices(plain / FULL)[1].dtype.names == ("x", "y", "z")
    assert np.array_equal(xyz(plain / FULL), xyz(d / FULL))


def test_the_console_names_the_scans_left_out_and_the_voxel(survey, tmp_path):
    """A partial or voxelised extraction is accepted (the contract has no rule) and shown: the
    scans of the inventory that were extracted, and each voxel size."""
    assert "staging: 2 of 2 inventory scans, voxel none" in ref(
        survey.ds, survey.staging, tmp_path / "a"
    )
    staging, ds = private(survey, tmp_path / "p")

    def edit(data) -> None:
        data["scan_outputs"] = data["scan_outputs"][:1]
        data["scan_outputs"][0]["voxel_m"] = 0.02

    ms.edit_json(staging / "extraction_manifest.json", edit)
    rebind(staging, ds)
    text = ref(ds, staging, tmp_path / "b")
    assert "staging: 1 of 2 inventory scans, voxel 0.02 m" in text
    assert [s.scan_id for s in load_reference_cloud(only_set(tmp_path / "b")).record.per_scan] == [
        "scan_000"
    ]


# ---------------------------------------------------------------- P10-T51: binding and refusals


def test_t51_a_staging_tree_of_another_dataset_is_refused(survey, tmp_path):
    """P10-T51: a staging tree the dataset was not built from is ``staging_not_of_dataset``, exit 2,
    nothing written, also when it is of the same E57 bytes (another extraction)."""
    other = ms.make_staging(tmp_path / "other", points_per_m=50).staging_dir
    e57 = [
        json.loads((s / "extraction_manifest.json").read_text(encoding="utf-8"))["source_sha256"]
        for s in (survey.staging, other)
    ]
    assert e57[0] == e57[1], "premise: the same E57 bytes, so only the artifacts tell them apart"
    assert sha256_file(other / "inventory.json") != sha256_file(survey.staging / "inventory.json")
    refused(survey.ds, other, tmp_path / "out", "staging_not_of_dataset", *ARTIFACTS, "rebuild")


@pytest.mark.parametrize("assets", ["another_e57", "three_only"])
def test_t51_the_e57_of_the_manifest_is_compared_too(survey, tmp_path, assets):
    """P10-40 finds the root E57 in the manifest's first ``source_assets`` entry (§13.11), so it
    must be the staging tree's, and a manifest without the four entries is refused."""

    def edit(manifest) -> None:
        recorded = manifest["provenance"]["source_assets"]
        if assets == "another_e57":
            recorded[0]["sha256"] = "0" * 64
        else:
            del recorded[3:]

    ds = ms.copy_dataset(survey.ds, tmp_path / "p")
    ms.edit_json(ds / "manifest.json", edit)
    named = "the source E57" if assets == "another_e57" else "extraction_manifest.json"
    refused(ds, survey.staging, tmp_path / "out", "staging_not_of_dataset", f": {named}.")


def test_a_spherical_dataset_is_accepted(tmp_path):
    """§7.1: the camera mode of the dataset does not matter here, only its ``source_frame``."""
    s = ms.e57_survey(tmp_path / "s", image_mode="spherical", camera=ms.SPHERICAL)
    assert "camera_mode e57_spherical" in ref(s.ds, s.staging, tmp_path / "out")
    assert load_reference_cloud(only_set(tmp_path / "out")).record.n_points > 0


def test_a_raw_or_unhashed_tree_and_an_edited_scan_are_refused_for_what_they_are(survey, tmp_path):
    """§7.1: a ``--raw`` tree, a ``--no-hash`` tree (``load_staging``) and a scan edited after its
    extraction (its digest at consumption) are exit 2, each with its own reason and not as a tree
    of another dataset."""
    raw = Path(shutil.copytree(survey.staging, tmp_path / "raw"))
    ms.edit_json(
        raw / "extraction_manifest.json",
        lambda d: d.update(registration="unregistered", output_frame="SCANNER"),
    )
    refused(survey.ds, raw, tmp_path / "out", "extraction is unregistered in the SCANNER frame")
    unhashed = Path(shutil.copytree(survey.staging, tmp_path / "unhashed"))
    ms.edit_json(unhashed / "extraction_manifest.json", lambda d: d.update(source_sha256=None))
    refused(
        survey.ds, unhashed, tmp_path / "out", "carry no source SHA-256 (extracted with --no-hash)"
    )
    edited = Path(shutil.copytree(survey.staging, tmp_path / "edited"))
    scan = edited / "scans" / "scan_001.ply"
    data = scan.read_bytes()
    for now in (data + b"\0", data[: len(data) // 2]):
        scan.write_bytes(now)
        refused(survey.ds, edited, tmp_path / "out", "scan_001", "was changed after extraction")


@pytest.mark.parametrize(
    ("what", "fragment"),
    [
        ("frame", "frame TLS_GLOBAL, not SOURCE"),
        ("count", "the extraction manifest says"),
        ("colour", "rgb False; the extraction manifest says"),
        ("not_finite", "scan_000.ply: a coordinate is not finite"),
        ("too_large", "scan_000.ply: a coordinate is not finite in TLS_GLOBAL"),
        ("no_point", "hold no point"),
    ],
)
def test_a_scan_that_is_not_what_the_extraction_says_is_refused(survey, tmp_path, what, fragment):
    """A scan file with a good digest is still held to the extraction manifest: a frame attached by
    hand (§6.8), another count or colour, a coordinate that is not finite or not once it is moved;
    and a tree without a point gives no cloud."""
    staging, ds = private(survey, tmp_path / "p")
    path = staging / "scans" / "scan_000.ply"
    cloud = read_ply(path)
    if what == "frame":
        cloud.frame = "TLS_GLOBAL"
    elif what == "colour":
        cloud.rgb = None
    elif what == "not_finite":
        cloud.xyz[3, 1] = np.nan
    elif what == "too_large":
        cloud.xyz[3] = np.finfo("f8").max  # finite in the scan, not once it is turned

    def edit(data) -> None:
        if what == "no_point":
            data["scan_outputs"] = []
        else:
            data["scan_outputs"][0]["sha256"] = sha256_file(path)
            data["scan_outputs"][0]["point_count_output"] += what == "count"

    if what != "no_point":
        write_ply(cloud, path, xyz_dtype="f8")
    ms.edit_json(staging / "extraction_manifest.json", edit)
    rebind(staging, ds)
    refused(ds, staging, tmp_path / "out", fragment)


def _header(old: bytes, new: bytes):
    def edit(data: bytes) -> bytes:
        assert data.count(old) == 1, old
        return data.replace(old, new)

    return edit


@pytest.mark.parametrize(
    "edit",
    [
        pytest.param(lambda data: data[: len(data) // 2], id="truncated"),
        pytest.param(_header(b"element vertex ", b"element vertex x"), id="count_not_a_number"),
        pytest.param(_header(b"element vertex ", b"element vertex -"), id="count_negative"),
        pytest.param(_header(b"element vertex ", b"element vertex 9" + b"0" * 30), id="count_huge"),
        pytest.param(_header(b"element vertex ", b"element vertex 9" + b"0" * 12), id="no_memory"),
        pytest.param(_header(b"property double x", b"property quad x"), id="type_unknown"),
        pytest.param(_header(b"property double x", b"property double"), id="property_unnamed"),
        pytest.param(_header(b"property double y", b"property double x"), id="property_doubled"),
        pytest.param(_header(b"format binary_little_endian", b"format ascii"), id="ascii"),
    ],
)
def test_a_scan_that_is_no_readable_ply_is_exit_2(survey, tmp_path, edit):
    """P10-T124: a scan file that is cut or whose header is damaged, with its digest made again in
    the extraction manifest (so the damage reaches the PLY reader), is exit 2 naming the file."""
    staging, ds = private(survey, tmp_path / "p")
    path = staging / "scans" / "scan_001.ply"
    path.write_bytes(edit(path.read_bytes()))
    ms.edit_json(
        staging / "extraction_manifest.json",
        lambda d: d["scan_outputs"][1].update(sha256=sha256_file(path)),
    )
    rebind(staging, ds)
    refused(ds, staging, tmp_path / "out", f"{path}: cannot be read as a PLY scan (")


@pytest.mark.parametrize("what", ["doubled", "unnamed"])
def test_an_extraction_that_does_not_name_each_scan_once_is_refused(survey, tmp_path, what):
    """A scan named twice would be in the cloud twice, and one without an id could not be recorded:
    exit 2 before a scan is read."""
    staging, ds = private(survey, tmp_path / "p")

    def edit(data) -> None:
        if what == "doubled":
            data["scan_outputs"].append(dict(data["scan_outputs"][0]))
        else:
            data["scan_outputs"][1]["scan_id"] = ""

    ms.edit_json(staging / "extraction_manifest.json", edit)
    rebind(staging, ds)
    (staging / "scans" / "scan_000.ply").write_bytes(b"not a PLY")
    shown = "'scan_000'" if what == "doubled" else "''"
    refused(ds, staging, tmp_path / "out", f"does not name each scan once: {shown}")


def test_a_rotation_typed_with_too_few_digits_is_refused_by_name(tmp_path):
    """0C accepts a declared rotation orthonormal to 1e-6, a Phase 10 record 1e-9 off the diagonal:
    a tilted rotation typed with 8 decimals is ``source_transform_not_rigid``, exit 2 before any
    scan is read. A turn about z only stays orthogonal however it is rounded, and is accepted."""
    for name, axis, ok in (("tilted", (1, 2, 3), False), ("yaw", (0, 0, 1), True)):
        M = np.eye(4)
        M[:3, :3] = R = np.round(ps.rot_axis(axis, 30.0), 8)
        assert np.abs(R.T @ R - np.eye(3)).max() > 1e-9, "premise: rounding is seen at 1e-9"
        s = ms.e57_survey(tmp_path / name, T_tls_from_source=M)
        if ok:
            ref(s.ds, s.staging, tmp_path / "out_yaw")
        else:
            refused(
                s.ds, s.staging, tmp_path / "out", "source_transform_not_rigid", "12 or more digits"
            )


def test_a_dataset_inside_a_phase8_or_phase9_tree_is_refused(survey, tmp_path):
    """AD-26 and P10-T27: neither directory is read inside a Phase 8 export or a Phase 9 visual
    WORKDIR, also one that holds only its write lock (a run stopped before its first record)."""
    staging, ds = private(survey, tmp_path / "p")
    for name, reason in (
        ("export.json", "Phase 8/9 output tree"),
        (".minegs-write.lock", "phase9_visual_workdir: "),
    ):
        marker = tmp_path / "p" / name
        marker.write_text("{}", encoding="utf-8")
        refused(ds, survey.staging, tmp_path / "out", f"DATASET_DIR {ds} is inside", reason)
        refused(survey.ds, staging, tmp_path / "out", f"STAGING_DIR {staging} is inside", reason)
        marker.unlink()


# ---------------------------------------------------------------- P10-T117 … T120, T122 … T124


def test_ref_outputs_write_once_and_pass_ranking(survey, tmp_path):
    """P10-T117: a rerun, an empty ``ref_<id>/`` and a rerun after a scan was edited or removed (no
    input of the id) are exit 2 "already computed" before anything is parsed, bytes and mtime
    unchanged.
    P10-T120: console and record strings pass AD-25. P10-T122/T123: no NaN token, no null without a
    reason, no maturity field, ``contract`` exactly its two keys."""
    staging, ds = private(survey, tmp_path / "p")
    out = tmp_path / "out"
    first = ref(ds, staging, out)
    d = only_set(out)
    kept = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in d.iterdir()}
    assert "already computed at" in ref(ds, staging, out, code=2)
    empty = tmp_path / "empty"
    (empty / d.name).mkdir(parents=True)
    assert "already computed at" in ref(ds, staging, empty, code=2)
    assert list((empty / d.name).iterdir()) == []
    (staging / "scans" / "scan_000.ply").write_bytes(b"not a PLY")
    text = ref(ds, staging, out, code=2)
    assert "already computed at" in text and "changed after extraction" not in text
    (staging / "scans" / "scan_000.ply").unlink()  # opening the staging tree would refuse this
    assert "already computed at" in ref(ds, staging, out, code=2)
    assert kept == {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in d.iterdir()}

    assert ranking_violations([first]) == []
    raw = (d / "reference.json").read_text(encoding="utf-8")
    data = json.loads(raw)
    assert "NaN" not in raw and "Infinity" not in raw and "null" not in raw
    assert ranking_violations(minegs_strings(data, ReferenceCloudRecord.VERBATIM_KEYS)) == []
    assert data["contract"] == {
        "document": "docs/PHASE10_CONTRACT.md",
        "thresholds_id": "phase10-m0",
    }
    assert not re.search(r"maturity|g1_|g2_|validated", raw, re.IGNORECASE)


def test_a_ranking_word_in_a_console_template_is_a_bug(survey, tmp_path, monkeypatch):
    """P10-T120: a fixed console template holding 'best' raises AssertionError (a bug)."""
    monkeypatch.setitem(refcloud_mod.TEMPLATES, "wrote", "the best cloud at {directory}")
    with pytest.raises(AssertionError, match="best"):
        write_reference_cloud(survey.ds, survey.staging, tmp_path / "out")


def test_t118_an_exception_while_publishing_leaves_nothing(survey, tmp_path, monkeypatch):
    """P10-T118 (a) for ref_: an exception after the full cloud leaves no file and no directory."""

    def failing(*a, **kw):
        def boom(name):
            raise RuntimeError(f"injected after {name}")

        return real_publish_set(*a, **kw, _after_member=boom)

    monkeypatch.setattr(refcloud_mod, "publish_set", failing)
    with pytest.raises(RuntimeError, match=re.escape(f"injected after {FULL}")):
        write_reference_cloud(survey.ds, survey.staging, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_t118_a_killed_run_leaves_an_incomplete_set_that_is_named_not_deleted(survey, tmp_path):
    """P10-T118 (b) for ref_: a process killed before the record leaves the two clouds without it;
    a consumer reports 미완료, the same run again is refused naming it, nothing deletes it."""
    out = tmp_path / "out"
    child = textwrap.dedent(
        f"""
        import os
        from minegs.core.publish import publish_set
        from minegs.site import refcloud as m

        m.publish_set = lambda *a, **kw: publish_set(*a, **kw, _before_rehash=lambda: os._exit(9))
        m.write_reference_cloud({str(survey.ds)!r}, {str(survey.staging)!r}, {str(out)!r})
        """
    )
    done = subprocess.run(
        [sys.executable, "-c", child], capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "PYTHONPATH": str(REPO)}, check=False,
    )  # fmt: skip
    assert done.returncode == 9, done.stdout + done.stderr
    left = only_set(out)
    assert sorted(p.name for p in left.iterdir()) == [FULL, REG]
    with pytest.raises(ContractError, match="미완료"):
        load_reference_cloud(left)
    assert "incomplete (미완료)" in ref(survey.ds, survey.staging, out, code=2)
    assert left.is_dir()


@pytest.mark.parametrize(
    "which", ["manifest.json", "build_config.json", *ARTIFACTS, "scans/scan_001.ply"]
)
def test_t119_an_input_changed_before_publication_is_refused(survey, tmp_path, monkeypatch, which):
    """P10-T119 for ref_: a dataset file, a staging artifact or a scan changed between its reading
    and the publication is exit 2 and nothing is published."""
    staging, ds = private(survey, tmp_path / "p")
    target = next(p / which for p in (ds, staging) if (p / which).is_file())

    def editing(*a, **kw):
        def edit():
            with open(target, "ab") as fh:
                fh.write(b"\n")

        return real_publish_set(*a, **kw, _before_rehash=edit)

    monkeypatch.setattr(refcloud_mod, "publish_set", editing)
    with pytest.raises(ContractError, match="changed after it was read"):
        write_reference_cloud(ds, staging, tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("how", sorted(set(codes.DAMAGE) - {"line-doubled"}))
@pytest.mark.parametrize("target", ["manifest.json", "build_config.json", *ARTIFACTS])
def test_t124_a_damaged_input_is_exit_2(survey, tmp_path, target, how):
    """P10-T124: each file the command parses, damaged: exit 2, no traceback, nothing written. The
    dataset is bound to a damaged staging artifact, so the damage reaches the parser. (A doubled
    line is a repeated JSON key, which the Phase 0 readers accept.)"""
    staging, ds = private(survey, tmp_path / "p")
    path = next(p / target for p in (ds, staging) if (p / target).is_file())
    intact = path.read_bytes()
    codes._damage(path, how)
    if path.exists():
        assert path.read_bytes() != intact, "premise: the damage changes the file"
        if target in ARTIFACTS:
            rebind(staging, ds)
    ref(ds, staging, tmp_path / "out", code=2)
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(
    "target", ["manifest.json", "extraction_manifest.json", "scans/scan_000.ply"]
)
def test_t124_an_unreadable_input_is_exit_2(survey, tmp_path, monkeypatch, target):
    """P10-T124: an input that is there and cannot be read is exit 2 naming it."""
    path = next(p / target for p in (survey.ds, survey.staging) if (p / target).is_file())
    codes._deny(monkeypatch, path, "open")
    refused(survey.ds, survey.staging, tmp_path / "out", "cannot be read", path.name)


def test_t124_missing_directories_and_files_are_exit_2(survey, tmp_path):
    out = tmp_path / "out"
    refused(tmp_path / "no", survey.staging, out, "DATASET_DIR", "is not a directory")
    refused(survey.ds, tmp_path / "no", out, "STAGING_DIR", "is not a directory")
    refused(survey.staging, survey.staging, out, "has no manifest.json", "minegs dataset from-e57")
    refused(survey.ds, survey.ds, out, "has no inventory.json", "minegs ingest e57 extract")


# ---------------------------------------------------------------- the CLI surface


def test_reference_cloud_cli_surface_and_help():
    """§7.1, §8.1: exactly DATASET_DIR, --staging and --out-root (no overwrite, no-hash, diagnostic,
    frame, cap or threshold option); the help names the output with its placeholder and passes
    AD-25; ``site --help`` lists the command."""
    cmd = typer.main.get_command(app).commands["site"].commands["reference-cloud"]
    assert sorted(p.name for p in cmd.params) == ["dataset_dir", "out_root", "staging"]
    r = codes.invoke("site", "reference-cloud", "--help")
    text = _SGR.sub("", r.out)
    assert r.code == 0 and "OUT_ROOT/ref_<id>/reference_TLS_GLOBAL.ply" in text, text
    assert ranking_violations([text]) == []
    group = _SGR.sub("", codes.invoke("site", "--help").out)
    assert "reference-cloud" in group and ranking_violations([group]) == []


def test_the_site_tls_module_runs_guarded_and_holds_no_ordering_word():
    """The static rules M1a's tests hold ``cli/site.py`` to, for the M1b module: every command body
    runs inside ``run_guarded`` (§7.2) and every message literal passes AD-25 (P10-T120)."""
    path = codes.PKG / "cli" / "site_tls.py"
    commands = codes._commands(path)
    assert commands
    for fn in commands:
        calls = [n.func for n in ast.walk(fn) if isinstance(n, ast.Call)]
        assert any(isinstance(f, ast.Name) and f.id == "run_guarded" for f in calls), fn.name
    assert ranking_violations(_message_literals(path)) == []


def test_importing_the_cli_imports_no_site_library():
    code = (
        "import sys\nimport minegs.cli.main\n"
        "late = ('minegs.site', 'minegs.dataset', 'cv2')\n"
        "print(sorted(m for m in sys.modules if m.startswith(late)))"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "PYTHONPATH": str(REPO)}, check=False,
    )  # fmt: skip
    assert done.returncode == 0 and done.stdout.strip() == "[]", done.stdout + done.stderr
