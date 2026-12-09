"""antimatter15 ``.splat``: 32 bytes per Gaussian, no header (docs/PHASE8_CONTRACT.md §5.4.3).

Per Gaussian, little endian: ``pos`` f32x3 (as stored), ``scale`` f32x3 = ``exp(log scale)``,
``rgba`` u8x4 with ``rgb = uint8(clip((0.5 + SH_C0 * f_dc) * 255, 0, 255))`` (truncation) and
``a = uint8(clip(sigmoid(opacity) * 255, 0, 255))``, ``rot`` u8x4 =
``uint8(clip(q / |q| * 128 + 128, 0, 255))`` in w, x, y, z order. Higher SH bands are dropped.
Order: ``sigmoid(opacity) * prod(exp(scale))`` descending, stable (ties keep file order).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from minegs.core.errors import ContractError

SH_C0 = 0.28209479177387814
RECORD = np.dtype([("pos", "<f4", 3), ("scale", "<f4", 3), ("rgba", "u1", 4), ("rot", "u1", 4)])
assert RECORD.itemsize == 32


def sort_order(gs) -> np.ndarray:
    """Record order: ``sigmoid(opacity) * prod(exp(scale))`` descending, ties in file order."""
    return np.argsort(-(_alpha(gs) * np.prod(_scale(gs), axis=1)), kind="stable")


def _scale(gs) -> np.ndarray:
    return np.exp(gs.log_scale.astype(np.float32))


def _alpha(gs) -> np.ndarray:
    # float64 sigmoid cast to float32, exactly as the base writer computed it: with no ties the
    # bytes are the base writer's (a float32 sigmoid moves some alpha bytes and the order).
    return (1.0 / (1.0 + np.exp(-gs.opacity.astype(np.float64)))).astype(np.float32)


def encode(gs) -> tuple[bytes, dict]:
    """Bytes for a ``GaussianSet`` and what the format lost."""
    scale = _scale(gs)
    alpha = _alpha(gs)
    order = sort_order(gs)
    rgb_raw = (0.5 + SH_C0 * gs.f_dc) * 255.0
    q = gs.rot_wxyz.astype(np.float32)
    q = q / np.linalg.norm(q, axis=1, keepdims=True)
    out = np.empty(len(gs), RECORD)
    out["pos"] = gs.xyz.astype(np.float32)[order]
    out["scale"] = scale[order]
    out["rgba"][:, :3] = np.clip(rgb_raw, 0, 255).astype(np.uint8)[order]
    out["rgba"][:, 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)[order]
    out["rot"] = np.clip(q * 128 + 128, 0, 255).astype(np.uint8)[order]
    losses = {
        "f_rest_dropped": int(gs.f_rest.size),
        "colour_clipped": int(np.sum((rgb_raw < 0) | (rgb_raw > 255))),
        "colour_rule": "truncate",
        "alpha_bits": 8,
        "rotation_bits": 8,
    }
    return out.tobytes(), losses


def read(path: str | Path) -> np.ndarray:
    data = Path(path).read_bytes()
    if not data or len(data) % RECORD.itemsize:
        raise ContractError(f"{path}: {len(data)} bytes is not a whole number of 32-byte splats")
    return np.frombuffer(data, RECORD)


__all__ = ["RECORD", "SH_C0", "encode", "read", "sort_order"]
