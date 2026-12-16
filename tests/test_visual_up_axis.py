"""The display up axis (docs/PHASE9_CONTRACT.md AD-7, §5.6; V-T29, V1 part).

``mean_camera_up_v1``: each registered camera's up is its ``-y`` axis in the world; their
unweighted mean, normalised, is turned to ``+z`` by the minimal rotation (det +1). The rotation is
recorded (``display``), never applied to the model file. Cameras whose ups cancel out are refused.
"""

from __future__ import annotations

import json
import math

import numpy as np
import pytest
from minegs.core.errors import ContractError
from minegs.core.frames import SE3
from minegs.ingest.common.colmap_io import Camera, ColmapModel, Image, read_model, write_model
from minegs.visual.records import DisplayBlock
from minegs.visual.up_axis import (
    DEGENERATE_MEAN_NORM,
    UP_AXIS_METHOD,
    UpAxis,
    estimate_up_axis,
    rotation_to_z,
)
from minegs.viz.wording import visual_key_violations, visual_violations

Z = np.array([0.0, 0.0, 1.0])


def _unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def _basis(g: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Two unit vectors that complete ``g`` to an orthonormal basis."""
    helper = np.array([1.0, 0.0, 0.0]) if abs(g[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    a = _unit(np.cross(g, helper))
    return a, np.cross(g, a)


def _camera_pose(up: np.ndarray, forward: np.ndarray) -> np.ndarray:
    """``R_world_from_cam`` of a COLMAP camera (x right, y down, z forward) with this up."""
    z_c = _unit(forward)
    y_c = -_unit(up)
    x_c = np.cross(y_c, z_c)
    return np.column_stack([x_c, y_c, z_c])


def _model(poses: list[np.ndarray]) -> ColmapModel:
    cam = Camera(1, "PINHOLE", 64, 48, [50.0, 50.0, 32.0, 24.0])
    images = {
        i + 1: Image.from_world_from_cam(
            i + 1, SE3(R, np.array([0.1 * i, -0.2 * i, 0.3])), 1, f"frame_{i:03d}.png"
        )
        for i, R in enumerate(poses)
    }
    return ColmapModel({1: cam}, images, {})


def _ring(up, n: int = 12, pitch_deg: float = 0.0) -> ColmapModel:
    """``n`` cameras turning about ``up``, each pitched by the same angle (roll 0)."""
    g = _unit(up)
    a, b = _basis(g)
    poses = []
    for k in range(n):
        yaw = 2 * math.pi * k / n
        horizontal = math.cos(yaw) * a + math.sin(yaw) * b
        p = math.radians(pitch_deg)
        forward = math.cos(p) * horizontal + math.sin(p) * g
        cam_up = -math.sin(p) * horizontal + math.cos(p) * g
        poses.append(_camera_pose(cam_up, forward))
    return _model(poses)


def _assert_rotation(R: np.ndarray) -> None:
    assert R.shape == (3, 3)
    np.testing.assert_allclose(R @ R.T, np.eye(3), atol=1e-12)
    assert abs(np.linalg.det(R) - 1.0) < 1e-12  # a rotation, not a reflection


def test_upright_cameras_need_no_turn():
    """A horizontal ring in a +z-up world: the camera up is -y, so the rotation is the identity."""
    up = estimate_up_axis(_ring(Z))
    R = np.array(up.rotation)
    np.testing.assert_allclose(R, np.eye(3), atol=1e-12)
    np.testing.assert_allclose(up.mean_up, Z, atol=1e-12)
    assert up.camera_count == 12
    assert up.method == UP_AXIS_METHOD == "mean_camera_up_v1"


@pytest.mark.parametrize(
    "world_up",
    [
        (1.0, 2.0, 3.0),
        (1.0, 0.0, 0.0),
        (0.0, -1.0, 0.2),
        (-0.3, 0.4, -0.8),
        (0.0, 0.0, -1.0),
        (1e-10, 0.0, -1.0),  # almost antiparallel: the axis u x z is too short to normalise
        (0.0, 1e-10, 1.0),  # almost parallel
        (0.0, 0.0, 1.0),
    ],
)
@pytest.mark.parametrize("pitch_deg", [0.0, -25.0])
def test_the_mean_up_is_turned_to_plus_z_by_the_minimal_rotation(world_up, pitch_deg):
    """V-T29: orthonormal, det +1, maps the cameras' up to +z, by the smallest angle."""
    g = _unit(world_up)
    up = estimate_up_axis(_ring(g, pitch_deg=pitch_deg))
    R = np.array(up.rotation)
    _assert_rotation(R)
    np.testing.assert_allclose(_unit(up.mean_up), g, atol=1e-9)
    np.testing.assert_allclose(R @ g, Z, atol=1e-8)
    # minimal: the turn angle is the angle between the up and +z ...
    angle = math.acos(max(-1.0, min(1.0, (np.trace(R) - 1.0) / 2.0)))
    assert angle == pytest.approx(math.acos(float(np.clip(g @ Z, -1, 1))), abs=1e-6)
    # ... about an axis perpendicular to both (it stays where it is)
    axis = np.cross(g, Z)
    if np.linalg.norm(axis) > 1e-6:
        np.testing.assert_allclose(R @ axis, axis, atol=1e-9)


def test_an_upside_down_capture_is_a_half_turn_about_x_not_a_mirror():
    up = estimate_up_axis(_ring((0.0, 0.0, -1.0)))
    R = np.array(up.rotation)
    np.testing.assert_array_equal(R, np.diag([1.0, -1.0, -1.0]))
    assert np.linalg.det(R) == pytest.approx(1.0)
    np.testing.assert_allclose(R @ np.array([0.0, 0.0, -1.0]), Z)


def test_the_mean_is_unweighted_over_every_registered_camera():
    """Three cameras with up +z and one with up +x: mean (1/4, 0, 3/4), recorded unnormalised."""
    x = np.array([1.0, 0.0, 0.0])
    poses = [_camera_pose(Z, (np.cos(t), np.sin(t), 0.0)) for t in (0.0, 2.0, 4.0)]
    poses.append(_camera_pose(x, (0.0, 1.0, 0.0)))
    up = estimate_up_axis(_model(poses))
    np.testing.assert_allclose(up.mean_up, [0.25, 0.0, 0.75], atol=1e-12)
    assert up.camera_count == 4
    R = np.array(up.rotation)
    _assert_rotation(R)
    np.testing.assert_allclose(R @ _unit([0.25, 0.0, 0.75]), Z, atol=1e-12)
    assert not np.allclose(R, np.eye(3), atol=1e-3)  # the one tilted camera counts


@pytest.mark.parametrize("seed", range(5))
def test_rotation_to_z_on_random_directions(seed):
    rng = np.random.default_rng(seed)
    for _ in range(200):
        u = _unit(rng.normal(size=3))
        R = rotation_to_z(u)
        _assert_rotation(R)
        np.testing.assert_allclose(R @ u, Z, atol=1e-12)
        angle = math.acos(max(-1.0, min(1.0, (np.trace(R) - 1.0) / 2.0)))
        assert angle == pytest.approx(math.acos(float(np.clip(u @ Z, -1, 1))), abs=1e-6)


def test_cameras_whose_ups_cancel_out_are_refused():
    upright = [_camera_pose(Z, (1.0, 0.0, 0.0)), _camera_pose(Z, (0.0, 1.0, 0.0))]
    flipped = [_camera_pose(-Z, (1.0, 0.0, 0.0)), _camera_pose(-Z, (0.0, 1.0, 0.0))]
    with pytest.raises(ContractError) as ei:
        estimate_up_axis(_model(upright + flipped))
    msg = " ".join(str(ei.value).split())
    assert "up vectors of the 4 registered cameras cancel out" in msg
    assert "nothing was written" in msg
    assert DEGENERATE_MEAN_NORM == 1e-6


def test_a_model_without_registered_images_is_refused():
    with pytest.raises(ContractError, match="no registered image"):
        estimate_up_axis(ColmapModel({}, {}, {}))


def test_a_non_finite_camera_rotation_is_refused():
    model = _ring(Z, n=3)
    model.images[2].qvec = np.array([np.nan, 0.0, 0.0, 1.0])
    with pytest.raises(ContractError, match=r"not finite \(frame_001\.png\)"):
        estimate_up_axis(model)


def test_the_estimate_reads_the_txt_model_as_written(tmp_path):
    """The input is the digest-covered TXT model (``read_model``); writing it changes nothing."""
    model = _ring((0.2, -0.5, 1.0), n=7, pitch_deg=10.0)
    write_model(model, tmp_path)
    before = sorted((p.name, p.read_bytes()) for p in tmp_path.iterdir())
    from_txt = estimate_up_axis(read_model(tmp_path))
    direct = estimate_up_axis(model)
    np.testing.assert_allclose(from_txt.rotation, direct.rotation, atol=1e-8)
    assert from_txt.camera_count == 7
    assert sorted((p.name, p.read_bytes()) for p in tmp_path.iterdir()) == before


def test_the_estimate_is_recorded_as_the_display_block():
    """§4.2 ``display``: rotation, method, inputs; the model file is not turned."""
    up = estimate_up_axis(_ring((1.0, 2.0, 3.0)))
    block = up.display_block()
    assert isinstance(block, DisplayBlock)
    assert block.applied_to_model_file is False
    assert block.method == "mean_camera_up_v1"
    assert block.inputs.camera_count == 12
    assert block.inputs.mean_up == up.mean_up
    assert block.up_axis_rotation == up.rotation
    dumped = block.model_dump(mode="json")
    assert json.loads(json.dumps(dumped)) == {
        "up_axis_rotation": up.rotation,
        "method": "mean_camera_up_v1",
        "inputs": {"camera_count": 12, "mean_up": up.mean_up},
        "applied_to_model_file": False,
    }
    assert visual_key_violations(["up_axis_rotation", "method", "camera_count", "mean_up"]) == []
    assert visual_violations([block.method]) == []


def test_the_record_refuses_what_the_estimate_must_never_produce():
    """The schema side of V-T29: a reflection or a non-rotation does not validate."""
    good = estimate_up_axis(_ring(Z))
    for bad in (np.diag([1.0, 1.0, -1.0]), np.diag([1.0, 2.0, 1.0])):
        tampered = UpAxis(bad.tolist(), good.method, good.camera_count, good.mean_up)
        with pytest.raises(ValueError):
            tampered.display_block()
