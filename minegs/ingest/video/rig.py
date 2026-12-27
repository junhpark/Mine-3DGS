"""360 crops of one frame -> COLMAP rig (§6.2). Same maths as the E57 ring crop; here the
frame's pose is unknown (SfM estimates rig_from_world) but the sensor_from_rig extrinsics
are exact because K and the crop rotations are synthetic. Emits COLMAP's
``rig_config.json`` (for ``colmap rig_configurator``) and our own ``Rig`` objects.

``measure_rig_relation`` is the other direction: how far a finished model is from the relation
the records configured (docs/PHASE10_CONTRACT.md P10-36). ``crop_k_deviation`` asks the same of K."""

from __future__ import annotations

import itertools
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.frames import SE3
from minegs.ingest.common import colmap_io
from minegs.ingest.common.equirect import CropView, RingCropSpec

RIG_CONFIG_FILE = "rig_config.json"

#: How far the rig relation of a finished model may be from the configured one (P10-36): degrees,
#: and parts of the median panorama step. They only have to exceed the rounding of a text file (a
#: kept relation written with 17 digits came back within 1.2e-13 deg and 1.3e-10 of a step, and
#: the smallest real move COLMAP made was 0.007 deg and 1.3e-3 of a step). They say nothing about
#: accuracy, and they are not TH rows.
RIG_ROTATION_TOL_DEG = 1e-6
RIG_TRANSLATION_TOL_STEP = 1e-6

#: TH7's limit and formula (docs/PHASE10_CONTRACT.md §5.1): ``|K_model / K_crop - 1|``.
CROP_K_TOL = 1e-6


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


def _pano_from_cam(crop) -> SE3:
    """The crop's pose in its panorama, from its yaw and pitch; every crop shares the centre."""
    spec = RingCropSpec(n_yaw=1, fov_deg=90.0, width=crop.width, height=crop.height)
    view = CropView(crop.view, crop.yaw_deg, crop.pitch_deg, spec)
    return SE3(view.R_scanner_from_cam, np.zeros(3))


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

    ref = views[0]
    T_ref = _pano_from_cam(ref)
    cams = []
    for crop in views:
        entry: dict = {"image_prefix": f"{crop.view}/{crop.view}_"}
        if crop is ref:
            entry["ref_sensor"] = True
        else:
            cam_from_ref = _pano_from_cam(crop).inverse() @ T_ref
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


def crop_k_deviation(
    crops: list, cameras: Mapping[str, tuple[str, Sequence[float]]]
) -> tuple[float, str, str]:
    """The largest ``|K_model / K_crop - 1|`` over fx, fy, cx and cy of every registered crop, with
    the crop and the parameter it belongs to (TH7). ``cameras`` holds the model and parameters of
    each registered crop's camera. Infinite where no K can be compared: another camera model, or
    a value that is not finite."""
    worst = (0.0, "", "")
    for crop in crops:
        if crop.name not in cameras:
            continue
        model, params = cameras[crop.name]
        if model == "SIMPLE_PINHOLE" and len(params) == 3:
            found = [params[0], *params]
        elif model == "PINHOLE" and len(params) == 4:
            found = list(params)
        else:
            return math.inf, crop.name, f"camera model {model}, {len(params)} parameter(s)"
        for name, got, want in zip(
            ("fx", "fy", "cx", "cy"), found, crop.camera_params(), strict=True
        ):
            deviation = abs(got / want - 1.0) if want else math.inf
            if not math.isfinite(deviation):
                return math.inf, crop.name, name
            if deviation > worst[0] or not worst[1]:
                worst = (deviation, crop.name, name)
    return worst


def crop_cam_from_rig(crops: list) -> dict[str, SE3]:
    """Crop name -> its configured ``cam_from_rig``; the rig frame is the panorama's."""
    return {crop.name: _pano_from_cam(crop).inverse() for crop in crops}


@dataclass(frozen=True)
class RigMeasurement:
    """How far a model's rig relation is from the configured one. A value that does not exist is
    ``None`` and ``null_reasons`` says why, under the field's name in the SfM record."""

    #: Registered panoramas, and registered members compared with their panorama's reference.
    n_parents: int
    n_pairs: int
    max_rotation_deg: float | None
    max_translation_over_step: float | None
    #: The members the two maxima belong to.
    worst_rotation: str | None
    worst_translation: str | None
    null_reasons: dict[str, str]


def _angle_deg(R: np.ndarray) -> float:
    """The angle of a rotation from its sine and cosine: ``acos`` alone cannot resolve 1e-6 deg."""
    s = 0.5 * math.hypot(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1])
    c = 0.5 * (float(np.trace(R)) - 1.0)
    return math.degrees(math.atan2(s, c))


def measure_rig_relation(
    members: Sequence[tuple[str, str]],
    cam_from_rig: Mapping[str, SE3],
    cam_from_world: Mapping[str, SE3],
) -> RigMeasurement:
    """Compare the relation between the images of each panorama with the configured one.

    ``members`` is every ``(image name, panorama)`` in record order; the images registered in the
    model are the keys of ``cam_from_world``. Each panorama's first registered member is its
    reference, and every other registered one is compared with it: the angle between the found and
    the configured relative rotation, and the distance between its centre and the centre the
    configuration gives it from the reference's pose. That distance is divided by the median step
    between the rig origins of consecutive registered panoramas; with members that share one centre
    this is TH9's step. The configured relation may have an offset.
    """
    by_parent: dict[str, list[str]] = {}
    for name, parent in members:
        # Filled for unregistered members too, so the panoramas keep the order of the records.
        registered = by_parent.setdefault(parent, [])
        if name in cam_from_world:
            registered.append(name)
    parents = [names for names in by_parent.values() if names]

    rotations: list[tuple[float, str]] = []
    offsets: list[tuple[float, str]] = []
    for ref, *others in parents:
        for name in others:
            configured = cam_from_rig[name] @ cam_from_rig[ref].inverse()
            found = cam_from_world[name] @ cam_from_world[ref].inverse()
            rotations.append((_angle_deg(configured.R.T @ found.R), name))
            expected = configured @ cam_from_world[ref]
            offset = cam_from_world[name].inverse().t - expected.inverse().t
            offsets.append((float(np.linalg.norm(offset)), name))

    if not rotations:
        fields = (
            "max_rotation_deg",
            "max_translation_over_step",
            "worst.rotation",
            "worst.translation",
        )
        reasons = dict.fromkeys(fields, "no_parent_with_two_crops")
        return RigMeasurement(len(parents), 0, None, None, None, None, reasons)

    origins = [
        np.mean([(cam_from_world[n].inverse() @ cam_from_rig[n]).t for n in names], axis=0)
        for names in parents
    ]
    steps = [float(np.linalg.norm(b - a)) for a, b in itertools.pairwise(origins)]
    rotation, worst_rotation = max(rotations)
    offset_max, worst_translation = max(offsets)
    over_step: float | None = None
    reasons = {}
    if not steps:
        reasons["max_translation_over_step"] = "fewer_than_two_registered_parents"
    elif not (step := float(np.median(steps))) > 0:
        reasons["max_translation_over_step"] = "zero_median_step"
    else:
        over_step = offset_max / step
    return RigMeasurement(
        n_parents=len(parents),
        n_pairs=len(rotations),
        max_rotation_deg=rotation,
        max_translation_over_step=over_step,
        worst_rotation=worst_rotation,
        worst_translation=worst_translation,
        null_reasons=reasons,
    )
