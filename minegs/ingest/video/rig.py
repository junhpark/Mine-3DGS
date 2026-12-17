"""360 crops of one frame -> COLMAP rig (§6.2). Same maths as the E57 ring crop; here the
frame's pose is unknown (SfM estimates rig_from_world) but the sensor_from_rig extrinsics
are exact because K and the crop rotations are synthetic. Emits COLMAP's
``rig_config.json`` (for ``colmap rig_configurator``) and our own ``Rig`` objects."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.frames import SE3
from minegs.ingest.common import colmap_io
from minegs.ingest.common.equirect import RingCropSpec


def rig_from_ring(spec: RingCropSpec, camera_ids: list[int] | None = None) -> colmap_io.Rig:
    crops = spec.crops()
    cam_ids = camera_ids or list(range(1, len(crops) + 1))
    ref = crops[0]
    T_scanner_from_ref = SE3(ref.R_scanner_from_cam, np.zeros(3))
    sensors = [colmap_io.RigSensor(cam_ids[0], None)]
    for view, cid in zip(crops[1:], cam_ids[1:], strict=True):
        T_scanner_from_cam = SE3(view.R_scanner_from_cam, np.zeros(3))
        cam_from_ref = T_scanner_from_cam.inverse() @ T_scanner_from_ref
        sensors.append(colmap_io.RigSensor(cid, cam_from_ref))
    return colmap_io.Rig(1, sensors)


def rig_config_json(spec: RingCropSpec, image_prefixes: list[str] | None = None) -> list[dict]:
    """COLMAP ``rig_config.json``: one rig, one camera per crop, cam_from_rig from the ring.

    The default prefix of a view is ``<view>/<view>_``, the head of the names
    ``cut_ring_crops`` writes (Phase 10 P10-14 b). COLMAP groups into one rig frame the images
    whose names are equal once their prefix is removed, so with this prefix the crops of one
    panorama form one frame; with the bare directory every crop was a frame of its own.
    """
    crops = spec.crops()
    prefixes = image_prefixes or [f"{v.name}/{v.name}_" for v in crops]
    rig = rig_from_ring(spec)
    cams = []
    for view, prefix, sensor in zip(crops, prefixes, rig.sensors, strict=True):
        entry: dict = {"image_prefix": prefix}
        if sensor.sensor_from_rig is None:
            entry["ref_sensor"] = True
        else:
            entry["cam_from_rig_rotation"] = sensor.sensor_from_rig.quat().tolist()
            entry["cam_from_rig_translation"] = sensor.sensor_from_rig.t.tolist()
        K = spec.K()
        entry["camera_model_name"] = "PINHOLE"
        entry["camera_params"] = [float(K[0, 0]), float(K[1, 1]), float(K[0, 2]), float(K[1, 2])]
        del view
        cams.append(entry)
    return [{"cameras": cams}]


def write_rig_config(
    spec: RingCropSpec, path: str | Path, image_prefixes: list[str] | None = None
) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rig_config_json(spec, image_prefixes), indent=2), encoding="utf-8")
    return path


def rig_config_from_crops(crops: list) -> list[dict]:
    """COLMAP ``rig_config.json`` derived from the crop records, not from a directory listing.

    The ring spec says what a crop *would* be; the records say what each crop is. Deriving the
    rig from the records is what keeps the two from drifting: a crop cut at a different yaw, or
    a view whose images were replaced, changes the rig this produces instead of being silently
    described by the old one. ``check_frameset`` has already tied each record to the bytes of
    its crop.

    ``image_prefix`` is ``<view>/<view>_`` (Phase 10 P10-14 b), read off the records. COLMAP
    puts into one rig frame the images whose names are equal once their prefix is removed, so
    the crops of one panorama, named ``<view>/<view>_<stem>.png``, form one frame. A frame set
    written before that change names its crops ``<view>/<stem>_<view>.png``; no image matches
    the new prefix, so such a set is refused here, before COLMAP runs, and has to be rebuilt.
    ``check_frameset`` does not refuse it, because ``dataset from-sfm`` still reads such sets.
    Every crop is checked, so one stray name among new ones is refused by its name too.
    """
    from minegs.core.frames import SE3
    from minegs.ingest.common.equirect import CropView, RingCropSpec

    by_view: dict[str, object] = {}
    for crop in crops:
        prefix = f"{crop.view}/{crop.view}_"
        if not crop.name.startswith(prefix):
            raise ContractError(
                f"crop {crop.name} (view {crop.view}) does not start with {prefix!r}, so the "
                "rig's image_prefix cannot bind it to the other crops of its panorama. Since "
                "P10-14, 360 crops are named <view>/<view>_<stem>.png; a frame set written "
                "before P10-14 names them <view>/<stem>_<view>.png and has to be rebuilt with "
                "`minegs ingest video frameset`."
            )
        by_view.setdefault(crop.view, crop)
    if not by_view:
        raise ValueError("no crop records to build a rig from")
    views = list(by_view.values())

    def rotation(crop) -> SE3:
        spec = RingCropSpec(n_yaw=1, fov_deg=90.0, width=crop.width, height=crop.height)
        view = CropView(crop.view, crop.yaw_deg, crop.pitch_deg, spec)
        return SE3(view.R_scanner_from_cam, np.zeros(3))

    ref = views[0]
    T_ref = rotation(ref)
    cams = []
    for crop in views:
        entry: dict = {"image_prefix": f"{crop.view}/{crop.view}_"}
        if crop is ref:
            entry["ref_sensor"] = True
        else:
            cam_from_ref = rotation(crop).inverse() @ T_ref
            entry["cam_from_rig_rotation"] = cam_from_ref.quat().tolist()
            entry["cam_from_rig_translation"] = cam_from_ref.t.tolist()
        entry["camera_model_name"] = "PINHOLE"
        entry["camera_params"] = crop.camera_params()
        cams.append(entry)
    return [{"cameras": cams}]


def write_rig_config_from_crops(crops: list, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rig_config_from_crops(crops), indent=2), encoding="utf-8")
    return path
