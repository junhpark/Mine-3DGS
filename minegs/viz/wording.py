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


__all__ = [
    "CHUNK_OVERLAP",
    "DISPLAY_ONLY",
    "EXPORT_PURPOSE",
    "FORBIDDEN",
    "SAME_DATASET_RUNS",
    "WHITELIST",
    "is_whitelisted",
    "violations",
]
