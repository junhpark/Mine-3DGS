"""Phase 9 V1: a visual tree is refused at the door of every command on the measured path.

docs/PHASE9_CONTRACT.md §5.1 1 and 4 (the table), §2.3 E1–E13b, §4.6, §8:

* V-T1: ``dataset from-sfm`` with an SfM directory or a visual tree as REGISTRATION → 2
  ``not a registration artifact``; with a visual tree as FRAMESET → 2 ``not a frame set
  artifact``. The frame set and SfM a visual run wrote are Phase 3's own (§4.1), so they pass
  Phase 3's checkers and the registration is the first thing missing.
* V-T2: ``eval geometry <visual tree>`` → 2 ``requires a surface artifact``; with
  ``--diagnostic``, and ``eval sections``, → 2 ``not a surface artifact``; the visual model PLY →
  2 ``cannot evaluate a cloud in frame SFM_INTERNAL`` (#12 (a)); a visual tree in the DATASET
  place → 2 ``no manifest.json``.
* V-T3: ``eval volume`` and ``eval change`` with ``visual.json`` → 2 ``not a section artifact``;
  ``eval change-pair`` with a spec whose ``dataset_dir`` is a visual tree → 2
  ``build_config_verified`` and ``no manifest.json``.
* V-T4: ``e2e run`` (the tree, and ``visual.json``, as its config), ``e2e status``,
  ``e2e report`` and ``dataset golden-gate`` with a visual tree → 2, each with its phrase.
* V-T8: after ``visual run`` (each of the three kinds) the whole work folder holds none of the
  names the structural refusals rely on (§5.1 1, §4.6), and no JSON document in it has a
  ``section_id`` key at any depth.
* V-T9: every other command that reads a manifest (E13) or a ``run.json`` (E13a) → 2.
* V-T10: ``dataset migrate visual.json`` → 2, and the file's bytes are unchanged.

These refusals existed before Phase 9 (HEAD's own wording, #12 (a)); the tests pin them for the
visual tree. Each "끄면" check is a scratch copy with the refusal line deleted (§8, §12.5).

Every case runs against a visual run of each kind (``image_set``, ``video``, ``video360``), and
where a directory is taken, against both ``visual/<visual_id>/`` and the work folder itself.
Every refusal is checked for its exit code, that it is not 1, and a phrase, compared with all
whitespace removed (rich wraps long lines, paths included; the CLI also gets a wide terminal);
that nothing was written where the command was asked to write; and that the work folder is
byte for byte what the visual run left.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from minegs.cli.main import app
from minegs.core.pointcloud import read_ply
from typer.testing import CliRunner

import change_pair_scene as cps

runner = CliRunner()

#: The CLI's rich consoles read COLUMNS when they print; a wide terminal keeps lines whole.
WIDE = {"COLUMNS": "4096"}

KINDS = ("image_set", "video", "video360")

#: The two directories of a visual run a user could hand a measured-path command.
PLACES = ("visual_dir", "workdir")

#: Names the structural refusals rely on (§5.1 1, §4.6, contract V-T8), plus ``workflow.json``,
#: whose absence is what ``e2e status``/``e2e report`` refuse on (E7a).
FORBIDDEN_NAMES = (
    "manifest.json",
    "run.json",
    "registration.json",
    "surface.json",
    "export.json",
    "phase2_report.json",
    "workflow.json",
)

FRAME_REFUSAL = (
    "cannot evaluate a cloud in frame SFM_INTERNAL; adapters must export LOCAL_METRIC (§3)"
)


# ---------------------------------------------------------------- helpers


def cli(*argv: Any) -> Any:
    return runner.invoke(app, [str(a) for a in argv], env=WIDE)


def squash(text: str) -> str:
    return "".join(text.split())


def has(output: str, fragment: str) -> bool:
    return squash(fragment) in squash(output)


def assert_refused(r: Any, *fragments: str) -> None:
    assert r.exit_code == 2, r.output
    assert r.exit_code != 1
    for fragment in fragments:
        assert has(r.output, fragment), (fragment, r.output)


def snapshot(root: Path) -> dict[str, str]:
    """Every entry under *root*: a file by its sha256, a directory as such."""
    return {
        p.relative_to(root).as_posix(): (
            hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "<dir>"
        )
        for p in sorted(root.rglob("*"))
    }


def json_documents(root: Path) -> Iterator[tuple[Path, Any]]:
    """Every file under *root* whose bytes parse as JSON, whatever its name."""
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        try:
            yield p, json.loads(p.read_bytes().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue


def key_paths(doc: Any, at: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    """The path of every mapping key in *doc*, at any depth, through lists too."""
    if isinstance(doc, dict):
        for k, v in doc.items():
            yield (*at, k)
            yield from key_paths(v, (*at, k))
    elif isinstance(doc, list):
        for i, v in enumerate(doc):
            yield from key_paths(v, (*at, i))


def forbidden_entries(root: Path) -> list[str]:
    return sorted(
        p.relative_to(root).as_posix() for p in root.rglob("*") if p.name in FORBIDDEN_NAMES
    )


def section_id_keys(root: Path) -> list[tuple[str, tuple[Any, ...]]]:
    return [
        (p.relative_to(root).as_posix(), path)
        for p, doc in json_documents(root)
        for path in key_paths(doc)
        if path[-1] == "section_id"
    ]


@dataclass(frozen=True)
class VisualTree:
    kind: str
    workdir: Path
    visual_dir: Path
    model: Path
    record: Path
    before: dict[str, str]

    def place(self, name: str) -> Path:
        return {"visual_dir": self.visual_dir, "workdir": self.workdir}[name]

    def assert_unchanged(self) -> None:
        assert snapshot(self.workdir) == self.before


# ---------------------------------------------------------------- fixtures


@pytest.fixture(scope="module", params=KINDS)
def tree(request, tmp_path_factory) -> VisualTree:
    """One complete ``visual run`` of each kind (the library run with the stand-ins), and what
    its work folder held when the run returned."""
    from visual_fakes import build_visual_run

    root = tmp_path_factory.mktemp(f"separation_{request.param}")
    workdir, visual_dir, rec = build_visual_run(root, request.param)
    model = visual_dir / rec.model.path
    return VisualTree(
        kind=request.param,
        workdir=workdir,
        visual_dir=visual_dir,
        model=model,
        record=visual_dir / "visual.json",
        before=snapshot(workdir),
    )


@pytest.fixture(scope="module")
def metric(synthetic, tmp_path_factory) -> SimpleNamespace:
    """The synthetic metric dataset (a protocol that grants geometry_accuracy, so the
    non-diagnostic ``eval geometry`` reaches its prediction check rather than exit 3), its TLS
    cloud, its LOCAL_METRIC init cloud and a chunk plan of it, written outside the dataset."""
    from minegs.chunks.plan import build_chunk_plan

    root = tmp_path_factory.mktemp("separation_metric")
    ds = synthetic.dataset_dir
    _, plan = build_chunk_plan(ds, 30.0, 5.0, root / "plan")
    return SimpleNamespace(
        ds=ds,
        tls=synthetic.root / "raw" / "tls_full.ply",
        init=ds / "init_points.ply",
        plan=plan,
    )


def source_option(kind: str) -> list[str]:
    return ["--source", "video360" if kind == "video360" else "video"]


# ---------------------------------------------------------------- the scan helpers themselves


def test_the_scan_finds_a_name_and_a_nested_key_by_content(tmp_path):
    """Self-check of V-T8's scan: a forbidden name anywhere, and ``section_id`` nested in a list
    inside a file whose name says nothing about JSON."""
    (tmp_path / "a" / "b").mkdir(parents=True)
    (tmp_path / "a" / "b" / "run.json").write_text("{}", encoding="utf-8")
    doc = {"blocks": [{"inner": {"section_id": "s"}}]}
    (tmp_path / "a" / "stats.data").write_text(json.dumps(doc), encoding="utf-8")
    (tmp_path / "a" / "image.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\xff")
    assert forbidden_entries(tmp_path) == ["a/b/run.json"]
    assert section_id_keys(tmp_path) == [("a/stats.data", ("blocks", 0, "inner", "section_id"))]


# ---------------------------------------------------------------- V-T1 dataset from-sfm


@pytest.mark.parametrize("place", ["sfm", *PLACES])
def test_vt1_from_sfm_refuses_an_sfm_dir_or_a_visual_tree_as_registration(tree, place, tmp_path):
    reg = tree.workdir / "sfm" if place == "sfm" else tree.place(place)
    out = tmp_path / "dataset"
    r = cli(
        "dataset",
        "from-sfm",
        tree.workdir / "frameset",
        tree.workdir / "sfm",
        reg,
        out,
        "--dataset-id",
        "vt1",
        *source_option(tree.kind),
    )
    assert_refused(r, f"{reg}: not a registration artifact (no registration.json)")
    assert not out.exists()
    tree.assert_unchanged()


@pytest.mark.parametrize("place", PLACES)
def test_vt1_from_sfm_refuses_a_visual_tree_as_frame_set(tree, place, tmp_path):
    fs = tree.place(place)
    out = tmp_path / "dataset"
    r = cli(
        "dataset",
        "from-sfm",
        fs,
        tree.workdir / "sfm",
        tree.workdir / "sfm",
        out,
        "--dataset-id",
        "vt1",
        *source_option(tree.kind),
    )
    assert_refused(r, f"{fs}: not a frame set artifact (no frameset.json)")
    assert not out.exists()
    tree.assert_unchanged()


@pytest.mark.parametrize("place", PLACES)
def test_vt1_from_sfm_refuses_a_visual_tree_as_sfm(tree, place, tmp_path):
    """Beyond the contract row: the SFM place, with the run's own frame set ahead of it."""
    sfm = tree.place(place)
    out = tmp_path / "dataset"
    r = cli(
        "dataset",
        "from-sfm",
        tree.workdir / "frameset",
        sfm,
        tree.workdir / "sfm",
        out,
        "--dataset-id",
        "vt1",
        *source_option(tree.kind),
    )
    assert_refused(r, f"{sfm}: not an SfM artifact (no sfm.json)")
    assert not out.exists()
    tree.assert_unchanged()


# ---------------------------------------------------------------- V-T2 eval geometry, eval sections


@pytest.mark.parametrize("place", PLACES)
def test_vt2_eval_geometry_requires_a_surface_artifact(tree, metric, place, tmp_path):
    pred = tree.place(place)
    out = tmp_path / "geometry.json"
    r = cli("eval", "geometry", pred, metric.ds, "--tls-ply", metric.tls, "--out", out)
    assert_refused(r, "Geometry accuracy requires a surface artifact")
    assert not out.exists()
    tree.assert_unchanged()


@pytest.mark.parametrize("command", ["geometry", "sections"])
@pytest.mark.parametrize("place", PLACES)
def test_vt2_diagnostic_paths_say_not_a_surface_artifact(tree, metric, place, command, tmp_path):
    pred = tree.place(place)
    out = tmp_path / "out.json"
    if command == "geometry":
        argv = ["geometry", pred, metric.ds, "--tls-ply", metric.tls, "--diagnostic"]
    else:
        argv = ["sections", pred, metric.ds]
    r = cli("eval", *argv, "--out", out)
    assert_refused(r, f"{pred}: not a surface artifact (no surface.json) and not a PLY file")
    assert not out.exists()
    tree.assert_unchanged()


@pytest.mark.parametrize("command", ["geometry", "sections"])
def test_vt2_the_visual_model_is_refused_by_its_frame(tree, metric, command, tmp_path):
    """#12 (a): HEAD's own sentence, from ``to_tls``. The model carries its label, so neither
    the 2a refusal (no frame comment) nor a number is reached. The label itself is checked last,
    so a run that wrote the model without it fails on the refusal's phrase first (§8 V-T2)."""
    out = tmp_path / "out.json"
    if command == "geometry":
        argv = [
            "geometry",
            tree.model,
            metric.ds,
            "--tls-ply",
            metric.tls,
            "--diagnostic",
            "--no-holdout-only",
        ]
    else:
        argv = ["sections", tree.model, metric.ds]
    r = cli("eval", *argv, "--out", out)
    assert_refused(r, FRAME_REFUSAL)
    for absent in ("PLY has no frame comment", "acc median", "mean A"):
        assert not has(r.output, absent), (absent, r.output)
    assert not out.exists()
    tree.assert_unchanged()
    assert read_ply(tree.model).frame == "SFM_INTERNAL"


@pytest.mark.parametrize("command", ["geometry", "geometry --diagnostic", "sections"])
@pytest.mark.parametrize("place", PLACES)
def test_vt2_a_visual_tree_as_the_dataset_has_no_manifest(tree, metric, place, command, tmp_path):
    """The DATASET place, with a scanner cloud of the metric dataset as the prediction, so the
    dataset is the only input that is wrong."""
    ds = tree.place(place)
    out = tmp_path / "out.json"
    if command == "sections":
        argv = ["sections", metric.init, ds]
    else:
        argv = ["geometry", metric.init, ds, "--tls-ply", metric.tls]
        if command.endswith("--diagnostic"):
            argv.append("--diagnostic")
    r = cli("eval", *argv, "--out", out)
    assert_refused(r, f"{ds}: no manifest.json")
    assert not out.exists()
    tree.assert_unchanged()


# ---------------------------------------------------------------- V-T3 eval volume, change, change-pair


@pytest.mark.parametrize("diagnostic", [False, True], ids=["claim", "diagnostic"])
def test_vt3_eval_volume_refuses_visual_json_as_sections(tree, metric, diagnostic, tmp_path):
    out = tmp_path / "volume.json"
    extra = ["--diagnostic"] if diagnostic else []
    r = cli("eval", "volume", tree.record, metric.ds, *extra, "--out", out)
    assert_refused(r, f"{tree.record}: not a section artifact (no 'section_id')")
    assert not has(r.output, "m³")
    assert not out.exists()
    tree.assert_unchanged()


def test_vt3_eval_change_refuses_visual_json(tree, tmp_path):
    out = tmp_path / "change.json"
    r = cli("eval", "change", tree.record, tree.record, "--out", out)
    assert_refused(r, f"{tree.record}: not a section artifact (no 'section_id')")
    assert not has(r.output, "m³")
    assert not out.exists()
    tree.assert_unchanged()


@pytest.mark.parametrize("diagnostic", [False, True], ids=["claim", "diagnostic"])
@pytest.mark.parametrize("place", PLACES)
def test_vt3_change_pair_refuses_a_visual_tree_as_an_epoch_dataset(
    tree, place, diagnostic, tmp_path
):
    """``tests/change_pair_scene.py``'s spec with epoch a's ``dataset_dir`` set to the visual
    tree: step 3 refuses it as a U check, which has no diagnostic mode (Phase 7 §6)."""
    ds = tree.place(place)
    spec = cps.with_overrides(cps.spec_dict(), {"epoch_a.dataset_dir": str(ds)})
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    out = tmp_path / "pair"
    extra = ["--diagnostic"] if diagnostic else []
    r = cli("eval", "change-pair", spec_path, "--out", out, *extra)
    assert_refused(
        r,
        "change pair refused at check build_config_verified (U)",
        f"epoch a: {ds}: no manifest.json",
    )
    assert not out.exists()
    tree.assert_unchanged()


# ---------------------------------------------------------------- V-T4 e2e, dataset golden-gate


@pytest.mark.parametrize("place", PLACES)
def test_vt4_e2e_run_finds_no_config_in_a_visual_tree(tree, place, tmp_path):
    config = tree.place(place)
    work = tmp_path / "work"
    r = cli("e2e", "run", config, "-w", work)
    assert_refused(r, f"workflow config {config} not found")
    assert not work.exists()
    tree.assert_unchanged()


def test_vt4_e2e_run_refuses_visual_json_as_its_config(tree, tmp_path):
    """E7: the strict ``E2EConfig`` does not read a visual record (§5.1 3)."""
    work = tmp_path / "work"
    r = cli("e2e", "run", tree.record, "-w", work)
    assert_refused(r, f"{tree.record}:", "validation error", "for E2EConfig")
    assert not work.exists()
    tree.assert_unchanged()


@pytest.mark.parametrize("command", ["status", "report"])
@pytest.mark.parametrize("place", PLACES)
def test_vt4_e2e_status_and_report_find_no_workflow(tree, place, command, tmp_path):
    work = tree.place(place)
    out = tmp_path / "out"
    option = "--json" if command == "status" else "--out"
    r = cli("e2e", command, "-w", work, option, out)
    phrase = "no workflow there" + (" to report on" if command == "report" else "")
    assert_refused(r, f"{work / 'workflow.json'}: {phrase}")
    assert not out.exists()
    tree.assert_unchanged()


@pytest.mark.parametrize("place", PLACES)
def test_vt4_golden_gate_finds_no_manifest(tree, place, tmp_path):
    ds = tree.place(place)
    out = tmp_path / "gate"
    r = cli("dataset", "golden-gate", ds, "--out", out)
    assert_refused(r, f"{ds}: no manifest.json")
    assert not out.exists()
    tree.assert_unchanged()


# ---------------------------------------------------------------- V-T8 the names a visual run never writes


def test_vt8_a_visual_run_writes_none_of_the_names_the_refusals_rely_on(tree):
    w = tree.workdir
    assert forbidden_entries(w) == []
    docs = {p.relative_to(w).as_posix() for p, _ in json_documents(w)}
    # the scan saw the records, so an empty result is not an empty scan
    rel_record = tree.record.relative_to(w).as_posix()
    assert {"frameset/frameset.json", "sfm/sfm.json", rel_record} <= docs
    assert section_id_keys(w) == []
    # §4.1, §4.6: beyond the stage results, a visual run adds only the empty lock files
    assert sorted(p.name for p in w.iterdir()) == [
        ".minegs-write.lock",
        "frameset",
        "sfm",
        "visual",
    ]
    assert sorted(p.name for p in (w / "visual").iterdir()) == [
        ".minegs-write.lock",
        tree.visual_dir.name,
    ]
    for lock in (w / ".minegs-write.lock", w / "visual" / ".minegs-write.lock"):
        assert lock.read_bytes() == b""


# ---------------------------------------------------------------- V-T9 the other manifest and run.json readers

Case = Callable[[Path, SimpleNamespace, Path], list[Any]]

#: E13: every other command that reads a dataset's manifest, the visual tree as the dataset.
#: E12 (``train run``) and the DATASET place of ``eval volume``/``eval render-depth`` read the
#: same line; they are here too.
MANIFEST_READERS: dict[str, Case] = {
    "eval-protocol": lambda t, m, o: ["eval", "protocol", t],
    "eval-render": lambda t, m, o: [
        "eval",
        "render",
        o / "renders",
        t,
        "--out",
        o / "render.json",
    ],
    "eval-compare-paths-tls-side": lambda t, m, o: [
        "eval",
        "compare-paths",
        t,
        m.ds,
        *sections_options(o),
    ],
    "eval-compare-paths-image-side": lambda t, m, o: [
        "eval",
        "compare-paths",
        m.ds,
        t,
        *sections_options(o),
    ],
    "dataset-validate": lambda t, m, o: ["dataset", "validate", t],
    "dataset-info": lambda t, m, o: ["dataset", "info", t],
    "dataset-chunk-plan": lambda t, m, o: [
        "dataset",
        "chunk-plan",
        t,
        "--core-length-m",
        "30",
        "--overlap-m",
        "5",
        "--out",
        o / "plan",
    ],
    "dataset-depth-supervision-sfm-tracks": lambda t, m, o: [
        "dataset",
        "depth-supervision",
        t,
        "--source",
        "sfm_tracks",
        "--out",
        o / "depth_supervision",
    ],
    "dataset-depth-supervision-tls-projection": lambda t, m, o: [
        "dataset",
        "depth-supervision",
        t,
        "--source",
        "tls_projection",
        "--cloud",
        m.tls,
        "--out",
        o / "depth_supervision",
    ],
    "train-run": lambda t, m, o: ["train", "run", t],
    "eval-volume-dataset": lambda t, m, o: [
        "eval",
        "volume",
        o / "sections.json",
        t,
        "--out",
        o / "volume.json",
    ],
    "eval-render-depth-dataset": lambda t, m, o: [
        "eval",
        "render-depth",
        o / "run",
        t,
        "--out",
        o / "rendered_depth",
    ],
}

#: E13a: the commands that read a run's ``run.json``, the visual tree as the run.
RUN_READERS: dict[str, Case] = {
    "eval-render-depth": lambda t, m, o: [
        "eval",
        "render-depth",
        t,
        m.ds,
        "--out",
        o / "rendered_depth",
    ],
    "eval-surface-depth": lambda t, m, o: [
        "eval",
        "surface-depth",
        o / "depth",
        m.ds,
        "--run-dir",
        t,
        "--out",
        o / "surface",
    ],
    "eval-chunk-set": lambda t, m, o: [
        "eval",
        "chunk-set",
        m.ds,
        "--chunk-plan",
        m.plan,
        "--run",
        t,
        "--reference-sections",
        o / "reference.json",
        "--out",
        o / "chunk_set",
    ],
    "eval-compare-execution": lambda t, m, o: [
        "eval",
        "compare-execution",
        t,
        t,
        "--out",
        o / "comparison",
    ],
}


def sections_options(o: Path) -> list[Any]:
    return [
        "--tls-sections",
        o / "a.json",
        "--tls-reference-sections",
        o / "b.json",
        "--image-sections",
        o / "c.json",
        "--image-reference-sections",
        o / "d.json",
        "--out",
        o / "comparison",
    ]


def run_case(tree: VisualTree, metric: SimpleNamespace, place: str, case: Case, tmp_path: Path):
    """Run *case* with the visual tree at *place*; ``tmp_path/out`` holds every output path and
    the one empty input directory a command is given, and nothing may appear there."""
    t = tree.place(place)
    o = tmp_path / "out"
    o.mkdir()
    (o / "depth").mkdir()  # surface-depth's DEPTH_DIR: an existing, empty directory
    before = snapshot(o)
    return t, cli(*case(t, metric, o)), lambda: snapshot(o) == before


@pytest.mark.parametrize("name", list(MANIFEST_READERS))
@pytest.mark.parametrize("place", PLACES)
def test_vt9_manifest_readers_refuse_a_visual_tree(tree, metric, place, name, tmp_path):
    t, r, nothing_written = run_case(tree, metric, place, MANIFEST_READERS[name], tmp_path)
    assert_refused(r, f"{t}: no manifest.json")
    assert nothing_written()
    tree.assert_unchanged()


@pytest.mark.parametrize("place", PLACES)
def test_vt9_sync_push_refuses_a_visual_tree(tree, metric, place, tmp_path):
    """E13 ``sync push`` (``--dry-run``: the refusal comes before rclone is looked for, and a
    variant without it must not reach a transfer)."""
    case: Case = lambda t, m, o: ["sync", "push", t, "remote:visual", "--dry-run"]  # noqa: E731
    t, r, nothing_written = run_case(tree, metric, place, case, tmp_path)
    assert_refused(r, f"{t} is not a dataset: no manifest.json")
    assert not has(r.output, "rclone")
    assert nothing_written()
    tree.assert_unchanged()


@pytest.mark.parametrize("name", list(RUN_READERS))
@pytest.mark.parametrize("place", PLACES)
def test_vt9_run_readers_refuse_a_visual_tree(tree, metric, place, name, tmp_path):
    t, r, nothing_written = run_case(tree, metric, place, RUN_READERS[name], tmp_path)
    assert_refused(r, f"{t}: no run.json")
    assert nothing_written()
    tree.assert_unchanged()


# ---------------------------------------------------------------- V-T10 dataset migrate


@pytest.mark.parametrize("out", [False, True], ids=["in-place", "out"])
def test_vt10_dataset_migrate_refuses_visual_json_and_leaves_its_bytes(tree, out, tmp_path):
    """``migrate`` overwrites in place by default (``cli/dataset.py``): the strict ``Manifest``
    load must refuse before anything is saved."""
    sha = hashlib.sha256(tree.record.read_bytes()).hexdigest()
    target = tmp_path / "migrated.json"
    extra = ["--out", target] if out else []
    r = cli("dataset", "migrate", tree.record, *extra)
    assert_refused(r, f"{tree.record}:", "validation error", "for Manifest")
    assert hashlib.sha256(tree.record.read_bytes()).hexdigest() == sha
    assert not target.exists()
    tree.assert_unchanged()
