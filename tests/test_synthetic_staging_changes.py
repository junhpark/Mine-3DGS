"""Phase 7 §10 generator extension: ``StagingSpec.wall_changes`` and ``StagingResult.known_change``.

Three things are pinned here (docs/PHASE7_CONTRACT.md §10 "생성기 확장"):

* with the default ``wall_changes=()`` the generator writes the same points and the same scan PLY
  bytes as before the extension. The expected values are recomputed in this file from the
  pre-extension expressions, copied below, and a PLY written from them; commit-dependent JSON
  (``ProvenanceRecord``) is not compared;
* a patch moves exactly the points whose drawn chainage and angle fall in it, to radius
  ``r + Δr`` in the (y, z) plane of the centerline frame, and leaves every other point's bytes
  alone; the section cutter sees the patch on the bins ``known_change`` says it covers;
* ``known_change`` carries the contract's continuous truth and the n-gon discrete truth that
  ``polygon_area`` gives for the bin radii.

Tolerances are derived in the test that uses them. ``U`` is the float64 unit roundoff 2^-53, so a
correctly rounded operation on a value ``v`` errs by at most ``U·|v|``; for ``v`` in
``[2^k, 2^(k+1))`` that is at most half an ulp, ``2^(k-53)``.
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np
import pytest
from minegs.core.centerline import Centerline
from minegs.core.pointcloud import PointCloud, write_ply
from minegs.core.synthetic_staging import (
    FULL_TURN,
    KnownChange,
    StagingSpec,
    WallChange,
    generate_staging,
    make_centerline,
    sample_wall,
)
from minegs.eval.sections.sections import extract_sections, polygon_area
from minegs.ingest.e57.models import scan_id_for

U = 2.0**-53

#: The section cutter's 72 angle-bin edges, the way ``extract_sections`` builds them.
EDGES_72 = np.linspace(0, 2 * np.pi, 73)


# ------------------------------------------------------------------- pre-extension expressions
# Copied from minegs/core/synthetic_staging.py as it stood before Phase 7 C3 (make_centerline,
# wall_colour, sample_wall, the station loop of generate_staging). They are the regression's
# reference and must not be edited to follow the module.


def _pre_extension_centerline(spec: StagingSpec, step_m: float = 1.0) -> Centerline:
    n = int(spec.length_m / step_m) + 1
    s = np.arange(n) * step_m
    heading = np.radians(spec.curvature_deg_per_m) * s
    x = np.concatenate([[0.0], np.cumsum(np.cos(heading[:-1]) * step_m)])
    y = np.concatenate([[0.0], np.cumsum(np.sin(heading[:-1]) * step_m)])
    z = spec.grade * s
    source_offset = np.array([420150.0, 3961420.0, 85.0])
    return Centerline(np.column_stack([x, y, z]) + source_offset, "SOURCE", "design")


def _pre_extension_wall(cl: Centerline, spec: StagingSpec) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(spec.seed)  # sample_wall is the generator's first draw
    n = int(spec.length_m * spec.points_per_m)
    s = rng.uniform(cl.s_start, cl.s_end, n)
    theta = rng.uniform(0, 2 * np.pi, n)
    R, origin = cl.frames_at(s)
    local = np.column_stack(
        [np.zeros(n), spec.radius_m * np.cos(theta), spec.radius_m * np.sin(theta)]
    )
    pts = origin + np.einsum("nij,nj->ni", R, local)
    pts += rng.normal(0, spec.noise_m, pts.shape)
    return pts, s


def _pre_extension_colour(xyz_source: np.ndarray) -> np.ndarray:
    p = np.asarray(xyz_source, dtype=np.float64) - np.array([420150.0, 3961420.0, 85.0])
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    r = 128 + 100 * np.sin(0.9 * x + 0.3 * z)
    g = 128 + 100 * np.sin(1.3 * y + 0.7 + 0.2 * x)
    b = 128 + 100 * np.cos(0.6 * z + 1.1 * x - 0.4 * y)
    return np.clip(np.column_stack([r, g, b]), 0, 255).astype(np.uint8)


# ------------------------------------------------------------------- default: byte regression


@pytest.mark.parametrize(
    "spec",
    [
        # the spec of the session staging fixtures and the Phase 7 epoch pair (tests/conftest.py,
        # tests/change_pair_epochs.py), seed 0: curved, graded, with noise
        StagingSpec(length_m=60.0, station_spacing_m=12.0, points_per_m=3000, image_size=64),
        StagingSpec(
            length_m=30.0,
            station_spacing_m=10.0,
            points_per_m=1500,
            image_size=16,
            image_mode="spherical",
            seed=1,
        ),
    ],
    ids=["fixture_spec_seed0", "spherical_seed1"],
)
def test_default_wall_changes_keep_points_and_scan_ply_bytes(tmp_path, spec):
    assert spec.wall_changes == ()
    res = generate_staging(tmp_path / "tree", spec)

    cl = _pre_extension_centerline(spec)
    assert res.centerline_source.vertices.tobytes() == cl.vertices.tobytes()
    pts, s = _pre_extension_wall(cl, spec)
    rgb = _pre_extension_colour(pts)
    assert res.points_source.xyz.tobytes() == pts.tobytes()
    assert res.point_chainage.tobytes() == s.tobytes()
    assert res.points_source.rgb is not None
    assert res.points_source.rgb.tobytes() == rgb.tobytes()
    assert res.known_change == ()

    station_s = np.arange(spec.station_spacing_m / 2, spec.length_m, spec.station_spacing_m)
    reach = spec.station_spacing_m
    written = sorted(p.name for p in (res.staging_dir / "scans").glob("*.ply"))
    assert written == sorted(f"{scan_id_for(si)}.ply" for si in range(len(station_s)))
    for si, s0 in enumerate(station_s):
        near = np.abs(s - s0) <= reach
        expected = write_ply(
            PointCloud(pts[near], rgb[near], frame="SOURCE"),
            tmp_path / "expected" / f"{scan_id_for(si)}.ply",
            xyz_dtype="f8",
        )
        got = res.staging_dir / "scans" / f"{scan_id_for(si)}.ply"
        assert got.read_bytes() == expected.read_bytes(), got.name


def test_the_default_spec_points_match_the_pre_extension_expressions():
    """``StagingSpec()`` itself (90 m, 6000 points/m): the sampler alone, no tree written."""
    spec = StagingSpec()
    cl = make_centerline(spec)
    assert cl.vertices.tobytes() == _pre_extension_centerline(spec).vertices.tobytes()
    pts, s = sample_wall(cl, spec, np.random.default_rng(spec.seed))
    pts_ref, s_ref = _pre_extension_wall(cl, spec)
    assert pts.tobytes() == pts_ref.tobytes()
    assert s.tobytes() == s_ref.tobytes()


# ------------------------------------------------------------------- patches move their points


def test_a_patch_moves_exactly_its_points_and_nothing_else():
    """Curved, graded centerline, noise 0: one full-circle patch and one sector patch."""
    full = WallChange(4.5, 9.5, 0.0, FULL_TURN, 0.25)
    sector = WallChange(15.5, 21.5, float(EDGES_72[9]), float(EDGES_72[27]), -0.125)
    base = StagingSpec(length_m=30.0, points_per_m=2000, noise_m=0.0, seed=5)
    patched = dataclasses.replace(base, wall_changes=(full, sector))
    cl = make_centerline(base)
    r = base.radius_m

    pts0, s0 = sample_wall(cl, base, np.random.default_rng(base.seed))
    pts1, s1 = sample_wall(cl, patched, np.random.default_rng(base.seed))
    assert s1.tobytes() == s0.tobytes()  # the draws are the same draws

    # The test's own copy of the draws, to know each point's chainage and angle.
    rng = np.random.default_rng(base.seed)
    n = int(base.length_m * base.points_per_m)
    s = rng.uniform(cl.s_start, cl.s_end, n)
    theta = rng.uniform(0, 2 * np.pi, n)
    assert s.tobytes() == s0.tobytes()

    def in_patch(wc: WallChange) -> np.ndarray:
        return (wc.s_lo <= s) & (s < wc.s_hi) & (wc.theta_lo <= theta) & (theta < wc.theta_hi)

    m_full, m_sector = in_patch(full), in_patch(sector)
    assert m_full.any() and m_sector.any() and not (m_full & m_sector).any()
    outside = ~(m_full | m_sector)
    assert outside.any()

    # Outside both patches: the unpatched bytes.
    assert pts1[outside].tobytes() == pts0[outside].tobytes()
    # Everywhere: the same expression with radius r + Δr on the patched points, byte for byte.
    radius = np.full(n, r)
    radius[m_full] = r + full.delta_r_m
    radius[m_sector] = r + sector.delta_r_m
    R, origin = cl.frames_at(s)
    local = np.column_stack([np.zeros(n), radius * np.cos(theta), radius * np.sin(theta)])
    assert pts1.tobytes() == (origin + np.einsum("nij,nj->ni", R, local)).tobytes()

    # Geometry, independent of that expression: back in the frame at each point's chainage the
    # point sits in the section plane at radius r + Δr (inside) or r (outside), at angle θ
    # measured from +y towards +z.
    # Tolerance: the generator rounds origin + R·local once per coordinate, at the coordinate's
    # magnitude: |x| < 2^19 (420150 + 30 m), so ≤ 2^-35 m; 2^21 ≤ |y| < 2^22 (3961420 m), so
    # ≤ 2^-32 m; 64 ≤ |z| < 128, so ≤ 2^-47 m. p − origin is then exact (Sterbenz: both within a
    # factor 2 of each other, same sign). R·local, cos/sin, the test's own Rᵀ·d and hypot, and R
    # being orthonormal only to a few ulp add O(20·U·2.75 m) ≈ 6e-15 m, below the 2^-46 m
    # (1.4e-14 m) term. The norm of the error is at most the sum of its components.
    tol_r = 2.0**-35 + 2.0**-32 + 2.0**-47 + 2.0**-46
    d = pts1 - origin
    back = np.einsum("nji,nj->ni", R, d)  # Rᵀ·d
    rho = np.hypot(back[:, 1], back[:, 2])
    assert np.max(np.abs(back[:, 0])) <= tol_r
    assert np.max(np.abs(rho[m_full] - (r + full.delta_r_m))) <= tol_r
    assert np.max(np.abs(rho[m_sector] - (r + sector.delta_r_m))) <= tol_r
    assert np.max(np.abs(rho[outside] - r)) <= tol_r
    # Angle: a position error e perpendicular to the radius turns the angle by at most e/ρ; the
    # smallest radius is r − 0.125 m. arctan2 and the wrap add a few ulp of a value below 8
    # (ulp 2^-50), covered by 2^-46.
    tol_theta = tol_r / (r + sector.delta_r_m) + 2.0**-46
    ang = np.arctan2(back[:, 2], back[:, 1])
    wrapped = np.mod(ang - theta + np.pi, 2 * np.pi) - np.pi
    assert np.max(np.abs(wrapped)) <= tol_theta


def test_the_cutter_sees_the_patch_on_the_bins_known_change_says(tmp_path):
    """Straight, level centerline, noise 0, 72 bins: the cutter's per-bin radii and areas.

    This is where the θ origin is proven shared: a rotated or mirrored origin would put the
    sector's radius on other bins (its area alone would not show a whole-bin rotation).
    """
    sector_lo, sector_hi = float(EDGES_72[9]), float(EDGES_72[27])  # bins 9..26
    full = WallChange(3.5, 6.5, 0.0, FULL_TURN, 0.25)
    sector = WallChange(11.5, 14.5, sector_lo, sector_hi, -0.125)
    spec = StagingSpec(
        length_m=20.0,
        curvature_deg_per_m=0.0,
        grade=0.0,
        noise_m=0.0,
        points_per_m=12000,
        station_spacing_m=10.0,
        image_size=8,
        seed=2,
        wall_changes=(full, sector),
    )
    res = generate_staging(tmp_path / "tree", spec)
    r = spec.radius_m
    assert res.known_change == (KnownChange(full, r), KnownChange(sector, r))
    kc_full, kc_sector = res.known_change

    n = 72
    ser = extract_sections(
        res.points_source.xyz,
        res.centerline_source,
        interval_m=1.0,
        thickness_m=0.2,
        angle_bins=n,
        start_m=2.0,
        end_m=16.0,
    )
    centres = 0.5 * (EDGES_72[:-1] + EDGES_72[1:])
    sector_bins = (centres >= sector_lo) & (centres < sector_hi)
    assert np.flatnonzero(sector_bins).tolist() == list(range(9, 27))
    base_area = polygon_area(np.full(n, r), centres)

    # Radius tolerance. The frame here is exactly the identity (tangent (1,0,0) from integer
    # vertices, y = up × t = (0,1,0), z = (0,0,1)), the station origin is (420150 + s, 3961420,
    # 85) exactly, and the cutter's p·R − t is exact (Sterbenz). So the cut radius errs only by
    # the generator's rounding of y (2^21 ≤ |y| < 2^22: ≤ 2^-32 m) and z (64 ≤ |z| < 128:
    # ≤ 2^-47 m), plus cos/sin/products/hypot, O(8·U·2.75 m) < 1e-14 m, under the 2^-46 m term.
    # A bin's median of values inside that band stays inside it (the averaging of two middle
    # values adds ≤ 2^-52 m, inside the slack between 1e-14 and 2^-46).
    tol_r = 2.0**-32 + 2.0**-46
    # Area tolerance. polygon_area is 1-Lipschitz-like in the radii: |∂A/∂ρ_k| =
    # ½·sin(2π/n)·(ρ_{k-1} + ρ_{k+1}) ≤ sin(2π/n)·ρmax, so n bins move A by ≤ 2π·ρmax·tol_r
    # (n·sin(2π/n) ≤ 2π). Evaluating polygon_area in float64: two n-term dot products of terms
    # ≤ ρmax², each off by ≤ n·U·n·ρmax² (summation) + 4·n·U·ρmax² (cos, sin, products), and
    # this test calls it on two inputs whose errors need not cancel. The closed form behind
    # discrete_area_m2 is a handful of roundings of values ≤ n·ρmax², ≤ 8·n·U·ρmax².
    rho_max = r + full.delta_r_m
    tol_area = (
        2 * np.pi * rho_max * tol_r
        + 2 * (2 * n * n + 8 * n) * U * rho_max**2
        + 8 * n * U * rho_max**2
    )

    patched = {"full": 0, "sector": 0}
    for sec in ser.sections:
        assert sec.valid and sec.empty_bins == 0, sec.chainage_m
        radii = np.array(sec.radii_m, dtype=np.float64)
        if full.s_lo <= sec.chainage_m < full.s_hi:
            expected, truth = np.full(n, r + full.delta_r_m), kc_full.discrete_area_m2(n)
            patched["full"] += 1
        elif sector.s_lo <= sec.chainage_m < sector.s_hi:
            expected = np.where(sector_bins, r + sector.delta_r_m, r)
            truth = kc_sector.discrete_area_m2(n)
            patched["sector"] += 1
        else:
            expected, truth = np.full(n, r), 0.0
        assert np.max(np.abs(radii - expected)) <= tol_r, sec.chainage_m
        assert sec.area_m2 is not None
        assert abs((sec.area_m2 - base_area) - truth) <= tol_area, sec.chainage_m
    assert patched == {"full": 3, "sector": 3}  # stations 4, 5, 6 and 12, 13, 14


# ------------------------------------------------------------------- known_change formulas


def test_known_change_continuous_truth_is_the_contract_formula():
    """r = 2.5, Δr = 0.25, L = 6: every operand is dyadic, so (r+Δr)² − r² = 1.3125 exactly."""
    r = 2.5
    full = KnownChange(WallChange(34.5, 40.5, 0.0, FULL_TURN, 0.25), r)
    assert full.change.full_circle and full.length_m == 6.0
    # π((r+Δr)²−r²)(s_hi−s_lo), left to right: the only roundings are the two products with π,
    # and FULL_TURN/2 is exactly np.pi (halving is exact), so the two sides agree bit for bit.
    assert full.continuous_area_m2 == math.pi * (2.75**2 - 2.5**2)
    assert full.continuous_volume_m3 == math.pi * (2.75**2 - 2.5**2) * (40.5 - 34.5)

    # Sector with dyadic bounds: ((θ_hi−θ_lo)/2)((r+Δr)²−r²)(s_hi−s_lo) = 0.75·1.3125·6, exact.
    sector = KnownChange(WallChange(34.5, 40.5, 0.5, 2.0, 0.25), r)
    assert not sector.change.full_circle
    assert sector.continuous_area_m2 == 0.984375
    assert sector.continuous_volume_m3 == 5.90625
    # Inward: r + Δr = 2, (r+Δr)² − r² = −2.25, 0.75·(−2.25)·6 = −10.125, exact.
    inward = KnownChange(WallChange(34.5, 40.5, 0.5, 2.0, -0.5), r)
    assert inward.continuous_volume_m3 == -10.125


def test_known_change_full_circle_discrete_factor_is_the_inscribed_polygon_ratio():
    kc = KnownChange(WallChange(34.5, 40.5, 0.0, FULL_TURN, 0.25), 2.5)
    for n in (3, 8, 72, 180):
        assert kc.on_bin_boundaries(n)
    ratio = kc.discrete_area_m2(72) / kc.continuous_area_m2
    # (n/2π)·sin(2π/n) at n = 72: the contract's probe value, to its six decimals.
    assert round(ratio, 6) == 0.998731
    # Both are (n/2π)·sin(2π/n) up to a few roundings of values near 1 (≤ 8·U).
    assert abs(ratio - 72 / (2 * math.pi) * math.sin(2 * math.pi / 72)) <= 8 * U
    assert kc.discrete_volume_m3(72) == kc.discrete_area_m2(72) * 6.0


@pytest.mark.parametrize(
    ("n", "k_lo", "k_hi", "delta_r"),
    [
        (72, 0, 72, 0.25),  # full circle
        (72, 9, 27, -0.125),  # quarter-ish sector, inward
        (72, 0, 1, 0.25),  # one bin at θ = 0
        (72, 71, 72, 0.25),  # one bin ending at 2π (not the full circle)
        (72, 1, 72, 0.3),  # all bins but the first
        (72, 0, 71, 0.3),  # all bins but the last
        (180, 45, 90, 0.2),  # extract_sections' default bin count
        (8, 2, 5, 0.5),
        (3, 0, 3, 0.5),  # a triangle, full circle
        (3, 1, 2, -1.0),
    ],
)
def test_known_change_discrete_truth_is_polygon_area_of_the_bin_radii(n, k_lo, k_hi, delta_r):
    r = 2.5
    edges = np.linspace(0, 2 * np.pi, n + 1)
    kc = KnownChange(WallChange(10.5, 13.5, float(edges[k_lo]), float(edges[k_hi]), delta_r), r)
    assert kc.on_bin_boundaries(n)
    assert kc.change.full_circle == (k_lo == 0 and k_hi == n)

    # The bin radii as the cutter would see them: r + Δr on the bins whose centre (polygon_area's
    # vertex angle) lies in [θ_lo, θ_hi), r elsewhere.
    centres = 0.5 * (edges[:-1] + edges[1:])
    covered = (centres >= edges[k_lo]) & (centres < edges[k_hi])
    assert int(covered.sum()) == k_hi - k_lo
    radii = np.where(covered, r + delta_r, r)
    expected = polygon_area(radii, centres) - polygon_area(np.full(n, r), centres)
    # Tolerance: each polygon_area call is two n-term dot products of terms ≤ ρmax², off by
    # ≤ n·U·n·ρmax² (summation) + 4·n·U·ρmax² (cos, sin, products); there are two calls. The
    # closed form is a handful of roundings of values ≤ n·ρmax², ≤ 8·n·U·ρmax².
    rho_max = max(r, r + delta_r)
    tol = 2 * (2 * n * n + 8 * n) * U * rho_max**2 + 8 * n * U * rho_max**2
    assert abs(kc.discrete_area_m2(n) - expected) <= tol
    assert kc.discrete_volume_m3(n) == kc.discrete_area_m2(n) * 3.0  # L = 13.5 − 10.5, exact


def test_a_sector_off_the_bin_boundaries_has_no_discrete_truth():
    kc = KnownChange(WallChange(34.5, 40.5, 0.5, 2.0, 0.25), 2.5)
    assert not kc.on_bin_boundaries(72)
    with pytest.raises(ValueError, match="bin boundaries"):
        kc.discrete_area_m2(72)
    with pytest.raises(ValueError, match="bin boundaries"):
        kc.discrete_volume_m3(72)
    # One bound on an edge is not enough.
    half = KnownChange(WallChange(34.5, 40.5, float(EDGES_72[9]), 2.0, 0.25), 2.5)
    assert not half.on_bin_boundaries(72)
    with pytest.raises(ValueError, match="bin boundaries"):
        half.discrete_area_m2(72)
    # The same sector is on the edges of 72 bins and not of 70: the truth is per bin count.
    on72 = KnownChange(WallChange(34.5, 40.5, float(EDGES_72[9]), float(EDGES_72[27]), 0.25), 2.5)
    assert on72.on_bin_boundaries(72) and not on72.on_bin_boundaries(70)
    with pytest.raises(ValueError, match="bin boundaries"):
        on72.discrete_area_m2(70)


@pytest.mark.parametrize("bins", [2, 0, -72, True, 72.0, "72", None])
def test_discrete_truth_refuses_a_bin_count_that_is_not_a_polygon(bins):
    kc = KnownChange(WallChange(34.5, 40.5, 0.0, FULL_TURN, 0.25), 2.5)
    with pytest.raises(ValueError, match="angle_bins"):
        kc.discrete_area_m2(bins)
    with pytest.raises(ValueError, match="angle_bins"):
        kc.on_bin_boundaries(bins)


# ------------------------------------------------------------------- input validation


@pytest.mark.parametrize(
    "args",
    [
        (5.0, 5.0, 0.0, FULL_TURN, 0.1),  # s_lo == s_hi
        (6.0, 5.0, 0.0, FULL_TURN, 0.1),  # reversed chainage
        (math.nan, 5.0, 0.0, FULL_TURN, 0.1),
        (1.0, math.inf, 0.0, FULL_TURN, 0.1),
        (1.0, 5.0, math.nan, FULL_TURN, 0.1),
        (1.0, 5.0, 0.0, math.inf, 0.1),
        (1.0, 5.0, 0.0, FULL_TURN, math.nan),
        (1.0, 5.0, 0.0, FULL_TURN, -math.inf),
        (1.0, 5.0, -0.1, 1.0, 0.1),  # θ below 0
        (1.0, 5.0, 1.0, 7.0, 0.1),  # θ past 2π
        (1.0, 5.0, 0.0, float(np.nextafter(FULL_TURN, 7.0)), 0.1),
        (1.0, 5.0, 1.0, 1.0, 0.1),  # empty θ range
        (1.0, 5.0, 2.0, 1.0, 0.1),  # reversed θ range
        (True, 5.0, 0.0, FULL_TURN, 0.1),
        (1.0, 5.0, 0.0, FULL_TURN, "0.1"),
        (1.0, None, 0.0, FULL_TURN, 0.1),
    ],
)
def test_wall_change_refuses_insane_input(args):
    with pytest.raises(ValueError, match="WallChange"):
        WallChange(*args)


def test_wall_change_takes_real_numbers_as_float_and_is_frozen():
    wc = WallChange(np.float64(1.5), 3, 0, FULL_TURN, np.float32(0.25))
    assert (wc.s_lo, wc.s_hi, wc.theta_lo, wc.theta_hi, wc.delta_r_m) == (
        1.5,
        3.0,
        0.0,
        FULL_TURN,
        0.25,
    )
    assert all(type(v) is float for v in dataclasses.astuple(wc))
    assert wc.full_circle
    with pytest.raises(dataclasses.FrozenInstanceError):
        wc.delta_r_m = 1.0  # type: ignore[misc]


def test_known_change_refuses_a_radius_that_is_not_positive():
    with pytest.raises(ValueError, match="positive radius"):
        KnownChange(WallChange(1.0, 2.0, 0.0, FULL_TURN, -2.5), 2.5)
    with pytest.raises(ValueError, match="positive radius"):
        KnownChange(WallChange(1.0, 2.0, 0.0, FULL_TURN, 0.1), 0.0)
    with pytest.raises(ValueError, match="radius_m"):
        KnownChange(WallChange(1.0, 2.0, 0.0, FULL_TURN, 0.1), math.nan)
    with pytest.raises(ValueError, match="WallChange"):
        KnownChange((1.0, 2.0, 0.0, FULL_TURN, 0.1), 2.5)  # type: ignore[arg-type]


#: Small and fast; straight and level, so the centerline's chainage is exactly [0, 12] m.
_TINY = {
    "length_m": 12.0,
    "curvature_deg_per_m": 0.0,
    "grade": 0.0,
    "points_per_m": 200,
    "station_spacing_m": 6.0,
    "image_size": 8,
}


@pytest.mark.parametrize(
    ("wall_changes", "match"),
    [
        ((WallChange(1.0, 2.0, 0.0, FULL_TURN, -2.5),), "positive radius"),
        ((WallChange(1.0, 2.0, 0.0, FULL_TURN, -3.0),), "positive radius"),
        ((WallChange(-1.0, 2.0, 0.0, FULL_TURN, 0.1),), "outside the centerline"),
        ((WallChange(10.0, 12.5, 0.0, FULL_TURN, 0.1),), "outside the centerline"),
        (
            (WallChange(1.0, 4.0, 0.0, FULL_TURN, 0.1), WallChange(3.0, 5.0, 1.0, 2.0, 0.2)),
            "overlap",
        ),
        (
            (WallChange(1.0, 4.0, 1.0, 2.5, 0.1), WallChange(3.0, 5.0, 2.0, 3.0, 0.2)),
            "overlap",
        ),
        (
            (
                WallChange(1.0, 4.0, float(EDGES_72[9]), float(EDGES_72[27]), 0.1),
                WallChange(3.0, 5.0, float(EDGES_72[27]), float(EDGES_72[36]), 0.2),
            ),
            "meet at a θ bound",
        ),
        (
            (
                WallChange(1.0, 4.0, float(EDGES_72[60]), FULL_TURN, 0.1),
                WallChange(2.0, 3.0, 0.0, float(EDGES_72[5]), -0.2),
            ),
            "meet at a θ bound",
        ),
        (((1.0, 2.0, 0.0, FULL_TURN, 0.1),), "not a WallChange"),
        (WallChange(1.0, 2.0, 0.0, FULL_TURN, 0.1), "must be a tuple"),
    ],
    ids=[
        "radius_zero",
        "radius_negative",
        "before_start",
        "past_end",
        "overlap_full_circle",
        "overlap_sectors",
        "touching_theta",
        "touching_across_zero",
        "not_a_wall_change",
        "not_a_tuple",
    ],
)
def test_a_bad_patch_is_refused_before_anything_is_written(tmp_path, wall_changes, match):
    spec = StagingSpec(**_TINY, wall_changes=wall_changes)
    with pytest.raises(ValueError, match=match):
        generate_staging(tmp_path / "tree", spec)
    assert not (tmp_path / "tree").exists()
    with pytest.raises(ValueError, match=match):
        sample_wall(make_centerline(spec), spec, np.random.default_rng(0))


def test_a_sector_across_theta_zero_is_refused_and_the_refusal_does_not_offer_two_patches(
    tmp_path,
):
    """A side-wall sector centred on θ = 0 (+y) cannot be given in either form. As one patch its
    bounds leave ``0 <= theta_lo < theta_hi <= 2π``; split at θ = 0, its two patches cover the
    same chainage and meet at the 2π/0 bound, which ``_checked_wall_changes`` refuses (their n-gon
    truths would not add up). So the first refusal must not point at the second form."""
    lo, hi = float(EDGES_72[63]), float(EDGES_72[9])  # 7π/4 .. π/4 through θ = 0
    with pytest.raises(ValueError, match="across θ = 0 is not supported") as exc:
        WallChange(1.0, 5.0, lo, hi, 0.1)
    assert "is two patches" not in str(exc.value)
    split = (WallChange(1.0, 5.0, lo, FULL_TURN, 0.1), WallChange(1.0, 5.0, 0.0, hi, 0.1))
    spec = StagingSpec(**_TINY, wall_changes=split)
    with pytest.raises(ValueError, match="meet at a θ bound"):
        generate_staging(tmp_path / "tree", spec)
    assert not (tmp_path / "tree").exists()


def test_patches_that_only_meet_in_chainage_or_keep_a_gap_in_angle_are_accepted(tmp_path):
    wall_changes = (
        WallChange(1.5, 4.5, 0.0, FULL_TURN, 0.2),
        WallChange(4.5, 7.5, 0.0, FULL_TURN, -0.1),  # meets the first at s = 4.5 only
        WallChange(8.5, 11.5, float(EDGES_72[9]), float(EDGES_72[27]), 0.3),
        WallChange(8.5, 11.5, float(EDGES_72[28]), float(EDGES_72[36]), -0.2),  # one bin apart
        # meets the third at θ = EDGES_72[27] but only where its chainage ends (s = 11.5)
        WallChange(11.5, 12.0, float(EDGES_72[27]), float(EDGES_72[28]), 0.1),
    )
    spec = StagingSpec(**_TINY, wall_changes=wall_changes)
    res = generate_staging(tmp_path / "tree", spec)
    assert res.known_change == tuple(KnownChange(wc, spec.radius_m) for wc in wall_changes)
    assert res.spec.wall_changes == wall_changes
