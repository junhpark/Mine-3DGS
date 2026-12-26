"""The shared SE3 fit, layout and reflection library of Phase 10 (docs/PHASE10_CONTRACT.md AD-5,
TH15, TH16, §6.9, §6.11, §8.3).

``site datum-check`` (M1a) uses it for the survey → TLS_GLOBAL datum; M1b's register-check, M2's
metric-native SE3 (TH20) and the M3 fixtures reuse it (§6.11: "SE3 fit 라이브러리는 M1a 의
datum-check 와 공유"). Everything here is plain numpy on ``(n, 3)`` float64 arrays and raises
``ContractError`` (exit 2) on input it cannot fit; it decides nothing about which points to use.

* :func:`fit_se3` is Umeyama without scale (``minegs.eval.register.sim3.umeyama``,
  ``with_scale=False``) on *every* point given: no RANSAC, nothing is dropped (TH16; never
  ``align_correspondences``, which switches to RANSAC above four points).
* :func:`sim3_scale` is the Sim(3) diagnostic of the same points (``|s − 1|`` names a unit or grid
  scale error, TH16).
* :func:`reflection_test` fits the best proper rotation and the best reflection (an orthogonal
  matrix with determinant −1, which ``SE3``/``Sim3`` refuse) and reports both RMS values: a
  reflection that fits better than the proper fit means mirrored axes, e.g. X=북/Y=동 (P10-T40,
  P10-T57).
* :func:`loo_residuals` refits without each point in turn and measures that point (TH16: every
  control tag's leave-one-out residual < 0.10 m).
* :func:`layout` is AD-5/TH15 on centred points: ``σ_k`` = singular value / √n, the ratios
  ``s2/s1`` and ``s3/s1``, ``σ3`` and the chainage coverage, with the refusal codes
  ``too_few_control_tags``, ``chainage_coverage_below_min``, ``near_collinear`` and
  ``near_coplanar``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.frames import SE3
from minegs.site.records import DATUM_THRESHOLDS as _TH

#: TH15 (``phase10-m0``): the layout rule of the control tags (AD-5); one source, the M0 table.
MIN_CONTROL: int = _TH["min_control"]
MIN_COVERAGE: float = _TH["min_coverage"]
MIN_S2_S1: float = _TH["min_s2_s1"]
MIN_S3_S1: float = _TH["min_s3_s1"]
MIN_SIGMA3_M: float = _TH["min_sigma3_m"]
#: TH16 (``phase10-m0``): the datum SE3 gate.
MAX_LOO_M: float = _TH["max_loo_m"]
MAX_SCALE_DEVIATION: float = _TH["max_scale_deviation"]

#: The guidance every near_collinear / near_coplanar refusal carries (AD-5, directive §4).
LAYOUT_GUIDANCE = (
    "add control tags on the opposite wall, at another height and on the ceiling "
    "(docs/PHASE10_CONTRACT.md AD-5)"
)

LayoutReason = Literal[
    "too_few_control_tags", "chainage_coverage_below_min", "near_collinear", "near_coplanar"
]
#: The TH15 sub-rules, by the name :class:`LayoutResult` lists a failed one under.
LayoutRule = Literal["n_control", "coverage", "s2_s1", "s3_s1", "sigma3"]


def _points(a: object, what: str) -> np.ndarray:
    p = np.asarray(a, dtype=np.float64)
    if p.ndim != 2 or p.shape[1] != 3:
        raise ContractError(f"{what}: points are an (n, 3) array, got shape {p.shape}")
    if not np.isfinite(p).all():
        raise ContractError(f"{what}: a coordinate is not finite")
    return p


def _pair(src: object, dst: object, minimum: int) -> tuple[np.ndarray, np.ndarray]:
    s = _points(src, "source")
    d = _points(dst, "target")
    if len(s) != len(d):
        raise ContractError(f"{len(s)} source points but {len(d)} target points")
    if len(s) < minimum:
        raise ContractError(f"{len(s)} matched points; this fit needs at least {minimum}")
    return s, d


def _distances(T: SE3, src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    return np.linalg.norm(T.apply(src) - dst, axis=1)


def _rms(r: np.ndarray) -> float:
    return float(math.sqrt(float(np.mean(r**2)))) if len(r) else 0.0


def fit_se3(src: object, dst: object) -> SE3:
    """``T`` with ``dst ≈ T(src)``: Umeyama without scale over every point (no RANSAC)."""
    from minegs.eval.register.sim3 import umeyama

    s, d = _pair(src, dst, 3)
    return umeyama(s, d, with_scale=False).se3()


@dataclass(frozen=True)
class SE3Fit:
    """The SE3 fit of *src* to *dst* and the distance of every point after it."""

    T: SE3
    residual_m: np.ndarray
    rms_m: float
    max_m: float


def se3_fit(src: object, dst: object) -> SE3Fit:
    s, d = _pair(src, dst, 3)
    T = fit_se3(s, d)
    r = _distances(T, s, d)
    return SE3Fit(T=T, residual_m=r, rms_m=_rms(r), max_m=float(r.max()))


@dataclass(frozen=True)
class Sim3Diag:
    """TH16's Sim(3) diagnostic: the scale a free-scale fit finds and its RMS."""

    scale: float
    rms_m: float

    @property
    def deviation(self) -> float:
        return abs(self.scale - 1.0)


def sim3_scale(src: object, dst: object) -> Sim3Diag:
    from minegs.eval.register.sim3 import umeyama

    s, d = _pair(src, dst, 3)
    T = umeyama(s, d, with_scale=True)
    r = np.linalg.norm(T.apply(s) - d, axis=1)
    return Sim3Diag(scale=float(T.s), rms_m=_rms(r))


@dataclass(frozen=True)
class ReflectionResult:
    """P10-T57: the RMS of the best proper fit and of the best reflection, and the verdict."""

    rms_proper: float
    rms_reflect: float
    verdict: Literal["proper", "mirror"]


def _orthogonal_fit(s: np.ndarray, d: np.ndarray, det_sign: float) -> np.ndarray:
    """Residual distances of the best orthogonal map with ``det(R) = det_sign`` (± 1)."""
    mu_s, mu_d = s.mean(axis=0), d.mean(axis=0)
    xs, xd = s - mu_s, d - mu_d
    U, _, Vt = np.linalg.svd(xd.T @ xs)
    d = 1.0 if np.linalg.det(U) * np.linalg.det(Vt) > 0 else -1.0
    S = np.eye(3)
    S[2, 2] = det_sign * d  # det(U S Vt) = d * det_sign * d = det_sign
    R = U @ S @ Vt
    return np.linalg.norm(xs @ R.T - xd, axis=1)


def reflection_test(src: object, dst: object) -> ReflectionResult:
    """Fit a rotation and a reflection to the same points; ``mirror`` when the reflection fits
    better (strictly lower RMS), else ``proper`` (TH16: "반사 fit 이 정상 fit 보다 낫지 않음")."""
    s, d = _pair(src, dst, 3)
    proper = _rms(_distances(fit_se3(s, d), s, d))
    reflect = _rms(_orthogonal_fit(s, d, -1.0))
    return ReflectionResult(
        rms_proper=proper,
        rms_reflect=reflect,
        verdict="mirror" if reflect < proper else "proper",
    )


def loo_residuals(src: object, dst: object) -> np.ndarray:
    """For each point i: ``|T_{-i}(src_i) − dst_i|`` with ``T_{-i}`` fitted without it."""
    s, d = _pair(src, dst, 4)
    out = np.empty(len(s))
    for i in range(len(s)):
        keep = np.arange(len(s)) != i
        T = fit_se3(s[keep], d[keep])
        out[i] = float(np.linalg.norm(T.apply(s[i]) - d[i]))
    return out


@dataclass(frozen=True)
class LayoutResult:
    """AD-5/TH15 of one set of control points. ``s2_s1``/``s3_s1`` are ``None`` (and every
    shape rule fails) only when all points coincide (``σ1 = 0``)."""

    n_control: int
    sigma_m: tuple[float, float, float]
    s2_s1: float | None
    s3_s1: float | None
    coverage: float
    reasons: list[LayoutReason]
    failed_rules: list[LayoutRule]
    centroid: tuple[float, float, float] = field(default=(0.0, 0.0, 0.0))

    @property
    def verdict(self) -> Literal["pass", "refused"]:
        return "refused" if self.reasons else "pass"

    def problems(self) -> list[str]:
        """One sentence per refusal reason, with the measured values and the limits."""
        out: list[str] = []
        s1, s2, s3 = self.sigma_m

        def ratio(v: float | None) -> str:
            return "undefined (all points coincide)" if v is None else f"{v:.6g}"

        if "too_few_control_tags" in self.reasons:
            out.append(
                f"too_few_control_tags: {self.n_control} control tags, at least {MIN_CONTROL}"
            )
        if "chainage_coverage_below_min" in self.reasons:
            out.append(
                f"chainage_coverage_below_min: the control tags cover {self.coverage:.6g} of the "
                f"centerline length, at least {MIN_COVERAGE}; spread them along the drift"
            )
        if "near_collinear" in self.reasons:
            out.append(
                f"near_collinear: s2/s1 {ratio(self.s2_s1)} < {MIN_S2_S1} (sigma_m {s1:.6g}, "
                f"{s2:.6g}, {s3:.6g}); {LAYOUT_GUIDANCE}"
            )
        if "near_coplanar" in self.reasons:
            rules = []
            if "s3_s1" in self.failed_rules:
                rules.append(f"s3/s1 {ratio(self.s3_s1)} < {MIN_S3_S1}")
            if "sigma3" in self.failed_rules:
                rules.append(f"sigma3 {s3:.6g} m < {MIN_SIGMA3_M} m")
            out.append(
                f"near_coplanar: {' and '.join(rules)} (sigma_m {s1:.6g}, {s2:.6g}, {s3:.6g}); a "
                f"mirrored datum cannot be told apart; {LAYOUT_GUIDANCE}"
            )
        return out


def layout(points: object, chainage_m: object, centerline_length_m: float) -> LayoutResult:
    """AD-5/TH15 for control points (``.ctr``, any rigid frame) and their chainages.

    ``σ1 ≥ σ2 ≥ σ3`` are the singular values of the centred points divided by √n; the coverage is
    (max − min chainage) / centerline length. Every rule that fails is reported, not the first.
    """
    p = _points(points, "layout points")
    ch = np.asarray(chainage_m, dtype=np.float64).reshape(-1)
    if len(ch) != len(p):
        raise ContractError(f"{len(p)} layout points but {len(ch)} chainages")
    if not np.isfinite(ch).all():
        raise ContractError("a chainage is not finite")
    if not (math.isfinite(centerline_length_m) and centerline_length_m > 0):
        raise ContractError(f"centerline length {centerline_length_m!r} is not a positive length")
    n = len(p)
    if n:
        centroid = p.mean(axis=0)
        sv = np.linalg.svd(p - centroid, compute_uv=False) / math.sqrt(n)
    else:
        centroid = np.zeros(3)
        sv = np.zeros(0)
    sigma = [float(v) for v in sv[:3]] + [0.0] * (3 - min(3, len(sv)))
    s1, s2, s3 = sigma
    s2_s1 = s2 / s1 if s1 > 0 else None
    s3_s1 = s3 / s1 if s1 > 0 else None
    coverage = float((ch.max() - ch.min()) / centerline_length_m) if n else 0.0
    failed: list[LayoutRule] = []
    if n < MIN_CONTROL:
        failed.append("n_control")
    if coverage < MIN_COVERAGE:
        failed.append("coverage")
    if s2_s1 is None or s2_s1 < MIN_S2_S1:
        failed.append("s2_s1")
    if s3_s1 is None or s3_s1 < MIN_S3_S1:
        failed.append("s3_s1")
    if s3 < MIN_SIGMA3_M:
        failed.append("sigma3")
    reasons: list[LayoutReason] = []
    if "n_control" in failed:
        reasons.append("too_few_control_tags")
    if "coverage" in failed:
        reasons.append("chainage_coverage_below_min")
    if "s2_s1" in failed:
        reasons.append("near_collinear")
    if "s3_s1" in failed or "sigma3" in failed:
        reasons.append("near_coplanar")
    return LayoutResult(
        n_control=n,
        sigma_m=(s1, s2, s3),
        s2_s1=s2_s1,
        s3_s1=s3_s1,
        coverage=coverage,
        reasons=reasons,
        failed_rules=failed,
        centroid=(float(centroid[0]), float(centroid[1]), float(centroid[2])),
    )


def rotation_angle_rad(R_a: object, R_b: object) -> float:
    """The angle of ``R_a R_bᵀ`` (radians): how far two rotations are apart."""
    R = np.asarray(R_a, dtype=np.float64) @ np.asarray(R_b, dtype=np.float64).T
    c = (float(np.trace(R)) - 1.0) / 2.0
    return float(math.acos(max(-1.0, min(1.0, c))))


__all__ = [
    "LAYOUT_GUIDANCE",
    "MAX_LOO_M",
    "MAX_SCALE_DEVIATION",
    "MIN_CONTROL",
    "MIN_COVERAGE",
    "MIN_S2_S1",
    "MIN_S3_S1",
    "MIN_SIGMA3_M",
    "LayoutResult",
    "ReflectionResult",
    "SE3Fit",
    "Sim3Diag",
    "fit_se3",
    "layout",
    "loo_residuals",
    "reflection_test",
    "rotation_angle_rad",
    "se3_fit",
    "sim3_scale",
]
