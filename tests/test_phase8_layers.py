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
    (tmp_path / "x.json").write_text("{}")  # an existing file: the plan rule must refuse it
    refused(
        view(
            ds, "--run", r0, "--chunk-set", tmp_path / "x.json", "--describe", tmp_path / "o.json"
        ),
        2,
        "needs --chunk-plan",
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


# ---------------------------------------------------------------- hostile-review regressions (§12.4)


def _axis(ds):
    from minegs.core.centerline import Centerline

    m = Manifest.load_dataset(ds)
    return m, Centerline.from_csv(ds / m.centerline.file, m.centerline.frame, m.centerline.source)


def test_review_rings_follow_the_contract_formula_and_interpolate_the_emptied_bins(
    synthetic, raw_sections, tmp_path
):
    """layers-wording-4: vertex k = T.apply([0, r cos θ_k, r sin θ_k]), θ_k = (k + 0.5)·2π/n,
    then T_local_from_tls (float64), cast to float32; the interpolated points are exactly the
    emptied bins of the edited station."""
    ds = synthetic.dataset_dir
    tls, sec = raw_sections
    raw = json.loads(sec.read_text())
    st = raw["series"]["sections"]
    j = next(i for i, s in enumerate(st) if s["valid"] and all(r is not None for r in s["radii_m"]))
    for k in (10, 11, 12):
        st[j]["radii_m"][k] = None
    st[j]["empty_bins"] = 3
    for i, s in enumerate(st):  # keep the fixture to one interpolated station
        if i != j and s["valid"] and s["empty_bins"]:
            s["valid"], s["area_m2"] = False, None
    edited = tmp_path / "e.json"
    edited.write_text(json.dumps(raw))
    scene = build_scene(ds, tls=tls, sections=[edited])
    m, axis = _axis(ds)
    n = raw["series"]["angle_bins"]
    theta = (np.arange(n) + 0.5) / n * 2 * np.pi
    want = []
    for s in st:
        if not s["valid"]:
            continue
        r = np.array([v if v is not None else np.nan for v in s["radii_m"]])
        miss = np.isnan(r)
        if miss.any():
            r = np.interp(theta, theta[~miss], r[~miss], period=2 * np.pi)
        T = axis.frame_at(float(s["chainage_m"]))
        pts = np.stack([np.zeros(n), r * np.cos(theta), r * np.sin(theta)], 1) @ T.R.T + T.t
        ring = np.vstack([pts, pts[:1]])
        want.append(np.stack([ring[:-1], ring[1:]], 1))
    TL = m.T_local_from_tls
    want = (np.concatenate(want) @ TL.R.T + TL.t).astype(np.float32)
    sid = raw["section_id"]
    assert np.array_equal(scene.layer(f"sections/{sid}").arrays["segments"], want)
    T = axis.frame_at(float(st[j]["chainage_m"]))
    r = np.array([v if v is not None else np.nan for v in st[j]["radii_m"]])
    miss = np.isnan(r)
    r = np.interp(theta, theta[~miss], r[~miss], period=2 * np.pi)
    pts = np.stack([np.zeros(n), r * np.cos(theta), r * np.sin(theta)], 1) @ T.R.T + T.t
    interp = ((pts[[10, 11, 12]]) @ TL.R.T + TL.t).astype(np.float32)
    assert np.array_equal(scene.layer(f"sections/{sid}/interpolated").arrays["points"], interp)


def test_review_section_stations_must_agree_with_themselves(synthetic, raw_sections, tmp_path):
    """layers-wording-3: a valid station with no observed bin, or a wrong empty_bins count."""
    ds = synthetic.dataset_dir
    tls, sec = raw_sections
    for name, edit in (
        (
            "allnone",
            lambda s: s.update(radii_m=[None] * len(s["radii_m"]), empty_bins=len(s["radii_m"])),
        ),
        ("count", lambda s: s.update(empty_bins=s["empty_bins"] + 2)),
    ):
        raw = json.loads(sec.read_text())
        edit(next(s for s in raw["series"]["sections"] if s["valid"]))
        p = tmp_path / f"{name}.json"
        p.write_text(json.dumps(raw))
        refused(view(ds, "--tls", tls, "--sections", p, "--describe", tmp_path / "o.json"), 2)


def test_review_section_sources_carry_a_digest(synthetic, raw_sections):
    """layers-wording-8 / binding-frames-12: a cited description pins which record was drawn."""
    tls, sec = raw_sections
    scene = build_scene(synthetic.dataset_dir, tls=tls, sections=[sec])
    sid = json.loads(sec.read_text())["section_id"]
    assert scene.layer(f"sections/{sid}").sources == [
        {"path": str(sec), "sha256": sha256_file(sec)}
    ]
    assert (
        "stored tangent vs recomputed" in scene.layer(f"sections/{sid}").notes[0]
    )  # layers-wording-11


def test_review_scrubber_ties_go_to_the_smaller_chainage_whatever_the_order(
    synthetic, raw_sections, tmp_path
):
    """layers-wording-9: reversed station order passes the grid check; the tie rule still holds."""
    ds = synthetic.dataset_dir
    tls, sec = raw_sections
    raw = json.loads(sec.read_text())
    raw["series"]["sections"] = raw["series"]["sections"][::-1]
    rev = tmp_path / "rev.json"
    rev.write_text(json.dumps(raw))
    ch = sorted(s["chainage_m"] for s in raw["series"]["sections"])
    mid = 0.5 * (ch[3] + ch[4])
    for path in (sec, rev):
        info = build_scene(ds, tls=tls, sections=[path]).scrubber.at(mid)
        assert info["sections"][0]["chainage_m"] == ch[3]
        assert info["sections"][0]["ring"] is None or info["sections"][0]["ring"].shape[1:] == (
            2,
            3,
        )


def test_review_the_scrubber_highlights_the_nearest_ring(synthetic, raw_sections, monkeypatch):
    """layers-wording-9 / adapter-ci-deps-5: the slider emphasises the selected station's ring."""
    from phase8_scene import install_recording_viser

    tls, sec = raw_sections
    scene = build_scene(synthetic.dataset_dir, tls=tls, sections=[sec], max_points=500)
    install_recording_viser(monkeypatch)
    from minegs.viz.viser_adapter import serve

    served = serve(scene, port=8140)
    sid = json.loads(sec.read_text())["section_id"]
    s = float(
        next(
            x["chainage_m"] for x in json.loads(sec.read_text())["series"]["sections"] if x["valid"]
        )
    )
    served.gui["slider"].value = s
    served.gui["slider"].fire()
    h = served.handles[f"scrubber/sections/{sid}"]
    want = scene.scrubber.at(s)["sections"][0]["ring"]
    assert h.visible is True and np.array_equal(h.points, want)


def test_review_heatmap_directions_reference_and_beyond_count(surfaces, staging_small, tmp_path):
    """layers-wording-5: each layer queries its own side against the complete other side."""
    from minegs.eval.geometry.metrics import nn_distances
    from minegs.eval.surface.models import load_surface

    ds = surfaces.dataset_dir
    tls = tls_global_of(staging_small, tmp_path / "tls.ply")
    scene = build_scene(ds, surface=surfaces.full, tls=tls, heatmap_max_m=0.05, max_points=10**7)
    m, axis = _axis(ds)
    lo, hi = m.split.geometry_holdout.chainage_ranges_m[0]
    TT, TL = m.T_tls_from_local, m.T_local_from_tls

    def region(p):
        s, _ = axis.project(p)
        return p[(s >= lo) & (s <= hi)]

    _, spath = load_surface(surfaces.full)
    surf = region(read_ply(spath).xyz @ TT.R.T + TT.t)
    ref_tls = region(read_ply(tls).xyz)
    for name, query, ref in (
        ("heatmap/surface_to_tls", surf, ref_tls),
        ("heatmap/tls_to_surface", ref_tls, surf),
    ):
        L = scene.layer(name)
        assert np.array_equal(L.arrays["points"], (query @ TL.R.T + TL.t).astype(np.float32))
        assert L.meta["reference_count"] == len(ref)
        d = nn_distances(query, ref, max_dist=0.05)
        assert f"beyond scale: {int((~np.isfinite(d)).sum())} point(s)" in " ".join(L.labels)
    refused(view(ds, "--surface", surfaces.full, "--tls", tls, "--heatmap-max-m", "inf",
                 "--describe", tmp_path / "o.json"), 2, "finite positive")  # fmt: skip


def test_review_t27_caps_surface_heatmap_and_interpolated_layers(
    surfaces, staging_small, synthetic, raw_sections, tmp_path
):
    """layers-wording-10: every point layer takes the cap and says k of N."""
    tls = tls_global_of(staging_small, tmp_path / "tls.ply")
    scene = build_scene(
        surfaces.dataset_dir, surface=surfaces.full, tls=tls, heatmap_max_m=0.5, max_points=30
    )
    for L in scene.layers:
        if L.kind == "points" and L.total > 30:
            assert L.shown == 30 and f"showing 30 of {L.total} (uniform, seed 0)" in L.labels, (
                L.name
            )
    rtls, sec = raw_sections
    raw = json.loads(sec.read_text())
    for s in raw["series"]["sections"]:
        if s["valid"]:
            for k in range(0, len(s["radii_m"]), 2):
                if s["radii_m"][k] is not None and sum(r is not None for r in s["radii_m"]) > 3:
                    s["radii_m"][k] = None
            s["empty_bins"] = sum(r is None for r in s["radii_m"])
    p = tmp_path / "holes.json"
    p.write_text(json.dumps(raw))
    sc = build_scene(synthetic.dataset_dir, tls=rtls, sections=[p], max_points=30)
    L = sc.layer(f"sections/{raw['section_id']}/interpolated")
    assert L.total > 30 and L.shown == 30 and L.selection == "uniform, seed 0"


def test_review_chunk_rows_without_a_test_before(chunked, tmp_path):
    """layers-wording-6: a set of another plan, a chunk_id not in the plan, a tampered plan."""
    sc, ds = chunked, chunked.dataset_dir
    c0, c1 = sc.plan.chunks[0], sc.plan.chunks[1]
    r0 = _chunk_run(sc, tmp_path, c0)
    sha0 = sha256_file(r0 / FINAL)
    other = _set(
        sc,
        tmp_path,
        {c0.chunk_id: ("run_" + c0.chunk_id, sha0)},
        plan_id="cplan_other",
        plan_digest="e" * 64,
    )
    refused(
        view(
            ds,
            "--run",
            r0,
            "--chunk-plan",
            sc.plan_path,
            "--chunk-set",
            other,
            "--describe",
            tmp_path / "o.json",
        ),
        2,
        "is for plan",
    )
    stray = _chunk_run(sc, tmp_path, c1, run_id="stray", chunk_id="K999")
    refused(
        view(ds, "--run", stray, "--chunk-plan", sc.plan_path, "--describe", tmp_path / "o.json"),
        2,
        "not in plan",
    )
    plan = json.loads(sc.plan_path.read_text())
    plan["chunks"][0]["core_range_m"][1] += 1.0
    forged = tmp_path / "forged_plan.json"
    forged.write_text(json.dumps(plan))
    refused(view(ds, "--run", r0, "--chunk-plan", forged, "--describe", tmp_path / "o.json"), 2)
    scene = build_scene(ds, runs=[r0], chunk_plan=sc.plan_path)
    band = scene.layer(f"chunks/{c0.chunk_id}/core")
    assert band.sources == [{"path": str(sc.plan_path), "sha256": sha256_file(sc.plan_path)}]


def test_reverify_tangent_deviation_is_signed_and_zero_is_undefined(
    synthetic, raw_sections, tmp_path
):
    """fix-correctness-07: a reversed tangent is 180 deg, a zero tangent has no direction."""
    tls, sec = raw_sections
    for name, edit, want in (
        ("rev", lambda t: [-x for x in t], "max 180.00 deg"),
        ("zero", lambda t: [0.0, 0.0, 0.0], "undefined"),
    ):
        raw = json.loads(sec.read_text())
        for s in raw["series"]["sections"]:
            s["tangent"] = edit(s["tangent"])
        p = tmp_path / f"{name}.json"
        p.write_text(json.dumps(raw))
        scene = build_scene(synthetic.dataset_dir, tls=tls, sections=[p])
        note = scene.layer(f"sections/{raw['section_id']}").notes[0]
        assert want in note, note


@pytest.mark.viz
def test_reverify_the_ring_highlight_is_drawn_where_the_ring_is(synthetic, raw_sections):
    """new-regressions-01 (real viser): the highlight is not a child of the scrubber marker, so
    no ancestor shifts its points; its points are the selected station's ring."""
    from minegs.viz.viser_adapter import serve

    tls, sec = raw_sections
    scene = build_scene(synthetic.dataset_dir, tls=tls, sections=[sec], max_points=500)
    served = serve(scene, port=0)
    try:
        st = json.loads(sec.read_text())["series"]["sections"]
        s = float(next(x["chainage_m"] for x in st if x["valid"]))
        served.gui["slider"].value = s
        sid = json.loads(sec.read_text())["section_id"]
        h = served.handles[f"scrubber/sections/{sid}"]
        assert np.array_equal(h.points, scene.scrubber.at(s)["sections"][0]["ring"])
        assert not h.name.startswith(served.handles["scrubber"].name + "/")
        positioned = [x.name for x in served.handles.values() if x is not None]
        assert not any(h.name.startswith(n + "/") for n in positioned if n != h.name)
    finally:
        served.stop()
