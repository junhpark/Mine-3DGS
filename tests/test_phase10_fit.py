"""The shared SE3 / layout / reflection library (docs/PHASE10_CONTRACT.md AD-5, TH15, TH16, §6.11;
P10-T46, P10-T57, G1-M1a-datum, G1-M1a-layout).

Every scene is synthetic and built in the test (no real coordinates). The P10-T46 layout letters
belong to ``probe_layout`` (P10-T46 row, AD-5), which is not in the repository; they are rebuilt
here by the TH15 rule with each letter's stated verdict (D22, PO 확인 PQ5). Each layout keeps every
quantity at least 10 % from its bound (critic should 7): a layout that fails fails by at least
10 %, a rule it passes it passes by at least 10 %. The near_coplanar letters split so that each
sub-rule has a case of its own (H fails only s3/s1, G fails only sigma3), and every letter's set of
failed rules is asserted exactly, so removing any one sub-rule flips exactly its own cases.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from minegs.core.errors import ContractError
from minegs.core.frames import SE3, rot_x, rot_z
from minegs.site import fit as sitefit
from minegs.site.fit import (
    LAYOUT_GUIDANCE,
    MAX_LOO_M,
    MIN_COVERAGE,
    MIN_S2_S1,
    MIN_S3_S1,
    MIN_SIGMA3_M,
    fit_se3,
    layout,
    loo_residuals,
    reflection_test,
    rotation_angle_rad,
    se3_fit,
    sim3_scale,
)

# ---------------------------------------------------------------- P10-T46 / G1-M1a-layout (D22)

#: Two palindromic ±1 patterns: orthogonal to each other and to any chainage list symmetric about
#: its middle, so the centred columns are orthogonal and sigma_k is exactly each amplitude.
PY = np.array([1, -1, -1, 1, 1, -1, -1, 1], dtype=float)
PZ = np.array([1, 1, -1, -1, -1, -1, 1, 1], dtype=float)
X70 = [2.0, 10.0, 18.0, 26.0, 44.0, 52.0, 60.0, 68.0]
X70_ENDS = [2.0, 3.0, 4.0, 5.0, 65.0, 66.0, 67.0, 68.0]
X70_HALF = [2.0, 6.0, 10.0, 14.0, 22.0, 26.0, 30.0, 34.0]
X10 = [0.5, 1.5, 2.5, 3.5, 6.5, 7.5, 8.5, 9.5]


def _pattern(x, ay, az, *, y0=0.0, z0=1.8):
    x = np.asarray(x, dtype=float)
    return np.column_stack([x, y0 + ay * PY, z0 + az * PZ]), x


def _one_wall(x, az):
    x = np.asarray(x, dtype=float)
    return np.column_stack([x, np.full(len(x), 2.5), 1.8 + az * PZ]), x


#: letter → (points, chainage, centerline length, failed rules, reasons). Lateral 2.5 m = the
#: walls of a 5 m drift; heights 1.8 ± amplitude.
LAYOUTS = {
    # A: both walls, two heights, along 70 m: accepted.
    "A": (*_pattern(X70, 2.5, 0.8), 70.0, [], []),
    # B: every tag within 0.4 m of one line along the drift: near_collinear only.
    "B": (*_pattern(X70, 0.4, 0.2), 70.0, ["s2_s1"], ["near_collinear"]),
    # C: one wall, heights 0.8–2.8 m (s2/s1 0.044, AD-5's example): near_coplanar (both rules).
    "C": (*_one_wall(X70, 1.0), 70.0, ["s3_s1", "sigma3"], ["near_coplanar"]),
    # D: good shape on the first half of the drift only: coverage only.
    "D": (*_pattern(X70_HALF, 2.5, 0.8), 70.0, ["coverage"], ["chainage_coverage_below_min"]),
    # E: both walls at one height: near_coplanar (both rules).
    "E": (*_pattern(X70, 2.5, 0.0), 70.0, ["s3_s1", "sigma3"], ["near_coplanar"]),
    # F: both walls, other heights: accepted.
    "F": (*_pattern([3, 11, 19, 27, 43, 51, 59, 67], 2.5, 0.6), 70.0, [], []),
    # G: 10 m pilot, heights 1.75/1.85 m: sigma3 0.05 m only (s3/s1 0.0156 passes).
    "G": (*_pattern(X10, 2.0, 0.05), 10.0, ["sigma3"], ["near_coplanar"]),
    # H: 70 m, tags at both ends (sigma1 31.5 m), heights ±0.12 m: s3/s1 0.0038 only.
    "H": (*_pattern(X70_ENDS, 2.5, 0.12), 70.0, ["s3_s1"], ["near_coplanar"]),
    # H2: H with heights ±0.25 m: accepted.
    "H2": (*_pattern(X70_ENDS, 2.5, 0.25), 70.0, [], []),
    # I: 10 m pilot, both walls and heights 1.2/2.4 m: accepted.
    "I": (*_pattern(X10, 2.0, 0.6), 10.0, [], []),
}


def _margins(r):
    """value / bound for every TH15 rule (> 1 passes)."""
    return {
        "coverage": r.coverage / MIN_COVERAGE,
        "s2_s1": r.s2_s1 / MIN_S2_S1,
        "s3_s1": r.s3_s1 / MIN_S3_S1,
        "sigma3": r.sigma_m[2] / MIN_SIGMA3_M,
    }


def _rigid(seed):
    rng = np.random.default_rng(seed)
    R = rot_z(float(rng.uniform(0, 360))) @ rot_x(float(rng.uniform(-3, 3)))
    return SE3(R, rng.uniform(-5e5, 5e5, 3))


@pytest.mark.parametrize("letter", sorted(LAYOUTS))
def test_t46_g1_layout_verdicts(letter):
    """P10-T46 / G1-M1a-layout: B near_collinear; C, E, G, H near_coplanar; D coverage; A, F, H2,
    I accepted. The verdict does not change under a rigid motion to national-grid size (σ are
    rigid invariants); the messages carry the AD-5 guidance."""
    pts, ch, length, rules, reasons = LAYOUTS[letter]
    r = layout(pts, ch, length)
    assert r.failed_rules == rules, (letter, r)
    assert r.reasons == reasons, (letter, r)
    assert r.verdict == ("refused" if reasons else "pass")
    for rule, m in _margins(r).items():
        if rule in rules:
            assert m <= 0.9, (letter, rule, m)  # fails by at least 10 %
        else:
            assert m >= 1.1, (letter, rule, m)  # passes by at least 10 %
    moved = layout(_rigid(len(letter)).apply(pts), ch, length)
    assert moved.failed_rules == rules
    assert np.allclose(moved.sigma_m, r.sigma_m, rtol=0, atol=1e-6)
    text = " ".join(r.problems())
    if {"near_collinear", "near_coplanar"} & set(reasons):
        assert LAYOUT_GUIDANCE in text
        for word in ("opposite wall", "another height", "ceiling"):
            assert word in text
    if "near_coplanar" in reasons:
        assert ("s3/s1" in text) == ("s3_s1" in rules)
        assert ("sigma3" in text) == ("sigma3" in rules)
    if not reasons:
        assert r.problems() == []


def test_t46_the_s2_s1_rule_alone_accepts_c_e_g_h():
    """P10-T46 '규칙을 끄면': with only C0 audit A1's s2/s1 bound, C, E, G and H would pass — the
    reason the near_coplanar rules exist."""
    for letter in ("C", "E", "G", "H"):
        pts, ch, length, *_ = LAYOUTS[letter]
        r = layout(pts, ch, length)
        assert r.s2_s1 >= MIN_S2_S1 * 1.1 and r.coverage >= MIN_COVERAGE * 1.1, letter
        assert r.reasons == ["near_coplanar"], letter


def test_layout_counts_and_degenerate_points():
    pts, ch, length, *_ = LAYOUTS["A"]
    four = layout(pts[:4], ch[:4], length)
    assert "too_few_control_tags" in four.reasons and "n_control" in four.failed_rules
    assert "4 control tags, at least 5" in " ".join(four.problems())
    same = layout(np.tile(pts[:1], (6, 1)), np.full(6, 2.0), length)
    assert same.s2_s1 is None and same.s3_s1 is None
    assert {"near_collinear", "near_coplanar", "chainage_coverage_below_min"} <= set(same.reasons)
    assert "undefined" in " ".join(same.problems())
    with pytest.raises(ContractError):
        layout(pts, ch[:3], length)
    with pytest.raises(ContractError):
        layout(pts, ch, 0.0)
    with pytest.raises(ContractError):
        layout(np.full((5, 3), np.nan), np.zeros(5), length)


# ---------------------------------------------------------------- P10-T57 reflection test


def _nonplanar(n=8, seed=3):
    rng = np.random.default_rng(seed)
    x = np.linspace(2, 68, n)
    y = np.where(np.arange(n) % 2, 2.5, -2.5)
    z = rng.uniform(0.8, 3.0, n)
    z[n // 2] = 4.0
    return np.column_stack([x, y, z])


def test_t57_reflection_test_function():
    """P10-T57: mirrored correspondences of non-planar control → ``mirror``; the proper ones →
    ``proper`` (with noise). The reflection is the NEU-for-ENU swap of P10-T40 (x ↔ y)."""
    tls = _nonplanar()
    rng = np.random.default_rng(11)
    T = _rigid(5)
    survey = T.inverse().apply(tls) + rng.normal(0, 0.003, tls.shape)
    good = reflection_test(survey, tls)
    assert good.verdict == "proper" and good.rms_proper < 0.01 < good.rms_reflect
    mirrored = survey[:, [1, 0, 2]]
    bad = reflection_test(mirrored, tls)
    assert bad.verdict == "mirror" and bad.rms_reflect < 0.01 < bad.rms_proper
    # a plain mirror y → −y as well, and the reflection's own residual is the noise
    flip = survey * np.array([1.0, -1.0, 1.0])
    assert reflection_test(flip, tls).verdict == "mirror"
    assert reflection_test(survey, tls).rms_proper == pytest.approx(se3_fit(survey, tls).rms_m)


# ---------------------------------------------------------------- the SE3 fit


def test_se3_fit_has_no_ransac():
    """TH16: every point enters the fit (Umeyama without scale): one outlier moves the fit, and
    the clean points no longer fit exactly. A RANSAC fit (``align_correspondences`` above four
    points) would drop it and fit the others to 0."""
    tls = _nonplanar(7)
    T = _rigid(9)
    survey = T.inverse().apply(tls)
    exact = se3_fit(survey, tls)
    assert exact.max_m < 1e-6
    survey[3] += np.array([0.6, -0.4, 0.3])
    moved = se3_fit(survey, tls)
    clean = np.delete(moved.residual_m, 3)
    assert clean.min() > 1e-3, clean
    assert moved.residual_m[3] < np.linalg.norm([0.6, -0.4, 0.3])  # the fit leaned towards it
    with pytest.raises(ContractError, match="at least 3"):
        fit_se3(survey[:2], tls[:2])
    with pytest.raises(ContractError):
        fit_se3(survey, tls[:-1])


def test_loo_names_a_moved_control_tag_the_fit_hides():
    """TH16 (P10-T42 at library level): a control tag moved 0.15 m keeps an in-fit residual under
    0.10 m but its leave-one-out residual is over 0.10 m; the clean tags stay under."""
    tls = _nonplanar(8)
    T = _rigid(21)
    survey = T.inverse().apply(tls)
    survey[0] += T.inverse().apply_dirs([0.0, 0.0, 0.15])[0]
    fit = se3_fit(survey, tls)
    loo = loo_residuals(survey, tls)
    assert fit.residual_m[0] < MAX_LOO_M <= loo[0], (fit.residual_m, loo)
    assert loo[1:].max() < MAX_LOO_M, loo
    with pytest.raises(ContractError, match="at least 4"):
        loo_residuals(survey[:3], tls[:3])


def test_sim3_diagnostic_names_units_and_grid_scale():
    """TH16 / P10-T41: feet give |s − 1| ≈ 0.695, mm 0.999; an undeclared grid scale 0.9996
    gives about 400 ppm (accepted, recorded)."""
    tls = _nonplanar()
    T = _rigid(2)
    ground = T.inverse().apply(tls)
    c = ground.mean(axis=0)
    assert sim3_scale(ground, tls).deviation < 1e-9
    feet = c + (ground - c) / 0.3048
    assert sim3_scale(feet, tls).deviation == pytest.approx(1 - 0.3048, abs=1e-9)
    mm = c + (ground - c) * 1000.0
    assert sim3_scale(mm, tls).deviation > 0.99
    grid = c + (ground - c) * 0.9996
    dev = sim3_scale(grid, tls).deviation
    assert 3.5e-4 < dev < 4.5e-4 and dev <= sitefit.MAX_SCALE_DEVIATION


# ---------------------------------------------------------------- G1-M1a-datum (library part)


def _g1_scene():
    """70 m drift, 14 tags: 7 non-planar control (both walls, heights, one on the ceiling) and 7
    check; four corners of a 0.2 m tag each (TLS_GLOBAL)."""
    x = np.linspace(3, 67, 14)
    centres = []
    for i, xi in enumerate(x):
        if i % 7 == 3:
            centres.append((xi, 0.3, 4.0))
        else:
            centres.append((xi, 2.5 if i % 2 else -2.5, 0.9 + 0.17 * (i % 11)))
    centres = np.array(centres)
    h = 0.1
    corners = []
    for p in centres:
        if p[2] == 4.0:
            u, v = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
        else:
            u, v = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
        corners.append([p - u * h + v * h, p + u * h + v * h, p + u * h - v * h, p - u * h - v * h])
    control = np.arange(0, 14, 2)
    check = np.arange(1, 14, 2)
    return centres, np.array(corners), control, check


def _survey_ctr(corners):
    """The survey .ctr: the mean of both diagonal midpoints (§6.6)."""
    return ((corners[:, 0] + corners[:, 2]) / 2 + (corners[:, 1] + corners[:, 3]) / 2) / 2


def test_g1_m1a_datum_noiseless_and_rigid_invariance():
    """G1-M1a-datum (library): national-grid offset (~5e5 m), random azimuth.

    * Noise (survey corners 2 mm/axis, E57 .ctr 3 mm/axis), 20 seeds: rotation ≤ 4 mrad, the fit
      at the control centroid ≤ 15 mm, every control LOO < 0.10 m, the reflection test negative.
    * Noiseless: T within 1e-6 m at every tag point.
    * Rigid invariance: a sensor's check-tag error computed in TLS_GLOBAL equals the one computed
      in the survey frame within 1e-6 m.
    """
    centres, corners, control, check = _g1_scene()
    worst_rot = worst_ctr = 0.0
    for seed in range(20):
        rng = np.random.default_rng(1000 + seed)
        T_true = SE3(
            rot_z(float(rng.uniform(0, 360))),
            np.array([rng.uniform(4.5e5, 5.5e5), rng.uniform(4.5e5, 5.5e5), rng.uniform(50, 150)]),
        ).inverse()  # tls ← survey: the survey frame sits at the national-grid offset
        survey_corners = T_true.inverse().apply(corners.reshape(-1, 3)).reshape(corners.shape)
        survey_corners += rng.normal(0, 0.002, survey_corners.shape)
        P = _survey_ctr(survey_corners)
        Q = centres + rng.normal(0, 0.003, centres.shape)
        fit = se3_fit(P[control], Q[control])
        rot = rotation_angle_rad(fit.T.R, T_true.R)
        c = P[control].mean(axis=0)
        at_ctr = float(np.linalg.norm(fit.T.apply(c) - T_true.apply(c)))
        worst_rot, worst_ctr = max(worst_rot, rot), max(worst_ctr, at_ctr)
        assert rot <= 4e-3, (seed, rot)
        assert at_ctr <= 0.015, (seed, at_ctr)
        assert loo_residuals(P[control], Q[control]).max() < MAX_LOO_M
        assert reflection_test(P[control], Q[control]).verdict == "proper"
    assert worst_rot < 4e-3 and worst_ctr < 0.015

    # noiseless: the fit is the truth at every tag point
    T_true = _rigid(77).inverse()
    survey_corners = T_true.inverse().apply(corners.reshape(-1, 3))
    P = _survey_ctr(survey_corners.reshape(corners.shape))
    fit = se3_fit(P[control], centres[control])
    every = np.vstack([survey_corners, P])
    assert np.abs(fit.T.apply(every) - T_true.apply(every)).max() <= 1e-6

    # rigid invariance of a sensor's check error (TLS_GLOBAL vs survey frame)
    rng = np.random.default_rng(5)
    sensor_tls = centres[check] + rng.normal(0, 0.05, (len(check), 3))
    datum_check_tls = fit.T.apply(P[check])
    err_tls = np.linalg.norm(sensor_tls - datum_check_tls, axis=1)
    err_survey = np.linalg.norm(fit.T.inverse().apply(sensor_tls) - P[check], axis=1)
    assert np.abs(err_tls - err_survey).max() <= 1e-6


def test_rotation_angle_is_the_angle_between_rotations():
    assert rotation_angle_rad(rot_z(10.0), rot_z(10.0)) == pytest.approx(0.0, abs=1e-12)
    assert rotation_angle_rad(rot_z(0.3), np.eye(3)) == pytest.approx(math.radians(0.3))
