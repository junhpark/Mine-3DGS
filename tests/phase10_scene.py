"""Synthetic Phase 10 inputs and records for the M1a tests (docs/PHASE10_CONTRACT.md §6).

Everything here is made up in the test: no real coordinates, images or survey data (§11). The
record builders return the body of each M1a record (every field but the §6.0 common ones and
the id); :func:`publish_record` publishes one with ``publish_set`` exactly as a command would,
so the tests read back what the write path writes. Nothing here imports cv2.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from minegs.core.publish import Published, Rehash, publish_set
from minegs.site import ids
from minegs.site.csvio import points_csv_bytes
from minegs.site.records import (
    DatumRecord,
    InputRef,
    Phase10Record,
    ReferenceCloudRecord,
    TagDetectionRecord,
    TagSetRecord,
    TagSheetRecord,
    current_provenance,
    record_bytes,
)

CREATED_AT = "2026-12-22T00:00:00+00:00"
IDENTITY = ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def bsha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------- §6.2


def detection_body() -> dict[str, Any]:
    """Two crops of one panorama: T0 accepted in the first, a tag25h9 print in the second."""
    cv = ((10.0, 10.0), (60.25, 10.0), (60.25, 60.5), (10.0, 60.5))
    uv = tuple((x + 0.5, y + 0.5) for x, y in cv)
    first, second = "p0y00/p0y00_pano_000.png", "p0y01/p0y01_pano_000.png"
    return {
        "source": {
            "kind": "frameset",
            "id": "fs_20261222_abcdef",
            "record_sha256": sha("frameset.json"),
            "images_sha256": sha("images"),
        },
        "detector": {
            "cv2_version": "4.11.0",
            "numpy_version": "2.4.6",
            "family": "tag36h11",
            "dictionary": "DICT_APRILTAG_36h11",
            "dictionary_size": 587,
            "max_correction_bits": 5,
            "error_correction_rate": 0.6,
            "corner_refinement": "CORNER_REFINE_SUBPIX",
            "min_side_px": 20,
            "perimeter_rate_by_size": {"1200x1200": 80 / 1200},
            "detect_inverted": False,
            "params_dump": {
                "maxCorrectionBits": 5,
                "errorCorrectionRate": 0.6,
                "useAruco3Detection": False,
            },
        },
        "images": [
            {
                "name": first,
                "sha256": sha(first),
                "width": 1200,
                "height": 1200,
                "centre_group": "pano_000",
                "n_accepted": 1,
                "n_rejected": 0,
            },
            {
                "name": second,
                "sha256": sha(second),
                "width": 1200,
                "height": 1200,
                "centre_group": "pano_000",
                "n_accepted": 0,
                "n_rejected": 1,
            },
        ],
        "detections": [
            {
                "image": first,
                "tag_id": "T0",
                "corners_cv": cv,
                "corners_uv": uv,
                "side_px_min": 50.25,
                "status": "accepted",
                "reason": None,
                "null_reasons": {"reason": "accepted"},
            },
            {
                "image": second,
                "tag_id": "T5",
                "corners_cv": cv,
                "corners_uv": uv,
                "side_px_min": 50.25,
                "status": "rejected",
                "reason": "other_family",
            },
        ],
        "reason_counts": {
            "duplicate_in_image": 0,
            "other_family": 1,
            "mirrored": 0,
            "below_min_side": 0,
            "undeclared_id": 0,
            "out_of_dictionary": 0,
        },
        "mirrored_check": {"n_mirrored": 0, "n_normal": 1, "by_id": {}},
    }


# ---------------------------------------------------------------- §6.3


def sheet_pages() -> list[tuple[str, bytes]]:
    return [
        ("page_1.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><rect/></svg>\n'),
        ("page_2.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><rect/><rect/></svg>\n'),
    ]


def sheet_body(pages: Sequence[tuple[str, bytes]]) -> dict[str, Any]:
    return {
        "family": "tag36h11",
        "ids": ["T0", "T1"],
        "side_mm": 120,
        "page": "A4",
        "cv2_version": "4.11.0",
        "quiet_zone_cells": 2,
        "labels_outside_margin": True,
        "scale_bar_mm": 100,
        "pages": [
            {"file": name, "sha256": bsha(data), "ids": [f"T{k}"]}
            for k, (name, data) in enumerate(pages)
        ],
        "notes": ["인쇄한 검은 테두리 한 변과 100 mm 막대를 자로 재서 site.yaml 에 적는다"],
    }


# ---------------------------------------------------------------- §6.4


def tag_corners(cx: float) -> dict[str, tuple[float, float, float]]:
    return {
        "c0": (cx - 0.1, 2.0, 1.1),
        "c1": (cx + 0.1, 2.0, 1.1),
        "c2": (cx + 0.1, 2.0, 0.9),
        "c3": (cx - 0.1, 2.0, 0.9),
    }


def accepted_tag(tag_id: str, cx: float, *, elevation: bool = True) -> dict[str, Any]:
    corners = tag_corners(cx)
    ctr = tuple(sum(c[i] for c in corners.values()) / 4 for i in range(3))
    tag = {
        "tag_id": tag_id,
        "status": "accepted",
        "reasons": [],
        "n_centres": 4,
        "n_observations": 32,
        "max_angle_deg": 41.5,
        "rms_mrad": 0.8,
        "rms_px": 0.48,
        "max_obs_residual_mrad": 1.9,
        "loo_ratio_max": 1.2,
        "corners": corners,
        "ctr": ctr,
        "side_lengths_m": {"c0c1": 0.2, "c1c2": 0.2, "c2c3": 0.2, "c3c0": 0.2},
        "ctr_sigma_pred_mm": 1.4,
        "elevation_range_deg": 22.0 if elevation else None,
    }
    if not elevation:
        tag["null_reasons"] = {"elevation_range_deg": "not_360"}
    return tag


def rejected_tag(tag_id: str) -> dict[str, Any]:
    """Seen from one optical centre only: nothing can be triangulated."""
    undefined = [
        "max_angle_deg",
        "rms_mrad",
        "rms_px",
        "max_obs_residual_mrad",
        "loo_ratio_max",
        "corners",
        "ctr",
        "side_lengths_m",
        "ctr_sigma_pred_mm",
        "elevation_range_deg",
    ]
    body: dict[str, Any] = {
        "tag_id": tag_id,
        "status": "rejected",
        "reasons": ["too_few_centres"],
        "n_centres": 1,
        "n_observations": 8,
    }
    body.update(dict.fromkeys(undefined))
    body["null_reasons"] = dict.fromkeys(undefined, "too_few_centres")
    return body


def tag_csvs(frame: str, tags: Sequence[dict[str, Any]]) -> list[tuple[str, bytes]]:
    acc = [t for t in tags if t["status"] == "accepted"]
    if not acc:
        return []
    targets = {f"{t['tag_id']}.ctr": t["ctr"] for t in acc}
    corners = {f"{t['tag_id']}.{c}": xyz for t in acc for c, xyz in t["corners"].items()}
    return [
        (f"targets_{frame}.csv", points_csv_bytes(targets, frame, "ctr")),
        (f"corners_{frame}.csv", points_csv_bytes(corners, frame, "corner")),
    ]


def preconditions_360() -> dict[str, Any]:
    return {
        "k_check": [
            {"image": "p0y00/p0y00_pano_000.png", "fx": 0.0, "fy": 0.0, "cx": 0.0, "cy": 0.0}
        ],
        "completeness": {"p0y00": (30, 30), "p0y01": (29, 30)},
        "spread": {"p50": 0.004, "p95": 0.011, "max": 0.013, "median_step": 0.25},
        "rot_disagreement_deg": {"p50": 0.05, "p95": 0.12, "max": 0.21},
        "rot_pairwise_max_deg": {"pano_000": 0.21},
        "pano_convention": {
            "source": "synthetic",
            "vendor": None,
            "az_sign": 1,
            "el_flip": False,
            "az_offset_deg": 0.0,
        },
        "unregistered_parents": [],
        "verdict": "pass",
    }


def tagset_body(
    members: Sequence[tuple[str, bytes]], tags: Sequence[dict[str, Any]]
) -> dict[str, Any]:
    """An SfM (SFM_INTERNAL) tag set of a 360 frame set."""
    return {
        "frame": "SFM_INTERNAL",
        "pose_source": {
            "kind": "colmap_sfm",
            "sfm_id": "sfm_20261222_abcdef",
            "model_sha256": sha("model"),
            "frameset_id": "fs_20261222_abcdef",
        },
        "detection": {
            "detection_id": "0123456789abcdef",
            "record_sha256": sha("tag_detections.json"),
        },
        "preconditions": {
            "camera_model": {"models": ["PINHOLE"], "verdict": "pass"},
            "image_size": {"n_images": 240, "verdict": "pass"},
            "360": preconditions_360(),
            "e57": None,
            "null_reasons": {"e57": "pose_source_colmap_sfm"},
        },
        "tags": list(tags),
        "outputs": [
            {
                "file": name,
                "sha256": bsha(data),
                "frame": "SFM_INTERNAL",
                "point_kind": "ctr" if name.startswith("targets") else "corner",
                "n_rows": data.count(b"\n") - 1,
            }
            for name, data in members
        ],
    }


def e57_tagset_body(
    members: Sequence[tuple[str, bytes]], tags: Sequence[dict[str, Any]]
) -> dict[str, Any]:
    """The TLS_GLOBAL variant (an M1b producer's output; a fixture here, §1.5)."""
    return {
        "frame": "TLS_GLOBAL",
        "pose_source": {
            "kind": "e57_dataset",
            "dataset_id": "ds_20261222_abcdef",
            "manifest_sha256": sha("manifest.json"),
            "build_config_sha256": sha("build_config.json"),
            "camera_mode": "e57_pinhole",
            "T_tls_from_local": IDENTITY,
        },
        "detection": {
            "detection_id": "fedcba9876543210",
            "record_sha256": sha("tag_detections.json e57"),
        },
        "preconditions": {
            "camera_model": {"models": ["PINHOLE"], "verdict": "pass"},
            "image_size": {"n_images": 60, "verdict": "pass"},
            "360": None,
            "e57": {"max_source_abs_m": 120.0, "verdict": "pass"},
            "null_reasons": {"360": "pose_source_e57_dataset"},
        },
        "tags": list(tags),
        "outputs": [
            {
                "file": name,
                "sha256": bsha(data),
                "frame": "TLS_GLOBAL",
                "point_kind": "ctr" if name.startswith("targets") else "corner",
                "n_rows": data.count(b"\n") - 1,
            }
            for name, data in members
        ],
    }


# ---------------------------------------------------------------- §6.8


def reference_members() -> list[tuple[str, bytes]]:
    return [
        (
            "reference_TLS_GLOBAL.ply",
            b"ply\nformat binary_little_endian 1.0\ncomment minegs frame=TLS_GLOBAL\n",
        ),
        (
            "reference_TLS_GLOBAL_reg.ply",
            b"ply\nformat binary_little_endian 1.0\ncomment minegs frame=TLS_GLOBAL reg\n",
        ),
    ]


def reference_body(members: Sequence[tuple[str, bytes]]) -> dict[str, Any]:
    (full, full_b), (reg, reg_b) = members
    return {
        "dataset_id": "ds_20261222_abcdef",
        "manifest_sha256": sha("manifest.json"),
        "build_config_sha256": sha("build_config.json"),
        "staging_sha256": sha("staging"),
        "T_tls_from_source": IDENTITY,
        "per_scan": [
            {"scan_id": "scan_000", "n_points": 1200},
            {"scan_id": "scan_001", "n_points": 800},
        ],
        "n_points": 2000,
        "bbox_m": {"min": (-1.0, -2.5, 0.0), "max": (70.0, 2.5, 4.0)},
        "full": {"file": full, "sha256": bsha(full_b), "n_points": 2000},
        "reg_subsample": {
            "file": reg,
            "sha256": bsha(reg_b),
            "n_points": 2000,
            "method": "default_rng(0).choice sorted",
            "cap": 2000000,
        },
    }


# ---------------------------------------------------------------- §6.9

CONTROL = ["T0", "T2", "T4", "T6", "T8"]
CHECK = ["T1", "T3", "T5", "T7"]
SPLIT_IDS = [f"T{n}" for n in range(9)]


def datum_members() -> list[tuple[str, bytes]]:
    def ctr(t: str) -> tuple[float, float, float]:
        n = int(t[1:])
        return (2.0 + 8.0 * n, 2.5 if n % 2 else -2.5, 1.0 + 0.2 * n)

    pnp = {
        f"{t}.{c}": (ctr(t)[0] + d, ctr(t)[1], ctr(t)[2] + d)
        for t in SPLIT_IDS
        for c, d in (("c0", -0.1), ("c2", 0.1))
    }
    return [
        (
            DatumRecord.CONTROL_CSV,
            points_csv_bytes({f"{t}.ctr": ctr(t) for t in CONTROL}, "TLS_GLOBAL", "ctr"),
        ),
        (
            DatumRecord.CHECK_CSV,
            points_csv_bytes({f"{t}.ctr": ctr(t) for t in CHECK}, "TLS_GLOBAL", "ctr"),
        ),
        (DatumRecord.PNP_CSV, points_csv_bytes(pnp, "TLS_GLOBAL", "corner")),
    ]


def datum_body(members: Sequence[tuple[str, bytes]], basis: str = "survey") -> dict[str, Any]:
    split = {"control": CONTROL, "check": CHECK, "photo": []}
    side = dict.fromkeys(SPLIT_IDS, 0.2)
    shas = {name: bsha(data) for name, data in members}
    body: dict[str, Any] = {
        "basis": basis,
        "frame": "TLS_GLOBAL",
        "split": split,
        "split_sha256": ids.split_sha256(split),
        "tag_spec": ids.tag_spec("tag36h11", side, SPLIT_IDS),
        "tag_spec_sha256": ids.tag_spec_sha256("tag36h11", side, SPLIT_IDS),
        "tls_global_definition": {
            "dataset_id": "ds_20261222_abcdef",
            "manifest_sha256": sha("manifest.json"),
            "build_config_sha256": sha("build_config.json"),
            "camera_mode": "e57_pinhole",
            "source_frame_mode": "first_scan",
            "T_tls_from_source": IDENTITY,
        },
        "e57_tags": {
            "origin": "triangulated",
            "tags_json_sha256": sha("tags.json"),
            "picked": None,
            "side_err_mm": dict.fromkeys(SPLIT_IDS, 1.5),
            "null_reasons": {"picked": "origin_triangulated"},
        },
        "layout": {
            "n_control": 5,
            "sigma_m": (22.6, 2.4, 0.4),
            "s2_s1": 2.4 / 22.6,
            "s3_s1": 0.4 / 22.6,
            "coverage": 0.91,
            "chainage_m": {t: 2.0 + 8.0 * int(t[1:]) for t in CONTROL},
            "lateral_m": dict.fromkeys(CONTROL, 2.5),
            "verdict": "pass",
            "reasons": [],
        },
        "centerline": {"sha256": sha("centerline.csv")},
        "reference_cloud": {
            "reference_json_sha256": sha("reference.json"),
            "full_sha256": sha("full"),
            "reg_sha256": sha("reg"),
        },
        "pnp_points": {
            "per_tag": {
                t: {
                    "corners": ["c0", "c2"],
                    "origin": "survey" if basis == "survey" else "e57_triangulated",
                }
                for t in SPLIT_IDS
            }
        },
        "outputs": {
            "control_csv_sha256": shas[DatumRecord.CONTROL_CSV],
            "check_csv_sha256": shas[DatumRecord.CHECK_CSV],
            "pnp_points_csv_sha256": shas[DatumRecord.PNP_CSV],
        },
        "register_command_template": "minegs eval register SFM_DIR OUT --basis known_target --targets TAG_DIR/targets_SFM_INTERNAL.csv --targets-tls DATUM_DIR/targets_TLS_GLOBAL_control.csv --reference-ply REF_DIR/reference_TLS_GLOBAL_reg.ply",
    }
    if basis == "survey":
        per_tag = {
            t: {
                "diagonals_used": ["c0c2"],
                "diag_length_err_m": {"c0c2": 0.002},
                "midpoint_disagreement_m": None,
                "null_reasons": {"midpoint_disagreement_m": "one_diagonal"},
            }
            for t in SPLIT_IDS
        }
        per_tag["T0"] = {
            "diagonals_used": ["c0c2", "c1c3"],
            "diag_length_err_m": {"c0c2": 0.002, "c1c3": -0.003},
            "midpoint_disagreement_m": 0.004,
        }
        body["survey"] = {
            "file": "현장 1/측량.csv",
            "sha256": sha("survey.csv"),
            "n_rows": 20,
            "axis_order": "ENU",
            "coordinate_kind": "local_ground",
            "k": None,
            "frame_label": "SITE_DATUM",
            "per_tag": per_tag,
            "null_reasons": {"k": "local_ground"},
        }
        body["fit"] = {
            "model": "SE3",
            "T_tls_from_survey": IDENTITY,
            "control_residual_m": dict.fromkeys(CONTROL, 0.004),
            "loo_residual_m": dict.fromkeys(CONTROL, 0.007),
            "rms_m": 0.004,
            "max_m": 0.006,
            "check_residual_m": dict.fromkeys(CHECK, 0.005),
            "sim3_diag": {"scale": 1.0001, "rms_m": 0.004},
            "reflection_test": {"rms_proper": 0.004, "rms_reflect": 1.7, "verdict": "proper"},
        }
        body["target_ranges_m"] = None
        body["null_reasons"] = {"target_ranges_m": "basis_survey"}
    else:
        body["survey"] = None
        body["fit"] = None
        body["target_ranges_m"] = "1.5:2.5,17.5:18.5,33.5:34.5,49.5:50.5,65.5:66.5"
        body["null_reasons"] = {"survey": "basis_e57", "fit": "basis_e57"}
    return body


# ---------------------------------------------------------------- publication


def publish_record(
    out_root: Path,
    cls: type[Phase10Record],
    body: dict[str, Any] | Callable[[], dict[str, Any]],
    members: Sequence[tuple[str, bytes]] = (),
    *,
    inputs: Sequence[InputRef] = (),
    rehash: Sequence[Rehash] = (),
    set_id: str | None = None,
    **hooks: Any,
) -> Published:
    """Publish one record of *cls* as a command does (members first, record last)."""
    prov = current_provenance("4.11.0" if cls in (TagDetectionRecord, TagSheetRecord) else None)
    set_id = set_id or ids.output_id(
        cls.PREFIX, [bsha(d) for _, d in members], {"fixture": cls.__name__}, provenance=prov
    )

    def make(published: list[tuple[str, str]], method: str) -> bytes:
        fields = body() if callable(body) else body
        rec = cls(
            **fields,
            **{cls.ID_FIELD: set_id},
            created_at=CREATED_AT,
            inputs=list(inputs),
            members=[{"name": n, "sha256": s} for n, s in published],
            publish_method=method,
            provenance=prov,
        )
        return record_bytes(rec)

    return publish_set(
        out_root, cls.PREFIX, set_id, members, cls.RECORD_FILE, make, rehash, **hooks
    )


def all_records(out_root: Path) -> dict[type[Phase10Record], Published]:
    """One published record of every M1a record model."""
    pages = sheet_pages()
    tags = [accepted_tag("T0", 2.0), rejected_tag("T5")]
    tag_members = tag_csvs("SFM_INTERNAL", tags)
    e57_tags = [accepted_tag("T0", 2.0, elevation=False)]
    e57_members = tag_csvs("TLS_GLOBAL", e57_tags)
    ref = reference_members()
    datum = datum_members()
    src = InputRef(role="source", path_as_given="../현장 1/frameset", sha256=sha("frameset.json"))
    return {
        TagDetectionRecord: publish_record(
            out_root, TagDetectionRecord, detection_body(), inputs=[src]
        ),
        TagSheetRecord: publish_record(out_root, TagSheetRecord, sheet_body(pages), pages),
        TagSetRecord: publish_record(
            out_root, TagSetRecord, tagset_body(tag_members, tags), tag_members
        ),
        ReferenceCloudRecord: publish_record(
            out_root, ReferenceCloudRecord, reference_body(ref), ref
        ),
        DatumRecord: publish_record(out_root, DatumRecord, datum_body(datum), datum),
        # the two variants, under ids of their own
        "e57_tagset": publish_record(
            out_root,
            TagSetRecord,
            e57_tagset_body(e57_members, e57_tags),
            e57_members,
            set_id="e57e57e57e57e57e",
        ),
        "datum_e57": publish_record(
            out_root, DatumRecord, datum_body(datum, "e57"), datum, set_id="d57d57d57d57d57d"
        ),
    }  # type: ignore[dict-item]


# ---------------------------------------------------------------- §6.1 site.yaml (WP3)

#: The tags of the synthetic site: the T0–T8 of the datum fixture above, 0.2 m each.
SITE_TAG_IDS = SPLIT_IDS


def _file(path: Path, data: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return bsha(data)


def _record_dir(path: Path, record_name: str, data: bytes) -> str:
    """A directory artifact that is not a Phase 10 record: only its record file's digest is read."""
    return _file(path / record_name, data)


def site_inputs(root: Path) -> dict[str, Any]:
    """The datum input files of the synthetic site under *root* (made-up bytes, no coordinates
    of any real place): ``{name: (relative path, sha256)}``."""
    return {
        "survey": ("survey/측량.csv", _file(root / "survey" / "측량.csv", b"survey.csv")),
        "centerline": ("centerline.csv", _file(root / "centerline.csv", b"centerline.csv")),
        "distances": ("distances.csv", _file(root / "distances.csv", b"id_a,id_b,d_m\n")),
        "e57_dataset": (
            "e57_ds",
            _record_dir(root / "e57_ds", "manifest.json", b'{"dataset_id": "ds_e57"}\n'),
        ),
    }


def site_dict(root: Path, **over: Any) -> dict[str, Any]:
    """A valid site.yaml as data, its files written under *root*; *over* replaces top-level keys."""
    inp = site_inputs(root)
    site: dict[str, Any] = {
        "schema_version": "1.0",
        "site_id": "pilot_10m",
        "description": "합성 현장 (synthetic site)",
        "thresholds_id": "phase10-m0",
        "tags": {"family": "tag36h11", "side_m": 0.2, "ids": list(SITE_TAG_IDS)},
        "split": {"control": list(CONTROL), "check": list(CHECK), "photo": []},
        "datum": {
            "basis": "survey",
            "e57_dataset": {
                "path": inp["e57_dataset"][0],
                "record_sha256": inp["e57_dataset"][1],
            },
            "survey": {
                "file": inp["survey"][0],
                "sha256": inp["survey"][1],
                "axis_order": "ENU",
                "coordinate_kind": "local_ground",
                "combined_scale_factor": None,
                "unit": "m",
                "frame_label": "SITE_DATUM",
                "sigma_m": 0.002,
            },
            "centerline": {"file": inp["centerline"][0], "sha256": inp["centerline"][1]},
        },
        "distances": {"file": inp["distances"][0], "sha256": inp["distances"][1]},
        "check_camera": {"same_device_as": []},
        "sensors": [
            {
                "sensor_id": "matterport",
                "kind": "matterport_e57",
                "role": "reference",
                "capture_time_min": 35,
                "repeat_of": None,
                "exclude": None,
                "artifacts": {},
                "geometry": "sensor_point_cloud",
                "view_model": "none",
            },
            {
                "sensor_id": "theta",
                "kind": "theta360",
                "role": "measured",
                "artifacts": {},
                "geometry": "minegs_surface",
                "view_model": "minegs_run_ply",
            },
            {
                "sensor_id": "iphone",
                "kind": "iphone",
                "role": "measured",
                "artifacts": {},
                "geometry": "minegs_surface",
                "view_model": "minegs_run_ply",
            },
        ],
    }
    site.update(over)
    return site


def dump_site(path: Path, site: dict[str, Any]) -> Path:
    """Write *site* as YAML (UTF-8, no BOM) the way a person's editor would."""
    import yaml

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(site, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n"
    )
    return path


def write_site(root: Path, name: str = "site.yaml", **over: Any) -> Path:
    """A valid synthetic site tree under *root*; returns the site.yaml path."""
    return dump_site(root / name, site_dict(root, **over))


def artifact_dir(
    root: Path, rel: str, record_name: str, payload: bytes = b"{}\n"
) -> dict[str, str]:
    """A directory artifact pin ``{path, record_sha256}`` (any bytes: validate reads the digest)."""
    return {"path": rel, "record_sha256": _record_dir(root / rel, record_name, payload)}


def pinned_datum_site(root: Path, **datum_over: Any) -> tuple[dict[str, Any], dict[str, Published]]:
    """A site whose datum pins a reference cloud, an E57 tag set and a DatumRecord bound to them.

    The records are published with the M1a models (``publish_record``), never hand-written; the
    DatumRecord's input digests are the site's own pins, so ``site validate`` sees it as valid.
    *datum_over* replaces fields of the DatumRecord body (to make it disagree with the site).
    """
    site = site_dict(root)
    out = root / "out"
    out.mkdir(parents=True, exist_ok=True)
    ref = reference_members()
    ref_pub = publish_record(out, ReferenceCloudRecord, reference_body(ref), ref)
    e57_tags = [accepted_tag("T0", 2.0, elevation=False)]
    e57_members = tag_csvs("TLS_GLOBAL", e57_tags)
    tags_pub = publish_record(
        out, TagSetRecord, e57_tagset_body(e57_members, e57_tags), e57_members
    )
    members = datum_members()
    body = datum_body(members)
    d = site["datum"]
    body["survey"]["sha256"] = d["survey"]["sha256"]
    body["centerline"]["sha256"] = d["centerline"]["sha256"]
    body["tls_global_definition"]["manifest_sha256"] = d["e57_dataset"]["record_sha256"]
    body["reference_cloud"]["reference_json_sha256"] = ref_pub.record_sha256
    body["e57_tags"]["tags_json_sha256"] = tags_pub.record_sha256
    body.update(datum_over)
    datum_pub = publish_record(out, DatumRecord, body, members)
    rel = lambda p: p.relative_to(root).as_posix()  # noqa: E731
    d["reference_cloud"] = {"path": rel(ref_pub.directory), "record_sha256": ref_pub.record_sha256}
    d["e57_tags"] = {"path": rel(tags_pub.directory), "record_sha256": tags_pub.record_sha256}
    d["record"] = {"path": rel(datum_pub.directory), "record_sha256": datum_pub.record_sha256}
    return site, {"reference": ref_pub, "e57_tags": tags_pub, "datum": datum_pub}


# ---------------------------------------------------------------- §6.2 / §6.3 tag images (WP7, WP8)
#
# Tags are drawn by area integration: each pixel is the mean of ``ss × ss`` samples of the
# pattern seen through the homography of the tag's outer black border, so the continuous corners
# are known exactly (AD-6: pixel (i, j) covers [j, j+1) × [i, i+1)). cv2 is used only to read a
# dictionary's bits (``generateImageMarker``) and is passed in by the test, never imported here.

#: The cv2.aruco AprilTag dictionaries and their marker sizes (cells inside the border).
DICTIONARIES = {
    "tag36h11": ("DICT_APRILTAG_36h11", 6),
    "tag16h5": ("DICT_APRILTAG_16h5", 4),
    "tag25h9": ("DICT_APRILTAG_25h9", 5),
    "tag36h10": ("DICT_APRILTAG_36h10", 6),
}


def marker_cells(cv2: Any, marker_id: int, family: str = "tag36h11") -> Any:
    """The marker's cells with its one-cell border (``True`` = black), as cv2.aruco draws it."""
    import numpy as np

    name, size = DICTIONARIES[family]
    d = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, name))
    img = cv2.aruco.generateImageMarker(d, int(marker_id), size + 2, borderBits=1)
    return np.asarray(img) == 0


def homography(src: Any, dst: Any) -> Any:
    """The 3 × 3 homography mapping the four points *src* onto *dst* (DLT, exact for 4 points)."""
    import numpy as np

    a = []
    for (x, y), (u, v) in zip(np.asarray(src, float), np.asarray(dst, float), strict=True):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, vt = np.linalg.svd(np.asarray(a))
    h = vt[-1].reshape(3, 3)
    return h / h[2, 2]


def square(x0: float, y0: float, side: float) -> list[tuple[float, float]]:
    """The continuous corners c0..c3 of an axis-aligned tag (c0 top-left, clockwise)."""
    return [(x0, y0), (x0 + side, y0), (x0 + side, y0 + side), (x0, y0 + side)]


def render_tags(
    shape: tuple[int, int],
    tags: Sequence[tuple[Any, Sequence[tuple[float, float]]]],
    *,
    ss: int = 8,
    quiet_cells: float = 2.0,
    background: int = 160,
    dark: int = 0,
    light: int = 255,
) -> Any:
    """An 8-bit gray image of *shape* (H, W) with each ``(cells, corners)`` drawn so that the
    pattern's outer border maps onto *corners* (continuous, c0..c3), with a white quiet zone of
    *quiet_cells* around it; everything else is *background*."""
    import numpy as np

    h, w = shape
    img = np.full((h, w), float(background))
    for cells, corners in tags:
        n = cells.shape[0]
        H = homography([(0, 0), (n, 0), (n, n), (0, n)], corners)
        Hinv = np.linalg.inv(H)
        q = quiet_cells
        outer = np.asarray([(-q, -q), (n + q, -q), (n + q, n + q), (-q, n + q)], float)
        pts = np.c_[outer, np.ones(4)] @ H.T
        pts = pts[:, :2] / pts[:, 2:]
        x0, y0 = np.floor(pts.min(axis=0)).astype(int) - 1
        x1, y1 = np.ceil(pts.max(axis=0)).astype(int) + 1
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
        offs = (np.arange(ss) + 0.5) / ss
        xs = (np.arange(x0, x1)[:, None] + offs[None, :]).reshape(-1)
        ys = (np.arange(y0, y1)[:, None] + offs[None, :]).reshape(-1)
        gx, gy = np.meshgrid(xs, ys)
        p = np.stack([gx, gy, np.ones_like(gx)], axis=-1) @ Hinv.T
        u, v = p[..., 0] / p[..., 2], p[..., 1] / p[..., 2]
        inside_quiet = (u >= -q) & (u < n + q) & (v >= -q) & (v < n + q)
        inside = (u >= 0) & (u < n) & (v >= 0) & (v < n)
        ci = np.clip(np.floor(v).astype(int), 0, n - 1)
        cj = np.clip(np.floor(u).astype(int), 0, n - 1)
        black = inside & cells[ci, cj]
        region = img[y0:y1, x0:x1]
        base = np.repeat(np.repeat(region, ss, axis=0), ss, axis=1)
        val = np.where(inside_quiet, float(light), base)
        val = np.where(black, float(dark), val)
        img[y0:y1, x0:x1] = val.reshape(y1 - y0, ss, x1 - x0, ss).mean(axis=(1, 3))
    return np.clip(np.rint(img), 0, 255).astype(np.uint8)


def write_images(folder: Path, images: dict[str, Any]) -> Path:
    """PNG files ``folder/<name>`` of the given 8-bit arrays."""
    from PIL import Image

    folder.mkdir(parents=True, exist_ok=True)
    for name, arr in images.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(arr).save(folder / name)
    return folder


def tag_frameset(root: Path, images: dict[str, Any], *, name: str = "fs") -> Path:
    """A Phase 3 ``image_set`` frame set of *images*, built by ``build_frameset`` from a folder
    (never from a video file), keeping every image."""
    from minegs.ingest.video.build import build_frameset

    src = write_images(root / f"{name}_src", images)
    _, fs_dir = build_frameset(
        root / name, kind="image_set", image_dir=src, blur_threshold=0.0, hamming_threshold=-1
    )
    return fs_dir


def stub_image(width: int = 120, height: int = 90) -> Any:
    """An image the stub backend reads as "as given": its left column is dark, its right light."""
    import numpy as np

    img = np.full((height, width), 200, np.uint8)
    img[:, 0] = 0
    img[:, -1] = 255
    return img


class StubBackend:
    """A detector stand-in for the Python API (D7): on an image as given (left column dark) the
    tag36h11 call returns ``(corners, ids)`` exactly as set; flipped images and the other
    dictionaries return nothing. Its version is ``stub:<name>``, never a cv2 version."""

    def __init__(self, name: str, corners: Any = (), ids: Any = None) -> None:
        self.version = f"stub:{name}"
        self.corners = corners
        self.ids = ids
        self.calls: list[str] = []

    def config(self) -> dict[str, Any]:
        import numpy

        return {
            "cv2_version": self.version,
            "numpy_version": numpy.__version__,
            "family": "tag36h11",
            "dictionary": "DICT_APRILTAG_36h11",
            "dictionary_size": 587,
            "max_correction_bits": 5,
            "error_correction_rate": 0.6,
            "corner_refinement": "CORNER_REFINE_SUBPIX",
            "min_side_px": 20,
            "detect_inverted": False,
            "params_dump": {},
        }

    def detect(self, gray: Any, dictionary: str, perimeter_rate: float) -> tuple[Any, Any]:
        self.calls.append(dictionary)
        if dictionary == "DICT_APRILTAG_36h11" and int(gray[0, 0]) < 128:
            return self.corners, self.ids
        return (), None


def cv_quads(*corner_sets: Sequence[tuple[float, float]]) -> tuple[Any, ...]:
    """OpenCV's corners return value: a tuple of ``(1, 4, 2)`` float32 arrays."""
    import numpy as np

    return tuple(np.asarray(c, np.float32).reshape(1, 4, 2) for c in corner_sets)


# ---------------------------------------------------------------- triangulation scenes (WP9)
#
# Pose-consistent tag scenes for ``ingest tags triangulate``: the SfM model holds poses chosen
# here (:class:`PoseSfm`, a substituted executor of ``run_sfm``), and the detections are those
# poses' exact projections of synthetic 3-D tag corners, handed to ``detect_tags`` through a
# stand-in backend keyed by each image's pixels (:class:`SceneBackend`, D7). No cv2.

#: A camera looking along world +y, image x along world +x, image y (down) along world −z.
R_LOOK_Y = ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))


def look_y(*_: Any) -> Any:
    import numpy as np

    return np.array(R_LOOK_Y)


def wall_tag(x: float, z: float, *, side: float = 0.2, y: float = 4.0) -> Any:
    """c0..c3 of a tag on the wall ``y = const`` facing −y (c0 top-left seen from −y)."""
    import numpy as np

    h = side / 2
    return np.array([(x - h, y, z + h), (x + h, y, z + h), (x + h, y, z - h), (x - h, y, z - h)])


def project_uv(K: Any, R_world_from_cam: Any, centre: Any, X: Any) -> tuple[Any, Any]:
    """Continuous pixel positions (AD-6) and depths of the world points *X*."""
    import numpy as np

    pc = (np.asarray(X, float) - np.asarray(centre, float)) @ np.asarray(R_world_from_cam, float)
    z = pc[:, 2]
    uv = pc[:, :2] / z[:, None] * np.array([K[0][0], K[1][1]]) + np.array([K[0][2], K[1][2]])
    return uv, z


def noise_image(seed: int, width: int, height: int) -> Any:
    """A flat 8-bit image with a seeded random patch: distinct per seed, asymmetric (so its
    left-right flip is another image), and small as a PNG."""
    import numpy as np

    rng = np.random.default_rng(seed)
    img = np.full((height, width), 128, np.uint8)
    img[2:18, 3:23] = rng.integers(0, 256, (16, 20), dtype=np.uint8)
    return img


def gray_key(gray: Any) -> str:
    import numpy as np

    a = np.ascontiguousarray(gray, dtype=np.uint8)
    return f"{a.shape}:{bsha(a.tobytes())}"


def file_gray_key(path: Path) -> str:
    """The key of an image file as ``tags detect`` decodes it (PIL, 8-bit gray)."""
    import numpy as np
    from PIL import Image

    with Image.open(path) as im:
        return gray_key(np.asarray(im.convert("L"), dtype=np.uint8))


class SceneBackend(StubBackend):
    """The stand-in detector of a scene: for an image's exact pixels the tag36h11 call returns
    the quads given for it (``{image name: [(tag number, corners_uv 4 × 2)]}``, converted to
    OpenCV's integer-centre corners); any other image, the flipped ones and the other
    dictionaries return nothing."""

    def __init__(self, image_root: Path, quads: dict[str, Sequence[tuple[int, Any]]]) -> None:
        super().__init__("scene")
        self.by_key: dict[str, list[tuple[int, Any]]] = {}
        for name, items in quads.items():
            if items:
                self.by_key[file_gray_key(image_root / name)] = list(items)

    def detect(self, gray: Any, dictionary: str, perimeter_rate: float) -> tuple[Any, Any]:
        import numpy as np

        self.calls.append(dictionary)
        items = self.by_key.get(gray_key(gray)) if dictionary == "DICT_APRILTAG_36h11" else None
        if not items:
            return (), None
        corners = tuple((np.asarray(uv, float) - 0.5).reshape(1, 4, 2) for _, uv in items)
        return corners, np.array([[n] for n, _ in items], np.int32)


class PoseSfm:
    """A substituted SfM executor ``(images_dir, work_dir, opts) -> SfMRun`` writing given poses.

    One camera per image folder (COLMAP's ``single_camera_per_folder``) of the folder's image
    size: a folder the rig config holds (360 crops) gets ``PINHOLE`` with the rig camera's
    parameters (the crop records' K) times ``k_scale``; any other folder gets *model* with
    ``f``, ``cx = W/2``, ``cy = H/2``. ``poses`` maps each image name to ``(R_world_from_cam,
    centre)``; ``unregistered`` names are left out. ``edit(model)`` may change the model before
    it is written (a camera size, a pose). No points, no rig files, no command.
    """

    def __init__(
        self,
        poses: dict[str, tuple[Any, Any]],
        *,
        f: float = 600.0,
        model: str = "PINHOLE",
        k_scale: tuple[float, float] = (1.0, 1.0),
        unregistered: Sequence[str] = (),
        edit: Callable[[Any], None] | None = None,
    ) -> None:
        self.poses = poses
        self.f = f
        self.model = model
        self.k_scale = k_scale
        self.unregistered = set(unregistered)
        self.edit = edit

    def __call__(self, images_dir: Path, work_dir: Path, opts: Any) -> Any:
        import json
        import posixpath

        import numpy as np
        from minegs.core.frames import SE3
        from minegs.ingest.common.colmap_io import Camera, ColmapModel, Image, write_model
        from minegs.ingest.video.build import find_images
        from minegs.ingest.video.sfm.base import SfMRun
        from PIL import Image as PILImage

        rig: dict[str, list[float]] = {}
        if getattr(opts, "rig_config", None) is not None:
            for r in json.loads(Path(opts.rig_config).read_text(encoding="utf-8")):
                for cam in r["cameras"]:
                    rig[posixpath.dirname(cam["image_prefix"])] = list(cam["camera_params"])
        rels = [
            p.relative_to(images_dir).as_posix()
            for p in find_images(images_dir)
            if p.relative_to(images_dir).as_posix() not in self.unregistered
        ]
        cameras: dict[int, Any] = {}
        camera_of: dict[str, int] = {}
        for cid, folder in enumerate(sorted({posixpath.dirname(r) for r in rels}), start=1):
            first = next(r for r in rels if posixpath.dirname(r) == folder)
            with PILImage.open(images_dir / first) as im:
                w, h = im.size
            if folder in rig:
                fx, fy, cx, cy = rig[folder]
                params = [fx * self.k_scale[0], fy * self.k_scale[1], cx, cy]
                cameras[cid] = Camera(cid, "PINHOLE", w, h, params)
            else:
                f, cx, cy = self.f, w / 2, h / 2
                params = {
                    "PINHOLE": [f, f, cx, cy],
                    "SIMPLE_PINHOLE": [f, cx, cy],
                    "SIMPLE_RADIAL": [f, cx, cy, 0.0],
                    "OPENCV": [f, f, cx, cy, 0.0, 0.0, 0.0, 0.0],
                }[self.model]
                cameras[cid] = Camera(cid, self.model, w, h, params)
            camera_of[folder] = cid
        images: dict[int, Any] = {}
        for iid, rel in enumerate(rels, start=1):
            R_wc, centre = self.poses[rel]
            cfw = SE3(np.asarray(R_wc, float), np.asarray(centre, float)).inverse()
            images[iid] = Image(iid, cfw.quat(), cfw.t, camera_of[posixpath.dirname(rel)], rel)
        model = ColmapModel(cameras, images, {})
        if self.edit is not None:
            self.edit(model)
        write_model(model, work_dir / "sparse" / "0")
        return SfMRun(sparse_root=work_dir / "sparse", commands=[], log=None)


#: A synthetic 360 convention (Configured, never the E57 one), as the Phase 3 tests declare it.
def synthetic_convention() -> Any:
    from minegs.ingest.common.geometry import PanoConvention

    return PanoConvention(
        az_sign=1, el_flip=False, az_offset_deg=0.0, source="Configured", vendor="synthetic_360_rig"
    )


def pano_image(k: int, width: int, height: int) -> Any:
    """A smooth RGB panorama, different for each *k*, so that every crop of every panorama has
    pixels of its own (the stand-in detector tells images apart by their pixels)."""
    import numpy as np

    v, u = np.mgrid[0:height, 0:width].astype(float)
    a = 2 * np.pi * u / width
    b = np.pi * v / height
    base = [
        127 + 100 * np.sin(a * (1 + c) + 0.7 * k + c) * np.cos(b * (2 + c) + 0.3 * k)
        for c in range(3)
    ]
    return np.clip(np.stack(base, axis=-1), 0, 255).astype(np.uint8)


def pano_frameset(root: Path, n: int, ring: Any, *, size: tuple[int, int] = (256, 128)) -> Path:
    """A Phase 3 ``video360`` frame set of *n* panoramas ``pano_<k>.png`` from a **folder**
    (never a video file), every panorama kept, cut into *ring*'s crops."""
    from minegs.ingest.video.build import build_frameset
    from PIL import Image

    src = root / "panoramas"
    src.mkdir(parents=True)
    for k in range(n):
        Image.fromarray(pano_image(k, *size)).save(src / f"pano_{k:03d}.png")
    _, fs_dir = build_frameset(
        root / "fs360",
        kind="video360",
        image_dir=src,
        blur_threshold=0.0,
        hamming_threshold=-1,
        ring=ring,
        pano_convention=synthetic_convention(),
    )
    return fs_dir


def crop_poses(
    crops: Sequence[Any],
    parents: dict[str, tuple[Any, Any]],
    *,
    offsets: dict[str, Any] | None = None,
    turns: dict[str, Any] | None = None,
) -> dict[str, tuple[Any, Any]]:
    """``{crop name: (R_world_from_cam, centre)}`` of a rigid ring: each crop is its panorama's
    pose (``parents[parent_frame] = (R_world_from_pano, centre)``) turned by the crop's own
    ``R_pano_from_cam`` (yaw, pitch; the CropView rotation the rig config uses). ``offsets`` moves
    a crop's centre and ``turns`` rotates it in its own camera frame (``R_world_from_cam @ turn``),
    both by crop name: a rig that is not rigid (P10-T18, P10-T125)."""
    import numpy as np
    from minegs.ingest.common.equirect import CropView, RingCropSpec

    out: dict[str, tuple[Any, Any]] = {}
    for c in crops:
        R_wp, centre = parents[c.parent_frame]
        R = (
            np.asarray(R_wp, float)
            @ CropView(c.view, c.yaw_deg, c.pitch_deg, RingCropSpec()).R_scanner_from_cam
        )
        if turns and c.name in turns:
            R = R @ np.asarray(turns[c.name], float)
        C = np.asarray(centre, float) + (
            np.asarray(offsets[c.name], float) if offsets and c.name in offsets else 0.0
        )
        out[c.name] = (R, C)
    return out


def rot_axis(axis: Sequence[float], deg: float) -> Any:
    """The rotation of *deg* degrees about *axis* (Rodrigues)."""
    import numpy as np

    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    t = np.radians(deg)
    return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * (k @ k)


def visible_quads(
    poses: dict[str, tuple[Any, Any]],
    K_of: Callable[[str], Any],
    size_of: Callable[[str], tuple[int, int]],
    tags: dict[int, Any],
    *,
    margin: float = 2.0,
) -> dict[str, list[tuple[int, Any]]]:
    """Each image's projections of the tags it sees whole (in front, inside the image)."""
    import numpy as np

    out: dict[str, list[tuple[int, Any]]] = {}
    for name, (R, C) in poses.items():
        w, h = size_of(name)
        items = []
        for num, X in tags.items():
            uv, z = project_uv(K_of(name), R, C, X)
            inside = (uv[:, 0] > margin) & (uv[:, 0] < w - margin)
            inside &= (uv[:, 1] > margin) & (uv[:, 1] < h - margin)
            if np.all(z > 0) and np.all(inside):
                items.append((num, uv))
        out[name] = items
    return out


def wall_scene(
    root: Path,
    xs: Sequence[float],
    tags: dict[int, Any],
    *,
    kind: str = "image_set",
    see: dict[int, Sequence[int]] | None = None,
    size: tuple[int, int] = (960, 720),
    f: float = 500.0,
    **sfm_kw: Any,
) -> Any:
    """Cameras at ``(x, 0, 0)`` looking along +y at the wall tags *tags* (``{number: corners}``):
    a frame set of *kind* (image_set or video, from a **folder**), a detection record of the
    exact projections through :class:`SceneBackend` (``see[number]`` limits a tag to those camera
    indices), and a ``PoseSfm`` model of the true poses (``sfm_kw`` goes to ``PoseSfm``).
    Returns ``SimpleNamespace(fs, det, sfm, names, poses, K)``."""
    from types import SimpleNamespace

    import numpy as np
    from minegs.ingest.video.build import build_frameset
    from minegs.ingest.video.sfm.run import run_sfm
    from minegs.tags.detect import detect_tags

    w, h = size
    K = [[f, 0.0, w / 2], [0.0, f, h / 2], [0.0, 0.0, 1.0]]
    names = [f"img_{i:02d}.png" for i in range(len(xs))]
    src = write_images(root / "src", {n: noise_image(i, w, h) for i, n in enumerate(names)})
    _, fs = build_frameset(
        root / "fs", kind=kind, image_dir=src, blur_threshold=0.0, hamming_threshold=-1
    )
    poses = {n: (look_y(), np.array([x, 0.0, 0.0])) for n, x in zip(names, xs, strict=True)}
    quads = visible_quads(poses, lambda _n: K, lambda _n: size, tags)
    if see is not None:
        for i, n in enumerate(names):
            quads[n] = [(num, uv) for num, uv in quads[n] if num not in see or i in see[num]]
    det = detect_tags(
        fs, root / "det", family="tag36h11", backend=SceneBackend(fs / "images", quads)
    )
    _, sfm = run_sfm(fs, root / "sfm", executor=PoseSfm(poses, f=f, **sfm_kw))
    return SimpleNamespace(
        fs=fs, det=det.published.directory, sfm=sfm, names=names, poses=poses, K=K, quads=quads
    )


# ---------------------------------------------------------------- §6.6–§6.9 datum scenes (WP11)
#
# A synthetic 70 m drift in TLS_GLOBAL (x along the drift, z up, walls at y = ±2.5 m, ceiling at
# z = 4 m). The E57 side is a TagSetRecord in TLS_GLOBAL and a ReferenceCloudRecord, published
# with the M1a models on top of the session's synthetic 0C e57_pinhole dataset (``dataset_small``):
# they stand in for M1b's producers (§1.5) and are never made from real data. The survey is the
# true corners moved into a survey frame at a national-grid offset (~5e5 m, random azimuth).

#: tag → (centre in TLS_GLOBAL, surface): ``left`` (y = −2.5), ``right`` (y = +2.5), ``ceiling``.
DATUM_TAGS: dict[str, tuple[tuple[float, float, float], str]] = {
    "T0": ((2.0, -2.5, 1.0), "left"),
    "T1": ((10.0, 2.5, 1.5), "right"),
    "T2": ((18.0, 2.5, 2.6), "right"),
    "T3": ((26.0, -2.5, 2.0), "left"),
    "T4": ((35.0, -2.5, 2.4), "left"),
    "T5": ((44.0, 2.5, 1.2), "right"),
    "T6": ((52.0, 2.5, 1.0), "right"),
    "T7": ((60.0, -2.5, 2.2), "left"),
    "T8": ((68.0, 0.3, 4.0), "ceiling"),
}
DATUM_CENTERLINE = ((0.0, 0.0, 2.0), (70.0, 0.0, 2.0))


def tag_square(centre: Sequence[float], surface: str, side: float) -> dict[str, Any]:
    """The four corners of a tag, cv2.aruco order (c0 top-left, clockwise) seen from the drift."""
    import numpy as np

    p = np.asarray(centre, dtype=float)
    u = np.array([1.0, 0.0, 0.0])
    v = np.array([0.0, 1.0, 0.0]) if surface == "ceiling" else np.array([0.0, 0.0, 1.0])
    h = side / 2.0
    return {
        "c0": p - u * h + v * h,
        "c1": p + u * h + v * h,
        "c2": p + u * h - v * h,
        "c3": p - u * h - v * h,
    }


def survey_frame(seed: int) -> Any:
    """``T_tls_from_survey``: the survey frame at a national-grid offset, random azimuth."""
    import numpy as np
    from minegs.core.frames import SE3, rot_z

    rng = np.random.default_rng(seed)
    offset = np.array([rng.uniform(4.5e5, 5.5e5), rng.uniform(4.5e5, 5.5e5), rng.uniform(50, 150)])
    return SE3(rot_z(float(rng.uniform(0.0, 360.0))), offset).inverse()


def corner_csv(
    rows: dict[str, Sequence[float]], *, newline: str = "\n", bom: bool = False
) -> bytes:
    """A person's corner CSV (§6.6/§6.7): ``id,x,y,z`` and repr floats."""
    lines = [
        "id,x,y,z",
        *(f"{pid},{float(p[0])!r},{float(p[1])!r},{float(p[2])!r}" for pid, p in rows.items()),
    ]
    text = newline.join(lines) + newline
    return ("\ufeff" if bom else "").encode("utf-8") + text.encode("utf-8")


def reference_ply(points: Any) -> bytes:
    """A float64 PLY with the frame comment of a reference cloud (§6.8)."""
    import numpy as np

    p = np.asarray(points, dtype="<f8").reshape(-1, 3)
    head = (
        "ply\nformat binary_little_endian 1.0\ncomment minegs frame=TLS_GLOBAL\n"
        f"element vertex {len(p)}\nproperty double x\nproperty double y\nproperty double z\n"
        "end_header\n"
    )
    return head.encode("ascii") + p.tobytes()


def _dataset_binding(dataset_dir: Path) -> dict[str, Any]:
    """What a producer of the E57 side copies from the 0C dataset (read here independently)."""
    import json

    m_bytes = (dataset_dir / "manifest.json").read_bytes()
    bc_bytes = (dataset_dir / "build_config.json").read_bytes()
    manifest = json.loads(m_bytes.decode("utf-8"))
    config = json.loads(bc_bytes.decode("utf-8"))["config"]
    sf = config["source_frame"]
    t_src = (
        IDENTITY
        if sf["mode"] == "explicit_identity"
        else tuple(map(tuple, sf["T_tls_from_source"]))
    )
    return {
        "dataset_id": manifest["dataset_id"],
        "manifest_sha256": bsha(m_bytes),
        "build_config_sha256": bsha(bc_bytes),
        "T_tls_from_local": tuple(
            tuple(float(v) for v in r) for r in manifest["coordinate_frames"]["T_tls_from_local"]
        ),
        "T_tls_from_source": t_src,
    }


def e57_accepted(tag_id: str, corners: dict[str, Any]) -> dict[str, Any]:
    """An accepted TLS_GLOBAL tag of an E57 tag set with these corners."""
    import numpy as np

    pts = {c: tuple(float(v) for v in corners[c]) for c in ids.CORNERS}
    ctr = tuple(float(v) for v in np.mean([pts[c] for c in ids.CORNERS], axis=0))
    side = {
        f"{a}{b}": float(np.linalg.norm(np.subtract(pts[a], pts[b])))
        for a, b in (("c0", "c1"), ("c1", "c2"), ("c2", "c3"), ("c3", "c0"))
    }
    return {
        "tag_id": tag_id,
        "status": "accepted",
        "reasons": [],
        "n_centres": 4,
        "n_observations": 24,
        "max_angle_deg": 38.0,
        "rms_mrad": 0.9,
        "rms_px": 0.5,
        "max_obs_residual_mrad": 2.0,
        "loo_ratio_max": 1.1,
        "corners": pts,
        "ctr": ctr,
        "side_lengths_m": side,
        "ctr_sigma_pred_mm": 1.2,
        "elevation_range_deg": None,
        "null_reasons": {"elevation_range_deg": "not_360"},
    }


class DatumScene:
    """A site tree whose datum-check passes unless a test edits it (``tests/test_phase10_datum.py``)."""

    def __init__(self, root: Path, site: dict[str, Any], **parts: Any) -> None:
        self.root = root
        self.site = site
        self.__dict__.update(parts)

    def write(self, name: str = "site.yaml") -> Path:
        return dump_site(self.root / name, self.site)

    def repin(self, key: str, data: bytes) -> None:
        """Rewrite the datum file input *key* (``survey``, ``centerline`` or ``picked``)."""
        d = self.site["datum"]
        pin = d["e57_tags"]["picked"] if key == "picked" else d[key]
        path = self.root / pin["file"]
        path.write_bytes(data)
        pin["sha256"] = bsha(data)

    def pin_dir(self, key: str, published: Published) -> None:
        self.site["datum"][key] = {
            "path": published.directory.relative_to(self.root).as_posix(),
            "record_sha256": published.record_sha256,
        }


def datum_scene(
    root: Path,
    dataset_dir: Path,
    *,
    basis: str = "survey",
    tags: dict[str, tuple[tuple[float, float, float], str]] | None = None,
    control: Sequence[str] = CONTROL,
    check: Sequence[str] = CHECK,
    photo: Sequence[str] = (),
    side_m: float = 0.2,
    seed: int = 7,
    survey_noise: float = 0.002,
    e57_noise: float = 0.003,
    axis_order: str = "ENU",
    declared_axis_order: str | None = None,
    coordinate_kind: str = "local_ground",
    grid_k: float | None = None,
    declared_k: float | None = None,
    unit_scale: float = 1.0,
    survey_corners: dict[str, Sequence[str]] | None = None,
    survey_edit: Callable[[dict[str, Any]], None] | None = None,
    e57_form: str = "triangulated",
    e57_edit: Callable[[dict[str, dict[str, Any]]], None] | None = None,
    e57_rejected: Sequence[str] = (),
    picked_corners: dict[str, Sequence[str]] | None = None,
    picked_edit: Callable[[dict[str, Any]], None] | None = None,
    picked_in: str | None = None,
    centerline: Sequence[Sequence[float]] = DATUM_CENTERLINE,
    frame_label: str | None = "SITE_DATUM",
) -> DatumScene:
    """A site whose datum inputs are all pinned: the 0C dataset *dataset_dir* (read only), a
    reference cloud and an E57 side bound to it, a survey CSV (basis survey) and a centerline.

    Survey: the true corners in the survey frame (``survey_frame(seed)``) with *survey_noise* per
    axis, written in *axis_order* and declared as *declared_axis_order*; ``grid_k`` scales the
    coordinates about their mean (a projected grid), ``unit_scale`` too (feet: 1/0.3048). The
    E57 side: the true corners with a per-tag shift of *e57_noise* per axis (``e57_form``
    ``triangulated``, ``picked`` or ``sfm_internal``). The ``*_edit`` callables get the point
    tables to change before they are written.
    """
    import numpy as np

    tags = dict(DATUM_TAGS if tags is None else tags)
    split_tags = [*control, *check, *photo]
    truth = {t: tag_square(c, s, side_m) for t, (c, s) in tags.items()}
    rng = np.random.default_rng(seed)
    T = survey_frame(seed)
    binding = _dataset_binding(dataset_dir)
    inputs = root / "inputs"
    inputs.mkdir(parents=True, exist_ok=True)

    site = site_dict(root)
    site["tags"] = {"family": "tag36h11", "side_m": side_m, "ids": ids.sorted_tag_ids(tags)}
    site["split"] = {"control": list(control), "check": list(check), "photo": list(photo)}
    d: dict[str, Any] = {
        "basis": basis,
        "e57_dataset": {"path": str(dataset_dir), "record_sha256": binding["manifest_sha256"]},
    }
    site["datum"] = d
    parts: dict[str, Any] = {"truth": truth, "T_tls_from_survey": T, "binding": binding}

    # the reference cloud of the dataset
    cloud = np.concatenate([np.stack(list(c.values())) for c in truth.values()])
    ply = reference_ply(cloud)
    ref_members = [("reference_TLS_GLOBAL.ply", ply), ("reference_TLS_GLOBAL_reg.ply", ply)]
    n = len(cloud)
    ref_body = {
        "dataset_id": binding["dataset_id"],
        "manifest_sha256": binding["manifest_sha256"],
        "build_config_sha256": binding["build_config_sha256"],
        "staging_sha256": sha("staging of the synthetic E57"),
        "T_tls_from_source": binding["T_tls_from_source"],
        "per_scan": [{"scan_id": "scan_000", "n_points": n}],
        "n_points": n,
        "bbox_m": {
            "min": tuple(map(float, cloud.min(axis=0))),
            "max": tuple(map(float, cloud.max(axis=0))),
        },
        "full": {"file": "reference_TLS_GLOBAL.ply", "sha256": bsha(ply), "n_points": n},
        "reg_subsample": {
            "file": "reference_TLS_GLOBAL_reg.ply",
            "sha256": bsha(ply),
            "n_points": n,
            "method": "default_rng(0).choice sorted",
            "cap": 2000000,
        },
    }
    ref_pub = publish_record(inputs, ReferenceCloudRecord, ref_body, ref_members)
    d["reference_cloud"] = {
        "path": ref_pub.directory.relative_to(root).as_posix(),
        "record_sha256": ref_pub.record_sha256,
    }
    parts["ref"] = ref_pub

    # the E57 side
    e57_corners = {
        t: {c: p + shift for c, p in cs.items()}
        for t, cs in truth.items()
        for shift in [rng.normal(0.0, e57_noise, 3)]
    }
    if e57_edit is not None:
        e57_edit(e57_corners)
    if e57_form == "picked":
        rows = {
            f"{t}.{c}": e57_corners[t][c]
            for t in split_tags
            for c in (picked_corners or {}).get(t, ids.CORNERS)
        }
        if picked_edit is not None:
            picked_edit(rows)
        data = corner_csv(rows)
        (root / "picked.csv").write_bytes(data)
        d["e57_tags"] = {
            "picked": {
                "file": "picked.csv",
                "sha256": bsha(data),
                "picked_in_sha256": picked_in or bsha(ply),
                "tool": "합성 도구 (synthetic picking tool)",
                "operator": "합성 작업자",
            }
        }
    else:
        frame = "SFM_INTERNAL" if e57_form == "sfm_internal" else "TLS_GLOBAL"
        tag_bodies = [
            rejected_tag(t) if t in e57_rejected else e57_accepted(t, e57_corners[t])
            for t in ids.sorted_tag_ids(e57_corners)
        ]
        members = tag_csvs(frame, tag_bodies)
        if frame == "TLS_GLOBAL":
            body = e57_tagset_body(members, tag_bodies)
            body["pose_source"] = {
                "kind": "e57_dataset",
                "dataset_id": binding["dataset_id"],
                "manifest_sha256": binding["manifest_sha256"],
                "build_config_sha256": binding["build_config_sha256"],
                "camera_mode": "e57_pinhole",
                "T_tls_from_local": binding["T_tls_from_local"],
            }
        else:
            body = tagset_body(members, tag_bodies)
        tags_pub = publish_record(inputs, TagSetRecord, body, members)
        d["e57_tags"] = {
            "path": tags_pub.directory.relative_to(root).as_posix(),
            "record_sha256": tags_pub.record_sha256,
        }
        parts["e57"] = tags_pub
    parts["e57_corners"] = e57_corners

    # the survey (basis survey)
    if basis == "survey":
        default = {t: ("c0", "c2") for t in control}
        corners_of = {**default, **(survey_corners or {})}
        ground = {
            f"{t}.{c}": T.inverse().apply(truth[t][c]) + rng.normal(0.0, survey_noise, 3)
            for t in split_tags
            for c in corners_of.get(t, ids.CORNERS)
        }
        centre = np.mean(list(ground.values()), axis=0)
        scale = unit_scale * (grid_k if grid_k is not None else 1.0)
        rows = {pid: centre + (p - centre) * scale for pid, p in ground.items()}
        if axis_order == "NEU":
            rows = {pid: p[[1, 0, 2]] for pid, p in rows.items()}
        if survey_edit is not None:
            survey_edit(rows)
        data = corner_csv(rows)
        (root / "survey").mkdir(exist_ok=True)
        (root / "survey" / "측량.csv").write_bytes(data)
        d["survey"] = {
            "file": "survey/측량.csv",
            "sha256": bsha(data),
            "axis_order": declared_axis_order or axis_order,
            "coordinate_kind": coordinate_kind,
            "combined_scale_factor": declared_k,
            "unit": "m",
            "frame_label": frame_label,
            "sigma_m": 0.002,
        }
        if frame_label is None:
            del d["survey"]["frame_label"]
        parts["survey_rows"] = rows

    # the centerline (TLS_GLOBAL)
    cl = "x,y,z\n" + "".join(f"{float(x)!r},{float(y)!r},{float(z)!r}\n" for x, y, z in centerline)
    cl_bytes = cl.encode("utf-8")
    (root / "centerline.csv").write_bytes(cl_bytes)
    d["centerline"] = {"file": "centerline.csv", "sha256": bsha(cl_bytes)}
    return DatumScene(root, site, **parts)
