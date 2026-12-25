"""Phase 10 identifiers and canonical hashes (docs/PHASE10_CONTRACT.md AD-13, AD-14, §6.1, §6.9).

* Tag ids are ``T<n>`` with ``n`` the OpenCV dictionary id (tag36h11: 0–586); point ids are
  ``T<n>.c0`` … ``T<n>.c3`` and ``T<n>.ctr``. Zero padding, case variants and spaces are refused.
* :func:`canonical_bytes` is AD-13's canonical JSON (``ensure_ascii=True``). It is not
  ``minegs.core.config.canonical_json``, which keeps non-ASCII characters (``ensure_ascii=False``):
  the two agree on ASCII input only, and Phase 10 hashes must not depend on that.
* :func:`split_sha256` (§6.1), :func:`tag_spec_sha256` (§6.9) and :func:`output_id` (AD-14) are
  built on it.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any

from minegs.core.errors import ContractError

if TYPE_CHECKING:  # pragma: no cover
    from minegs.site.records import Phase10Provenance

CONTRACT_DOCUMENT = "docs/PHASE10_CONTRACT.md"
#: The threshold set every Phase 10 record and output id names (§5; no TH value changed since M0).
THRESHOLDS_ID = "phase10-m0"

#: The one tag family Phase 10 detects and prints (TH6, P10-31) and its dictionary size.
TAG_FAMILY = "tag36h11"
DICTIONARY_SIZE = 587

TAG_ID_PATTERN = r"^T(0|[1-9][0-9]*)$"
POINT_ID_PATTERN = r"^T(0|[1-9][0-9]*)\.(c[0-3]|ctr)$"
CORNER_ID_PATTERN = r"^T(0|[1-9][0-9]*)\.c[0-3]$"
TAG_ID = re.compile(TAG_ID_PATTERN)
POINT_ID = re.compile(POINT_ID_PATTERN)
CORNER_ID = re.compile(CORNER_ID_PATTERN)
#: Corner names in cv2.aruco pattern order (c0 = the pattern's top-left, then clockwise; §6.2).
CORNERS: tuple[str, ...] = ("c0", "c1", "c2", "c3")
CTR = "ctr"
#: The three lists of a split, in the order ``site.yaml`` and the records write them.
SPLIT_KEYS: tuple[str, ...] = ("control", "check", "photo")

_HEX64 = re.compile(r"[0-9a-f]{64}")


def canonical_bytes(obj: Any) -> bytes:
    """AD-13: ``json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)``.

    A non-finite float is refused (``allow_nan=False``) instead of being written as ``NaN``:
    it changes nothing for finite input and keeps an undefined value out of every hash.
    """
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    ).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tag_number(tag_id: object, what: str = "tag id") -> int:
    """The dictionary id ``n`` of ``T<n>``, refused unless canonical and below the dictionary size."""
    if not isinstance(tag_id, str):
        raise ContractError(f'{what} {tag_id!r} is not a string; write it quoted, e.g. "T7"')
    m = TAG_ID.fullmatch(tag_id)
    if m is None:
        raise ContractError(
            f"{what} {tag_id!r} is not a tag id T<n> (n without zero padding, upper-case T, no "
            f"spaces; {CONTRACT_DOCUMENT} AD-13)"
        )
    n = int(m.group(1))
    if n >= DICTIONARY_SIZE:
        raise ContractError(
            f"{what} {tag_id!r} is outside the {TAG_FAMILY} dictionary (ids T0–T{DICTIONARY_SIZE - 1})"
        )
    return n


def point_parts(point_id: object, what: str = "point id") -> tuple[int, str]:
    """``(n, "c0".."c3" | "ctr")`` of a point id, refused unless canonical and in the dictionary."""
    if not isinstance(point_id, str) or POINT_ID.fullmatch(point_id) is None:
        raise ContractError(
            f"{what} {point_id!r} is not a point id T<n>.c0..c3 or T<n>.ctr ({CONTRACT_DOCUMENT} "
            "AD-13)"
        )
    tag, suffix = point_id.split(".")
    return tag_number(tag, what), suffix


def point_sort_key(point_id: str) -> tuple[int, int]:
    """Tag-number order, then c0, c1, c2, c3, ctr (§6.5)."""
    n, suffix = point_parts(point_id)
    return n, (CORNERS.index(suffix) if suffix in CORNERS else len(CORNERS))


def sorted_tag_ids(ids: Iterable[str], what: str = "tag id") -> list[str]:
    """*ids* in ascending ``n``, refused when one is not canonical or appears twice."""
    seen: dict[int, str] = {}
    for t in ids:
        n = tag_number(t, what)
        if n in seen:
            raise ContractError(f"{what} {t!r} appears twice")
        seen[n] = t
    return [seen[n] for n in sorted(seen)]


def split_sha256(split: Mapping[str, Sequence[str]]) -> str:
    """§6.1: ``sha256(canonical_json({"control", "check", "photo"}))``, each list ascending in n."""
    if set(split) != set(SPLIT_KEYS):
        raise ContractError(f"a split has exactly the lists {', '.join(SPLIT_KEYS)}")
    canon = {k: sorted_tag_ids(split[k], f"split.{k} id") for k in SPLIT_KEYS}
    return sha256_hex(canonical_bytes(canon))


def tag_spec(family: str, side_m: Mapping[str, float], ids: Sequence[str]) -> dict[str, Any]:
    """The DatumRecord ``tag_spec``: family, the side length of every id, the ids ascending in n.

    *side_m* holds the resolved side (``tags.side_m`` or its ``side_m_by_id`` override) of every
    id in *ids*, and nothing else.
    """
    ordered = sorted_tag_ids(ids, "tags.ids id")
    if set(side_m) != set(ordered):
        raise ContractError("tag_spec.side_m names exactly the ids of tag_spec.ids")
    return {"family": family, "side_m": {t: float(side_m[t]) for t in ordered}, "ids": ordered}


def tag_spec_sha256(family: str, side_m: Mapping[str, float], ids: Sequence[str]) -> str:
    """§6.9 ``tag_spec_sha256`` = sha256 of the canonical JSON of :func:`tag_spec`."""
    return sha256_hex(canonical_bytes(tag_spec(family, side_m, ids)))


def output_id(
    kind: str,
    input_sha256s: Iterable[str],
    parameters: Mapping[str, Any],
    *,
    provenance: Phase10Provenance | None = None,
) -> str:
    """AD-14: the first 16 hex of sha256 of the canonical JSON of the output's identity.

    The identity is ``{kind, sorted input sha256s, parameters, thresholds_id, minegs version,
    git commit}``; minegs version and commit come from *provenance* (the record's own block, so
    the id and the record name the same code), or from the running checkout when it is omitted.
    """
    if provenance is None:
        from minegs.site.records import current_provenance

        provenance = current_provenance()
    shas = sorted(input_sha256s)
    for s in shas:
        if not isinstance(s, str) or _HEX64.fullmatch(s) is None:
            raise ValueError(f"an input sha256 is 64 lower-case hex digits, got {s!r}")
    identity = {
        "kind": kind,
        "input_sha256": shas,
        "parameters": dict(parameters),
        "thresholds_id": THRESHOLDS_ID,
        "minegs_version": provenance.minegs_version,
        "git_commit": provenance.git_commit,
    }
    return sha256_hex(canonical_bytes(identity))[:16]


__all__ = [
    "CONTRACT_DOCUMENT",
    "CORNERS",
    "CORNER_ID",
    "CORNER_ID_PATTERN",
    "CTR",
    "DICTIONARY_SIZE",
    "POINT_ID",
    "POINT_ID_PATTERN",
    "SPLIT_KEYS",
    "TAG_FAMILY",
    "TAG_ID",
    "TAG_ID_PATTERN",
    "THRESHOLDS_ID",
    "canonical_bytes",
    "output_id",
    "point_parts",
    "point_sort_key",
    "sha256_hex",
    "sorted_tag_ids",
    "split_sha256",
    "tag_number",
    "tag_spec",
    "tag_spec_sha256",
]
