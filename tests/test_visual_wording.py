"""Phase 9 V1: the visual wording guard (docs/PHASE9_CONTRACT.md §5.2) and V-T7's V1 part.

WP1a, the guard itself: every §5.2 pattern bites on a probe that only it catches, the contract's
four probes are caught, keys are checked by pattern, unit tail and the Phase 8 words with only
the key ``metric`` exempt, the two whitelist constants pass and are the only exemptions, and the
Phase 8 guard is unchanged.

WP8, the guard where V1 has visual strings: the ``visual.json`` of a visual run of each kind
(every key, every minegs-written value), the ``--help`` of ``minegs visual``, ``visual train``
and ``visual run``, what the two commands print when they succeed, and every message literal of
the visual code (every module under ``minegs/visual/``, subpackages included, and
``minegs/cli/visual.py``). The exemptions are exact: the ``NOT_METRIC_BANNER`` line (a whole
console line, nothing near it), and the option name ``--stop-after`` (§6 freezes it) taken out
of the text that the Phase 8 words are checked against, and out of nothing else (D27).

Final review: the whole text of that visual code, docstrings and comments included, holds no
ranking word and no claim of a refusal without exception (§12.6).
"""

from __future__ import annotations

import ast
import enum
import json
import os
import re
import typing
from collections.abc import Iterable, Iterator
from pathlib import Path

import pytest
import typer.main
import typer.rich_utils
from minegs.cli import visual as cli_visual
from minegs.cli.main import app
from minegs.core.provenance import sha256_file
from minegs.ingest.video.models import load_frameset
from minegs.ingest.video.sfm.models import load_sfm
from minegs.visual import train as train_mod
from minegs.visual.records import (
    VISUAL_FILE,
    VisualRunRecord,
    find_visual_runs,
    minegs_strings,
    record_keys,
)
from minegs.visual.run import visual_run
from minegs.viz import wording
from minegs.viz.wording import (
    FORBIDDEN,
    NOT_METRIC_BANNER,
    VISUAL_EXEMPT_KEY,
    VISUAL_KEY_TAIL,
    VISUAL_RUN_PURPOSE,
    VISUAL_UNIT_PATTERNS,
    VISUAL_WHITELIST,
    WHITELIST,
    violations,
    visual_key_violations,
    visual_unit_violations,
    visual_violations,
)
from typer.testing import CliRunner

from visual_fakes import (
    StandInSfm,
    StandInTrainer,
    build_inputs,
    build_visual_run,
    minimal_visual_tree,
    textured_frames,
)

PKG = Path(__file__).resolve().parents[1] / "minegs"
runner = CliRunner()

#: §5.2's list, as V1 writes it (recorded verbatim in the contract's §12.2).
V1_PATTERNS = (
    r"\d\s*(mm|cm|km|m)\b",
    r"\d\s*(m²|m³|m\^?[23])",
    r"\b(metre|meter)s?\b",
    r"\bm(²|³)?\b",
    r"\bmetric\b",
    r"\baccurate\b",
    r"\baccuracy\b",
    r"\bvalidat(e|ed|es|ion)\b",
    r"\bmeasur(e|ed|es|ement|ing)\b",
    r"측정됨",
    r"정확",
    r"검증됨",
)

#: For each pattern, strings that pattern catches and no other §5.2 pattern does: removing any
#: one pattern lets its probes through.
ONLY_PROBES = {
    r"\d\s*(mm|cm|km|m)\b": ["3mm", "12 cm", "2km", "40m"],
    r"\d\s*(m²|m³|m\^?[23])": ["5m³", "3m²", "8m3", "4 m2"],
    r"\b(metre|meter)s?\b": ["two meters", "one metre", "Meter"],
    r"\bm(²|³)?\b": ["x m y", "M", "per m³ of"],
    r"\bmetric\b": ["metric", "Metric scale", "NOT METRIC"],
    r"\baccurate\b": ["accurate", "Accurate model"],
    r"\baccuracy\b": ["accuracy", "ACCURACY"],
    r"\bvalidat(e|ed|es|ion)\b": ["validated", "validation", "VALIDATE"],
    r"\bmeasur(e|ed|es|ement|ing)\b": ["measured", "measurement", "measuring", "Measure"],
    r"측정됨": ["측정됨"],
    r"정확": ["정확한 모델"],
    r"검증됨": ["검증됨"],
}


def test_the_visual_patterns_are_the_v1_list():
    assert [p.pattern for p in VISUAL_UNIT_PATTERNS] == list(V1_PATTERNS)
    assert all(p.flags & re.IGNORECASE for p in VISUAL_UNIT_PATTERNS)
    assert VISUAL_KEY_TAIL.pattern == r"_m$|_m2$|_m3$"
    assert set(ONLY_PROBES) == set(V1_PATTERNS)


@pytest.mark.parametrize("pattern", V1_PATTERNS)
def test_each_pattern_catches_probes_no_other_pattern_catches(pattern):
    for probe in ONLY_PROBES[pattern]:
        hits = [p.pattern for p in VISUAL_UNIT_PATTERNS if p.search(probe)]
        assert hits == [pattern], (probe, hits)
        assert visual_unit_violations([probe]) == [probe], probe
        assert visual_violations([probe]) == [probe], probe


def test_vt7_the_contract_probes_are_all_caught():
    probes = ["1.2 m", "area 3 m²", "span_m", "metric"]
    assert visual_violations(probes) == probes
    assert visual_unit_violations(probes) == probes
    # an underscore does not hide a word: span_m reads as "span m"
    assert visual_unit_violations(["measured_count", "frame_2m", "accuracy_check"]) == [
        "measured_count",
        "frame_2m",
        "accuracy_check",
    ]


def test_visual_violations_also_apply_the_phase8_words():
    for probe in ("before", "after the run", "changed", "merge", "Δ", "stop_after"):
        assert visual_violations([probe]) == [probe], probe
        assert visual_unit_violations([probe]) == [], probe


def test_clean_visual_strings_pass():
    clean = [
        "visual_20261216_0a1b2c",
        "SFM_INTERNAL",
        "arbitrary",
        "converted_from_txt",
        "substituted_stand_in_trainer",
        "mean_camera_up_v1",
        "PIL BICUBIC to (round(w / f), round(h / f)), RGB, PNG",
        "gsplat:examples/simple_trainer.py:57",
        "model/visual_20261216_0a1b2c.ply",
        "--max_steps",
        "7000",
        "registered images 34 of 40",
        "Gaussians: 1200",
    ]
    assert visual_violations(clean) == []


def test_key_probes_are_caught_and_only_the_key_metric_is_exempt():
    probes = ["accuracy", "measured_count", "span_m", "after", "area_m2", "volume_m3", "length_M"]
    assert visual_key_violations(probes) == probes
    assert VISUAL_EXEMPT_KEY == "metric"
    assert visual_key_violations(["metric"]) == []
    # the exemption is the exact key, nothing near it
    near = ["Metric", "metric_state", "is_metric", "metric ", "METRIC"]
    assert visual_key_violations(near) == near
    # each key probe is caught by its own rule: a tail-only check would miss these
    tail_only = [k for k in probes if VISUAL_KEY_TAIL.search(k)]
    assert tail_only == ["span_m", "area_m2", "volume_m3", "length_M"]
    clean_keys = ["frame_count", "max_frame_size", "camera_model", "model_K", "cameras.bin"]
    assert visual_key_violations(clean_keys) == []


def test_the_whitelist_is_the_two_not_metric_constants_and_nothing_else():
    assert {NOT_METRIC_BANNER, VISUAL_RUN_PURPOSE} == VISUAL_WHITELIST
    assert NOT_METRIC_BANNER == "NOT METRIC — arbitrary scale"
    assert VISUAL_RUN_PURPOSE == (
        "visual only; NOT METRIC (SFM_INTERNAL, arbitrary scale); never a dataset; never evaluated"
    )
    assert visual_violations(list(VISUAL_WHITELIST)) == []
    # the exemption is load-bearing: both constants hit a pattern on their own
    for const in VISUAL_WHITELIST:
        assert any(p.search(const) for p in VISUAL_UNIT_PATTERNS), const
        assert visual_violations([const + "."]) == [const + "."]
    # the Phase 8 whitelist exempts nothing here (its sentences name measurement and merging)
    phase8 = [wording.DISPLAY_ONLY, wording.CHUNK_OVERLAP]
    assert visual_violations(phase8) == phase8


def test_the_phase8_guard_is_unchanged_and_passes_the_visual_constants():
    assert violations([NOT_METRIC_BANNER, VISUAL_RUN_PURPOSE]) == []
    assert FORBIDDEN.pattern == (
        r"\bbefore\b|\bafter\b|\bepochs?\b|\bchang(e|es|ed|ing)\b|\bdiffs?\b|Δ|\bexcavat\w*"
        r"|\bmerg(e|ed|es|ing)\b|\bvalidat(e|ed|es|ion)\b"
    )
    assert {wording.DISPLAY_ONLY, wording.CHUNK_OVERLAP, wording.SAME_DATASET_RUNS} == WHITELIST
    assert not (VISUAL_WHITELIST & WHITELIST)


def test_the_visual_constants_live_in_viz_wording_only():
    """§5.2: the whitelist constants are defined in ``viz/wording.py`` and imported elsewhere
    (the record's ``purpose`` is the imported constant, never a copied literal)."""
    from minegs.visual.records import VisualRunRecord

    assert VisualRunRecord.model_fields["purpose"].default is VISUAL_RUN_PURPOSE
    for const in (NOT_METRIC_BANNER, VISUAL_RUN_PURPOSE):
        hits = [p for p in PKG.rglob("*.py") if const in p.read_text(encoding="utf-8")]
        assert hits == [PKG / "viz" / "wording.py"], (const, hits)


def test_record_keys_and_strings_leave_out_only_the_verbatim_values(tmp_path):
    """The guard's view of a record (§5.2): every key and every minegs-written value, and none
    of the values copied from inputs or that are ids, digests, times or versions."""
    run = minimal_visual_tree(tmp_path / "visual")
    d = json.loads((run / VISUAL_FILE).read_text(encoding="utf-8"))
    # input words that would trip the guard if they were minegs' own
    d["source"]["source_name"] = "shaft 3 m.mp4"
    d["sfm"]["options"]["extra"] = {"Mapper.max_error_m": "1.5 m"}
    d["provenance"]["tool_versions"]["colmap"] = "COLMAP 4.0.4 -- measured"
    d["trainer_input"]["cameras_as_read"][0]["model"] = "SIMPLE_PINHOLE metric"
    rec = VisualRunRecord.from_dict(d)
    keys, strings = record_keys(rec), minegs_strings(rec)
    assert record_keys(d) == keys and minegs_strings(d) == strings  # dict or record alike
    assert visual_key_violations(keys) == []
    assert visual_violations(strings) == []
    for k in (
        "metric",
        "frame",
        "unit",
        "purpose",
        "source_name",
        "extra",
        "cameras.bin",
        "provenance",
    ):
        assert k in keys, k
    for k in ("Mapper.max_error_m", "minegs_version", "tool_versions", "parent_ids"):
        assert k not in keys, k
    assert VISUAL_RUN_PURPOSE in strings and "SFM_INTERNAL" in strings and "<python>" in strings
    for v in (d["visual_id"], d["source"]["images_sha256"], d["model"]["sha256"], "shaft 3 m.mp4"):
        assert v not in strings, v
    # a minegs-written value or key with a unit is caught (what V-T7 checks on a real run)
    d["trainer"]["profile"]["sources"].append("7000 m")
    d["display"]["span_m"] = 1.0
    assert visual_violations(minegs_strings(d)) == ["7000 m"]
    assert visual_key_violations(record_keys(d)) == ["span_m"]


#: Units and words written directly against Hangul: Python's Unicode ``\b`` counts Hangul as a
#: word character, so the patterns as compiled miss these (the premise is asserted below).
HANGUL_ADJACENT = ["길이 5m입니다", "5 m입니다", "3cm이다", "metric으로 표시", "accuracy가 높다"]
#: Compatibility spellings of a unit, which NFKC writes the plain way.
COMPATIBILITY = ["5㎡", "３ｍ", "2㎞", "10㎜"]


def test_units_and_words_written_against_hangul_are_caught():
    for probe in HANGUL_ADJACENT:
        assert not any(p.search(probe) for p in VISUAL_UNIT_PATTERNS), probe  # premise
        assert visual_unit_violations([probe]) == [probe], probe
        assert visual_violations([probe]) == [probe], probe
    for key in ("metric값", "span_m값"):
        assert visual_key_violations([key]) == [key], key
    # the Phase 8 words too (visual strings pass that guard as well, §5.2)
    for probe in ("after로", "변경 merge를"):
        assert not FORBIDDEN.search(probe), probe  # premise
        assert visual_unit_violations([probe]) == [], probe
        assert visual_violations([probe]) == [probe], probe
        assert visual_key_violations([probe]) == [probe], probe


def test_compatibility_spellings_of_a_unit_are_caught():
    for probe in COMPATIBILITY:
        assert not any(p.search(probe) for p in VISUAL_UNIT_PATTERNS), probe  # premise
        assert visual_unit_violations([probe]) == [probe], probe
        assert visual_violations([probe]) == [probe], probe


def test_korean_strings_without_a_unit_pass():
    clean = [
        "가우시안 1200개",
        "카메라 3대, 이미지 40장",
        "학습 단계 7000, data_factor 4",
        "임의 축척 (SFM_INTERNAL)",
        "대체 실행",
        "모델 파일은 돌리지 않는다",
        "종료 코드 0",
        "5분 12초",
    ]
    assert visual_violations(clean) == []


# ---------------------------------------------------------------- WP8: V-T7 (V1) on the commands
#
# §5.2 "대상" as far as V1 has it: ``visual.json``, the ``--help`` of the ``visual`` group and its
# two commands, and the commands' console. The verbatim values of a record (VERBATIM_PATHS: ids,
# digests, times, versions, the input's own names) and of a console line (the paths the caller
# gave, the ids) are the input's words and are set aside, never checked against the guard.

KINDS = ("video", "video360", "image_set")
#: Typer's help is rendered by rich at this fixed width: no line of the three helps wraps, so
#: no option name, choice or sentence is split.
HELP_WIDTH = 1024
#: SGR colour codes (typer forces a colour terminal under GITHUB_ACTIONS, FORCE_COLOR or
#: PY_COLORS) and rich's box drawing.
_SGR = re.compile(r"\x1b\[[0-9;]*m")
_BOX = re.compile("[\u2500-\u257f]")
_OPTION = re.compile(r"(?<![\w-])--[a-z][a-z0-9-]*")
#: The one token the Phase 8 words are not checked against (D27): §6 freezes this option name,
#: and Phase 8's ``\bafter\b`` matches it. Every §5.2 pattern still reads it.
PHASE8_EXEMPT_TOKEN = "--stop-after"
#: Keys of a record that are not minegs' words: COLMAP's option names (§5.4), held verbatim.
FOREIGN_KEY_HOLDERS = {("sfm", "options", "extra")}


def _folded(text: object) -> str:
    return " ".join(str(text).split())


def _flat(text: str) -> str:
    """Help or console text as the guard reads it: colour codes and box drawing removed,
    whitespace folded."""
    return _folded(_BOX.sub(" ", _SGR.sub("", text)))


def _phase8_view(text: str) -> str:
    """The text the Phase 8 words are checked against: ``text`` without the whole-token
    occurrences of PHASE8_EXEMPT_TOKEN, and nothing else removed."""
    return " ".join(t for t in text.split() if t != PHASE8_EXEMPT_TOKEN)


def _every_key(node: object, at: tuple[str, ...] = ()) -> Iterator[str]:
    """Every key of a JSON document at every depth (verbatim values included), except the keys
    of FOREIGN_KEY_HOLDERS."""
    if isinstance(node, dict):
        for k, v in node.items():
            if at not in FOREIGN_KEY_HOLDERS:
                yield k
            yield from _every_key(v, (*at, k))
    elif isinstance(node, list):
        for v in node:
            yield from _every_key(v, (*at, "[]"))


@pytest.fixture(autouse=True)
def _no_host_trainer(tmp_path, monkeypatch):
    """Host-independent: no upstream trainer file and no GPU selection of the host is seen."""
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(tmp_path / "no_such_trainer.py"))
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)


def _assert_record_passes(raw: dict) -> None:
    """V-T7 on one ``visual.json``: the guard's view (every key, every minegs-written value)
    passes §5.2 and the Phase 8 words, and so does every key of the file at every depth."""
    keys, strings = record_keys(raw), minegs_strings(raw)
    assert raw["metric"] is False and "metric" in keys
    assert visual_key_violations(keys) == []
    assert visual_violations(strings) == []
    assert violations(strings) == []
    every = list(_every_key(raw))
    assert set(keys) <= set(every)
    assert visual_key_violations(every) == []
    # The view is not empty by accident: each block's minegs-written words are in it.
    for key in ("purpose", "frame", "unit", "source", "sfm", "trainer_input", "trainer"):
        assert key in keys, key
    for key in ("execution", "model", "display", "claims", "provenance", "argv", "runner"):
        assert key in keys, key
    for value in (
        VISUAL_RUN_PURPOSE,
        "SFM_INTERNAL",
        "arbitrary",
        raw["source"]["kind"],
        raw["sfm"]["backend"],
        raw["trainer_input"]["sparse_source"],
        "<python>",
        raw["execution"]["runner"],
        raw["display"]["method"],
        *raw["trainer"]["profile"]["sources"],
    ):
        assert value in strings, value


@pytest.mark.parametrize("kind", KINDS)
def test_vt7_the_record_of_a_visual_run_passes_both_guards(tmp_path, kind):
    """``visual.json`` of a library ``visual run`` of each kind, with the blocks that kind fills:
    the 360 run with COLMAP's rig frames (``sfm.rig_frames``), the crop drift and the THETA
    preset; the others with a downscaled trainer input (factor 4)."""
    sfm = StandInSfm(frames="rig_config") if kind == "video360" else StandInSfm()
    n = 2 if kind == "video360" else 3  # two panoramas are 16 crops of 1200 x 1200
    _wd, run_dir, rec = build_visual_run(tmp_path, kind, n=n, sfm=sfm)
    raw = json.loads((run_dir / VISUAL_FILE).read_text(encoding="utf-8"))
    _assert_record_passes(raw)
    keys, strings = record_keys(raw), minegs_strings(raw)
    if kind == "video360":
        assert rec.sfm.rig_frames is not None and rec.trainer_input.crop_intrinsics_drift
        for key in ("rig_frames", "frame_count", "max_frame_size", "record_K", "model_K"):
            assert key in keys, key
        for key in ("pano_convention", "camera_preset", "preset_status", "projection_evidence"):
            assert key in keys, key
        assert {"theta", "unverified", "absent"} <= set(strings)
    else:
        assert rec.trainer_input.data_factor == 4
        assert raw["trainer_input"]["downscale"]["rule"] in strings
        assert raw["trainer_input"]["downscale"]["folder"] in strings


@pytest.fixture
def help_text(monkeypatch):
    """``help_text(*command)`` -> the ``--help`` output of ``minegs *command`` rendered at
    HELP_WIDTH, colour codes removed (box drawing kept: ``_flat`` removes it)."""
    monkeypatch.setattr(typer.rich_utils, "MAX_WIDTH", HELP_WIDTH)

    def _help(*command: str) -> str:
        res = runner.invoke(app, [*command, "--help"])
        assert res.exit_code == 0, res.output
        return _SGR.sub("", res.output)

    return _help


def _visual_group():
    return typer.main.get_command(app).commands["visual"]


HELPS = {"visual": ("visual",), "train": ("visual", "train"), "run": ("visual", "run")}


def _words_of(command: tuple[str, ...]) -> list[str]:
    """What the help of ``command`` must show: each option name of the command and each choice
    (the values of the Enum a parameter is typed by), or for the group, each command name."""
    group = _visual_group()
    if command == ("visual",):
        return list(group.commands)
    cmd = group.commands[command[-1]]
    words = [o for p in cmd.params if p.param_type_name == "option" for o in p.opts]
    hints = typing.get_type_hints(getattr(cli_visual, command[-1]))
    for hint in hints.values():
        for one in typing.get_args(hint) or (hint,):
            if isinstance(one, type) and issubclass(one, enum.Enum):
                words += [m.value for m in one]
    return words


@pytest.mark.parametrize("name", list(HELPS))
def test_vt7_the_help_passes_section_5_2_over_every_token(help_text, name):
    """§5.2's patterns over the whole help, unmodified: the description, every option name,
    choice, metavar and default. The help is one line per row at HELP_WIDTH (each parameter's
    help is found whole on one line), and it never says "metric" (D43)."""
    raw = help_text(*HELPS[name])
    flat = _flat(raw)
    for word in _words_of(HELPS[name]):
        assert word in flat, word
    if name != "visual":
        lines = raw.splitlines()
        for p in _visual_group().commands[name].params:
            if p.help:
                assert any(p.help in ln for ln in lines), p.help  # not wrapped
    assert "metric" not in flat.lower()
    assert visual_unit_violations([flat]) == []
    assert visual_unit_violations(raw.splitlines()) == []


@pytest.mark.parametrize("name", list(HELPS))
def test_vt7_the_help_passes_the_phase8_words_without_only_stop_after(help_text, name):
    """The Phase 8 words over the same text with the one frozen option name taken out (D27);
    both the Phase 8 guard as it is and the visual guard's Hangul- and underscore-aware reading
    of it."""
    view = _phase8_view(_flat(help_text(*HELPS[name])))
    assert violations([view]) == []
    assert visual_violations([view]) == []


@pytest.mark.parametrize("name", list(HELPS))
def test_vt7_the_phase8_exemption_takes_out_exactly_the_one_option_name(help_text, name):
    """D27 is exact: the view the Phase 8 words read is the help's token list without the
    tokens equal to ``--stop-after``, every other option name kept; ``--stop-after`` is in
    ``visual run``'s help only, once; and it is the only reason that help hits a Phase 8 word."""
    flat = _flat(help_text(*HELPS[name]))
    view = _phase8_view(flat)
    tokens = flat.split()
    assert view.split() == [t for t in tokens if t != PHASE8_EXEMPT_TOKEN]
    assert set(_OPTION.findall(view)) == set(_OPTION.findall(flat)) - {PHASE8_EXEMPT_TOKEN}
    want = 1 if name == "run" else 0
    assert tokens.count(PHASE8_EXEMPT_TOKEN) == flat.count(PHASE8_EXEMPT_TOKEN) == want
    hits = [m.group() for m in FORBIDDEN.finditer(flat)]
    assert hits == ["after"] * want
    assert violations([flat]) == ([flat] if want else [])


def test_the_visual_group_help_names_its_two_commands_and_passes_both_guards(help_text):
    """The group's one-line help (``minegs --help`` and ``minegs visual --help``) ends with the
    group's commands, in the order the group lists them, and says nothing either guard refuses."""
    group = _visual_group()
    lead, sep, listed = group.help.rpartition(": ")
    assert sep and listed.split(", ") == list(group.commands) == ["train", "run"]
    assert lead == "visual-only 3DGS in SfM coordinates (arbitrary scale), for display"
    assert visual_violations([group.help]) == [] and violations([group.help]) == []
    for command in ((), ("visual",)):
        assert group.help in _flat(help_text(*command)), command


def _console_rest(output: str, verbatim: Iterable[str]) -> list[str]:
    """A successful command's console lines without the banner and with the verbatim
    substrings replaced. The banner is exempt only as a whole line: exactly one, the last."""
    lines = [ln for ln in output.splitlines() if ln.strip()]
    assert lines and _folded(lines[-1]) == NOT_METRIC_BANNER, output
    assert [_folded(ln) for ln in lines].count(NOT_METRIC_BANNER) == 1, output
    rest = [ln for ln in lines if _folded(ln) != NOT_METRIC_BANNER]
    for v in sorted({str(v) for v in verbatim}, key=len, reverse=True):
        rest = [ln.replace(v, "<verbatim>") for ln in rest]
    return rest


def _assert_console_passes(rest: list[str]) -> None:
    assert rest
    assert visual_violations(rest) == []
    assert violations(rest) == []


_FIXTURE_TRAINER = "# fixture trainer file: its digest stands for the pinned upstream one\n"


@pytest.fixture
def native(tmp_path, monkeypatch):
    """The native route on a CPU host, in process (the CLI substitutes nothing): a fixture
    trainer file in ``tmp_path`` is the pinned one, CUDA is reported available, gsplat is
    absent, and ``NativeTrainer`` is a recorder that hands the command to a StandInTrainer."""
    script = tmp_path / "trainer_file" / "simple_trainer.py"
    script.parent.mkdir()
    script.write_text(_FIXTURE_TRAINER, encoding="utf-8")
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(script))
    monkeypatch.setattr(train_mod, "UPSTREAM_TRAINER_SHA256", sha256_file(script))
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: True)
    monkeypatch.setattr(train_mod, "gsplat_version", lambda: None)
    monkeypatch.setattr(train_mod, "cuda_gpu_model", lambda: None)
    stand_in = StandInTrainer()

    class Recorder:
        name = "native"

        def __call__(self, argv, env, log_path):
            return stand_in(argv, env, log_path)

    monkeypatch.setattr(train_mod, "NativeTrainer", Recorder)
    return stand_in


@pytest.mark.parametrize(("kind", "source"), [("video", "file"), ("image_set", "folder")])
def test_vt7_what_visual_train_prints_passes_both_guards(tmp_path, native, kind, source):
    """``visual train`` through the native route: its lines, the banner last, and the record
    it wrote pass both guards."""
    fs, sfm = build_inputs(tmp_path / "inputs", kind, source=source)
    out = tmp_path / "out"
    res = runner.invoke(app, ["visual", "train", str(fs), str(sfm), str(out), "--profile", "full"])
    assert res.exit_code == 0, res.output
    ((rec, run_dir),) = find_visual_runs(out)
    assert rec.execution.runner == "native" and len(native.calls) == 1
    rest = _console_rest(res.output, [tmp_path, tmp_path.resolve(), rec.visual_id])
    assert len(rest) == 3 and "<verbatim>" in rest[0]
    _assert_console_passes(rest)
    _assert_record_passes(json.loads((run_dir / VISUAL_FILE).read_text(encoding="utf-8")))


def test_vt7_what_visual_run_prints_passes_both_guards(tmp_path, native):
    """``visual run`` on a photo folder: up to the frame set (needs no tool), then, with the SfM
    stage completed by the library and the SfM stand-in, to the train stage through the native
    route, then again (every stage skipped). Each time the lines and the banner last."""
    src = tmp_path / "photos"
    textured_frames(src, 3, (64, 48))
    wd = tmp_path / "workdir"
    argv = ["visual", "run", str(src), str(wd), "--kind", "image_set"]
    first = runner.invoke(app, [*argv, "--stop-after", "frameset"])
    assert first.exit_code == 0, first.output
    visual_run(src, wd, kind="image_set", stop_after="sfm", sfm_executor=StandInSfm())
    second = runner.invoke(app, [*argv, "--profile", "preview"])
    assert second.exit_code == 0, second.output
    third = runner.invoke(app, [*argv, "--profile", "preview"])
    assert third.exit_code == 0, third.output
    ((rec, run_dir),) = find_visual_runs(wd / "visual")
    ids = [load_frameset(wd / "frameset")[0].frameset_id, load_sfm(wd / "sfm")[0].sfm_id]
    verbatim = [tmp_path, tmp_path.resolve(), rec.visual_id, *ids]
    shown = [_console_rest(r.output, verbatim) for r in (first, second, third)]
    assert [len(s) for s in shown] == [1, 5, 5]
    assert shown[0][0].startswith("frameset: written <verbatim>")
    assert [ln.split(":")[0] for ln in shown[1][:3]] == ["frameset", "sfm", "train"]
    assert shown[1][2].startswith("train: written <verbatim>")
    assert shown[2][2].startswith("train: skipped, <verbatim>")
    for rest in shown:
        _assert_console_passes(rest)
    assert len(native.calls) == 1
    _assert_record_passes(json.loads((run_dir / VISUAL_FILE).read_text(encoding="utf-8")))


def test_vt7_what_a_theta_run_prints_passes_both_guards(tmp_path):
    """``visual run --kind video360 --camera theta`` on a panorama folder, up to the frame set:
    the preset line (unverified, and what projection evidence was not found) passes too."""
    src = tmp_path / "panoramas"
    textured_frames(src, 1, (256, 128), equirect=True)
    wd = tmp_path / "workdir"
    argv = ["visual", "run", str(src), str(wd), "--kind", "video360", "--camera", "theta"]
    res = runner.invoke(app, [*argv, "--stop-after", "frameset"])
    assert res.exit_code == 0, res.output
    fs_id = load_frameset(wd / "frameset")[0].frameset_id
    rest = _console_rest(res.output, [tmp_path, tmp_path.resolve(), fs_id])
    assert len(rest) == 2 and rest[0].startswith("camera preset theta (unverified preset)")
    _assert_console_passes(rest)


def _message_literals(path: Path) -> list[str]:
    """Every string literal of a module but its docstrings (``--help`` shows the commands'
    docstrings; the help tests read those) and pydantic's ``mode=`` argument of
    ``model_validator``/``field_validator`` (an argument, not a word minegs says)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    skip: set[int] = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (
            isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
        ):
            skip.add(id(body[0].value))
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in ("model_validator", "field_validator")
        ):
            skip.update(id(k.value) for k in node.keywords if k.arg == "mode")
    return [
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip
    ]


#: Every module under ``minegs/visual/``, subpackages included (``profiles/__init__.py`` holds the
#: ``--data-factor`` and profile refusals ``visual run`` and ``visual train`` print), and the CLI.
VISUAL_CODE = [*sorted((PKG / "visual").rglob("*.py")), PKG / "cli" / "visual.py"]


def test_vt7_the_literal_scan_reads_every_module_of_the_visual_package():
    """The scan below is recursive: it reads every ``.py`` file that a walk of ``minegs/visual/``
    finds, so a refusal in a subpackage is checked like one in ``run.py`` (batch 4 review: the
    first scan was ``glob`` and never read ``profiles/__init__.py``)."""
    walked = {
        (Path(root) / name).relative_to(PKG).as_posix()
        for root, _dirs, files in os.walk(PKG / "visual")
        for name in files
        if name.endswith(".py")
    }
    assert "visual/profiles/__init__.py" in walked
    assert {p.relative_to(PKG).as_posix() for p in VISUAL_CODE} == walked | {"cli/visual.py"}


@pytest.mark.parametrize("path", VISUAL_CODE, ids=lambda p: p.relative_to(PKG).as_posix())
def test_vt7_every_message_of_the_visual_code_passes_both_guards(path):
    """Beyond a successful run: every message that minegs' visual code itself writes, refusals
    included, is built from these literals. (A refusal raised by the Phase 3 or training code
    that the visual commands call is that code's own text and is not read here.) §5.2 over all
    of them; the Phase 8 words over all but the option name ``--stop-after`` (D27), which only
    ``minegs/cli/visual.py`` holds, once."""
    strings = _message_literals(path)
    assert visual_unit_violations(strings) == []
    exempt = [s for s in strings if s == PHASE8_EXEMPT_TOKEN]
    assert len(exempt) == (1 if path == PKG / "cli" / "visual.py" else 0)
    assert visual_violations([s for s in strings if s != PHASE8_EXEMPT_TOKEN]) == []


#: The directive's words a ranking makes (§1 "성숙도를 부풀리지 않는다"; PO: anywhere), and the
#: claim §12.6 does not allow before V-T5 (V2) and V-T11 (V3) exist: that the metric consumers
#: refuse a visual result without exception. V1 has tested the entry points §2.3 lists (§12.3).
#: Both are written in pieces, so that a literal search of the diff for them finds none.
_RANKING_WORDS = (
    r"\b" + "be" + r"st\b",
    r"\b" + "win" + r"ner\b",
    r"\bmost " + "accu" + r"rate\b",
    r"\b" + "super" + r"ior\b",
    "최" + "고",
    "우" + "수",
    "가장 " + "정확",
)
RANKING = re.compile("|".join(_RANKING_WORDS), re.I)
EVERY_CONSUMER = re.compile(
    r"\brefused by (?:every|all)\b|\b(?:every|all) metric " + r"consumers?\b", re.I
)


@pytest.mark.parametrize("path", VISUAL_CODE, ids=lambda p: p.relative_to(PKG).as_posix())
def test_the_visual_code_ranks_nothing_and_claims_no_refusal_by_every_consumer(path):
    """The whole text of each module (docstrings and comments too, which a reader of the code
    takes as its claims): no ranking word, and no claim of a refusal without exception (final
    review: the docstring of ``visual/tools.py`` opened with a ranking word, and the one of
    ``visual/__init__.py`` claimed such a refusal by each evaluation, dataset and e2e entry
    point)."""
    text = path.read_text(encoding="utf-8")
    assert RANKING.findall(text) == []
    assert EVERY_CONSUMER.findall(text) == []


def test_the_ranking_and_claim_patterns_bite():
    """The two patterns of the scan above catch what they are for, and pass the wording that
    replaced it."""
    ranked = ["Be" + "st-effort probes", "the win" + "ner", "most accu" + "rate", "Super" + "ior"]
    for probe in [*ranked, "최" + "고 품질", "우" + "수한 결과", "가장 " + "정확한 모델"]:
        assert RANKING.search(probe), probe
    for probe in (
        "are refused by " + "every evaluation, dataset and e2e entry point",
        "refused by " + "all consumers",
        "every metric " + "consumer refuses it",
    ):
        assert EVERY_CONSUMER.search(probe), probe
    for clean in (
        "Probes that never raise",
        "are refused by the evaluation, dataset and e2e entry points that §2.3 lists (§5.1)",
        "AD-10: every consumer refuses a .partial",
    ):
        assert not RANKING.search(clean) and not EVERY_CONSUMER.search(clean), clean
