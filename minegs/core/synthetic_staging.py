"""Synthetic Phase 0B.3 staging tree — the G1 fixture for Phase 0C (§35).

Where ``minegs.core.synthetic`` writes a finished *dataset*, this writes what the E57
extractor would have written for a synthetic survey: registered SOURCE-frame scans with RGB,
their poses, embedded-style images with E57 pinhole (or spherical) metadata, and the three
0B artifacts through their real pydantic contracts. The dataset builder then has to earn
every frame and camera conversion the same way it would on a real tree.

The scene is honest about the things the Golden Gate must catch: the E57 image frame is
related to the COLMAP camera by a *known* axis convention (``spec.R_e57cam_from_cam``,
Matterport-like by default), image names carry a cube-face number that means nothing, and
the wall colour varies asymmetrically in every axis so a wrong rotation projects points onto
pixels of the wrong colour.

A known change (Phase 7, ``docs/PHASE7_CONTRACT.md`` §10) goes in through
``StagingSpec.wall_changes``: each ``WallChange`` moves the wall points of one chainage × angle
patch to radius ``radius_m + delta_r_m`` at the point where ``sample_wall`` sets the radius, and
``StagingResult.known_change`` carries the truth of every patch. The random draws are the same
draws in the same order either way, so with the default ``wall_changes=()`` the points and the
scan PLY files are byte for byte what this generator wrote before the patches existed.
"""

from __future__ import annotations

import hashlib
import math
import numbers
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import numpy as np
from PIL import Image as PILImage

from minegs.core.centerline import Centerline
from minegs.core.frames import SE3, rotmat_to_quat
from minegs.core.pointcloud import PointCloud, write_ply
from minegs.core.provenance import ProvenanceRecord, SourceAsset, git_commit, sha256_file
from minegs.core.provenance import tool_versions as _tool_versions
from minegs.ingest.common import colmap_io
from minegs.ingest.common.geometry import PanoConvention, dirs_to_equirect_uv
from minegs.ingest.e57.extract import E57ExtractionManifest, ImageOutput, ScanOutput
from minegs.ingest.e57.images import ImageAsset, image_id_for
from minegs.ingest.e57.mapping import MappingRecord, PanoMappingReport
from minegs.ingest.e57.models import (
    E57FileInfo,
    E57Inventory,
    E57ScanInventory,
    ImageSummary,
    StationCandidate,
    make_scan_pose,
    scan_id_for,
    station_id_for,
)

#: The SOURCE frame carries a survey-scale offset on purpose (float32-hostile, §3).
SOURCE_OFFSET = np.array([420150.0, 3961420.0, 85.0])

#: Matterport-like convention (PR #3 evidence): camera x = E57 +X, y = −Y, z = −Z.
MATTERPORT_LIKE = ((1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))

ImageMode = Literal["pinhole_cube", "spherical"]

#: One full turn of the section angle: the bound the sampler draws θ below
#: (``rng.uniform(0, 2 * np.pi)``) and the last bin edge of the section cutter.
FULL_TURN = 2 * np.pi


@dataclass(frozen=True)
class WallChange:
    """A known wall displacement over one chainage × angle patch (Phase 7 §10).

    A wall point whose drawn chainage ``s`` and drawn angle ``θ`` satisfy
    ``s_lo <= s < s_hi`` and ``theta_lo <= θ < theta_hi`` is placed at radius
    ``radius_m + delta_r_m``; every other point keeps ``radius_m`` and its bytes. A positive
    ``delta_r_m`` moves the wall outward (excavation), a negative one inward (convergence).
    ``theta_lo = 0`` and ``theta_hi = FULL_TURN`` is the full circle; anything narrower is a
    sector. Both ranges are half-open, so two patches that meet at a bound never claim the same
    point.

    ``s`` is chainage on ``make_centerline(spec)`` (arc length in metres from its first vertex,
    the same chainage the sampler draws and the section cutter projects onto).

    **θ origin.** θ is the angle in the (y, z) plane of the centerline frame whose columns are
    ``[t, y, z]``: ``t`` the tangent, ``y = up × t`` (horizontal, to the left looking towards
    increasing chainage), ``z = t × y`` (up). The generator builds that frame with
    ``Centerline.frames_at`` at each point's chainage; the section cutter
    (``eval/sections/sections.py``) builds the same frame with its scalar form
    ``Centerline.frame_at`` at the station. θ = 0 is +y, θ = π/2 is +z (the crown), θ = π is −y,
    θ = 3π/2 the floor: θ = ``arctan2(z, y)`` mod 2π, the angle the cutter bins (bin ``k`` of
    ``n`` starts at the edge ``np.linspace(0, 2π, n + 1)[k]``). Sharing that origin is what lets
    a sector's bounds sit on the cutter's bin boundaries.

    Construction refuses non-finite or non-real values, ``s_lo >= s_hi`` and any θ range
    outside ``0 <= theta_lo < theta_hi <= FULL_TURN``. A sector across θ = 0 cannot be given:
    not as one patch (its bounds would leave that range), and not as two patches split at
    θ = 0 either, because two patches over the same chainage that meet at the 2π/0 bound are
    refused like any two that meet at a θ bound (below). What depends on the scene or on the
    other patches (``radius_m + delta_r_m > 0``, the patch inside the centerline's chainage, no
    two patches overlapping or, where their chainage overlaps, meeting at a θ bound) is checked
    when the patch is used (``_checked_wall_changes``).
    """

    s_lo: float
    s_hi: float
    theta_lo: float
    theta_hi: float
    delta_r_m: float

    def __post_init__(self) -> None:
        for name in ("s_lo", "s_hi", "theta_lo", "theta_hi", "delta_r_m"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, numbers.Real):
                raise ValueError(f"WallChange.{name} must be a real number, got {value!r}")
            value = float(value)
            if not math.isfinite(value):
                raise ValueError(f"WallChange.{name} must be finite, got {value!r}")
            object.__setattr__(self, name, value)
        if not self.s_lo < self.s_hi:
            raise ValueError(f"WallChange needs s_lo < s_hi, got [{self.s_lo}, {self.s_hi})")
        if not 0.0 <= self.theta_lo < self.theta_hi <= FULL_TURN:
            raise ValueError(
                f"WallChange needs 0 <= theta_lo < theta_hi <= 2π, got "
                f"[{self.theta_lo}, {self.theta_hi}); a sector across θ = 0 is not supported "
                "(split at θ = 0 its two patches would meet at the 2π/0 bound, which "
                "wall_changes refuses: their n-gon truths would not add up)"
            )

    @property
    def full_circle(self) -> bool:
        return self.theta_lo == 0.0 and self.theta_hi == FULL_TURN


@dataclass(frozen=True)
class KnownChange:
    """The truth one ``WallChange`` writes into a staging tree (Phase 7 §10).

    With ``r = radius_m``, ``Δr = change.delta_r_m``, ``φ = theta_hi − theta_lo`` and
    ``L = s_hi − s_lo``:

    * continuous truth: ``ΔA = (φ/2)((r+Δr)² − r²)`` at a station inside the patch and
      ``ΔV = ΔA·L``. For the full circle ``φ/2`` is π (``FULL_TURN / 2`` is exactly ``np.pi``),
      so ``ΔV = π((r+Δr)² − r²)L``.
    * n-gon discrete truth: what ``polygon_area`` (``eval/sections/sections.py``) gives for the
      bin radii — ``r+Δr`` on the bins the patch covers, ``r`` on the others — minus what it
      gives for ``r`` on every bin. ``polygon_area`` puts vertex ``k`` at the bin centre, so the
      polygon is ``½·sin(2π/n)·Σ_k ρ_k·ρ_{k+1}`` and the closed forms are
      ``ΔA_n = (n/2)·sin(2π/n)·((r+Δr)² − r²)`` for the full circle (the continuous ΔA times
      ``(n/2π)·sin(2π/n)``, 0.998731 at n = 72) and, for a sector over ``m`` bins,
      ``ΔA_n = ½·sin(2π/n)·((m − 1)((r+Δr)² − r²) + 2·r·Δr)`` (``m − 1`` polygon edges inside
      the patch, two edges from ``r+Δr`` to ``r``). ``ΔV_n = ΔA_n·L``, which is what the
      trapezoid integral gives when the patch bounds sit at station midpoints (§10 G1a).

    A sector is exact only when both θ bounds sit on the cutter's bin boundaries, i.e. equal an
    entry of ``np.linspace(0, 2π, n + 1)`` exactly; otherwise a bin is partly covered and its
    median radius depends on how the points fell. ``discrete_area_m2`` refuses that case rather
    than guess; ``on_bin_boundaries`` says whether it applies. The full circle always does.
    """

    change: WallChange
    radius_m: float

    def __post_init__(self) -> None:
        if not isinstance(self.change, WallChange):
            raise ValueError(f"KnownChange.change must be a WallChange, got {self.change!r}")
        r = self.radius_m
        if isinstance(r, bool) or not isinstance(r, numbers.Real) or not math.isfinite(r):
            raise ValueError(f"KnownChange.radius_m must be a finite real number, got {r!r}")
        object.__setattr__(self, "radius_m", float(r))
        if not self.radius_m > 0.0 or not self.radius_m + self.change.delta_r_m > 0.0:
            raise ValueError(
                f"wall radius {self.radius_m} m moved by {self.change.delta_r_m} m is not a "
                "positive radius"
            )

    @property
    def length_m(self) -> float:
        return self.change.s_hi - self.change.s_lo

    @property
    def continuous_area_m2(self) -> float:
        c, r = self.change, self.radius_m
        return ((c.theta_hi - c.theta_lo) / 2) * ((r + c.delta_r_m) ** 2 - r**2)

    @property
    def continuous_volume_m3(self) -> float:
        return self.continuous_area_m2 * self.length_m

    def on_bin_boundaries(self, angle_bins: int) -> bool:
        edges = _bin_edges(angle_bins)
        return bool(np.any(edges == self.change.theta_lo) and np.any(edges == self.change.theta_hi))

    def discrete_area_m2(self, angle_bins: int) -> float:
        c, r, n = self.change, self.radius_m, angle_bins
        edges = _bin_edges(n)
        lo = np.flatnonzero(edges == c.theta_lo)
        hi = np.flatnonzero(edges == c.theta_hi)
        if len(lo) == 0 or len(hi) == 0:
            raise ValueError(
                f"sector [{c.theta_lo}, {c.theta_hi}) does not sit on the bin boundaries of "
                f"{n} angle bins (np.linspace(0, 2π, {n + 1})); its n-gon truth would depend on "
                "how the points fell in the partly covered bins"
            )
        m = int(hi[0]) - int(lo[0])
        annulus = (r + c.delta_r_m) ** 2 - r**2
        if m == n:
            return (n / 2) * math.sin(FULL_TURN / n) * annulus
        return 0.5 * math.sin(FULL_TURN / n) * ((m - 1) * annulus + 2 * r * c.delta_r_m)

    def discrete_volume_m3(self, angle_bins: int) -> float:
        return self.discrete_area_m2(angle_bins) * self.length_m


def _bin_edges(angle_bins: int) -> np.ndarray:
    """The section cutter's angle-bin edges (``eval/sections/sections.py``, ``extract_sections``)."""
    if (
        isinstance(angle_bins, bool)
        or not isinstance(angle_bins, numbers.Integral)
        or angle_bins < 3
    ):
        raise ValueError(f"angle_bins must be an integer >= 3, got {angle_bins!r}")
    return np.linspace(0, 2 * np.pi, int(angle_bins) + 1)


@dataclass
class StagingSpec:
    length_m: float = 90.0
    radius_m: float = 2.5
    curvature_deg_per_m: float = 0.4
    grade: float = 0.02
    station_spacing_m: float = 15.0
    points_per_m: int = 6000
    noise_m: float = 0.004
    image_size: int = 96
    image_mode: ImageMode = "pinhole_cube"
    n_faces: int = 6
    #: Which cube faces each station emits, in emission order. ``None`` means ``range(n_faces)``
    #: — the natural order, in which a face's *emission index* happens to equal its face number.
    #: Permuting it breaks that coincidence: only the pose metadata still says where a camera
    #: looks, so a builder that read orientation off ``source_index`` produces wrong poses.
    face_order: tuple[int, ...] | None = None
    R_e57cam_from_cam: tuple[tuple[float, float, float], ...] = MATTERPORT_LIKE
    pano_convention: PanoConvention = field(default_factory=PanoConvention)
    pixel_width_m: float = 2.0e-6  # focalLength = fx * pixel_width (a real-looking sensor)
    seed: int = 0
    file_name: str = "synthetic_survey.e57"
    #: Known wall displacement patches (Phase 7 §10). Empty: the pre-patch scene, byte for byte.
    wall_changes: tuple[WallChange, ...] = ()


@dataclass
class StagingResult:
    root: Path
    staging_dir: Path
    source_placeholder: Path
    centerline_source: Centerline
    points_source: PointCloud
    point_chainage: np.ndarray
    station_poses: dict[str, SE3]  # station_id -> T_source_from_scanner
    image_poses_cam: dict[str, SE3]  # image_id -> T_source_from_cam (COLMAP camera)
    R_e57cam_from_cam: np.ndarray
    spec: StagingSpec
    known_change: tuple[KnownChange, ...]  # one per spec.wall_changes entry, in that order


# ------------------------------------------------------------------------------ scene


def make_centerline(spec: StagingSpec, step_m: float = 1.0) -> Centerline:
    n = int(spec.length_m / step_m) + 1
    s = np.arange(n) * step_m
    heading = np.radians(spec.curvature_deg_per_m) * s
    x = np.concatenate([[0.0], np.cumsum(np.cos(heading[:-1]) * step_m)])
    y = np.concatenate([[0.0], np.cumsum(np.sin(heading[:-1]) * step_m)])
    z = spec.grade * s
    return Centerline(np.column_stack([x, y, z]) + SOURCE_OFFSET, "SOURCE", "design")


def wall_colour(xyz_source: np.ndarray) -> np.ndarray:
    """Asymmetric in every axis: no axis flip or 90° turn maps the pattern onto itself."""
    p = np.asarray(xyz_source, dtype=np.float64) - SOURCE_OFFSET
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    r = 128 + 100 * np.sin(0.9 * x + 0.3 * z)
    g = 128 + 100 * np.sin(1.3 * y + 0.7 + 0.2 * x)
    b = 128 + 100 * np.cos(0.6 * z + 1.1 * x - 0.4 * y)
    return np.clip(np.column_stack([r, g, b]), 0, 255).astype(np.uint8)


def sample_wall(cl: Centerline, spec: StagingSpec, rng: np.random.Generator):
    changes = _checked_wall_changes(spec, cl)
    n = int(spec.length_m * spec.points_per_m)
    s = rng.uniform(cl.s_start, cl.s_end, n)
    theta = rng.uniform(0, 2 * np.pi, n)
    R, origin = cl.frames_at(s)
    radius = _wall_radius(spec.radius_m, changes, s, theta)
    local = np.column_stack([np.zeros(n), radius * np.cos(theta), radius * np.sin(theta)])
    pts = origin + np.einsum("nij,nj->ni", R, local)
    pts += rng.normal(0, spec.noise_m, pts.shape)
    return pts, s


def _wall_radius(
    radius_m: float, changes: tuple[WallChange, ...], s: np.ndarray, theta: np.ndarray
) -> float | np.ndarray:
    """Per-point wall radius. No patch: the scalar ``radius_m`` itself, the pre-patch product.

    With patches every point outside them still multiplies by the same ``radius_m`` (an
    element of a float64 array holds the same value), so only the patched points change.
    """
    if not changes:
        return radius_m
    radius = np.full(len(s), radius_m, dtype=np.float64)
    for wc in changes:
        inside = (wc.s_lo <= s) & (s < wc.s_hi) & (wc.theta_lo <= theta) & (theta < wc.theta_hi)
        radius[inside] = radius_m + wc.delta_r_m
    return radius


def _checked_wall_changes(spec: StagingSpec, cl: Centerline) -> tuple[WallChange, ...]:
    """``spec.wall_changes`` after the checks that need the scene; refuses with ``ValueError``.

    * every entry is a ``WallChange`` and ``radius_m + delta_r_m > 0``;
    * every patch lies inside the centerline's chainage, where the sampler draws (a patch past
      the end would carry truth for wall that is never sampled);
    * no two patches overlap (the moved radius would be ambiguous);
    * no two patches whose chainage ranges overlap share a θ bound (``theta_hi`` of one equal to
      ``theta_lo`` of the other, or one ending at 2π and the other starting at 0). Such a pair
      shares a polygon edge in every section that cuts both, so the section's n-gon ΔA is not
      the sum of the two per-patch discrete truths; ``known_change`` refuses rather than carry
      a truth that does not add up.
    """
    if not isinstance(spec.wall_changes, (tuple, list)):
        raise ValueError(
            f"StagingSpec.wall_changes must be a tuple of WallChange, got {spec.wall_changes!r}"
        )
    changes = tuple(spec.wall_changes)
    for i, wc in enumerate(changes):
        if not isinstance(wc, WallChange):
            raise ValueError(f"wall_changes[{i}] is not a WallChange: {wc!r}")
        if not spec.radius_m + wc.delta_r_m > 0:
            raise ValueError(
                f"wall_changes[{i}] moves the {spec.radius_m} m wall by {wc.delta_r_m} m, which "
                "is not a positive radius"
            )
        if wc.s_lo < cl.s_start or wc.s_hi > cl.s_end:
            raise ValueError(
                f"wall_changes[{i}] spans chainage [{wc.s_lo}, {wc.s_hi}) m, outside the "
                f"centerline's [{cl.s_start}, {cl.s_end}] m where the wall is sampled"
            )
    for i, a in enumerate(changes):
        for j in range(i + 1, len(changes)):
            b = changes[j]
            if not (a.s_lo < b.s_hi and b.s_lo < a.s_hi):
                continue
            if a.theta_lo < b.theta_hi and b.theta_lo < a.theta_hi:
                raise ValueError(f"wall_changes[{i}] and wall_changes[{j}] overlap")
            touching = (
                a.theta_hi == b.theta_lo
                or b.theta_hi == a.theta_lo
                or (a.theta_hi == FULL_TURN and b.theta_lo == 0.0)
                or (b.theta_hi == FULL_TURN and a.theta_lo == 0.0)
            )
            if touching:
                raise ValueError(
                    f"wall_changes[{i}] and wall_changes[{j}] overlap in chainage and meet at a θ "
                    "bound: their sections share a polygon edge, so the per-patch n-gon truths "
                    "would not add up"
                )
    return changes


def cube_face_rotations() -> list[np.ndarray]:
    """``R_scanner_from_cam`` for six faces: forward, left, back, right, up, down.

    Scanner frame: x tangent, y left, z up. COLMAP camera: x right, y down, z forward.
    """
    fwd = [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    down = [(0, 0, -1), (0, 0, -1), (0, 0, -1), (0, 0, -1), (1, 0, 0), (-1, 0, 0)]
    out = []
    for f, d in zip(fwd, down, strict=True):
        z = np.array(f, dtype=np.float64)
        y = np.array(d, dtype=np.float64)
        x = np.cross(y, z)
        out.append(np.column_stack([x, y, z]))
    return out


def _face_plan(spec: StagingSpec) -> list[tuple[int, np.ndarray]]:
    """``(face_number, R_scanner_from_cam)`` per image of a station, in emission order."""
    all_faces = cube_face_rotations()
    order = tuple(range(spec.n_faces)) if spec.face_order is None else tuple(spec.face_order)
    if len(order) != spec.n_faces or len(set(order)) != len(order):
        raise ValueError(f"face_order {order} is not {spec.n_faces} distinct faces")
    if not all(0 <= f < len(all_faces) for f in order):
        raise ValueError(f"face_order {order} names a face outside 0..{len(all_faces) - 1}")
    return [(f, all_faces[f]) for f in order]


def render_pinhole(xyz_cam: np.ndarray, rgb: np.ndarray, K: np.ndarray, size: int) -> np.ndarray:
    img = np.full((size, size, 3), 30, dtype=np.uint8)
    z = xyz_cam[:, 2]
    m = z > 0.05
    if not m.any():
        return img
    uv = (xyz_cam[m, :2] / z[m, None]) * np.array([K[0, 0], K[1, 1]]) + np.array([K[0, 2], K[1, 2]])
    inside = (uv[:, 0] >= 0) & (uv[:, 0] < size) & (uv[:, 1] >= 0) & (uv[:, 1] < size)
    u = uv[inside, 0].astype(int)
    v = uv[inside, 1].astype(int)
    c = rgb[m][inside]
    order = np.argsort(-z[m][inside])  # far first, near paints last
    u, v, c = u[order], v[order], c[order]
    for du in (-1, 0, 1):
        for dv in (-1, 0, 1):
            img[np.clip(v + dv, 0, size - 1), np.clip(u + du, 0, size - 1)] = c
    return img


def render_equirect(
    xyz_scanner: np.ndarray, rgb: np.ndarray, width: int, height: int, conv: PanoConvention
) -> np.ndarray:
    img = np.full((height, width, 3), 30, dtype=np.uint8)
    r = np.linalg.norm(xyz_scanner, axis=1)
    uv = dirs_to_equirect_uv(xyz_scanner, width, height, conv)
    u = np.mod(uv[:, 0].astype(int), width)
    v = np.clip(uv[:, 1].astype(int), 0, height - 1)
    order = np.argsort(-r)
    u, v, c = u[order], v[order], rgb[order]
    for du in (-1, 0, 1):
        for dv in (-1, 0, 1):
            img[np.clip(v + dv, 0, height - 1), np.mod(u + du, width)] = c
    return img


# ------------------------------------------------------------------------------ writer


def generate_staging(root: str | Path, spec: StagingSpec | None = None) -> StagingResult:
    spec = spec or StagingSpec()
    cl = make_centerline(spec)
    # Refuse a bad patch before anything is written.
    known_change = tuple(KnownChange(wc, spec.radius_m) for wc in _checked_wall_changes(spec, cl))
    rng = np.random.default_rng(spec.seed)
    root = Path(root)
    staging = root / "staging"
    raw = root / "raw"
    for d in (staging / "scans", staging / "images", raw):
        d.mkdir(parents=True, exist_ok=True)

    # A placeholder for the E57 whose bytes the artifacts hash: provenance stays a chain of
    # real digests even though no libE57 file exists here.
    src = raw / spec.file_name
    src.write_bytes(hashlib.sha256(f"synthetic staging seed={spec.seed}".encode()).digest())
    src_sha = sha256_file(src)
    R_conv = np.asarray(spec.R_e57cam_from_cam, dtype=np.float64)

    pts, s_pts = sample_wall(cl, spec, rng)
    rgb = wall_colour(pts)
    station_s = np.arange(spec.station_spacing_m / 2, spec.length_m, spec.station_spacing_m)
    reach = spec.station_spacing_m

    prov = ProvenanceRecord(
        git_commit=git_commit(),
        source_assets=[SourceAsset(path=str(src), sha256=src_sha, size_bytes=src.stat().st_size)],
        tool_versions=_tool_versions(),
    )
    scans_inv: list[E57ScanInventory] = []
    stations: list[StationCandidate] = []
    scan_outputs: list[ScanOutput] = []
    assets: list[ImageAsset] = []
    mappings: list[MappingRecord] = []
    image_outputs: list[ImageOutput] = []
    station_poses: dict[str, SE3] = {}
    image_poses: dict[str, SE3] = {}
    img_index = 0
    faces = _face_plan(spec)
    K = None
    if spec.image_mode == "pinhole_cube":
        f_px = spec.image_size / 2.0  # 90° face
        K = np.array([[f_px, 0, spec.image_size / 2], [0, f_px, spec.image_size / 2], [0, 0, 1.0]])

    for si, s in enumerate(station_s):
        scan_id, station_id = scan_id_for(si), station_id_for(si)
        guid = f"{{scan-{si:04d}-guid}}"
        T_source_from_scanner = SE3(cl.frame_at(float(s)).R, cl.point_at(float(s)))
        station_poses[station_id] = T_source_from_scanner
        q = rotmat_to_quat(T_source_from_scanner.R)
        pose = make_scan_pose(T_source_from_scanner.R, T_source_from_scanner.t, q)

        near = np.abs(s_pts - s) <= reach
        cloud = PointCloud(pts[near], rgb[near], frame="SOURCE")
        ply = write_ply(cloud, staging / "scans" / f"{scan_id}.ply", xyz_dtype="f8")
        (staging / "scans" / f"{scan_id}.pose.json").write_text(
            _pose_json(scan_id, si, guid, pose.T_source_from_scan), encoding="utf-8"
        )
        scans_inv.append(
            E57ScanInventory(
                scan_index=si,
                scan_id=scan_id,
                name=f"Sweep {si}",
                guid=guid,
                point_count=int(near.sum()),
                has_cartesian_xyz=True,
                has_rgb=True,
                pose_declared=True,
                pose_status="valid",
                pose=pose,
                raw_point_fields=[
                    "cartesianX",
                    "cartesianY",
                    "cartesianZ",
                    "colorRed",
                    "colorGreen",
                    "colorBlue",
                ],
            )
        )
        stations.append(StationCandidate(station_id=station_id, scan_ids=[scan_id]))
        scan_outputs.append(
            ScanOutput(
                scan_id=scan_id,
                scan_index=si,
                path=str(ply.resolve()),
                point_count_input=int(near.sum()),
                point_count_masked=int(near.sum()),
                point_count_output=int(near.sum()),
                source_frame="SOURCE",
                registration_status="registered",
                pose_status="valid",
                pose=pose,
                attributes=["red", "green", "blue"],
                sha256=sha256_file(ply),
            )
        )

        # images for this station
        if spec.image_mode == "pinhole_cube":
            assert K is not None
            for face, R_scanner_from_cam in faces:
                image_id = image_id_for(img_index)
                T_source_from_cam = T_source_from_scanner @ SE3(R_scanner_from_cam, np.zeros(3))
                # E57 stores the camera in *its* image frame: T_source_from_e57cam
                T_source_from_e57cam = T_source_from_cam @ SE3(R_conv.T, np.zeros(3))
                xyz_cam = T_source_from_cam.inverse().apply(pts[near])
                img = render_pinhole(xyz_cam, rgb[near], K, spec.image_size)
                path = staging / "images" / f"{image_id}.png"
                PILImage.fromarray(img).save(path)
                image_poses[image_id] = T_source_from_cam
                meta = {
                    "focalLength": float(K[0, 0] * spec.pixel_width_m),
                    "pixelWidth": spec.pixel_width_m,
                    "pixelHeight": spec.pixel_width_m,
                    "principalPointX": float(K[0, 2]),
                    "principalPointY": float(K[1, 2]),
                    "pose_rotation_wxyz": rotmat_to_quat(T_source_from_e57cam.R).tolist(),
                    "pose_translation": T_source_from_e57cam.t.tolist(),
                }
                _append_image(
                    assets,
                    mappings,
                    image_outputs,
                    image_id,
                    img_index,
                    guid,
                    scan_id,
                    station_id,
                    "pinhole",
                    "pinholeRepresentation",
                    spec.image_size,
                    spec.image_size,
                    path,
                    meta,
                    name=f"Skybox {face}",
                )
                img_index += 1
        else:
            image_id = image_id_for(img_index)
            W, H = 4 * spec.image_size, 2 * spec.image_size
            xyz_sc = T_source_from_scanner.inverse().apply(pts[near])
            img = render_equirect(xyz_sc, rgb[near], W, H, spec.pano_convention)
            path = staging / "images" / f"{image_id}.png"
            PILImage.fromarray(img).save(path)
            image_poses[image_id] = T_source_from_scanner
            meta = {
                "pose_rotation_wxyz": q.tolist(),
                "pose_translation": T_source_from_scanner.t.tolist(),
            }
            _append_image(
                assets,
                mappings,
                image_outputs,
                image_id,
                img_index,
                guid,
                scan_id,
                station_id,
                "spherical",
                "sphericalRepresentation",
                W,
                H,
                path,
                meta,
                name=f"Pano {si}",
            )
            img_index += 1

    inv = E57Inventory(
        file=E57FileInfo(
            path=str(src),
            file_name=src.name,
            size_bytes=src.stat().st_size,
            sha256=src_sha,
            format_name="synthetic (no libE57 file)",
        ),
        scan_count=len(scans_inv),
        scans=scans_inv,
        station_candidates=stations,
        images=ImageSummary(has_images2d=True, image_count=img_index, enumeration_status="ok"),
        notes=["synthetic staging tree written by minegs.core.synthetic_staging"],
        provenance=prov,
    )
    inv.save(staging / "inventory.json")
    report = PanoMappingReport(
        source_file=str(src),
        source_sha256=src_sha,
        scan_count=len(scans_inv),
        images=assets,
        mappings=mappings,
        provenance=prov,
    )
    report.save(staging / "pano_mapping.json")
    manifest = E57ExtractionManifest(
        source_e57=str(src),
        source_sha256=src_sha,
        work_dir=str(staging.resolve()),
        registration="registered",
        output_frame="SOURCE",
        scan_outputs=scan_outputs,
        image_outputs=image_outputs,
        mapping_report=report,
        notes=["synthetic staging tree; the source E57 is a placeholder whose bytes are hashed"],
        provenance=prov,
    )
    manifest.save(staging / "extraction_manifest.json")
    return StagingResult(
        root=root,
        staging_dir=staging,
        source_placeholder=src,
        centerline_source=cl,
        points_source=PointCloud(pts, rgb, frame="SOURCE"),
        point_chainage=s_pts,
        station_poses=station_poses,
        image_poses_cam=image_poses,
        R_e57cam_from_cam=R_conv,
        spec=spec,
        known_change=known_change,
    )


def _append_image(
    assets,
    mappings,
    outputs,
    image_id,
    index,
    guid,
    scan_id,
    station_id,
    rep,
    rep_node,
    width,
    height,
    path: Path,
    meta,
    name,
) -> None:
    nbytes = path.stat().st_size
    assets.append(
        ImageAsset(
            image_id=image_id,
            source="e57_embedded",
            source_index=index,
            guid=f"{{image-{index:04d}-guid}}",
            name=name,
            associated_scan_guid=guid,
            representation=rep,
            representation_source=rep_node,
            width=width,
            height=height,
            blob_field="pngImage",
            blob_bytes=nbytes,
            vendor_metadata=meta,
        )
    )
    mappings.append(
        MappingRecord(
            image_id=image_id,
            scan_id=scan_id,
            station_id=station_id,
            status="confirmed",
            evidence_type="e57_associated_guid",
            evidence_value=guid,
            reason="associatedData3DGuid names exactly one scan",
        )
    )
    outputs.append(
        ImageOutput(
            image_id=image_id,
            path=str(path.resolve()),
            source="e57_embedded",
            extracted=True,
            representation=rep,
            width=width,
            height=height,
            image_format="png",
            blob_field="pngImage",
            bytes_written=nbytes,
            mapped_scan_id=scan_id,
            mapped_station_id=station_id,
            mapping_status="confirmed",
            mapping_evidence_type="e57_associated_guid",
            sha256=sha256_file(path),
        )
    )


def _pose_json(scan_id: str, index: int, guid: str, T: list[list[float]]) -> str:
    import json

    return (
        json.dumps(
            {
                "scan_id": scan_id,
                "scan_index": index,
                "guid": guid,
                "name": f"Sweep {index}",
                "point_frame": "SOURCE",
                "source_frame": "SOURCE",
                "pose_status": "valid",
                "registration_status": "registered",
                "T_source_from_scanner": T,
            },
            indent=2,
        )
        + "\n"
    )


__all__ = [
    "FULL_TURN",
    "KnownChange",
    "StagingResult",
    "StagingSpec",
    "WallChange",
    "colmap_io",
    "generate_staging",
]
