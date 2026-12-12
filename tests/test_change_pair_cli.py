"""Phase 7 C3: the ``minegs eval change-pair SPEC --out DIR [--diagnostic]`` CLI.

docs/PHASE7_CONTRACT.md §6 (one fixed file ``DIR/change_pair.json``, ``--out`` required,
write-once ``output_write_once`` (U) before anything else and never through ``dump_json``, JSON to
the file only and human lines to the console only, exit codes through ``run_guarded``: 0/2/3/4),
§7 and the CLI items of §9 (출력 파일 존재, ``--diagnostic`` 에서도 ``spec_file``, exit code per
class), and the instruction's §3.4 test outside the contract (Korean directory, UTF-8 BOM, paths
relative to the spec file, cp949 refused with UTF-8 guidance) at CLI level.

The epochs are the C2 materialized ones (``tests/change_pair_epochs.py``): two synthetic staging
trees with different seeds, built by the real builder with the explicit Matterport-like
``R_e57cam_from_cam`` and one supplied ``TLS_GLOBAL`` axis file, each run through the e2e chain
(stand-in trainer, z-buffering ``TunnelDepthRenderer``). Both trees share the generator's SOURCE
frame and both builds declare it ``TLS_GLOBAL``: a synthetic-only assumption (§10), not frame
evidence; the spec's datum declaration says so and the record's notes carry it.

Assertion order (§9 판정 단언 규칙, instruction §5.1). A test aimed at a P or E check first writes
the ``--diagnostic`` record through the CLI, asserts the target check's status and every other
E/P/N check's status against the base fixture's record, and only then asserts the exit code of
the run without ``--diagnostic``. Two bases:

* the surface base (G1c-shaped): steps 6 and 10-15 pass, so the exit without ``--diagnostic`` is
  3 (``frame_gate`` and ``significance_gate`` undecidable, ``real_execution`` refused);
* the raw_cloud base: step 14 ``section_evidence`` is always refused (§5.4-6), so the exit
  without ``--diagnostic`` is 2 and a later target is seen in the record only.

No ΔV here is recovery evidence: the trainer and the renderer are stand-ins.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
from pathlib import Path
from types import SimpleNamespace

import pytest
import typer
from minegs.chunks.plan import build_chunk_plan
from minegs.cli import eval_cmd
from minegs.cli.main import app
from minegs.core.provenance import sha256_file
from minegs.eval.change import pair_eval
from minegs.eval.change.pair import ChangePairRecord, check_change_record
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
#: Steps 6 and 10-15 of §6: what the surface base must pass before it is a base (§9 기준 fixture).
STEPS_6_AND_10_TO_15 = (
    "axis_common",
    "axis_input_witness",
    "chunked",
    "capture_order",
    "epoch_protocol",
    "slab_containment",
    "section_evidence",
    "coverage_complete",
)


# ============================================================================ helpers


def invoke(spec: Path | str, out: Path, *, diagnostic: bool, using: CliRunner | None = None):
    argv = ["eval", "change-pair", str(spec), "--out", str(out)]
    if diagnostic:
        argv.append("--diagnostic")
    return (using or runner).invoke(app, argv)


def flat(text: str) -> str:
    """Rich wraps console lines at 80 columns and folds long paths mid-word: compare without any
    whitespace, so a message or path is matched whole wherever the wrap fell."""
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


def chunk_binding(plan, plan_path: Path, chunk_id: str) -> dict:
    """``RunRecord.chunk`` for *chunk_id* of a verified plan, as the Phase 5 trainer records it
    (``tests/test_phase5_compose.py::_binding``)."""
    c = plan.chunk(chunk_id)
    return {
        "plan_id": plan.plan_id,
        "plan_digest": plan.plan_digest,
        "plan_path": str(Path(plan_path).resolve()),
        "chunk_id": c.chunk_id,
        "ordinal": c.ordinal,
        "n_chunks": len(plan.chunks),
        "core_range_m": list(c.core_range_m),
        "support_range_m": list(c.support_range_m),
        "capture_groups": list(c.capture_groups),
        "images": list(c.images),
        "actual_image_support_m": list(c.actual_image_support_m),
        "scene_scale": None,
    }


# ============================================================================ fixtures


@pytest.fixture(scope="module")
def pair(tmp_path_factory) -> ep.EpochPair:
    return ep.epoch_pair(tmp_path_factory)


def _base(root: Path, a: dict, b: dict) -> SimpleNamespace:
    spec = write_spec(root, a, b)
    out = root / "out"
    result = invoke(spec, out, diagnostic=True)
    assert result.exit_code == 0, result.output
    return SimpleNamespace(spec=spec, out=out, result=result, record=record_at(out))


@pytest.fixture(scope="module")
def surface_base(pair, tmp_path_factory) -> SimpleNamespace:
    """The surface base's --diagnostic run through the CLI (both e2e reports named)."""
    return _base(tmp_path_factory.mktemp("cli_surface_base"), surface(pair.a), surface(pair.b))


@pytest.fixture(scope="module")
def raw_base(pair, tmp_path_factory) -> SimpleNamespace:
    """The raw_cloud base's --diagnostic run through the CLI (the e2e-cut TLS sections)."""
    return _base(tmp_path_factory.mktemp("cli_raw_base"), raw(pair.a), raw(pair.b))


# ============================================================================ the command


def test_the_command_takes_spec_out_and_diagnostic_only_and_out_is_required(tmp_path):
    """§6: ``SPEC --out DIR [--diagnostic]`` and nothing else; ``--out`` is required."""
    command = typer.main.get_command(app).commands["eval"].commands["change-pair"]
    assert [p.name for p in command.params] == ["spec", "out", "diagnostic"]
    out_param = next(p for p in command.params if p.name == "out")
    assert out_param.required and out_param.opts == ["--out"]
    r = runner.invoke(app, ["eval", "change-pair", str(tmp_path / "spec.json")])
    # Click's own usage error, rendered by typer's rich panel. Typer forces a colour terminal when
    # GITHUB_ACTIONS / FORCE_COLOR / PY_COLORS is set, and then splits "--out" with SGR codes, so
    # the codes are dropped before the text is read.
    plain = re.sub(r"\x1b\[[0-9;]*m", "", r.output)
    assert r.exit_code == 2 and "Missing option '--out'" in plain
    assert list(tmp_path.iterdir()) == []


def test_a_diagnostic_run_writes_one_utf8_record_that_round_trips(
    surface_base, tmp_path, monkeypatch
):
    """§6: exit 0 with --diagnostic, the record at the fixed name, JSON in the file only.

    The file is exactly ``VersionedModel.save``'s serialisation of the record it holds, so it
    reads back to the same record and ``check_change_record`` accepts it (§4.3). ``dump_json`` is
    made to fail for this run: the record never goes through it (it overwrites, §6). The console
    carries the claim, every refusal, the maturity line and where the record went; stdout holds
    no JSON.
    """

    def no_dump_json(*_a, **_k):
        raise AssertionError("change-pair must not write through dump_json")

    monkeypatch.setattr(eval_cmd, "dump_json", no_dump_json)
    out = tmp_path / "out"
    r = invoke(surface_base.spec, out, diagnostic=True, using=stream_runner())
    assert r.exit_code == 0, r.output
    target = out / "change_pair.json"
    assert sorted(p.name for p in out.iterdir()) == ["change_pair.json"]  # no partial left
    # the permissions any file written here gets (umask), not a temporary file's owner-only 0o600
    reference = tmp_path / "reference.txt"
    reference.write_text("x\n", encoding="utf-8")
    assert stat.S_IMODE(target.stat().st_mode) == stat.S_IMODE(reference.stat().st_mode)
    text = target.read_bytes().decode("utf-8")
    rec = ChangePairRecord.load(target)
    assert text == json.dumps(rec.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
    assert rec.claim == "geometry_diagnostic"
    assert statuses(rec) == statuses(surface_base.record)
    check_change_record(rec)
    # human lines on the console, the record in the file only
    assert '"change_id"' not in r.output and '"judgement"' not in r.output
    assert says(r, f"change pair {rec.change_id}: claim geometry_diagnostic")
    for line in rec.judgement.refusals:
        assert says(r, f"refused: {line}")
    assert says(r, rec.maturity)
    assert says(r, f"wrote {target}")
    assert r.stderr == ""


def test_the_surface_base_passes_steps_6_and_10_to_15_and_exits_3(surface_base, tmp_path):
    """§9 기준 fixture: the base's --diagnostic record passes steps 6 and 10-15; without
    --diagnostic it is exit 3 at frame_gate, with significance_gate undecidable and
    real_execution refused (§10 G1c), every refusal listed (§6)."""
    st = statuses(surface_base.record)
    assert {n: st[n] for n in STEPS_6_AND_10_TO_15} == dict.fromkeys(STEPS_6_AND_10_TO_15, "pass")
    assert st["frame_gate"] == "undecidable" and st["significance_gate"] == "undecidable"
    assert st["real_execution"] == "refused"
    assert surface_base.record.claim == "geometry_diagnostic"
    r = refused_without_diagnostic(tmp_path, surface_base.spec, 3)
    assert says(r, "protocol violation:")
    assert says(r, "refused at check frame_gate (P)")
    for line in ("frame_gate (undecidable)", "significance_gate (undecidable)", "real_execution"):
        assert says(r, line)


def test_the_raw_cloud_base_writes_its_record_once_and_exits_2_at_section_evidence(
    raw_base, tmp_path
):
    """Instruction §5.5 change-pair smoke: --diagnostic exit 0 and the record; the same command
    again exit 2 (write-once); without --diagnostic exit 2 at section_evidence (§5.4-6)."""
    st = statuses(raw_base.record)
    assert st["section_evidence"] == "refused"
    assert {st[n] for n in ("chunked", "method_identity", "real_execution")} == {"refused"}
    assert raw_base.record.epoch_a.compute is None and raw_base.record.epoch_b.compute is None
    before = (raw_base.out / "change_pair.json").read_bytes()
    again = invoke(raw_base.spec, raw_base.out, diagnostic=True)
    assert again.exit_code == 2 and says(again, "refused at check output_write_once (U)")
    assert (raw_base.out / "change_pair.json").read_bytes() == before
    r = refused_without_diagnostic(tmp_path, raw_base.spec, 2)
    assert says(r, "refused at check section_evidence (E)")


# ============================================================================ write-once (§6 step 1)


@pytest.mark.parametrize("diagnostic", [True, False], ids=["diagnostic", "claim"])
def test_a_second_run_into_the_same_directory_is_refused_and_the_record_is_untouched(
    raw_base, tmp_path, diagnostic
):
    """§6 step 1, §7 ``output_write_once``, §9 record: the output exists → exit 2, U, with or
    without --diagnostic; the record keeps its bytes and its mtime, and nothing else appears."""
    out = tmp_path / "out"
    assert invoke(raw_base.spec, out, diagnostic=True).exit_code == 0
    target = out / "change_pair.json"
    before = (target.read_bytes(), target.stat().st_mtime_ns)
    r = invoke(raw_base.spec, out, diagnostic=diagnostic)
    assert r.exit_code == 2, r.output
    assert says(r, "refused at check output_write_once (U)") and says(r, str(target))
    assert (target.read_bytes(), target.stat().st_mtime_ns) == before
    assert sorted(p.name for p in out.iterdir()) == ["change_pair.json"]


def test_write_once_is_checked_before_the_spec_is_read(tmp_path):
    """§6: step 1 comes before step 2. With an existing output and no spec file at all the
    refusal is output_write_once, not spec_file; a dangling link by that name counts as there."""
    out = tmp_path / "out"
    out.mkdir()
    target = out / "change_pair.json"
    target.write_text("{}\n", encoding="utf-8")
    r = invoke(tmp_path / "absent.json", out, diagnostic=True)
    assert r.exit_code == 2 and says(r, "refused at check output_write_once (U)")
    assert not says(r, "spec_file")
    target.unlink()
    target.symlink_to(tmp_path / "nowhere.json")
    r = invoke(tmp_path / "absent.json", out, diagnostic=True)
    assert r.exit_code == 2 and says(r, "refused at check output_write_once (U)")
    assert target.is_symlink() and not (tmp_path / "nowhere.json").exists()


def test_a_record_appearing_while_the_pair_is_evaluated_is_not_overwritten(
    raw_base, tmp_path, monkeypatch
):
    """Write-once holds at the write itself, not only at step 1: a file that appears at the target
    after step 1 is refused as output_write_once and keeps its bytes; no temporary file is left."""
    out = tmp_path / "out"
    target = out / "change_pair.json"
    real = pair_eval.evaluate_change_pair

    def evaluate_then_race(spec_path, *, diagnostic):
        rec = real(spec_path, diagnostic=diagnostic)
        out.mkdir(parents=True, exist_ok=True)
        target.write_text("another writer\n", encoding="utf-8")
        return rec

    monkeypatch.setattr(pair_eval, "evaluate_change_pair", evaluate_then_race)
    r = invoke(raw_base.spec, out, diagnostic=True)
    assert r.exit_code == 2 and says(r, "refused at check output_write_once (U)"), r.output
    assert target.read_text(encoding="utf-8") == "another writer\n"
    assert sorted(p.name for p in out.iterdir()) == ["change_pair.json"]


def test_without_hard_links_the_record_is_created_exclusively(raw_base, tmp_path, monkeypatch):
    """On a filesystem with no hard links (``os.link`` fails) the record is still written once:
    exclusive create, the same bytes, and an existing record is still refused."""

    def no_links(src, dst, *a, **k):
        raise PermissionError(1, "Operation not permitted (no hard links here)")

    monkeypatch.setattr(os, "link", no_links)
    out = tmp_path / "out"
    r = invoke(raw_base.spec, out, diagnostic=True)
    assert r.exit_code == 0, r.output
    target = out / "change_pair.json"
    rec = ChangePairRecord.load(target)
    assert target.read_text(encoding="utf-8") == (
        json.dumps(rec.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
    )
    assert sorted(p.name for p in out.iterdir()) == ["change_pair.json"]
    before = target.read_bytes()
    # the same race as above, on this filesystem: exclusive create refuses the existing file
    real = pair_eval.evaluate_change_pair
    other = tmp_path / "other"
    racing = other / "change_pair.json"

    def evaluate_then_race(spec_path, *, diagnostic):
        rec = real(spec_path, diagnostic=diagnostic)
        other.mkdir()
        racing.write_text("another writer\n", encoding="utf-8")
        return rec

    monkeypatch.setattr(pair_eval, "evaluate_change_pair", evaluate_then_race)
    r = invoke(raw_base.spec, other, diagnostic=True)
    assert r.exit_code == 2 and says(r, "refused at check output_write_once (U)")
    assert racing.read_text(encoding="utf-8") == "another writer\n"
    assert sorted(p.name for p in other.iterdir()) == ["change_pair.json"]
    assert target.read_bytes() == before


@pytest.mark.parametrize("shape", ["a regular file", "a dangling link", "a path under a file"])
def test_an_out_that_is_not_a_directory_is_refused_before_the_pair_is_evaluated(
    tmp_path, monkeypatch, shape
):
    """``--out`` must be a directory or a path where one can be made. A regular file, a dangling
    link, or a path under a file is refused as a ``ContractError`` (exit 2, not a traceback):
    §6 names no check for it, so the refusal carries none (Phase 8's file-as-``--out-root``
    precedent). It comes with step 1, before step 2: the spec (absent here) is not read, the pair
    is not evaluated, nothing is created and the blocking path keeps its bytes."""
    calls = []

    def not_reached(*a, **k):
        calls.append(a)
        raise AssertionError("the pair must not be evaluated")

    monkeypatch.setattr(pair_eval, "evaluate_change_pair", not_reached)
    blocker = tmp_path / "blocker"
    if shape == "a dangling link":
        blocker.symlink_to(tmp_path / "nowhere")
    else:
        blocker.write_text("not a directory\n", encoding="utf-8")
    out = blocker / "sub" if shape == "a path under a file" else blocker
    r = invoke(tmp_path / "absent.json", out, diagnostic=True)
    assert r.exit_code == 2, r.output
    assert says(r, f"error: --out {out}: {blocker} exists and is not a directory")
    assert says(r, "nothing was evaluated")
    assert not says(r, "spec_file") and calls == []
    if shape == "a dangling link":
        assert blocker.is_symlink() and not (tmp_path / "nowhere").exists()
    else:
        assert blocker.read_text(encoding="utf-8") == "not a directory\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["blocker"]


def test_an_out_that_turns_into_a_file_while_the_pair_is_evaluated_is_refused(
    raw_base, tmp_path, monkeypatch
):
    """The same at the write: ``--out`` was free at step 1 but a file took its name while the pair
    was evaluated. The directory cannot be made, which is a ``ContractError`` naming the path
    (exit 2), not a traceback; the file keeps its bytes and nothing else appears."""
    out = tmp_path / "out"
    real = pair_eval.evaluate_change_pair

    def evaluate_then_block(spec_path, *, diagnostic):
        rec = real(spec_path, diagnostic=diagnostic)
        out.write_text("another writer\n", encoding="utf-8")
        return rec

    monkeypatch.setattr(pair_eval, "evaluate_change_pair", evaluate_then_block)
    r = invoke(raw_base.spec, out, diagnostic=True)
    assert r.exit_code == 2, r.output
    assert says(r, f"error: cannot create {out}") and says(r, "nothing was written")
    assert out.read_text(encoding="utf-8") == "another writer\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["out"]


# ============================================================================ U: exit 2, no record


def _drop_declaration(d):
    del d["datum_declaration"]


MALFORMED_SPECS = {
    "unknown key": lambda d: d.update(note="not a spec field"),
    "missing field": _drop_declaration,
    "lo >= hi": lambda d: d["change_ranges"][0].update(range_m=[28.0, 24.0]),
    "intent typo": lambda d: d["change_ranges"][0].update(intent="excavaton"),
}


@pytest.mark.parametrize("diagnostic", [True, False], ids=["diagnostic", "claim"])
@pytest.mark.parametrize("edit", MALFORMED_SPECS.values(), ids=MALFORMED_SPECS.keys())
def test_a_malformed_spec_is_refused_at_spec_file_and_nothing_is_written(
    pair, tmp_path, edit, diagnostic
):
    """§9 record, §7 ``spec_file``: unknown key, missing field, lo ≥ hi, intent typo → exit 2,
    with --diagnostic too, and no record (the output directory is not even created)."""
    spec = ep.spec_dict(raw(pair.a), raw(pair.b))
    edit(spec)
    path = ep.write_spec(tmp_path / "spec" / "pair.json", spec)
    out = tmp_path / "out"
    r = invoke(path, out, diagnostic=diagnostic)
    assert r.exit_code == 2, r.output
    assert says(r, "refused at check spec_file (U)")
    assert not out.exists()


NOT_FINITE_BOUNDS = {
    # the C4 A7 case: an infinite datum support bound used to be written as -Infinity (exit 0)
    "support -inf": {"datum_support_ranges_m": [(float("-inf"), ep.SUPPORT_M[1])]},
    # a string read as its number: the same pair, so it used to evaluate (exit 0)
    "stability '32'": {"stability_ranges_m": [("32", ep.STABILITY_M[1])]},
    "change hi .inf": {
        "change_ranges": [
            {
                "range_id": "patch",
                "range_m": [ep.CHANGE_M[0], float("inf")],
                "intent": "excavation",
                "expected_direction": "increase",
            }
        ]
    },
    "change lo true": {
        "change_ranges": [
            {
                "range_id": "patch",
                "range_m": [True, ep.CHANGE_M[1]],
                "intent": "excavation",
                "expected_direction": "increase",
            }
        ]
    },
}


@pytest.mark.parametrize("diagnostic", [True, False], ids=["diagnostic", "claim"])
@pytest.mark.parametrize("ranges", NOT_FINITE_BOUNDS.values(), ids=NOT_FINITE_BOUNDS.keys())
def test_a_range_bound_that_is_not_a_finite_number_is_refused_at_spec_file(
    pair, tmp_path, ranges, diagnostic
):
    """PO decision 2026-12-13 (§4.1): a YAML spec whose range bound is ``.inf``, ``true`` or a
    quoted number is refused at step 2 ``spec_file`` (U): exit 2, with --diagnostic too, and no
    output directory. Before the decision these read as numbers (``-.inf`` reached the record)."""
    spec = ep.spec_dict(raw(pair.a), raw(pair.b), **ranges)
    path = ep.write_spec(tmp_path / "spec" / "pair.yaml", spec)
    out = tmp_path / "out"
    r = invoke(path, out, diagnostic=diagnostic)
    assert r.exit_code == 2, r.output
    assert says(r, "refused at check spec_file (U)")
    assert any(says(r, m) for m in ("finite number", "valid number", "boolean is not a range")), (
        r.output
    )
    assert not out.exists()


def _partial_thresholds(root: Path) -> str:
    gate = dict(ep.TEST_FRAME_GATE)
    del gate["datum_max_rmse_m"]
    return str(ep.write_thresholds(root / "thresholds" / "partial.json", frame_gate=gate))


@pytest.mark.parametrize("case", ["thresholds_file", "spec_expectations"])
def test_a_u_refusal_with_diagnostic_is_exit_2_and_writes_no_record(pair, tmp_path, case):
    """§6 class table: U has no --diagnostic exemption. A partial frame gate (step 2,
    ``thresholds_file``) and a spec whose expected epoch id is not the manifest's (step 4,
    ``spec_expectations``) are exit 2 with --diagnostic, and nothing is written."""
    if case == "thresholds_file":
        spec = write_spec(
            tmp_path, raw(pair.a), raw(pair.b), thresholds=_partial_thresholds(tmp_path)
        )
    else:
        spec = write_spec(tmp_path, raw(pair.a), raw(pair.b, expected_epoch_id="ep9"))
    out = tmp_path / "out"
    r = invoke(spec, out, diagnostic=True)
    assert r.exit_code == 2, r.output
    assert says(r, f"refused at check {case} (U)")
    assert not out.exists()


# ============================================================================ P: exit 3 (surface base)


def test_no_stability_range_is_refused_at_stability_declared_and_exits_3(
    pair, surface_base, tmp_path
):
    """§5.6, §9 측정 last item: ``stability_ranges_m: []`` on the surface base. The --diagnostic
    record first: stability_declared refused, every other check as the base. Then exit 3, the
    refusal naming stability_declared (P) — the first refused P check in §6 order (16 < 17)."""
    spec = write_spec(tmp_path, surface(pair.a), surface(pair.b), stability_ranges_m=[])
    rec = diagnostic_record(tmp_path, spec)
    assert_target(rec, surface_base.record, stability_declared="refused")
    assert rec.stability is None and rec.claim == "geometry_diagnostic"
    r = refused_without_diagnostic(tmp_path, spec, 3)
    assert says(r, "refused at check stability_declared (P)")


# ============================================================================ E: exit 2 (raw_cloud base)


def test_a_face_advance_is_refused_at_coverage_complete_and_exits_2(pair, raw_base, tmp_path):
    """§5.5, §9 측정 (막장 전진) on the raw_cloud base: A's scan ends at 26.4 m, cut on the same
    grid. The --diagnostic record first: coverage_complete refused (step 15, E), every other
    check as the base. Then exit 2: step 14 ``section_evidence`` decides the class on this base,
    and the refusal list names coverage_complete too (§6: every refusal is listed)."""
    cloud, _ = ep.masked_tls_cloud(pair.a, tmp_path / "face.ply", [(26.4, 1e9)])
    sections = ep.cut_sections(pair.a.dataset_dir, cloud, tmp_path / "sections_face.json")
    spec = write_spec(tmp_path, raw(pair.a, sections=str(sections)), raw(pair.b))
    rec = diagnostic_record(tmp_path, spec)
    assert_target(rec, raw_base.record, coverage_complete="refused")
    (r_patch,) = rec.change_ranges
    assert r_patch.b_only_intervals_m == [(27.0, 28.0)]
    r = refused_without_diagnostic(tmp_path, spec, 2)
    assert says(r, "refused at check section_evidence (E)")
    assert says(r, "coverage_complete (refused)")


# ============================================================================ N: exit 4


def test_a_chunk_bound_run_is_not_yet_implemented_and_exits_4(pair, surface_base, tmp_path):
    """§5.7, §9 계산 (``RunRecord.chunk``): B's surface comes from a run of a chunk plan.

    The run is chunk-bound through the producer path, not by editing ``run.json``: a real plan
    (``build_chunk_plan``, written outside the dataset, one chunk over the 60 m axis) and a run
    minted by ``RunRecord.save`` with its binding, rendered, fused and sectioned like any run
    (``fresh_surface_chain``). The plan verifies, so the chunk's views are decided and the claim
    evidence re-cut passes. The --diagnostic record first: chunked refused (N), every other check
    as the surface base. Then exit 4 with the §5.7 message and nothing else (the other refusals
    are in the record only)."""
    plan, plan_path = build_chunk_plan(pair.b.dataset_dir, 100.0, 10.0, out_dir=tmp_path / "plan")
    (chunk,) = plan.chunks
    chain = ep.fresh_surface_chain(
        pair.b,
        tmp_path / "chain",
        "run_chunk_b",
        run={"chunk_id": chunk.chunk_id, "chunk": chunk_binding(plan, plan_path, chunk.chunk_id)},
    )
    # the cached e2e report names the cached run, not this one, so none is named
    b = surface(pair.b, e2e_report=False, sections=str(chain.sections))
    spec = write_spec(tmp_path, surface(pair.a), b)
    rec = diagnostic_record(tmp_path, spec)
    assert rec.judgement.check("chunked").evidence["chunk_bound_roles"] == ["b"]
    assert_target(rec, surface_base.record, chunked="refused")
    assert rec.claim == "geometry_diagnostic"
    r = refused_without_diagnostic(tmp_path, spec, 4, using=stream_runner())
    assert flat(r.stderr) == flat(f"not yet: {NYI_MESSAGE}")
    assert r.stdout == ""


# ============================================================================ §3.4 (outside the contract)


def _korean_tree(pair: ep.EpochPair, root: Path) -> dict[str, Path]:
    """Both datasets, their TLS clouds and raw-cloud sections, copied or cut under *root*."""
    paths: dict[str, Path] = {}
    for role, epoch in (("a", pair.a), ("b", pair.b)):
        here = root / f"측량 {role.upper()}"
        ds = ep.copy_dataset(epoch.dataset_dir, here / "데이터셋")
        cloud = here / "원본" / "스캔.ply"
        cloud.parent.mkdir(parents=True)
        shutil.copy2(epoch.tls_ply, cloud)
        paths[f"ds_{role}"] = ds
        paths[f"sec_{role}"] = ep.cut_sections(ds, cloud, here / "단면" / "단면.json")
    return paths


def test_a_spec_under_a_korean_directory_with_a_bom_runs_and_a_cp949_spec_is_refused(
    pair, tmp_path, monkeypatch
):
    """Instruction §3.4 (a test outside the contract; behaviour unchanged): the PO's Korean
    Windows layout (``D:\\KIGAM자료\\…``). Spec, thresholds and both datasets live under a Korean
    directory with spaces; the spec is saved with a UTF-8 BOM and names everything relative to
    its own directory, and the CLI runs from another cwd. The record stores the paths resolved
    against the spec file (§4.1) and is accepted by ``check_change_record``. The same spec saved
    as cp949 is refused at spec_file with UTF-8 guidance, exit 2, nothing written."""
    root = tmp_path / "KIGAM자료" / "변화 평가"
    tree = _korean_tree(pair, root)
    thresholds = ep.write_thresholds(root / "임계값" / "시험 전용.json")
    a = raw(pair.a, dataset_dir=str(tree["ds_a"]), sections=str(tree["sec_a"]))
    b = raw(pair.b, dataset_dir=str(tree["ds_b"]), sections=str(tree["sec_b"]))
    spec = ep.write_spec(
        root / "명세" / "변화 쌍.yaml", ep.spec_dict(a, b, thresholds=str(thresholds))
    )
    text = spec.read_text(encoding="utf-8")
    assert "../측량 A/데이터셋" in text and "../임계값/시험 전용.json" in text  # really relative
    spec.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))  # Notepad / PowerShell BOM
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)

    out = root / "결과"
    r = invoke(spec, out, diagnostic=True)
    assert r.exit_code == 0, r.output
    target = out / "change_pair.json"
    assert "KIGAM자료" in target.read_bytes().decode("utf-8")  # UTF-8, not escaped or cp949
    rec = ChangePairRecord.load(target)
    assert rec.spec_sha256 == sha256_file(spec)  # the bytes as saved, BOM included
    assert rec.spec.epoch_a.dataset_dir == str(tree["ds_a"].resolve())
    assert rec.spec.epoch_b.sections == str(tree["sec_b"].resolve())
    assert rec.spec.thresholds == str(thresholds.resolve())
    assert rec.thresholds_sha256 == sha256_file(thresholds)
    assert rec.epoch_b.dataset_dir == str(tree["ds_b"].resolve())
    check_change_record(rec)
    assert list(elsewhere.iterdir()) == []

    cp949 = root / "명세" / "변화 쌍 cp949.yaml"
    cp949.write_bytes(text.encode("cp949"))
    out949 = root / "결과 cp949"
    r = invoke(cp949, out949, diagnostic=True)
    assert r.exit_code == 2, r.output
    assert says(r, "refused at check spec_file (U)")
    assert says(r, "is not UTF-8 text") and says(r, "save it as UTF-8 (a BOM is accepted)")
    assert not out949.exists()


# ============================================================================ hostile review (C4)


def _thresholds_yaml_with_key(path: Path, key: str) -> Path:
    """A test-only thresholds file in YAML whose frame gate holds one more key, written as YAML
    text so the key keeps its YAML type (``5`` an int, ``~`` null)."""
    lines = [
        "schema_version: '1.0'",
        "thresholds_id: test_only_thresholds",
        "frame_gate:",
        *(f"  {k}: {v}" for k, v in ep.TEST_FRAME_GATE.items()),
        f"  {key}: 1",
        "significance: null",
        "calibration:",
        "  change_ids: [change_test_only_calibration]",
        "  dataset_hashes: []",
        f"  raw_asset_sha256: ['{'0' * 64}']",
        "decision_ref: 'test only: no ARCHITECTURE §14 entry, not a PO freeze'",
        "frozen_at: test only",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


@pytest.mark.parametrize("diagnostic", [True, False], ids=["diagnostic", "claim"])
@pytest.mark.parametrize("key, named", [("5", "5"), ("~", "None")], ids=["int key", "null key"])
def test_a_thresholds_frame_gate_key_that_is_not_a_string_is_exit_2_at_thresholds_file(
    pair, tmp_path, key, named, diagnostic
):
    """§7 ``thresholds_file`` (U, exit 2, no record with or without --diagnostic): an unknown
    frame gate name is refused by name even when YAML reads the key as an int or null. Hostile
    review C4 A2: that key was a ``TypeError`` traceback, exit 1."""
    thresholds = _thresholds_yaml_with_key(tmp_path / "thresholds" / "odd_key.yaml", key)
    spec = write_spec(tmp_path, raw(pair.a), raw(pair.b), thresholds=str(thresholds))
    out = tmp_path / "out"
    r = invoke(spec, out, diagnostic=diagnostic)
    assert r.exit_code == 2, r.output
    assert says(r, "refused at check thresholds_file (U)") and says(r, f"unknown {named}")
    assert not out.exists()


def test_a_failed_write_leaves_no_directory_it_made_behind(raw_base, tmp_path, monkeypatch):
    """§6 write-once; C3 "``--out`` 디렉터리는 record 를 쓸 때만 만든다". A write that fails after the
    directories were made (here fsync, as on a full disk) is a ContractError (exit 2) that says
    nothing was written, and it is so: no record, no temporary file and none of the directories
    this run made. A directory that was there before stays. Hostile review C4 A6: the made
    directories were left behind."""
    real = pair_eval.evaluate_change_pair

    def evaluate_then_fill_the_disk(spec_path, *, diagnostic):
        rec = real(spec_path, diagnostic=diagnostic)

        def no_space(fd):
            raise OSError(28, "No space left on device")

        monkeypatch.setattr(os, "fsync", no_space)
        return rec

    monkeypatch.setattr(pair_eval, "evaluate_change_pair", evaluate_then_fill_the_disk)
    kept = tmp_path / "kept"
    kept.mkdir()
    out = kept / "deep" / "er" / "out"
    r = invoke(raw_base.spec, out, diagnostic=True)
    assert r.exit_code == 2, r.output
    assert says(r, "cannot write") and says(r, "No space left on device")
    assert says(r, "nothing was written")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["kept"]
    assert list(kept.iterdir()) == []


@pytest.mark.parametrize("existing", [True, False], ids=["existing dir", "new dir"])
def test_an_out_with_dot_dot_is_read_as_one_path(raw_base, tmp_path, existing):
    """``--out X/change_pair.json/..`` names X (``..`` read lexically, as Windows and the shell's
    logical ``cd`` read it), and the record is written once at X/change_pair.json. Hostile review
    C4 A6: mkdir made a directory X/change_pair.json on the way and the run was then refused at
    output_write_once for the name it had just made, blocking every later run into X."""
    x = tmp_path / "x"
    if existing:
        x.mkdir()
    out = Path(f"{x}/{eval_cmd.CHANGE_PAIR_FILE}/..")
    r = invoke(raw_base.spec, out, diagnostic=True)
    assert r.exit_code == 0, r.output
    target = x / eval_cmd.CHANGE_PAIR_FILE
    assert target.is_file() and sorted(p.name for p in x.iterdir()) == ["change_pair.json"]
    assert says(r, f"wrote {target}")
    assert ChangePairRecord.load(target).claim == "geometry_diagnostic"
    again = invoke(raw_base.spec, x, diagnostic=True)
    assert again.exit_code == 2 and says(again, "refused at check output_write_once (U)")
