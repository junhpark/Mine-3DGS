"""``.ply`` for distribution: canonical header, vertex payload copied byte for byte (§5.4.2).

The header is ``ply`` / ``format binary_little_endian 1.0`` / ``element vertex N`` / the source's
property lines in source order / ``end_header`` with LF endings and **no comment line**: the
minegs frame comment sits between the format and element lines, and the SPZ reference PLY
loader expects the header lines in order (whether it tolerates a comment is not verified). The
frame is declared in ``export.json`` instead; minegs's own ``read_ply`` reads this file as
``UNKNOWN``, so a distribution file cannot re-enter evaluation as ``LOCAL_METRIC``.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from minegs.core.errors import ContractError


def canonical_header(n: int, property_names: list[str]) -> bytes:
    lines = ["ply", "format binary_little_endian 1.0", f"element vertex {n}"]
    lines += [f"property float {name}" for name in property_names]
    lines.append("end_header")
    return ("\n".join(lines) + "\n").encode("ascii")


def encode(gs) -> bytes:
    data = gs.path.read_bytes()
    payload = data[gs.header_bytes :]
    if hashlib.sha256(payload).hexdigest() != gs.payload_sha256:
        raise ContractError(f"{gs.path} changed while it was being exported")
    return canonical_header(len(gs), gs.property_names) + payload


def payload_sha256(path: str | Path) -> tuple[str, int, list[str]]:
    """(payload sha256, vertex count, property names) of a canonical file; refuses anything else."""
    data = Path(path).read_bytes()
    end = data.find(b"end_header\n")
    if end < 0:
        raise ContractError(f"{path}: no end_header")
    head = data[: end + len(b"end_header\n")]
    lines = head.decode("ascii", "replace").split("\n")[:-1]
    ok = (
        len(lines) >= 4
        and lines[:2] == ["ply", "format binary_little_endian 1.0"]
        and len(lines[2].split()) == 3
        and lines[2].startswith("element vertex ")
        and lines[2].split()[2].isdigit()
        and all(len(ln.split()) == 3 for ln in lines[3:-1])
    )
    if not ok:
        raise ContractError(f"{path}: not a canonical binary PLY header")
    n = int(lines[2].split()[2])
    names = [ln.split()[2] for ln in lines[3:-1]]
    if head != canonical_header(n, names):
        raise ContractError(f"{path}: header is not the canonical one this exporter writes")
    payload = data[len(head) :]
    if len(payload) != 4 * len(names) * n:
        raise ContractError(f"{path}: payload is {len(payload)} bytes, not {4 * len(names) * n}")
    return hashlib.sha256(payload).hexdigest(), n, names


__all__ = ["canonical_header", "encode", "payload_sha256"]
