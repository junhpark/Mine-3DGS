"""Phase 9 V1 (WP1a): the visual wording guard (docs/PHASE9_CONTRACT.md §5.2), probe part of V-T7.

The guard itself: every §5.2 pattern bites on a probe that only it catches, the contract's four
probes are caught, keys are checked by pattern, unit tail and the Phase 8 words with only the
key ``metric`` exempt, the two whitelist constants pass and are the only exemptions, and the
Phase 8 guard is unchanged. The record, ``--help`` and console parts of V-T7 come with the
commands.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from minegs.visual.records import VISUAL_FILE, VisualRunRecord, minegs_strings, record_keys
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

from visual_fakes import minimal_visual_tree

PKG = Path(__file__).resolve().parents[1] / "minegs"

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
