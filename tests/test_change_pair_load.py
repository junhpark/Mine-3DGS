"""Phase 7 epoch loading and artifact binding, on materialized epochs (docs/PHASE7_CONTRACT.md).

The load-level §9 items: §6 steps 2-6 at library level (``load_spec_file``, ``load_pair``),
on real datasets built by ``build_dataset`` from synthetic staging trees with different seeds,
and on a real e2e surface chain (``tests/change_pair_epochs.py``). Every refusal here is U, so
each test asserts the check named in the raised ``ContractError``; there is no diagnostic mode at
this level, as U is never exempt (§6).

The two synthetic trees share the generator's SOURCE frame, and both builds declare it
``TLS_GLOBAL``. That is a synthetic-only assumption (§10), not frame evidence.

Tampering here is the tampering §9 itself describes (editing ``run.json``, deleting a surface,
editing a manifest and re-cutting the section, editing a report field), or truncating a file a
producer wrote, always on a copy or on a chain made fresh for the test; the session's cached
epochs are never edited.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from minegs.core.config import config_hash
from minegs.core.errors import ContractError
from minegs.core.manifest import Manifest
from minegs.core.provenance import SourceAsset, sha256_file, sha256_tree
from minegs.dataset.materialize import CONVENTION_FILE
from minegs.eval.change import pair as pair_mod
from minegs.eval.change import pair_load
from minegs.eval.change.pair import EpochGrid, EpochInput, PairFacts, derive_axis
from minegs.eval.change.pair_load import (
    load_pair,
    load_spec_file,
    named_shared_inputs,
)
from minegs.eval.protocol import judge
from minegs.train.runner.base import DATASET_HASH_PATTERNS

import change_pair_epochs as ep


@pytest.fixture(scope="module")
def pair(tmp_path_factory) -> ep.EpochPair:
    return ep.epoch_pair(tmp_path_factory)


def load(tmp_path: Path, a: dict, b: dict, name: str = "spec.json", **kw) -> pair_load.LoadedPair:
    path = ep.write_spec(tmp_path / "specs" / name, ep.spec_dict(a, b, **kw))
    loaded = load_spec_file(path)
    return load_pair(loaded.spec, path.parent)


def refused(check: str, tmp_path: Path, a: dict, b: dict, **kw) -> str:
    with pytest.raises(ContractError, match=rf"change pair refused at check {check} \(U\)") as e:
        load(tmp_path, a, b, **kw)
    return str(e.value)


def raw(epoch: ep.EpochBuild, **over) -> dict:
    return ep.epoch_input(epoch, "raw", **over)


def plan(seed: int, dataset_id: str, epoch_id: str | None, date: str | None) -> ep.EpochPlan:
    return ep.EpochPlan(seed, dataset_id, epoch_id, date, ep.PLAN_A.source_frame)


# ---------------------------------------------------------------- the base pair loads


def test_the_base_surface_pair_binds_every_side_field(pair, tmp_path):
    """Each §4.3 EpochSide field comes from the artifact §4.4 names, re-derived."""
    lp = load(
        tmp_path, ep.epoch_input(pair.a, reference=True), ep.epoch_input(pair.b, reference=True)
    )
    axis_sha = sha256_file(pair.centerline_file)
    for epoch, le in ((pair.a, lp.a), (pair.b, lp.b)):
        s, m = le.side, Manifest.load_dataset(epoch.dataset_dir)
        assert s.dataset_hash == sha256_tree(epoch.dataset_dir, DATASET_HASH_PATTERNS)
        assert (s.capture_epoch.id, s.capture_epoch.date) == (epoch.plan.epoch_id, epoch.plan.date)
        assert s.capture_parsed == epoch.plan.date
        cfg = json.loads((epoch.dataset_dir / "build_config.json").read_text(encoding="utf-8"))
        assert s.config_hash == config_hash(cfg["config"]) == m.provenance.config_hash
        assert s.source_frame_mode == epoch.plan.source_frame["mode"]
        assert s.T_tls_from_source == cfg["config"]["source_frame"]["T_tls_from_source"]
        assert s.T_tls_from_local == m.coordinate_frames.T_tls_from_local
        # the named shared inputs, identified by path, and removed from the comparison set
        assert s.shared_inputs.centerline_input_sha256 == axis_sha
        conv = sha256_file(epoch.dataset_dir / CONVENTION_FILE)
        assert s.shared_inputs.camera_convention_sha256 == conv
        assert s.raw_asset_sha256 and {axis_sha, conv}.isdisjoint(s.raw_asset_sha256)
        assert s.holdout_ranges_m == [ep.HOLDOUT_M]
        assert le.judgement == judge(m)
        # the claim-capable surface reaches its run; the report is bound by content
        assert s.section_source.kind == "surface" and s.claim_evidence_refusal is None
        assert s.max_point_gap_m is not None and np.isfinite(s.max_point_gap_m)
        assert s.compute is not None and s.compute.run_id == s.section_source.run_id
        assert s.compute.run_dir == str(epoch.run_dir) and s.compute.status == "succeeded"
        run = json.loads((epoch.run_dir / "run.json").read_text(encoding="utf-8"))
        assert s.compute.expected_trainer_config_sha256 == config_hash(
            run.get("expected_trainer_config", {})
        )
        # §5.8: the method identity is the run's own record, field by field
        assert s.compute.runner == run["runner"]
        assert s.compute.image == run["image"]
        assert s.compute.docker_digest == run["docker_digest"]
        assert s.compute.git_commit == run["provenance"]["git_commit"]
        assert (s.compute.backend, s.compute.profile) == (run["backend"], run["profile"])
        assert s.compute.max_steps == run["max_steps"]
        assert s.compute.depth_supervision_used is (run["depth_supervision"] is not None)
        assert s.compute.remote_provider_execution is False  # a local run
        assert not (epoch.run_dir / "remote.json").exists()
        assert s.compute.artifact_sync_verified_reported is None
        assert not s.compute.chunk_bound
        surface = json.loads((epoch.surface_dir / "surface.json").read_text(encoding="utf-8"))
        assert s.compute.depth_manifest_id == surface["parameters"]["depth_manifest_id"]
        assert s.compute.renderer is not None
        assert s.compute.renderer.name == surface["parameters"]["renderer"]
        assert s.execution.e2e_report_sha256 == sha256_file(epoch.e2e_report)
        # TunnelDepthRenderer and the stand-in trainer are substitutions, and say so
        assert s.execution.real_renderer_execution is False
        assert s.execution.real_gpu_training is False
        assert s.reference_point_sha256 == sha256_file(epoch.tls_ply)
        # what the measurements need
        assert le.grid == EpochGrid.from_series(le.series)
        assert le.centerline.frame == "TLS_GLOBAL"
        assert le.init_points_sha256 == sha256_file(epoch.dataset_dir / "init_points.ply")
        assert le.sampling is not None
        assert le.sampling.voxel_m == cfg["config"]["initialization"]["voxel_m"]
        assert le.sampling.max_points == cfg["config"]["initialization"]["max_points"]
        assert le.sampling.n_points == m.initialization.n_points
        assert np.array_equal(le.T_tls_from_local, np.asarray(s.T_tls_from_local))
    assert set(lp.a.side.raw_asset_sha256).isdisjoint(lp.b.side.raw_asset_sha256)


def test_spec_paths_resolve_against_the_spec_file_not_the_cwd(pair, tmp_path, monkeypatch):
    """§4.1: relative paths are the spec directory's; the stored spec holds absolute ones."""
    here = tmp_path / "한글 경로" / "spec"
    spec = ep.spec_dict(raw(pair.a), raw(pair.b))
    path = ep.write_spec(here / "pair.yaml", spec, relative=True)
    text = path.read_text(encoding="utf-8")
    assert "../" in text  # really relative
    path.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))  # Notepad/PowerShell BOM
    monkeypatch.chdir(tmp_path)
    loaded = load_spec_file(path)
    assert loaded.spec_sha256 == sha256_file(path)
    assert loaded.spec.epoch_a.dataset_dir == str(pair.a.dataset_dir.resolve())
    assert loaded.spec.epoch_b.sections == str(pair.b.raw_sections.resolve())
    lp = load_pair(loaded.spec, path.parent)
    assert lp.b.side.dataset_dir == str(pair.b.dataset_dir.resolve())


def test_a_stored_absolute_spec_loads_without_a_spec_dir_and_a_relative_one_does_not(
    pair, tmp_path
):
    """A record stores the resolved spec (§4.1), and re-opening it needs no directory; a
    relative path with no spec file to be relative to would depend on the cwd."""
    spec = ep.spec_dict(raw(pair.a), raw(pair.b))
    stored = load_spec_file(ep.write_spec(tmp_path / "s.json", spec)).spec
    assert load_pair(stored, None).b.side.dataset_id == pair.b.plan.dataset_id
    relative = stored.model_copy(
        update={"epoch_b": stored.epoch_b.model_copy(update={"sections": "sections.json"})}
    )
    with pytest.raises(ContractError, match=r"check spec_file \(U\).*relative path"):
        load_pair(relative, None)


def test_step_3_loads_epoch_a_completely_before_epoch_b(pair, synthetic, tmp_path):
    """§6: per-epoch load A then B. A's stale section is refused before B (a generate dataset
    that would fail build_config_verified) is opened."""
    stale = ep.tampered_epoch(
        pair.a, tmp_path / "a", manifest=lambda d: d.update(source="video"), recut=False
    )
    b = {
        "dataset_dir": str(synthetic.dataset_dir),
        "expected_dataset_id": synthetic.manifest.dataset_id,
        "expected_epoch_id": "ep1",
        "sections": str(tmp_path / "never_read.json"),
        "reference_sections": None,
        "e2e_report": None,
    }
    assert "epoch a" in refused("section_record", tmp_path, stale, b)


def test_a_raw_cloud_pair_reaches_no_run(pair, tmp_path):
    """§5.4-6: raw_cloud names no run — compute null, no flags, evidence refused, report unread."""
    lp = load(tmp_path, raw(pair.a, e2e_report=str(tmp_path / "absent.json")), raw(pair.b))
    for le in (lp.a, lp.b):
        assert le.side.compute is None
        assert le.side.execution.model_dump() == {
            "real_gpu_training": False,
            "real_renderer_execution": False,
            "e2e_report_sha256": None,
        }
        assert "raw_cloud" in le.side.claim_evidence_refusal
        assert le.side.max_point_gap_m is None
    assert any("e2e report was not read" in n for n in lp.a.notes)


# ---------------------------------------------------------------- step 2: the files


TEST_THRESHOLDS = {
    # Test-only values (never a PO freeze, never in the product tree): parsing is all that runs.
    "thresholds_id": "test_only_thresholds",
    "frame_gate": {
        "datum_max_p90_m": 0.05,
        "datum_max_rmse_m": 0.05,
        "datum_min_points_per_epoch": 10,
    },
    "significance": None,
    "calibration": {
        "change_ids": ["test_calibration_pair"],
        "dataset_hashes": [],
        "raw_asset_sha256": ["0" * 64],
    },
    "decision_ref": "test fixture only",
    "frozen_at": "2026-12-12",
}


def test_a_thresholds_file_resolves_next_to_the_spec_and_is_digested(pair, tmp_path):
    t = ep.write_json(tmp_path / "specs" / "thr" / "thresholds.json", TEST_THRESHOLDS)
    path = ep.write_spec(
        tmp_path / "specs" / "spec.json",
        ep.spec_dict(raw(pair.a), raw(pair.b), thresholds=str(t)),
    )
    loaded = load_spec_file(path)
    assert (
        loaded.thresholds is not None and loaded.thresholds.thresholds_id == "test_only_thresholds"
    )
    assert loaded.thresholds_sha256 == sha256_file(t)
    assert loaded.spec.thresholds == str(t.resolve())


@pytest.mark.parametrize(
    ("edit", "why"),
    [
        (lambda d: d["frame_gate"].clear(), "missing datum_max_p90_m"),
        (lambda d: d["frame_gate"].pop("datum_max_rmse_m"), "missing datum_max_rmse_m"),
        (lambda d: d["frame_gate"].update(datum_max_p90m=0.1), "unknown datum_max_p90m"),
        (lambda d: d.update(significance={"k": 2}), "significance must be null"),
    ],
)
def test_an_incomplete_or_significance_bearing_thresholds_file_is_refused(
    pair, tmp_path, edit, why
):
    data = json.loads(json.dumps(TEST_THRESHOLDS))
    edit(data)
    t = ep.write_json(tmp_path / "thresholds.json", data)
    path = ep.write_spec(
        tmp_path / "spec.json", ep.spec_dict(raw(pair.a), raw(pair.b), thresholds=str(t))
    )
    with pytest.raises(ContractError, match=r"check thresholds_file \(U\)") as e:
        load_spec_file(path)
    assert why in str(e.value)


def test_a_missing_thresholds_file_is_refused(pair, tmp_path):
    path = ep.write_spec(
        tmp_path / "spec.json",
        ep.spec_dict(raw(pair.a), raw(pair.b), thresholds=str(tmp_path / "nowhere.json")),
    )
    with pytest.raises(ContractError, match=r"check thresholds_file \(U\).*no change thresholds"):
        load_spec_file(path)


def test_an_unreadable_spec_file_is_refused_by_name(pair, tmp_path):
    with pytest.raises(ContractError, match=r"check spec_file \(U\).*no change pair spec file"):
        load_spec_file(tmp_path / "absent.yaml")
    text = ep.write_spec(tmp_path / "s.yaml", ep.spec_dict(raw(pair.a), raw(pair.b))).read_text(
        encoding="utf-8"
    )
    cp949 = tmp_path / "cp949.yaml"
    cp949.write_bytes(text.replace("chg_spec", "변화_쌍").encode("cp949"))
    with pytest.raises(ContractError, match=r"check spec_file \(U\).*not UTF-8 text"):
        load_spec_file(cp949)
    broken = tmp_path / "broken.yaml"
    broken.write_text("spec_id: [unclosed\n", encoding="utf-8")
    with pytest.raises(ContractError, match=r"check spec_file \(U\).*not valid YAML \(line"):
        load_spec_file(broken)


def _drop_declaration(d):
    del d["datum_declaration"]


@pytest.mark.parametrize(
    "edit",
    [
        # §5.4-6: a run is reached through a surface only; the spec has no run field
        lambda d: d["epoch_a"].update(run_dir="runs/x"),
        _drop_declaration,
        lambda d: d["change_ranges"][0].update(range_m=[28.0, 24.0]),
        lambda d: d["change_ranges"][0].update(intent="excavaton"),
        lambda d: d.update(stability_ranges_m=[[36.0, 36.0]]),
    ],
    ids=["unknown_key", "missing_field", "lo_ge_hi", "intent_typo", "empty_stability_range"],
)
def test_a_malformed_spec_is_refused_at_spec_file(pair, tmp_path, edit):
    """§7 spec_file: unknown key, missing field, lo ≥ hi, a value outside a closed vocabulary."""
    spec = ep.spec_dict(raw(pair.a), raw(pair.b))
    edit(spec)
    path = ep.write_spec(tmp_path / "spec.json", spec)
    with pytest.raises(ContractError, match=r"check spec_file \(U\)"):
        load_spec_file(path)


# ---------------------------------------------------------------- step 4: epoch identity


def test_the_two_staging_trees_have_disjoint_raw_digests(pair):
    """§10: asserted first — seeds 0 and 1 share no raw digest outside the named inputs."""
    ma = Manifest.load_dataset(pair.a.dataset_dir)
    mb = Manifest.load_dataset(pair.b.dataset_dir)
    da = {a.sha256: a.path for a in ma.provenance.source_assets}
    db = {a.sha256: a.path for a in mb.provenance.source_assets}
    shared_paths = sorted(da[d] for d in set(da) & set(db))
    assert shared_paths == sorted([str(pair.centerline_file), CONVENTION_FILE])


def test_two_seeds_built_with_the_same_epoch_id_are_refused(pair, tmp_factory_epochs, tmp_path):
    """§9 epoch, first item: different seeds and dataset ids, both ``capture_epoch: {id: ep1}``.

    The second one's ``dataset_id`` says ``ep2``; the epoch is read from the manifest only
    (§5.1-5, §9 "``*_ep2_*`` 인데 manifest 가 ``ep1`` → ``ep1`` 로 읽음").
    """
    other = tmp_factory_epochs("seed1_ep1", plan(1, "chg_ep2_seed1", "ep1", "2026-03-01"))
    assert pair_load.load_epoch("b", ep_input(raw(other))).facts().capture_epoch.id == "ep1"
    msg = refused("epoch_ids_distinct", tmp_path, raw(pair.a), raw(other))
    assert "both epochs have capture_epoch.id 'ep1'" in msg


def ep_input(d: dict) -> EpochInput:
    """An EpochInput from an (absolute-path) mapping, for calling ``load_epoch`` directly."""
    return EpochInput.model_validate(d)


@pytest.fixture(scope="module")
def tmp_factory_epochs(tmp_path_factory):
    def make(key: str, p: ep.EpochPlan, **kw) -> ep.EpochBuild:
        return ep.raw_epoch(tmp_path_factory, key, p, **kw)

    return make


@pytest.mark.parametrize("blank", ["", "  "])
def test_an_empty_or_blank_epoch_id_is_refused(pair, tmp_path, blank):
    b = ep.tampered_epoch(pair.b, tmp_path, manifest=lambda d: d["capture_epoch"].update(id=blank))
    msg = refused("epoch_ids_distinct", tmp_path, raw(pair.a), {**b, "expected_epoch_id": blank})
    assert "is empty or blank" in msg


def test_a_manifest_without_capture_epoch_is_refused(pair, tmp_path):
    b = ep.tampered_epoch(
        pair.b, tmp_path / "recut", manifest=lambda d: d.update(capture_epoch=None)
    )
    refused("epoch_declared", tmp_path, raw(pair.a), b)
    # Not re-cut: the section was cut from the dataset before its manifest changed (§9).
    stale = ep.tampered_epoch(
        pair.b, tmp_path / "stale", manifest=lambda d: d.update(capture_epoch=None), recut=False
    )
    assert "dataset_hash" in refused("section_record", tmp_path, raw(pair.a), stale)


def test_the_same_dataset_on_both_sides_is_refused(pair, tmp_path):
    """Both sides read the same manifest; the first step-4 check that sees it is the epoch id."""
    msg = refused("epoch_ids_distinct", tmp_path, raw(pair.a), raw(pair.a))
    assert "'ep1'" in msg


def test_the_same_dataset_id_under_two_epochs_is_refused(pair, tmp_path):
    def as_ep2(d):
        d["capture_epoch"] = {"id": "ep2", "date": "2026-03-01"}

    b = ep.tampered_epoch(pair.a, tmp_path, manifest=as_ep2)
    msg = refused("dataset_distinct", tmp_path, raw(pair.a), {**b, "expected_epoch_id": "ep2"})
    assert f"both epochs are dataset {pair.a.plan.dataset_id!r}" in msg


def test_one_staging_tree_built_twice_is_refused_at_raw_assets_disjoint(
    pair, tmp_factory_epochs, tmp_path
):
    """§9: the same seed's tree as ep1 and ep2. Ids, dataset ids and hashes all differ."""
    again = tmp_factory_epochs("seed0_ep2", plan(0, "chg_seed0_again", "ep2", "2026-03-01"))
    msg = refused("raw_assets_disjoint", tmp_path, raw(pair.a), raw(again))
    assert "share raw digest(s)" in msg


def test_a_comparison_set_of_named_shared_inputs_only_is_refused(pair, tmp_path):
    """§9: only the supplied centerline and the camera convention left — disjoint vacuously."""
    named = {str(pair.centerline_file), CONVENTION_FILE}

    def only_named(d):
        prov = d["provenance"]
        prov["source_assets"] = [a for a in prov["source_assets"] if a["path"] in named]
        assert len(prov["source_assets"]) == 2

    b = ep.tampered_epoch(pair.b, tmp_path / "recut", manifest=only_named)
    msg = refused("raw_assets_disjoint", tmp_path, raw(pair.a), b)
    assert "epoch b has no raw digest outside the named shared inputs" in msg
    stale = ep.tampered_epoch(pair.b, tmp_path / "stale", manifest=only_named, recut=False)
    assert "dataset_hash" in refused("section_record", tmp_path, raw(pair.a), stale)


def test_reversed_capture_dates_are_refused_not_swapped(pair, tmp_path):
    msg = refused("capture_order", tmp_path, raw(pair.b), raw(pair.a))
    assert "is later than epoch_b" in msg


def test_spec_expectations_must_match_the_manifests(pair, tmp_path):
    msg = refused("spec_expectations", tmp_path, raw(pair.a), raw(pair.b, expected_epoch_id="ep9"))
    assert "expects capture_epoch.id 'ep9' for epoch b" in msg
    msg = refused(
        "spec_expectations", tmp_path, raw(pair.a, expected_dataset_id="other"), raw(pair.b)
    )
    assert "expects dataset 'other' for epoch a" in msg


def test_a_generate_dataset_is_refused_at_build_config_verified(pair, synthetic, tmp_path):
    """§5.1-4 / §10 회귀: no build_config.json (config_hash "synthetic"). Its section record is
    valid for it; the refusal is the build config, at step 3, before its epoch id is looked at."""
    from minegs.core.pointcloud import write_ply

    ply = write_ply(synthetic.tls_points_global, tmp_path / "gen_tls.ply", xyz_dtype="f8")
    sections = ep.cut_sections(synthetic.dataset_dir, ply, tmp_path / "gen_sections.json")
    b = {
        "dataset_dir": str(synthetic.dataset_dir),
        "expected_dataset_id": synthetic.manifest.dataset_id,
        "expected_epoch_id": "ep1",
        "sections": str(sections),
        "reference_sections": None,
        "e2e_report": None,
    }
    msg = refused("build_config_verified", tmp_path, raw(pair.a), b)
    assert "epoch b" in msg and "does not exist" in msg


# ---------------------------------------------------------------- step 3/5: frame declaration


def _shift_source_frame(d):
    d["config"]["source_frame"]["T_tls_from_source"][0][3] = 0.5


def test_editing_config_source_frame_breaks_the_config_hash(pair, tmp_path):
    """§9 frame: only an explicit_transform build has a T_tls_from_source inside config."""
    assert pair.b.plan.source_frame["mode"] == "explicit_transform"
    b = ep.tampered_epoch(pair.b, tmp_path, build_config=_shift_source_frame, recut=False)
    msg = refused("build_config_verified", tmp_path, raw(pair.a), b)
    assert "config_hash(config)" in msg


def test_top_level_frames_and_initialization_are_never_read(pair, tmp_path):
    """§4.4/§5.2: the names outside ``config`` are outside the hash; editing them changes nothing."""

    def edit(d):
        d["frames"]["T_tls_from_source"] = [[1, 0, 0, 9], [0, 1, 0, 9], [0, 0, 1, 9], [0, 0, 0, 1]]
        d["frames"]["T_tls_from_local"] = d["frames"]["T_tls_from_source"]
        d["initialization"] = {"voxel_m": 7.0, "max_points": 3, "points_out": 1}

    b = ep.tampered_epoch(pair.b, tmp_path, build_config=edit, recut=False)
    base = load(tmp_path / "base", raw(pair.a), raw(pair.b)).b
    edited = load(tmp_path / "edited", raw(pair.a), b).b
    skip = {"dataset_dir"}
    assert edited.side.model_dump(exclude=skip) == base.side.model_dump(exclude=skip)
    assert edited.sampling == base.sampling
    assert edited.side.T_tls_from_source == ep.IDENTITY_4X4


@pytest.mark.parametrize(
    ("edit", "why"),
    [
        (lambda d: d["scale"].update(basis="sim3_to_tls"), "scale basis is 'sim3_to_tls'"),
        (lambda d: d["scale"].update(basis="known_target"), "scale basis is 'known_target'"),
        (lambda d: d.update(scale=None), "scale basis is None"),
        (lambda d: d.update(source="video"), "source is 'video'"),
        (
            lambda d: d.update(
                registration={
                    "method": "umeyama",
                    "scale": 1.0,
                    "rmse_m": 0.01,
                    "inlier_ratio": 1.0,
                    "transform": ep.IDENTITY_4X4,
                }
            ),
            "carries a registration",
        ),
        (
            lambda d: d["coordinate_frames"].update(
                T_tls_from_local=[
                    [0.0, -1.0, 0.0, d["coordinate_frames"]["T_tls_from_local"][0][3]],
                    [1.0, 0.0, 0.0, d["coordinate_frames"]["T_tls_from_local"][1][3]],
                    [0.0, 0.0, 1.0, d["coordinate_frames"]["T_tls_from_local"][2][3]],
                    [0.0, 0.0, 0.0, 1.0],
                ]
            ),
            "has a rotation",
        ),
    ],
    ids=["sim3_to_tls", "known_target", "no_scale", "video", "registration", "rotation"],
)
def test_an_inadmissible_epoch_is_refused_at_source_admissible(pair, tmp_path, edit, why):
    """§5.2 / AD-5: TLS builds always write tls_pose, so the manifest is edited and re-cut (§9)."""
    b = ep.tampered_epoch(pair.b, tmp_path / "recut", manifest=edit)
    assert why in refused("source_admissible", tmp_path, raw(pair.a), b)
    stale = ep.tampered_epoch(pair.b, tmp_path / "stale", manifest=edit, recut=False)
    assert "dataset_hash" in refused("section_record", tmp_path, raw(pair.a), stale)


# ---------------------------------------------------------------- PO decision (a): step order


_REGISTRATION = {
    "method": "umeyama",
    "scale": 1.0,
    "rmse_m": 0.01,
    "inlier_ratio": 1.0,
    "transform": ep.IDENTITY_4X4,
}


@pytest.mark.parametrize(
    ("later", "later_check"),
    [
        (lambda d: d.update(registration=_REGISTRATION), "source_admissible"),
        (lambda d: d.update(source="video"), "source_admissible"),
        (lambda d: d["scale"].update(basis="sim3_to_tls"), "source_admissible"),
        (lambda d: d["centerline"].update(frame="LOCAL_METRIC"), "axis_common"),
    ],
    ids=["registration", "source", "scale_basis", "centerline_frame"],
)
def test_a_pair_breaking_step_4_and_a_later_step_is_refused_at_step_4(
    pair, tmp_path, later, later_check
):
    """PO decision 2026-12-12 (a), contract §12.2 C1: steps 5-6 are judged while loading, before
    any ``EpochSide`` exists, and still after step 4. Epoch B is edited to carry epoch A's
    ``capture_epoch.id`` (step 4) *and* a step 5/6 violation; the refusal names step 4. The same
    step 5/6 edit alone is refused under its own name, so the step-4 name is the order, not a
    blind spot."""
    a_id = Manifest.load_dataset(pair.a.dataset_dir).capture_epoch.id

    def both(d):
        d["capture_epoch"]["id"] = a_id
        later(d)

    b = ep.tampered_epoch(pair.b, tmp_path / "both", manifest=both)
    msg = refused(
        "epoch_ids_distinct", tmp_path / "s_both", raw(pair.a), {**b, "expected_epoch_id": a_id}
    )
    assert f"both epochs have capture_epoch.id {a_id!r}" in msg
    alone = ep.tampered_epoch(pair.b, tmp_path / "alone", manifest=later)
    refused(later_check, tmp_path / "s_alone", raw(pair.a), alone)


# ---------------------------------------------------------------- step 6: the axis


def test_one_supplied_axis_file_materializes_byte_identical_axes(pair, tmp_path):
    """§5.3: "같은 입력 → 바이트가 같은 centerline.csv" — the regression C1 left to C2."""
    ca = (pair.a.dataset_dir / "centerline.csv").read_bytes()
    cb = (pair.b.dataset_dir / "centerline.csv").read_bytes()
    assert ca == cb
    lp = load(tmp_path, raw(pair.a), raw(pair.b))
    assert lp.a.side.reference_axis_sha256 == lp.b.side.reference_axis_sha256
    witness = sha256_file(pair.centerline_file)
    assert lp.a.side.shared_inputs.centerline_input_sha256 == witness
    assert lp.b.side.shared_inputs.centerline_input_sha256 == witness
    assert derive_axis(lp.a.side, lp.b.side).centerline_input_sha256 == witness


def test_independently_extracted_axes_are_refused_at_axis_common(tmp_factory_epochs, tmp_path):
    """§9 축: each build extracts its own axis — same axis string, different bytes."""
    extract = {"extract_from_tls": True, "frame": "TLS_GLOBAL"}
    a = tmp_factory_epochs("ext_a", plan(0, "chg_ext_ep1", "ep1", "2026-01-01"), centerline=extract)
    b = tmp_factory_epochs("ext_b", plan(1, "chg_ext_ep2", "ep2", "2026-03-01"), centerline=extract)
    ra = json.loads(a.raw_sections.read_text(encoding="utf-8"))
    rb = json.loads(b.raw_sections.read_text(encoding="utf-8"))
    assert ra["reference_axis"] == rb["reference_axis"] == "centerline:extracted:centerline.csv"
    assert ra["reference_axis_sha256"] != rb["reference_axis_sha256"]
    assert "reference_axis_sha256 differs" in refused("axis_common", tmp_path, raw(a), raw(b))


def test_a_datasets_centerline_csv_as_the_other_input_passes_u_but_not_the_witness(
    pair, tmp_factory_epochs, tmp_path
):
    """§5.3 작업 흐름: B built from A's dataset ``centerline.csv`` gets A's axis bytes (the round
    trip is stable from the second pass), but its supplied-input digest is not the shared file's.
    """
    c_a = pair.a.dataset_dir / "centerline.csv"
    assert sha256_file(c_a) != sha256_file(pair.centerline_file)  # the first round trip moved it
    b = tmp_factory_epochs(
        "from_ca",
        plan(1, "chg_from_ca_ep2", "ep2", "2026-03-01"),
        centerline={"file": str(c_a), "frame": "TLS_GLOBAL"},
    )
    lp = load(tmp_path, raw(pair.a), raw(b))  # every U check passes
    assert lp.a.side.reference_axis_sha256 == lp.b.side.reference_axis_sha256
    assert lp.a.side.shared_inputs.centerline_input_sha256 == sha256_file(pair.centerline_file)
    assert lp.b.side.shared_inputs.centerline_input_sha256 == sha256_file(c_a)
    assert derive_axis(lp.a.side, lp.b.side).centerline_input_sha256 is None  # E, not U


def test_a_centerline_not_in_tls_global_is_refused_at_axis_common(pair, tmp_path):
    b = ep.tampered_epoch(
        pair.b, tmp_path, manifest=lambda d: d["centerline"].update(frame="LOCAL_METRIC")
    )
    assert "CenterlineRef.frame is 'LOCAL_METRIC'" in refused(
        "axis_common", tmp_path, raw(pair.a), b
    )


def test_a_bare_series_is_refused_at_section_record(pair, tmp_path):
    rec = json.loads(pair.b.raw_sections.read_text(encoding="utf-8"))
    bare = ep.write_json(tmp_path / "bare.json", rec["series"])
    msg = refused("section_record", tmp_path, raw(pair.a), raw(pair.b, sections=str(bare)))
    assert "bare SectionSeries" in msg


def test_the_same_surface_on_both_sides_is_refused_at_step_3(pair, tmp_path):
    """§9 누수: a section record, its surface and its run are bound to their own dataset, so the
    same surface named for epoch B is refused at B's check_section_record, before step 9."""
    b = ep.epoch_input(pair.b, sections=str(pair.a.surface_sections), e2e_report=False)
    msg = refused("section_record", tmp_path, ep.epoch_input(pair.a), b)
    assert "epoch b sections" in msg and "were cut from dataset" in msg


def test_a_reference_section_of_another_dataset_is_refused(pair, tmp_path):
    """§5.4-7: the reference section passes check_section_record against its own dataset."""
    b = raw(pair.b, reference_sections=str(pair.a.raw_sections))
    assert "were cut from dataset" in refused("section_record", tmp_path, raw(pair.a), b)


# ---------------------------------------------------------------- run reach (§5.4-6, §5.8)


def surface_input(pair, chain: ep.SurfaceChain, e2e_report: bool | str = False) -> dict:
    """Epoch B's dataset with a fresh chain's surface sections (its e2e report is not this run's)."""
    return ep.epoch_input(pair.b, "surface", e2e_report=e2e_report, sections=str(chain.sections))


def test_a_reached_run_that_did_not_succeed_is_refused_at_run_binding(pair, tmp_path):
    """§9 누수: no record and no diagnostic exemption — this level has no diagnostic mode."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    ep.edit_json(chain.run_dir / "run.json", lambda d: d.update(status="failed"))
    msg = refused("run_binding", tmp_path, raw(pair.a), surface_input(pair, chain))
    assert "is failed, not succeeded" in msg


def test_another_run_in_the_surface_run_dir_is_refused_at_run_binding(pair, tmp_path):
    from test_surface import write_run

    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    write_run(chain.run_dir, pair.b.dataset_dir, run_id="someone_elses_run")
    msg = refused("run_binding", tmp_path, raw(pair.a), surface_input(pair, chain))
    assert "holds run 'someone_elses_run'" in msg


def test_a_deleted_surface_reaches_no_run_and_check_run_is_not_called(pair, tmp_path):
    """§9: the load passes without check_run — so even a failed run.json is never read — and
    compute is null; the e2e report the spec names is not read either."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    ep.edit_json(chain.run_dir / "run.json", lambda d: d.update(status="failed"))
    shutil.rmtree(chain.surface_dir)
    b = surface_input(pair, chain, e2e_report=str(tmp_path / "no_report.json"))
    lp = load(tmp_path, raw(pair.a), b)
    side = lp.b.side
    assert side.compute is None
    assert not side.execution.real_gpu_training and not side.execution.real_renderer_execution
    assert side.execution.e2e_report_sha256 is None
    assert "it is not there" in side.claim_evidence_refusal
    assert any("e2e report was not read" in n for n in lp.b.notes)


def test_a_surface_whose_run_dir_is_gone_reaches_no_run(pair, tmp_path):
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    shutil.rmtree(chain.run_dir)
    lp = load(tmp_path, raw(pair.a), surface_input(pair, chain))
    assert lp.b.side.compute is None
    assert "cannot be re-derived" in lp.b.side.claim_evidence_refusal


# ---------------------------------------------------------------- e2e report binding (§4.4)


@pytest.mark.parametrize(
    "field", ["training.run_id", "dataset.dataset_hash", "reconstruction.surface_id"]
)
@pytest.mark.parametrize("value", [None, "not_this_epochs"])
def test_an_e2e_report_not_bound_to_this_epoch_is_refused(pair, tmp_path, field, value):
    report = tmp_path / "phase2_report.json"
    shutil.copy2(pair.b.e2e_report, report)
    block, key = field.split(".")
    ep.edit_json(report, lambda d: d[block].update({key: value}))
    b = ep.epoch_input(pair.b, e2e_report=report)
    msg = refused("e2e_report_binding", tmp_path, ep.epoch_input(pair.a), b)
    # stricter than compare_runs, which lets a null through: a null binds nothing (§4.4)
    assert f"{field} is null" in msg if value is None else f"{field} is 'not_this_epochs'" in msg


def test_a_named_report_that_is_not_there_is_refused_once_the_run_is_reached(pair, tmp_path):
    b = ep.epoch_input(pair.b, e2e_report=tmp_path / "gone.json")
    msg = refused("e2e_report_binding", tmp_path, ep.epoch_input(pair.a), b)
    assert "no e2e report there" in msg


def test_a_rewritten_report_still_binds_by_content(pair, tmp_path):
    """§4.4: finalise rewrites the report, so its digest is recorded and never a binding key."""
    report = tmp_path / "phase2_report.json"
    shutil.copy2(pair.b.e2e_report, report)
    ep.edit_json(report, lambda d: d.update(generated_at="2026-12-31T00:00:00+00:00"))
    lp = load(tmp_path, ep.epoch_input(pair.a), ep.epoch_input(pair.b, e2e_report=report))
    assert lp.b.side.execution.e2e_report_sha256 == sha256_file(report)
    assert sha256_file(report) != sha256_file(pair.b.e2e_report)


# ---------------------------------------------------------------- chunk facts (§5.7)


def test_a_chunk_bound_run_is_read_as_chunk_bound(pair, tmp_path):
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    chunk = {
        "plan_id": "plan_x",
        "plan_digest": "d" * 64,
        "plan_path": str(tmp_path / "absent" / "chunk_plan.json"),
        "chunk_id": "c000",
    }
    ep.edit_json(chain.run_dir / "run.json", lambda d: d.update(chunk=chunk, chunk_id="c000"))
    side = load(tmp_path, raw(pair.a), surface_input(pair, chain)).b.side
    assert side.compute is not None and side.compute.chunk_bound
    assert side.compute.chunk == chunk and side.compute.chunk_id == "c000"


def test_a_legacy_run_with_only_a_chunk_id_is_chunk_bound(pair, tmp_path):
    """§5.7: a 1.2 run.json migrates with ``chunk`` null and its manifest-plan ``chunk_id``."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")

    def legacy(d):
        d["schema_version"] = "1.2"
        for key in ("chunk", "remote_execution", "remote_sync"):
            d.pop(key, None)
        d["chunk_id"] = "legacy_c0"

    ep.edit_json(chain.run_dir / "run.json", legacy)
    side = load(tmp_path, raw(pair.a), surface_input(pair, chain)).b.side
    assert side.compute is not None and side.compute.chunk is None
    assert side.compute.chunk_id == "legacy_c0" and side.compute.chunk_bound
    # The re-derivation cannot decide a legacy chunk's views: evidence refused (E), not raised.
    assert side.claim_evidence_refusal is not None


def test_a_runpod_runs_compute_identity_and_remote_record_are_read_from_its_run_dir(pair, tmp_path):
    """§4.3 ``compute``, §5.8: each compute field and ``real_gpu_training`` come from the reached
    ``run.json``, ``artifact_sync_verified_reported`` from the run directory's ``remote.json``
    (``compare_execution`` precedent; information only, no check reads it).

    The run is a stand-in minted with a compute identity unlike the base pair's (a pinned image
    and digest, ``max_steps``, depth supervision, the runtime a GPU run of the pinned upstream
    records, the pod's ``remote_execution`` block), then its ``run.json`` ``runner`` set to
    ``runpod`` (``make_run`` writes local runs). ``remote.json`` is written by the RunPod runner's
    own writer. No GPU ran: only the reading is tested. A loader that stored constants for any of
    these fields, or ignored the runtime or the remote record, fails here; the unreadable case is
    that file truncated.
    """
    from minegs.train.runner.runpod import RemoteExecutionRecord, _write_remote

    image = "ghcr.io/example/minegs-train@sha256:" + "1" * 64
    chain = ep.fresh_surface_chain(
        pair.b,
        tmp_path / "chain",
        run={
            "image": image,
            "docker_digest": "sha256:" + "1" * 64,
            "max_steps": 7000,
            "depth_supervision": {"artifact_sha256": "2" * 64, "path": str(tmp_path / "sup")},
            "runtime": ep.gpu_runtime(),
            "remote_execution": {"provider": "runpod", "pod_id": "pod_test", "image": image},
        },
    )
    ep.edit_json(chain.run_dir / "run.json", lambda d: d.update(runner="runpod"))
    _write_remote(
        RemoteExecutionRecord(
            run_id=chain.run_id,
            dataset_id=pair.b.plan.dataset_id,
            credential_source="env",
            storage="network_volume",
            network_volume_id="vol_test",
            volume_mount="/workspace",
            image=image,
            requested_gpu_types=["NVIDIA RTX 6000"],
            job_path=f"/workspace/jobs/{chain.run_id}",
            run_path=f"/workspace/runs/{chain.run_id}",
            local_dataset_hash=sha256_tree(pair.b.dataset_dir, DATASET_HASH_PATTERNS),
            state="succeeded",
            remote_provider_execution=True,
            pod_id="pod_test",
            artifact_sync_verified=True,
        ),
        chain.run_dir,
    )
    lp = load(tmp_path / "ok", raw(pair.a), surface_input(pair, chain))
    c = lp.b.side.compute
    run = json.loads((chain.run_dir / "run.json").read_text(encoding="utf-8"))
    assert (c.runner, c.image, c.max_steps) == (run["runner"], run["image"], run["max_steps"])
    assert (c.runner, c.image, c.max_steps) == ("runpod", image, 7000)
    assert c.docker_digest == run["docker_digest"] == "sha256:" + "1" * 64
    assert c.git_commit == run["provenance"]["git_commit"]
    assert (c.backend, c.profile) == (run["backend"], run["profile"])
    assert c.depth_supervision_used is True
    assert c.remote_provider_execution is True
    assert c.artifact_sync_verified_reported is True
    assert lp.b.side.execution.real_gpu_training is True  # real_gpu_evidence(run.json)
    assert lp.b.side.execution.real_renderer_execution is False  # no report named
    remote = chain.run_dir / "remote.json"
    remote.write_bytes(remote.read_bytes()[:40])
    lp = load(tmp_path / "bad", raw(pair.a), surface_input(pair, chain))
    assert lp.b.side.compute.artifact_sync_verified_reported is None
    assert any("remote.json is not readable JSON" in n for n in lp.b.notes)


# ---------------------------------------------------------------- one implementation


def test_the_loader_runs_the_same_step_4_6_checks_judge_change_runs(pair, tmp_path, monkeypatch):
    """Steps 4-6 have one implementation: ``load_pair`` calls ``judge_change``'s own
    ``admission_checks`` once, on the facts the manifests gave — the facts
    ``PairFacts.of_side`` restates from the stored sides, so the loader and ``judge_change`` admit
    the same pair."""
    assert pair_load.admission_checks is pair_mod.admission_checks
    calls = []
    real = pair_mod.admission_checks

    def spy(a, b, spec):
        calls.append((a, b))
        return real(a, b, spec)

    monkeypatch.setattr(pair_load, "admission_checks", spy)
    lp = load(tmp_path, raw(pair.a), raw(pair.b))
    assert len(calls) == 1
    for seen, le in zip(calls[0], (lp.a, lp.b), strict=True):
        restated = PairFacts.of_side(le.side)
        m = le.manifest
        for field in (
            "role",
            "capture_epoch",
            "dataset_id",
            "dataset_hash",
            "raw_asset_sha256",
            "source",
            "scale_basis",
            "reference_axis_sha256",
        ):
            assert getattr(seen, field) == getattr(restated, field), field
        assert np.array_equal(
            np.asarray(seen.T_tls_from_local, dtype=float),
            np.asarray(restated.T_tls_from_local, dtype=float),
        )
        assert seen.capture_epoch.id == m.capture_epoch.id
        assert seen.raw_asset_sha256 == tuple(le.side.raw_asset_sha256)
        assert seen.has_registration is False and m.registration is None
        assert seen.centerline_frame == "TLS_GLOBAL" == m.centerline.frame


def test_named_shared_inputs_are_found_by_the_builders_path_spelling(pair):
    """§5.1-4: the asset path is ``str(Path(config.centerline.file))`` — ``./`` dropped — and
    removal is by path, so another input with the same bytes stays in the comparison set."""
    m = Manifest.load_dataset(pair.a.dataset_dir)
    assets = [
        SourceAsset(path="axis/centerline.csv", sha256="c" * 64),
        SourceAsset(path=CONVENTION_FILE, sha256="v" * 64),
        SourceAsset(path="/raw/copy_of_axis.csv", sha256="c" * 64),
        SourceAsset(path="/raw/survey.e57", sha256="e" * 64),
    ]
    edited = m.model_copy(
        update={"provenance": m.provenance.model_copy(update={"source_assets": assets})}
    )
    shared, rest = named_shared_inputs(edited, "./axis/centerline.csv")
    assert shared.centerline_input_sha256 == "c" * 64
    assert shared.camera_convention_sha256 == "v" * 64
    assert rest == ("c" * 64, "e" * 64)
