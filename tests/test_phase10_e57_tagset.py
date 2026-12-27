"""Tag corners in TLS_GLOBAL from a 0C ``e57_pinhole`` dataset (``minegs/tags/e57pose.py``;
docs/PHASE10_CONTRACT.md §6.4, §6.5, §8.1, §8.2, AD-7, TH11; P10-T24, P10-T25 and P10-T117–T124
for the E57 form of ``tags_``).

The dataset, its poses and the detections are synthetic (``tests/phase10_m1b_scene.py``): the
detections are the exact projections of known tag corners into the dataset's images, given to
``tags detect`` through a stand-in backend (D7). The tests call the library. No cv2.
"""

from __future__ import annotations

import contextlib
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
from minegs.core.errors import ContractError
from minegs.core.frames import SE3
from minegs.core.provenance import sha256_file
from minegs.core.publish import publish_set as real_publish_set
from minegs.eval.register.initial_alignment import load_targets_csv
from minegs.ingest.video.sfm.models import model_digest
from minegs.site.consume import check_e57_tagset, open_e57_dataset
from minegs.site.csvio import read_points_csv
from minegs.site.guard import minegs_strings
from minegs.site.records import TagSetRecord, load_detections, load_tagset
from minegs.tags import e57pose
from minegs.tags import tagset as tagset_mod
from minegs.tags.detect import detect_tags
from minegs.tags.e57pose import largest_source_coordinate, triangulate_e57
from minegs.tags.tagset import triangulate_tags
from minegs.viz.wording import ranking_violations

import phase10_m1b_scene as ms
import phase10_scene as ps
import test_phase10_exit_codes as codes

REPO = Path(__file__).resolve().parents[1]
CORNERS = ("c0", "c1", "c2", "c3")
TLS_CSV = ["corners_TLS_GLOBAL.csv", "tags.json", "targets_TLS_GLOBAL.csv"]


@pytest.fixture(scope="module")
def survey(tmp_path_factory):
    """One survey with three tags and its detections, read only. The roof tag T7 is detected in two
    stations' images only: it is rejected (TH2) and still has corners."""
    root = tmp_path_factory.mktemp("e57tags")
    s = ms.tag_survey(root)
    s.det = ms.detect_survey(
        s, root / "det", see=lambda name, n: n != 7 or name.startswith(("S001_", "S002_"))
    )
    return s


def private(survey, root: Path) -> tuple[Path, Path]:
    """The detections and the dataset, copied to edit."""
    det = Path(shutil.copytree(survey.det, root / "det" / survey.det.name))
    return det, ms.copy_dataset(survey.ds, root)


def refused(det: Path, ds: Path, out: Path, *fragments: str) -> None:
    with pytest.raises(ContractError) as e:
        triangulate_e57(det, ds, out)
    for f in fragments:
        assert f in str(e.value), (f, str(e.value))
    assert not out.exists(), "a refusal writes nothing"


def only_set(out: Path) -> Path:
    (d,) = out.glob("tags_*")
    return d


# ---------------------------------------------------------------- P10-T24 (d): the values


def true_angle(survey, tag_id: str) -> float:
    """TH3 from the generator's values: the largest angle (deg) at the tag's true centre between two
    stations it was detected from."""
    poses = ms.dataset_poses(survey, survey.ds)
    det = load_detections(survey.det).record
    seen = {d.image for d in det.detections if (d.tag_id, d.status) == (tag_id, "accepted")}
    stations = {im.centre_group: poses[im.name][1] for im in det.images if im.name in seen}
    rays = [survey.source_tags[int(tag_id[1:])].mean(axis=0) - c for c in stations.values()]
    unit = np.array([r / np.linalg.norm(r) for r in rays])
    return float(np.degrees(np.arccos((unit @ unit.T).min())))


def test_t24_the_tags_are_at_their_true_tls_global_corners(survey, tmp_path):
    """P10-T24 (d): a good e57_pinhole dataset gives frame TLS_GLOBAL and the TLS_GLOBAL CSVs; every
    corner, also of a rejected tag, is the declared transform of the true SOURCE corner, ``.ctr``
    the mean of the four. The SfM path beside it still gives SFM_INTERNAL and its CSVs."""
    result = triangulate_e57(survey.det, survey.ds, tmp_path / "out")
    d = only_set(tmp_path / "out")
    assert sorted(p.name for p in d.iterdir()) == TLS_CSV
    loaded = load_tagset(d)
    rec = loaded.record
    assert rec.frame == "TLS_GLOBAL" and result.preconditions_line is None
    assert {t.tag_id: (t.status, t.reasons) for t in rec.tags} == {
        "T0": ("accepted", []),
        "T3": ("accepted", []),
        "T7": ("rejected", ["too_few_centres"]),
    }
    for t in rec.tags:
        got = np.array([getattr(t.corners, c) for c in CORNERS])
        np.testing.assert_allclose(got, survey.truth[t.tag_id], rtol=0, atol=1e-8)
        assert t.ctr == tuple(got.mean(axis=0))
        assert (
            t.n_centres == t.n_observations / 4
            and t.null_reasons["elevation_range_deg"] == "not_360"
        )
        for v in t.side_lengths_m.model_dump(exclude={"null_reasons"}).values():
            assert v == pytest.approx(ms.TAG_SIDE, abs=1e-8)
        assert t.max_angle_deg == pytest.approx(true_angle(survey, t.tag_id), abs=1e-6)
    assert "accepted: 2 tags: T0, T3" in "\n".join(result.lines)

    targets = read_points_csv(d / "targets_TLS_GLOBAL.csv", frame="TLS_GLOBAL", kind="ctr")
    assert targets == {f"{t.tag_id}.ctr": t.ctr for t in rec.tags if t.status == "accepted"}
    back = load_targets_csv(d / "targets_TLS_GLOBAL.csv")
    assert {k: tuple(v) for k, v in back.items()} == targets, "bit for bit (§6.5)"

    wall = ps.wall_scene(tmp_path / "sfm", codes.XS4, codes.TAGS3)
    sfm = triangulate_tags(wall.det, wall.sfm, tmp_path / "sfm" / "out").record
    assert sfm.frame == "SFM_INTERNAL"
    assert [o.file for o in sfm.outputs] == ["targets_SFM_INTERNAL.csv", "corners_SFM_INTERNAL.csv"]


def test_the_record_names_the_dataset_the_detections_and_the_largest_coordinate(survey, tmp_path):
    """§6.4: the pose source is the dataset (id, both sha256s, mode, ``T_tls_from_local``), the
    ``e57`` precondition holds the largest SOURCE coordinate, ``360`` is null with its reason; the
    inputs name ``sparse/0`` too; ``site datum-check``'s consumer accepts the set."""
    result = triangulate_e57(survey.det, survey.ds, tmp_path / "out")
    rec = result.record
    manifest = json.loads((survey.ds / "manifest.json").read_text(encoding="utf-8"))
    shas = {n: sha256_file(survey.ds / n) for n in ("manifest.json", "build_config.json")}
    ps_ = rec.pose_source
    assert (ps_.kind, ps_.dataset_id, ps_.camera_mode) == ("e57_dataset", "syn_m1b", "e57_pinhole")
    assert (ps_.manifest_sha256, ps_.build_config_sha256) == tuple(shas.values())
    local = manifest["coordinate_frames"]["T_tls_from_local"]
    assert [list(r) for r in ps_.T_tls_from_local] == local
    assert np.abs(np.array(local)[:3, 3]).max() > 100, "premise: LOCAL_METRIC is not TLS_GLOBAL"
    truth = np.array([t for _, t in ms.dataset_poses(survey, survey.ds).values()])
    pre = rec.preconditions
    assert pre.e57.max_source_abs_m == pytest.approx(np.abs(truth).max(), abs=1e-6)
    assert pre.pre360 is None and pre.null_reasons == {"360": "pose_source_e57_dataset"}
    assert pre.image_size.n_images == len(truth) and pre.camera_model.models == ["PINHOLE"]
    det_sha = sha256_file(survey.det / "tag_detections.json")
    assert rec.detection.record_sha256 == det_sha
    assert [(i.role, i.path_as_given, i.sha256) for i in rec.inputs] == [
        ("detections", str(survey.det), det_sha),
        ("e57_dataset", str(survey.ds), shas["manifest.json"]),
        ("build_config", os.path.join(survey.ds, "build_config.json"), shas["build_config.json"]),
        (
            "sparse_model",
            os.path.join(survey.ds, "sparse", "0"),
            model_digest(survey.ds / "sparse" / "0"),
        ),
    ]
    text = "\n".join(result.lines)
    assert "largest SOURCE coordinate of a camera centre: 129 m (limit < 4096 m, TH11)" in text
    assert "principalPoint is read as a continuous pixel position (assumed" in text
    dataset = open_e57_dataset(survey.ds, shas["manifest.json"])
    check_e57_tagset(load_tagset(result.published.directory), dataset)


# ---------------------------------------------------------------- P10-T24 (a)–(c)


def test_t24_a_staging_tree_or_a_spherical_dataset_is_no_pose_source(survey, tmp_path):
    """P10-T24 (a), (b): a Phase 0B staging tree (its poses are in SOURCE) and a 0C e57_spherical
    dataset are exit 2 for what they are, nothing written."""
    refused(survey.det, survey.staging, tmp_path / "out", "Phase 0B staging tree", "SOURCE frame")
    sph = ms.e57_survey(tmp_path / "sph", image_mode="spherical", camera=ms.SPHERICAL)
    refused(survey.det, sph.ds, tmp_path / "out", "camera.mode is 'e57_spherical'")


def test_t24_a_changed_manifest_or_build_config_is_refused(survey, tmp_path):
    """P10-T24 (c): the manifest, the build config's ``config`` block (``config_hash``) or any other
    byte of build_config.json changed after the detections is exit 2, nothing written."""
    out = tmp_path / "out"
    det, ds = private(survey, tmp_path / "a")
    with open(ds / "manifest.json", "ab") as fh:
        fh.write(b"\n")
    refused(det, ds, out, "were not made from DATASET_DIR", "different: manifest.json sha256.")
    det, ds = private(survey, tmp_path / "b")
    ms.edit_json(ds / "build_config.json", lambda d: d["config"].update(dataset_id="another"))
    refused(det, ds, out, "it is not the declaration this dataset was built from")
    det, ds = private(survey, tmp_path / "c")
    with open(ds / "build_config.json", "ab") as fh:
        fh.write(b"\n")
    refused(det, ds, out, "were not made from DATASET_DIR", "different: build_config.json sha256.")


# ---------------------------------------------------------------- P10-T25: TH11


def test_t25_source_coordinates_of_4096_m_or_more_are_refused(tmp_path):
    """P10-T25: a dataset whose E57 has 4.15e6 m coordinates is exit 2
    ``pose_precision_unknown_at_magnitude``, nothing written, although its TLS_GLOBAL and
    LOCAL_METRIC coordinates are small."""
    shift = SE3.from_translation([-4.15e6, 0.0, 0.0])
    s = ms.tag_survey(tmp_path / "s", offset=(4.15e6, 100.0, 5.0), T_tls_from_source=shift)
    det = ms.detect_survey(s, tmp_path / "det")
    refused(det, s.ds, tmp_path / "out", "pose_precision_unknown_at_magnitude", "4096 m (TH11)")


def test_t25_the_limit_is_on_every_source_coordinate():
    """TH11: |c| < 4096 m for each coordinate of each centre in SOURCE, not in TLS_GLOBAL."""
    T = SE3(ps.rot_axis((0, 0, 1), 90.0), np.array([5000.0, 0.0, 0.0]))
    near = np.array([[10.0, -4095.9, 3.0], [0.0, 0.0, 0.0]])
    assert largest_source_coordinate(T.apply(near), T) == pytest.approx(4095.9, abs=1e-9)
    for far in ([4096.0, 0.0, 0.0], [0.0, 0.0, -4096.0]):
        with pytest.raises(ContractError, match="pose_precision_unknown_at_magnitude"):
            largest_source_coordinate(np.array([[1.0, 2.0, 3.0], far]), SE3.identity())


# ---------------------------------------------------------------- bindings


def test_detections_of_another_source_are_refused(survey, tmp_path):
    """§7.1: the detections must be of this 0C dataset: those of a frame set, and those of a dataset
    with another id, are exit 2; so is a frame set given as DATASET_DIR."""
    wall = ps.wall_scene(tmp_path / "sfm", codes.XS4, codes.TAGS3)
    refused(wall.det, survey.ds, tmp_path / "out", "Phase 3 frame set", "--sfm")
    refused(survey.det, wall.fs, tmp_path / "out", "Phase 3 frame set, not a 0C dataset", "--sfm")
    other = ms.make_dataset(survey.staging, tmp_path / "other", dataset_id="another")
    refused(survey.det, other, tmp_path / "out", "dataset_id 'syn_m1b', not 'another'")


def test_images_changed_after_the_detections_are_refused(survey, tmp_path):
    """Every dataset image is hashed again. Two images of the dataset that changed places are both
    images the build recorded, but not the ones the corners were found in."""
    det, ds = private(survey, tmp_path / "a")
    names = sorted(p.name for p in (ds / "images").iterdir())
    a, b = ds / "images" / names[0], ds / "images" / names[1]
    first, second = a.read_bytes(), b.read_bytes()
    assert first != second, "premise"
    a.write_bytes(second)
    b.write_bytes(first)
    refused(det, ds, tmp_path / "out", "its images are not those of dataset syn_m1b")
    a.write_bytes(first + b"\0")
    b.write_bytes(second)
    refused(det, ds, tmp_path / "out", "is not an image this dataset was built from")


def edit_sparse(ds: Path, name: str, edit) -> None:
    path = ds / "sparse" / "0" / name
    path.write_text(edit(path.read_text(encoding="utf-8")), encoding="utf-8")


def test_the_sparse_model_is_checked_and_is_an_input_of_the_id(survey, tmp_path):
    """§8.2 for the dataset's own ``sparse/0``: a distortion model (P10-T22), a camera size that is
    not the images' (P10-T23), an image the manifest does not name and a missing file are exit 2. No
    0C record holds its digest, so a changed model is another output id."""
    first = triangulate_e57(survey.det, survey.ds, tmp_path / "ok").published.directory
    det, ds = private(survey, tmp_path / "a")
    out = tmp_path / "out"
    cameras = (ds / "sparse" / "0" / "cameras.txt").read_text(encoding="utf-8")
    images = (ds / "sparse" / "0" / "images.txt").read_text(encoding="utf-8")
    assert " PINHOLE 400 400 200" in cameras, "premise"

    def opencv(text: str) -> str:
        line = next(ln for ln in text.splitlines() if " PINHOLE " in ln)
        return text.replace(line, line.replace(" PINHOLE ", " OPENCV ") + " 0 0 0 0")

    edit_sparse(ds, "cameras.txt", opencv)
    refused(det, ds, out, "camera_model_not_pinhole")
    edit_sparse(ds, "cameras.txt", lambda _t: cameras.replace(" 400 400 200", " 401 400 200"))
    refused(det, ds, out, "differ in size from their camera", "P10-T23")
    edit_sparse(ds, "cameras.txt", lambda _t: cameras)
    name = json.loads((ds / "manifest.json").read_text(encoding="utf-8"))["capture_groups"]["S000"][
        "members"
    ][0]
    edit_sparse(ds, "images.txt", lambda t: t.replace(name, "elsewhere.png"))
    refused(det, ds, out, "sparse/0 and manifest.json name different images", "elsewhere.png")
    edit_sparse(ds, "images.txt", lambda _t: images)
    edit_sparse(ds, "points3D.txt", lambda t: t + "# another model\n")
    again = triangulate_e57(det, ds, out).published.directory
    assert again.name != first.name
    (ds / "sparse" / "0" / "points3D.txt").unlink()
    refused(det, ds, tmp_path / "out2", "has no sparse/0/points3D.txt")


@pytest.mark.parametrize(
    ("params", "n_stations", "refused_tag"),
    [
        pytest.param("1e-320 1e-320 200 200", 3, "T0", id="no_ray"),
        pytest.param("1e-20 1e-20 200 200", 3, "T0", id="a_point_and_no_angle"),
        pytest.param("200 200 1e160 1e160", 2, "T0", id="no_point_and_no_angle"),
        pytest.param("99999999999999999999 200 200 200", 3, "T7", id="no_sigma"),
        pytest.param("1e150 1e150 200 200", 2, None, id="no_sigma_of_a_rejected_tag"),
    ],
)
def test_absurd_camera_parameters_are_never_exit_1(
    survey, tmp_path, params, n_stations, refused_tag
):
    """P10-T124: camera parameters that are finite and absurd reach the triangulation, because no 0C
    record holds the digest of ``sparse/0``. Where a ray, an angle or the predicted sigma of a tag
    that passes TH2 to TH4 is no number, the run is refused naming the tag (never a LinAlgError or a
    ValidationError); a tag that fails a gate anyway is recorded with a null sigma and its reason."""
    stations = ("S001_", "S002_", "S003_")[:n_stations]
    det = ms.detect_survey(survey, tmp_path / "det", see=lambda name, _n: name.startswith(stations))
    ds = ms.copy_dataset(survey.ds, tmp_path / "a")

    def edit(text: str) -> str:
        head, old = text.rstrip("\n").rsplit(" PINHOLE 400 400 ", 1)
        assert [float(v) for v in old.split()] == [200.0] * 4, "premise: one camera, its last line"
        return f"{head} PINHOLE 400 400 {params}\n"

    edit_sparse(ds, "cameras.txt", edit)
    with np.errstate(all="ignore"):
        if refused_tag is not None:
            what = f"{refused_tag}: its corner rays from {n_stations} optical centres"
            refused(det, ds, tmp_path / "out", what, "check the camera parameters")
            return
        tags = triangulate_e57(det, ds, tmp_path / "out").record.tags
    assert {t.status for t in tags} == {"rejected"}
    assert tags[0].ctr_sigma_pred_mm is None
    assert tags[0].null_reasons["ctr_sigma_pred_mm"] == "degenerate_rays"


def test_a_rotation_typed_with_too_few_digits_is_refused_by_name(tmp_path):
    """The reference cloud's rule holds here too: a tilted ``source_frame`` rotation typed with 8
    decimals is ``source_transform_not_rigid``, exit 2."""
    M = np.eye(4)
    M[:3, :3] = np.round(ps.rot_axis((1, 2, 3), 33.7), 8)
    s = ms.tag_survey(tmp_path / "s", T_tls_from_source=M)
    det = ms.detect_survey(s, tmp_path / "det")
    refused(det, s.ds, tmp_path / "out", "source_transform_not_rigid", "12 or more digits")


def test_a_local_frame_that_is_not_a_translation_is_refused(survey, tmp_path):
    """0C writes ``T_tls_from_local`` as a translation; a manifest edited to turn it (within what 0C
    reads) is exit 2, not a record that cannot be written."""
    det, ds = private(survey, tmp_path / "a")

    def turn(manifest) -> None:
        T = np.array(manifest["coordinate_frames"]["T_tls_from_local"])
        T[:3, :3] = ps.rot_axis((1, 2, 3), 1e-5)
        manifest["coordinate_frames"]["T_tls_from_local"] = T.tolist()

    ms.edit_json(ds / "manifest.json", turn)
    refused(det, ds, tmp_path / "out", "T_tls_from_local is not a translation")


def test_an_input_inside_a_phase8_or_phase9_tree_is_refused(survey, tmp_path):
    """AD-26 and P10-T27: neither directory is read inside a Phase 8 export or a Phase 9 visual
    tree, also a WORKDIR that holds only its write lock (a run stopped before its first record)."""
    det, ds = private(survey, tmp_path / "a")
    for name, reason in (
        ("visual.json", "Phase 8/9 output tree"),
        (".minegs-write.lock", "phase9_visual_workdir: "),
    ):
        marker = tmp_path / "a" / name
        marker.write_text("{}", encoding="utf-8")
        refused(det, survey.ds, tmp_path / "out", f"DET_DIR {det} is inside", reason)
        refused(survey.det, ds, tmp_path / "out", f"DATASET_DIR {ds} is inside", reason)
        marker.unlink()


# ---------------------------------------------------------------- P10-T117 … T120, T122 … T124


def _every_null_has_a_reason(data) -> None:
    if isinstance(data, dict):
        assert {k for k, v in data.items() if v is None} == set(data.get("null_reasons", {}))
        data = list(data.values())
    if isinstance(data, list):
        for v in data:
            _every_null_has_a_reason(v)


def test_e57_tags_write_once_and_pass_ranking(survey, tmp_path, monkeypatch):
    """P10-T117: a rerun, an empty ``tags_<id>/`` and a rerun after an image was edited (not an id
    input) are "already computed" before anything is parsed, bytes and mtime unchanged. P10-T120:
    console, CSV and record strings pass AD-25. P10-T122/T123: no NaN token, every null with its
    reason, no maturity field, ``contract`` exactly its two keys."""
    det, ds = private(survey, tmp_path / "a")
    out = tmp_path / "out"
    lines = triangulate_e57(det, ds, out).lines
    d = only_set(out)
    kept = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in d.iterdir()}
    empty = tmp_path / "empty"
    (empty / d.name).mkdir(parents=True)
    image = next((ds / "images").iterdir())
    for edit in (None, b"not an image"):
        if edit is not None:
            image.write_bytes(edit)
        for root in (out, empty):
            with pytest.raises(ContractError, match="already computed at"):
                triangulate_e57(det, ds, root)
    with monkeypatch.context() as patched:  # refused before the dataset is opened
        patched.setattr(e57pose, "open_e57_dataset", None)
        with pytest.raises(ContractError, match="already computed at"):
            triangulate_e57(det, ds, out)
    assert list((empty / d.name).iterdir()) == []
    assert kept == {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in d.iterdir()}

    raw = kept["tags.json"][0].decode("utf-8")
    data = json.loads(raw)
    _every_null_has_a_reason(data)
    assert "NaN" not in raw and "Infinity" not in raw
    csvs = [kept[n][0].decode("utf-8") for n in TLS_CSV if n.endswith(".csv")]
    assert ranking_violations([*lines, *csvs]) == []
    assert ranking_violations(minegs_strings(data, TagSetRecord.VERBATIM_KEYS)) == []
    assert data["contract"] == {
        "document": "docs/PHASE10_CONTRACT.md",
        "thresholds_id": "phase10-m0",
    }
    assert not re.search(r"maturity|g1_|g2_|validated", raw, re.IGNORECASE)


def test_no_accepted_tag_writes_the_record_without_a_csv(survey, tmp_path):
    """§7.1: with no tag accepted ``tags.json`` holds every tag with its reasons and no CSV is
    written."""
    det = ms.detect_survey(survey, tmp_path / "det", see=lambda name, _n: name.startswith("S002_"))
    result = triangulate_e57(det, survey.ds, tmp_path / "out")
    assert sorted(p.name for p in result.published.directory.iterdir()) == ["tags.json"]
    assert {t.status for t in result.record.tags} == {"rejected"} and result.record.outputs == []


def test_a_ranking_word_in_a_console_template_is_a_bug(survey, tmp_path, monkeypatch):
    """P10-T120: a fixed console template holding 'best' raises AssertionError (a bug)."""
    monkeypatch.setitem(e57pose.TEMPLATES, "pose", "  pose source: the best dataset {dataset_id}")
    with pytest.raises(AssertionError, match="best"):
        triangulate_e57(survey.det, survey.ds, tmp_path / "out")


def test_t118_an_exception_while_publishing_leaves_nothing(survey, tmp_path, monkeypatch):
    """P10-T118 (a) for the E57 form: an exception after the first CSV leaves nothing."""

    def failing(*a, **kw):
        def boom(name):
            raise RuntimeError(f"injected after {name}")

        return real_publish_set(*a, **kw, _after_member=boom)

    monkeypatch.setattr(tagset_mod, "publish_set", failing)
    with pytest.raises(RuntimeError, match=r"injected after targets_TLS_GLOBAL\.csv"):
        triangulate_e57(survey.det, survey.ds, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_t118_a_killed_run_leaves_an_incomplete_set_that_is_named_not_deleted(survey, tmp_path):
    """P10-T118 (b) for the E57 form: a process killed before the record leaves the CSVs without
    it; a consumer reports 미완료, the same run again is refused naming it, nothing deletes it. A
    ``det_`` directory without its record is refused the same way."""
    out = tmp_path / "out"
    child = textwrap.dedent(
        f"""
        import os
        from minegs.core.publish import publish_set
        from minegs.tags import e57pose, tagset

        tagset.publish_set = lambda *a, **kw: publish_set(
            *a, **kw, _before_rehash=lambda: os._exit(9)
        )
        e57pose.triangulate_e57({str(survey.det)!r}, {str(survey.ds)!r}, {str(out)!r})
        """
    )
    done = subprocess.run(
        [sys.executable, "-c", child], capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "PYTHONPATH": str(REPO)}, check=False,
    )  # fmt: skip
    assert done.returncode == 9, done.stdout + done.stderr
    left = only_set(out)
    assert sorted(p.name for p in left.iterdir()) == [n for n in TLS_CSV if n != "tags.json"]
    with pytest.raises(ContractError, match="미완료"):
        load_tagset(left)
    with pytest.raises(ContractError, match=r"incomplete \(미완료\)"):
        triangulate_e57(survey.det, survey.ds, out)
    assert left.is_dir()
    unfinished = tmp_path / "det" / survey.det.name
    unfinished.mkdir(parents=True)
    refused(unfinished, survey.ds, tmp_path / "out2", "미완료", "tag_detections.json")


@pytest.mark.parametrize(
    "which", ["tag_detections.json", "manifest.json", "build_config.json", "points3D.txt", "image"]
)
def test_t119_an_input_changed_before_publication_is_refused(survey, tmp_path, monkeypatch, which):
    """P10-T119 for the E57 form: the detections, a dataset file, the sparse model or an image
    changed between its reading and the publication is exit 2 and nothing is published."""
    det, ds = private(survey, tmp_path / "a")
    target = {
        "tag_detections.json": det / "tag_detections.json",
        "points3D.txt": ds / "sparse" / "0" / "points3D.txt",
        "image": next((ds / "images").iterdir()),
    }.get(which, ds / which)

    def editing(*a, **kw):
        def edit():
            with open(target, "ab") as fh:
                fh.write(b"\n")

        return real_publish_set(*a, **kw, _before_rehash=edit)

    monkeypatch.setattr(tagset_mod, "publish_set", editing)
    with pytest.raises(ContractError, match="changed after it was read"):
        triangulate_e57(det, ds, tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("how", sorted(set(codes.DAMAGE) - {"line-doubled"}))
@pytest.mark.parametrize("target", ["manifest.json", "build_config.json", "images.txt"])
def test_t124_a_damaged_dataset_is_refused(survey, tmp_path, target, how):
    """P10-T124: each dataset file, damaged, is a ContractError (exit 2) and nothing is written. The
    tags are detected again where the damaged dataset still is one, so the damage reaches the
    reader."""
    _, ds = private(survey, tmp_path / "a")
    path = ds / "sparse" / "0" / target if target == "images.txt" else ds / target
    intact = path.read_bytes()
    codes._damage(path, how)
    assert not path.exists() or path.read_bytes() != intact, "premise: the damage changes the file"
    if target == "images.txt" and how == "first-line-dropped":
        assert triangulate_e57(survey.det, ds, tmp_path / "out").record.outputs, "a comment line"
        return
    det = survey.det
    with contextlib.suppress(ContractError, ValueError, OSError):
        det = ms.detect_survey(survey, tmp_path / "det", ds=ds)
    refused(det, ds, tmp_path / "out")


def test_t124_an_unreadable_or_missing_input_is_refused(survey, tmp_path, monkeypatch):
    """P10-T124: an input that cannot be read or is not there is a ContractError naming it."""
    out = tmp_path / "out"
    refused(tmp_path / "no", survey.ds, out, "DET_DIR", "is not a directory")
    refused(survey.det, tmp_path / "no", out, "DATASET_DIR", "is not a directory")
    refused(survey.det, survey.det, out, "DATASET_DIR", "neither a Phase 3 frame set")
    with monkeypatch.context() as m:
        codes._deny(m, survey.ds / "sparse" / "0" / "images.txt", "open")
        refused(survey.det, survey.ds, out, "cannot be read", "images.txt")


def test_detect_reads_the_dataset_the_triangulation_reads(survey, tmp_path):
    """One reader for both commands: the ``images_sha256`` and capture groups of the detections are
    those of ``open_dataset``; a detection record that says otherwise is refused."""
    det, ds = private(survey, tmp_path / "a")
    rec = load_detections(det).record
    assert {im.centre_group for im in rec.images} == {f"S{i:03d}" for i in range(5)}

    def regroup(data) -> None:
        data["images"][0]["centre_group"] = "S004"

    ms.edit_json(det / "tag_detections.json", regroup)
    refused(det, ds, tmp_path / "out", "its images are not those of dataset")
    fresh = detect_tags(
        ds, tmp_path / "det2", family="tag36h11", backend=ps.StubBackend("none")
    ).record
    assert fresh.source.images_sha256 == rec.source.images_sha256
