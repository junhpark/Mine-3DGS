"""The COLMAP text model as ``tags triangulate`` reads it: ``cameras.txt`` and ``images.txt`` only
(docs/PHASE10_CONTRACT.md §8.2, P10-T20, P10-T22, P10-T23).

The 360 preconditions (TH7–TH10) and the corner triangulation take the intrinsics and poses
from ``cameras.txt`` and ``images.txt``, which the SfM record's ``model_sha256`` covers (with
``points3D.txt``, which is not needed here). ``rigs.txt``, ``frames.txt`` and
``rig_config.json`` are never opened (P10-T20): ``minegs.ingest.common.colmap_io.read_model``
parses ``rigs.txt``/``frames.txt`` whenever they exist, with bare ``int()``/``float()``, so it is
not used. Every defect of the two files is a ``ContractError`` (exit 2) naming the file and line.

``images.txt`` is read as COLMAP's ``ReadImagesText`` reads it: a header line (blank and ``#``
lines are skipped before it) followed by exactly one POINTS2D line, which may be empty and is
not parsed. The image name is the rest of the header line after the camera id.

The ``Camera`` and ``Image`` dataclasses are ``colmap_io``'s, so poses mean what they mean
everywhere else in minegs (``cam_from_world`` as (qw, qx, qy, qz, tx, ty, tz)).
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from minegs.core.errors import ContractError, FrameError
from minegs.ingest.common.colmap_io import CAMERA_MODELS, Camera, Image

CAMERAS_FILE = "cameras.txt"
IMAGES_FILE = "images.txt"
#: §7.1 / §8.2: the camera models triangulation accepts; any other is refused, never ignored.
PINHOLE_MODELS: tuple[str, ...] = ("PINHOLE", "SIMPLE_PINHOLE")


@dataclass(frozen=True)
class TextModel:
    """The cameras and registered images of one COLMAP text model."""

    directory: Path
    cameras: dict[int, Camera]
    images: dict[int, Image]

    def by_name(self) -> dict[str, Image]:
        return {im.name: im for im in self.images.values()}


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ContractError(f"{path} is missing; it is not a COLMAP text model") from None
    except (OSError, UnicodeDecodeError) as e:
        raise ContractError(f"{path} cannot be read as COLMAP text ({e})") from None


def _int(tok: str, what: str, where: str) -> int:
    try:
        return int(tok)
    except ValueError:
        raise ContractError(f"{where}: {what} {tok!r} is not an integer") from None


def _float(tok: str, what: str, where: str) -> float:
    try:
        v = float(tok)
    except ValueError:
        raise ContractError(f"{where}: {what} {tok!r} is not a number") from None
    if not math.isfinite(v):
        raise ContractError(f"{where}: {what} {tok!r} is not a finite number")
    return v


def _data_lines(text: str) -> Iterator[tuple[int, str]]:
    for n, line in enumerate(text.splitlines(), start=1):
        s = line.strip()
        if s and not s.startswith("#"):
            yield n, s


def read_cameras(path: str | Path) -> dict[int, Camera]:
    """``cameras.txt``: ``CAMERA_ID MODEL WIDTH HEIGHT PARAMS[]`` per line."""
    path = Path(path)
    cameras: dict[int, Camera] = {}
    for n, line in _data_lines(_text(path)):
        where = f"{path} line {n}"
        tok = line.split()
        if len(tok) < 4:
            raise ContractError(f"{where}: a camera line is CAMERA_ID MODEL WIDTH HEIGHT PARAMS[]")
        cid = _int(tok[0], "camera id", where)
        model = tok[1]
        width = _int(tok[2], "width", where)
        height = _int(tok[3], "height", where)
        if width <= 0 or height <= 0:
            raise ContractError(f"{where}: camera {cid} has size {width}x{height}")
        params = [_float(t, "parameter", where) for t in tok[4:]]
        expected = CAMERA_MODELS.get(model)
        if expected is not None and len(params) != expected:
            raise ContractError(
                f"{where}: camera {cid} ({model}) has {len(params)} parameters, not {expected}"
            )
        if cid in cameras:
            raise ContractError(f"{where}: camera id {cid} appears twice")
        cameras[cid] = Camera(cid, model, width, height, params)
    return cameras


def read_images(path: str | Path) -> dict[int, Image]:
    """``images.txt``: ``IMAGE_ID QW QX QY QZ TX TY TZ CAMERA_ID NAME`` and a POINTS2D line."""
    path = Path(path)
    lines = _text(path).splitlines()
    images: dict[int, Image] = {}
    names: set[str] = set()
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        n = i + 1
        i += 1
        if not s or s.startswith("#"):
            continue
        i += 1  # the POINTS2D line that follows (possibly empty) is not used here
        where = f"{path} line {n}"
        tok = s.split(maxsplit=9)
        if len(tok) != 10:
            raise ContractError(
                f"{where}: an image line is IMAGE_ID QW QX QY QZ TX TY TZ CAMERA_ID NAME"
            )
        iid = _int(tok[0], "image id", where)
        q = np.array([_float(t, "quaternion value", where) for t in tok[1:5]])
        t = np.array([_float(v, "translation value", where) for v in tok[5:8]])
        cid = _int(tok[8], "camera id", where)
        name = tok[9]
        if iid in images:
            raise ContractError(f"{where}: image id {iid} appears twice")
        if name in names:
            raise ContractError(f"{where}: image {name} appears twice")
        image = Image(iid, q, t, cid, name)
        try:
            image.cam_from_world  # noqa: B018 -- validates the quaternion
        except FrameError as e:
            raise ContractError(f"{where}: image {name} has no valid rotation ({e})") from None
        images[iid] = image
        names.add(name)
    return images


def read_text_model(model_dir: str | Path) -> TextModel:
    """The cameras and images of the model in *model_dir*; every image's camera must exist."""
    d = Path(model_dir)
    cameras = read_cameras(d / CAMERAS_FILE)
    images = read_images(d / IMAGES_FILE)
    for im in images.values():
        if im.camera_id not in cameras:
            raise ContractError(
                f"{d / IMAGES_FILE}: image {im.name} names camera {im.camera_id}, which "
                f"{CAMERAS_FILE} does not have"
            )
    return TextModel(directory=d, cameras=cameras, images=images)


def require_pinhole(model: TextModel) -> list[str]:
    """§8.2 / P10-T22: every camera is PINHOLE or SIMPLE_PINHOLE; the models found, sorted.

    A distortion model (SIMPLE_RADIAL, OPENCV, …) is refused instead of being read as a pinhole
    camera, which would silently drop its distortion (``colmap_io.Camera.K`` treats
    SIMPLE_RADIAL like SIMPLE_PINHOLE).
    """
    bad = sorted((c.id, c.model) for c in model.cameras.values() if c.model not in PINHOLE_MODELS)
    if bad:
        shown = ", ".join(f"camera {cid} {m}" for cid, m in bad)
        raise ContractError(
            f"camera_model_not_pinhole: the SfM model at {model.directory} has {shown}; tags are "
            "triangulated with PINHOLE or SIMPLE_PINHOLE cameras only (a distortion model is "
            "never ignored silently). Reconstruct with a pinhole camera model, e.g. `minegs "
            "ingest video sfm --fix-intrinsics` for a 360 frame set (docs/PHASE10_CONTRACT.md "
            "§8.2, P10-T22)"
        )
    if not model.cameras:
        raise ContractError(f"the SfM model at {model.directory} has no camera")
    return sorted({c.model for c in model.cameras.values()})


def intrinsics(camera: Camera) -> tuple[float, float, float, float]:
    """``(fx, fy, cx, cy)`` of a PINHOLE or SIMPLE_PINHOLE camera (continuous convention, AD-6)."""
    if camera.model == "PINHOLE":
        fx, fy, cx, cy = camera.params
    elif camera.model == "SIMPLE_PINHOLE":
        f, cx, cy = camera.params
        fx = fy = f
    else:  # require_pinhole runs first; reaching this is a bug
        raise AssertionError(f"intrinsics of a {camera.model} camera")
    if fx <= 0 or fy <= 0:
        raise ContractError(f"camera {camera.id} has a focal length that is not positive")
    return float(fx), float(fy), float(cx), float(cy)


def k_matrix(camera: Camera) -> np.ndarray:
    fx, fy, cx, cy = intrinsics(camera)
    return np.array([[fx, 0.0, cx], [0.0, fy, cy], [0.0, 0.0, 1.0]])


__all__ = [
    "CAMERAS_FILE",
    "IMAGES_FILE",
    "PINHOLE_MODELS",
    "TextModel",
    "intrinsics",
    "k_matrix",
    "read_cameras",
    "read_images",
    "read_text_model",
    "require_pinhole",
]
