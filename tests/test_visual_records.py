"""Phase 9 V1 (WP1a): ``VisualRunRecord`` (§4.2), ``check_visual`` and the model PLY helpers.

docs/PHASE9_CONTRACT.md: V-T21 (schema part), V-T20 and V-T22 (hand-built tree parts; the
run-level parts come with the training gate). Every tree here is built by hand
(``tests/visual_fakes.py``); no pipeline runs.
"""

from __future__ import annotations

import copy
import errno
import io
import json
import os
import shutil
from pathlib import Path

import numpy as np
import pytest
from minegs.core.errors import ContractError
from minegs.core.pointcloud import read_ply
from minegs.ingest.common.colmap_io import read_model_binary
from minegs.train.backends.gsplat import PINNED_GSPLAT, UPSTREAM_TRAINER_SHA256
from minegs.visual import records
from minegs.visual.model_ply import (
    SFM_INTERNAL_COMMENT,
    is_ply_file,
    label_sfm_internal,
    require_sfm_internal_ply,
)
from minegs.visual.records import (
    VISUAL_FILE,
    VisualRunRecord,
    check_visual,
    check_visual_tree,
    find_visual_runs,
)
from minegs.visual.up_axis import rotation_to_z
from minegs.viz.gaussians import load_gaussians
from minegs.viz.wording import VISUAL_RUN_PURPOSE
from pydantic import BaseModel, ValidationError

from visual_fakes import (
    VISUAL_ID,
    minimal_visual_tree,
    resave_record,
    tiny_model,
    upstream_ply_bytes,
    write_upstream_ply,
)

ASCII_XYZ = (
    "format ascii 1.0\nelement vertex 1\nproperty float x\nproperty float y\n"
    "property float z\nend_header\n0 0 0\n"
)


@pytest.fixture
def run_dir(tmp_path: Path) -> Path:
    return minimal_visual_tree(tmp_path / "visual")


def _record_dict(run_dir: Path) -> dict:
    return json.loads((run_dir / VISUAL_FILE).read_text(encoding="utf-8"))


def _video360(d: dict) -> dict:
    """The same record as a video360 run (every optional block filled), still consistent."""
    d = copy.deepcopy(d)
    d["source"].update(
        kind="video360",
        pano_convention={
            "az_sign": -1,
            "el_flip": False,
            "az_offset_deg": 180.0,
            "source": "theta preset v1 (unverified)",
            "vendor": "RICOH THETA",
        },
        camera_preset="theta",
        preset_status="unverified",
        projection_evidence="absent",
    )
    d["sfm"]["rig_frames"] = {"frame_count": 3, "max_frame_size": 8}
    d["trainer_input"].update(
        data_factor=1,
        downscale={"mode": "none", "rule": None, "folder": None},
        crop_intrinsics_drift=[
            {
                "camera_id": 1,
                "record_K": [600.0, 600.0, 600.0, 600.0],
                "model_K": [600.0, 600.0, 600.0, 600.0],
            }
        ],
    )
    d["trainer"]["profile"]["data_factor"] = 1
    return d


def _ascii_ply(first_line: bytes, comments: tuple[bytes, ...] = (), eol: bytes = b"\n") -> bytes:
    lines = [first_line.rstrip(b"\n")]
    body = ASCII_XYZ.encode().split(b"\n")
    lines.append(body[0])  # format
    lines += list(comments)
    lines += body[1:-1]
    return eol.join(lines) + eol


# ---------------------------------------------------------------- V-T21: the schema


def test_vt21_the_saved_record_always_holds_metric_false_and_its_frame_and_unit(run_dir):
    d = _record_dict(run_dir)
    assert "metric" in d and d["metric"] is False
    assert d["frame"] == "SFM_INTERNAL"
    assert d["unit"] == "arbitrary"
    assert d["purpose"] == VISUAL_RUN_PURPOSE
    assert d["claims"] == []
    assert d["schema_version"] == "1.0"
    # built without naming them, the dump still writes all four constants
    rec = VisualRunRecord.load(run_dir / VISUAL_FILE)
    built = VisualRunRecord(
        **{k: v for k, v in d.items() if k not in {"metric", "frame", "unit", "purpose"}}
    )
    dumped = json.loads(built.model_dump_json())
    assert dumped["metric"] is False and dumped["frame"] == "SFM_INTERNAL"
    assert dumped == rec.model_dump(mode="json")


@pytest.mark.parametrize(
    "key, value",
    [
        ("metric", True),
        ("metric", "false"),
        ("metric", None),
        ("frame", "LOCAL_METRIC"),
        ("frame", "TLS_GLOBAL"),
        ("unit", "m"),
        ("purpose", "visual only"),
        ("claims", ["a reconstruction"]),
        ("schema_version", "2.0"),
    ],
)
def test_vt21_a_record_that_says_otherwise_does_not_load(run_dir, key, value):
    d = _record_dict(run_dir)
    d[key] = value
    with pytest.raises((ValidationError, ContractError)):
        VisualRunRecord.from_dict(d)
    (run_dir / VISUAL_FILE).write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(ContractError):
        VisualRunRecord.load(run_dir / VISUAL_FILE)
    with pytest.raises(ContractError):
        check_visual(run_dir)


def _model_blocks(obj: BaseModel, at: tuple = ()):
    yield at, type(obj)
    for name in type(obj).model_fields:
        v = getattr(obj, name)
        if isinstance(v, BaseModel):
            yield from _model_blocks(v, (*at, name))
        elif isinstance(v, list) and v and isinstance(v[0], BaseModel):
            yield from _model_blocks(v[0], (*at, name, 0))


def test_vt21_every_nested_block_refuses_an_unknown_key(run_dir):
    full = _video360(_record_dict(run_dir))  # every optional block filled
    blocks = dict(_model_blocks(VisualRunRecord.from_dict(full)))
    # every block class this module defines is reached (so none is left out of the check)
    defined = {
        c
        for c in vars(records).values()
        if isinstance(c, type)
        and issubclass(c, BaseModel)
        and c.__module__ == records.__name__
        and not c.__name__.startswith("_")
    }
    assert defined <= set(blocks.values()), defined - set(blocks.values())
    for at, cls in blocks.items():
        assert cls.model_config.get("extra") == "forbid", cls
        d = copy.deepcopy(full)
        node = d
        for k in at:
            node = node[k]
        node["unexpected"] = 1
        with pytest.raises(ValidationError) as e:
            VisualRunRecord.from_dict(d)
        assert any(err["type"] == "extra_forbidden" for err in e.value.errors()), at


def _set(d: dict, path: str, value) -> dict:
    d = copy.deepcopy(d)
    *head, last = path.split(".")
    node = d
    for k in head:
        node = node[int(k)] if isinstance(node, list) else node[k]
    node[last] = value
    return d


INCONSISTENT = [
    ("visual_id", "visual_x"),
    ("model.path", "model/other.ply"),
    ("model.frame_comment", "LOCAL_METRIC"),
    ("provenance.parent_ids", ["sfm_20261216_222222", "frameset_20261216_111111"]),
    ("provenance.source_assets.0.path", "/work/cameras.bin"),
    ("provenance.source_assets.0.path", "C:\\work\\cameras.bin"),
    ("provenance.source_assets.0.path", "../cameras.bin"),
    ("trainer.profile.data_factor", 2),
    ("trainer_input.sparse_txt_model_sha256", "e" * 64),
    ("trainer_input.sparse_bin_sha256", {"cameras.bin": "1", "images.bin": "2"}),
    (
        "trainer_input.sparse_bin_sha256",
        {"cameras.bin": "1", "images.bin": "2", "points3D.bin": "3", "x.bin": "4"},
    ),
    ("trainer_input.downscale", {"mode": "none", "rule": None, "folder": None}),
    ("trainer_input.downscale.factor", 2),
    ("trainer_input.data_factor", 3),
    ("trainer_input.sparse_source", "copied_bin"),
    ("trainer_input.cameras_as_read", []),
    ("execution.real_training_execution", True),
    ("execution.exit_code", 1),
    ("execution.runner", "python"),
    ("display.up_axis_rotation", [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, -1.0]]),
    ("display.up_axis_rotation", [[2.0, 0.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 2.0]]),
    ("display.up_axis_rotation", [[1.0, 0.0], [0.0, 1.0]]),
    ("display.applied_to_model_file", True),
    (
        "trainer.argv",
        ["python", "<upstream_trainer>", "--data_dir", "trainer_input", "--result_dir", "trainer"],
    ),
    (
        "trainer.argv",
        [
            "<python>",
            "<upstream_trainer>",
            "--data_dir",
            "/work/trainer_input",
            "--result_dir",
            "trainer",
        ],
    ),
    ("trainer.argv", ["<python>", "<upstream_trainer>", "--data_dir", "trainer_input"]),
    (
        "trainer.argv",
        [
            "<python>",
            "<upstream_trainer>",
            "--data_dir",
            "trainer_input",
            "--result_dir",
            "trainer",
            "--x",
            "/abs",
        ],
    ),
    ("trainer.viewer_disabled", False),
    ("trainer.normalize_world_space", True),
    ("trainer.masks_used_by_trainer", True),
    ("trainer.config_matches_request", False),
    ("trainer.preset", "mcmc"),
    ("trainer.upstream", "other trainer"),
    ("trainer.interpreter.route", "docker"),
    ("source.camera_preset", "theta"),
    ("source.preset_status", "unverified"),
    ("source.projection_evidence", "absent"),
    ("source.source_tree_sha256", "f" * 64),
    ("sfm.rig_frames", {"frame_count": 3, "max_frame_size": 8}),
    ("sfm.points", 0),
]


@pytest.mark.parametrize("path, value", INCONSISTENT, ids=[p for p, _ in INCONSISTENT])
def test_record_refuses_inconsistent_or_unrecordable_values(run_dir, path, value):
    with pytest.raises(ValidationError):
        VisualRunRecord.from_dict(_set(_record_dict(run_dir), path, value))


def test_record_cross_checks_accept_what_they_should(run_dir):
    """The checks are not stricter than the contract: a video360 record with every 360 block,
    and a real native run (AD-9's one case) both load."""
    d = _video360(_record_dict(run_dir))
    VisualRunRecord.from_dict(d)
    real = _set(_record_dict(run_dir), "execution.real_training_execution", True)
    real["execution"].update(runner="native", torch_cuda_available=True, gpu_model="GPU 0")
    real["trainer"].update(
        gsplat_version=PINNED_GSPLAT, upstream_trainer_sha256=UPSTREAM_TRAINER_SHA256
    )
    assert VisualRunRecord.from_dict(real).execution.real_training_execution is True
    for flip in (
        ("execution.torch_cuda_available", False),
        ("trainer.gsplat_version", "1.5.2"),
        ("trainer.upstream_trainer_sha256", "0" * 64),
    ):
        with pytest.raises(ValidationError):
            VisualRunRecord.from_dict(_set(real, *flip))


# ---------------------------------------------------------------- check_visual


def test_check_visual_accepts_the_hand_built_tree(run_dir):
    rec = check_visual(run_dir)
    assert rec.visual_id == VISUAL_ID
    model = run_dir / rec.model.path
    assert read_ply(model).frame == "SFM_INTERNAL"
    gs = load_gaussians(model)
    assert gs.frame == "SFM_INTERNAL" and len(gs) == rec.model.gaussian_count
    np.testing.assert_allclose(gs.xyz, tiny_model().points_xyz(), atol=1e-5)
    assert read_model_binary(run_dir / "trainer_input/sparse/0").points3D


PLANTED = [
    ("trainer/ply/x.ply.raw", upstream_ply_bytes(np.zeros((4, 3)))),
    ("renders/notes.txt", _ascii_ply(b" ply")),
    ("stats/blob.bin", _ascii_ply(b"ply\r", eol=b"\r\n")),
    ("log/train.log.1", _ascii_ply(b"\tply ")),
    ("trainer/ckpts/no_extension", _ascii_ply(b"ply")),
]


@pytest.mark.parametrize("rel, data", PLANTED, ids=[r for r, _ in PLANTED])
def test_vt20_the_tree_walk_refuses_an_unlabelled_ply_whatever_its_name(run_dir, rel, data):
    p = run_dir / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    # premise: the reader every evaluation command uses reads it, as UNKNOWN (no frame comment)
    assert read_ply(p).frame == "UNKNOWN" and len(read_ply(p)) >= 1
    with pytest.raises(ContractError, match="without the line") as e:
        check_visual(run_dir)
    assert p.name in str(e.value)


def test_vt20_the_frame_is_read_the_way_read_ply_reads_it(run_dir):
    p = run_dir / "trainer" / "extra.ply"
    # the label line, then a later frame comment: read_ply's last one wins
    p.write_bytes(_ascii_ply(b"ply", (SFM_INTERNAL_COMMENT, b"comment x frame=TLS_GLOBAL")))
    assert read_ply(p).frame == "TLS_GLOBAL"
    with pytest.raises(ContractError, match="reads it as frame TLS_GLOBAL"):
        check_visual(run_dir)
    # SFM_INTERNAL by read_ply's rule but not the visual path's line: refused too
    p.write_bytes(_ascii_ply(b"ply", (b"comment x frame=SFM_INTERNAL",)))
    assert read_ply(p).frame == "SFM_INTERNAL"
    with pytest.raises(ContractError, match="without the line"):
        check_visual(run_dir)
    # labelled exactly as the visual path labels: an extra PLY is fine
    p.write_bytes(_ascii_ply(b"ply", (SFM_INTERNAL_COMMENT,)))
    check_visual(run_dir)


def test_vt22_a_partial_directory_is_never_a_result(run_dir):
    rec = VisualRunRecord.load(run_dir / VISUAL_FILE)
    partial = run_dir.with_name(run_dir.name + ".partial")
    run_dir.rename(partial)
    with pytest.raises(ContractError, match=r"\.partial directory is an unfinished write"):
        check_visual(partial)
    check_visual_tree(partial, rec)  # the gate's own pre-rename check: the name is the refusal
    # a crash before visual.json, renamed to a final-looking name: no record, no result
    (partial / VISUAL_FILE).unlink()
    final_looking = partial.with_name(VISUAL_ID)
    partial.rename(final_looking)
    with pytest.raises(ContractError, match=r"not a visual run \(no visual.json\)"):
        check_visual(final_looking)


@pytest.mark.parametrize("content", [None, b"", b"{", b"[]", b"not json"])
def test_check_visual_refuses_a_missing_or_unreadable_record(run_dir, content):
    path = run_dir / VISUAL_FILE
    if content is None:
        path.unlink()
    else:
        path.write_bytes(content)
    with pytest.raises(ContractError):
        check_visual(run_dir)


def test_check_visual_refuses_a_truncated_record(run_dir):
    path = run_dir / VISUAL_FILE
    data = path.read_bytes()
    path.write_bytes(data[: len(data) // 2])
    with pytest.raises(ContractError, match="not readable"):
        check_visual(run_dir)


def test_check_visual_refuses_a_model_that_is_not_the_recorded_one(run_dir):
    model = run_dir / "model" / f"{VISUAL_ID}.ply"
    data = bytearray(model.read_bytes())
    data[-1] ^= 0xFF  # same size, other bytes
    model.write_bytes(bytes(data))
    with pytest.raises(ContractError, match="sha256"):
        check_visual(run_dir)
    model.write_bytes(bytes(data[:-1]))
    with pytest.raises(ContractError, match="bytes"):
        check_visual(run_dir)
    model.unlink()
    with pytest.raises(ContractError, match="missing"):
        check_visual(run_dir)


def test_check_visual_refuses_a_wrong_frame_label(run_dir):
    model = run_dir / "model" / f"{VISUAL_ID}.ply"
    data = model.read_bytes()
    assert data.count(b"frame=SFM_INTERNAL") == 1
    model.write_bytes(data.replace(b"frame=SFM_INTERNAL", b"frame=LOCAL_METRIC"))
    resave_record(run_dir)  # the record agrees with the file; the label does not
    assert read_ply(model).frame == "LOCAL_METRIC"
    with pytest.raises(ContractError, match="without the line"):
        check_visual(run_dir)


@pytest.mark.parametrize(
    "kwargs, phrase",
    [
        ({"zero_quat": True}, "zero quaternion"),
        ({"drop": ("rot_0", "rot_1", "rot_2", "rot_3")}, "missing properties"),
    ],
)
def test_check_visual_refuses_a_gaussian_property_violation(run_dir, tmp_path, kwargs, phrase):
    model = run_dir / "model" / f"{VISUAL_ID}.ply"
    raw = write_upstream_ply(tmp_path / "raw.ply", tiny_model().points_xyz(), **kwargs)
    model.unlink()
    label_sfm_internal(raw, model)
    resave_record(run_dir)
    with pytest.raises(ContractError, match=phrase):
        check_visual(run_dir)


@pytest.mark.parametrize("field, value", [("gaussian_count", 61), ("sh_degree", 0)])
def test_check_visual_refuses_a_count_or_degree_the_record_does_not_state(run_dir, field, value):
    resave_record(run_dir, model={field: value})
    with pytest.raises(ContractError, match="but the record says"):
        check_visual(run_dir)


def test_check_visual_refuses_a_changed_trainer_input_bin(run_dir):
    cams = run_dir / "trainer_input/sparse/0/cameras.bin"
    original = cams.read_bytes()
    data = bytearray(original)
    data[-1] ^= 0x01
    cams.write_bytes(bytes(data))
    with pytest.raises(ContractError, match=r"cameras\.bin"):
        check_visual(run_dir)
    cams.write_bytes(original)
    check_visual(run_dir)
    (run_dir / "trainer_input/sparse/0/images.bin").unlink()
    with pytest.raises(ContractError, match=r"images\.bin"):
        check_visual(run_dir)


def test_check_visual_refuses_a_directory_symlink_or_a_special_file(run_dir, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "cloud.bin").write_bytes(upstream_ply_bytes(np.zeros((2, 3))))
    link = run_dir / "trainer" / "linked"
    os.symlink(outside, link, target_is_directory=True)
    with pytest.raises(ContractError, match="directory symlink"):
        check_visual(run_dir)
    link.unlink()
    check_visual(run_dir)
    os.mkfifo(run_dir / "trainer" / "pipe")
    with pytest.raises(ContractError, match="not a regular file"):
        check_visual(run_dir)


def test_find_visual_runs_lists_only_run_directories_that_pass(tmp_path):
    out = tmp_path / "visual"
    good = minimal_visual_tree(out)
    other = minimal_visual_tree(out, visual_id="visual_20261216_00ff00")
    (out / "visual_20261216_dddddd.failed.log").write_text("trainer exit 1\n", encoding="utf-8")
    (out / ".minegs-write.lock").write_bytes(b"")
    shutil.copytree(good, out / "visual_20261216_eeeeee.partial")
    (out / "visual_20261216_cccccc").mkdir()  # no visual.json
    damaged = out / "visual_20261216_bbbbbb"
    shutil.copytree(good, damaged)
    (damaged / "trainer_input/sparse/0/points3D.bin").write_bytes(b"\x00")
    found = find_visual_runs(out)
    assert [p for _, p in found] == sorted([good, other])
    assert [r.visual_id for r, _ in found] == [p.name for _, p in found]
    for not_a_run in (
        out / "visual_20261216_dddddd.failed.log",
        out / "visual_20261216_eeeeee.partial",
        out / "visual_20261216_cccccc",
        damaged,
    ):
        with pytest.raises(ContractError):
            check_visual(not_a_run)
    assert find_visual_runs(tmp_path / "absent") == []


# ---------------------------------------------------------------- the model PLY helpers

NAMED_HEADS = {
    b"ply\n": True,
    b" ply\n": True,
    b"ply\r\r\n": True,
    b"\tply \n": True,
    b"ply": True,
    b"\x0bply\x0c\n": True,
    b"plyx\n": False,
    b"\nply\n": False,
    b"PLY\n": False,
    b"p ly\n": False,
    b"pl": False,
    b"": False,
    b"\x00ply\n": False,
    b"ply\x00\n": False,
    b"ply\nformat ascii 1.0\n": True,
}


def _read_ply_first_line_test(head: bytes) -> bool:
    """``core/pointcloud.read_ply``'s own predicate, literally."""
    return io.BytesIO(head).readline().strip() == b"ply"


def test_is_ply_file_is_read_plys_first_line_test(tmp_path):
    heads = dict(NAMED_HEADS)
    for b in range(256):
        c = bytes((b,))
        for head in (c + b"ply\n", b"ply" + c + b"\n", b"ply" + c, c, c + c + b"ply" + c + c):
            heads.setdefault(head, _read_ply_first_line_test(head))
    for i, (head, expected) in enumerate(heads.items()):
        assert _read_ply_first_line_test(head) == expected, head  # the table itself
        p = tmp_path / f"h{i:04d}"
        p.write_bytes(head + (b"\xff" * 300 if b"\n" in head else b""))
        assert is_ply_file(p) == expected, head
    # a long payload after the first line is never read for the answer
    big = tmp_path / "big.bin"
    big.write_bytes(b"ply\n" + bytes(range(256)) * 4096)
    assert is_ply_file(big) is True


def test_label_sfm_internal_adds_one_line_and_keeps_the_payload(tmp_path):
    xyz = tiny_model().points_xyz()
    src = write_upstream_ply(tmp_path / "point_cloud_6999.ply", xyz)
    dst = tmp_path / "model" / "m.ply"
    label_sfm_internal(src, dst)
    s, d = src.read_bytes(), dst.read_bytes()
    s_head = s[: s.index(b"end_header\n")].split(b"\n")
    d_head = d[: d.index(b"end_header\n")].split(b"\n")
    assert d_head == [*s_head[:2], SFM_INTERNAL_COMMENT, *s_head[2:]]
    assert len(d) == len(s) + len(SFM_INTERNAL_COMMENT) + 1
    assert read_ply(src).frame == "UNKNOWN" and read_ply(dst).frame == "SFM_INTERNAL"
    gs_src, gs_dst = load_gaussians(src), load_gaussians(dst)
    assert gs_dst.payload_sha256 == gs_src.payload_sha256
    assert gs_dst.frame == "SFM_INTERNAL"
    np.testing.assert_array_equal(gs_dst.xyz, gs_src.xyz)
    require_sfm_internal_ply(dst)
    with pytest.raises(ContractError, match="without the line"):
        require_sfm_internal_ply(src)


def test_label_sfm_internal_refuses_anything_but_an_unlabelled_ply(tmp_path):
    src = write_upstream_ply(tmp_path / "raw.ply", np.zeros((3, 3)))
    labelled = tmp_path / "labelled.ply"
    label_sfm_internal(src, labelled)
    with pytest.raises(ContractError, match="already names a frame"):
        label_sfm_internal(labelled, tmp_path / "again.ply")
    other = tmp_path / "other.ply"
    other.write_bytes(_ascii_ply(b"ply", (b"comment tool frame=TLS_GLOBAL",)))
    with pytest.raises(ContractError, match="already names a frame"):
        label_sfm_internal(other, tmp_path / "o.ply")
    no_format = tmp_path / "no_format.ply"
    no_format.write_bytes(b"ply\nelement vertex 0\nproperty float x\nend_header\n")
    with pytest.raises(ContractError, match="no format line"):
        label_sfm_internal(no_format, tmp_path / "nf.ply")
    not_ply = tmp_path / "img.png"
    not_ply.write_bytes(b"\x89PNG\r\n\x1a\n")
    with pytest.raises(ContractError, match="not a PLY"):
        label_sfm_internal(not_ply, tmp_path / "np.ply")
    truncated = tmp_path / "trunc.ply"
    truncated.write_bytes(b"ply\nformat binary_little_endian 1.0\nelement vertex 1\n")
    with pytest.raises(ContractError, match="truncated"):
        label_sfm_internal(truncated, tmp_path / "t.ply")
    before = labelled.read_bytes()
    with pytest.raises(ContractError, match="already exists"):
        label_sfm_internal(src, labelled)
    assert labelled.read_bytes() == before
    assert not any(
        (tmp_path / n).exists() for n in ("again.ply", "o.ply", "nf.ply", "np.ply", "t.ply")
    )


def test_require_sfm_internal_ply_refuses_a_file_read_ply_cannot_read(tmp_path):
    p = tmp_path / "odd.ply"
    p.write_bytes(
        b"ply\nformat ascii 1.0\n" + SFM_INTERNAL_COMMENT + b"\nelement vertex 1\n"
        b"property float128 x\nend_header\n0\n"
    )
    with pytest.raises(ContractError, match="not readable as a PLY"):
        require_sfm_internal_ply(p)


# ---------------------------------------------------------------- review fixes (WP1-2 review)


@pytest.mark.parametrize("key", ["schema_version", "metric", "frame", "unit", "purpose", "claims"])
def test_vt21_a_file_without_a_defaulted_key_does_not_load(run_dir, key):
    """§5.1 3, AD-2: the defaults serve keyword construction only. A ``visual.json`` that has
    lost ``metric`` (or another constant) is not read as if it still said it."""
    original = _record_dict(run_dir)
    d = copy.deepcopy(original)
    del d[key]
    with pytest.raises(ContractError, match=f"does not carry {key}"):
        VisualRunRecord.from_dict(d)
    (run_dir / VISUAL_FILE).write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(ContractError, match=f"does not carry {key}"):
        check_visual(run_dir)
    # keyword construction (the training gate's) still fills it, and the dump writes it
    assert json.loads(VisualRunRecord(**d).model_dump_json()) == original


#: Values equal to the recorded constant in Python (``0 == False``, ``4.0 == 4``) but not of its
#: JSON type; pydantic's lax Literal and bool would read each as the constant.
NOT_THE_JSON_TYPE = [
    ("metric", 0),
    ("metric", 0.0),
    ("execution.exit_code", 0.0),
    ("execution.exit_code", False),
    ("execution.real_training_execution", 0),
    ("execution.real_training_execution", "false"),
    ("execution.torch_cuda_available", 0),
    ("trainer.config_matches_request", 1),
    ("trainer.viewer_disabled", 1.0),
    ("trainer.normalize_world_space", 0),
    ("trainer.masks_used_by_trainer", 0),
    ("trainer.profile.data_factor", 4.0),
    ("trainer_input.data_factor", 4.0),
    ("model.sh_degree", 3.0),
    ("display.applied_to_model_file", 0),
    ("source.extraction.real_execution", 0),
    ("sfm.real_sfm_execution", "false"),
    ("sfm.options.fix_intrinsics", 0),
]


@pytest.mark.parametrize(
    "path, value", NOT_THE_JSON_TYPE, ids=[f"{p}={v!r}" for p, v in NOT_THE_JSON_TYPE]
)
def test_vt21_a_constant_is_read_with_its_own_json_type(run_dir, path, value):
    d = _set(_record_dict(run_dir), path, value)
    with pytest.raises(ValidationError, match="as written"):
        VisualRunRecord.from_dict(d)
    (run_dir / VISUAL_FILE).write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(ContractError, match="as written"):
        check_visual(run_dir)


def test_vt21_a_bool_of_a_360_convention_is_read_with_its_own_json_type(run_dir):
    d = _video360(_record_dict(run_dir))
    VisualRunRecord.from_dict(d)
    with pytest.raises(ValidationError, match="as written"):
        VisualRunRecord.from_dict(_set(d, "source.pano_convention.el_flip", 0))


def _real_native(run_dir: Path) -> dict:
    """AD-9's one case of a real training record (as in the cross-check test above)."""
    real = _set(_record_dict(run_dir), "execution.real_training_execution", True)
    real["execution"].update(runner="native", torch_cuda_available=True, gpu_model="GPU 0")
    real["trainer"].update(
        gsplat_version=PINNED_GSPLAT, upstream_trainer_sha256=UPSTREAM_TRAINER_SHA256
    )
    return real


def _theta_on(d: dict, kind: str, *, convention: bool) -> dict:
    d = copy.deepcopy(d)
    pano = _video360(d)["source"]["pano_convention"] if convention else None
    d["source"].update(
        kind=kind, camera_preset="theta", preset_status="unverified", pano_convention=pano
    )
    return d


def _factor(d: dict, kind: str, f: int) -> dict:
    d = copy.deepcopy(d)
    d["source"]["kind"] = kind
    d["trainer_input"]["data_factor"] = f
    d["trainer"]["profile"]["data_factor"] = f
    d["trainer_input"]["downscale"] = (
        {"mode": "none", "rule": None, "folder": None}
        if f == 1
        else {"mode": "minegs_png", "rule": "PIL BICUBIC", "folder": f"images_{f}", "factor": f}
    )
    return d


def _display(d: dict, rotation, mean_up) -> dict:
    d = copy.deepcopy(d)
    d["display"]["up_axis_rotation"] = rotation
    d["display"]["inputs"]["mean_up"] = mean_up
    return d


I3 = np.eye(3).tolist()
#: Each case differs from an accepted record by one rule's subject only, and the refusal names
#: that rule: removing any one of these validators lets its case load.
ONE_RULE = {
    "theta on kind video": (
        lambda d: _theta_on(d, "video", convention=True),
        "needs kind video360 and a pano_convention",
    ),
    "theta on video360 without a convention": (
        lambda d: _theta_on(_video360(d), "video360", convention=False),
        "needs kind video360 and a pano_convention",
    ),
    "crop drift on kind video": (
        lambda d: _set(
            d,
            "trainer_input.crop_intrinsics_drift",
            _video360(d)["trainer_input"]["crop_intrinsics_drift"],
        ),
        "recorded for video360 only",
    ),
    "downscale without a rule": (
        lambda d: _set(d, "trainer_input.downscale.rule", None),
        "names its rule and folder",
    ),
    "downscale without a folder": (
        lambda d: _set(d, "trainer_input.downscale.folder", None),
        "names its rule and folder",
    ),
    "video360 at data_factor 4": (
        lambda d: _factor(_video360(d), "video360", 4),
        "not allowed for kind video360",
    ),
    "image_set at data_factor 1": (
        lambda d: _factor(d, "image_set", 1),
        "not allowed for kind image_set",
    ),
    "video at data_factor 1": (lambda d: _factor(d, "video", 1), "not allowed for kind video"),
    "mean_up longer than a mean of unit vectors": (
        lambda d: _display(d, I3, [0.0, 0.0, 3.0]),
        "norm in",
    ),
    "mean_up zero": (lambda d: _display(d, I3, [0.0, 0.0, 0.0]), "norm in"),
    "mean_up not finite": (lambda d: _display(d, I3, [0.0, float("nan"), 1.0]), "norm in"),
    "rotation that does not take mean_up to +z": (
        lambda d: _display(d, I3, [0.6, 0.0, 0.8]),
        "does not take inputs.mean_up to",
    ),
}


@pytest.mark.parametrize("case", list(ONE_RULE))
def test_record_refuses_each_cross_field_rule_on_its_own(run_dir, case):
    build, phrase = ONE_RULE[case]
    with pytest.raises(ValidationError, match=phrase):
        VisualRunRecord.from_dict(build(_record_dict(run_dir)))


def test_record_cross_field_rules_accept_what_they_should(run_dir):
    """The controls for ``ONE_RULE``: the same edits within the rules load."""
    d = _record_dict(run_dir)
    assert d["display"]["inputs"]["mean_up"] == [0.0, 0.0, 1.0]  # three cameras with up +z
    VisualRunRecord.from_dict(_theta_on(_video360(d), "video360", convention=True))
    for kind, f in (("video", 2), ("video", 4), ("image_set", 2), ("image_set", 4)):
        VisualRunRecord.from_dict(_factor(d, kind, f))
    VisualRunRecord.from_dict(_factor(_video360(d), "video360", 1))
    up = np.array([0.36, -0.48, 0.6])  # norm 0.85: cameras that do not all agree
    VisualRunRecord.from_dict(_display(d, rotation_to_z(up / np.linalg.norm(up)).tolist(), up))
    VisualRunRecord.from_dict(_display(d, [[1.0, 0, 0], [0, -1.0, 0], [0, 0, -1.0]], [0, 0, -1.0]))


def test_ad9_a_substituted_runner_never_records_real_training(run_dir):
    """§5.3 8, AD-9: with the pinned trainer and gsplat on a CUDA device, the runner alone
    decides; a stand-in that says it trained for real does not load."""
    real = _real_native(run_dir)
    VisualRunRecord.from_dict(real)
    with pytest.raises(ValidationError, match="only for the native runner"):
        VisualRunRecord.from_dict(_set(real, "execution.runner", "substituted_stand_in_trainer"))


def test_vt22_a_partial_directory_is_refused_by_whatever_path_reaches_it(run_dir, monkeypatch):
    """AD-10: a crash after ``visual.json`` but before the rename leaves a complete-looking
    ``.partial``; ``.``, ``…/model/..`` or a symlink reach it as surely as its own name."""
    out = run_dir.parent
    partial = run_dir.with_name(run_dir.name + ".partial")
    run_dir.rename(partial)
    link = out / "latest"
    link.symlink_to(partial.name, target_is_directory=True)
    monkeypatch.chdir(partial)
    for given in (partial, ".", Path("."), f"{partial}/model/..", link, str(link)):
        with pytest.raises(ContractError, match=r"\.partial directory is an unfinished write"):
            check_visual(given)
    assert find_visual_runs(out) == []  # neither the .partial nor the alias is listed
    monkeypatch.chdir(out)
    partial.rename(run_dir)  # the same tree under its final name is a result
    assert check_visual(run_dir).visual_id == VISUAL_ID
    assert check_visual(f"{run_dir}/model/..").visual_id == VISUAL_ID


def test_a_directory_the_walk_cannot_list_is_refused_not_skipped(run_dir, monkeypatch):
    hidden = run_dir / "trainer" / "ply"
    hidden.mkdir()
    write_upstream_ply(hidden / "point_cloud_6999.ply", np.zeros((5, 3)))
    with pytest.raises(ContractError, match="without the line"):
        check_visual(run_dir)  # premise: listed, the unlabelled PLY is refused
    real_scandir = os.scandir

    def scandir(path="."):
        if os.path.realpath(path) == os.path.realpath(hidden):
            raise PermissionError(errno.EACCES, "Permission denied", os.fspath(path))
        return real_scandir(path)

    monkeypatch.setattr(os, "scandir", scandir)
    with pytest.raises(ContractError, match="cannot read the visual tree") as e:
        check_visual(run_dir)
    assert "Permission denied" in str(e.value)


def test_a_dangling_file_symlink_is_a_contract_error(run_dir):
    (run_dir / "trainer" / "point_cloud.ply").symlink_to(run_dir / "trainer" / "gone.ply")
    with pytest.raises(ContractError, match="cannot read the visual tree"):
        check_visual(run_dir)


@pytest.mark.parametrize(
    "rel",
    [
        "trainer_input/sparse/0/rigs.bin",
        "trainer_input/sparse/0/frames.bin",
        "trainer_input/sparse/0/cameras.txt",
        "trainer_input/sparse/1/cameras.bin",
        "trainer_input/sparse/points3D.bin",
    ],
)
def test_the_trainer_input_model_is_the_three_bins_and_nothing_else(run_dir, rel):
    """§5.3 4: ``rigs.bin``, ``frames.bin`` and ``*.txt`` never go into the trainer input, and
    it has one model directory."""
    p = run_dir / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"\x00" * 8)
    with pytest.raises(ContractError, match=r"where the trainer input holds exactly"):
        check_visual(run_dir)
    p.unlink()
    if p.parent.name == "1":
        p.parent.rmdir()
    check_visual(run_dir)


# ---------------------------------------------------------------- final review: unreadable records


def _unreadable(monkeypatch, target: Path, error: OSError) -> None:
    """``target`` raises ``error`` when read as text: ``chmod 000`` stops no read for root, so
    the EACCES of an ordinary user is given by hand."""
    real = Path.read_text

    def read_text(self, *args, **kwargs):
        if self == target:
            raise error
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)


@pytest.mark.parametrize(
    "how",
    ["eacces", "eio", "nested_arrays", "nested_objects"],
)
def test_a_visual_json_that_cannot_be_read_is_refused_and_skipped(tmp_path, monkeypatch, how):
    """§4.2, AD-14: ``check_visual`` refuses a run whose ``visual.json`` this process cannot
    read (EACCES, EIO) or that is nested too deeply for the JSON decoder, like any other damaged
    run: ``ContractError`` (2), never ``PermissionError`` or ``RecursionError`` (1); and
    ``find_visual_runs`` passes over it (final review)."""
    out = tmp_path / "visual"
    good = minimal_visual_tree(out)
    bad = minimal_visual_tree(out, visual_id="visual_20261216_00ff00")
    vj = bad / VISUAL_FILE
    if how == "eacces":
        _unreadable(monkeypatch, vj, PermissionError(errno.EACCES, "Permission denied", str(vj)))
        why = "PermissionError"
    elif how == "eio":
        _unreadable(monkeypatch, vj, OSError(errno.EIO, "Input/output error", str(vj)))
        why = "OSError"
    else:
        open_, close = ("[", "]") if how == "nested_arrays" else ('{"a":', "}")
        vj.write_text(open_ * 100_000 + "0" + close * 100_000, encoding="utf-8")
        why = "RecursionError"
    with pytest.raises(ContractError) as e:
        check_visual(bad)
    msg = " ".join(str(e.value).split())
    assert f"{bad}: cannot read {VISUAL_FILE} ({why}: " in msg
    assert [p for _, p in find_visual_runs(out)] == [good]
    check_visual(good)
