"""Phase 8 C1/C2: the bound scene builder, ``viz view --describe`` and the loopback adapter.

docs/PHASE8_CONTRACT.md §8 T1–T18, T26–T29 (T30/T31 need real viser and are marked ``viz``).
Every refusal asserts its exact exit code and that it is not 1 (a bug); refusals on the serve
path also assert that no ``ViserServer`` was ever constructed (data is refused before viser).
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from minegs.cli.main import app
from minegs.core.centerline import Centerline
from minegs.core.errors import ContractError, FrameError
from minegs.core.manifest import Manifest
from minegs.core.pointcloud import PointCloud, read_ply, write_ply
from minegs.core.provenance import sha256_file
from minegs.train.runner.base import RunStatus
from minegs.viz import wording
from minegs.viz.scene import build_scene
from typer.testing import CliRunner

from phase8_scene import (
    FINAL,
    block_viser,
    gaussian_cloud,
    init_centre,
    install_recording_viser,
    write_gaussian_run,
)

runner = CliRunner()


def view(*args: str):
    return runner.invoke(app, ["viz", "view", *map(str, args)])


def refused(res, code: int = 2, match: str | None = None) -> None:
    assert res.exit_code == code, res.output
    assert res.exit_code != 1
    if match is not None:
        assert re.search(match, " ".join(res.output.split())), res.output


def describe(ds, tmp_path, *args) -> dict:
    out = tmp_path / f"scene_{len(list(tmp_path.glob('scene_*')))}.json"
    res = view(ds, *args, "--describe", out)
    assert res.exit_code == 0, res.output
    return json.loads(out.read_text())


@pytest.fixture
def ds(synthetic):
    return synthetic.dataset_dir


@pytest.fixture
def run(ds, tmp_path):
    run_dir = tmp_path / "runs" / "run_p8"
    write_gaussian_run(ds, run_dir)
    return run_dir


def copy_dataset(src: Path, dst: Path) -> Path:
    shutil.copytree(src, dst)
    return dst


def edit_manifest(ds: Path, fn) -> None:
    m = json.loads((ds / "manifest.json").read_text())
    fn(m)
    (ds / "manifest.json").write_text(json.dumps(m, indent=2))


# ---------------------------------------------------------------- T1–T7 run binding


def test_t1_a_directory_without_run_json_is_refused(ds, tmp_path):
    (tmp_path / "notarun").mkdir()
    refused(
        view(ds, "--run", tmp_path / "notarun", "--describe", tmp_path / "o.json"), 2, "no run.json"
    )
    refused(
        view(ds, "--run", tmp_path / "missing", "--describe", tmp_path / "o.json"),
        2,
        "does not exist",
    )
    assert not (tmp_path / "o.json").exists()


@pytest.mark.parametrize("status", [RunStatus.FAILED, RunStatus.PENDING])
def test_t2_an_unfinished_run_is_refused_naming_its_status(ds, tmp_path, status):
    write_gaussian_run(ds, tmp_path / "r", status=status)
    refused(view(ds, "--run", tmp_path / "r", "--describe", tmp_path / "o.json"), 2, status.value)


def test_t3_a_run_of_another_dataset_or_of_a_changed_dataset_is_refused(ds, tmp_path):
    write_gaussian_run(ds, tmp_path / "foreign", dataset_id="another_dataset")
    refused(
        view(ds, "--run", tmp_path / "foreign", "--describe", tmp_path / "o.json"),
        2,
        "another_dataset",
    )

    copy = copy_dataset(ds, tmp_path / "copy")
    write_gaussian_run(copy, tmp_path / "trained")
    img = sorted((copy / "images").iterdir())[0]
    data = bytearray(img.read_bytes())
    data[-1] ^= 0xFF  # one byte of one image changes after training
    img.write_bytes(bytes(data))
    refused(
        view(copy, "--run", tmp_path / "trained", "--describe", tmp_path / "o.json"),
        2,
        "two experiments",
    )


def test_t4_non_metric_outputs_are_refused(ds, tmp_path):
    write_gaussian_run(ds, tmp_path / "bi", frame_of_outputs="BACKEND_INTERNAL")
    refused(
        view(ds, "--run", tmp_path / "bi", "--describe", tmp_path / "o.json"), 2, "BACKEND_INTERNAL"
    )
    scaled = np.eye(4)
    scaled[:3, :3] *= 1.01
    write_gaussian_run(ds, tmp_path / "sc", T_local_from_internal=scaled.tolist())
    refused(
        view(ds, "--run", tmp_path / "sc", "--describe", tmp_path / "o.json"), 2, "non-identity"
    )


def test_t5_only_the_runs_own_final_model_is_accepted(ds, tmp_path):
    cases = {
        "null": dict(final_model=None),
        "notlisted": dict(outputs=[]),
        "dotdot": dict(final_model="../x.ply", outputs=["../x.ply"]),
        "backend": dict(
            final_model="backend_out/ply/point_cloud_6999.ply",
            outputs=["backend_out/ply/point_cloud_6999.ply"],
        ),
    }
    for name, over in cases.items():
        write_gaussian_run(ds, tmp_path / name, **over)
        if name == "dotdot":
            shutil.copy(tmp_path / name / FINAL, tmp_path / "x.ply")
        if name == "backend":
            dst = tmp_path / name / "backend_out/ply/point_cloud_6999.ply"
            dst.parent.mkdir(parents=True)
            shutil.copy(tmp_path / name / FINAL, dst)
        refused(view(ds, "--run", tmp_path / name, "--describe", tmp_path / "o.json"), 2)
    write_gaussian_run(ds, tmp_path / "gone")
    (tmp_path / "gone" / FINAL).unlink()
    refused(
        view(ds, "--run", tmp_path / "gone", "--describe", tmp_path / "o.json"), 2, "does not exist"
    )
    write_gaussian_run(ds, tmp_path / "link")
    real = tmp_path / "elsewhere.ply"
    shutil.move(tmp_path / "link" / FINAL, real)
    (tmp_path / "link" / FINAL).symlink_to(real)
    refused(
        view(ds, "--run", tmp_path / "link", "--describe", tmp_path / "o.json"),
        2,
        "under point_cloud",
    )


def test_t6_a_model_without_the_local_metric_comment_is_refused(ds, tmp_path):
    rec = write_gaussian_run(ds, tmp_path / "unk")
    pc = read_ply(tmp_path / "unk" / FINAL)
    pc.frame = "UNKNOWN"
    write_ply(pc, tmp_path / "unk" / FINAL)
    refused(view(ds, "--run", tmp_path / "unk", "--describe", tmp_path / "o.json"), 2, "UNKNOWN")

    # no comment line at all (as backend_out/ writes it) reads as UNKNOWN too
    write_gaussian_run(ds, tmp_path / "nocomment")
    p = tmp_path / "nocomment" / FINAL
    p.write_bytes(p.read_bytes().replace(b"comment minegs frame=LOCAL_METRIC\n", b"", 1))
    refused(
        view(ds, "--run", tmp_path / "nocomment", "--describe", tmp_path / "o.json"), 2, "UNKNOWN"
    )
    assert rec.final_model == FINAL


def test_t7_a_model_that_is_not_the_runs_final_count_is_refused(ds, tmp_path):
    write_gaussian_run(ds, tmp_path / "r", gaussian_count=199)
    refused(view(ds, "--run", tmp_path / "r", "--describe", tmp_path / "o.json"), 2, "199")


# ---------------------------------------------------------------- T8–T9 the model's layout


def _header_and_payload(path: Path) -> tuple[list[str], bytes]:
    data = path.read_bytes()
    end = data.index(b"end_header\n") + len(b"end_header\n")
    return data[:end].decode().splitlines(), data[end:]


def _rewrite(path: Path, lines: list[str], payload: bytes) -> None:
    path.write_bytes(("\n".join(lines) + "\n").encode() + payload)


def test_t8_a_model_outside_the_3dgs_layout_is_refused_not_a_keyerror(ds, tmp_path):
    centre = init_centre(ds)
    # opacity + scale_0 only: the base viewer's is_gaussian_cloud said yes, then KeyError
    thin = PointCloud(
        np.random.default_rng(0).normal(size=(10, 3)) + centre,
        extra={"opacity": np.zeros(10, "f4"), "scale_0": np.zeros(10, "f4")},
        frame="LOCAL_METRIC",
    )
    variants: dict[str, object] = {"thin": thin, "rest7": None, "uchar": None, "ascii": None,
                                   "bigendian": None, "list": None, "element": None, "comment": None}  # fmt: skip
    for name in variants:
        d = tmp_path / name
        if name == "thin":
            write_gaussian_run(ds, d, cloud=thin)
        elif name == "rest7":
            pc = gaussian_cloud(20, f_rest=7, center=centre)
            write_gaussian_run(ds, d, cloud=pc)
        else:
            write_gaussian_run(ds, d, n=20)
            p = d / FINAL
            lines, payload = _header_and_payload(p)
            if name == "uchar":
                lines.insert(lines.index("end_header"), "property uchar red")
                payload = b"".join(
                    payload[i * 4 * 62 : (i + 1) * 4 * 62] + b"\x07" for i in range(20)
                )
            elif name == "ascii":
                lines[1] = "format ascii 1.0"
            elif name == "bigendian":
                lines[1] = "format binary_big_endian 1.0"
            elif name == "list":
                lines.insert(lines.index("end_header"), "property list uchar int vertex_indices")
            elif name == "element":
                lines.insert(lines.index("end_header"), "element face 0")
            elif name == "comment":
                lines.insert(2, "comment made by some other tool")
            _rewrite(p, lines, payload)
        res = view(ds, "--run", d, "--describe", tmp_path / "o.json")
        refused(res, 2, "not a 3DGS model")
        assert "KeyError" not in res.output


def test_t9_non_finite_values_and_zero_quaternions_are_refused(ds, tmp_path):
    for name, col in (("nan", "scale_1"), ("zeroq", None)):
        pc = gaussian_cloud(30, center=init_centre(ds))
        if col:
            pc.extra[col][7] = np.nan
        else:
            for i in range(4):
                pc.extra[f"rot_{i}"][11] = 0.0
        write_gaussian_run(ds, tmp_path / name, cloud=pc)
        res = view(ds, "--run", tmp_path / name, "--describe", tmp_path / "o.json")
        refused(res, 2, "first index 7" if col else "zero quaternion")
    assert not (tmp_path / "o.json").exists()


# ---------------------------------------------------------------- T10–T13 frames


def test_t10_init_points_must_be_local_metric_or_left_out(ds, tmp_path):
    for label in ("UNKNOWN", "SFM_INTERNAL"):
        copy = copy_dataset(ds, tmp_path / label)
        pc = read_ply(copy / "init_points.ply")
        pc.frame = label
        write_ply(pc, copy / "init_points.ply")
        refused(view(copy, "--describe", tmp_path / "o.json"), 2, "--no-init")
        d = describe(copy, tmp_path, "--no-init")
        assert "init" not in [L["name"] for L in d["layers"]]
        assert any("--no-init" in s for s in d["not_loaded"])


def test_t11_tls_must_be_tls_global_and_is_hopped_in_float64(synthetic, ds, tmp_path):
    utm = synthetic.tls_points_global.xyz[:500]
    assert np.abs(utm).max() > 1e5  # UTM-scale, float32-hostile
    for label, match in (("UNKNOWN", "UNKNOWN, not a metric frame"), ("SFM_INTERNAL", "SFM_INTERNAL"),
                         ("LOCAL_METRIC", "--golden-gate")):  # fmt: skip
        p = tmp_path / f"{label}.ply"
        write_ply(PointCloud(utm, frame=label), p, xyz_dtype="f8")
        refused(view(ds, "--tls", p, "--describe", tmp_path / "o.json"), 2, match)
    p = tmp_path / "tls.ply"
    write_ply(PointCloud(utm, frame="TLS_GLOBAL"), p, xyz_dtype="f8")
    scene = build_scene(ds, tls=p)
    layer = scene.layer("tls")
    assert layer.frame_in == "TLS_GLOBAL" and layer.transform == "T_local_from_tls"
    assert np.abs(layer.arrays["points"]).max() <= 5000
    T = Manifest.load_dataset(ds).T_local_from_tls
    want = (utm @ T.R.T + T.t).astype(np.float32)
    assert np.array_equal(layer.arrays["points"], want)


def test_t12_a_tls_file_reaching_past_5000_m_is_refused_whole(synthetic, ds, tmp_path):
    utm = synthetic.tls_points_global.xyz[:100].copy()
    utm[3] += [6000.0, 0.0, 0.0]
    p = tmp_path / "far.ply"
    write_ply(PointCloud(utm, frame="TLS_GLOBAL"), p, xyz_dtype="f8")
    res = view(ds, "--tls", p, "--describe", tmp_path / "o.json")
    refused(res, 2, "layer tls")
    with pytest.raises(FrameError):
        build_scene(ds, tls=p)


def test_t13_tls_and_golden_gate_together_are_refused(ds, tmp_path, synthetic):
    p = tmp_path / "tls.ply"
    write_ply(
        PointCloud(synthetic.tls_points_global.xyz[:50], frame="TLS_GLOBAL"), p, xyz_dtype="f8"
    )
    (tmp_path / "gg").mkdir()
    refused(
        view(ds, "--tls", p, "--golden-gate", tmp_path / "gg", "--describe", tmp_path / "o.json"),
        2,
        "give one",
    )


# ---------------------------------------------------------------- T14–T15 golden gate


def test_t14_a_golden_gate_dir_is_bound_to_this_dataset(
    dataset_small, golden_gate_small, synthetic, tmp_path
):
    ds = dataset_small.dataset_dir
    _, gg = golden_gate_small
    from minegs.dataset.golden_gate import REPORT_FILE, TLS_SAMPLE_FILE

    d = describe(ds, tmp_path, "--golden-gate", gg)
    assert d["golden_gate"] == {"sample_digest": "verified"}
    assert d["verbatim"]["golden_gate"]["real_data_validation_status"] == "pending_human_inspection"

    # copied next to another dataset
    refused(
        view(synthetic.dataset_dir, "--golden-gate", gg, "--describe", tmp_path / "o.json"),
        2,
        "golden gate of dataset",
    )
    # the manifest changed since the gate ran
    copy = copy_dataset(ds, tmp_path / "edited")
    (copy / "manifest.json").write_text((copy / "manifest.json").read_text() + "\n")
    refused(
        view(copy, "--golden-gate", gg, "--describe", tmp_path / "o.json"), 2, "different manifest"
    )
    # the sample was replaced
    tam = tmp_path / "tampered"
    shutil.copytree(gg, tam)
    pc = read_ply(tam / TLS_SAMPLE_FILE)
    write_ply(PointCloud(pc.xyz[:-1], frame="LOCAL_METRIC"), tam / TLS_SAMPLE_FILE)
    refused(
        view(ds, "--golden-gate", tam, "--describe", tmp_path / "o.json"),
        2,
        "not the sample its report digested",
    )
    # report or sample missing
    for gone in (REPORT_FILE, TLS_SAMPLE_FILE):
        g = tmp_path / f"no_{gone}"
        shutil.copytree(gg, g)
        (g / gone).unlink()
        refused(view(ds, "--golden-gate", g, "--describe", tmp_path / "o.json"), 2, gone)

    # (positive) a report from before tls_sample_sha256 existed
    old = tmp_path / "old"
    shutil.copytree(gg, old)
    rep = json.loads((old / REPORT_FILE).read_text())
    del rep["tls_sample_sha256"]
    (old / REPORT_FILE).write_text(json.dumps(rep))
    d = describe(ds, tmp_path, "--golden-gate", old)
    assert d["golden_gate"] == {"sample_digest": "not digested by its report"}
    layer = next(L for L in d["layers"] if L["name"] == "golden_gate_sample")
    assert any("not digested" in s for s in layer["labels"])

    # (positive) a failed structural gate is shown, with its own problems verbatim
    fail = tmp_path / "fail"
    shutil.copytree(gg, fail)
    rep = json.loads((fail / REPORT_FILE).read_text())
    rep["structural_result"] = "fail"
    rep["structural_problems"] = ["camera centre lies outside the survey extent"]
    (fail / REPORT_FILE).write_text(json.dumps(rep))
    d = describe(ds, tmp_path, "--golden-gate", fail)
    assert any("structural_result is fail" in b for b in d["banners"])
    assert d["verbatim"]["golden_gate"]["structural_problems"] == rep["structural_problems"]


def test_t15_the_golden_gate_digests_its_sample_and_prints_the_bound_command(
    golden_gate_small, dataset_small
):
    from minegs.dataset.golden_gate import TLS_SAMPLE_FILE

    report, out = golden_gate_small
    assert report["tls_sample_sha256"] == sha256_file(out / TLS_SAMPLE_FILE)
    assert report["viser"] == f"minegs viz view {dataset_small.dataset_dir} --golden-gate {out}"
    assert "--tls" not in report["viser"]


# ---------------------------------------------------------------- T16–T18 centreline and cameras


def test_t16_the_centreline_is_read_inside_the_dataset_or_declared_absent(ds, tmp_path):
    copy = copy_dataset(ds, tmp_path / "ds")
    shutil.move(copy / "centerline.csv", tmp_path / "centerline.csv")  # only in the parent
    refused(view(copy, "--describe", tmp_path / "o.json"), 2, "inside the dataset")

    bare = copy_dataset(ds, tmp_path / "bare")
    edit_manifest(bare, lambda m: m.update(centerline=None))
    d = describe(bare, tmp_path)
    assert d["centerline"]["declared"] is False
    assert any("no centerline declared" in s for s in d["not_loaded"])
    assert "centerline" not in [L["name"] for L in d["layers"]]
    (tmp_path / "s.json").write_text("{}")
    refused(
        view(bare, "--sections", tmp_path / "s.json", "--describe", tmp_path / "o.json"),
        2,
        "no centerline",
    )
    refused(
        view(bare, "--chunk-plan", tmp_path / "s.json", "--describe", tmp_path / "o.json"),
        2,
        "no centerline",
    )
    with pytest.raises(ContractError, match="no centerline"):
        build_scene(bare, surface=tmp_path, tls=tmp_path / "s.json", heatmap_max_m=1.0)


def test_t17_the_centreline_layer_is_the_chainage_polyline_and_the_marker_is_point_at(ds):
    scene = build_scene(ds)
    m = Manifest.load_dataset(ds)
    cl = Centerline.from_csv(ds / m.centerline.file, m.centerline.frame, m.centerline.source)
    local = cl.transformed(m.T_local_from_tls, "LOCAL_METRIC")
    v = local.vertices
    want = np.stack([v[:-1], v[1:]], axis=1).astype(np.float32)
    assert np.array_equal(scene.layer("centerline").arrays["segments"], want)
    for s in (local.s_start, 12.34, 0.5 * (local.s_start + local.s_end), local.s_end):
        assert np.array_equal(scene.scrubber.at(s)["position"], local.point_at(s))
    assert scene.scrubber.at(40.0)["in_holdout"] and not scene.scrubber.at(10.0)["in_holdout"]


def test_t18_camera_roles_and_the_picker(ds, tmp_path, monkeypatch):
    copy = copy_dataset(ds, tmp_path / "ext")
    edit_manifest(copy, lambda m: m["split"]["geometry_holdout"].update(images_excluded=True))
    m = Manifest.load_dataset(copy)
    scene = build_scene(copy)
    cams = scene.layer("cameras")
    roles = dict(zip(cams.meta["names"], cams.meta["roles"], strict=True))
    excluded = set(m.images_of(m.split.train_groups)) - set(m.train_images())
    assert excluded, "the fixture must exclude some training images"
    assert {n for n, r in roles.items() if r == "holdout_excluded"} == excluded
    assert {n for n, r in roles.items() if r == "test"} == set(m.test_images())
    assert {n for n, r in roles.items() if r == "train"} == set(m.train_images())
    legend = scene.description.legend["camera_roles"]
    assert legend["holdout_excluded"] == len(excluded) and sum(legend.values()) == len(roles)

    rec = install_recording_viser(monkeypatch)
    from minegs.viz.viser_adapter import serve

    served = serve(scene, port=8123)
    picker = served.gui["picker"]
    name = cams.meta["names"][3]
    picker.value = name
    picker.fire()
    with_image = [
        k for k, h in served.handles.items() if k.startswith("cameras/") and h.image is not None
    ]
    assert with_image == [f"cameras/{name}"]
    assert any(c[1] == "add_image" for c in rec.calls)


# ---------------------------------------------------------------- T26–T27 wording and caps


def test_t26_minegs_wording_stays_inside_the_whitelist(dataset_small, golden_gate_small, tmp_path):
    ds = dataset_small.dataset_dir
    _, gg = golden_gate_small
    r1, r2 = tmp_path / "r1", tmp_path / "r2"
    write_gaussian_run(ds, r1, run_id="r1")
    write_gaussian_run(ds, r2, run_id="r2", seed=1)
    d = describe(ds, tmp_path, "--run", r1, "--run", r2, "--golden-gate", gg, "--max-points", "50")
    from minegs.viz.scene import SceneDescription

    desc = SceneDescription.model_validate(d)
    assert wording.SAME_DATASET_RUNS in desc.banners
    assert wording.violations(desc.minegs_strings()) == []
    for cmd in ("view", "overlay", "export", "verify-export"):
        res = runner.invoke(app, ["viz", cmd, "--help"])
        assert res.exit_code == 0
        assert wording.violations(res.output.splitlines()) == [], cmd
    # the guard itself bites, and only the whitelist is exempt
    assert wording.violations(["before and after", "merged chunk"])
    assert not wording.violations(list(wording.WHITELIST))
    # the whitelist constants live in viz/wording.py only
    root = Path(__file__).resolve().parents[1] / "minegs"
    for const in wording.WHITELIST:
        probe = max(const.split("{k}"), key=len)[:40]
        hits = [p for p in root.rglob("*.py") if probe in p.read_text()]
        assert hits == [root / "viz" / "wording.py"], (probe, hits)


def test_t27_every_capped_layer_says_k_of_n(ds, run, tmp_path, synthetic):
    p = tmp_path / "tls.ply"
    write_ply(
        PointCloud(synthetic.tls_points_global.xyz[:400], frame="TLS_GLOBAL"), p, xyz_dtype="f8"
    )
    scene = build_scene(ds, runs=[run], tls=p, max_points=50)
    for name in ("init", "runs/run_p8", "tls"):
        L = scene.layer(name)
        assert L.total > 50 and L.shown == 50 and L.selection == "uniform, seed 0"
        assert f"showing 50 of {L.total} (uniform, seed 0)" in L.labels
    splats = scene.layer("runs/run_p8").arrays
    assert all(len(v) == 50 for v in splats.values())
    # the cap is the PointCloud.subsample rule: same indices, same seed
    full = read_ply(ds / "init_points.ply")
    assert np.array_equal(
        scene.layer("init").arrays["points"], full.subsample(50, 0).xyz.astype(np.float32)
    )


def test_the_run_layer_is_one_splat_layer_per_run_never_concatenated(ds, tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    write_gaussian_run(ds, a, run_id="a", n=120)
    write_gaussian_run(ds, b, run_id="b", n=80, seed=2)
    scene = build_scene(ds, runs=[a, b])
    splats = [L for L in scene.layers if L.kind == "splats"]
    assert [(L.name, L.total) for L in splats] == [("runs/a", 120), ("runs/b", 80)]
    assert all(L.bindings["run_id"] in ("a", "b") for L in splats)
    assert all(
        "Gaussian splats, not a surface; view-independent DC colour" in L.labels for L in splats
    )


# ---------------------------------------------------------------- T28–T29 adapter and dependency


def test_t28_the_adapter_draws_float32_on_loopback_without_deprecated_kwargs(
    ds, run, tmp_path, monkeypatch, synthetic
):
    p = tmp_path / "tls.ply"
    write_ply(
        PointCloud(synthetic.tls_points_global.xyz[:300], frame="TLS_GLOBAL"), p, xyz_dtype="f8"
    )
    scene = build_scene(ds, runs=[run], tls=p)
    rec = install_recording_viser(monkeypatch)
    from minegs.viz.viser_adapter import serve

    served = serve(scene, port=8124)
    assert [s.host for s in rec.servers] == ["127.0.0.1"]
    assert served.url == "http://127.0.0.1:8124"
    clouds = [c for c in rec.calls if c[1] == "add_point_cloud"]
    assert clouds and all(c[3]["precision"] == "float32" for c in clouds)
    assert not [c for c in rec.calls if "line_width" in c[3]]
    for _, _, args, kw in rec.calls:
        for v in [*args, *kw.values()]:
            if isinstance(v, np.ndarray) and v.dtype.kind == "f":
                assert np.abs(v).max(initial=0) <= 5000
    assert any(c[1] == "add_gaussian_splats" for c in rec.calls)
    assert any(
        c[1] == "add_line_segments" and c[3]["thickness_units"] == "screen" for c in rec.calls
    )
    slider = served.gui["slider"]
    slider.value = 41.0
    slider.fire()
    assert np.allclose(served.handles["scrubber"].position, scene.scrubber.at(41.0)["position"])
    served.stop()
    assert rec.servers[0].stopped


def test_t29_data_refusal_comes_before_the_missing_viewer(ds, run, tmp_path, monkeypatch):
    block_viser(monkeypatch)
    res = view(ds, "--run", run)
    refused(res, 4, r"minegs\[viz\]")
    out = tmp_path / "scene.json"
    res = view(ds, "--run", run, "--describe", out)
    assert res.exit_code == 0, res.output
    json.loads(out.read_text())
    assert "{" not in res.output  # the JSON went to the file, not stdout
    refused(view(tmp_path / "no_such_dataset", "--run", run), 2, "does not exist")
    refused(view(ds, "--run", run, "--describe", out), 2, "already exists")


def test_refusals_on_the_serve_path_never_construct_a_server(ds, tmp_path, monkeypatch):
    rec = install_recording_viser(monkeypatch)
    write_gaussian_run(ds, tmp_path / "failed", status=RunStatus.FAILED)
    refused(view(ds, "--run", tmp_path / "failed"), 2, "failed")
    assert rec.servers == []


def test_a_describe_file_is_written_once_and_never_over(ds, tmp_path):
    out = tmp_path / "d.json"
    assert view(ds, "--describe", out).exit_code == 0
    before = out.read_bytes()
    refused(view(ds, "--describe", out), 2, "already exists")
    assert out.read_bytes() == before
    d = json.loads(before)
    assert d["display"]["frame"] == "LOCAL_METRIC" and d["display"]["offset"] == [0.0, 0.0, 0.0]
    assert d["display"]["point_precision"] == "float32"
    assert wording.DISPLAY_ONLY in d["banners"]
    # docs/PHASE8_CONTRACT.md §5.3.4 (PO decision 2026-12-13): the banner says what the viewer does
    # not show, not that Phase 7 is missing
    assert wording.DISPLAY_ONLY == (
        "Display only: nothing shown here is a measurement or an accuracy claim, and no change "
        "between captures is shown (the viewer does not show change)."
    )
    assert "Phase 7" not in " ".join(d["banners"])
    assert d["provenance"]["parent_ids"] == [d["dataset"]["dataset_id"]]


def test_the_old_cli_spellings_are_usage_errors(ds, tmp_path):
    res = view(ds, "--run-ply", tmp_path / "x.ply")
    refused(res, 2)


# ---------------------------------------------------------------- T30–T31 (viz job, real viser)


@pytest.mark.viz
def test_t30_a_real_loopback_server_reports_its_actual_port(ds, run):
    import socket

    from minegs.viz.viser_adapter import serve

    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen()
    taken = s.getsockname()[1]
    try:
        served_scene = build_scene(ds, runs=[run], max_points=2000)
        served = serve(served_scene, port=taken)
        try:
            port = served.server.get_port()
            assert port != taken and served.url == f"http://127.0.0.1:{port}"
            assert served.server.get_host() == "127.0.0.1"
            for L in served_scene.layers:  # every layer drew what it says it shows
                if L.kind in ("frustums", "markers"):
                    assert len(served.members[L.name]) == L.shown, L.name
                elif L.kind == "segments" and not len(L.arrays["segments"]):
                    assert served.members[L.name] == [], L.name
                else:
                    assert served.handles[L.name] is not None, L.name
            # the callbacks run against real viser 1.1.1 (synchronously on assignment)
            name = served_scene.layer("cameras").meta["names"][1]
            served.gui["picker"].value = name
            assert served.handles[f"cameras/{name}"].image is not None
            assert served.gui["image"].label == name
            served.gui["picker"].value = "(none)"
            assert served.gui["image"].visible is False
            served.gui["slider"].value = 30.0
            assert np.allclose(
                served.handles["scrubber"].position, served_scene.scrubber.at(30.0)["position"]
            )
            box = served.gui["layer:init"]
            box.value = False
            assert all(h.visible is False for h in served.members["init"])
        finally:
            served.stop()
    finally:
        s.close()


@pytest.mark.viz
def test_t31_the_viser_signatures_the_adapter_relies_on():
    import inspect
    import typing

    import viser
    from viser._gui_api import GuiApi
    from viser._scene_api import SceneApi
    from viser._scene_handles import CameraFrustumHandle

    def params(fn):
        return inspect.signature(fn).parameters

    assert {"host", "port"} <= set(params(viser.ViserServer.__init__))
    for m in ("get_host", "get_port", "stop"):
        assert callable(getattr(viser.ViserServer, m))
    assert "direction" in params(SceneApi.set_up_direction)
    pc = params(SceneApi.add_point_cloud)
    assert "precision" in pc
    hints = typing.get_type_hints(SceneApi.add_point_cloud)
    assert "float32" in typing.get_args(hints["precision"])
    assert {"centers", "covariances", "rgbs", "opacities"} <= set(
        params(SceneApi.add_gaussian_splats)
    )
    assert {"image", "thickness"} <= set(params(SceneApi.add_camera_frustum))
    assert isinstance(CameraFrustumHandle.image, property) and CameraFrustumHandle.image.fset
    assert {"points", "colors", "thickness", "thickness_units"} <= set(
        params(SceneApi.add_line_segments)
    )
    assert callable(SceneApi.add_icosphere)
    for m in (
        "add_folder",
        "add_checkbox",
        "add_slider",
        "add_dropdown",
        "add_image",
        "add_markdown",
    ):
        assert callable(getattr(GuiApi, m))


# ---------------------------------------------------------------- hostile-review regressions (§12.4)


def test_review_a_symlinked_point_cloud_directory_is_refused(ds, tmp_path):
    """binding-frames-01: the anchor is the run itself, not where point_cloud/ points."""
    write_gaussian_run(ds, tmp_path / "r")
    shutil.move(tmp_path / "r" / "point_cloud", tmp_path / "elsewhere")
    (tmp_path / "r" / "point_cloud").symlink_to(tmp_path / "elsewhere")
    refused(
        view(ds, "--run", tmp_path / "r", "--describe", tmp_path / "o.json"), 2, "under point_cloud"
    )
    res = runner.invoke(app, ["viz", "export", str(tmp_path / "r"), "--dataset", str(ds), "--format",
                              "ply", "--out-root", str(tmp_path / "e")])  # fmt: skip
    refused(res, 2, "under point_cloud")


def test_review_input_values_with_guard_words_are_shown_not_refused(ds, tmp_path):
    """binding-frames-02 / layers-wording-1: ids, profile names and paths are input, not wording."""
    write_gaussian_run(ds, tmp_path / "r", run_id="run-after-merge", profile={"name": "after-fix"})
    copy = copy_dataset(ds, tmp_path / "ds")
    shutil.move(copy / "centerline.csv", copy / "centerline-before.csv")
    edit_manifest(copy, lambda m: m["centerline"].update(file="centerline-before.csv"))
    write_gaussian_run(copy, tmp_path / "r2", run_id="validated-change", profile={"name": "x"})
    d = describe(ds, tmp_path, "--run", tmp_path / "r")
    layer = next(L for L in d["layers"] if L["name"] == "runs/run-after-merge")
    assert layer["name_template"] == "runs/{run_id}" and layer["values"]["profile"] == "after-fix"
    assert "profile {profile}" in layer["labels"]
    d2 = describe(copy, tmp_path, "--run", tmp_path / "r2")
    assert d2["verbatim"]["paths"]["centerline"] == "centerline-before.csv"
    from minegs.viz.scene import SceneDescription

    assert wording.violations(SceneDescription.model_validate(d2).minegs_strings()) == []


def test_review_the_guard_walks_keys_and_every_minegs_field(ds):
    """layers-wording-7: legend keys, golden_gate, kind/selection/frame_in are minegs text."""
    from minegs.viz.scene import SceneDescription

    scene = build_scene(ds)
    d = scene.description.model_dump(mode="json")
    d["legend"]["camera_roles"]["before"] = 1
    d["layers"][0]["selection"] = "merged"
    d["golden_gate"] = {"sample_digest": "validated"}
    bad = wording.violations(SceneDescription.model_validate(d).minegs_strings())
    assert {"before", "merged", "validated"} <= set(bad)


def test_review_float32_refusal_does_not_depend_on_the_display_cap(ds, tmp_path):
    """binding-frames-03: a far Gaussian or init point is refused even when the cap hides it."""
    pc = gaussian_cloud(200, center=init_centre(ds))
    pc.xyz[150] = [6000.0, 0.0, 0.0]
    pc.check_float32_safe = lambda: None  # write_ply itself refuses this; write it anyway
    write_gaussian_run(ds, tmp_path / "r", cloud=pc)
    refused(view(ds, "--run", tmp_path / "r", "--max-points", "10", "--describe", tmp_path / "o.json"),
            2, "layer runs/run_p8")  # fmt: skip
    copy = copy_dataset(ds, tmp_path / "ds")
    init = read_ply(copy / "init_points.ply")
    init.xyz[-1] = [7000.0, 0.0, 0.0]
    init.check_float32_safe = lambda: None
    write_ply(init, copy / "init_points.ply")
    refused(view(copy, "--max-points", "10", "--describe", tmp_path / "o.json"), 2, "layer init")


def test_review_malformed_golden_gate_reports_exit_2(dataset_small, golden_gate_small, tmp_path):
    """binding-frames-04 / -09."""
    from minegs.dataset.golden_gate import REPORT_FILE, TLS_SAMPLE_FILE

    ds = dataset_small.dataset_dir
    _, gg = golden_gate_small
    good = json.loads((gg / REPORT_FILE).read_text())
    cases = {
        "notjson": "{oops",
        "list": "[]",
        "hashes": json.dumps({**good, "input_hashes": ["x"]}),
        "digest": json.dumps({**good, "tls_sample_sha256": 12345}),
    }
    for name, text in cases.items():
        d = tmp_path / name
        shutil.copytree(gg, d)
        (d / REPORT_FILE).write_text(text)
        refused(view(ds, "--golden-gate", d, "--describe", tmp_path / "o.json"), 2)
    # an older report (no digest) with a relabelled sample: only the frame check stands
    for label in ("TLS_GLOBAL", "UNKNOWN"):
        d = tmp_path / f"relabel_{label}"
        shutil.copytree(gg, d)
        rep = dict(good)
        del rep["tls_sample_sha256"]
        (d / REPORT_FILE).write_text(json.dumps(rep))
        pc = read_ply(d / TLS_SAMPLE_FILE)
        pc.frame = label
        write_ply(pc, d / TLS_SAMPLE_FILE)
        refused(
            view(ds, "--golden-gate", d, "--describe", tmp_path / "o.json"), 2, "golden-gate sample"
        )


def test_review_malformed_inputs_exit_2(ds, synthetic, tmp_path):
    """binding-frames-05: a truncated PLY, a directory as --tls, an unreadable centreline."""
    p = tmp_path / "tls.ply"
    write_ply(
        PointCloud(synthetic.tls_points_global.xyz[:100], frame="TLS_GLOBAL"), p, xyz_dtype="f8"
    )
    p.write_bytes(p.read_bytes()[:-50])
    refused(view(ds, "--tls", p, "--describe", tmp_path / "o.json"), 2, "not a readable PLY")
    refused(view(ds, "--tls", tmp_path, "--describe", tmp_path / "o.json"), 2, "not a file")
    copy = copy_dataset(ds, tmp_path / "ds")
    (copy / "centerline.csv").write_text("foo,bar,baz\n1,2\n")
    refused(view(copy, "--describe", tmp_path / "o.json"), 2)
    init = copy_dataset(ds, tmp_path / "ds2")
    (init / "init_points.ply").write_bytes((init / "init_points.ply").read_bytes()[:-100])
    refused(view(init, "--describe", tmp_path / "o.json"), 2, "not a readable PLY")
    broken = tmp_path / "brokenrun"
    write_gaussian_run(ds, broken)
    (broken / "run.json").write_text("{not json")
    refused(view(ds, "--run", broken, "--describe", tmp_path / "o.json"), 2)


def test_review_one_frame_comment_and_one_format_line(ds, tmp_path):
    """binding-frames-07 / export-formats-13: a second label cannot overrule the first."""
    for name, insert in (
        ("frames", "comment minegs frame=TLS_GLOBAL"),
        ("formats", "format ascii 1.0"),
    ):
        write_gaussian_run(ds, tmp_path / name, n=20)
        p = tmp_path / name / FINAL
        lines, payload = _header_and_payload(p)
        lines.insert(1, insert)
        _rewrite(p, lines, payload)
        refused(
            view(ds, "--run", tmp_path / name, "--describe", tmp_path / "o.json"),
            2,
            "more than one",
        )


def test_review_the_same_run_twice_is_refused(ds, run, tmp_path):
    """binding-frames-08: one run is one layer."""
    refused(
        view(ds, "--run", run, "--run", run, "--describe", tmp_path / "o.json"), 2, "given twice"
    )
    other = tmp_path / "other"
    write_gaussian_run(ds, other, seed=5)  # same run_id "run_p8", different directory
    refused(
        view(ds, "--run", run, "--run", other, "--describe", tmp_path / "o.json"), 2, "given twice"
    )


def test_review_the_gui_shows_labels_notes_and_the_legend(ds, run, monkeypatch):
    """layers-wording-2 / adapter-ci-deps-1: what --describe records is on screen too."""
    scene = build_scene(ds, runs=[run], max_points=50)
    rec = install_recording_viser(monkeypatch)
    from minegs.viz.viser_adapter import serve

    serve(scene, port=8130)
    shown = " ".join(
        str(a) for _, m, args, kw in rec.calls if m == "add_markdown" for a in [*args, *kw.values()]
    )
    for text in ("Gaussian splats, not a surface", "showing 50 of", "uniform, seed 0", "train:",
                 "holdout (not trained)", "camera roles", "interpolated section bin", "run_p8"):  # fmt: skip
        assert text in shown, text


def test_review_the_picker_relabels_and_hides_the_image(ds, monkeypatch):
    """adapter-ci-deps-2: the panel never shows one camera's pixels under another's name."""
    scene = build_scene(ds)
    install_recording_viser(monkeypatch)
    from minegs.viz.viser_adapter import serve

    served = serve(scene, port=8131)
    pick = served.gui["picker"]
    a, b = scene.layer("cameras").meta["names"][:2]
    pick.value = a
    pick.fire()
    pick.value = b
    pick.fire()
    assert served.gui["image"].label == b and served.gui["image"].visible is True
    pick.value = "(none)"
    pick.fire()
    assert served.gui["image"].visible is False
    assert all(served.handles[f"cameras/{n}"].image is None for n in (a, b))


def test_review_checkboxes_toggle_only_their_own_layer(ds, monkeypatch, tmp_path, synthetic):
    """adapter-ci-deps-9: a parent name prefix does not capture child layers."""
    scene = build_scene(ds)
    install_recording_viser(monkeypatch)
    from minegs.viz.viser_adapter import serve

    served = serve(scene, port=8132)
    box = served.gui["layer:cameras"]
    box.value = False
    box.fire()
    assert all(h.visible is False for h in served.members["cameras"])
    assert all(h.visible is True for h in served.members["init"])


def test_review_an_out_of_range_port_is_refused_before_viser(ds, monkeypatch):
    """adapter-ci-deps-3: viser's server thread would die and the CLI hang."""
    rec = install_recording_viser(monkeypatch)
    _no_wait(monkeypatch)
    for port in ("70000", "-5"):
        refused(view(ds, f"--port={port}"), 2, "not a TCP port")
    assert rec.servers == []


def test_review_an_incompatible_viser_is_a_missing_dependency(ds, monkeypatch):
    """adapter-ci-deps-4: viser 0.2.x lacks the API; that is the extra's problem (exit 4)."""
    rec = install_recording_viser(monkeypatch)
    import sys

    sys.modules["viser"].__version__ = "0.2.7"
    _no_wait(monkeypatch)
    refused(view(ds), 4, "viser>=1.1.1,<1.2")
    assert rec.servers == []


def test_review_the_serve_path_prints_the_url_and_stops_on_ctrl_c(ds, monkeypatch):
    """adapter-ci-deps-8: the successful CLI serve path, end to end with the stand-in."""
    rec = install_recording_viser(monkeypatch)
    import minegs.viz.viser_adapter as adapter

    def interrupt(_):
        raise KeyboardInterrupt

    # only the adapter's own clock: other code (subprocess waits) keeps the real time.sleep
    monkeypatch.setattr(adapter, "time", SimpleNamespace(sleep=interrupt))
    res = view(ds, "--port", "8133")
    assert res.exit_code == 0, res.output
    assert "http://127.0.0.1:8133" in res.output
    assert [s.stopped for s in rec.servers] == [True]


@pytest.mark.parametrize("case", ["frame", "far", "foreign_gg", "describe_exists"])
def test_review_serve_path_refusals_never_construct_a_server(
    ds, synthetic, tmp_path, monkeypatch, case, golden_gate_small
):
    """adapter-ci-deps-12: AD-2 ordering on several §7 rows, not one."""
    rec = install_recording_viser(monkeypatch)
    if case == "frame":
        p = tmp_path / "t.ply"
        write_ply(
            PointCloud(synthetic.tls_points_global.xyz[:50], frame="UNKNOWN"), p, xyz_dtype="f8"
        )
        args = ["--tls", p]
    elif case == "far":
        utm = synthetic.tls_points_global.xyz[:50].copy()
        utm[0] += [9000.0, 0, 0]
        p = tmp_path / "t.ply"
        write_ply(PointCloud(utm, frame="TLS_GLOBAL"), p, xyz_dtype="f8")
        args = ["--tls", p]
    elif case == "foreign_gg":
        args = ["--golden-gate", golden_gate_small[1]]
    else:
        (tmp_path / "d.json").write_text("{}")
        args = ["--describe", tmp_path / "d.json"]
    refused(view(ds, *args), 2)
    assert rec.servers == []


def test_review_t27_caps_golden_gate_samples_too(dataset_small, golden_gate_small, tmp_path):
    """layers-wording-10 (part): the cap and its label reach the golden-gate sample layer."""
    _, gg = golden_gate_small
    scene = build_scene(dataset_small.dataset_dir, golden_gate=gg, max_points=40)
    L = scene.layer("golden_gate_sample")
    assert L.shown == 40 < L.total and f"showing 40 of {L.total} (uniform, seed 0)" in L.labels


def _no_wait(monkeypatch) -> None:
    """A regression must fail, not block in wait(): the adapter's clock raises Ctrl-C at once."""
    import minegs.viz.viser_adapter as adapter

    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(adapter, "time", SimpleNamespace(sleep=interrupt))


# ---------------------------------------------------------------- re-verification regressions


def test_reverify_a_port_walk_past_65535_is_refused_not_a_hang(ds, monkeypatch):
    """fix-correctness-02 / new-regressions-03: viser would die on 65536 and the CLI block."""
    import socket

    rec = install_recording_viser(monkeypatch)
    _no_wait(monkeypatch)
    with socket.socket() as held:
        held.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
        held.bind(("127.0.0.1", 65535))
        held.listen()
        refused(view(ds, "--no-init", "--port", "65535"), 2, "no port from 65535")
    assert rec.servers == []
    from minegs.viz.viser_adapter import bindable_port

    with socket.socket() as held:
        held.bind(("127.0.0.1", 0))
        held.listen()
        taken = held.getsockname()[1]
        if taken < 65535:
            assert bindable_port(taken) > taken  # the walk moves on, as viser's would


def test_reverify_tls_and_init_carry_one_minegs_frame_label(ds, synthetic, tmp_path):
    """fix-correctness-03: read_ply keeps the last frame= comment of any tool; the viewer does not."""
    p = tmp_path / "t.ply"
    write_ply(
        PointCloud(synthetic.tls_points_global.xyz[:50], frame="LOCAL_METRIC"), p, xyz_dtype="f8"
    )
    lines, payload = _header_and_payload(p)
    lines.insert(
        lines.index("comment minegs frame=LOCAL_METRIC") + 1, "comment minegs frame=TLS_GLOBAL"
    )
    _rewrite(p, lines, payload)
    refused(view(ds, "--tls", p, "--describe", tmp_path / "o.json"), 2, "2 frame labels")
    q = tmp_path / "other.ply"
    write_ply(
        PointCloud(synthetic.tls_points_global.xyz[:50], frame="TLS_GLOBAL"), q, xyz_dtype="f8"
    )
    lines, payload = _header_and_payload(q)
    lines[lines.index("comment minegs frame=TLS_GLOBAL")] = "comment othertool frame=TLS_GLOBAL"
    _rewrite(q, lines, payload)
    refused(
        view(ds, "--tls", q, "--describe", tmp_path / "o.json"), 2, "not a minegs frame comment"
    )


def test_reverify_gui_markdown_shows_input_values_as_written(ds, tmp_path, monkeypatch):
    """new-regressions-02 / -04: input values sit in code spans (viser renders raw HTML) and are
    filled in one pass (a run named "{profile}" is shown as "{profile}")."""
    write_gaussian_run(ds, tmp_path / "r", run_id="{profile}", profile={"name": "<b>x</b>*y*"})
    scene = build_scene(ds, runs=[tmp_path / "r"])
    layer = scene.layer("runs/{profile}")
    assert layer.shown_labels()[:2] == ["{profile}", "profile <b>x</b>*y*"]
    rec = install_recording_viser(monkeypatch)
    from minegs.viz.viser_adapter import serve

    serve(scene, port=0)
    md = " ".join(
        str(a) for _, m, args, kw in rec.calls if m == "add_markdown" for a in [*args, *kw.values()]
    )
    assert "profile ` <b>x</b>*y* `" in md and "- <b>" not in md


def test_reverify_layers_are_flat_scene_nodes(ds, tmp_path, monkeypatch, synthetic):
    """new-regressions-05 / fix-correctness-04: no layer node is a viser child of another, so a
    parent's checkbox cannot hide a sub-layer whose own box stays checked."""
    from minegs.viz.viser_adapter import node

    scene = build_scene(ds)
    names = [node(L.name) for L in scene.layers] + [
        node("sections/x"),
        node("sections/x/interpolated"),
    ]
    assert not any(b.startswith(a + "/") for a in names for b in names if a != b)
    assert node("sections/x/interpolated") == "/layer:sections:x:interpolated"


def test_reverify_t12_style_far_golden_gate_sample_under_a_small_cap(
    dataset_small, golden_gate_small, tmp_path
):
    """fix-correctness-06: the whole sample is checked before the cap, as TLS is."""
    from minegs.dataset.golden_gate import REPORT_FILE, TLS_SAMPLE_FILE

    _, gg = golden_gate_small
    d = tmp_path / "gg"
    shutil.copytree(gg, d)
    rep = json.loads((d / REPORT_FILE).read_text())
    del rep["tls_sample_sha256"]
    (d / REPORT_FILE).write_text(json.dumps(rep))
    pc = read_ply(d / TLS_SAMPLE_FILE)
    pc.xyz[-1] = [8000.0, 0.0, 0.0]
    pc.check_float32_safe = lambda: None
    write_ply(pc, d / TLS_SAMPLE_FILE)
    refused(view(dataset_small.dataset_dir, "--golden-gate", d, "--max-points", "10",
                 "--describe", tmp_path / "o.json"), 2, "layer golden_gate_sample")  # fmt: skip
