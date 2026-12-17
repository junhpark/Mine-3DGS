"""Phase 9 V1: the reference places refuse a cloud that is not a scanner cloud (R20, O-18).

docs/PHASE9_CONTRACT.md §5.1 2b, §7, §8 V-T62·V-T63, §13.4 F15, §14 R20. Two places take a
comparison reference rather than a prediction: ``eval geometry --tls-ply`` and
``eval register --reference-ply``. Each refuses (exit 2, nothing written) a reference that is

* in ``SFM_INTERNAL`` (the visual model, or any PLY under that label): ``require_metric_frame``'s
  wording (``FrameError``), with the path and "the reference cloud";
* without a frame comment and with any of ``f_dc_0``, ``opacity``, ``scale_0``, ``rot_0``
  (§13.4 F3): §5.1 2a's judgement with the reference wording (``ContractError``).

``eval geometry`` refuses them on its ``--diagnostic`` branch, after the prediction checks; without
``--diagnostic`` its refusal stays the base ``not TLS_GLOBAL`` sentence (V-T62). ``eval register``
has no ``--diagnostic`` and refuses them always, right after reading the reference (V-T63). Every
other reference keeps its reading: ``eval geometry --diagnostic`` notes a non-``TLS_GLOBAL`` frame
and goes on with the same numbers, ``eval register`` does not look at the frame and records the
same diagnostics.

As in ``tests/test_visual_refusals.py``: nothing here imports ``minegs.visual``,
``minegs.core.gaussian_ply`` or ``tests/visual_fakes.py`` at module level (only the fixtures that
build a visual model do, lazily), every refusal is checked for its exit code, that it is not 1, and
a phrase compared with whitespace removed, and the CLI runs with a wide terminal.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError, FrameError
from minegs.core.pointcloud import PointCloud, read_ply, write_ply
from minegs.eval.geometry.evaluate import evaluate_geometry
from minegs.eval.register.run import register_sfm
from typer.testing import CliRunner

import phase9_scene as p9
from phase8_scene import FINAL

runner = CliRunner()

#: The CLI's rich consoles read COLUMNS when they print; a wide terminal keeps lines whole.
WIDE = {"COLUMNS": "4096"}

ALL_FOUR = "f_dc_0, opacity, scale_0, rot_0"

#: References in SFM_INTERNAL (V-T62, V-T63): the visual model, and a scanner cloud (``x y z``,
#: no Gaussian property) under the label, because the frame decides.
SFM_CASES = ["visual_model", "xyz_sfm_internal"]

#: Comment-less Gaussian references and the property names their refusal lists (V-T62's kinds:
#: the visual model without its comment line, an upstream PLY, a Phase 8 ``.ply`` export, and
#: ``x y z`` with each one of the four).
GAUSSIAN_CASES = {
    "visual_model_without_comment": ALL_FOUR,
    "upstream": ALL_FOUR,
    "phase8_export": ALL_FOUR,
    "only_f_dc_0": "f_dc_0",
    "only_opacity": "opacity",
    "only_scale_0": "scale_0",
    "only_rot_0": "rot_0",
}

#: Frames of the scanner cloud's own points that keep their reading (§5.1 2b "그 밖의 reference";
#: UNKNOWN is the comment line removed, the others a relabelled copy).
KEPT_FRAMES = ["UNKNOWN", "SOURCE", "LOCAL_METRIC", "BACKEND_INTERNAL"]


def rmf_reference(path) -> str:
    """``require_metric_frame(frame, f"{path}: the reference cloud")`` (plan D8, rmf unchanged)."""
    return (
        f"{path}: the reference cloud is in SFM_INTERNAL, an independent SfM reconstruction's "
        "own arbitrary-scale coordinates. It has no metric meaning until a measured Sim(3) "
        "registration puts it in TLS_GLOBAL (Phase 3 §7); until then every length taken from it "
        "is unitless."
    )


def wording_2b(path, names: str, *, diagnostic_clause: bool) -> str:
    """The §5.1 2b refusal of a comment-less Gaussian reference as §12.2 records it (plan D8)."""
    clause = ", with or without --diagnostic" if diagnostic_clause else ""
    return (
        f"{path}: the reference cloud PLY has no frame comment and carries 3D Gaussian properties "
        f"({names}): a trained Gaussian model cannot be the reference{clause} "
        "(docs/PHASE9_CONTRACT.md §5.1 2b)."
    )


def wrong_frame(path, frame: str) -> str:
    """``eval geometry``'s base reference sentence (``eval/geometry/evaluate.py``), unchanged."""
    return (
        f"{path}: reference cloud is in frame {frame}, not TLS_GLOBAL. Geometry is compared in "
        "TLS_GLOBAL, so this would measure the offset between two coordinate systems rather than "
        "between two surfaces. Re-export it with its frame declared, or pass --diagnostic for "
        "non-claim numbers."
    )


def cli(*argv) -> object:
    return runner.invoke(app, [str(a) for a in argv], env=WIDE)


def squash(text: str) -> str:
    return "".join(text.split())


def has(output: str, fragment: str) -> bool:
    return squash(fragment) in squash(output)


def assert_refused(r, *fragments: str) -> None:
    assert r.exit_code == 2, r.output
    assert r.exit_code != 1
    for fragment in fragments:
        assert has(r.output, fragment), (fragment, r.output)


# ---------------------------------------------------------------- fixtures


@pytest.fixture(scope="module")
def geo(synthetic, tmp_path_factory):
    """``eval geometry``'s side: the synthetic metric dataset, its ``TLS_GLOBAL`` reference
    ``raw/tls_full.ply``, the reference variants (the Gaussian ones at the reference's own
    points, thinned: a model trained there would compare as a near-perfect reference), a Phase 8
    run and its ``.ply`` export, and a verified surface over the dataset."""
    root = tmp_path_factory.mktemp("p9ref_geometry")
    ds = synthetic.dataset_dir
    tls = synthetic.root / "raw" / "tls_full.ply"
    xyz = read_ply(tls).xyz[::8]
    run = p9.phase8_gaussian_run(ds, root / "runs" / "run_p9")
    ply = {
        "upstream": p9.upstream_gaussian_ply(root / "upstream.ply", xyz),
        "phase8_export": p9.phase8_ply_export(run, ds, root / "export"),
        "phase8_run_model": run / FINAL,
        "xyz_sfm_internal": p9.relabel_frame(tls, root / "tls_SFM_INTERNAL.ply", "SFM_INTERNAL"),
        "tls_UNKNOWN": p9.drop_frame_comment(tls, root / "tls_UNKNOWN.ply"),
    }
    for prop in p9.GAUSSIAN_PROPERTY_NAMES:
        ply[f"only_{prop}"] = p9.single_property_ply(root / f"only_{prop}.ply", xyz, prop)
    for frame in KEPT_FRAMES[1:]:
        ply[f"tls_{frame}"] = p9.relabel_frame(tls, root / f"tls_{frame}.ply", frame)
    surface_rec, surface = p9.verified_surface(ds, root / "runs" / "surface_run")
    assert surface_rec.depth_source == "minegs_render"
    return SimpleNamespace(ds=ds, tls=tls, ply=ply, surface=surface)


@pytest.fixture(scope="module")
def reg(tmp_path_factory):
    """``eval register``'s side: ``tests/phase4_scene.py``'s registration scene (stand-in SfM,
    survey control in both frames, ``TLS_GLOBAL`` reference) and the reference variants, the
    Gaussian ones at the reference's own points (thinned), so that a register without the
    refusal would measure them, pass and write ``registration.json``."""
    root = tmp_path_factory.mktemp("p9ref_register")
    scene = p9.register_scene(root / "scene")
    up_xyz = read_ply(scene.tls).xyz[::4]
    ply = {
        "upstream": p9.upstream_gaussian_ply(root / "upstream.ply", up_xyz),
        "xyz_sfm_internal": p9.relabel_frame(
            scene.tls, root / "tls_SFM_INTERNAL.ply", "SFM_INTERNAL"
        ),
        "tls_UNKNOWN": p9.drop_frame_comment(scene.tls, root / "tls_UNKNOWN.ply"),
    }
    for prop in p9.GAUSSIAN_PROPERTY_NAMES:
        ply[f"only_{prop}"] = p9.single_property_ply(root / f"only_{prop}.ply", up_xyz, prop)
    for frame in KEPT_FRAMES[1:]:
        ply[f"tls_{frame}"] = p9.relabel_frame(scene.tls, root / f"tls_{frame}.ply", frame)
    # The upstream model's Gaussians under a frame comment (LOCAL_METRIC, f8 coordinates).
    up = read_ply(ply["upstream"])
    ply["labelled_gaussian"] = write_ply(
        PointCloud(up.xyz, extra=up.extra, frame="LOCAL_METRIC"),
        root / "labelled_gaussian.ply",
        xyz_dtype="f8",
    )
    return SimpleNamespace(scene=scene, root=root, ply=ply)


@pytest.fixture(scope="module")
def visual(tmp_path_factory):
    """A visual run's labelled model (``SFM_INTERNAL``, Gaussian properties) and the same file
    with its comment line removed."""
    from visual_fakes import build_visual_run  # lazily: only these cases need visual code

    root = tmp_path_factory.mktemp("p9ref_visual")
    _, visual_dir, rec = build_visual_run(root, "image_set")
    model = visual_dir / rec.model.path
    pc = read_ply(model)
    assert pc.frame == "SFM_INTERNAL"
    assert set(p9.GAUSSIAN_PROPERTY_NAMES) <= set(pc.extra)
    commentless = p9.drop_frame_comment(model, root / "model_without_comment.ply")
    assert read_ply(commentless).frame == "UNKNOWN"
    return SimpleNamespace(model=model, commentless=commentless)


@pytest.fixture(scope="module")
def visual_at_scene(reg, tmp_path_factory):
    """The visual path's own labelling step (``label_sfm_internal``: upstream's PLY becomes
    ``model/<id>.ply``) applied to the upstream model at the registration scene's points: a
    visual model a register without the refusal would measure and pass."""
    from minegs.visual.model_ply import label_sfm_internal  # lazily: visual code

    out = tmp_path_factory.mktemp("p9ref_visual_scene") / "model.ply"
    label_sfm_internal(reg.ply["upstream"], out)
    assert read_ply(out).frame == "SFM_INTERNAL"
    return out


def reference(name: str, side, request) -> Path:
    """The reference *name* for the side *side* (``geo`` or ``reg``)."""
    if name == "visual_model":
        return request.getfixturevalue("visual").model
    if name == "visual_model_without_comment":
        return request.getfixturevalue("visual").commentless
    if name == "visual_label_at_scene":
        return request.getfixturevalue("visual_at_scene")
    if name == "phase8_export":
        return request.getfixturevalue("geo").ply["phase8_export"]
    return side.ply[name]


def geometry_argv(pred: Path, geo, ref: Path, out: Path, *, diagnostic: bool = True) -> list:
    # --no-holdout-only on the raw-PLY path: a consumer that read the reference would compare
    # every point and print numbers rather than stop at an empty holdout.
    argv = ["eval", "geometry", pred, geo.ds, "--tls-ply", ref, "--out", out]
    return [*argv, "--diagnostic", "--no-holdout-only"] if diagnostic else argv


def register_argv(scene, ref: Path, out: Path) -> list:
    return [
        "eval",
        "register",
        scene.sfm_dir,
        out,
        "--basis",
        "known_target",
        "--targets",
        scene.targets_sfm,
        "--targets-tls",
        scene.targets_tls,
        "--reference-ply",
        ref,
    ]


def register_library(scene, ref: Path, out: Path):
    return register_sfm(
        scene.sfm_dir,
        out,
        basis="known_target",
        targets_sfm=scene.targets_sfm,
        targets_tls=scene.targets_tls,
        reference_ply=ref,
    )


# ---------------------------------------------------------------- V-T62: eval geometry --tls-ply


@pytest.mark.parametrize("name", SFM_CASES)
def test_vt62_eval_geometry_diagnostic_refuses_a_sfm_internal_reference(
    name, geo, request, tmp_path
):
    ref = reference(name, geo, request)
    assert read_ply(ref).frame == "SFM_INTERNAL"
    out = tmp_path / "geometry.json"
    r = cli(*geometry_argv(geo.ds / "init_points.ply", geo, ref, out))
    assert_refused(r, rmf_reference(ref), f"{ref}: the reference cloud is in SFM_INTERNAL,")
    assert has(r.output, "arbitrary-scale coordinates")
    assert not has(r.output, "PLY has no frame comment")
    assert not has(r.output, "not TLS_GLOBAL")
    assert not has(r.output, "acc median")
    assert not out.exists()


@pytest.mark.parametrize("name", list(GAUSSIAN_CASES))
def test_vt62_eval_geometry_diagnostic_refuses_a_gaussian_reference_without_a_frame_comment(
    name, geo, request, tmp_path
):
    ref = reference(name, geo, request)
    assert read_ply(ref).frame == "UNKNOWN"
    out = tmp_path / "geometry.json"
    r = cli(*geometry_argv(geo.ds / "init_points.ply", geo, ref, out))
    assert_refused(r, wording_2b(ref, GAUSSIAN_CASES[name], diagnostic_clause=True))
    assert has(r.output, "PLY has no frame comment")
    assert not has(r.output, "assuming LOCAL_METRIC")
    assert not has(r.output, "not TLS_GLOBAL")
    assert not has(r.output, "acc median")
    assert not out.exists()


def test_vt62_a_verified_surface_with_diagnostic_meets_the_same_refusals(geo, request, tmp_path):
    """The refusal belongs to the reference, whatever prediction got as far as it: the verified
    surface (``--no-holdout-only``, so a reading without the refusal would reach numbers) meets
    it as the raw PLY does."""
    out = tmp_path / "geometry.json"
    model = reference("visual_model", geo, request)
    r = cli(*geometry_argv(geo.surface, geo, model, out))
    assert_refused(r, rmf_reference(model))
    assert not has(r.output, "acc median")
    upstream = geo.ply["upstream"]
    r = cli(*geometry_argv(geo.surface, geo, upstream, out))
    assert_refused(r, wording_2b(upstream, ALL_FOUR, diagnostic_clause=True))
    assert not has(r.output, "acc median")
    assert not out.exists()


def test_vt62_the_prediction_is_judged_before_the_reference(geo, tmp_path):
    """F15 (b): the reference judgement comes after the prediction checks, so a comment-less
    Gaussian prediction meets §5.1 2a's refusal (``to_tls`` names no file) before an
    ``SFM_INTERNAL`` reference is looked at."""
    out = tmp_path / "geometry.json"
    ref = geo.ply["xyz_sfm_internal"]
    r = cli(*geometry_argv(geo.ply["upstream"], geo, ref, out))
    assert_refused(
        r,
        f"PLY has no frame comment and carries 3D Gaussian properties ({ALL_FOUR}): it is a "
        "trained Gaussian model, not a scanner point cloud, so its coordinates are not read in "
        "any frame (docs/PHASE9_CONTRACT.md §5.1 2a).",
    )
    assert not has(r.output, "the reference cloud")
    assert not out.exists()


def test_vt62_the_library_refusals_are_a_frame_error_and_a_contract_error(geo, request):
    pred = geo.ds / "init_points.ply"
    for name in SFM_CASES:
        ref = reference(name, geo, request)
        with pytest.raises(FrameError) as e:
            evaluate_geometry(pred, geo.ds, ref, holdout_only=False, diagnostic=True)
        assert type(e.value) is FrameError
        assert str(e.value) == rmf_reference(ref)
    for name, names in GAUSSIAN_CASES.items():
        ref = reference(name, geo, request)
        with pytest.raises(ContractError) as e:
            evaluate_geometry(pred, geo.ds, ref, holdout_only=False, diagnostic=True)
        assert type(e.value) is ContractError
        assert str(e.value) == wording_2b(ref, names, diagnostic_clause=True)


def test_vt62_the_surface_prediction_reaches_the_reference_judgement(geo, tmp_path):
    """Self-check for the case below: without ``--diagnostic`` this prediction passes every
    prediction check (a ``TLS_GLOBAL`` reference gives a geometry_accuracy claim), so a refusal
    there is the reference judgement's."""
    out = tmp_path / "geometry.json"
    r = cli(*geometry_argv(geo.surface, geo, geo.tls, out, diagnostic=False))
    assert r.exit_code == 0, r.output
    assert not has(r.output, "not TLS_GLOBAL")
    assert json.loads(out.read_text(encoding="utf-8"))["claim"] == "geometry_accuracy"


@pytest.mark.parametrize("name", SFM_CASES + list(GAUSSIAN_CASES))
def test_vt62_without_diagnostic_the_refusal_is_the_base_one(name, geo, request, tmp_path):
    """§5.1 2b / F15 (b): the judgement sits on the ``--diagnostic`` branch, so without it the
    sentence is the base ``wrong_frame`` one, word for word, and names neither new refusal."""
    ref = reference(name, geo, request)
    frame = read_ply(ref).frame
    out = tmp_path / "geometry.json"
    r = cli(*geometry_argv(geo.surface, geo, ref, out, diagnostic=False))
    assert_refused(r, wrong_frame(ref, frame))
    assert not has(r.output, "arbitrary-scale coordinates")
    assert not has(r.output, "PLY has no frame comment")
    assert not has(r.output, "cannot be the reference")
    assert not out.exists()
    with pytest.raises(ContractError) as e:
        evaluate_geometry(geo.surface, geo.ds, ref)
    assert type(e.value) is ContractError
    assert str(e.value) == wrong_frame(ref, frame)


@pytest.mark.parametrize("frame", KEPT_FRAMES)
def test_vt62_other_references_keep_their_reading(frame, geo, tmp_path):
    """§5.1 2b "그 밖의 reference … base 그대로": ``--diagnostic`` notes the frame and measures
    the same numbers as with the ``TLS_GLOBAL`` file of the same points, which has no note."""
    ref = geo.ply[f"tls_{frame}"]
    assert read_ply(ref).frame == frame
    out, out_tls = tmp_path / "geometry.json", tmp_path / "geometry_tls.json"
    r = cli(*geometry_argv(geo.ds / "init_points.ply", geo, ref, out))
    assert r.exit_code == 0, r.output
    assert has(r.output, wrong_frame(ref, frame))
    assert has(r.output, "[geometry_diagnostic] acc median=")
    assert not has(r.output, "cannot be the reference")
    r = cli(*geometry_argv(geo.ds / "init_points.ply", geo, geo.tls, out_tls))
    assert r.exit_code == 0, r.output
    assert not has(r.output, "not TLS_GLOBAL")
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report == json.loads(out_tls.read_text(encoding="utf-8"))
    assert report["claim"] == "geometry_diagnostic"


def test_vt62_a_labelled_gaussian_reference_keeps_its_old_reading(geo, tmp_path):
    """Only ``UNKNOWN`` is judged by its properties: a Gaussian PLY that names its frame
    (``LOCAL_METRIC``, a Phase 8 run's model) gets the note and numbers, as before."""
    ref = geo.ply["phase8_run_model"]
    out = tmp_path / "geometry.json"
    r = cli(*geometry_argv(geo.ds / "init_points.ply", geo, ref, out))
    assert r.exit_code == 0, r.output
    assert has(r.output, wrong_frame(ref, "LOCAL_METRIC"))
    assert not has(r.output, "PLY has no frame comment")
    assert json.loads(out.read_text(encoding="utf-8"))["claim"] == "geometry_diagnostic"


# ---------------------------------------------------------------- V-T63: eval register --reference-ply


@pytest.mark.parametrize("name", [*SFM_CASES, "visual_label_at_scene"])
def test_vt63_eval_register_refuses_a_sfm_internal_reference(name, reg, request, tmp_path):
    ref = reference(name, reg, request)
    assert read_ply(ref).frame == "SFM_INTERNAL"
    out = tmp_path / "reg"
    r = cli(*register_argv(reg.scene, ref, out))
    assert_refused(r, rmf_reference(ref), f"{ref}: the reference cloud is in SFM_INTERNAL,")
    assert not has(r.output, "PLY has no frame comment")
    assert not has(r.output, "metric claim allowed")
    assert not out.exists()


@pytest.mark.parametrize("name", list(GAUSSIAN_CASES))
def test_vt63_eval_register_refuses_a_gaussian_reference_without_a_frame_comment(
    name, reg, request, tmp_path
):
    ref = reference(name, reg, request)
    assert read_ply(ref).frame == "UNKNOWN"
    out = tmp_path / "reg"
    r = cli(*register_argv(reg.scene, ref, out))
    assert_refused(r, wording_2b(ref, GAUSSIAN_CASES[name], diagnostic_clause=False))
    assert has(r.output, "PLY has no frame comment")
    assert not has(r.output, "assuming LOCAL_METRIC")
    assert not has(r.output, "metric claim allowed")
    assert not out.exists()


def test_vt63_the_library_refusals_are_a_frame_error_and_a_contract_error(reg, request, tmp_path):
    out = tmp_path / "reg"
    for name in [*SFM_CASES, "visual_label_at_scene"]:
        ref = reference(name, reg, request)
        with pytest.raises(FrameError) as e:
            register_library(reg.scene, ref, out)
        assert type(e.value) is FrameError
        assert str(e.value) == rmf_reference(ref)
        assert not out.exists()
    for name, names in GAUSSIAN_CASES.items():
        ref = reference(name, reg, request)
        with pytest.raises(ContractError) as e:
            register_library(reg.scene, ref, out)
        assert type(e.value) is ContractError
        assert str(e.value) == wording_2b(ref, names, diagnostic_clause=False)
        assert not out.exists()


#: What a registration record says about the measurement, as opposed to its id, the reference
#: file's name and digest, and provenance.
MEASURED = (
    "T_tls_from_sfm",
    "scale",
    "diagnostics",
    "quality_gate",
    "support_ranges_m",
    "claim_allowed",
    "claim_refusals",
    "ransac_fallback_used",
)


@pytest.mark.parametrize("frame", ["TLS_GLOBAL", *KEPT_FRAMES])
def test_vt63_other_references_keep_their_reading(frame, reg, tmp_path):
    """§5.1 2b: ``eval register`` does not look at any other frame. The same points under any
    other label (or none) are measured as the ``TLS_GLOBAL`` file is: exit 0, a
    ``registration.json``, the same diagnostics (RANSAC's seed is fixed)."""
    ref = reg.scene.tls if frame == "TLS_GLOBAL" else reg.ply[f"tls_{frame}"]
    assert read_ply(ref).frame == frame
    out, out_tls = tmp_path / "reg", tmp_path / "reg_tls"
    r = cli(*register_argv(reg.scene, ref, out))
    assert r.exit_code == 0, r.output
    assert has(r.output, "metric claim allowed")
    assert not has(r.output, "the reference cloud")
    r = cli(*register_argv(reg.scene, reg.scene.tls, out_tls))
    assert r.exit_code == 0, r.output
    record = json.loads((out / "registration.json").read_text(encoding="utf-8"))
    baseline = json.loads((out_tls / "registration.json").read_text(encoding="utf-8"))
    assert {k: record[k] for k in MEASURED} == {k: baseline[k] for k in MEASURED}
    assert record["reference_file"] == Path(ref).name


def test_vt63_a_labelled_gaussian_reference_keeps_its_old_reading(reg, tmp_path):
    """Only ``UNKNOWN`` is judged by its properties: the upstream model's Gaussians under a
    ``LOCAL_METRIC`` comment are measured as before."""
    ref = reg.ply["labelled_gaussian"]
    pc = read_ply(ref)
    assert pc.frame == "LOCAL_METRIC" and set(p9.GAUSSIAN_PROPERTY_NAMES) <= set(pc.extra)
    out = tmp_path / "reg"
    r = cli(*register_argv(reg.scene, ref, out))
    assert r.exit_code == 0, r.output
    assert not has(r.output, "PLY has no frame comment")
    assert (out / "registration.json").is_file()
