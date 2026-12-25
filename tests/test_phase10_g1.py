"""The M1a synthetic gates G1-M1a-geom and G1-M1a-img (docs/PHASE10_CONTRACT.md §10.2).

Tolerances are the M0 values (``thresholds_id = "phase10-m0"``) and nothing here changes them:
every accepted tag's corner error ≤ 15 mm and ``.ctr`` error ≤ 7 mm; the accepted ratio ≥ 0.90
(Theta video, Theta stills, E57 face) and ≥ 0.70 (iPhone). A miss is a STOP to report, never a
new tolerance (§10.2, ``:1620-1622``). Each test prints its numbers as one JSON line
(``G1-M1a-… numbers``) for Phase 10 §12.5. The other M1a gates live beside the commands they
test: G1-M1a-px is P10-T6 (``tests/test_phase10_detect.py``), G1-M1a-datum and G1-M1a-layout are
in ``tests/test_phase10_fit.py`` and ``tests/test_phase10_datum.py``, G1-M1a-360-real is
``tests/test_phase10_360_real.py`` (its own CI job).

**G1-M1a-geom** (numpy only, the M1a triangulation core ``minegs.tags.triangulate.triangulate_tag``
with the TH2–TH4 gates). The scene is the contract's: a 70 × 5 × 4 m drift, 28 tags of 0.2 m at
``x = linspace(2, 68, 28)``, ``i % 7 == 3`` on the ceiling, the others on alternating walls at
``z ~ U(0.8, 3.0)``; Theta video (0.25 m, 8 yaw crops 1200², f = 600), Theta stills (1.0 m), iPhone
4K (f = 2800, 0.25 m, yaw ±45° alternating every 8 frames), E57 faces (4096², f = 2048, a station
every 2.5 m); visible = side ≥ 20 px and incidence ≤ 70°; N(0, 0.5 px) per axis on each corner;
exact poses. What the contract does not fix is an M1a reading (Phase 10 §12.2, PO 확인):

* the drift is ``x ∈ [0, 70]``, ``y ∈ [−2.5, 2.5]``, ``z ∈ [0, 4]``; wall tags alternate
  ``y = +2.5`` / ``y = −2.5`` in order of x (the first wall tag on ``+2.5``), upright (c0 top-left
  seen from the drift), ceiling tags face down;
* every camera moves along ``y = 0`` at ``z = 1.5`` m over ``x ∈ [0, 70]``; Theta crops are
  level (pitch 0) at yaws ``k·45°``; the iPhone looks level at +45° (toward ``y = +2.5``) in frames
  ``k // 8`` even and −45° otherwise; an E57 station has the six cube faces (±x, ±y, ±z);
* a corner is visible when all four corners lie in front of the camera and inside the image,
  the shortest projected side is ≥ 20 px and the angle between the tag normal and the direction
  to the camera is ≤ 70°;
* an optical centre (TH2) is a Theta panorama, an iPhone frame, an E57 station;
* **the accepted ratio** is accepted tags / tags with at least one visible observation, summed
  over the seeds of the run (the contract states one ratio per capture over its 20 seeds);
* seeds: :data:`GEOM_SEEDS` (CI cost; the 20-seed run is in the M1a hand-back and §12.5).

**G1-M1a-img** (OpenCV 4.11.0.86 through ``require_cv2()``, the M1a detector backend and the same
core): a 10 m section with 6 tags (both walls and one ceiling tag), Theta crops 1200² drawn with
``cv2.warpPerspective`` at 4× supersampling, image noise 2 DN, blur 0.7 px, SUBPIX, exact poses;
Theta video (0.25 m) and Theta stills (1.0 m). Pass: the same corner and ``.ctr`` tolerances, no
wrong id, every corner in its order. That every tag the exact geometry shows to three or more
optical centres (side ≥ 20 px, incidence ≤ 70°, as above) is accepted is a fixture premise of this
scene (as V-T50's "registered ≥ L"), not a quality threshold: it keeps the tolerance assertions
from passing on an empty set. (In the stills, the ceiling tag is seen from two panoramas and is
rejected ``too_few_centres``, as TH2 says.)
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass

import numpy as np
import pytest
from minegs.site.ids import CORNERS
from minegs.tags.triangulate import Observation, triangulate_tag

#: M0 tolerances (docs/PHASE10_CONTRACT.md §10.2): corner and .ctr error (m), accepted ratios.
MAX_CORNER_M = 0.015
MAX_CTR_M = 0.007
MIN_RATIO = {"theta_video": 0.90, "theta_stills": 0.90, "e57": 0.90, "iphone": 0.70}

SIDE_M = 0.2
LENGTH_M = 70.0
HALF_WIDTH_M = 2.5
HEIGHT_M = 4.0
CAMERA_Z_M = 1.5
NOISE_PX = 0.5
MIN_SIDE_PX = 20.0
MAX_INCIDENCE_DEG = 70.0
#: Seeds per capture (fixed; the Theta video run is the costly one: ~2250 crops, ~1300
#: observations, every tag fitted again without each of its ~50 centres for ``loo_ratio_max``).
#: The iPhone keeps five seeds: its ratio is the one nearest its floor.
GEOM_SEEDS = {
    "theta_video": (0,),
    "theta_stills": (0, 1, 2),
    "iphone": (0, 1, 2, 3, 4),
    "e57": (0, 1, 2),
}


# ---------------------------------------------------------------- scene geometry


@dataclass(frozen=True)
class Tag:
    """A square tag: id, its four corners c0..c3 (pattern order) and its outward normal."""

    tag_id: str
    corners: np.ndarray  # 4 × 3
    normal: np.ndarray  # unit, toward the drift

    @property
    def ctr(self) -> np.ndarray:
        return self.corners.mean(axis=0)


def square(tag_id: str, centre, normal, e2, side: float = SIDE_M) -> Tag:
    """The tag at *centre* facing *normal*, pattern +y (down the image) along *e2*: pattern +x
    is ``e1 = e2 × (−n)`` so that ``e1 × e2 = −n`` (the print is not mirrored seen from the
    drift); c0 = −e1 −e2, then clockwise as the image shows it."""
    c = np.asarray(centre, float)
    n = np.asarray(normal, float)
    e2 = np.asarray(e2, float)
    e1 = np.cross(e2, -n)
    assert np.allclose(np.cross(e1, e2), -n)
    h = side / 2
    corners = np.array(
        [c - h * e1 - h * e2, c + h * e1 - h * e2, c + h * e1 + h * e2, c - h * e1 + h * e2]
    )
    return Tag(tag_id, corners, n)


def wall_or_ceiling_tag(tag_id: str, x: float, where: str, z: float = HEIGHT_M) -> Tag:
    """A tag on the ceiling (facing down, pattern +y along +y) or on the wall ``y = ±2.5``
    (facing the drift, upright)."""
    if where == "ceiling":
        return square(tag_id, (x, 0.0, HEIGHT_M), (0, 0, -1), (0, 1, 0))
    s = 1.0 if where == "left" else -1.0
    return square(tag_id, (x, s * HALF_WIDTH_M, z), (0, -s, 0), (0, 0, -1))


def contract_tags(rng: np.random.Generator) -> list[Tag]:
    """The 28 tags of G1-M1a-geom (``P10:2476-2477``)."""
    out = []
    wall = 0
    for i, x in enumerate(np.linspace(2.0, 68.0, 28)):
        if i % 7 == 3:
            out.append(wall_or_ceiling_tag(f"T{i}", float(x), "ceiling"))
        else:
            z = float(rng.uniform(0.8, 3.0))
            out.append(
                wall_or_ceiling_tag(f"T{i}", float(x), "left" if wall % 2 == 0 else "right", z)
            )
            wall += 1
    return out


def look(direction) -> np.ndarray:
    """``R_world_from_cam`` of a camera looking along *direction* (OpenCV axes: x right, y down,
    z forward), level unless it looks straight up or down."""
    fwd = np.asarray(direction, float)
    fwd = fwd / np.linalg.norm(fwd)
    ref = np.array([0.0, 0.0, 1.0]) if abs(fwd[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    right = np.cross(fwd, ref)
    right /= np.linalg.norm(right)
    down = np.cross(fwd, right)
    return np.stack([right, down, fwd], axis=1)


def yaw(deg: float) -> np.ndarray:
    a = math.radians(deg)
    return look((math.cos(a), math.sin(a), 0.0))


def pinhole_K(f: float, w: int, h: int) -> np.ndarray:
    return np.array([[f, 0.0, w / 2], [0.0, f, h / 2], [0.0, 0.0, 1.0]])


@dataclass(frozen=True)
class Cam:
    image: str
    centre_id: str
    C: np.ndarray
    R_wc: np.ndarray  # R_world_from_cam
    K: np.ndarray
    size: tuple[int, int]  # (w, h)

    @property
    def R(self) -> np.ndarray:  # cam_from_world
        return self.R_wc.T

    @property
    def t(self) -> np.ndarray:
        return -self.R_wc.T @ self.C


def theta_ring(prefix: str, xs, *, z: float = CAMERA_Z_M, size: int = 1200, f: float = 600.0):
    """A Theta panorama every x of *xs*: 8 level yaw crops ``k·45°`` sharing its centre."""
    K = pinhole_K(f, size, size)
    return [
        Cam(
            f"{prefix}{k:03d}/y{v}",
            f"{prefix}{k:03d}",
            np.array([x, 0.0, z]),
            yaw(45.0 * v),
            K,
            (size, size),
        )
        for k, x in enumerate(xs)
        for v in range(8)
    ]


def capture(name: str) -> list[Cam]:
    """The cameras of one G1-M1a-geom capture (see the module text for the readings)."""
    if name == "theta_video":
        return theta_ring("p", np.arange(0.0, LENGTH_M + 1e-9, 0.25))
    if name == "theta_stills":
        return theta_ring("s", np.arange(0.0, LENGTH_M + 1e-9, 1.0))
    if name == "iphone":
        K = pinhole_K(2800.0, 3840, 2160)
        return [
            Cam(
                f"f{k:03d}",
                f"f{k:03d}",
                np.array([x, 0.0, CAMERA_Z_M]),
                yaw(45.0 if (k // 8) % 2 == 0 else -45.0),
                K,
                (3840, 2160),
            )
            for k, x in enumerate(np.arange(0.0, LENGTH_M + 1e-9, 0.25))
        ]
    if name == "e57":
        K = pinhole_K(2048.0, 4096, 4096)
        faces = ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
        return [
            Cam(
                f"st{k:02d}/face{j}",
                f"st{k:02d}",
                np.array([x, 0.0, CAMERA_Z_M]),
                look(d),
                K,
                (4096, 4096),
            )
            for k, x in enumerate(np.arange(0.0, LENGTH_M + 1e-9, 2.5))
            for j, d in enumerate(faces)
        ]
    raise ValueError(name)


def project(cam: Cam, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Continuous pixel positions (AD-6) and depths of the world points *X* (N × 3)."""
    pc = X @ cam.R.T + cam.t
    z = pc[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        uv = pc[:, :2] / z[:, None] * np.array([cam.K[0, 0], cam.K[1, 1]]) + cam.K[:2, 2]
    return uv, z


def visible(cam: Cam, tag: Tag) -> np.ndarray | None:
    """The tag's exact corner positions in *cam*, or None when it is not visible (in front, in
    the image, shortest side ≥ 20 px, incidence ≤ 70°)."""
    to_cam = cam.C - tag.ctr
    cos_inc = float(tag.normal @ to_cam / np.linalg.norm(to_cam))
    if cos_inc < math.cos(math.radians(MAX_INCIDENCE_DEG)):
        return None
    uv, z = project(cam, tag.corners)
    w, h = cam.size
    if np.any(z <= 0) or np.any(uv < 0) or np.any(uv[:, 0] > w) or np.any(uv[:, 1] > h):
        return None
    if np.linalg.norm(uv - np.roll(uv, -1, axis=0), axis=1).min() < MIN_SIDE_PX:
        return None
    return uv


def judge(tags, observations, centres, pano_frames=None) -> dict:
    """Triangulate every tag with at least one observation; errors of the accepted ones."""
    out = {"seen": 0, "accepted": 0, "corner_max_m": 0.0, "ctr_max_m": 0.0, "rejected": {}}
    for tag in tags:
        obs = observations.get(tag.tag_id, [])
        if not obs:
            continue
        out["seen"] += 1
        entry = triangulate_tag(tag.tag_id, obs, centres, pano_frames)
        if entry["status"] != "accepted":
            out["rejected"][tag.tag_id] = entry["reasons"]
            continue
        out["accepted"] += 1
        got = np.array([entry["corners"][c] for c in CORNERS])
        corner = float(np.linalg.norm(got - tag.corners, axis=1).max())
        ctr = float(np.linalg.norm(np.asarray(entry["ctr"]) - tag.ctr))
        out["corner_max_m"] = max(out["corner_max_m"], corner)
        out["ctr_max_m"] = max(out["ctr_max_m"], ctr)
    return out


def geom_run(name: str, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    tags = contract_tags(rng)
    cams = capture(name)
    observations: dict[str, list[Observation]] = {}
    centres = {}
    for cam in cams:
        centres[cam.centre_id] = cam.C
        for tag in tags:
            uv = visible(cam, tag)
            if uv is None:
                continue
            noisy = uv + rng.normal(0.0, NOISE_PX, uv.shape)
            observations.setdefault(tag.tag_id, []).append(
                Observation(cam.image, cam.centre_id, cam.K, cam.R, cam.t, noisy)
            )
    out = judge(tags, observations, centres)
    out["n_observations"] = sum(len(v) for v in observations.values())
    return out


# ---------------------------------------------------------------- G1-M1a-geom


@pytest.mark.parametrize("name", list(GEOM_SEEDS))
def test_g1_m1a_geom(name):
    """G1-M1a-geom (``P10:2476-2484``): the contract scene through the M1a triangulation core."""
    runs = {seed: geom_run(name, seed) for seed in GEOM_SEEDS[name]}
    seen = sum(r["seen"] for r in runs.values())
    accepted = sum(r["accepted"] for r in runs.values())
    numbers = {
        "capture": name,
        "seeds": list(GEOM_SEEDS[name]),
        "accepted": accepted,
        "seen": seen,
        "ratio": accepted / seen if seen else None,
        "ratio_of_all_28": accepted / (28 * len(runs)),
        "corner_max_mm": 1000 * max(r["corner_max_m"] for r in runs.values()),
        "ctr_max_mm": 1000 * max(r["ctr_max_m"] for r in runs.values()),
        "per_seed": runs,
    }
    print(f"G1-M1a-geom numbers: {json.dumps(numbers, default=str)}", flush=True)
    failed = []
    if not seen or accepted / seen < MIN_RATIO[name]:
        failed.append(f"accepted ratio below {MIN_RATIO[name]}")
    if numbers["corner_max_mm"] > 1000 * MAX_CORNER_M:
        failed.append("corner error over 15 mm")
    if numbers["ctr_max_mm"] > 1000 * MAX_CTR_M:
        failed.append(".ctr error over 7 mm")
    assert not failed, (
        f"STOP (docs/PHASE10_CONTRACT.md §10.2 G1-M1a-geom, M0 tolerance missed; report, never a "
        f"new tolerance): {failed}; numbers: {json.dumps(numbers, default=str)}"
    )


# ---------------------------------------------------------------- G1-M1a-img

#: G1-M1a-img constants (``P10:2485-2488``): 4× supersampling, 2 DN noise, 0.7 px blur.
SUPERSAMPLE = 4
NOISE_DN = 2.0
BLUR_PX = 0.7
BACKGROUND_DN = 110.0
#: Texels per cell of the drawn pattern (nearest-neighbour cells; the warp filters them).
TEXELS_PER_CELL = 32
QUIET_CELLS = 2
#: The six tags of the 10 m section: (id, x, where, z); ids avoid the AD-16 ids 186·314·487·548.
IMG_TAGS = (
    (0, 2.0, "left", 1.2),
    (13, 3.4, "right", 2.4),
    (21, 4.8, "left", 2.0),
    (99, 5.5, "ceiling", HEIGHT_M),
    (300, 6.6, "right", 0.9),
    (586, 8.0, "left", 2.7),
)
IMG_SEED = 20261222


@pytest.fixture(scope="module")
def cv2():
    """OpenCV 4.11 through the gate the commands use (an error, never a skip, without it)."""
    from minegs.tags.cv2gate import require_cv2

    return require_cv2()


def pattern_texture(cv2, marker_id: int) -> np.ndarray:
    """The printed tag as a float texture: the marker's 8 × 8 cells (one-cell black border, as
    ``cv2.aruco.generateImageMarker`` draws them) inside a white quiet zone of 2 cells."""
    d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
    cells = np.asarray(cv2.aruco.generateImageMarker(d, int(marker_id), 8, borderBits=1))
    n = 8 + 2 * QUIET_CELLS
    grid = np.full((n, n), 255.0)
    grid[QUIET_CELLS : QUIET_CELLS + 8, QUIET_CELLS : QUIET_CELLS + 8] = cells
    return np.repeat(np.repeat(grid, TEXELS_PER_CELL, axis=0), TEXELS_PER_CELL, axis=1).astype(
        np.float32
    )


def texture_homography(cam: Cam, tag: Tag) -> np.ndarray:
    """Continuous texel coordinates of the tag's texture → continuous pixels of *cam*."""
    n = 8 + 2 * QUIET_CELLS
    cell = SIDE_M / 8
    e1 = (tag.corners[1] - tag.corners[0]) / SIDE_M
    e2 = (tag.corners[3] - tag.corners[0]) / SIDE_M
    origin = tag.ctr - (n / 2) * cell * e1 - (n / 2) * cell * e2
    per_texel = cell / TEXELS_PER_CELL
    M = np.stack([cam.R @ e1 * per_texel, cam.R @ e2 * per_texel, cam.R @ origin + cam.t], axis=1)
    return cam.K @ M


def render_crop(cv2, cam: Cam, tags, textures, rng) -> np.ndarray:
    """The 8-bit gray crop: each tag in front of the camera warped at 4× (``cv2.warpPerspective``,
    pixel-aligned regions only), area-averaged to the crop, blurred 0.7 px, 2 DN noise."""
    w, h = cam.size
    s = SUPERSAMPLE
    img = np.full((h, w), BACKGROUND_DN, np.float64)
    # cv2 coordinates: texel k is at continuous k + 0.5; supersampled pixel x at u = (x + 0.5)/s
    src_to_cont = np.array([[1.0, 0.0, 0.5], [0.0, 1.0, 0.5], [0.0, 0.0, 1.0]])
    cont_to_ss = np.array([[s, 0.0, -0.5], [0.0, s, -0.5], [0.0, 0.0, 1.0]])
    for tag in tags:
        n = 8 + 2 * QUIET_CELLS
        quiet = tag.ctr + (n / 8) * (tag.corners - tag.ctr)  # the quiet zone's corners
        uv, z = project(cam, quiet)
        if np.any(z <= 0.05):
            continue
        x0, y0 = np.floor(uv.min(axis=0)).astype(int) - 1
        x1, y1 = np.ceil(uv.max(axis=0)).astype(int) + 1
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
        if x1 <= x0 or y1 <= y0:
            continue
        roi = np.array([[1.0, 0.0, -s * x0], [0.0, 1.0, -s * y0], [0.0, 0.0, 1.0]])
        H = roi @ cont_to_ss @ texture_homography(cam, tag) @ src_to_cont
        size = (s * (x1 - x0), s * (y1 - y0))
        tex = textures[tag.tag_id]
        val = cv2.warpPerspective(tex, H, size, flags=cv2.INTER_LINEAR, borderValue=0.0)
        cover = cv2.warpPerspective(
            np.ones_like(tex), H, size, flags=cv2.INTER_LINEAR, borderValue=0.0
        )
        shape = (y1 - y0, s, x1 - x0, s)
        val_px = val.astype(np.float64).reshape(shape).mean(axis=(1, 3))
        cover_px = cover.astype(np.float64).reshape(shape).mean(axis=(1, 3))
        region = img[y0:y1, x0:x1]
        img[y0:y1, x0:x1] = region * (1.0 - cover_px) + val_px
    img = cv2.GaussianBlur(img, (0, 0), BLUR_PX)
    img = img + rng.normal(0.0, NOISE_DN, img.shape)
    return np.clip(np.rint(img), 0, 255).astype(np.uint8)


def img_scene() -> tuple[list[Tag], dict[str, int]]:
    tags = [wall_or_ceiling_tag(f"T{i}", x, where, z) for i, x, where, z in IMG_TAGS]
    return tags, {f"T{i}": i for i, *_ in IMG_TAGS}


def img_run(cv2, capture_name: str) -> dict:
    """Render every crop of the capture, detect with the M1a backend, triangulate the accepted
    detections with the exact poses, and compare with the truth."""
    from minegs.tags.detector import (
        DICTIONARY,
        MIN_SIDE_PX,
        ArucoBackend,
        adapt,
        perimeter_rate,
    )

    step = 0.25 if capture_name == "theta_video" else 1.0
    cams = theta_ring("p", np.arange(0.0, 10.0 + 1e-9, step))
    tags, numbers = img_scene()
    textures = {t.tag_id: pattern_texture(cv2, numbers[t.tag_id]) for t in tags}
    by_number = {numbers[t.tag_id]: t for t in tags}
    backend = ArucoBackend(cv2)
    rng = np.random.default_rng(IMG_SEED + (0 if capture_name == "theta_video" else 1))
    observations: dict[str, list[Observation]] = {}
    centres = {}
    wrong_id, wrong_order, corner_px = [], [], []
    n_detections = 0
    for cam in cams:
        centres[cam.centre_id] = cam.C
        gray = render_crop(cv2, cam, tags, textures, rng)
        w, h = cam.size
        for q in adapt(*backend.detect(gray, DICTIONARY, perimeter_rate(w, h))):
            n_detections += 1
            tag = by_number.get(q.marker_id)
            uv = np.asarray(q.corners, float) + 0.5  # AD-6, once
            if tag is None:
                wrong_id.append([cam.image, q.marker_id])
                continue
            truth, _ = project(cam, tag.corners)
            nearest = np.linalg.norm(uv[:, None, :] - truth[None, :, :], axis=2).argmin(axis=1)
            if not np.array_equal(nearest, np.arange(4)):
                wrong_order.append([cam.image, tag.tag_id, nearest.tolist()])
                continue
            corner_px.append(float(np.linalg.norm(uv - truth, axis=1).max()))
            if np.linalg.norm(uv - np.roll(uv, -1, axis=0), axis=1).min() < MIN_SIDE_PX:
                continue  # TH5: below_min_side, never an observation
            observations.setdefault(tag.tag_id, []).append(
                Observation(cam.image, cam.centre_id, cam.K, cam.R, cam.t, uv)
            )
    out = judge(tags, observations, centres)
    # The fixture premise: the tags the exact geometry shows to >= 3 optical centres (visible())
    seen_from: dict[str, set[str]] = {}
    for cam in cams:
        for tag in tags:
            if visible(cam, tag) is not None:
                seen_from.setdefault(tag.tag_id, set()).add(cam.centre_id)
    out.update(
        {
            "premise_tags": sorted(t for t, c in seen_from.items() if len(c) >= 3),
            "capture": capture_name,
            "n_crops": len(cams),
            "n_detections": n_detections,
            "wrong_id": wrong_id,
            "wrong_order": wrong_order,
            "detected_corner_px_max": max(corner_px) if corner_px else None,
            "observations": {t: len(v) for t, v in sorted(observations.items())},
        }
    )
    return out


@pytest.mark.parametrize("capture_name", ["theta_video", "theta_stills"])
def test_g1_m1a_img(cv2, capture_name):
    """G1-M1a-img (``P10:2485-2488``): rendered Theta crops through the M1a detector backend and
    the triangulation core."""
    numbers = img_run(cv2, capture_name)
    numbers["corner_max_mm"] = 1000 * numbers.pop("corner_max_m")
    numbers["ctr_max_mm"] = 1000 * numbers.pop("ctr_max_m")
    print(f"G1-M1a-img numbers: {json.dumps(numbers, default=str)}", flush=True)
    failed = []
    if numbers["wrong_id"]:
        failed.append("a wrong id")
    if numbers["wrong_order"]:
        failed.append("a corner out of order")
    if numbers["corner_max_mm"] > 1000 * MAX_CORNER_M:
        failed.append("corner error over 15 mm")
    if numbers["ctr_max_mm"] > 1000 * MAX_CTR_M:
        failed.append(".ctr error over 7 mm")
    # fixture premise (not a quality threshold): every tag the exact geometry shows to three or
    # more optical centres is accepted, so the tolerances are never judged on an empty set
    missing = [t for t in numbers["premise_tags"] if t in numbers["rejected"]]
    missing += [t for t in numbers["premise_tags"] if t not in numbers["observations"]]
    if missing or not numbers["premise_tags"]:
        failed.append(f"fixture premise: {missing or 'no tag'} not accepted")
    assert not failed, (
        f"STOP (docs/PHASE10_CONTRACT.md §10.2 G1-M1a-img; report, never a new tolerance): "
        f"{failed}; numbers: {json.dumps(numbers, default=str)}"
    )


# ---------------------------------------------------------------- G1-M1a-img, CLI chain
#
# One end-to-end variant (plan WP12): panoramas rendered with the tags → ``minegs ingest video
# frameset --kind video360`` (a folder; Phase 3's own ring crop) → a substituted SfM writing the
# true poses in an SfM frame (no CLI flag substitutes a reconstruction, so ``run_sfm(...,
# executor=...)``) → ``minegs ingest tags detect`` (OpenCV 4.11) → ``minegs ingest tags
# triangulate --sfm`` → ``load_targets_csv`` reads the five-column CSV as tags.json says →
# ``minegs eval register`` accepts it beside a five-column TLS_GLOBAL CSV and recovers the
# transform. The TLS_GLOBAL frame is the scene's own; the SfM frame is a known Sim(3) of it.

CHAIN_PANO = (2400, 1200)  # 2:1, 0.15° per pixel like the 600 px, 90° crops
CHAIN_CROP = 600
CHAIN_PANOS_X = (1.0, 2.0, 3.0, 4.0, 5.0)
CHAIN_Z = 1.4
CHAIN_HALF_WIDTH = 1.2
#: (id, x, wall, z): four wall tags, each seen from every panorama.
CHAIN_TAGS = (
    (5, 2.2, "left", 1.6),
    (40, 2.6, "right", 1.1),
    (77, 3.4, "left", 1.0),
    (123, 3.9, "right", 1.8),
)
#: SfM_from_TLS: scale, rotation (axis, degrees) and translation of the substituted SfM frame.
CHAIN_S = 0.37
CHAIN_AXIS = (0.3, -0.5, 0.8)
CHAIN_DEG = 33.0
CHAIN_T = np.array([4.0, -7.5, 2.25])
PANO_SS = 3


def chain_tag(number: int, x: float, wall: str, z: float) -> Tag:
    s = 1.0 if wall == "left" else -1.0
    return square(f"T{number}", (x, s * CHAIN_HALF_WIDTH, z), (0, -s, 0), (0, 0, -1))


def render_pano(cells_of: dict[str, np.ndarray], tags, C, conv, rng) -> np.ndarray:
    """An equirectangular panorama at *C* (scanner frame = the scene frame) with every tag drawn
    ray by ray (3 × 3 samples per pixel inside each tag's quiet zone), 2 DN noise."""
    from minegs.ingest.common.geometry import dirs_to_equirect_uv, equirect_uv_to_dirs

    W, H = CHAIN_PANO
    img = np.full((H, W), BACKGROUND_DN)
    cell = SIDE_M / 8
    n_cells = 8 + 2 * QUIET_CELLS
    for tag in tags:
        e1 = (tag.corners[1] - tag.corners[0]) / SIDE_M
        e2 = (tag.corners[3] - tag.corners[0]) / SIDE_M
        edge = np.linspace(-0.5, 0.5, 9) * n_cells * cell
        rim = [tag.ctr + a * e1 + b * e2 for a in edge for b in (edge[0], edge[-1])]
        rim += [tag.ctr + a * e1 + b * e2 for b in edge for a in (edge[0], edge[-1])]
        uv = dirs_to_equirect_uv(np.asarray(rim) - C, W, H, conv)
        if np.ptp(uv[:, 0]) > W / 2:
            raise AssertionError(f"{tag.tag_id} straddles the panorama seam; move it")
        u0, v0 = np.floor(uv.min(axis=0)).astype(int) - 1
        u1, v1 = np.ceil(uv.max(axis=0)).astype(int) + 2
        vv, uu = np.mgrid[v0:v1, u0:u1]
        acc = np.zeros(vv.shape)
        offs = (np.arange(PANO_SS) + 0.5) / PANO_SS
        for ou in offs:
            for ov in offs:
                d = equirect_uv_to_dirs(np.stack([uu.ravel() + ou, vv.ravel() + ov], 1), W, H, conv)
                t = ((tag.ctr - C) @ tag.normal) / (d @ tag.normal)
                X = C + d * t[:, None]
                a = (X - tag.ctr) @ e1 / cell + n_cells / 2
                b = (X - tag.ctr) @ e2 / cell + n_cells / 2
                inside = (t > 0) & (a >= 0) & (a < n_cells) & (b >= 0) & (b < n_cells)
                val = np.full(len(d), BACKGROUND_DN)
                ia = np.clip(np.floor(a).astype(int), 0, n_cells - 1)
                ib = np.clip(np.floor(b).astype(int), 0, n_cells - 1)
                val[inside] = cells_of[tag.tag_id][ib[inside], ia[inside]]
                acc += val.reshape(vv.shape)
        img[v0:v1, u0:u1] = acc / PANO_SS**2
    img = img + rng.normal(0.0, NOISE_DN, img.shape)
    gray = np.clip(np.rint(img), 0, 255).astype(np.uint8)
    return np.repeat(gray[:, :, None], 3, axis=2)


def _runner():
    from typer.testing import CliRunner

    try:
        return CliRunner(mix_stderr=False)
    except TypeError:
        return CliRunner()


def _cli(*argv) -> tuple[int, str, str]:
    """One minegs command in process: (exit, stdout, stderr); never a traceback, never exit 1."""
    from minegs.cli.main import app

    res = _runner().invoke(app, [str(a) for a in argv], env={"COLUMNS": "400"})
    err = res.stderr if res.stderr_bytes is not None else ""
    assert "Traceback" not in res.output and "Traceback" not in err, res.output + err
    assert res.exception is None or isinstance(res.exception, SystemExit), res.exc_info
    return res.exit_code, res.stdout, err


def test_g1_m1a_img_end_to_end_through_the_cli(cv2, tmp_path):
    """G1-M1a-img through the commands, with Phase 3's ring crop instead of warpPerspective."""
    from minegs.core.frames import Sim3
    from minegs.core.pointcloud import PointCloud, write_ply
    from minegs.eval.register.initial_alignment import load_targets_csv
    from minegs.ingest.common.colmap_io import Point3D
    from minegs.ingest.common.geometry import PanoConvention
    from minegs.ingest.video.models import load_frameset
    from minegs.ingest.video.sfm.run import run_sfm
    from minegs.site.csvio import points_csv_bytes, read_points_csv
    from PIL import Image

    import phase10_scene as ps

    tags = [chain_tag(*t) for t in CHAIN_TAGS]
    d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
    cells_of = {}
    for tag, (number, *_) in zip(tags, CHAIN_TAGS, strict=True):
        grid = np.full((12, 12), 255.0)
        grid[2:10, 2:10] = np.asarray(cv2.aruco.generateImageMarker(d, number, 8, borderBits=1))
        cells_of[tag.tag_id] = grid
    conv = PanoConvention(az_sign=1, el_flip=False, az_offset_deg=0.0, source="Configured")
    rng = np.random.default_rng(IMG_SEED + 2)
    src = tmp_path / "panoramas"
    src.mkdir()
    centres = {}
    for k, x in enumerate(CHAIN_PANOS_X):
        C = np.array([x, 0.0, CHAIN_Z])
        centres[f"pano_{k:03d}.png"] = C
        Image.fromarray(render_pano(cells_of, tags, C, conv, rng)).save(src / f"pano_{k:03d}.png")

    # Phase 3 frame set from the folder (its own ring crop, Configured convention)
    fs = tmp_path / "fs"
    code, out, err = _cli(
        "ingest",
        "video",
        "frameset",
        src,
        fs,
        "--kind",
        "video360",
        "--blur",
        "0",
        "--hamming",
        "-1",
        "--size",
        CHAIN_CROP,
        "--pano-source",
        "Configured",
        "--pano-vendor",
        "synthetic_360_rig",
    )
    assert code == 0, out + err
    rec_fs, fs_dir = load_frameset(fs)

    # the substituted SfM: the true poses moved into the SfM frame, plus points for register
    S = Sim3(CHAIN_S, ps.rot_axis(CHAIN_AXIS, CHAIN_DEG), CHAIN_T)
    parents = {name: (np.eye(3), C) for name, C in centres.items()}
    poses = {
        n: (S.R @ R, S.apply(C[None, :])[0])
        for n, (R, C) in ps.crop_poses(rec_fs.crops, parents).items()
    }
    gx, gz = np.meshgrid(np.linspace(0.0, 6.0, 25), np.linspace(0.2, 2.8, 9))
    walls = np.concatenate(
        [
            np.stack([gx.ravel(), s * CHAIN_HALF_WIDTH + 0 * gx.ravel(), gz.ravel()], 1)
            for s in (1.0, -1.0)
        ]
    )
    walls_sfm = S.apply(walls)

    def add_points(model):
        model.points3D = {
            i + 1: Point3D(i + 1, p, np.array([128, 128, 128])) for i, p in enumerate(walls_sfm)
        }

    _, sfm = run_sfm(fs_dir, tmp_path / "sfm", executor=ps.PoseSfm(poses, edit=add_points))

    # detect (real OpenCV) and triangulate, both through the CLI
    code, out, err = _cli(
        "ingest", "tags", "detect", fs_dir, "--family", "tag36h11", "--out-root", tmp_path / "det"
    )
    assert code == 0, out + err
    (det,) = sorted((tmp_path / "det").glob("det_*"))
    code, out, err = _cli(
        "ingest", "tags", "triangulate", det, "--sfm", sfm, "--out-root", tmp_path / "tags"
    )
    assert code == 0, out + err
    assert out.splitlines()[0].startswith("360 preconditions (TH7-TH10): "), out
    assert out.splitlines()[0].endswith("; pass"), out
    (tag_dir,) = sorted((tmp_path / "tags").glob("tags_*"))
    record = json.loads((tag_dir / "tags.json").read_text(encoding="utf-8"))

    # tolerances in the scene (TLS_GLOBAL) frame: the SfM values moved back by S⁻¹
    S_inv = S.inverse()
    errors = {}
    for tag in tags:
        (entry,) = [e for e in record["tags"] if e["tag_id"] == tag.tag_id]
        assert entry["status"] == "accepted", entry
        got = S_inv.apply(np.array([entry["corners"][c] for c in CORNERS]))
        ctr = S_inv.apply(np.asarray(entry["ctr"])[None, :])[0]
        errors[tag.tag_id] = {
            "corner_mm": 1000 * float(np.linalg.norm(got - tag.corners, axis=1).max()),
            "ctr_mm": 1000 * float(np.linalg.norm(ctr - tag.ctr)),
            "n_centres": entry["n_centres"],
        }
    print(f"G1-M1a-img CLI chain numbers: {json.dumps(errors)}", flush=True)
    assert all(e["corner_mm"] <= 1000 * MAX_CORNER_M for e in errors.values()), errors
    assert all(e["ctr_mm"] <= 1000 * MAX_CTR_M for e in errors.values()), errors

    # the five-column CSV reads back through load_targets_csv as tags.json says (bit for bit)
    targets = tag_dir / "targets_SFM_INTERNAL.csv"
    loaded = load_targets_csv(targets)
    assert set(loaded) == {f"{t.tag_id}.ctr" for t in tags}
    for e in record["tags"]:
        assert tuple(float(v) for v in loaded[f"{e['tag_id']}.ctr"]) == tuple(e["ctr"])
    assert read_points_csv(targets, frame="SFM_INTERNAL", kind="ctr")

    # eval register accepts both five-column CSVs and recovers S⁻¹
    tls = tmp_path / "targets_TLS_GLOBAL_control.csv"
    tls.write_bytes(points_csv_bytes({f"{t.tag_id}.ctr": t.ctr for t in tags}, "TLS_GLOBAL", "ctr"))
    ref = write_ply(PointCloud(walls, frame="TLS_GLOBAL"), tmp_path / "ref.ply", xyz_dtype="f8")
    reg = tmp_path / "reg"
    code, out, err = _cli(
        "eval",
        "register",
        sfm,
        reg,
        "--basis",
        "known_target",
        "--targets",
        targets,
        "--targets-tls",
        tls,
        "--reference-ply",
        ref,
    )
    assert code == 0, out + err
    registration = json.loads((reg / "registration.json").read_text(encoding="utf-8"))
    assert abs(registration["scale"] * CHAIN_S - 1.0) < 1e-3, registration["scale"]
    T = np.asarray(registration["T_tls_from_sfm"], float)
    moved = (T[:3, :3] @ walls_sfm.T).T + T[:3, 3]
    assert float(np.linalg.norm(moved - walls, axis=1).max()) < 0.01
