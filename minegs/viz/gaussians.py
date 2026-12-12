"""The run's 3DGS model, read once and strictly, for the viewer and every export format.

``load_gaussians`` replaces the permissive ``read_ply`` + ``gaussian_attributes`` pair for Phase 8
(docs/PHASE8_CONTRACT.md §5.4.1). It accepts exactly the layout a run writes after
``normalize_outputs``: binary little-endian, one ``vertex`` element of ``float`` properties
named as 3DGS names them, at most the one minegs ``frame=`` comment. Anything else is refused
with the first offending property or Gaussian named — never a ``KeyError`` (exit 1) or a NaN
byte in an output file (exit 0).

Values are kept as stored (logit opacity, log scale, ``rot_0..3`` = w, x, y, z, raw SH
coefficients); each consumer applies its own encoding.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from minegs.core.errors import ContractError

REQUIRED = (
    "x", "y", "z",
    "f_dc_0", "f_dc_1", "f_dc_2",
    "opacity",
    "scale_0", "scale_1", "scale_2",
    "rot_0", "rot_1", "rot_2", "rot_3",
)  # fmt: skip
OPTIONAL = ("nx", "ny", "nz")
#: ``f_rest`` count by SH degree: 3 * ((d + 1)^2 - 1).
F_REST_BY_DEGREE = {0: 0, 1: 9, 2: 24, 3: 45}


@dataclass
class GaussianSet:
    """One model, as stored. ``xyz`` is float64 (parsed from float32); the rest is float32."""

    path: Path
    frame: str
    property_names: list[str]
    xyz: np.ndarray  # (N, 3) float64
    opacity: np.ndarray  # (N,) logit
    log_scale: np.ndarray  # (N, 3)
    rot_wxyz: np.ndarray  # (N, 4) rot_0..rot_3
    f_dc: np.ndarray  # (N, 3)
    f_rest: np.ndarray  # (N, 3*dim) channel-major, as stored
    header_bytes: int  # offset of the vertex payload
    payload_sha256: str
    file_sha256: str
    size_bytes: int
    extra: dict[str, np.ndarray] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.xyz)

    @property
    def sh_degree(self) -> int:
        n = self.f_rest.shape[1]
        return {v: k for k, v in F_REST_BY_DEGREE.items()}[n]

    @property
    def sh_dim(self) -> int:
        return self.f_rest.shape[1] // 3

    def sh_coefficient_major(self) -> np.ndarray:
        """``f_rest`` as (N, dim, 3): coefficient-major, channel-inner (the SPZ order)."""
        n, dim = len(self), self.sh_dim
        return self.f_rest.reshape(n, 3, dim).transpose(0, 2, 1)


def _refuse(path: Path, why: str) -> ContractError:
    return ContractError(f"{path}: not a 3DGS model this project writes ({why})")


def load_gaussians(path: str | Path) -> GaussianSet:
    path = Path(path)
    if not path.is_file():
        raise ContractError(f"{path}: no such model file")
    data = path.read_bytes()
    end = data.find(b"end_header\n")
    if not data.startswith(b"ply\n") or end < 0:
        raise _refuse(path, "no 'ply' first line or no 'end_header'")
    header_bytes = end + len(b"end_header\n")
    lines = data[:end].decode("ascii", "replace").split("\n")[1:]
    fmt, n_vertex, frame = None, None, "UNKNOWN"
    names: list[str] = []
    elements = formats = frames = 0
    for line in lines:
        tok = line.split()
        if not tok:
            continue
        kind = tok[0]
        if kind == "format":
            formats += 1
            if formats > 1:
                raise _refuse(path, "more than one 'format' line")
            fmt = " ".join(tok[1:])
        elif kind == "comment":
            if len(tok) == 3 and tok[1] == "minegs" and tok[2].startswith("frame="):
                frames += 1
                if frames > 1:
                    raise _refuse(path, "more than one 'comment minegs frame=' line")
                frame = tok[2].split("=", 1)[1]
            else:
                raise _refuse(path, f"unexpected comment {line.strip()!r}")
        elif kind == "element":
            elements += 1
            if len(tok) != 3 or tok[1] != "vertex" or not tok[2].isdigit():
                raise _refuse(path, f"element {' '.join(tok[1:])!r}: only one 'vertex' element")
            n_vertex = int(tok[2])
        elif kind == "property":
            if len(tok) != 3 or tok[1] != "float":
                raise _refuse(
                    path, f"property {' '.join(tok[1:])!r}: every property must be 'float'"
                )
            names.append(tok[2])
        else:
            raise _refuse(path, f"header line {line.strip()!r}")
    if fmt != "binary_little_endian 1.0":
        raise _refuse(path, f"format {fmt!r}; only binary_little_endian 1.0")
    if elements != 1 or not n_vertex or n_vertex <= 0:
        raise _refuse(path, "exactly one non-empty vertex element is required")
    missing = [n for n in REQUIRED if n not in names]
    if missing:
        raise _refuse(path, f"missing properties {missing}")
    rest = [n for n in names if n.startswith("f_rest_")]
    if (
        rest != [f"f_rest_{i}" for i in range(len(rest))]
        or len(rest) not in F_REST_BY_DEGREE.values()
    ):
        raise _refuse(path, f"{len(rest)} f_rest properties; SH needs 0, 9, 24 or 45 in order")
    unknown = [n for n in names if n not in REQUIRED and n not in OPTIONAL and n not in rest]
    if unknown:
        raise _refuse(path, f"unknown properties {unknown}")
    if len(set(names)) != len(names):
        raise _refuse(path, "duplicate property names")
    width = 4 * len(names)
    if len(data) - header_bytes != width * n_vertex:
        raise _refuse(
            path,
            f"payload is {len(data) - header_bytes} bytes; {n_vertex} vertices need {width * n_vertex}",
        )
    payload = data[header_bytes:]
    rec = np.frombuffer(payload, dtype=np.dtype([(n, "<f4") for n in names]), count=n_vertex)

    def col(*keys: str) -> np.ndarray:
        return np.stack([rec[k] for k in keys], axis=1).astype(np.float32)

    gs = GaussianSet(
        path=path,
        frame=frame,
        property_names=names,
        xyz=col("x", "y", "z").astype(np.float64),
        opacity=rec["opacity"].astype(np.float32),
        log_scale=col("scale_0", "scale_1", "scale_2"),
        rot_wxyz=col("rot_0", "rot_1", "rot_2", "rot_3"),
        f_dc=col("f_dc_0", "f_dc_1", "f_dc_2"),
        f_rest=col(*rest) if rest else np.zeros((n_vertex, 0), np.float32),
        header_bytes=header_bytes,
        payload_sha256=hashlib.sha256(payload).hexdigest(),
        file_sha256=hashlib.sha256(data).hexdigest(),
        size_bytes=len(data),
        extra={k: rec[k].astype(np.float32) for k in OPTIONAL if k in names},
    )
    bad = ~np.isfinite(np.stack([rec[k] for k in names], axis=1)).all(axis=1)
    if bad.any():
        raise _refuse(
            path,
            f"{int(bad.sum())} Gaussian(s) with non-finite values, first index {int(np.argmax(bad))}",
        )
    zero = np.all(gs.rot_wxyz == 0, axis=1)
    if zero.any():
        raise _refuse(
            path, f"{int(zero.sum())} zero quaternion(s), first index {int(np.argmax(zero))}"
        )
    # Every writer normalises in float32 (the formats' own arithmetic): a quaternion whose float32
    # squared norm underflows to 0 or overflows to inf would become NaN/inf rotation bytes.
    with np.errstate(over="ignore", under="ignore"):
        sq = np.sum(gs.rot_wxyz * gs.rot_wxyz, axis=1, dtype=np.float32)
    bad_norm = (sq == 0) | ~np.isfinite(sq)
    if bad_norm.any():
        raise _refuse(
            path,
            f"{int(bad_norm.sum())} quaternion(s) whose float32 norm under- or overflows, first "
            f"index {int(np.argmax(bad_norm))}",
        )
    return gs


def covariances(log_scale: np.ndarray, rot_wxyz: np.ndarray) -> np.ndarray:
    """R S S Rᵀ per Gaussian, vectorised, in float64 (display; nothing is measured from it)."""
    q = np.asarray(rot_wxyz, np.float64)
    q = q / np.linalg.norm(q, axis=1, keepdims=True)
    w, x, y, z = q.T
    R = np.empty((len(q), 3, 3))
    R[:, 0, 0] = 1 - 2 * (y * y + z * z)
    R[:, 0, 1] = 2 * (x * y - w * z)
    R[:, 0, 2] = 2 * (x * z + w * y)
    R[:, 1, 0] = 2 * (x * y + w * z)
    R[:, 1, 1] = 1 - 2 * (x * x + z * z)
    R[:, 1, 2] = 2 * (y * z - w * x)
    R[:, 2, 0] = 2 * (x * z - w * y)
    R[:, 2, 1] = 2 * (y * z + w * x)
    R[:, 2, 2] = 1 - 2 * (x * x + y * y)
    s2 = np.exp(2.0 * np.asarray(log_scale, np.float64))
    return np.einsum("nij,nj,nkj->nik", R, s2, R)


__all__ = ["F_REST_BY_DEGREE", "GaussianSet", "covariances", "load_gaussians"]
