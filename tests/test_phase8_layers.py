"""Phase 8 C3b: layers drawn only from verified artifacts (surface, sections, chunks, heatmap).

docs/PHASE8_CONTRACT.md §5.3.2 and §8 T19–T25. The surfaces come from the Phase 1C chain
fixture (a substituted renderer; nothing here says a surface is accurate), the sections from
``minegs eval sections``, the chunk plan from Phase 5's ``build_chunk_plan``.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.manifest import Manifest
from minegs.core.pointcloud import PointCloud, read_ply, write_ply
from minegs.core.provenance import sha256_file, sha256_tree
from minegs.train.runner.base import DATASET_HASH_PATTERNS
from minegs.viz import wording
from minegs.viz.scene import build_scene
from typer.testing import CliRunner

from phase8_scene import FINAL, write_gaussian_run
from test_section_volume import _external_surface, _rendered_surface, cut

runner = CliRunner()


def view(*args):
    return runner.invoke(app, ["viz", "view", *map(str, args)])


def refused(res, code=2, match=None):
    assert res.exit_code == code, res.output
    assert res.exit_code != 1
    if match:
        assert match in " ".join(res.output.split()), res.output


def tls_global_of(staging, out: Path) -> Path:
    """The staging scan cloud as a TLS_GLOBAL file (dataset_small's SOURCE -> TLS is identity)."""
    write_ply(PointCloud(staging.points_source.xyz[::4], frame="TLS_GLOBAL"), out, xyz_dtype="f8")
    return out


@pytest.fixture(scope="module")
def surfaces(dataset_small, tmp_path_factory):
    """A minegs-rendered surface and an externally fused one over dataset_small (Phase 1C)."""
    from types import SimpleNamespace

    root = tmp_path_factory.mktemp("p8surf")
    ds = dataset_small.dataset_dir
    return SimpleNamespace(
        dataset_dir=ds,
        full=_rendered_surface(ds, root / "full", 7.0, "run_p8_full"),
        external=_external_surface(ds, root / "ext"),
    )


# ---------------------------------------------------------------- T19–T22 sections


@pytest.fixture(scope="module")
def raw_sections(synthetic, tmp_path_factory):
    """SectionRecords cut from the synthetic raw TLS file (TLS_GLOBAL, f8)."""
    root = tmp_path_factory.mktemp("p8sec")
    tls = synthetic.root / "raw" / "tls_full.ply"
    out = root / "sections.json"
    cut(tls, synthetic.dataset_dir, out, interval_m=2, thickness_m=0.5, angle_bins=72)
    return tls, out


def test_t19_only_section_records_of_this_dataset_are_drawn(
    synthetic, raw_sections, surfaces, tmp_path
):
    ds = synthetic.dataset_dir
    tls, sec = raw_sections
    bare = tmp_path / "bare.json"
    bare.write_text(json.dumps(json.loads(sec.read_text())["series"]))
    refused(
        view(ds, "--tls", tls, "--sections", bare, "--describe", tmp_path / "o.json"),
        2,
        "bare section series",
    )
    other = tmp_path / "other.json"
    cut(surfaces.full, surfaces.dataset_dir, other, interval_m=1, thickness_m=0.5, angle_bins=72)
    refused(view(ds, "--tls", tls, "--sections", other, "--describe", tmp_path / "o.json"), 2)
    for name, body in (
        ("change.json", {"schema_version": "1.0", "baseline": {}, "comparison": {}, "rows": []}),
        ("volume.json", {"volume": {"total_m3": 1.0}}),
        ("geometry.json", {"accuracy": {"rmse_m": 0.1}, "frame": "LOCAL_METRIC"}),
    ):
        (tmp_path / name).write_text(json.dumps(body))
        refused(
            view(
                ds, "--tls", tls, "--sections", tmp_path / name, "--describe", tmp_path / "o.json"
            ),
            2,
        )


def test_t20_rings_are_placed_from_the_axis_not_from_stored_centres(
    synthetic, raw_sections, tmp_path
):
    ds = synthetic.dataset_dir
    tls, sec = raw_sections
    base = build_scene(ds, tls=tls, sections=[sec])
    moved = tmp_path / "moved.json"
    raw = json.loads(sec.read_text())
    for s in raw["series"]["sections"]:
        s["center"] = [c + 10.0 for c in s["center"]]
        s["tangent"] = [0.0, 0.0, 1.0]
    moved.write_text(json.dumps(raw))
    again = build_scene(ds, tls=tls, sections=[moved])
    name = next(
        L.name for L in base.layers if L.name.startswith("sections/") and L.kind == "segments"
    )
    a, b = base.layer(name), again.layer(name)
    assert np.array_equal(a.arrays["segments"], b.arrays["segments"]) and len(a.arrays["segments"])
    assert any("information only" in n for n in b.notes)
    assert "max 0.000 m" in a.notes[0] and "max 0.000 m" not in b.notes[0]


def test_t21_invalid_stations_are_markers_and_empty_bins_are_marked_interpolated(
    synthetic, raw_sections, tmp_path
):
    ds = synthetic.dataset_dir
    tls, sec = raw_sections
    raw = json.loads(sec.read_text())
    stations = raw["series"]["sections"]
    valid = [
        i for i, s in enumerate(stations) if s["valid"] and all(r is not None for r in s["radii_m"])
    ]
    i_bad, i_gap = valid[0], valid[1]
    stations[i_bad]["radii_m"][:36] = [None] * 36
    stations[i_bad].update(valid=False, area_m2=None, empty_bins=36)
    stations[i_gap]["radii_m"][10:13] = [None] * 3
    stations[i_gap]["empty_bins"] = 3
    edited = tmp_path / "edited.json"
    edited.write_text(json.dumps(raw))
    scene = build_scene(ds, tls=tls, sections=[edited])
    sid = raw["section_id"]
    rings = scene.layer(f"sections/{sid}")
    n_valid = sum(1 for s in stations if s["valid"])
    assert rings.shown == n_valid and len(rings.arrays["segments"]) == n_valid * 72
    marks = scene.layer(f"sections/{sid}/unobserved")
    m = Manifest.load_dataset(ds)
    from minegs.core.centerline import Centerline

    axis = Centerline.from_csv(ds / m.centerline.file, m.centerline.frame, m.centerline.source)
    invalid = [s for s in stations if not s["valid"]]
    T = m.T_local_from_tls
    want = np.array([axis.frame_at(float(s["chainage_m"])).t for s in invalid]) @ T.R.T + T.t
    assert np.array_equal(marks.arrays["points"], want.astype(np.float32))
    interp = scene.layer(f"sections/{sid}/interpolated")
    assert interp.total == 3 + sum(
        sum(r is None for r in s["radii_m"])
        for j, s in enumerate(stations)
        if s["valid"] and j != i_gap
    )
    info = scene.scrubber.at(float(stations[i_bad]["chainage_m"]))
    entry = info["sections"][0]
    assert entry["valid"] is False and entry["area_m2"] is None
    assert entry["note"] == "as recorded, not re-derived"


def test_t22_a_raw_cloud_section_must_be_cut_from_this_scenes_tls(
    synthetic, raw_sections, tmp_path
):
    ds = synthetic.dataset_dir
    tls, sec = raw_sections
    # sections cut from a "Gaussian centre dump" (any other raw PLY)
    dump = tmp_path / "dump.ply"
    pc = read_ply(tls)
    write_ply(PointCloud(pc.xyz[::2], frame="TLS_GLOBAL"), dump, xyz_dtype="f8")
    dumped = tmp_path / "dumped.json"
    cut(dump, ds, dumped, interval_m=2, thickness_m=0.5, angle_bins=72)
    refused(
        view(ds, "--tls", tls, "--sections", dumped, "--describe", tmp_path / "o.json"),
        2,
        "Gaussian centre dump",
    )
    refused(view(ds, "--sections", sec, "--describe", tmp_path / "o.json"), 2, "not the --tls file")
    d = tmp_path / "ok.json"
    res = view(ds, "--tls", tls, "--sections", sec, "--describe", d)
    assert res.exit_code == 0, res.output
    layers = {L["name"]: L for L in json.loads(d.read_text())["layers"]}
    sid = json.loads(sec.read_text())["section_id"]
    assert layers[f"sections/{sid}"]["bindings"] == {"section_id": sid, "source_kind": "raw_cloud"}
    assert (
        "identity-checked; areas as recorded, not re-derived" in layers[f"sections/{sid}"]["labels"]
    )


# ---------------------------------------------------------------- T23 surface


def test_t23_only_a_verified_surface_is_a_surface(surfaces, tmp_path):
    ds = surfaces.dataset_dir
    run = tmp_path / "run"
    write_gaussian_run(ds, run, n=50)
    refused(view(ds, "--surface", run / "point_cloud", "--describe", tmp_path / "o.json"), 2)
    refused(view(ds, "--surface", run / FINAL, "--describe", tmp_path / "o.json"), 2)

    scene = build_scene(ds, surface=surfaces.full)
    L = next(x for x in scene.layers if x.name.startswith("surfaces/"))
    assert "depth_source re-derived: minegs_render" in L.labels
    assert not any("claim" in s for s in L.labels)

    tampered = tmp_path / "tampered"
    shutil.copytree(surfaces.full, tampered)
    pts = next(p for p in tampered.iterdir() if p.suffix == ".ply")
    pc = read_ply(pts)
    pc.xyz[0] += 0.5
    write_ply(pc, pts)
    refused(view(ds, "--surface", tampered, "--describe", tmp_path / "o.json"), 2)

    forged = tmp_path / "forged"
    shutil.copytree(surfaces.external, forged)
    sj = forged / "surface.json"
    raw = json.loads(sj.read_text())
    raw["depth_source"] = "minegs_render"
    sj.write_text(json.dumps(raw))
    scene = build_scene(ds, surface=forged)
    L = next(x for x in scene.layers if x.name.startswith("surfaces/"))
    assert any(s.startswith("depth_source not re-derived:") for s in L.labels)


# ---------------------------------------------------------------- T24 heatmap


def test_t24_the_heatmap_needs_a_verified_surface_and_tls_and_a_scale(
    surfaces, golden_gate_small, staging_small, tmp_path
):
    ds = surfaces.dataset_dir
    tls = tls_global_of(staging_small, tmp_path / "tls.ply")
    _, gg = golden_gate_small
    refused(
        view(ds, "--tls", tls, "--heatmap-max-m", "0.5", "--describe", tmp_path / "o.json"),
        2,
        "verified --surface",
    )
    refused(view(ds, "--surface", surfaces.full, "--golden-gate", gg, "--heatmap-max-m", "0.5",
                 "--describe", tmp_path / "o.json"), 2, "TLS_GLOBAL --tls")  # fmt: skip
    refused(view(ds, "--surface", surfaces.full, "--tls", tls, "--heatmap-all-chainage",
                 "--describe", tmp_path / "o.json"), 2, "needs --heatmap-max-m")  # fmt: skip

    scene = build_scene(ds, surface=surfaces.full, tls=tls, heatmap_max_m=0.5)
    layers = [L for L in scene.layers if L.name.startswith("heatmap/")]
    assert [L.name for L in layers] == ["heatmap/surface_to_tls", "heatmap/tls_to_surface"]
    m = Manifest.load_dataset(ds)
    from minegs.core.centerline import Centerline

    axis = Centerline.from_csv(ds / m.centerline.file, m.centerline.frame, m.centerline.source)
    T = m.T_tls_from_local
    for L in layers:
        assert "holdout chainage only" in L.labels
        assert any(s.startswith("colour scale 0..0.5 m; beyond scale:") for s in L.labels)
        s, _ = axis.project(L.arrays["points"].astype(np.float64) @ T.R.T + T.t)
        lo, hi = m.split.geometry_holdout.chainage_ranges_m[0]
        assert ((s >= lo - 1e-3) & (s <= hi + 1e-3)).all()
    wide = build_scene(
        ds, surface=surfaces.full, tls=tls, heatmap_max_m=0.5, heatmap_all_chainage=True
    )
    assert "includes trained geometry" in wide.layer("heatmap/tls_to_surface").labels

    # a dataset that declares no holdout has no default region
    bare = tmp_path / "bare"
    shutil.copytree(ds, bare)
    mj = json.loads((bare / "manifest.json").read_text())
    mj["split"]["geometry_holdout"] = None
    (bare / "manifest.json").write_text(json.dumps(mj, indent=2))
    surf = _external_surface(bare, tmp_path / "ext")
    with pytest.raises(ContractError, match="no holdout is declared"):
        build_scene(bare, surface=surf, tls=tls, heatmap_max_m=0.5)


# ---------------------------------------------------------------- T25 chunks


@pytest.fixture(scope="module")
def chunked(tmp_path_factory):
    from minegs.chunks.plan import build_chunk_plan

    from phase5_scene import CORE_M, OVERLAP_M, long_tunnel

    sc = long_tunnel(tmp_path_factory.mktemp("p8chunks"))
    sc.plan, sc.plan_path = build_chunk_plan(sc.dataset_dir, CORE_M, OVERLAP_M)
    return sc


def _chunk_run(sc, tmp_path, c, run_id=None, **over):
    chunk = {"chunk_id": c.chunk_id, "plan_id": sc.plan.plan_id, "plan_digest": sc.plan.plan_digest,
             "core_range_m": list(c.core_range_m), "support_range_m": list(c.support_range_m)}  # fmt: skip
    chunk.update(over)
    d = tmp_path / (run_id or f"run_{c.chunk_id}")
    write_gaussian_run(sc.dataset_dir, d, run_id=d.name, n=60, chunk=chunk)
    return d


def _set(sc, tmp_path, runs: dict, **over) -> Path:
    body = {
        "schema_version": "1.0", "chunk_set_id": "cs_p8", "plan_id": sc.plan.plan_id,
        "plan_digest": sc.plan.plan_digest, "dataset_id": "p5_long_tunnel",
        "dataset_hash": sha256_tree(sc.dataset_dir, DATASET_HASH_PATTERNS), "profile": {"name": "light"},
        "chunks": [{"chunk_id": c.chunk_id, "ordinal": i, "core_range_m": list(c.core_range_m),
                    "support_range_m": list(c.support_range_m), "run_id": runs[c.chunk_id][0] if c.chunk_id in runs else None,
                    "model": {"path": FINAL, "sha256": runs[c.chunk_id][1], "gaussian_count": 60} if c.chunk_id in runs else None}
                   for i, c in enumerate(sc.plan.chunks)],
        "complete": False, "requested_core_length_m": 1.0, "completed_core_length_m": 1.0,
        "coverage_fraction": 1.0, "provenance": {},
    }  # fmt: skip
    body.update(over)
    p = tmp_path / f"set_{len(list(tmp_path.glob('set_*')))}.json"
    p.write_text(json.dumps(body))
    return p


def test_t25_chunk_runs_are_separate_layers_bound_to_a_verified_plan(chunked, tmp_path):
    sc, ds = chunked, chunked.dataset_dir
    c0, c1 = sc.plan.chunks[0], sc.plan.chunks[1]
    r0, r1 = _chunk_run(sc, tmp_path, c0), _chunk_run(sc, tmp_path, c1)
    plan = sc.plan_path

    foreign = _chunk_run(sc, tmp_path, c1, run_id="foreign", plan_digest="f" * 64)
    refused(
        view(ds, "--run", foreign, "--chunk-plan", plan, "--describe", tmp_path / "o.json"),
        2,
        "not",
    )
    twice = _chunk_run(sc, tmp_path, c0, run_id="twice")
    refused(
        view(
            ds, "--run", r0, "--run", twice, "--chunk-plan", plan, "--describe", tmp_path / "o.json"
        ),
        2,
        "given twice",
    )
    plain = tmp_path / "plain"
    write_gaussian_run(ds, plain, n=20)
    refused(
        view(ds, "--run", plain, "--chunk-plan", plan, "--describe", tmp_path / "o.json"),
        2,
        "not a chunk run",
    )
    refused(
        view(
            ds, "--run", r0, "--chunk-set", tmp_path / "x.json", "--describe", tmp_path / "o.json"
        ),
        2,
    )

    sha0, sha1 = sha256_file(r0 / FINAL), sha256_file(r1 / FINAL)
    for runs, over, match in (
        ({c0.chunk_id: ("run_" + c0.chunk_id, None), c1.chunk_id: ("run_" + c1.chunk_id, sha1)}, {}, "records no model digest"),
        ({c0.chunk_id: ("run_" + c0.chunk_id, "0" * 64), c1.chunk_id: ("run_" + c1.chunk_id, sha1)}, {}, "is not the file in"),
        ({c0.chunk_id: ("someone", sha0), c1.chunk_id: ("run_" + c1.chunk_id, sha1)}, {}, "not the set's run"),
        ({c0.chunk_id: ("run_" + c0.chunk_id, sha0), c1.chunk_id: ("run_" + c1.chunk_id, sha1)}, {"dataset_id": "x"}, "another dataset"),
    ):  # fmt: skip
        cs = _set(sc, tmp_path, runs, **over)
        refused(view(ds, "--run", r0, "--run", r1, "--chunk-plan", plan, "--chunk-set", cs,
                     "--describe", tmp_path / "o.json"), 2, match)  # fmt: skip

    good = _set(
        sc,
        tmp_path,
        {c0.chunk_id: ("run_" + c0.chunk_id, sha0), c1.chunk_id: ("run_" + c1.chunk_id, sha1)},
    )
    scene = build_scene(ds, runs=[r0, r1], chunk_plan=plan, chunk_set=good, max_points=10_000)
    splats = [L for L in scene.layers if L.kind == "splats"]
    assert [L.bindings["chunk_id"] for L in splats] == [c0.chunk_id, c1.chunk_id]
    assert all(L.total == 60 for L in splats)
    assert not any(L.total == 120 for L in scene.layers)  # never concatenated
    assert wording.CHUNK_OVERLAP.format(k=2) in scene.description.banners
    bands = [L for L in scene.layers if L.name.startswith("chunks/")]
    unloaded = [c for c in sc.plan.chunks if c.chunk_id not in (c0.chunk_id, c1.chunk_id)]
    assert unloaded and all(
        any("no run loaded" in s for s in scene.layer(f"chunks/{c.chunk_id}/core").labels)
        for c in unloaded
    )
    assert len(bands) == 2 * len(sc.plan.chunks)
    parents = scene.description.provenance.parent_ids
    assert sc.plan.plan_id in parents and "cs_p8" in parents
    assert wording.violations(scene.description.minegs_strings()) == []
