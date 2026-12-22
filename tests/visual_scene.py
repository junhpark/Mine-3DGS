"""Phase 9 V-T50 test support: the synthetic scene, its clips and its frozen fixture thresholds.

Not a test module (never collected). It does not import minegs at all: the scene, the cameras
and the panorama mapping are written here from their definitions, so the real ffmpeg and COLMAP
run of ``tests/test_visual_real.py`` is checked against a geometry minegs did not produce
(docs/PHASE9_CONTRACT.md §9 (b)).

* **Room** (D2): a box with half extents (6, 2, 1.5) around the origin, world right-handed with
  +z up. Every face carries a 3-octave hash texture (cells 0.5 / 0.17 / 0.06, weights 0.45 /
  0.35 / 0.20); each pixel is one ray cast to the nearest wall.
* **Pinhole camera**: OpenCV/COLMAP axes (x right, y down, z forward), 640 x 480, f = 500,
  principal point at the image centre; pixel *i* covers [i, i + 1), its centre is i + 0.5.
* **Equirectangular camera** (GPano): the centre column looks along the heading, longitude
  increases to the right (clockwise seen from +z), latitude is +90 at the top row, and up is
  world +z. Written from the GPano definition only, never from ``PanoConvention`` or
  ``minegs.ingest.common.equirect``, so a left-right mirror in the Theta preset shows up as a
  mismatch (§9 (b) 6, §2.6 T6).
* **Paths** (D2): 40 pinhole frames on x in [-4.5, 4.5] with varying height and lateral offset,
  looking at the +y wall; 12 panoramas 2048 x 1024 (2:1) on x in [-4, 4] with uncorrelated y and
  z waves, so the centres span three dimensions (rank 3).
* **Clips**: rendered at 2 fps, so frame ``v_%06d`` *k* of the frame set is render *k* - 1 for
  both kinds: video360 is extracted at that rate (``visual run``'s ``DEFAULT_FPS`` 2.0), and a
  ``--kind video`` clip's 10 per second sample holds five identical copies of each render in its
  0.5 s window, whose kept frame is written as ``v_%06d`` (window + 1) (Phase 10 P10-33); encoded
  with the real ffmpeg (libx264, crf 12, yuv420p).

``thresholds(kind)`` gives the frozen values of docs/PHASE9_CONTRACT.md §12.2 (plan D3-D6) from the
scene definition alone. The test computes them before any tool runs:

* L = ceil(0.75 x views), views = frames (pinhole) or 8 x panoramas (the ring's 8 crops each):
  a fixture expectation for this scene, not a quality threshold (§9 (b) 3).
* tau = 10 * d_bar / f: a 10-pixel displacement budget at the median viewing distance d_bar
  (pinhole: the ray at the principal point of each frame, f = 500; 360: 8 directions per
  panorama at heading + k * 45 degrees, pitch 0, f = 600, the 1200-pixel 90-degree crop).
* tau_rot = atan(10 / 600): the same 10 pixels as an angle at the crop focal (360 only).
* s1 >= s2 >= s3: the singular values of the centred panorama centres over sqrt(N); the 360
  path must keep s3 / s1 >= 0.05 and s3 >= 4 tau (a mirror's least-squares det +1 fit leaves
  about 2 s3 of residual, §9 (b) 6 (i)).
"""

from __future__ import annotations

import math
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

#: Room half extents (x, y, z) and texture octaves (cell size, weight), D2.
ROOM_HALF_EXTENTS = np.array([6.0, 2.0, 1.5])
OCTAVES = ((0.5, 0.45), (0.17, 0.35), (0.06, 0.20))

PIN_W, PIN_H, PIN_F = 640, 480, 500.0
PANO_W, PANO_H = 2048, 1024
#: The crops a 360 visual run makes of each panorama (Phase 3's CLI ring: 8 yaws, FOV 90 degrees,
#: 1200 x 1200), and their focal: 600 = 1200 / 2 / tan(45 degrees).
CROPS_PER_PANO = 8
CROP_F = 600.0
#: Frames per second of the clips: the ``visual run`` default extraction rate of a video360 file,
#: and one render per 0.5 s window of a ``--kind video`` file's 10 per second sample.
FPS = 2
N_PIN = 40
N_PANO = 12
#: The pixel budget behind tau and tau_rot, and the share of views L asks for (D3-D5).
PIXEL_BUDGET = 10.0
L_SHARE = 0.75
#: The 360 path's rank floor (D6).
RANK_FLOOR = 0.05
MIRROR_MARGIN = 4.0

KINDS = ("video", "video360")


# ---------------------------------------------------------------- texture and ray cast


def _hash(i: np.ndarray, j: np.ndarray, k: float, f: int) -> np.ndarray:
    x = np.sin(i * 12.9898 + j * 78.233 + k * 37.719 + f * 4.1337) * 43758.5453
    return x - np.floor(x)


def texture(p: np.ndarray, face: int) -> np.ndarray:
    """RGB (uint8) of the points *p* (N, 3) on *face* (axis * 2 + positive side)."""
    ax = face // 2
    u_ax, v_ax = (a for a in range(3) if a != ax)
    u, v = p[:, u_ax], p[:, v_ax]
    col = np.zeros((len(p), 3))
    for size, weight in OCTAVES:
        i, j = np.floor(u / size), np.floor(v / size)
        for c in range(3):
            col[:, c] += weight * _hash(i, j, c + 10 * size, face)
    return np.clip(col * 255, 0, 255).astype(np.uint8)


def _wall_hits(c: np.ndarray, d: np.ndarray) -> np.ndarray:
    """(N, 3) ray parameters to the three wall planes each ray *d* from *c* can reach."""
    with np.errstate(divide="ignore", invalid="ignore"):
        bound = np.where(d > 0, ROOM_HALF_EXTENTS, -ROOM_HALF_EXTENTS)
        t = (bound - c) / d
    t[~np.isfinite(t)] = np.inf
    t[t <= 0] = np.inf
    return t


def _unit(d: np.ndarray) -> np.ndarray:
    d = np.asarray(d, dtype=np.float64).reshape(-1, 3)
    return d / np.linalg.norm(d, axis=1, keepdims=True)


def ray_length(c: np.ndarray, d: np.ndarray) -> np.ndarray:
    """Distance from the point *c* inside the room along the directions *d* (N, 3) to a wall."""
    return _wall_hits(np.asarray(c, dtype=np.float64), _unit(d)).min(axis=1)


def trace(c: np.ndarray, d: np.ndarray) -> np.ndarray:
    """(N, 3) uint8 colours seen from *c* along the directions *d*."""
    c = np.asarray(c, dtype=np.float64)
    d = _unit(d)
    t = _wall_hits(c, d)
    rows = np.arange(len(d))
    ax = np.argmin(t, axis=1)
    p = c + d * t[rows, ax][:, None]
    face = ax * 2 + (d[rows, ax] > 0)
    out = np.zeros((len(d), 3), np.uint8)
    for f in range(6):
        m = face == f
        if m.any():
            out[m] = texture(p[m], f)
    return out


# ---------------------------------------------------------------- cameras


def look_R(yaw_deg: float) -> np.ndarray:
    """R_world_from_cam of a level pinhole camera looking at heading *yaw_deg* (counter-clockwise
    from +x seen from +z), OpenCV axes (x right, y down, z forward)."""
    a = math.radians(yaw_deg)
    fwd = np.array([math.cos(a), math.sin(a), 0.0])
    right = np.cross(fwd, np.array([0.0, 0.0, 1.0]))
    right /= np.linalg.norm(right)
    down = np.cross(fwd, right)
    return np.stack([right, down, fwd], axis=1)


def render_pinhole(c: np.ndarray, R_world_from_cam: np.ndarray) -> np.ndarray:
    """(PIN_H, PIN_W, 3) uint8 image of the pinhole camera at *c*."""
    vv, uu = np.mgrid[0:PIN_H, 0:PIN_W]
    x = (uu.ravel() + 0.5 - PIN_W / 2) / PIN_F
    y = (vv.ravel() + 0.5 - PIN_H / 2) / PIN_F
    rays = np.stack([x, y, np.ones_like(x)], axis=1) @ R_world_from_cam.T
    return trace(c, rays).reshape(PIN_H, PIN_W, 3)


def gpano_dirs(uv: np.ndarray, heading_deg: float, width: int, height: int) -> np.ndarray:
    """GPano: continuous pixel coordinates (u, v) of a *width* x *height* equirectangular image
    taken at *heading_deg* -> world unit directions.

    Longitude relative to the heading is u / width * 360 - 180 (the centre column is the
    heading), increasing to the right, that is clockwise seen from +z; latitude is
    90 - v / height * 180 (the top row is +90); up is world +z.
    """
    uv = np.asarray(uv, dtype=np.float64).reshape(-1, 2)
    lam = uv[:, 0] / width * 2 * np.pi - np.pi
    phi = np.pi / 2 - uv[:, 1] / height * np.pi
    a = math.radians(heading_deg)
    fwd = np.array([math.cos(a), math.sin(a), 0.0])
    up = np.array([0.0, 0.0, 1.0])
    right = np.cross(fwd, up)  # clockwise of the heading seen from +z
    cos_phi = np.cos(phi)
    return (
        (cos_phi * np.cos(lam))[:, None] * fwd
        + (cos_phi * np.sin(lam))[:, None] * right
        + np.sin(phi)[:, None] * up
    )


def render_pano(c: np.ndarray, heading_deg: float) -> np.ndarray:
    """(PANO_H, PANO_W, 3) uint8 equirectangular image at *c* (GPano, heading *heading_deg*)."""
    vv, uu = np.mgrid[0:PANO_H, 0:PANO_W]
    uv = np.stack([uu.ravel() + 0.5, vv.ravel() + 0.5], axis=1)
    return trace(c, gpano_dirs(uv, heading_deg, PANO_W, PANO_H)).reshape(PANO_H, PANO_W, 3)


# ---------------------------------------------------------------- paths


def pinhole_path(n: int = N_PIN) -> tuple[np.ndarray, np.ndarray]:
    """(n, 3) camera centres and (n,) yaws in degrees: x in [-4.5, 4.5], varying height and
    lateral offset, looking at the +y wall."""
    k = np.arange(n, dtype=np.float64)
    x = np.linspace(-4.5, 4.5, n)
    y = -0.8 + 0.30 * np.sin(2 * np.pi * k / 13.0)
    z = 0.35 * np.sin(2 * np.pi * k / 17.0 + 0.7)
    yaw = 90.0 + 25.0 * np.sin(k / 3.0)
    return np.stack([x, y, z], axis=1), yaw


def pano_path(n: int = N_PANO) -> tuple[np.ndarray, np.ndarray]:
    """(n, 3) panorama centres and (n,) headings in degrees: x in [-4, 4], y and z waves of
    uncorrelated periods, so the centres are not planar."""
    k = np.arange(n, dtype=np.float64)
    x = np.linspace(-4.0, 4.0, n)
    y = 0.45 * np.cos(2 * np.pi * k / 4.4)
    z = 0.40 * np.cos(2 * np.pi * k / 5.5)
    heading = 20.0 * np.sin(2 * np.pi * k / 7.0)
    return np.stack([x, y, z], axis=1), heading


def path(kind: str) -> tuple[np.ndarray, np.ndarray]:
    """The render path of *kind*: centres and yaws (pinhole) or headings (360), in degrees."""
    if kind == "video":
        return pinhole_path()
    if kind == "video360":
        return pano_path()
    raise ValueError(f"kind {kind!r} (one of {KINDS})")


# ---------------------------------------------------------------- frozen thresholds


def principal_svals(centres: np.ndarray) -> np.ndarray:
    """Singular values of the centred (N, 3) centres over sqrt(N): RMS extent per principal axis."""
    c = np.asarray(centres, dtype=np.float64)
    return np.linalg.svd(c - c.mean(axis=0), compute_uv=False) / math.sqrt(len(c))


@dataclass(frozen=True)
class Thresholds:
    """The frozen fixture values of one clip (plan D3-D6), from the scene definition only."""

    kind: str
    views: int
    L: int
    dbar: float
    focal: float
    tau: float
    svals: tuple[float, float, float]
    s3_over_s1: float
    #: 360 only (None for the pinhole clip).
    tau_rot_deg: float | None

    def as_dict(self) -> dict:
        return {
            "kind": self.kind,
            "views": self.views,
            "L": self.L,
            "dbar": self.dbar,
            "focal": self.focal,
            "tau": self.tau,
            "svals": list(self.svals),
            "s3_over_s1": self.s3_over_s1,
            "s3_over_tau": self.svals[2] / self.tau,
            "tau_rot_deg": self.tau_rot_deg,
        }


def thresholds(kind: str) -> Thresholds:
    """L, d_bar, tau, tau_rot and the path's singular values of *kind* (see the module text)."""
    centres, angles = path(kind)
    if kind == "video":
        views, focal = len(centres), PIN_F
        depths = [ray_length(c, look_R(yaw)[:, 2]) for c, yaw in zip(centres, angles, strict=True)]
        tau_rot = None
    else:
        views, focal = CROPS_PER_PANO * len(centres), CROP_F
        depths = []
        for c, heading in zip(centres, angles, strict=True):
            for k in range(CROPS_PER_PANO):
                a = math.radians(heading + 360.0 * k / CROPS_PER_PANO)
                depths.append(ray_length(c, np.array([math.cos(a), math.sin(a), 0.0])))
        tau_rot = math.degrees(math.atan(PIXEL_BUDGET / CROP_F))
    dbar = float(np.median(np.concatenate(depths)))
    s = principal_svals(centres)
    return Thresholds(
        kind=kind,
        views=views,
        L=math.ceil(L_SHARE * views),
        dbar=dbar,
        focal=focal,
        tau=PIXEL_BUDGET * dbar / focal,
        svals=(float(s[0]), float(s[1]), float(s[2])),
        s3_over_s1=float(s[2] / s[0]),
        tau_rot_deg=tau_rot,
    )


# ---------------------------------------------------------------- clips


@dataclass(frozen=True)
class Clip:
    """A rendered and encoded clip: the video file, the rendered frames (render *k* is
    ``renders[k]``), and the path it was rendered on (centres, yaws or headings in degrees)."""

    kind: str
    video: Path
    renders: tuple[Path, ...]
    centres: np.ndarray
    angles_deg: np.ndarray
    encode_argv: tuple[str, ...]


def _encode(ffmpeg: str, frames_dir: Path, pattern: str, out: Path) -> list[str]:
    argv = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-framerate",
        str(FPS),
        "-start_number",
        "0",
        "-i",
        str(frames_dir / pattern),
        "-c:v",
        "libx264",
        "-crf",
        "12",
        "-pix_fmt",
        "yuv420p",
        str(out),
    ]
    done = subprocess.run(
        argv, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    if done.returncode != 0:
        raise RuntimeError(
            f"ffmpeg could not encode the {out.name} clip (exit {done.returncode}): "
            f"{done.stderr.strip()}"
        )
    return argv


def write_clip(kind: str, out_dir: str | Path) -> Clip:
    """Render the frames of *kind* into ``out_dir/render/`` and encode ``out_dir/clip.mp4`` with
    the ffmpeg on PATH. A missing ffmpeg is an error (the test fails; it is never skipped)."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise RuntimeError("ffmpeg is not on PATH: the visual_real clips cannot be encoded")
    out = Path(out_dir)
    render_dir = out / "render"
    render_dir.mkdir(parents=True, exist_ok=False)
    centres, angles = path(kind)
    renders = []
    for k, (c, a) in enumerate(zip(centres, angles, strict=True)):
        img = render_pinhole(c, look_R(a)) if kind == "video" else render_pano(c, a)
        p = render_dir / f"r_{k:04d}.png"
        Image.fromarray(img).save(p)
        renders.append(p)
    video = out / "clip.mp4"
    argv = _encode(ffmpeg, render_dir, "r_%04d.png", video)
    return Clip(
        kind=kind,
        video=video,
        renders=tuple(renders),
        centres=centres,
        angles_deg=angles,
        encode_argv=tuple(argv),
    )


__all__ = [
    "CROPS_PER_PANO",
    "CROP_F",
    "FPS",
    "KINDS",
    "MIRROR_MARGIN",
    "PANO_H",
    "PANO_W",
    "PIN_F",
    "PIN_H",
    "PIN_W",
    "RANK_FLOOR",
    "Clip",
    "Thresholds",
    "gpano_dirs",
    "look_R",
    "path",
    "principal_svals",
    "ray_length",
    "render_pano",
    "render_pinhole",
    "thresholds",
    "write_clip",
]
