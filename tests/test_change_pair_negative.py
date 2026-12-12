"""Phase 7 C3: the §9 negative tests that had no test yet, and the CLI exit of every §9 refusal.

docs/PHASE7_CONTRACT.md §9 lists the planned negative tests and §12.3 maps each of them to test
names. C1 and C2 pinned most of them at library level (``judge_change`` tables,
``load_pair``, ``evaluate_change_pair``, ``check_change_record``); C2 handed the rest to C3
(§12.2 C2 "§9 중 C3 로 넘긴 것"). This module holds:

* the items no test pinned yet: an image-only (``from_sfm``) epoch refused at step 3
  ``build_config_verified`` before the step-4/5 rules it also breaks; a datum support with no init
  points in one epoch on materialized data; the build-config copies outside ``config`` (top-level
  ``frames``/``initialization``) leaving the written record unchanged;
* the CLI exit of the §9 items whose test was library-level only. U items: exit 2 with and
  without ``--diagnostic`` and nothing written, the output directory not even created (§6 class
  table: U has no ``--diagnostic`` exemption). E/P/N items: the ``--diagnostic`` record first,
  the target check's status and every other check's status against the base fixture, then the
  exit code (§9 판정 단언 규칙, instruction §5.1); where ``--diagnostic`` writes no record either
  (no differenced segment, §5.5) the refusal list in the message names the target.

The epochs are C2's materialized ones (``tests/change_pair_epochs.py``): two synthetic staging
trees with different seeds, built by the real builder with the explicit Matterport-like
``R_e57cam_from_cam`` and one supplied ``TLS_GLOBAL`` axis file, the base pair run through the e2e
chain (stand-in trainer, z-buffering ``TunnelDepthRenderer``). Both trees share the generator's
SOURCE frame and both builds declare it ``TLS_GLOBAL``: a synthetic-only assumption (§10), not
frame evidence; the spec's datum declaration says so and the record's notes carry it. The
image-only epoch is ``tests/phase4_scene.py::video_scene`` (stand-in SfM, known-target
registration). No ΔV here is recovery evidence.

Tampering is the kind §9 itself describes (a manifest edited and the section cut again, a
``build_config.json``/``run.json``/``surface.json``/report field edited, a surface or wall
stretch removed), always on a copy or on a chain made for the test; the session's cached epochs
are never edited.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest
from minegs.cli import eval_cmd
from minegs.cli.main import app
from minegs.core.manifest import Manifest
from minegs.core.provenance import sha256_tree
from minegs.dataset.materialize import CONVENTION_FILE
from minegs.eval.change.pair import ChangePairRecord, check_change_record
from minegs.train.runner.base import DATASET_HASH_PATTERNS
from typer.testing import CliRunner

import change_pair_epochs as ep

runner = CliRunner()


def stream_runner() -> CliRunner:
    """A runner that keeps stderr apart from stdout on both Click APIs ``typer>=0.12`` admits:
    Click < 8.2 mixes the two unless asked not to (``mix_stderr=False``); Click >= 8.2 (vendored
    by newer typer) always keeps them apart and takes no such argument. The module ``runner``
    stays the default one, so ``result.output`` holds the refusal text on either API."""
    try:
        return CliRunner(mix_stderr=False)
    except TypeError:
        return CliRunner()


#: §5.7: the one N message, fixed by ``NotYetImplementedError(what, phase)``.
NYI_MESSAGE = (
    "chunked change epochs is scheduled for Phase TBD; excluded from Phase 7 "
    "(docs/PHASE7_CONTRACT.md §13 #9) (docs/ROADMAP.md §3)."
)
#: Where the holed raw cloud of epoch A loses its wall. Station 26's slab is [25.75, 26.25] m
#: (t = 0.5 m); the dropped range is wider, so no point is left in it and stations 25 and 27
#: keep theirs (their slabs end at 25.25 and start at 26.75).
HOLE_M = (25.6, 26.4)


# ============================================================================ helpers


def invoke(spec: Path | str, out: Path, *, diagnostic: bool, using: CliRunner | None = None):
    argv = ["eval", "change-pair", str(spec), "--out", str(out)]
    if diagnostic:
        argv.append("--diagnostic")
    return (using or runner).invoke(app, argv)


def flat(text: str) -> str:
    """Rich wraps console lines at 80 columns and folds long paths mid-word: compare without any
    whitespace, so a message is matched whole wherever the wrap fell."""
    return "".join(text.split())


def says(result, text: str) -> bool:
    return flat(text) in flat(result.output)


def write_spec(root: Path, a: dict, b: dict, **kw) -> Path:
    """The spec beside the data, its paths relative to the spec file's directory (§4.1)."""
    return ep.write_spec(root / "spec" / "pair.json", ep.spec_dict(a, b, **kw))


def record_at(out: Path) -> ChangePairRecord:
    return ChangePairRecord.load(out / eval_cmd.CHANGE_PAIR_FILE)


def statuses(rec: ChangePairRecord) -> dict[str, str]:
    return {c.name: c.status for c in rec.judgement.checks}


def assert_target(rec: ChangePairRecord, base: ChangePairRecord, **target: str) -> None:
    """The target checks have the given status; every other check keeps the base's status."""
    assert statuses(rec) == {**statuses(base), **target}


def surface(epoch: ep.EpochBuild, **over) -> dict:
    return ep.epoch_input(epoch, "surface", **over)


def raw(epoch: ep.EpochBuild, **over) -> dict:
    return ep.epoch_input(epoch, "raw", **over)


def chain_input(epoch: ep.EpochBuild, chain: ep.SurfaceChain) -> dict:
    """*epoch*'s dataset with a fresh chain's surface sections. The cached e2e report names the
    cached run, not this one, so none is named."""
    return ep.epoch_input(epoch, "surface", e2e_report=False, sections=str(chain.sections))


def plan(seed: int, dataset_id: str, epoch_id: str | None, date: str | None) -> ep.EpochPlan:
    return ep.EpochPlan(seed, dataset_id, epoch_id, date, ep.PLAN_A.source_frame)


def change_range(range_id: str, lo: float, hi: float) -> dict:
    return {
        "range_id": range_id,
        "range_m": [lo, hi],
        "intent": "unknown",
        "expected_direction": "unknown",
    }


def diagnostic_record(root: Path, spec: Path) -> ChangePairRecord:
    """Run the CLI with --diagnostic into a fresh ``root/diag`` and read the record it wrote."""
    out = root / "diag"
    r = invoke(spec, out, diagnostic=True)
    assert r.exit_code == 0, r.output
    return record_at(out)


def refused_without_diagnostic(
    root: Path, spec: Path, exit_code: int, using: CliRunner | None = None
):
    """Run without --diagnostic into a fresh ``root/claim``: *exit_code*, and nothing written."""
    out = root / "claim"
    r = invoke(spec, out, diagnostic=False, using=using)
    assert r.exit_code == exit_code, r.output
    assert not out.exists()
    return r


def refused_u(root: Path, spec: Path, check: str) -> list:
    """§6 class table, U row: exit 2 with and without --diagnostic, the refusal naming *check*,
    and no record — the output directory is not even created."""
    results = []
    for diagnostic in (True, False):
        out = root / ("u_diag" if diagnostic else "u_claim")
        r = invoke(spec, out, diagnostic=diagnostic)
        assert r.exit_code == 2, r.output
        assert says(r, f"refused at check {check} (U)"), r.output
        assert not out.exists()
        results.append(r)
    return results


# ============================================================================ fixtures


@pytest.fixture(scope="module")
def pair(tmp_path_factory) -> ep.EpochPair:
    return ep.epoch_pair(tmp_path_factory)


def _base(root: Path, a: dict, b: dict, **kw) -> ChangePairRecord:
    spec = write_spec(root, a, b, **kw)
    out = root / "out"
    r = invoke(spec, out, diagnostic=True)
    assert r.exit_code == 0, r.output
    return record_at(out)


@pytest.fixture(scope="module")
def surface_base(pair, tmp_path_factory) -> ChangePairRecord:
    """§9 기준 fixture: the surface pair's --diagnostic record through the CLI (both e2e reports
    named). ``tests/test_change_pair_cli.py`` asserts that it passes steps 6 and 10-15."""
    return _base(tmp_path_factory.mktemp("neg_surface_base"), surface(pair.a), surface(pair.b))


@pytest.fixture(scope="module")
def raw_base(pair, tmp_path_factory) -> ChangePairRecord:
    """The raw_cloud base's --diagnostic record through the CLI: step 14 always refused."""
    return _base(tmp_path_factory.mktemp("neg_raw_base"), raw(pair.a), raw(pair.b))


@pytest.fixture(scope="module")
def image_only(tmp_path_factory) -> SimpleNamespace:
    """An image-only dataset built by ``build_dataset_from_sfm`` (``tests/phase4_scene.py``:
    plain video frames, stand-in SfM, known-target registration to the TLS scan), and a raw-cloud
    section record cut from that TLS scan against it."""
    from phase4_scene import video_scene

    root = tmp_path_factory.mktemp("neg_image_only")
    scene = video_scene(root / "scene")
    sections = ep.cut_sections(scene.dataset_dir, scene.tls, root / "sections_raw.json")
    return SimpleNamespace(
        dataset_dir=scene.dataset_dir, manifest=scene.manifest, sections=sections
    )


@pytest.fixture(scope="module")
def no_support_init(pair, tmp_path_factory) -> ep.EpochBuild:
    """Epoch B's staging tree (seed 1) built with the scans that cover the datum support as test
    groups: stations S000 (6 m) and S001 (18 m) reach chainage [0, 30], S002-S004 (30, 42, 54 m)
    reach [18, 60] (each scan holds the wall within one station spacing, 12 m). The init cloud is
    made from the train groups only, minus the holdout [20, 40], so it has no point in the support
    [4, 14] — while ``judge()`` still gives novel_view and geometry_holdout as for the base."""
    root = tmp_path_factory.mktemp("neg_no_support_init")
    return ep.build_raw_epoch(
        tmp_path_factory,
        root,
        plan(1, "chg_neg_nosupport_ep2", "ep2", "2026-03-01"),
        split={"train_groups": ["S002", "S003", "S004"], "test_groups": ["S000", "S001"]},
    )


# ============================================================================ §9 frame: image-only epoch


@pytest.mark.parametrize("role", ["a", "b"])
def test_an_image_only_epoch_is_refused_at_build_config_verified_before_its_epoch_and_source(
    pair, image_only, tmp_path, role
):
    """§9 frame first item, §5.1-4, §7 ``build_config_verified``: an image-only (``from_sfm``)
    dataset on either side → step 3 ``build_config_verified`` (U), exit 2, --diagnostic too.

    The dataset breaks the step-4 and step-5 rules as well (no ``capture_epoch``, a video source,
    a known-target scale and a registration), and its own section record is valid against it, so
    the step-3 name is the order of §6 and not the only fault: ``build_config.json`` is written by
    the TLS builder only."""
    from minegs.eval.geometry.evaluate import load_dataset_and_centerline
    from minegs.eval.sections.models import SectionRecord, check_section_record

    m, ds = image_only.manifest, image_only.dataset_dir
    assert m.capture_epoch is None  # epoch_declared (step 4)
    assert m.source == "video" and m.scale is not None and m.scale.basis == "known_target"
    assert m.registration is not None  # source_admissible (step 5)
    assert not (ds / "build_config.json").exists()
    manifest, centerline = load_dataset_and_centerline(ds)
    check_section_record(  # the section record names this dataset, as it is now
        SectionRecord.load(image_only.sections),
        m.dataset_id,
        sha256_tree(ds, DATASET_HASH_PATTERNS),
        ds,
        manifest,
        centerline,
    )
    sfm = {
        "dataset_dir": str(ds),
        "expected_dataset_id": m.dataset_id,
        "expected_epoch_id": "ep1",
        "sections": str(image_only.sections),
        "reference_sections": None,
        "e2e_report": None,
    }
    a, b = (sfm, raw(pair.b)) if role == "a" else (raw(pair.a), sfm)
    for r in refused_u(tmp_path, write_spec(tmp_path, a, b), "build_config_verified"):
        assert says(r, f"epoch {role}:") and says(r, "build_config.json does not exist")


# ============================================================================ §9 frame: support without init points


def test_a_datum_support_with_no_init_points_in_one_epoch_refuses_the_frame_gate(
    pair, raw_base, no_support_init, tmp_path
):
    """§5.2, §7 ``frame_gate``, §9 frame "support 에 init 점 없음" on materialized data: epoch B's
    init cloud has no point in the support [4, 14] (its scans there are test groups).

    The --diagnostic record first: frame_gate refused — not undecidable, though no thresholds are
    given — every other check as the raw_cloud base, B's support count 0 and both directions'
    statistics null (B→A has no query point, A→B no reference point), not 0. With test-only
    thresholds the gate is still refused, every other check as the same pair's base with those
    thresholds. Then exit 2: on the raw_cloud base step 14 ``section_evidence`` decides the class
    (§9 기준 fixture), and the refusal list names frame_gate."""
    m = Manifest.load_dataset(no_support_init.dataset_dir)
    assert m.split.test_groups == ["S000", "S001"]
    assert m.initialization.groups == ["S002", "S003", "S004"]
    b = raw(no_support_init)
    spec = write_spec(tmp_path / "none", raw(pair.a), b)
    rec = diagnostic_record(tmp_path / "none", spec)
    assert_target(rec, raw_base, frame_gate="refused")
    dc = rec.datum_check
    assert dc.support_ranges_m == [ep.SUPPORT_M]
    assert dc.n_support_points_a > 0 and dc.n_support_points_b == 0
    for direction in (dc.b_to_a, dc.a_to_b):
        assert direction.n == 0
        assert (direction.median_m, direction.p90_m, direction.rmse_m) == (None, None, None)
    assert dc.self_spacing_median_m_b is None and dc.self_spacing_median_m_a is not None
    assert "epoch b has 0 init points" in rec.judgement.check("frame_gate").reason
    assert dc.gate.frozen is False and dc.gate.passed is False
    check_change_record(rec)
    r = refused_without_diagnostic(tmp_path / "none", spec, 2)
    assert says(r, "refused at check section_evidence (E)") and says(r, "frame_gate (refused)")

    thresholds = str(ep.write_thresholds(tmp_path / "thresholds" / "test_only.json"))
    base_t = diagnostic_record(
        tmp_path / "base_t",
        write_spec(tmp_path / "base_t", raw(pair.a), raw(pair.b), thresholds=thresholds),
    )
    assert base_t.judgement.check("frame_gate").status == "pass"
    rec_t = diagnostic_record(
        tmp_path / "t", write_spec(tmp_path / "t", raw(pair.a), b, thresholds=thresholds)
    )
    assert_target(rec_t, base_t, frame_gate="refused")
    assert rec_t.datum_check.gate.frozen is True and rec_t.datum_check.gate.passed is False
    assert rec_t.datum_check.n_support_points_b == 0
    check_change_record(rec_t)


# ============================================================================ §9 frame: copies outside config


def test_editing_top_level_frames_and_initialization_leaves_the_record_unchanged(
    pair, raw_base, tmp_path
):
    """§9 frame third item, §4.4, §5.2: ``frames.T_tls_from_source``, ``frames.T_tls_from_local``
    and the top-level ``initialization`` of B's ``build_config.json`` are outside ``config_hash``
    and never read. Edited (the section stays valid: the file is outside the dataset hash), the
    pair is not refused and the written record is the base record wherever the record does not
    name the copy's directory or the run itself (ids, times, paths)."""

    def edit(d):
        far = [[1, 0, 0, 9], [0, 1, 0, 9], [0, 0, 1, 9], [0, 0, 0, 1]]
        d["frames"]["T_tls_from_source"] = far
        d["frames"]["T_tls_from_local"] = far
        d["initialization"] = {"voxel_m": 7.0, "max_points": 3, "points_out": 1}

    b = ep.tampered_epoch(pair.b, tmp_path / "b", build_config=edit, recut=False)
    rec = diagnostic_record(tmp_path, write_spec(tmp_path, raw(pair.a), b))

    def comparable(r: ChangePairRecord) -> dict:
        d = r.model_dump(mode="json")
        for key in ("change_id", "spec", "spec_sha256", "provenance"):
            d.pop(key)
        d["epoch_b"].pop("dataset_dir")
        return d

    assert comparable(rec) == comparable(raw_base)
    assert rec.epoch_b.T_tls_from_source == ep.IDENTITY_4X4
    assert rec.datum_check.sampling.b == raw_base.datum_check.sampling.b
    check_change_record(rec)


# ============================================================================ U: exit 2, no record, --diagnostic too


#: A U case builds its spec under *root* and names the check and a fragment of its refusal.
UCase = Callable[[SimpleNamespace, Path], tuple[Path, str, str]]


def _same_id_two_seeds(c, root):
    other = ep.raw_epoch(
        c.factory, "neg_seed1_ep1", plan(1, "chg_neg_ep2_seed1", "ep1", "2026-03-01")
    )
    spec = write_spec(root, raw(c.pair.a), raw(other))
    return spec, "epoch_ids_distinct", "both epochs have capture_epoch.id 'ep1'"


def _blank_id(blank: str) -> UCase:
    def build(c, root):
        b = ep.tampered_epoch(
            c.pair.b, root / "b", manifest=lambda d: d["capture_epoch"].update(id=blank)
        )
        spec = write_spec(root, raw(c.pair.a), {**b, "expected_epoch_id": blank})
        return spec, "epoch_ids_distinct", "is empty or blank"

    return build


def _no_capture_epoch(c, root):
    b = ep.tampered_epoch(c.pair.b, root / "b", manifest=lambda d: d.update(capture_epoch=None))
    return write_spec(root, raw(c.pair.a), b), "epoch_declared", "epoch b"


def _same_dataset_dir(c, root):
    return write_spec(root, raw(c.pair.a), raw(c.pair.a)), "epoch_ids_distinct", "'ep1'"


def _same_dataset_id(c, root):
    def as_ep2(d):
        d["capture_epoch"] = {"id": "ep2", "date": "2026-03-01"}

    b = ep.tampered_epoch(c.pair.a, root / "b", manifest=as_ep2)
    spec = write_spec(root, raw(c.pair.a), {**b, "expected_epoch_id": "ep2"})
    return spec, "dataset_distinct", f"both epochs are dataset {c.pair.a.plan.dataset_id!r}"


def _one_tree_twice(c, root):
    again = ep.raw_epoch(
        c.factory, "neg_seed0_ep2", plan(0, "chg_neg_seed0_again", "ep2", "2026-03-01")
    )
    return write_spec(root, raw(c.pair.a), raw(again)), "raw_assets_disjoint", "share raw digest(s)"


def _named_inputs_only(c, root):
    named = {str(c.pair.centerline_file), CONVENTION_FILE}

    def only_named(d):
        prov = d["provenance"]
        prov["source_assets"] = [a for a in prov["source_assets"] if a["path"] in named]
        assert len(prov["source_assets"]) == 2

    b = ep.tampered_epoch(c.pair.b, root / "b", manifest=only_named)
    return (
        write_spec(root, raw(c.pair.a), b),
        "raw_assets_disjoint",
        "epoch b has no raw digest outside the named shared inputs",
    )


def _reversed_dates(c, root):
    return write_spec(root, raw(c.pair.b), raw(c.pair.a)), "capture_order", "is later than epoch_b"


def _generate_dataset(c, root):
    from minegs.core.pointcloud import write_ply

    syn = c.request.getfixturevalue("synthetic")
    ply = write_ply(syn.tls_points_global, root / "gen_tls.ply", xyz_dtype="f8")
    sections = ep.cut_sections(syn.dataset_dir, ply, root / "gen_sections.json")
    b = {
        "dataset_dir": str(syn.dataset_dir),
        "expected_dataset_id": syn.manifest.dataset_id,
        "expected_epoch_id": "ep1",
        "sections": str(sections),
        "reference_sections": None,
        "e2e_report": None,
    }
    return write_spec(root, raw(c.pair.a), b), "build_config_verified", "does not exist"


def _config_source_frame(c, root):
    def shift(d):
        d["config"]["source_frame"]["T_tls_from_source"][0][3] = 0.5

    assert c.pair.b.plan.source_frame["mode"] == "explicit_transform"
    b = ep.tampered_epoch(c.pair.b, root / "b", build_config=shift, recut=False)
    return write_spec(root, raw(c.pair.a), b), "build_config_verified", "config_hash(config)"


def _scale(edit, why: str, *, recut: bool = True) -> UCase:
    def build(c, root):
        b = ep.tampered_epoch(c.pair.b, root / "b", manifest=edit, recut=recut)
        if recut:
            return write_spec(root, raw(c.pair.a), b), "source_admissible", why
        return write_spec(root, raw(c.pair.a), b), "section_record", "dataset_hash"

    return build


def _thresholds(edit, why: str) -> UCase:
    def build(c, root):
        t = ep.write_thresholds(root / "thresholds" / "t.json")
        edit(t)
        spec = write_spec(root, raw(c.pair.a), raw(c.pair.b), thresholds=str(t))
        return spec, "thresholds_file", why

    return build


def _rename_p90(path: Path) -> None:
    def edit(d):
        d["frame_gate"]["datum_max_p90m"] = d["frame_gate"].pop("datum_max_p90_m")

    ep.edit_json(path, edit)


def _extracted_axes(c, root):
    extract = {"extract_from_tls": True, "frame": "TLS_GLOBAL"}
    a = ep.raw_epoch(
        c.factory, "neg_ext_a", plan(0, "chg_neg_ext_ep1", "ep1", "2026-01-01"), centerline=extract
    )
    b = ep.raw_epoch(
        c.factory, "neg_ext_b", plan(1, "chg_neg_ext_ep2", "ep2", "2026-03-01"), centerline=extract
    )
    ra = json.loads(a.raw_sections.read_text(encoding="utf-8"))
    rb = json.loads(b.raw_sections.read_text(encoding="utf-8"))
    assert ra["reference_axis"] == rb["reference_axis"] == "centerline:extracted:centerline.csv"
    assert ra["reference_axis_sha256"] != rb["reference_axis_sha256"]
    return write_spec(root, raw(a), raw(b)), "axis_common", "reference_axis_sha256 differs"


def _bare_series(c, root):
    rec = json.loads(c.pair.b.raw_sections.read_text(encoding="utf-8"))
    bare = ep.write_json(root / "bare.json", rec["series"])
    spec = write_spec(root, raw(c.pair.a), raw(c.pair.b, sections=str(bare)))
    return spec, "section_record", "bare SectionSeries"


def _grid(grid: dict, why: str, *, grid_a: dict | None = None) -> UCase:
    """B cut on *grid* (over ``GRID``); A on *grid_a* if given, else A's own raw sections."""

    def build(c, root):
        other = ep.cut_sections(c.pair.b.dataset_dir, c.pair.b.tls_ply, root / "b.json", grid=grid)
        a = raw(c.pair.a)
        if grid_a is not None:
            a_cut = ep.cut_sections(
                c.pair.a.dataset_dir, c.pair.a.tls_ply, root / "a.json", grid=grid_a
            )
            a = raw(c.pair.a, sections=str(a_cut))
        spec = write_spec(root, a, raw(c.pair.b, sections=str(other)))
        return spec, "grid_identical", why

    return build


def _stability_range(lo: float, hi: float) -> UCase:
    def build(c, root):
        spec = write_spec(root, raw(c.pair.a), raw(c.pair.b), stability_ranges_m=[(lo, hi)])
        return spec, "spec_ranges", "is not a station of the common grid"

    return build


def _same_surface(c, root):
    b = ep.epoch_input(c.pair.b, sections=str(c.pair.a.surface_sections), e2e_report=False)
    return write_spec(root, surface(c.pair.a), b), "section_record", "were cut from dataset"


def _failed_run(c, root):
    chain = ep.fresh_surface_chain(c.pair.b, root / "chain")
    ep.edit_json(chain.run_dir / "run.json", lambda d: d.update(status="failed"))
    spec = write_spec(root, raw(c.pair.a), chain_input(c.pair.b, chain))
    return spec, "run_binding", "is failed, not succeeded"


def _another_run(c, root):
    from test_surface import write_run

    chain = ep.fresh_surface_chain(c.pair.b, root / "chain")
    write_run(chain.run_dir, c.pair.b.dataset_dir, run_id="someone_elses_run")
    spec = write_spec(root, raw(c.pair.a), chain_input(c.pair.b, chain))
    return spec, "run_binding", "holds run 'someone_elses_run'"


def _one_raw_cloud(c, root):
    one = ep.cut_sections(c.pair.b.dataset_dir, c.pair.a.tls_ply, root / "b_from_a.json")
    spec = write_spec(root, raw(c.pair.a), raw(c.pair.b, sections=str(one)))
    return spec, "distinct_runs", "cut from the same points"


def _one_reference_cloud(c, root):
    one = ep.cut_sections(c.pair.b.dataset_dir, c.pair.a.tls_ply, root / "ref_b_from_a.json")
    spec = write_spec(
        root, raw(c.pair.a, reference=True), raw(c.pair.b, reference_sections=str(one))
    )
    return spec, "distinct_runs", "both reference sections were cut from the same points"


def _report(field: str, value) -> UCase:
    def build(c, root):
        report = root / "report" / "phase2_report.json"
        report.parent.mkdir(parents=True)
        shutil.copy2(c.pair.b.e2e_report, report)
        block, key = field.split(".")
        ep.edit_json(report, lambda d: d[block].update({key: value}))
        spec = write_spec(root, surface(c.pair.a), surface(c.pair.b, e2e_report=report))
        why = f"{field} is null" if value is None else f"{field} is {value!r}"
        return spec, "e2e_report_binding", why

    return build


U_CASES: dict[str, UCase] = {
    # §9 epoch
    "epoch: two seeds both ep1": _same_id_two_seeds,
    "epoch: id ''": _blank_id(""),
    "epoch: id '  '": _blank_id("  "),
    "epoch: capture_epoch None": _no_capture_epoch,
    "epoch: same dataset directory": _same_dataset_dir,
    "epoch: same dataset_id, other epoch id": _same_dataset_id,
    "epoch: one staging tree built twice": _one_tree_twice,
    "epoch: named shared inputs only": _named_inputs_only,
    "epoch: reversed dates": _reversed_dates,
    "epoch: generate dataset": _generate_dataset,
    # §9 frame
    "frame: config.source_frame edited": _config_source_frame,
    "frame: sim3_to_tls": _scale(
        lambda d: d["scale"].update(basis="sim3_to_tls"), "scale basis is 'sim3_to_tls'"
    ),
    "frame: known_target": _scale(
        lambda d: d["scale"].update(basis="known_target"), "scale basis is 'known_target'"
    ),
    "frame: no scale": _scale(lambda d: d.update(scale=None), "scale basis is None"),
    "frame: sim3_to_tls, section not re-cut": _scale(
        lambda d: d["scale"].update(basis="sim3_to_tls"), "", recut=False
    ),
    "frame: thresholds file {}": _thresholds(lambda t: ep.write_json(t, {}), "must name all of"),
    "frame: thresholds frame_gate {}": _thresholds(
        lambda t: ep.edit_json(t, lambda d: d.update(frame_gate={})), "missing datum_max_p90_m"
    ),
    "frame: thresholds typo": _thresholds(_rename_p90, "unknown datum_max_p90m"),
    "frame: thresholds significance non-null": _thresholds(
        lambda t: ep.edit_json(t, lambda d: d.update(significance={"k": 2})),
        "significance must be null",
    ),
    # §9 축·격자 (and 측정 "다른 end_m")
    "axis: independently extracted axes": _extracted_axes,
    "axis: bare series": _bare_series,
    "grid: thickness": _grid({"thickness_m": 0.25}, "thickness_m differs"),
    "grid: bins": _grid({"angle_bins": 36}, "angle_bins differs"),
    "grid: interval": _grid({"interval_m": 2.0}, "interval_m differs"),
    # 60 stations each, [0, 59] against [0.25, 59.25]: the same count, every station 0.25 m off
    "grid: stations shifted 0.25 m": _grid(
        {"start_m": 0.25, "end_m": 59.25},
        "station lists differ (max |Δs| 0.25 m)",
        grid_a={"end_m": 59.0},
    ),
    "grid: another end_m": _grid({"end_m": 50.0}, "station count differs"),
    "grid: range boundary off the grid": _stability_range(32.5, 36.0),
    "grid: range boundary beyond the axis": _stability_range(56.0, 64.0),
    # §9 누수 / 측정
    "leak: same surface on both sides": _same_surface,
    "leak: reached run not succeeded": _failed_run,
    "leak: another run in the surface run_dir": _another_run,
    "leak: both raw records from one raw cloud": _one_raw_cloud,
    "measure: both reference sections from one raw cloud": _one_reference_cloud,
    # §9 계산
    "compute: report training.run_id null": _report("training.run_id", None),
    "compute: report training.run_id other": _report("training.run_id", "not_this_epochs"),
    "compute: report dataset.dataset_hash null": _report("dataset.dataset_hash", None),
    "compute: report dataset.dataset_hash other": _report(
        "dataset.dataset_hash", "not_this_epochs"
    ),
    "compute: report reconstruction.surface_id null": _report("reconstruction.surface_id", None),
    "compute: report reconstruction.surface_id other": _report(
        "reconstruction.surface_id", "not_this_epochs"
    ),
}


@pytest.mark.parametrize("case", list(U_CASES), ids=list(U_CASES))
def test_a_section_9_u_refusal_is_exit_2_with_or_without_diagnostic_and_writes_nothing(
    pair, tmp_path_factory, request, tmp_path, case
):
    """§6 class table (U: no --diagnostic exemption), §7, §9: each U item of §9 through the CLI —
    exit 2 with and without --diagnostic, the refusal naming its check (and the fact behind it),
    and no record, the output directory not created."""
    c = SimpleNamespace(pair=pair, factory=tmp_path_factory, request=request)
    spec, check, why = U_CASES[case](c, tmp_path)
    for r in refused_u(tmp_path, spec, check):
        assert says(r, why), r.output


# ============================================================================ P: exit 3 after the record


def _dated(value: str | None):
    return lambda d: d["capture_epoch"].update(date=value)


def _undecidable_order(date_a: str | None, date_b: str | None):
    def build(pair, root):
        a = raw(pair.a)
        if date_a is not None:
            a = ep.tampered_epoch(pair.a, root / "a", manifest=_dated(date_a))
        b = ep.tampered_epoch(pair.b, root / "b", manifest=_dated(date_b))
        return write_spec(root, a, b)

    return build


def _reconstruction_b(pair, root):
    def edit(d):
        split = d["split"]
        split["train_groups"] = sorted(split["train_groups"] + split["test_groups"])
        split["test_groups"] = []
        split["geometry_holdout"]["points_excluded"] = False

    return write_spec(root, raw(pair.a), ep.tampered_epoch(pair.b, root / "b", manifest=edit))


def _holdout_b_30_40(pair, root):
    def edit(d):
        d["split"]["geometry_holdout"]["chainage_ranges_m"] = [[30.0, 40.0]]

    return write_spec(root, raw(pair.a), ep.tampered_epoch(pair.b, root / "b", manifest=edit))


def _edge_range(pair, root):
    ranges = [
        {
            **change_range("edge", 37.0, 40.0),
            "intent": "convergence",
            "expected_direction": "decrease",
        }
    ]
    return write_spec(root, surface(pair.a), surface(pair.b), change_ranges=ranges)


def _no_reports(pair, root):
    return write_spec(root, surface(pair.a, e2e_report=False), surface(pair.b, e2e_report=False))


#: id: (base, spec builder, target {check: status}, the P check the message names, fragment).
P_CASES = {
    "capture date missing": (
        "raw",
        _undecidable_order(None, None),
        {"capture_order": "undecidable"},
        "capture_order",
        "missing",
    ),
    "capture date yesterday": (
        "raw",
        _undecidable_order(None, "yesterday"),
        {"capture_order": "undecidable"},
        "capture_order",
        "not an ISO 8601",
    ),
    "capture date same day": (
        "raw",
        _undecidable_order(None, "2026-01-01"),
        {"capture_order": "undecidable"},
        "capture_order",
        "tie",
    ),
    "capture date naive vs aware": (
        "raw",
        _undecidable_order("2026-01-01T08:00:00", "2026-01-01T17:00:00+09:00"),
        {"capture_order": "undecidable"},
        "capture_order",
        "naive",
    ),
    "B on the reconstruction protocol": (
        "raw",
        _reconstruction_b,
        {"epoch_protocol": "refused"},
        "epoch_protocol",
        "geometry_holdout",
    ),
    "change range outside B's holdout": (
        "raw",
        _holdout_b_30_40,
        {"slab_containment": "refused"},
        "slab_containment",
        "evaluated over training chainage",
    ),
    "range end station's slab leaves the holdout": (
        "surface",
        _edge_range,
        {"slab_containment": "refused"},
        "slab_containment",
        "evaluated over training chainage",
    ),
    "no e2e report": (
        "surface",
        _no_reports,
        {"real_execution": "refused"},
        "frame_gate",
        "epoch b real_renderer_execution",
    ),
}


@pytest.mark.parametrize("case", list(P_CASES), ids=list(P_CASES))
def test_a_section_9_p_refusal_writes_its_diagnostic_record_and_exits_3(
    pair, surface_base, raw_base, tmp_path, case
):
    """§9 판정 단언 규칙 for the P items whose test was library-level only: the --diagnostic record
    through the CLI first (the target status, every other check as the base, the fragment in the
    target's reason), then exit 3 without --diagnostic, the message naming the first refused P
    check in §6 order. On the raw_cloud base the targets here (steps 11-13) come before step 14,
    so they decide the class themselves; on the surface base steps 6 and 10-15 pass. The missing
    report keeps ``real_execution`` refused as the base's own report does (its renderer was
    substituted), so the first P refusal stays ``frame_gate``; the record says which flags are
    false."""
    base_name, build, target, named, fragment = P_CASES[case]
    base = raw_base if base_name == "raw" else surface_base
    spec = build(pair, tmp_path)
    rec = diagnostic_record(tmp_path, spec)
    assert_target(rec, base, **target)
    ((check, _),) = target.items()
    assert fragment in rec.judgement.check(check).reason
    if check == "capture_order":
        assert rec.order_basis == "caller"
    if check == "slab_containment":
        assert any(
            n.startswith("slab_containment (refused): evaluated over training") for n in rec.notes
        )
    if case == "no e2e report":
        flags = rec.judgement.check("real_execution").evidence["false_flags"]
        assert "epoch a real_renderer_execution" in flags
        assert all(s.execution.e2e_report_sha256 is None for s in (rec.epoch_a, rec.epoch_b))
    check_change_record(rec)
    r = refused_without_diagnostic(tmp_path, spec, 3)
    assert says(r, "protocol violation:") and says(r, f"refused at check {named} (P)")
    assert says(r, f"{check} (")


# ============================================================================ E and N: the record, then exit 2 / 4


def test_a_dataset_centerline_csv_as_the_other_input_is_axis_not_common_and_exits_2(
    pair, raw_base, tmp_path_factory, tmp_path
):
    """§5.3 작업 흐름, §9 축 third item: B built from A's dataset ``centerline.csv`` passes every U
    check (the same axis bytes) and is refused at the input witness (step 6, E). The --diagnostic
    record says "axis not common"; without --diagnostic step 6 decides: exit 2."""
    c_a = pair.a.dataset_dir / "centerline.csv"
    b = ep.raw_epoch(
        tmp_path_factory,
        "neg_from_ca",
        plan(1, "chg_neg_from_ca_ep2", "ep2", "2026-03-01"),
        centerline={"file": str(c_a), "frame": "TLS_GLOBAL"},
    )
    spec = write_spec(tmp_path, raw(pair.a), raw(b))
    rec = diagnostic_record(tmp_path, spec)
    assert_target(rec, raw_base, axis_input_witness="refused")
    assert rec.axis.centerline_input_sha256 is None
    assert any(n.startswith("axis_input_witness (refused): axis not common") for n in rec.notes)
    r = refused_without_diagnostic(tmp_path, spec, 2)
    assert says(r, "refused at check axis_input_witness (E)")


def test_a_deleted_surface_reaches_no_run_writes_its_record_and_exits_2(
    pair, surface_base, tmp_path
):
    """§5.4-6, §9 누수 last item: B's surface deleted → no ``check_run``, ``compute`` null; the
    --diagnostic record has chunked, method_identity and real_execution refused for want of B's
    run (the base refuses the last two already) and section_evidence refused; exit 2 at
    section_evidence (§6 "run 이 없는 epoch": the run-dependent refusals do not decide)."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    shutil.rmtree(chain.surface_dir)
    spec = write_spec(tmp_path, surface(pair.a), chain_input(pair.b, chain))
    rec = diagnostic_record(tmp_path, spec)
    assert_target(rec, surface_base, chunked="refused", section_evidence="refused")
    assert rec.epoch_b.compute is None and rec.epoch_a.compute is not None
    for name in ("chunked", "method_identity", "real_execution"):
        assert rec.judgement.check(name).evidence["compute_null_roles"] == ["b"]
    r = refused_without_diagnostic(tmp_path, spec, 2)
    assert says(r, "refused at check section_evidence (E)") and says(r, "chunked (refused)")


def test_an_edited_area_refuses_section_evidence_and_exits_2(pair, surface_base, tmp_path):
    """§9 측정: ``area_m2`` edited in B's surface section record → the re-cut differs (E)."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")

    def edit(d):
        for sec in d["series"]["sections"]:
            if sec["chainage_m"] == 30.0:
                sec["area_m2"] += 0.25

    ep.edit_json(chain.sections, edit)
    spec = write_spec(tmp_path, surface(pair.a), chain_input(pair.b, chain))
    rec = diagnostic_record(tmp_path, spec)
    assert_target(rec, surface_base, section_evidence="refused")
    assert "epoch b" in rec.judgement.check("section_evidence").reason
    r = refused_without_diagnostic(tmp_path, spec, 2)
    assert says(r, "refused at check section_evidence (E)")


def test_a_surface_json_with_only_its_depth_source_edited_is_refused_through_the_cli(
    pair, surface_base, tmp_path
):
    """§9 측정 second item through the CLI: ``surface.json``'s ``depth_source`` edited, nothing
    else. The section record cut before the edit no longer matches its surface: step 3
    ``section_record`` (U), exit 2 with --diagnostic too, nothing written. Cut again from the
    edited surface, the depth source is re-derived instead: section_evidence refused (E), every
    other check as the surface base; exit 2."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")
    ep.edit_json(
        chain.surface_dir / "surface.json", lambda d: d.update(depth_source="external_unverified")
    )
    stale = write_spec(tmp_path / "stale", surface(pair.a), chain_input(pair.b, chain))
    for r in refused_u(tmp_path / "stale", stale, "section_record"):
        assert says(r, "is 'external_unverified'")
    recut = ep.cut_sections(
        pair.b.dataset_dir, chain.surface_dir, tmp_path / "sections_recut.json", surface=True
    )
    b = ep.epoch_input(pair.b, "surface", e2e_report=False, sections=str(recut))
    spec = write_spec(tmp_path / "recut", surface(pair.a), b)
    rec = diagnostic_record(tmp_path / "recut", spec)
    assert_target(rec, surface_base, section_evidence="refused")
    assert "external_unverified" in rec.judgement.check("section_evidence").reason
    r = refused_without_diagnostic(tmp_path / "recut", spec, 2)
    assert says(r, "refused at check section_evidence (E)")


@pytest.fixture(scope="module")
def holed_a_sections(pair, tmp_path_factory) -> Path:
    """Epoch A's raw cloud with no wall in ``HOLE_M``, cut on the same grid: station 26 invalid."""
    root = tmp_path_factory.mktemp("neg_holed_a")
    cloud, _ = ep.masked_tls_cloud(pair.a, root / "holed.ply", [HOLE_M])
    return ep.cut_sections(pair.a.dataset_dir, cloud, root / "sections_holed.json")


def test_an_invalid_station_in_a_change_range_is_a_gap_and_radial_delta_skips_it(
    pair, raw_base, holed_a_sections, tmp_path
):
    """§5.5, §9 측정 (A 의 invalid station; radial Δr 는 양쪽 관측 bin 만) on materialized data:
    the --diagnostic record has coverage_complete refused, every other check as the raw_cloud
    base, ΔV over the differenced spans only with the gap and B's lone station reported, and the
    radial Δr over the stations observed in both epochs — station 26 is not among them. Without
    --diagnostic, exit 2 (step 14 decides on this base) and the refusal list names coverage."""
    spec = write_spec(tmp_path, raw(pair.a, sections=str(holed_a_sections)), raw(pair.b))
    rec = diagnostic_record(tmp_path, spec)
    assert_target(rec, raw_base, coverage_complete="refused")
    st26 = next(s for s in rec.stations if s.chainage_m == 26.0)
    assert st26.valid_a is False and st26.valid_b is True and st26.delta_area_m2 is None
    (r,) = rec.change_ranges
    assert r.differenced_intervals_m == [(24.0, 25.0), (27.0, 28.0)]
    assert r.missing_intervals_m == [(25.0, 27.0)]
    assert r.b_only_intervals_m == [(26.0, 26.0)] and r.a_only_intervals_m == []
    assert r.delta_volume_m3 is not None
    radial = rec.diagnostics.radial_delta
    both = [s.chainage_m for s in rec.stations if s.valid_a and s.valid_b]
    assert [p["chainage_m"] for p in radial.per_station] == both and 26.0 not in both
    assert radial.bins_compared + radial.bins_excluded_interpolated == rec.grid.angle_bins * len(
        both
    )
    check_change_record(rec)
    out = refused_without_diagnostic(tmp_path, spec, 2)
    assert says(out, "refused at check section_evidence (E)") and says(
        out, "coverage_complete (refused)"
    )


def test_a_change_range_with_no_differenced_span_is_null_and_with_none_anywhere_nothing_is_written(
    pair, raw_base, holed_a_sections, tmp_path
):
    """§5.5 null-not-zero, §7 coverage_complete, §9 측정 fifth item through the CLI. Two change
    ranges, one with a differenced span and one ([25, 27], whose inner station 26 A lost) with
    none: the --diagnostic record carries ΔV null for the second, not 0.0. With only that range,
    no change range has a differenced segment, so even --diagnostic writes nothing: exit 2 in both
    modes, the output directory not created, the refusal list naming coverage_complete (§9: no
    record, so the message is where the target is seen)."""
    a = raw(pair.a, sections=str(holed_a_sections))
    two = [change_range("seen", 22.0, 24.0), change_range("hole", 25.0, 27.0)]
    rec = diagnostic_record(
        tmp_path / "two", write_spec(tmp_path / "two", a, raw(pair.b), change_ranges=two)
    )
    assert_target(rec, raw_base, coverage_complete="refused")
    seen, hole = rec.change_ranges
    assert seen.delta_volume_m3 is not None and seen.differenced_intervals_m == [(22.0, 24.0)]
    assert hole.delta_volume_m3 is None and hole.differenced_intervals_m == []
    assert hole.observed_sign is None and hole.missing_intervals_m == [(25.0, 27.0)]
    check_change_record(rec)

    spec = write_spec(
        tmp_path / "none", a, raw(pair.b), change_ranges=[change_range("hole", 25.0, 27.0)]
    )
    for diagnostic in (True, False):
        out = tmp_path / "none" / ("diag" if diagnostic else "claim")
        r = invoke(spec, out, diagnostic=diagnostic)
        assert r.exit_code == 2, r.output
        assert says(r, "coverage_complete (refused)")
        assert not out.exists()
    assert says(r, "refused at check section_evidence (E)")  # without --diagnostic: step 14


def test_a_legacy_chunk_id_run_is_not_yet_implemented_and_exits_4(pair, surface_base, tmp_path):
    """§5.7, §9 계산 last item: a 1.2 ``run.json`` with ``chunk`` null and only a ``chunk_id`` on
    B's reached run. The --diagnostic record names chunked refused (N) for B — and section_evidence
    refused, since a legacy chunk's views cannot be decided for the re-cut — every other check as
    the surface base; without --diagnostic exit 4 with the §5.7 message and nothing else."""
    chain = ep.fresh_surface_chain(pair.b, tmp_path / "chain")

    def legacy(d):
        d["schema_version"] = "1.2"
        for key in ("chunk", "remote_execution", "remote_sync"):
            d.pop(key, None)
        d["chunk_id"] = "legacy_c0"

    ep.edit_json(chain.run_dir / "run.json", legacy)
    spec = write_spec(tmp_path, surface(pair.a), chain_input(pair.b, chain))
    rec = diagnostic_record(tmp_path, spec)
    assert rec.judgement.check("chunked").evidence["chunk_bound_roles"] == ["b"]
    assert_target(rec, surface_base, chunked="refused", section_evidence="refused")
    assert rec.epoch_b.compute is not None and rec.epoch_b.compute.chunk is None
    assert rec.epoch_b.compute.chunk_id == "legacy_c0"
    r = refused_without_diagnostic(tmp_path, spec, 4, using=stream_runner())
    assert flat(r.stderr) == flat(f"not yet: {NYI_MESSAGE}")
    assert r.stdout == ""
