"""Phase 9 V1: a PLY that is not a scanner cloud stops at the raw-PLY diagnostic commands.

docs/PHASE9_CONTRACT.md §5.1 2a (#14 (ii'), §14 R15·R16), #15 (§14 R9), §7, §8:

* V-T6: ``dataset centerline-extract`` refuses a cloud in ``SFM_INTERNAL`` (the visual model, and
  any other PLY with that label) with ``require_metric_frame``'s wording and writes no CSV. Every
  other frame is read as before (R9 "그 밖은 그대로다").
* V-T59: ``eval geometry --diagnostic`` and ``eval sections`` refuse a PLY that has no frame
  comment and carries any of ``f_dc_0``, ``opacity``, ``scale_0``, ``rot_0`` (§13.4 F3): the
  visual model with its comment line removed, an upstream PLY, a Phase 8 ``.ply`` export, and
  ``x y z`` plus each one of the four. Nothing is written. A comment-less scanner cloud (no
  Gaussian property) is still assumed ``LOCAL_METRIC``, with the note.
* V-T60: ``dataset centerline-extract`` refuses the same PLYs; a comment-less scanner cloud is
  still read as ``TLS_GLOBAL``. The CSV has no frame column, so the frame is observed with a spy
  on ``Centerline.extract_from_points(frame=…)``.

Nothing here imports ``minegs.visual``, ``minegs.core.gaussian_ply`` or ``tests/visual_fakes.py``
at module level: only the ``visual`` fixture (the cases that need a visual model) and the
helper's own unit tests import them, lazily. So at a commit before these refusals existed the
other cases fail on behaviour (exit 0 where 2 is expected), not on an import.

Every refusal is checked for its exit code, that it is not 1, and a phrase, comparing with
whitespace removed (rich wraps long lines, paths included); the CLI also runs with a wide
terminal.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from minegs.cli.main import app
from minegs.core.centerline import Centerline
from minegs.core.errors import ContractError, FrameError
from minegs.core.pointcloud import read_ply
from minegs.eval.geometry.evaluate import (
    evaluate_geometry,
    load_dataset_and_centerline,
    to_tls,
)
from typer.testing import CliRunner

import phase9_scene as p9
from phase8_scene import FINAL

runner = CliRunner()

#: The CLI's rich consoles read COLUMNS when they print; a wide terminal keeps lines whole.
WIDE = {"COLUMNS": "4096"}

ALL_FOUR = "f_dc_0, opacity, scale_0, rot_0"

#: Each comment-less Gaussian PLY (§5.1 2a, V-T59) and the property names its refusal lists.
GAUSSIAN_CASES = {
    "visual_model_without_comment": ALL_FOUR,
    "upstream": ALL_FOUR,
    "phase8_export": ALL_FOUR,
    "only_f_dc_0": "f_dc_0",
    "only_opacity": "opacity",
    "only_scale_0": "scale_0",
    "only_rot_0": "rot_0",
}

ASSUMED = "PLY has no frame comment; assuming LOCAL_METRIC"

#: ``Centerline.extract_from_points`` as imported, before any test's spy replaces it.
_EXTRACT = Centerline.extract_from_points


def wording_2a(names: str, where: str = "") -> str:
    """The §5.1 2a refusal as §12.2 records it (plan D8)."""
    prefix = f"{where}: " if where else ""
    return (
        f"{prefix}PLY has no frame comment and carries 3D Gaussian properties ({names}): it is a "
        "trained Gaussian model, not a scanner point cloud, so its coordinates are not read in "
        "any frame (docs/PHASE9_CONTRACT.md §5.1 2a)."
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
def scene(synthetic, tmp_path_factory):
    """The synthetic metric dataset and the PLY variants of ``tests/phase9_scene.py``."""
    root = tmp_path_factory.mktemp("p9refusals")
    ds = synthetic.dataset_dir
    tls = synthetic.root / "raw" / "tls_full.ply"
    xyz = p9.metric_points(ds)
    run = p9.phase8_gaussian_run(ds, root / "runs" / "run_p9")
    ply = {
        "upstream": p9.upstream_gaussian_ply(root / "upstream.ply", xyz),
        "phase8_export": p9.phase8_ply_export(run, ds, root / "export"),
        "phase8_run_model": run / FINAL,
        "init_unknown": p9.drop_frame_comment(ds / "init_points.ply", root / "init_unknown.ply"),
        "tls_unknown": p9.drop_frame_comment(tls, root / "tls_unknown.ply"),
    }
    for prop in p9.GAUSSIAN_PROPERTY_NAMES:
        ply[f"only_{prop}"] = p9.single_property_ply(root / f"only_{prop}.ply", xyz, prop)
    for frame in ("SFM_INTERNAL", "SOURCE", "LOCAL_METRIC", "BACKEND_INTERNAL"):
        ply[f"tls_{frame}"] = p9.relabel_frame(tls, root / f"tls_{frame}.ply", frame)
    return SimpleNamespace(ds=ds, tls=tls, ply=ply)


@pytest.fixture(scope="module")
def visual(tmp_path_factory):
    """A visual run's labelled model (``SFM_INTERNAL``) and the same file with its comment line
    removed (variant (a)). Self-check for V-T6: the model's means give a centerline, so a
    ``centerline-extract`` without the R9 refusal would reach exit 0 rather than fail on its
    own (plan D45)."""
    from visual_fakes import build_visual_run  # lazily: only these cases need visual code

    root = tmp_path_factory.mktemp("p9visual")
    _, visual_dir, rec = build_visual_run(root, "image_set")
    model = visual_dir / rec.model.path
    pc = read_ply(model)
    assert pc.frame == "SFM_INTERNAL"
    assert set(p9.GAUSSIAN_PROPERTY_NAMES) <= set(pc.extra)
    line = _EXTRACT(pc.xyz, bin_m=2.0)
    assert len(line.vertices) >= 2 and line.length > 0
    commentless = p9.drop_frame_comment(model, root / "model_without_comment.ply")
    assert read_ply(commentless).frame == "UNKNOWN"
    return SimpleNamespace(model=model, commentless=commentless)


@pytest.fixture
def extract_spy(monkeypatch) -> list:
    """The ``frame=`` of every ``Centerline.extract_from_points`` call (the CSV has no frame)."""
    calls: list = []
    original = Centerline.extract_from_points.__func__

    def spy(cls, points, *args, **kwargs):
        calls.append(kwargs.get("frame"))
        return original(cls, points, *args, **kwargs)

    monkeypatch.setattr(Centerline, "extract_from_points", classmethod(spy))
    return calls


def gaussian_ply(name: str, scene, request) -> Path:
    if name == "visual_model_without_comment":
        return request.getfixturevalue("visual").commentless
    return scene.ply[name]


def geometry_argv(pred: Path, scene, out: Path) -> list:
    # --no-holdout-only: a consumer that read the file would compare every point, so a variant
    # without the refusal reaches a number instead of an empty holdout.
    return [
        "eval",
        "geometry",
        pred,
        scene.ds,
        "--tls-ply",
        scene.tls,
        "--diagnostic",
        "--no-holdout-only",
        "--out",
        out,
    ]


def sections_argv(pred: Path, scene, out: Path) -> list:
    # tests/test_cli.py's section parameters: init_points.ply then gives valid sections.
    return [
        "eval",
        "sections",
        pred,
        scene.ds,
        "--interval-m",
        "2",
        "--thickness-m",
        "0.5",
        "--angle-bins",
        "72",
        "--out",
        out,
    ]


# ---------------------------------------------------------------- the helper (minegs/core/gaussian_ply.py)


def test_gaussian_properties_are_any_of_the_four_in_their_order(scene):
    from minegs.core.gaussian_ply import GAUSSIAN_PROPERTIES, gaussian_properties

    assert GAUSSIAN_PROPERTIES == p9.GAUSSIAN_PROPERTY_NAMES
    assert gaussian_properties(read_ply(scene.ply["upstream"])) == list(GAUSSIAN_PROPERTIES)
    for prop in GAUSSIAN_PROPERTIES:
        assert gaussian_properties(read_ply(scene.ply[f"only_{prop}"])) == [prop]
    assert gaussian_properties(read_ply(scene.ply["init_unknown"])) == []
    assert gaussian_properties(read_ply(scene.tls)) == []


def test_the_refusal_wording_is_the_one_section_12_2_records(scene):
    from minegs.core.gaussian_ply import refuse_commentless_gaussians

    pc = read_ply(scene.ply["upstream"])
    one = read_ply(scene.ply["only_rot_0"])
    cases = [
        ((pc, ""), {}, wording_2a(ALL_FOUR)),
        ((one, "a/b.ply"), {}, wording_2a("rot_0", "a/b.ply")),
        (
            (pc, "ref.ply"),
            {"reference": True},
            "ref.ply: the reference cloud PLY has no frame comment and carries 3D Gaussian "
            f"properties ({ALL_FOUR}): a trained Gaussian model cannot be the reference "
            "(docs/PHASE9_CONTRACT.md §5.1 2b).",
        ),
        (
            (one, "ref.ply"),
            {"reference": True, "diagnostic_clause": True},
            "ref.ply: the reference cloud PLY has no frame comment and carries 3D Gaussian "
            "properties (rot_0): a trained Gaussian model cannot be the reference, with or "
            "without --diagnostic (docs/PHASE9_CONTRACT.md §5.1 2b).",
        ),
    ]
    for args, kwargs, expected in cases:
        with pytest.raises(ContractError) as e:
            refuse_commentless_gaussians(*args, **kwargs)
        assert type(e.value) is ContractError
        assert str(e.value) == expected
        assert "assuming LOCAL_METRIC" not in expected


def test_a_labelled_cloud_or_one_without_the_four_is_left_alone(scene):
    from minegs.core.gaussian_ply import refuse_commentless_gaussians

    labelled = read_ply(scene.ply["phase8_run_model"])
    assert labelled.frame == "LOCAL_METRIC" and "opacity" in labelled.extra
    for path in (scene.ply["phase8_run_model"], scene.ply["init_unknown"], scene.tls):
        for kwargs in ({}, {"reference": True}):
            refuse_commentless_gaussians(read_ply(path), str(path), **kwargs)


# ---------------------------------------------------------------- V-T59: eval geometry --diagnostic


@pytest.mark.parametrize("name", list(GAUSSIAN_CASES))
def test_vt59_eval_geometry_diagnostic_refuses_a_gaussian_ply_without_a_frame_comment(
    name, scene, request, tmp_path
):
    pred = gaussian_ply(name, scene, request)
    assert read_ply(pred).frame == "UNKNOWN"
    out = tmp_path / "geometry.json"
    r = cli(*geometry_argv(pred, scene, out))
    assert_refused(r, wording_2a(GAUSSIAN_CASES[name]))
    assert not has(r.output, "assuming LOCAL_METRIC")
    assert not has(r.output, "acc median")
    assert not out.exists()


def test_vt59_the_library_refusal_is_a_contract_error_and_adds_no_note(scene):
    m, _ = load_dataset_and_centerline(scene.ds)
    for name in GAUSSIAN_CASES:
        if name == "visual_model_without_comment":
            continue
        pc = read_ply(scene.ply[name])
        notes: list[str] = []
        with pytest.raises(ContractError) as e:
            to_tls(pc, m, notes)
        assert not isinstance(e.value, FrameError)
        assert str(e.value) == wording_2a(GAUSSIAN_CASES[name])
        assert notes == []
        # the e2e call shape passes no notes list; the refusal does not depend on one
        with pytest.raises(ContractError):
            to_tls(pc, m)
    with pytest.raises(ContractError) as e:
        evaluate_geometry(
            scene.ply["upstream"], scene.ds, scene.tls, holdout_only=False, diagnostic=True
        )
    assert str(e.value) == wording_2a(ALL_FOUR)


def test_vt59_a_scanner_cloud_without_a_frame_comment_is_still_assumed_local_metric(
    scene, tmp_path
):
    """Judgement unchanged (§5.1 2a): no Gaussian property, so the old reading and its note;
    the numbers are those of the same points under their ``LOCAL_METRIC`` label."""
    m, _ = load_dataset_and_centerline(scene.ds)
    notes: list[str] = []
    moved = to_tls(read_ply(scene.ply["init_unknown"]), m, notes)
    assert notes == [ASSUMED] and moved.frame == "TLS_GLOBAL"

    out_unknown, out_labelled = tmp_path / "unknown.json", tmp_path / "labelled.json"
    r = cli(*geometry_argv(scene.ply["init_unknown"], scene, out_unknown))
    assert r.exit_code == 0, r.output
    assert has(r.output, ASSUMED) and has(r.output, "[geometry_diagnostic] acc median=")
    r = cli(*geometry_argv(scene.ds / "init_points.ply", scene, out_labelled))
    assert r.exit_code == 0, r.output
    assert not has(r.output, ASSUMED)
    unknown = json.loads(out_unknown.read_text(encoding="utf-8"))
    assert unknown == json.loads(out_labelled.read_text(encoding="utf-8"))
    assert unknown["claim"] == "geometry_diagnostic"


def test_vt59_a_labelled_gaussian_model_keeps_its_old_reading(scene, tmp_path):
    """Only ``UNKNOWN`` is judged by its properties: a Gaussian PLY that names its frame
    (``LOCAL_METRIC``, a Phase 8 run's model) is read as that frame, as before."""
    out = tmp_path / "geometry.json"
    r = cli(*geometry_argv(scene.ply["phase8_run_model"], scene, out))
    assert r.exit_code == 0, r.output
    assert not has(r.output, "PLY has no frame comment")
    assert json.loads(out.read_text(encoding="utf-8"))["claim"] == "geometry_diagnostic"


# ---------------------------------------------------------------- V-T59: eval sections


@pytest.mark.parametrize("name", list(GAUSSIAN_CASES))
def test_vt59_eval_sections_refuses_a_gaussian_ply_without_a_frame_comment(
    name, scene, request, tmp_path
):
    pred = gaussian_ply(name, scene, request)
    out = tmp_path / "sections.json"
    r = cli(*sections_argv(pred, scene, out))
    assert_refused(r, wording_2a(GAUSSIAN_CASES[name]))
    assert not has(r.output, "assuming LOCAL_METRIC")
    assert not has(r.output, "mean A")
    assert not out.exists()


def test_vt59_eval_sections_still_cuts_a_scanner_cloud_without_a_frame_comment(scene, tmp_path):
    out_unknown, out_labelled = tmp_path / "unknown.json", tmp_path / "labelled.json"
    r = cli(*sections_argv(scene.ply["init_unknown"], scene, out_unknown))
    assert r.exit_code == 0, r.output
    assert has(r.output, ASSUMED) and has(r.output, "mean A =")
    r = cli(*sections_argv(scene.ds / "init_points.ply", scene, out_labelled))
    assert r.exit_code == 0, r.output
    assert not has(r.output, ASSUMED)
    unknown = json.loads(out_unknown.read_text(encoding="utf-8"))
    labelled = json.loads(out_labelled.read_text(encoding="utf-8"))
    assert unknown["source"]["kind"] == "raw_cloud"
    assert unknown["series"] == labelled["series"]
    assert any(s["valid"] for s in unknown["series"]["sections"])


# ---------------------------------------------------------------- V-T60: dataset centerline-extract


@pytest.mark.parametrize("name", list(GAUSSIAN_CASES))
def test_vt60_centerline_extract_refuses_a_gaussian_ply_without_a_frame_comment(
    name, scene, request, tmp_path, extract_spy
):
    ply = gaussian_ply(name, scene, request)
    out = tmp_path / "centerline.csv"
    r = cli("dataset", "centerline-extract", ply, out)
    assert_refused(r, wording_2a(GAUSSIAN_CASES[name], str(ply)))
    assert not has(r.output, "length=")
    assert not out.exists()
    assert extract_spy == []


def test_vt60_a_scanner_cloud_without_a_frame_comment_is_still_read_as_tls_global(
    scene, tmp_path, extract_spy
):
    out_unknown, out_labelled = tmp_path / "unknown.csv", tmp_path / "labelled.csv"
    r = cli("dataset", "centerline-extract", scene.ply["tls_unknown"], out_unknown)
    assert r.exit_code == 0, r.output
    assert has(r.output, "centerline length=")
    r = cli("dataset", "centerline-extract", scene.tls, out_labelled)
    assert r.exit_code == 0, r.output
    assert extract_spy == ["TLS_GLOBAL", "TLS_GLOBAL"]
    assert out_unknown.read_bytes() == out_labelled.read_bytes()


# ---------------------------------------------------------------- V-T6: SFM_INTERNAL (R9)


def test_vt6_centerline_extract_refuses_the_visual_model(visual, tmp_path, extract_spy):
    out = tmp_path / "centerline.csv"
    r = cli("dataset", "centerline-extract", visual.model, out)
    assert_refused(r, f"{visual.model} is in SFM_INTERNAL,", "arbitrary-scale coordinates")
    assert not has(r.output, "PLY has no frame comment")
    assert not has(r.output, "length=")
    assert not out.exists()
    assert extract_spy == []


def test_vt6_any_cloud_labelled_sfm_internal_is_refused_by_its_frame(scene, tmp_path, extract_spy):
    """R9 is a frame rule: a scanner cloud (no Gaussian property) under the label is refused
    too."""
    ply = scene.ply["tls_SFM_INTERNAL"]
    out = tmp_path / "centerline.csv"
    r = cli("dataset", "centerline-extract", ply, out)
    assert_refused(r, f"{ply} is in SFM_INTERNAL,", "arbitrary-scale coordinates")
    assert not out.exists()
    assert extract_spy == []


@pytest.mark.parametrize("frame", ["TLS_GLOBAL", "LOCAL_METRIC", "SOURCE", "BACKEND_INTERNAL"])
def test_r9_every_other_frame_is_read_as_before(frame, scene, tmp_path, extract_spy):
    """§14 R9 "그 밖은 그대로다": the label is passed on, and the CSV is that of the same points
    under ``TLS_GLOBAL``."""
    ply = scene.tls if frame == "TLS_GLOBAL" else scene.ply[f"tls_{frame}"]
    out, reference = tmp_path / "centerline.csv", tmp_path / "reference.csv"
    r = cli("dataset", "centerline-extract", ply, out)
    assert r.exit_code == 0, r.output
    assert has(r.output, "centerline length=")
    assert extract_spy == [frame]
    assert cli("dataset", "centerline-extract", scene.tls, reference).exit_code == 0
    assert out.read_bytes() == reference.read_bytes()


def test_r9_a_labelled_gaussian_model_is_read_as_before(scene, tmp_path, extract_spy):
    out = tmp_path / "centerline.csv"
    r = cli("dataset", "centerline-extract", scene.ply["phase8_run_model"], out)
    assert r.exit_code == 0, r.output
    assert extract_spy == ["LOCAL_METRIC"]
    assert out.is_file()
