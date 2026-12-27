"""Synthetic XGRIDS K2 point clouds for the M2 tests (docs/PHASE10_CONTRACT.md §13.9 "P10-39").

Everything here is made up in the test. The LAS writer and both readers use the standard library
and numpy only, never laspy or ``minegs.site.k2_las``, so a test compares two separate codes. A
default file has every feature the PO listed (§13.10): LAS 1.2, point format 3, 34 B records, a
header of 227 B, no variable length record, global_encoding 0, scale 0.0010000000474974513,
offset 0, negative coordinates, colours 0-255 in the 16-bit fields and unsorted GPS times.

Only :func:`to_laz` needs laspy, and imports it when it is called.
"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
from minegs.cli.main import app
from minegs.core.frames import SE3, quat_to_rotmat
from minegs.core.publish import Published
from minegs.site import ids
from minegs.site.datum import datum_check
from minegs.site.k2_cloud import ply_block, ply_head
from minegs.site.k2_records import (
    IMPORT_NULL_REASONS,
    POINT_ATTRIBUTES,
    SOURCE_PLY,
    TLS_PLY,
    UNIT_NOTES,
    K2ImportRecord,
    MetricRegistrationRecord,
)
from minegs.site.records import DatumRecord, InputRef
from typer.testing import CliRunner

import phase10_scene as ps

HEADER_BYTES = 227
SCALE = 0.0010000000474974513  # 0.001 as a float32
#: LAS 1.2 point format 3.
POINT = np.dtype(
    [
        ("X", "<i4"),
        ("Y", "<i4"),
        ("Z", "<i4"),
        ("intensity", "<u2"),
        ("flags", "u1"),
        ("classification", "u1"),
        ("scan_angle", "i1"),
        ("user_data", "u1"),
        ("source_id", "<u2"),
        ("gps_time", "<f8"),
        ("red", "<u2"),
        ("green", "<u2"),
        ("blue", "<u2"),
    ]
)
#: A vertex of the clouds minegs writes.
VERTEX = np.dtype([(k, "<f8") for k in "xyz"] + [(k, "u1") for k in ("red", "green", "blue")])

METRE, FOOT, US_FOOT = 9001, 9002, 9003
HORIZONTAL, VERTICAL = 3076, 4099


# ---------------------------------------------------------------- LAS


def points(n: int, seed: int = 0) -> np.ndarray:
    """*n* points on the walls of a made-up drift, x from -30 to 40 m."""
    rng = np.random.default_rng(seed)
    rec = np.zeros(n, POINT)
    side = rng.choice([-1.0, 1.0], n)
    xyz = (rng.uniform(-30.0, 40.0, n), side * 2.5, rng.uniform(-1.5, 2.5, n))
    for k, v in zip("XYZ", xyz, strict=True):
        rec[k] = np.rint((v + rng.normal(0, 0.005, n)) / SCALE)
    rec["intensity"] = rng.integers(0, 256, n)
    rec["flags"] = 0b00001001  # return 1 of 1
    rec["gps_time"] = 1000.0 + rng.uniform(0, 600, n)
    for k in ("red", "green", "blue"):
        rec[k] = rng.integers(0, 256, n)
    return rec


def las_bytes(
    rec: np.ndarray,
    *,
    version: tuple[int, int] = (1, 2),
    point_format: int = 3,
    scale: Sequence[float] = (SCALE,) * 3,
    offset: Sequence[float] = (0.0,) * 3,
    count: int | None = None,
    vlrs: Sequence[bytes] = (),
    n_vlrs: int | None = None,
    system: bytes = b"SYNTHETIC",
    software: bytes = b"minegs test fixture",
) -> bytes:
    """A LAS file of the records *rec*. *count* and *n_vlrs* let the header say something else."""
    h = bytearray(HEADER_BYTES)
    tail = b"".join(vlrs)
    lo = [float(rec[k].min()) * s + o for k, s, o in zip("XYZ", scale, offset, strict=True)]
    hi = [float(rec[k].max()) * s + o for k, s, o in zip("XYZ", scale, offset, strict=True)]
    h[0:4] = b"LASF"
    h[24], h[25] = version
    h[26:58] = system.ljust(32, b"\0")
    h[58:90] = software.ljust(32, b"\0")
    struct.pack_into(
        "<HHHII",
        h,
        90,
        1,
        2000,
        HEADER_BYTES,
        HEADER_BYTES + len(tail),
        len(vlrs) if n_vlrs is None else n_vlrs,
    )
    struct.pack_into(
        "<BHI", h, 104, point_format, rec.itemsize, len(rec) if count is None else count
    )
    struct.pack_into("<5I", h, 111, len(rec), 0, 0, 0, 0)
    struct.pack_into("<3d", h, 131, *scale)
    struct.pack_into("<3d", h, 155, *offset)
    struct.pack_into("<6d", h, 179, hi[0], lo[0], hi[1], lo[1], hi[2], lo[2])
    return bytes(h) + tail + rec.tobytes()


def write_las(path: Path, n: int = 2500, seed: int = 0, **header: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(las_bytes(points(n, seed), **header))
    return path


def vlr(user: bytes, record_id: int, data: bytes) -> bytes:
    return struct.pack("<H16sHH32s", 0, user, record_id, len(data), b"synthetic") + data


def geokey_vlr(*keys: tuple[int, int], location: int = 0, count: int | None = None) -> bytes:
    """A GeoKeyDirectory of ``(key, value)``; *count* lets it claim another number of keys."""
    data = struct.pack("<4H", 1, 1, 0, len(keys) if count is None else count)
    data += b"".join(struct.pack("<4H", key, location, 1, value) for key, value in keys)
    return vlr(b"LASF_Projection", 34735, data)


def wkt_vlr(text: str = 'LOCAL_CS["made up",UNIT["metre",1]]') -> bytes:
    return vlr(b"LASF_Projection", 2112, text.encode("ascii") + b"\0")


def to_laz(src: Path, dst: Path) -> Path:
    import laspy

    laspy.lib.read_las(str(src)).write(str(dst))
    return dst


def read_las(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """xyz (float64) and rgb of a file of :func:`las_bytes`, by the bytes of its header."""
    data = path.read_bytes()
    start, n = struct.unpack_from("<I", data, 96)[0], struct.unpack_from("<I", data, 107)[0]
    scale, offset = struct.unpack_from("<3d", data, 131), struct.unpack_from("<3d", data, 155)
    rec = np.frombuffer(data, POINT, n, start)
    xyz = [rec[k] * s + o for k, s, o in zip("XYZ", scale, offset, strict=True)]
    return np.column_stack(xyz), np.column_stack([rec[k] for k in ("red", "green", "blue")])


# ---------------------------------------------------------------- the clouds minegs writes


def read_cloud(path: Path) -> SimpleNamespace:
    """``frame``, ``xyz`` and ``rgb`` of a K2 cloud, read without ``read_ply``."""
    data = path.read_bytes()
    head, body = data.split(b"end_header\n", 1)
    lines = head.decode("ascii").splitlines()
    assert lines[:2] == ["ply", "format binary_little_endian 1.0"]
    assert lines[4:] == [f"property double {k}" for k in "xyz"] + [
        f"property uchar {k}" for k in ("red", "green", "blue")
    ]
    n = int(lines[3].removeprefix("element vertex "))
    assert len(body) == n * VERTEX.itemsize
    rec = np.frombuffer(body, VERTEX)
    return SimpleNamespace(
        frame=lines[2].removeprefix("comment minegs frame="),
        xyz=np.column_stack([rec[k] for k in "xyz"]),
        rgb=np.column_stack([rec[k] for k in ("red", "green", "blue")]),
    )


def small_cloud(n: int = 3) -> tuple[np.ndarray, np.ndarray]:
    return np.arange(3.0 * n).reshape(n, 3), np.zeros((n, 3), np.uint8)


def publish_import(
    out_root: Path,
    xyz: np.ndarray,
    rgb: np.ndarray,
    *,
    kind: str = "declared_by_human",
    ply: bytes | None = None,
    **over,
) -> Published:
    """A K2 import set as ``ingest k2 cloud`` publishes it, without laspy and without a LAS (*ply*:
    other bytes for its cloud)."""
    sha = ps.sha("map.las")
    if ply is None:
        ply = ply_head("SOURCE", len(xyz)) + ply_block(xyz, rgb)
    body = {
        "files": [{"path": "k2/map.las", "sha256": sha, "format": "las"}],
        "n_points": len(xyz),
        "unit_evidence": {"kind": kind, "value": "m", "note": UNIT_NOTES[kind]},
        "frame": "SOURCE",
        "point_attributes": list(POINT_ATTRIBUTES),
        "is_3dgs_standard": False,
        "sh_degree": None,
        "has_panoramas": None,
        "has_trajectory": None,
        "null_reasons": IMPORT_NULL_REASONS,
        **over,
    }
    return ps.publish_record(
        out_root,
        K2ImportRecord,
        body,
        [(SOURCE_PLY, ply)],
        inputs=[InputRef(role="k2_cloud", path_as_given="k2/map.las", sha256=sha)],
    )


def registration_body(imported: Published, datum_sha256: str, **over: Any) -> dict[str, Any]:
    """The fields of a registration of the import *imported*, for the split of ``ps.site_dict``;
    its numbers are made up and pass every rule."""
    chainage = {t: 2.0 + 8.0 * int(t[1:]) for t in (*ps.CONTROL, *ps.CHECK)}
    rows = {t: {"tag_id": t, "chainage_m": c, "residual_m": 0.01} for t, c in chainage.items()}
    return {
        "sensor_id": "k2",
        "source_frame": "SOURCE",
        "target_frame": "TLS_GLOBAL",
        "model": "SE3",
        "T": ps.IDENTITY,
        "tag_origin": "picked_by_human",
        "control": [{**rows[t], "loo_residual_m": 0.02} for t in ps.CONTROL],
        "check": [rows[t] for t in ps.CHECK],
        "along_axis_drift_slope_mm_per_m": -0.3,
        "along_axis_drift_slope_se_mm_per_m": 0.05,
        "sim3_diag": {"scale": 0.9765625},
        "reflection_test": {"rms_proper": 0.01, "rms_reflect": 1.7, "verdict": "proper"},
        "datum_record_sha256": datum_sha256,
        "split_sha256": ids.split_sha256({"control": ps.CONTROL, "check": ps.CHECK, "photo": []}),
        "gates": {
            "layout": ps.datum_body(ps.datum_members())["layout"],
            "reflection": "proper",
            "unit_sanity_abs_s_minus_1": 0.0234375,
        },
        "k2_import": {
            "record_sha256": imported.record_sha256,
            "cloud_sha256": dict(imported.members)[SOURCE_PLY],
            "files": [{"sha256": ps.sha("map.las"), "format": "las"}],
            "unit_evidence": {
                "kind": "declared_by_human",
                "value": "m",
                "note": UNIT_NOTES["declared_by_human"],
            },
        },
        **over,
    }


def publish_registration(
    out_root: Path, imported: Published, picked_sha256: str, datum_sha256: str, **over: Any
) -> Published:
    """A registration set as ``ingest k2 register`` publishes it (the cloud is only a cloud)."""
    xyz, rgb = small_cloud()
    return ps.publish_record(
        out_root,
        MetricRegistrationRecord,
        registration_body(imported, datum_sha256, **over),
        [(TLS_PLY, ply_head("TLS_GLOBAL", len(xyz)) + ply_block(xyz, rgb))],
        inputs=[InputRef(role="picked", path_as_given="picked.csv", sha256=picked_sha256)],
    )


# ---------------------------------------------------------------- site.yaml 1.1


def k2_sensor(**artifacts: Any) -> dict[str, Any]:
    return {
        "sensor_id": "k2",
        "kind": "xgrids_k2",
        "role": "measured",
        "artifacts": artifacts,
        "geometry": "sensor_point_cloud",
        "view_model": "none",
    }


def pinned_k2_site(root: Path) -> tuple[dict[str, Any], dict[str, Published]]:
    """A SiteRecord 1.1 with a pinned datum, a K2 sensor (import, picked CSV, registration) at
    ``sensors[3]`` and one ``scanner_assisted`` row."""
    site, pubs = ps.pinned_datum_site(root)
    out = root / "out"
    pubs["import"] = publish_import(out, *small_cloud())
    picked = b"id,x,y,z\nT0.ctr,0,0,0\n"
    (root / "picked.csv").write_bytes(picked)
    pubs["registration"] = publish_registration(
        out, pubs["import"], ps.bsha(picked), pubs["datum"].record_sha256
    )
    site["schema_version"] = "1.1"
    site["sensors"].append(
        k2_sensor(
            k2_import=set_pin(root, pubs["import"]),
            k2_registration=set_pin(root, pubs["registration"]),
            tags=picked_pin(picked, pubs["import"]),
        )
    )
    site["scanner_assisted"] = [
        {
            "row_id": "theta_k2depth",
            "base": "theta",
            "supervised_by": "k2",
            "exclude": None,
            "artifacts": {
                "run": ps.artifact_dir(root, "sa/run", "run.json"),
                "surfaces": {
                    s: ps.artifact_dir(root, f"sa/{s}", "surface.json") for s in ("15000", "30000")
                },
            },
            "geometry": "minegs_surface",
            "view_model": "minegs_run_ply",
        }
    ]
    return site, pubs


def set_pin(root: Path, pub: Published) -> dict[str, str]:
    path = pub.directory.relative_to(root).as_posix()
    return {"path": path, "record_sha256": pub.record_sha256}


def picked_pin(csv: bytes, imported: Published) -> dict[str, Any]:
    """``artifacts.tags`` for the bytes of picked.csv, picked in the cloud of *imported*."""
    return {
        "picked": {
            "file": "picked.csv",
            "sha256": ps.bsha(csv),
            "picked_in_sha256": dict(imported.members)[SOURCE_PLY],
            "tool": "CloudCompare 2.13",
            "operator": "홍길동",
        }
    }


# ---------------------------------------------------------------- a site to register


def k2_frame(seed: int) -> SE3:
    """TLS_GLOBAL from a made-up scanner frame: any rotation, an origin tens of metres away."""
    rng = np.random.default_rng(seed)
    q = rng.normal(size=4)
    return SE3(quat_to_rotmat(q / np.linalg.norm(q)), rng.uniform(-50.0, 50.0, 3))


NO_DATUM_NOISE = {"survey_noise": 0.0, "e57_noise": 0.0}


class K2Scene:
    """A site whose DatumRecord ``site datum-check`` made, with one K2 sensor: an import set and
    the tag corners picked in it. ``T`` is the true SE3 from the K2 cloud to TLS_GLOBAL.

    *datum* goes to ``ps.datum_scene``, whose noise is off here: with it the datum alone is
    several mm away from the truth. Noise, scale and drift of the K2 side are arguments of
    :meth:`pick`."""

    def __init__(self, root: Path, dataset_dir: Path, **datum: Any):
        scene = ps.datum_scene(root, dataset_dir, **{**NO_DATUM_NOISE, **datum})
        published = datum_check(scene.write(), root / "out").published
        assert published is not None
        scene.pin_dir("record", published)
        self.root, self.site, self.truth = root, scene.site, scene.truth
        self.datum_dir = published.directory
        self.T = k2_frame(0)
        self.site["schema_version"] = "1.1"
        self.sensor = k2_sensor()
        self.site["sensors"].append(self.sensor)
        self.bring(publish_import(root / "out", *small_cloud(20)))
        self.pick()

    def copy(self, root: Path) -> K2Scene:
        """This scene in another folder, to be edited there."""
        shutil.copytree(self.root, root)
        new = copy.copy(self)
        new.root, new.datum_dir = root, root / self.datum_dir.relative_to(self.root)
        new.site = copy.deepcopy(self.site)
        new.sensor = new.site["sensors"][-1]
        return new

    @property
    def import_dir(self) -> Path:
        return self.root / self.sensor["artifacts"]["k2_import"]["path"]

    @property
    def picked(self) -> Path:
        return self.root / "picked.csv"

    def bring(self, imported: Published) -> None:
        """Pin the import set *imported*."""
        self.imported = imported
        self.sensor["artifacts"]["k2_import"] = set_pin(self.root, imported)

    def pin_picked(self, csv: bytes) -> None:
        self.picked.write_bytes(csv)
        self.sensor["artifacts"]["tags"] = picked_pin(csv, self.imported)

    def pick(
        self,
        *,
        truth: dict[str, dict[str, np.ndarray]] | None = None,
        noise: float = 0.0,
        scale: float = 1.0,
        drift: float = 0.0,
        seed: int = 0,
        edit: Callable[[dict[str, np.ndarray]], None] | None = None,
    ) -> dict[str, np.ndarray]:
        """Pick the corners of *truth* in the K2 cloud and pin the CSV. The scan is *drift* m per m
        too long along the axis (x of TLS_GLOBAL), then *scale* times too large; *noise* is per
        corner and axis. *edit* changes the rows before they are written."""
        rng = np.random.default_rng(seed)
        rows = {}
        for tag, corners in (truth or self.truth).items():
            for c, p in corners.items():
                seen = self.T.inverse().apply(p * [1.0 + drift, 1.0, 1.0]) * scale
                rows[f"{tag}.{c}"] = seen + rng.normal(0.0, noise, 3)
        if edit is not None:
            edit(rows)
        self.pin_picked(ps.corner_csv(rows))
        return rows

    def edit_datum_csv(self, name: str, edit: Callable[[bytes], bytes], *, bind: bool) -> None:
        """Change a CSV of the datum in place; with *bind* its digests in datum.json and the pin
        of datum.json follow, as if the datum had been made with it."""
        path, record = self.datum_dir / name, self.datum_dir / DatumRecord.RECORD_FILE
        old = ps.bsha(path.read_bytes())
        path.write_bytes(edit(path.read_bytes()))
        if bind:
            text = record.read_text(encoding="utf-8")
            assert text.count(old) == 2  # members[] and outputs
            record.write_text(
                text.replace(old, ps.bsha(path.read_bytes())), encoding="utf-8", newline=""
            )
            self.site["datum"]["record"]["record_sha256"] = ps.bsha(record.read_bytes())

    def write(self) -> Path:
        return ps.dump_site(self.root / "site.yaml", self.site)

    def register(self, out: str = "reg") -> SimpleNamespace:
        """``ingest k2 register``: ``code``, ``out``, ``err``, and of a written set its
        ``directory`` and ``record``."""
        r = run(
            *("ingest", "k2", "register", self.import_dir, "--site", self.write()),
            *("--picked", self.picked, "--out-root", self.root / out),
        )
        if r.code == 0:
            (r.directory,) = (self.root / out).glob("k2reg_*")
            text = (r.directory / MetricRegistrationRecord.RECORD_FILE).read_text(encoding="utf-8")
            r.record = json.loads(text)
        return r


# ---------------------------------------------------------------- the command line

_SGR = re.compile(r"\x1b\[[0-9;]*m")


def plain(text: str) -> str:
    """*text* as one line without colour codes and box characters: CI's console is coloured and
    narrow."""
    text = _SGR.sub("", text)
    return " ".join("".join(" " if "─" <= c <= "╿" else c for c in text).split())


def python(code: str, *argv: object) -> subprocess.CompletedProcess:
    """*code* in a new process with the import path of this one."""
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(p for p in sys.path if p), "COLUMNS": "400"}
    return subprocess.run(
        [sys.executable, "-c", code, *map(str, argv)],
        env=env,
        capture_output=True,
        encoding="utf-8",
        timeout=300,
        check=False,
    )


def run_without_laspy(*argv: object) -> subprocess.CompletedProcess:
    """``minegs`` in a new process in which laspy and lazrs cannot be imported."""
    return python(
        "import sys\n"
        "sys.modules['laspy'] = sys.modules['lazrs'] = None\n"
        "from minegs.cli.main import app\n"
        "app()\n",
        *argv,
    )


def run(*argv: object) -> SimpleNamespace:
    """``minegs`` in this process; an uncaught exception fails the test and shows itself."""
    try:
        runner = CliRunner(mix_stderr=False)
    except TypeError:
        runner = CliRunner()
    res = runner.invoke(app, [str(a) for a in argv], env={"COLUMNS": "400"})
    if res.exception is not None and not isinstance(res.exception, SystemExit):
        raise res.exception
    err = res.stderr if res.stderr_bytes is not None else ""
    assert "Traceback" not in res.output + err, res.output + err
    return SimpleNamespace(code=res.exit_code, out=res.stdout, err=plain(err))
