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


def encode(gs) -> tuple[bytes, dict]:
    """Bytes for a ``GaussianSet`` and what the format lost."""
    scale = np.exp(gs.log_scale.astype(np.float32))
    alpha = 1.0 / (1.0 + np.exp(-gs.opacity.astype(np.float32)))
    key = alpha * np.prod(scale, axis=1)
    order = np.argsort(-key, kind="stable")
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


__all__ = ["RECORD", "SH_C0", "encode", "read"]
