"""What the viewer and export may say about what they show (docs/PHASE8_CONTRACT.md §5.3.4, AD-8).

Phase 8 displays and exports; it does not measure, compare epochs, merge models or validate
anything. Every string minegs puts into a scene description, legend, banner or viz ``--help`` is
checked against the patterns below. The only exceptions are the fixed negation constants in
this module (``WHITELIST``) — sentences whose job is to say that a thing is *not* shown.
Values copied verbatim from inputs (ids, paths, a golden-gate report's own problem strings) are
kept apart in ``SceneDescription.verbatim`` and are not checked: they are the input's words.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

FORBIDDEN = re.compile(
    r"\bbefore\b|\bafter\b|\bepochs?\b|\bchang(e|es|ed|ing)\b|\bdiffs?\b|Δ|\bexcavat\w*"
    r"|\bmerg(e|ed|es|ing)\b|\bvalidat(e|ed|es|ion)\b",
    re.IGNORECASE,
)

DISPLAY_ONLY = (
    "Display only: nothing shown here is a measurement or an accuracy claim, and no change "
    "between captures is shown (the viewer does not show change)."
)
CHUNK_OVERLAP = (
    "{k} chunk models are shown as separate layers; their support regions overlap, so an "
    "overlapping stretch shows two reconstructions. Nothing is merged, deduplicated or cropped "
    "(Phase 5 AD-6)."
)
SAME_DATASET_RUNS = "Separate runs of one dataset, side by side. No comparison verdict."
EXPORT_PURPOSE = "distribution only; minegs evaluation never reads exports"

#: The only minegs-authored strings allowed to contain a forbidden word (each one negates it).
WHITELIST = frozenset({DISPLAY_ONLY, CHUNK_OVERLAP, SAME_DATASET_RUNS})


def is_whitelisted(text: str) -> bool:
    if text in WHITELIST:
        return True
    # CHUNK_OVERLAP is formatted with a count; compare its fixed parts.
    head, tail = CHUNK_OVERLAP.split("{k}")
    return text.endswith(tail) and text[: len(text) - len(tail)].strip().isdigit() and head == ""


def violations(strings: Iterable[str]) -> list[str]:
    """Strings (outside the whitelist) that contain a forbidden word."""
    return [s for s in strings if not is_whitelisted(s) and FORBIDDEN.search(s)]


# ---------------------------------------------------------------- Phase 9 visual path (§5.2)
#
# docs/PHASE9_CONTRACT.md §5.2: every string the visual path writes or shows (record keys,
# minegs-authored record values, the visual commands' --help and console lines) is checked
# against the patterns below *and* against the Phase 8 FORBIDDEN words above. The visual path
# has no length, area or volume and no unit, and it never calls itself a measurement. Its only
# exceptions are the two fixed constants in VISUAL_WHITELIST (they say NOT METRIC) and the
# record key ``metric`` itself (VISUAL_EXEMPT_KEY), whose value is always false. These additions
# leave the Phase 8 FORBIDDEN, WHITELIST, is_whitelisted and violations above unchanged; the
# visual constants are not in WHITELIST.

#: Shown as its own console line by every successful ``visual train`` / ``visual run``.
NOT_METRIC_BANNER = "NOT METRIC — arbitrary scale"
#: ``VisualRunRecord.purpose`` (docs/PHASE9_CONTRACT.md §4.2, verbatim).
VISUAL_RUN_PURPOSE = (
    "visual only; NOT METRIC (SFM_INTERNAL, arbitrary scale); never a dataset; never evaluated"
)

#: §5.2 patterns, one entry per listed pattern, all case-insensitive: a length, area or volume
#: unit after a number; the metre spelled out; a unit token standing alone; the measurement
#: vocabulary (English and Korean). Key tails are VISUAL_KEY_TAIL (keys only).
VISUAL_UNIT_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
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
)
#: A record key ending like a unit-suffixed name (``span_m``, ``area_m2``, ``volume_m3``).
VISUAL_KEY_TAIL = re.compile(r"_m$|_m2$|_m3$", re.IGNORECASE)
#: The only minegs-authored visual strings allowed to contain a pattern (each says NOT METRIC).
VISUAL_WHITELIST = frozenset({NOT_METRIC_BANNER, VISUAL_RUN_PURPOSE})
#: The one record key exempt from the key check: ``metric`` (its value is always false).
VISUAL_EXEMPT_KEY = "metric"

# Python's ``\b`` and ``\w`` are Unicode-aware and count Hangul syllables as word characters,
# so a unit or a word written directly against Korean text (``5m입니다``, ``metric으로``,
# ``after로``) has no word boundary and slips past the patterns. Each pattern is also tried with
# ``re.ASCII``, where Hangul is not a word character; on ASCII text the two agree, so the
# ASCII variant only adds hits.
_VISUAL_UNIT_PATTERNS_ASCII = tuple(
    re.compile(p.pattern, re.IGNORECASE | re.ASCII) for p in VISUAL_UNIT_PATTERNS
)
_FORBIDDEN_ASCII = re.compile(FORBIDDEN.pattern, re.IGNORECASE | re.ASCII)


def _visual_forms(text: str) -> tuple[str, ...]:
    """The text as written, with ``_`` read as a space, and both in NFKC form.

    A regex word boundary does not separate words joined by an underscore, so ``span_m`` or
    ``measured_count`` would slip past every pattern above; the second form reads them as
    ``span m`` and ``measured count``. NFKC writes a compatibility spelling of a unit the plain
    way (``5㎡`` as ``5m2``, a fullwidth ``３ｍ`` as ``3m``), which the patterns read.
    """
    spaced = text.replace("_", " ")
    forms = (
        text,
        spaced,
        unicodedata.normalize("NFKC", text),
        unicodedata.normalize("NFKC", spaced),
    )
    return tuple(dict.fromkeys(forms))


def _hit(patterns: tuple[re.Pattern[str], ...], text: str) -> bool:
    return any(p.search(form) for form in _visual_forms(text) for p in patterns)


def _visual_unit_hit(text: str) -> bool:
    return _hit((*VISUAL_UNIT_PATTERNS, *_VISUAL_UNIT_PATTERNS_ASCII), text)


def _phase8_hit(text: str) -> bool:
    return _hit((FORBIDDEN, _FORBIDDEN_ASCII), text)


def visual_unit_violations(strings: Iterable[str]) -> list[str]:
    """Visual strings (outside VISUAL_WHITELIST) hit by a §5.2 pattern."""
    return [s for s in strings if s not in VISUAL_WHITELIST and _visual_unit_hit(s)]


def visual_violations(strings: Iterable[str]) -> list[str]:
    """Visual strings (outside VISUAL_WHITELIST) hit by a §5.2 pattern or a Phase 8 word."""
    return [
        s for s in strings if s not in VISUAL_WHITELIST and (_visual_unit_hit(s) or _phase8_hit(s))
    ]


def visual_key_violations(keys: Iterable[str]) -> list[str]:
    """Record keys hit by a §5.2 pattern, a unit tail or a Phase 8 word (only ``metric`` passes)."""
    return [
        k
        for k in keys
        if k != VISUAL_EXEMPT_KEY
        and (_visual_unit_hit(k) or VISUAL_KEY_TAIL.search(k) or _phase8_hit(k))
    ]


# ---------------------------------------------------------------- Phase 10 (P10-22, AD-25)
#
# docs/PHASE10_CONTRACT.md AD-25: the tool orders nothing. Every string minegs writes for a
# Phase 10 command (json, csv, md, console) and every user id it reads (sensor_id, site_id) is
# checked against this one pattern; a hit in minegs' own text is a bug (AssertionError, §8.1).
# Verbatim input text (site.yaml free sentences, copied protocol strings) is outside it. The
# pattern is the contract's three lines joined, unchanged; it is not FORBIDDEN (Phase 8's
# viewer words, above) and adds none of the Phase 9 normalisations.
RANKING = re.compile(
    r"(?<![a-z])best(?![a-z])|(?<![a-z])winn(?:er|ers|ing)(?![a-z])|(?<![a-z])most[\s\-_]*accurate(?![a-z])"
    r"|(?<![a-z])superior(?:ity)?(?![a-z])|(?<![a-z])outperform[a-z]*|(?<![a-z])rank(?:ed|ing|s)?(?![a-z])"
    r"|(?<![a-z])top[\s\-_]+performing(?![a-z])|최고|우수|가장\s*정확|승자|(?<![0-9A-Za-z_.])1\s*위(?![\w])|일위(?![\w])",
    re.IGNORECASE,
)


def ranking_violations(strings: Iterable[str]) -> list[str]:
    """The strings the AD-25 pattern hits (docs/PHASE10_CONTRACT.md P10-22)."""
    return [s for s in strings if RANKING.search(s)]


__all__ = [
    "CHUNK_OVERLAP",
    "DISPLAY_ONLY",
    "EXPORT_PURPOSE",
    "FORBIDDEN",
    "NOT_METRIC_BANNER",
    "RANKING",
    "SAME_DATASET_RUNS",
    "VISUAL_EXEMPT_KEY",
    "VISUAL_KEY_TAIL",
    "VISUAL_RUN_PURPOSE",
    "VISUAL_UNIT_PATTERNS",
    "VISUAL_WHITELIST",
    "WHITELIST",
    "is_whitelisted",
    "ranking_violations",
    "violations",
    "visual_key_violations",
    "visual_unit_violations",
    "visual_violations",
]
