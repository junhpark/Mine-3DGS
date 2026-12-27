"""The ``--ids`` and ``--family`` arguments of the tag commands (docs/PHASE10_CONTRACT.md §7.1, TH6,
P10-31, P10-T2, P10-T12).

* :func:`parse_id_list` reads ``0-13``, ``0-13,20,186`` and the like: comma-separated dictionary
  ids or inclusive ranges ``a-b`` (``a <= b``), digits only and without zero padding. Anything else,
  an id outside the tag36h11 dictionary (0–586) and an id named twice are refused (exit 2), before
  OpenCV is asked for anything (``generateImageMarker(dict, 587, ...)`` raises ``cv2.error``).
* :func:`require_family` accepts ``tag36h11`` only. AprilTag 3 families (``tagStandard*``,
  ``tagCircle*``, ``tagCustom*``) have no ``cv2.aruco`` dictionary; the message names the family
  and P10-31 (the tags of the 2nd and 3rd captures were tagStandard41h12, which minegs does not
  read; the prints are tag36h11 from the 4th capture on).
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from minegs.core.errors import ContractError
from minegs.site.ids import DICTIONARY_SIZE, TAG_FAMILY

_NUMBER = r"(?:0|[1-9][0-9]*)"
_ITEM = re.compile(rf"({_NUMBER})(?:-({_NUMBER}))?")
#: Families of AprilTag 3 (AprilRobotics); cv2.aruco 4.11 has none of their dictionaries.
APRILTAG3_PREFIXES: tuple[str, ...] = ("tagStandard", "tagCircle", "tagCustom")


def require_family(family: object, what: str = "--family") -> str:
    """``tag36h11``, or a ``ContractError`` naming the family (TH6, P10-31, P10-T2)."""
    if family == TAG_FAMILY:
        return TAG_FAMILY
    shown = repr(family)
    if isinstance(family, str) and family.startswith(APRILTAG3_PREFIXES):
        raise ContractError(
            f"{what} {shown}: cv2.aruco 에 사전이 없음 (OpenCV has no dictionary of the AprilTag 3 "
            f"family {shown}). minegs detects and prints {TAG_FAMILY} only (TH6); the tags of the "
            "2nd and 3rd captures were tagStandard41h12, which minegs does not read, and the "
            f"prints are {TAG_FAMILY} from the 4th capture on (docs/PHASE10_CONTRACT.md P10-31)"
        )
    raise ContractError(
        f"{what} {shown}: minegs detects and prints {TAG_FAMILY} only (TH6, "
        "docs/PHASE10_CONTRACT.md P10-31); other cv2.aruco families are recorded as other_family "
        "when they appear in an image, never accepted"
    )


def require_ids(ids: Iterable[object], what: str = "--ids") -> list[int]:
    """*ids* as dictionary ids in the order given, refused when one is not an int in the
    tag36h11 dictionary or is named twice."""
    out: list[int] = []
    seen: set[int] = set()
    outside: list[int] = []
    twice: list[int] = []
    for n in ids:
        if isinstance(n, bool) or not isinstance(n, int):
            raise ContractError(f"{what}: {n!r} is not a dictionary id (an integer 0–586)")
        if not 0 <= n < DICTIONARY_SIZE:
            outside.append(n)
        elif n in seen:
            twice.append(n)
        seen.add(n)
        out.append(n)
    if outside:
        raise ContractError(
            f"{what}: {_runs(outside)} outside the {TAG_FAMILY} dictionary (ids 0–"
            f"{DICTIONARY_SIZE - 1}); no such tag exists"
        )
    if twice:
        raise ContractError(f"{what}: {_runs(twice)} named twice; name each tag once")
    if not out:
        raise ContractError(f"{what}: no tag id given")
    return out


def parse_id_list(text: object, what: str = "--ids") -> list[int]:
    """``"0-13,20"`` → ``[0, 1, ..., 13, 20]``; strict (see the module docstring)."""
    if not isinstance(text, str) or text == "":
        raise ContractError(f"{what}: give dictionary ids such as 0-13 or 0-13,20")
    ids: list[int] = []
    for item in text.split(","):
        m = _ITEM.fullmatch(item)
        if m is None:
            raise ContractError(
                f"{what} {text!r}: {item!r} is not an id or a range a-b (digits only, no zero "
                "padding, no spaces; e.g. 0-13,20)"
            )
        lo = int(m.group(1))
        hi = lo if m.group(2) is None else int(m.group(2))
        if hi < lo:
            raise ContractError(f"{what} {text!r}: the range {item!r} runs backwards")
        if hi - lo >= 10 * DICTIONARY_SIZE:
            raise ContractError(
                f"{what} {text!r}: the range {item!r} is far outside the dictionary"
            )
        ids.extend(range(lo, hi + 1))
    return require_ids(ids, what)


def _runs(values: Iterable[int]) -> str:
    """``[587, 588, 589, 600]`` → ``"ids 587–589, 600"`` (sorted, distinct)."""
    vs = sorted(set(values))
    groups: list[list[int]] = []
    for v in vs:
        if groups and v == groups[-1][-1] + 1:
            groups[-1].append(v)
        else:
            groups.append([v])
    parts = [str(g[0]) if len(g) == 1 else f"{g[0]}–{g[-1]}" for g in groups]
    return ("id " if len(vs) == 1 else "ids ") + ", ".join(parts)


__all__ = ["APRILTAG3_PREFIXES", "parse_id_list", "require_family", "require_ids"]
