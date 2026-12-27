"""Tag corner triangulation and the TH2–TH4 gates, plain numpy (docs/PHASE10_CONTRACT.md AD-2,
AD-3, AD-4, AD-6, TH1–TH4, §6.4, §8.2; P10-T13–T16).

For one tag, every accepted detection in a registered image is an *observation*: the image's
pinhole K and ``cam_from_world`` pose and the four ``corners_uv`` (continuous convention, AD-6).

* **Corners.** Each corner c0..c3 is triangulated on its own: the point nearest to all its rays
  (linear least squares) starts a Gauss–Newton refinement of the squared pixel residuals in the
  detection images (px least squares, AD-2), with step halving so the cost never rises.
  ``.ctr`` is the mean of the four corners (AD-4).
* **TH2.** ``n_centres`` counts distinct optical centres: a 360 crop's panorama
  (``CropRecord.parent_frame``), a video or image-set image itself. A centre's position is the
  camera centre of its image, or a panorama's mean registered crop centre. Crops of one centre
  count once and add no angle (AD-3). Limit ≥ 3 (``too_few_centres``).
* **TH3.** ``max_angle_deg`` is the largest angle between the rays from two distinct centres to
  the triangulated ``.ctr``. Limit ≥ 20° (``intersection_angle_below_min``).
* **TH4.** ``rms_mrad = 1000·sqrt(Σ_obs |r|²/f² / N_obs)`` over all corner observations of the
  tag (r the 2-D pixel residual, f = sqrt(fx·fy) of that camera, no degrees-of-freedom
  correction); ``rms_px`` beside it. Limit ≤ 4.0 mrad (``reprojection_rms_exceeded``, "id 중복
  또는 자세 불일치 의심"). There is no per-observation gate: ``max_obs_residual_mrad`` and
  ``loo_ratio_max`` are diagnostics.

A tag fails every gate its values fail, and only those (the record names each). Diagnostics
(M1a readings recorded in Phase 10 §12.2):

* ``loo_ratio_max``: for each distinct centre, the tag is triangulated again without that
  centre's observations; the largest ratio of that RMS (mrad, over the remaining observations)
  to the full RMS. Null with a reason below three centres or where no such fit is defined; 1.0
  when the full RMS is exactly 0 (the subsets fit exactly too).
* ``ctr_sigma_pred_mm``: first-order propagation of TH1's 0.5 px corner noise through each
  corner's fit, ``Σ_ctr = Σ_j Σ_j / 16``, written as ``1000·sqrt(trace Σ_ctr)``.
* ``side_lengths_m``: the four side lengths c0c1, c1c2, c2c3, c3c0.
* ``elevation_range_deg`` (360 only): the elevations of the rays from the observing panoramas'
  centres to ``.ctr``, each in its panorama's frame (z up, the CropRecord convention); max − min.

In an SFM_INTERNAL tag set ``side_lengths_m`` and ``ctr_sigma_pred_mm`` are in the SfM model's
units under the frozen ``_m``/``_mm`` names; the record's ``frame`` names the unit system and
TH12 judges sides only in a TLS_GLOBAL tag set (PQ4, PO 확인).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from minegs.core.errors import ContractError
from minegs.site.ids import CORNERS
from minegs.site.records import TAGSET_THRESHOLDS

MIN_CENTRES: int = TAGSET_THRESHOLDS["min_centres"]
MIN_ANGLE_DEG: float = TAGSET_THRESHOLDS["min_angle_deg"]
MAX_RMS_MRAD: float = TAGSET_THRESHOLDS["max_rms_mrad"]
#: TH1: the corner noise the predicted ``.ctr`` sigma propagates (px per axis).
CORNER_SIGMA_PX = 0.5
#: The smallest eigenvalue ratio of the ray system below which a corner has no defined point.
_DEGENERATE = 1e-12
_MAX_ITER = 50

#: The values of a tag record that are null when the tag has no triangulation.
UNDEFINED_WITHOUT_FIT: tuple[str, ...] = (
    "max_angle_deg",
    "rms_mrad",
    "rms_px",
    "max_obs_residual_mrad",
    "loo_ratio_max",
    "corners",
    "ctr",
    "side_lengths_m",
    "ctr_sigma_pred_mm",
    "elevation_range_deg",
)


@dataclass(frozen=True)
class Observation:
    """One accepted detection of a tag in a registered image."""

    image: str
    centre: str
    K: np.ndarray  # 3 × 3, continuous convention
    R: np.ndarray  # cam_from_world rotation
    t: np.ndarray  # cam_from_world translation
    uv: np.ndarray  # 4 × 2 corners_uv, c0..c3

    @property
    def camera_centre(self) -> np.ndarray:
        return -self.R.T @ self.t

    @property
    def f(self) -> float:
        return math.sqrt(float(self.K[0, 0]) * float(self.K[1, 1]))


def _ray(o: Observation, uv: np.ndarray) -> np.ndarray:
    d = o.R.T @ np.linalg.solve(o.K, np.array([uv[0], uv[1], 1.0]))
    return d / np.linalg.norm(d)


def _project(o: Observation, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Pixel position of *X* and its 2 × 3 Jacobian in the observation's image."""
    pc = o.R @ X + o.t
    x, y, z = pc
    fx, fy = float(o.K[0, 0]), float(o.K[1, 1])
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        uv = np.array([fx * x / z + o.K[0, 2], fy * y / z + o.K[1, 2]])
        d = np.array([[fx / z, 0.0, -fx * x / z**2], [0.0, fy / z, -fy * y / z**2]])
    return uv, d @ o.R


def _residuals(obs: Sequence[Observation], j: int, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    r, J = [], []
    for o in obs:
        uv, jac = _project(o, X)
        r.append(uv - o.uv[j])
        J.append(jac)
    return np.concatenate(r), np.vstack(J)


def _eigvalsh(A: np.ndarray) -> np.ndarray | None:
    """The eigenvalues of a symmetric matrix, ascending; ``None`` where an entry is not finite."""
    return np.linalg.eigvalsh(A) if np.all(np.isfinite(A)) else None


def triangulate_corner(obs: Sequence[Observation], j: int) -> np.ndarray | None:
    """Corner *j* from its rays and px least squares; ``None`` where no point is defined."""
    A = np.zeros((3, 3))
    b = np.zeros(3)
    for o in obs:
        d = _ray(o, o.uv[j])
        P = np.eye(3) - np.outer(d, d)
        A += P
        b += P @ o.camera_centre
    w = _eigvalsh(A)
    if w is None or not w[0] > _DEGENERATE * max(w[-1], 1e-300):
        return None
    X = np.linalg.solve(A, b)
    r, J = _residuals(obs, j, X)
    cost = float(r @ r)
    if not (np.isfinite(cost) and np.all(np.isfinite(J))):
        return None  # the start lies in a camera's focal plane: no pixel residual is defined
    for _ in range(_MAX_ITER):
        try:
            step, *_ = np.linalg.lstsq(J, -r, rcond=None)
        except np.linalg.LinAlgError:
            break
        if not np.all(np.isfinite(step)):
            break
        scale = 1.0
        improved = False
        for _ in range(30):
            Xn = X + scale * step
            rn, Jn = _residuals(obs, j, Xn)
            cn = float(rn @ rn)
            if np.isfinite(cn) and cn <= cost:
                improved = True
                break
            scale *= 0.5
        if not improved:
            break
        moved = float(np.linalg.norm(Xn - X))
        X, r, J, cost = Xn, rn, Jn, cn
        if moved <= 1e-14 * (1.0 + float(np.linalg.norm(X))):
            break
    return X if np.all(np.isfinite(X)) else None


def _fit(obs: Sequence[Observation]) -> tuple[np.ndarray, np.ndarray, list[np.ndarray]] | None:
    """The four corners, the per-observation residual norms (px, 4 per observation) and each
    corner's Jacobian at its point; ``None`` when a corner has no defined point."""
    corners, norms, jacobians = [], [], []
    for j in range(len(CORNERS)):
        X = triangulate_corner(obs, j)
        if X is None:
            return None
        r, J = _residuals(obs, j, X)
        if not (np.all(np.isfinite(r)) and np.all(np.isfinite(J))):
            return None
        corners.append(X)
        norms.append(np.linalg.norm(r.reshape(-1, 2), axis=1))
        jacobians.append(J)
    return np.array(corners), np.stack(norms, axis=1), jacobians


def _rms_mrad(obs: Sequence[Observation], norms: np.ndarray) -> float:
    f = np.array([o.f for o in obs])[:, None]
    return 1000.0 * math.sqrt(float(np.sum((norms / f) ** 2)) / norms.size)


def _angle_between(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    c = float(np.clip(a @ b / (na * nb), -1.0, 1.0))
    s = float(np.linalg.norm(np.cross(a, b)) / (na * nb))
    return math.degrees(math.atan2(s, c))


def _max_pair_angle(directions: Sequence[np.ndarray]) -> float:
    return max(
        (_angle_between(a, b) for i, a in enumerate(directions) for b in directions[i + 1 :]),
        default=0.0,
    )


def _finite(value: Any) -> bool:
    """Whether every number in *value* (nested dicts and tuples, null allowed) is finite."""
    if isinstance(value, dict):
        value = tuple(value.values())
    if isinstance(value, tuple):
        return all(map(_finite, value))
    return value is None or math.isfinite(value)


def triangulate_tag(
    tag_id: str,
    observations: Sequence[Observation],
    centre_positions: Mapping[str, np.ndarray],
    pano_frames: Mapping[str, np.ndarray] | None,
) -> dict[str, Any]:
    """The §6.4 ``tags[]`` entry of one tag (a dict the TagSetRecord model validates).

    *centre_positions* maps each optical centre (TH2) to its position; *pano_frames* maps a 360
    panorama to ``R_world_from_pano`` (``None`` for a video or image set: no elevation).
    """
    centres = sorted({o.centre for o in observations})
    n_centres = len(centres)
    entry: dict[str, Any] = {
        "tag_id": tag_id,
        "n_centres": n_centres,
        "n_observations": len(CORNERS) * len(observations),
    }
    nulls: dict[str, str] = {}
    fit = _fit(observations) if n_centres >= 2 else None
    if fit is None:
        undefined = "too_few_centres" if n_centres < 2 else "degenerate_rays"
        values: dict[str, Any] = dict.fromkeys(UNDEFINED_WITHOUT_FIT)
        nulls = dict.fromkeys(UNDEFINED_WITHOUT_FIT, undefined)
        if pano_frames is None:
            nulls["elevation_range_deg"] = "not_360"
        if n_centres >= 2:
            # Parallel rays: TH3 from the observed ray directions (the mean of each image's
            # four corner rays), which is what a point at infinity subtends.
            dirs = []
            for c in centres:
                own = [o for o in observations if o.centre == c]
                dirs.append(np.mean([_ray(o, o.uv[j]) for o in own for j in range(4)], axis=0))
            values["max_angle_deg"] = _max_pair_angle(dirs)
            del nulls["max_angle_deg"]
    else:
        corners, norms, jacobians = fit
        ctr = corners.mean(axis=0)
        rays = [ctr - np.asarray(centre_positions[c], dtype=float) for c in centres]
        rms = _rms_mrad(observations, norms)
        f = np.array([o.f for o in observations])[:, None]
        values = {
            "max_angle_deg": _max_pair_angle(rays),
            "rms_mrad": rms,
            "rms_px": math.sqrt(float(np.sum(norms**2)) / norms.size),
            "max_obs_residual_mrad": float(np.max(1000.0 * norms / f)),
            "corners": {
                name: tuple(float(v) for v in X) for name, X in zip(CORNERS, corners, strict=True)
            },
            "ctr": tuple(float(v) for v in ctr),
            "side_lengths_m": {
                f"{a}{b}": float(np.linalg.norm(corners[i] - corners[(i + 1) % 4]))
                for i, (a, b) in enumerate(zip(CORNERS, CORNERS[1:] + CORNERS[:1], strict=True))
            },
        }
        values["loo_ratio_max"], why = _loo_ratio(observations, centres, rms)
        if why is not None:
            nulls["loo_ratio_max"] = why
        values["ctr_sigma_pred_mm"], why = _ctr_sigma_mm(jacobians)
        if why is not None:
            nulls["ctr_sigma_pred_mm"] = why
        if pano_frames is None:
            values["elevation_range_deg"] = None
            nulls["elevation_range_deg"] = "not_360"
        else:
            els = []
            for c, ray in zip(centres, rays, strict=True):
                d = pano_frames[c].T @ ray
                els.append(math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))))
            values["elevation_range_deg"] = max(els) - min(els)

    reasons = []
    if n_centres < MIN_CENTRES:
        reasons.append("too_few_centres")
    angle = values["max_angle_deg"]
    if angle is not None and angle < MIN_ANGLE_DEG:
        reasons.append("intersection_angle_below_min")
    rms = values["rms_mrad"]
    if rms is not None and rms > MAX_RMS_MRAD:
        reasons.append("reprojection_rms_exceeded")
    if not _finite(values) or (not reasons and values["ctr_sigma_pred_mm"] is None):
        # Rays this close to parallel subtend far under 20°; should a tag that passes TH2 to TH4
        # still have no point or no predicted sigma, or should a value be no number (a focal
        # length or principal point that is finite and absurd), refuse the run (fail closed)
        # rather than write a tag that is neither accepted nor rejected by a gate.
        raise ContractError(
            f"{tag_id}: its corner rays from {n_centres} optical centres define no point to "
            "triangulate, or one whose residuals or predicted sigma are undefined; check the "
            "camera parameters of the model. Nothing was written"
        )
    entry["status"] = "rejected" if reasons else "accepted"
    entry["reasons"] = reasons
    entry.update(values)
    if nulls:
        entry["null_reasons"] = nulls
    return entry


def _loo_ratio(
    obs: Sequence[Observation], centres: Sequence[str], rms: float
) -> tuple[float | None, str | None]:
    if len(centres) < 3:
        return None, "fewer_than_three_centres"
    ratios = []
    for c in centres:
        rest = [o for o in obs if o.centre != c]
        fit = _fit(rest)
        if fit is None:
            continue
        sub = _rms_mrad(rest, fit[1])
        ratios.append(1.0 if rms == 0 else sub / rms)
    if not ratios:
        return None, "degenerate_rays"
    return max(ratios), None


def _ctr_sigma_mm(jacobians: Sequence[np.ndarray]) -> tuple[float | None, str | None]:
    cov = np.zeros((3, 3))
    for J in jacobians:
        n = J.T @ J
        w = _eigvalsh(n)
        if w is None or not w[0] > _DEGENERATE * max(w[-1], 1e-300):
            return None, "degenerate_rays"
        cov += CORNER_SIGMA_PX**2 * np.linalg.inv(n)
    cov /= len(jacobians) ** 2
    return 1000.0 * math.sqrt(max(float(np.trace(cov)), 0.0)), None


__all__ = [
    "CORNER_SIGMA_PX",
    "MAX_RMS_MRAD",
    "MIN_ANGLE_DEG",
    "MIN_CENTRES",
    "UNDEFINED_WITHOUT_FIT",
    "Observation",
    "triangulate_corner",
    "triangulate_tag",
]
