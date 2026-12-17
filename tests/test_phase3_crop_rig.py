"""Phase 3 360 crop names bind one panorama's crops into one COLMAP rig frame (P10-T21).

Phase 10 P10-14 (b) renamed the ring crops from ``<view>/<stem>_<view>.png`` to
``<view>/<view>_<stem>.png`` and the rig's ``image_prefix`` from ``<view>/`` to
``<view>/<view>_``. COLMAP 4 puts into one rig frame the images whose names are equal once
their own camera's prefix is removed. Under the old names that remainder still carried the
view, so every crop was a frame of size 1 and the rig constrained nothing. Under the new names
the remainder is the panorama's stem.

No COLMAP runs here: :func:`colmap_frames` applies COLMAP's grouping rule to exactly the rig
config and image list ``run_sfm`` hands the backend. The real reconstruction with these names
is Phase 10 M1a's G1-M1a-360-real.
"""

from __future__ import annotations

import json
import shutil
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.ingest.common.equirect import RingCropSpec
from minegs.ingest.common.geometry import PanoConvention
from minegs.ingest.video.build import build_frameset
from minegs.ingest.video.models import (
    FRAMESET_FILE,
    check_frameset,
    images_digest,
    load_frameset,
)
from minegs.ingest.video.rig import rig_config_from_crops, rig_config_json
from minegs.ingest.video.sfm.run import run_sfm
from PIL import Image
from typer.testing import CliRunner

N_YAW = 4
RING = RingCropSpec(n_yaw=N_YAW, fov_deg=90.0, width=32, height=32)
CONVENTION = PanoConvention(
    az_sign=1, el_flip=False, az_offset_deg=0.0, source="Configured", vendor="synthetic_360_rig"
)
VIEWS = [v.name for v in RING.crops()]


def colmap_frames(rig_config: list[dict], image_names: list[str]) -> tuple[dict, list[int]]:
    """COLMAP 4's rig frame grouping, without COLMAP.

    ``ApplyRigConfig`` (colmap:src/colmap/scene/rig.cc, the same at tags 4.0.0 and 4.0.4) keeps
    one frame map per rig config (:339-345). An image belongs to every camera whose
    ``image_prefix`` starts its name, and its frame name is the text after the *last*
    occurrence of that prefix (:349-351); the images of one rig with equal frame names form one
    frame. ``StringStartsWith`` is false for an empty prefix and ``StringGetAfter`` uses
    ``rfind`` (colmap:src/colmap/util/string.cc:257-260 and :237-247 at 4.0.4, :239-242 and
    :219-229 at 4.0.0). An image no camera matched gets a frame of its own (rig.cc:423-442), and
    COLMAP stops when a camera matches no image (rig.cc:384-385).

    Returns the frames, keyed ``(rig index, frame name)`` or ``(None, image name)`` for an
    image no camera matched, and, per camera, how many images it matched.
    """
    frames: dict[tuple, list[str]] = {}
    hits: list[int] = []
    matched: set[str] = set()
    for r, rig in enumerate(rig_config):
        cams = rig["cameras"]
        rig_hits = [0] * len(cams)
        rig_frames: dict[str, list[str]] = defaultdict(list)
        for name in image_names:
            for k, cam in enumerate(cams):
                prefix = cam["image_prefix"]
                if prefix and name.startswith(prefix):
                    rig_frames[name[name.rfind(prefix) + len(prefix) :]].append(name)
                    rig_hits[k] += 1
                    matched.add(name)
        frames.update({(r, key): members for key, members in rig_frames.items()})
        hits.extend(rig_hits)
    for name in image_names:
        if name not in matched:
            frames[(None, name)] = [name]
    return frames, hits


def old_name(crop) -> str:
    """The name ``cut_ring_crops`` wrote before P10-14."""
    return f"{crop.view}/{Path(crop.parent_frame).stem}_{crop.view}.png"


def _panoramas(root: Path) -> Path:
    """Five panoramas. The fourth repeats the third, so selection rejects it as a duplicate."""
    rng = np.random.default_rng(0)
    arrays = []
    for _ in range(4):
        arrays.append(rng.integers(0, 256, (32, 64, 3), dtype=np.uint8))
    arrays.insert(3, arrays[2])
    frames = root / "panoramas"
    frames.mkdir(parents=True)
    for i, a in enumerate(arrays, start=1):
        Image.fromarray(a).save(frames / f"v_{i:06d}.png")
    return frames


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("crop_rig")
    rec, fs_dir = build_frameset(
        root / "fs",
        kind="video360",
        image_dir=_panoramas(root),
        blur_threshold=1.0,
        hamming_threshold=2,
        ring=RING,
        pano_convention=CONVENTION,
        nadir_el_deg=-30.0,
    )
    kept = [d.name for d in rec.selection.decisions if d.keep]
    rejected = [d.name for d in rec.selection.decisions if not d.keep]
    assert rejected == ["v_000004.png"] and len(kept) == 4  # the fixture is what it says
    return SimpleNamespace(rec=rec, dir=fs_dir, kept=kept, rejected=rejected)


class _StopBackendError(Exception):
    pass


def handed_to_sfm(fs_dir: Path, out: Path) -> SimpleNamespace:
    """The rig config and image list ``run_sfm`` gives the backend, read inside the backend."""
    seen = SimpleNamespace(rig=None, images=None, calls=0)

    def executor(images_dir: Path, _work: Path, opts):
        seen.calls += 1
        seen.rig = json.loads(Path(opts.rig_config).read_text(encoding="utf-8"))
        seen.images = sorted(
            p.relative_to(images_dir).as_posix() for p in images_dir.rglob("*.png")
        )
        raise _StopBackendError

    with pytest.raises(_StopBackendError):
        run_sfm(fs_dir, out, executor=executor)
    return seen


def test_build_frameset_names_each_crop_view_then_panorama_stem(built):
    expected = {f"{v}/{v}_{Path(p).stem}.png" for p in built.kept for v in VIEWS}
    root = built.rec.image_root(built.dir)
    on_disk = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    assert {c.name for c in built.rec.crops} == expected
    assert {i.name for i in built.rec.images} == expected
    assert on_disk == expected
    for crop in built.rec.crops:
        assert crop.name == f"{crop.view}/{crop.view}_{Path(crop.parent_frame).stem}.png"
    # The view stays in the stem as well as the directory: depth maps are named by stem.
    stems = [Path(n).stem for n in expected]
    assert len(set(stems)) == len(stems) == N_YAW * len(built.kept)
    assert {m.image for m in built.rec.masks} == expected


def test_both_rig_builders_use_the_view_prefix(built, tmp_path):
    want = [f"{v}/{v}_" for v in VIEWS]
    from_records = rig_config_from_crops(built.rec.crops)
    assert [c["image_prefix"] for c in from_records[0]["cameras"]] == want
    assert [c["image_prefix"] for c in rig_config_json(RING)[0]["cameras"]] == want
    # The legacy builder is what the hand-run command writes.
    out = tmp_path / "rig_config.json"
    result = CliRunner().invoke(
        app,
        [
            "ingest",
            "video",
            "rig",
            str(out),
            "--n-yaw",
            str(N_YAW),
            "--fov-deg",
            "90",
            "--size",
            "32",
        ],
    )
    assert result.exit_code == 0, result.output
    written = json.loads(out.read_text(encoding="utf-8"))
    assert [c["image_prefix"] for c in written[0]["cameras"]] == want
    # And the record-derived one is what run_sfm hands the backend.
    seen = handed_to_sfm(built.dir, tmp_path / "sfm")
    assert [c["image_prefix"] for c in seen.rig[0]["cameras"]] == want
    assert not (tmp_path / "sfm").exists()


def test_colmap_binds_one_frame_per_kept_panorama(built, tmp_path):
    seen = handed_to_sfm(built.dir, tmp_path / "sfm")
    frames, hits = colmap_frames(seen.rig, seen.images)
    assert hits == [len(built.kept)] * N_YAW
    crop_of = {c.name: c for c in built.rec.crops}
    assert sorted(len(members) for members in frames.values()) == [N_YAW] * len(built.kept)
    parents = []
    for members in frames.values():
        (parent,) = {crop_of[n].parent_frame for n in members}
        assert sorted(crop_of[n].view for n in members) == sorted(VIEWS)
        parents.append(parent)
    assert sorted(parents) == sorted(built.kept)
    assert not set(parents) & set(built.rejected)

    # Contrast: the prefix before P10-14 (the bare view directory) gives every crop a frame of
    # its own, with the names before P10-14 and with the new names alike: the remainder after
    # `<view>/` still carries the view. Hence the legacy rig_config_json default changed too.
    old_rig = [
        {
            "cameras": [
                {**cam, "image_prefix": cam["image_prefix"].split("/")[0] + "/"}
                for cam in seen.rig[0]["cameras"]
            ]
        }
    ]
    for names in (sorted(old_name(c) for c in built.rec.crops), seen.images):
        old_frames, old_hits = colmap_frames(old_rig, names)
        assert old_hits == [len(built.kept)] * N_YAW
        assert len(old_frames) == N_YAW * len(built.kept)
        assert {len(members) for members in old_frames.values()} == {1}


def _rewrite_with_old_names(src: Path, dst: Path) -> Path:
    """A copy of *src* as ``cut_ring_crops`` wrote it before P10-14: same bytes, old names."""
    shutil.copytree(src, dst)
    rec, root = load_frameset(dst)
    images = rec.image_root(root)
    masks = rec.mask_root(root)
    assert masks is not None
    renamed = {c.name: old_name(c) for c in rec.crops}
    for new, old in renamed.items():
        (images / new).rename(images / old)
        (masks / f"{new}.png").rename(masks / f"{old}.png")
    crops = [c.model_copy(update={"name": renamed[c.name]}) for c in rec.crops]
    entries = [e.model_copy(update={"name": renamed[e.name]}) for e in rec.images]
    mask_records = [
        m.model_copy(update={"image": renamed[m.image], "mask_file": f"{renamed[m.image]}.png"})
        for m in rec.masks
    ]
    old = rec.model_copy(
        update={
            "crops": crops,
            "images": entries,
            "masks": mask_records,
            "images_sha256": images_digest(entries),
        }
    )
    (root / FRAMESET_FILE).write_text(old.model_dump_json(indent=2), encoding="utf-8")
    return dst


def test_a_frame_set_written_before_p10_14_is_refused_before_sfm(built, tmp_path):
    old_dir = _rewrite_with_old_names(built.dir, tmp_path / "old_fs")
    rec, root = load_frameset(old_dir)
    # Still a valid record: `dataset from-sfm` reads frame sets, so check_frameset accepts it.
    check_frameset(rec, root)
    names = sorted(e.name for e in rec.images)
    assert names == sorted(old_name(c) for c in built.rec.crops)
    # Why it is refused: the new prefix matches none of its images, so COLMAP would get a rig
    # with cameras that own no image (rig.cc:384-385) and no crop bound to another.
    _, hits = colmap_frames(rig_config_from_crops(built.rec.crops), names)
    assert hits == [0] * N_YAW

    calls = []

    def executor(*args):
        calls.append(args)
        raise AssertionError("the backend ran on a frame set the rig cannot address")

    with pytest.raises(ContractError) as err:
        run_sfm(old_dir, tmp_path / "sfm", executor=executor)
    message = str(err.value)
    assert rec.crops[0].name in message
    assert "P10-14" in message and "minegs ingest video frameset" in message
    assert calls == []
    assert not (tmp_path / "sfm").exists()

    # The refusal comes from the record alone, so --overwrite does not get to remove a
    # reconstruction made from this set before P10-14 first.
    prior = tmp_path / "prior"
    prior.mkdir()
    (prior / "sfm.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ContractError, match="P10-14"):
        run_sfm(old_dir, prior, executor=executor, overwrite=True)
    assert calls == []
    assert sorted(p.name for p in prior.iterdir()) == ["sfm.json"]
    assert (prior / "sfm.json").read_text(encoding="utf-8") == "{}"

    result = CliRunner().invoke(
        app, ["ingest", "video", "sfm", str(old_dir), str(tmp_path / "sfm_cli"), "--no-gpu"]
    )
    assert result.exit_code == 2, result.output
    assert "P10-14" in result.output and "Traceback" not in result.output
    assert not (tmp_path / "sfm_cli").exists()

    # The preview refuses what the run refuses, instead of printing commands for it.
    dry = CliRunner().invoke(
        app, ["ingest", "video", "sfm", str(old_dir), str(tmp_path / "sfm_dry"), "--dry-run"]
    )
    assert dry.exit_code == 2, dry.output
    assert "P10-14" in dry.output and "Traceback" not in dry.output
    assert not (tmp_path / "sfm_dry").exists()


def test_one_old_name_among_new_ones_is_refused_by_name(built):
    crops = list(built.rec.crops)
    last = crops[-1]
    crops[-1] = last.model_copy(update={"name": old_name(last)})
    with pytest.raises(ContractError) as err:
        rig_config_from_crops(crops)
    assert old_name(last) in str(err.value)
    assert f"{last.view}/{last.view}_" in str(err.value)
