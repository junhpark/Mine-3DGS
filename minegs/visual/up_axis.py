"""The display up axis of a visual run (docs/PHASE9_CONTRACT.md AD-7, §5.6, #3).

A visual model lives in ``SFM_INTERNAL``: the SfM reconstruction's own axes, whose "up" is
wherever the first cameras happened to point. The viewer turns the scene so the cameras' mean up
points along its +z. That turn is a rotation only (det +1, no scale, no translation), it is
recorded in ``visual.json`` (``display``), and the model file on disk is never turned
(``applied_to_model_file: false``).

Method ``mean_camera_up_v1`` (the method itself is a V1 decision recorded in §12.2):

1. For each registered image of the SfM model, the camera's up in the world is its ``-y`` axis
   (COLMAP cameras look along ``+z`` with ``+y`` down): ``up_w = R_world_from_cam @ (0, -1, 0)``.
   A 360 run's crops count one by one; crops at pitch 0 share their panorama's up, so this
   equals the per-panorama mean.
2. ``mean_up`` is the unweighted mean of those unit vectors (recorded as is, not normalised).
   If its norm is below 1e-6 the cameras' ups cancel out and there is no axis to estimate:
   ``ContractError``, raised before the visual run writes anything.
3. ``R`` is the minimal rotation taking ``u = mean_up / |mean_up|`` to ``+z``: about the axis
   ``u × z`` by the angle between them (Rodrigues). When ``u`` and ``z`` are (anti)parallel the
   axis is undefined: ``u`` along ``+z`` gives the identity, ``u`` along ``-z`` a half turn
   about world ``x`` (a rotation, never the reflection ``diag(1, 1, -1)``).

This is a display aid. It does not correct a camera whose own up is not the gravity up (a
stitched 360 video without horizon correction keeps the body's up, §5.6); it only records.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.frames import quat_to_rotmat
from minegs.ingest.common.colmap_io import ColmapModel
from minegs.visual.records import DisplayBlock, DisplayInputs

UP_AXIS_METHOD = "mean_camera_up_v1"
#: Below this norm the mean of the cameras' unit up vectors has no direction.
DEGENERATE_MEAN_NORM = 1e-6
#: Below this sine of the angle between ``u`` and ``+z`` the rotation axis ``u × z`` is too
#: short to normalise reliably; ``u`` is then taken as parallel or antiparallel to ``+z``.
_PARALLEL_SINE = 1e-9

_CAMERA_UP = np.array([0.0, -1.0, 0.0])
_Z = np.array([0.0, 0.0, 1.0])
#: A half turn about world x: maps -z to +z with det +1.
_HALF_TURN_X = np.diag([1.0, -1.0, -1.0])


@dataclass(frozen=True)
class UpAxis:
    """The estimated display rotation and what it was computed from."""

    #: 3×3 rotation (row-major) with ``rotation @ normalise(mean_up) == +z``.
    rotation: list[list[float]]
    method: str
    camera_count: int
    #: The unweighted mean of the cameras' unit up vectors, before normalisation.
    mean_up: list[float]

    def display_block(self) -> DisplayBlock:
        """``VisualRunRecord.display`` (§4.2); the model file is never turned."""
        return DisplayBlock(
            up_axis_rotation=self.rotation,
            method=self.method,
            inputs=DisplayInputs(camera_count=self.camera_count, mean_up=self.mean_up),
            applied_to_model_file=False,
        )


def rotation_to_z(u: np.ndarray) -> np.ndarray:
    """The minimal rotation (det +1) taking the unit vector ``u`` to ``+z``."""
    u = np.asarray(u, dtype=np.float64)
    axis = np.cross(u, _Z)
    s = float(np.linalg.norm(axis))
    c = float(u @ _Z)
    if s < _PARALLEL_SINE:
        return np.eye(3) if c > 0 else _HALF_TURN_X.copy()
    k = axis / s
    K = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    theta = float(np.arctan2(s, c))
    return np.eye(3) + np.sin(theta) * K + (1.0 - np.cos(theta)) * (K @ K)


def estimate_up_axis(model: ColmapModel) -> UpAxis:
    """``mean_camera_up_v1`` over every registered image of ``model`` (see the module text).

    ``model`` is the digest-covered TXT model (``check_sfm`` passed). Refuses with
    ``ContractError`` a model with no registered image, a non-finite camera rotation, and
    camera ups whose mean has no direction.
    """
    images = list(model.images.values())
    if not images:
        raise ContractError(
            "the SfM model has no registered image, so there is no camera up to estimate the "
            "display up axis from (docs/PHASE9_CONTRACT.md §5.6)"
        )
    ups = np.array([quat_to_rotmat(im.qvec).T @ _CAMERA_UP for im in images])
    if not np.all(np.isfinite(ups)):
        bad = [im.name for im, up in zip(images, ups, strict=True) if not np.all(np.isfinite(up))]
        raise ContractError(
            f"the SfM model has camera rotations that are not finite ({', '.join(bad[:5])}); "
            "no display up axis can be estimated (docs/PHASE9_CONTRACT.md §5.6)"
        )
    mean_up = ups.mean(axis=0)
    norm = float(np.linalg.norm(mean_up))
    if norm < DEGENERATE_MEAN_NORM:
        raise ContractError(
            f"the up vectors of the {len(images)} registered cameras cancel out (norm of their "
            f"mean {norm:.1e}, below {DEGENERATE_MEAN_NORM:.0e}): there is no display up axis "
            "to estimate (docs/PHASE9_CONTRACT.md §5.6); nothing was written"
        )
    R = rotation_to_z(mean_up / norm)
    return UpAxis(
        rotation=R.tolist(),
        method=UP_AXIS_METHOD,
        camera_count=len(images),
        mean_up=mean_up.tolist(),
    )


__all__ = [
    "DEGENERATE_MEAN_NORM",
    "UP_AXIS_METHOD",
    "UpAxis",
    "estimate_up_axis",
    "rotation_to_z",
]
