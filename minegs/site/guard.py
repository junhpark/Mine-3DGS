"""The ordering-word guard of every Phase 10 output (docs/PHASE10_CONTRACT.md AD-25, §6.0, §8.1).

minegs' own text (record keys and values, CSV headers and ids, md, console templates) must not
hit ``minegs.viz.wording.RANKING``. A hit is a bug in minegs, so it raises ``AssertionError``
(exit 1 with a traceback) instead of a ``ContractError``: no user input can cause it. Values
copied verbatim from inputs (paths as given, site.yaml free sentences, image names derived from
the user's files, ``pano_convention``) are the input's words and are skipped by naming their
keys.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from minegs.viz.wording import ranking_violations


def require_clean(strings: Iterable[str], where: str) -> None:
    """Raise ``AssertionError`` naming every string of *strings* the AD-25 pattern hits."""
    hits = ranking_violations(strings)
    if hits:
        raise AssertionError(
            f"{where}: minegs-authored text hits the AD-25 pattern: {hits!r} (a bug: "
            "docs/PHASE10_CONTRACT.md §8.1)"
        )


def minegs_strings(data: Any, verbatim_keys: Iterable[str] = ()) -> list[str]:
    """Every string of JSON-like *data* (mapping keys included) outside the *verbatim_keys*.

    A key named in *verbatim_keys* is skipped with its whole value, at any depth.
    """
    skip = frozenset(verbatim_keys)
    out: list[str] = []

    def walk(v: Any) -> None:
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, Mapping):
            for k, x in v.items():
                if k in skip:
                    continue
                if isinstance(k, str):
                    out.append(k)
                walk(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x)

    walk(data)
    return out


__all__ = ["minegs_strings", "require_clean"]
