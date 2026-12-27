"""Phase 10 M2 ``minegs ingest k2 cloud`` (docs/PHASE10_CONTRACT.md §13.9 "P10-39", §6.12, §7.1).

P10-T63, P10-T64, P10-T151 to P10-T154, P10-T157, P10-T158, P10-T160 and the k2_ part of P10-T117
to P10-T120 and P10-T122 to P10-T124. Every LAS is made in the test by a writer that uses neither
laspy nor the reader under test, and the point count is no multiple of the block size.

Nothing here imports laspy at the head: the CI jobs without the ``k2`` extra collect this file.
"""

from __future__ import annotations

import ast
import json
import math
import os
import struct
import sys
from pathlib import Path

import numpy as np
import pytest
import typer.main
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.pointcloud import PointCloud, write_ply
from minegs.site import k2_cloud, k2_las
from minegs.site.guard import minegs_strings
from minegs.site.k2_records import K2_RECORD_MODELS, K2ImportRecord
from minegs.site.records import load_set
from minegs.viz.wording import ranking_violations
from pydantic import ValidationError

import phase10_k2 as k2
import phase10_scene as ps
from phase10_k2 import FOOT, HORIZONTAL, METRE, US_FOOT, VERTICAL, geokey_vlr, plain, run, wkt_vlr
from test_phase10_exit_codes import _child, _commands
from test_phase10_infra import _message_literals
from test_phase10_records import MATURITY_KEY, _bare_floats, _keys, _nulls_without_reason

CLI = Path(k2_cloud.__file__).parents[1] / "cli" / "k2.py"
N = 2500
DECLARED = "사람이 선언한 단위"
real_publish_set = k2_cloud.publish_set


@pytest.fixture
def small_blocks(monkeypatch):
    monkeypatch.setattr(k2_las, "CHUNK_POINTS", 1000)


def cloud(file, out, *options):
    return run("ingest", "k2", "cloud", file, "--out-root", out, *options)


def imported(file: Path, out: Path, *options) -> tuple[dict, Path, str]:
    """The record, the directory and the console of an accepted import."""
    r = cloud(file, out, *options)
    assert r.code == 0, r.err
    (directory,) = out.iterdir()
    assert sorted(p.name for p in directory.iterdir()) == ["k2_SOURCE.ply", "k2_import.json"]
    load_set(directory, K2ImportRecord)  # its member still has the recorded sha256
    record = json.loads((directory / "k2_import.json").read_text(encoding="utf-8"))
    return record, directory, r.out


def refused(file: Path, out: Path, *fragments: str, options=("--unit", "m"), code: int = 2) -> str:
    r = cloud(file, out, *options)
    assert r.code == code, r.out + r.err
    assert r.out == "" and not out.exists()
    for f in fragments:
        assert f in r.err, (f, r.err)
    return r.err


# ---------------------------------------------------------------- the points


@pytest.mark.parametrize("form", ["las", "laz"])
def test_t151_the_cloud_is_the_file_bit_for_bit(tmp_path, small_blocks, monkeypatch, form):
    """P10-T151: xyz, colour and order as an independent reader finds them; read in blocks."""
    las = k2.write_las(tmp_path / "map.las")
    file = las if form == "las" else k2.to_laz(las, tmp_path / "map.laz")

    def whole(*a, **kw):
        raise AssertionError("the whole file is read at once")

    for name in ("read", "lib.read_las", "LasReader.read"):
        monkeypatch.setattr(f"laspy.{name}", whole)
    blocks = []
    real_block = k2_cloud.ply_block

    def ply_block(xyz, rgb):
        blocks.append(len(xyz))
        return real_block(xyz, rgb)

    monkeypatch.setattr(k2_cloud, "ply_block", ply_block)
    record, directory, out = imported(file, tmp_path / "out", "--unit", "m")
    got, (xyz, rgb) = k2.read_cloud(directory / "k2_SOURCE.ply"), k2.read_las(las)
    assert got.frame == record["frame"] == "SOURCE"
    assert xyz[:, 0].min() < 0 < xyz[:, 0].max()
    assert got.xyz.tobytes() == xyz.tobytes()
    assert np.array_equal(got.rgb, rgb)
    assert blocks == [1000, 1000, 500]
    assert record["n_points"] == N and f"points: {N} read" in out
    assert record["files"] == [
        {"path": str(file), "sha256": ps.bsha(file.read_bytes()), "format": form}
    ]
    assert ("form: LAZ of LAS 1.2" if form == "laz" else "form: LAS 1.2") in out
    assert record["inputs"][0]["path_as_given"] == str(file)


def test_the_cloud_is_read_again_in_blocks(tmp_path, small_blocks):
    """The file is the one ``write_ply`` would make of the whole cloud. ``iter_ply`` gives back
    what was written and refuses another frame, count or length."""
    las = k2.write_las(tmp_path / "map.las")
    _, directory, _ = imported(las, tmp_path / "out", "--unit", "m")
    ply = directory / "k2_SOURCE.ply"
    blocks = list(k2_cloud.iter_ply(ply, "SOURCE", N))
    assert [len(xyz) for xyz, _ in blocks] == [1000, 1000, 500]
    want = k2.read_cloud(ply)
    whole = PointCloud(want.xyz, want.rgb, frame="SOURCE")
    assert write_ply(whole, tmp_path / "w.ply", xyz_dtype="f8").read_bytes() == ply.read_bytes()
    assert np.concatenate([xyz for xyz, _ in blocks]).tobytes() == want.xyz.tobytes()
    assert np.array_equal(np.concatenate([rgb for _, rgb in blocks]), want.rgb)
    for frame, n in (("TLS_GLOBAL", N), ("SOURCE", N - 1)):
        with pytest.raises(ContractError, match=f"not the {n} points in frame {frame}"):
            next(k2_cloud.iter_ply(ply, frame, n))
    ply.write_bytes(ply.read_bytes()[:-1])
    with pytest.raises(ContractError, match=f"not the {N} points"):
        next(k2_cloud.iter_ply(ply, "SOURCE", N))


def test_a_cloud_cut_while_it_is_read_is_refused(tmp_path, small_blocks):
    """Inside a point; a cut between two points is left to the hash after reading."""
    xyz, rgb = k2.small_cloud(N)
    ply = tmp_path / "k2_SOURCE.ply"
    ply.write_bytes(k2.ply_head("SOURCE", N) + k2.ply_block(xyz, rgb))
    blocks = k2_cloud.iter_ply(ply, "SOURCE", N)
    next(blocks)
    os.truncate(ply, ply.stat().st_size - 40)
    with pytest.raises(ContractError, match="changed while it was read"):
        list(blocks)


def test_t154_eight_bit_colour_is_kept_and_sixteen_bit_is_refused(tmp_path, small_blocks):
    """P10-T154: one value of 256 in the last point refuses the whole file."""
    rec = k2.points(N)
    rec["red"][:3] = (0, 1, 255)
    las = tmp_path / "a.las"
    las.write_bytes(k2.las_bytes(rec))
    _, directory, _ = imported(las, tmp_path / "out", "--unit", "m")
    rgb = k2.read_cloud(directory / "k2_SOURCE.ply").rgb
    assert rgb[:3, 0].tolist() == [0, 1, 255]
    assert np.array_equal(rgb[:, 2], rec["blue"])
    rec["green"][-1] = 256
    las = tmp_path / "b.las"
    las.write_bytes(k2.las_bytes(rec))
    refused(las, tmp_path / "out2", "above 255", "16-bit colour is not opened")


# ---------------------------------------------------------------- damaged files


def _patched(data: bytes, at: int, value: bytes) -> bytes:
    return data[:at] + value + data[at + len(value) :]


def _scale(value: float):
    return lambda b: _patched(b, 131 + 8, struct.pack("<d", value))  # of y


START = k2.HEADER_BYTES
DAMAGED_LAS = {
    "cut at a block edge": (lambda b: b[: START + 1000 * 34], "cut or damaged"),
    "cut inside a block": (lambda b: b[: START + 1500 * 34], "cut or damaged"),
    "cut inside a record": (lambda b: b[: START + 1500 * 34 + 7], "cut or damaged"),
    "cut inside the header": (lambda b: b[:200], "ends inside the LAS header"),
    "count one less": (lambda b: _patched(b, 107, struct.pack("<I", N - 1)), "needs exactly"),
    "count one more": (lambda b: _patched(b, 107, struct.pack("<I", N + 1)), "needs exactly"),
    "count 0": (lambda b: _patched(b, 107, struct.pack("<I", 0)), "0 points"),
    "no points at all": (lambda b: _patched(b[:START], 107, bytes(4)), "0 points"),
    "34 bytes more": (lambda b: b + bytes(34), "needs exactly"),
    "scale nan": (_scale(math.nan), "the scale of y in the header is nan"),
    "scale inf": (_scale(math.inf), "the scale of y in the header is inf"),
    "scale 0": (_scale(0.0), "the scale of y in the header is 0.0"),
    "scale negative": (_scale(-0.001), "the scale of y in the header is -0.001"),
    "scale too large": (_scale(1e300), "scale and offset of y"),
    "offset nan": (lambda b: _patched(b, 155 + 16, struct.pack("<d", math.nan)), "offset of z"),
    "points start past the end": (
        lambda b: _patched(b, 96, struct.pack("<I", 2**32 - 1)),
        "cut or damaged",
    ),
    "header past the start of the points": (
        lambda b: _patched(b, 94, struct.pack("<H", 60000)),
        "do not hold a header of 60000 bytes and points from byte 227",
    ),
    "records past the points": (lambda b: _patched(b, 100, struct.pack("<I", 3)), "runs past"),
}


@pytest.mark.parametrize("how", list(DAMAGED_LAS))
def test_t152_a_damaged_las_is_refused(tmp_path, small_blocks, how):
    """P10-T152: laspy reads most of these without an error; each is exit 2 with no output."""
    damage, fragment = DAMAGED_LAS[how]
    las = k2.write_las(tmp_path / "map.las")
    las.write_bytes(damage(las.read_bytes()))
    refused(las, tmp_path / "out", fragment)


def test_t152_a_reader_that_drops_the_last_block_is_refused(tmp_path, small_blocks, monkeypatch):
    """P10-T152: the number of points read is compared with the header after reading."""
    real = k2_las.read_chunks

    def short(path, head):
        return iter(list(real(path, head))[:-1])

    monkeypatch.setattr(k2_las, "read_chunks", short)
    refused(
        k2.write_las(tmp_path / "map.las"),
        tmp_path / "out",
        "2000 points were read, but the header says 2500",
    )


# A LAZ of ``to_laz``: the header, the one record of laszip (its data from byte 281), the points.
LASZIP = k2.HEADER_BYTES + 54
CHUNK_SIZE = LASZIP + 12
N_ITEMS = LASZIP + 32
FIRST_ITEM = LASZIP + 34  # its type, bytes and version, two bytes each


def _laz(tmp_path: Path, n: int = N) -> tuple[Path, bytes, int, int]:
    """A LAZ file, its bytes, the start of its points and the place of its chunk table."""
    path = k2.to_laz(k2.write_las(tmp_path / "map.las", n), tmp_path / "map.laz")
    data = path.read_bytes()
    (start,) = struct.unpack_from("<I", data, 96)
    (table,) = struct.unpack_from("<q", data, start)
    assert data[k2.HEADER_BYTES + 2 :].startswith(b"laszip encoded")
    return path, data, start, table


def _flipped(data: bytes, at: int, mask: int) -> bytes:
    return _patched(data, at, bytes([data[at] ^ mask]))


DAMAGED_LAZ = {
    "cut in the middle": (lambda b, start, table: b[: len(b) // 2], "chunk table"),
    "cut before the points": (lambda b, start, table: b[: start + 4], "chunk table"),
    "one byte short": (lambda b, start, table: b[: table + 7], "chunk table"),
    "table at the end": (lambda b, s, t: _patched(b, s, struct.pack("<q", -1)), "chunk table"),
    "chunk size 0": (lambda b, s, t: _patched(b, CHUNK_SIZE, bytes(4)), "chunk table"),
    "chunk size varies": (lambda b, s, t: _patched(b, CHUNK_SIZE, b"\xff" * 4), "chunk table"),
    "no laszip record": (lambda b, s, t: _patched(b, START + 2, b"x"), "laszip record"),
    # lazrs reads this one without an error, and nearly every point is somewhere else
    "an item type": (lambda b, s, t: _patched(b, FIRST_ITEM, b"\x07"), "laszip record"),
    "an item size": (lambda b, s, t: _flipped(b, FIRST_ITEM + 2, 1), "laszip record"),
    "one item less": (lambda b, s, t: _patched(b, N_ITEMS, b"\x02"), "laszip record"),
    "another id of the laszip record": (lambda b, s, t: _flipped(b, START + 18, 1), "(ValueError)"),
    "a byte of the points": (lambda b, s, t: _flipped(b, s + 105, 255), "(LazrsError)"),
}


@pytest.mark.parametrize("how", list(DAMAGED_LAZ))
def test_t152_a_damaged_laz_is_refused(tmp_path, how):
    """P10-T152: a cut LAZ is found by its chunk table. The last two reach the reader, whose own
    errors become the refusal."""
    damage, fragment = DAMAGED_LAZ[how]
    path, data, start, table = _laz(tmp_path)
    path.write_bytes(damage(data, start, table))
    refused(path, tmp_path / "out", "the file is cut or damaged", fragment)


def test_t152_a_panic_of_the_reader_is_a_refusal(tmp_path, monkeypatch):
    """A panic of lazrs is no ``Exception``. The one known way to get it, an item size, is refused
    by the check of the laszip record, so that check is off here."""
    monkeypatch.setattr(k2_las, "_check_laz", lambda *a: None)
    path, data, _, _ = _laz(tmp_path)
    path.write_bytes(_flipped(data, FIRST_ITEM + 2, 4))
    refused(path, tmp_path / "out", "the file is cut or damaged", "(PanicException)")


@pytest.mark.parametrize("n", [1, 2, 50_000, 50_001, 120_001])
def test_a_laz_of_one_point_many_times_is_imported(tmp_path, n):
    """The least bytes a chunk can have: only its first point is written as it is."""
    las = tmp_path / "map.las"
    las.write_bytes(k2.las_bytes(np.repeat(k2.points(1), n)))
    record, directory, _ = imported(
        k2.to_laz(las, tmp_path / "map.laz"), tmp_path / "out", "--unit", "m"
    )
    assert record["n_points"] == n
    xyz = k2.read_cloud(directory / "k2_SOURCE.ply").xyz
    assert xyz.tobytes() == k2.read_las(las)[0].tobytes()


def test_a_laz_count_lowered_over_a_chunk_edge_is_refused(tmp_path):
    """60,000 points are two chunks of the LAZ, 40,000 are one. Inside one chunk a lowered count
    cannot be found: that is the recorded limit, and the console shows the number that was read."""
    path, data, _, _ = _laz(tmp_path, 60_000)
    path.write_bytes(_patched(data, 107, struct.pack("<I", 40_000)))
    refused(path, tmp_path / "out", "chunk table", "40000 points")
    path.write_bytes(_patched(data, 107, struct.pack("<I", 59_999)))
    record, _, out = imported(path, tmp_path / "out", "--unit", "m")
    assert record["n_points"] == 59_999 and "points: 59999 read" in out


def _chunks_of_one_point(b: bytes, start: int, table: int) -> bytes:
    """Three numbers that agree with each other and with no file of this size: 2**32 - 1 points in
    as many chunks."""
    for at in (107, CHUNK_SIZE, table + 4):
        b = _patched(b, at, struct.pack("<I", 2**32 - 1 if at != CHUNK_SIZE else 1))
    return b


IN_A_CHILD = {
    "table offset": (lambda b, s, t: _flipped(b, s, 64), 2),
    "chunk count": (lambda b, s, t: _flipped(b, t + 7, 64), 2),
    "more chunks than bytes": (_chunks_of_one_point, 2),
    "chunk size": (lambda b, s, t: _flipped(b, CHUNK_SIZE + 3, 64), 0),
}


@pytest.mark.parametrize("how", list(IN_A_CHILD))
def test_t152_a_damaged_laz_never_ends_the_process(tmp_path, how):
    """Without the table check, or with the parallel reader of lazrs, these end the process with
    SIGABRT (code -6), which no ``except`` sees; hence the child. The third one asks for 64 GB. The
    last one is still read: its chunk table fits, and with one chunk the size is not used."""
    damage, code = IN_A_CHILD[how]
    path, data, start, table = _laz(tmp_path)
    path.write_bytes(damage(data, start, table))
    out = tmp_path / "out"
    done = _child("ingest", "k2", "cloud", path, "--unit", "m", "--out-root", out)
    assert done.returncode == code, done.stdout + done.stderr
    assert "Traceback" not in done.stdout + done.stderr
    if code == 2:
        assert "the file is cut or damaged" in plain(done.stderr) and not out.exists()
    else:
        (directory,) = out.iterdir()
        xyz, _ = k2.read_las(tmp_path / "map.las")
        assert k2.read_cloud(directory / "k2_SOURCE.ply").xyz.tobytes() == xyz.tobytes()


# ---------------------------------------------------------------- the unit

VENDOR = k2.vlr(b"vendor", 7, bytes(20))
FEET = geokey_vlr((HORIZONTAL, FOOT))
FEET_3 = geokey_vlr((1024, 1), (HORIZONTAL, FOOT), (VERTICAL, FOOT))
MIB = 1 << 20  # the header is searched in blocks of this size


def _claims(record: bytes, length: int) -> bytes:
    """*record* with another data length in its head."""
    return _patched(record, 20, struct.pack("<H", length))


def _vendors(n: int) -> list[bytes]:
    """Vendor records of *n* bytes together."""
    sizes = [*[65536] * (n // 65536), n % 65536]
    return [k2.vlr(b"vendor", 7, bytes(size - 54)) for size in sizes]


#: P10-T153: the records of a file, and what its refusal says or the number its header gives.
METRES = {
    "3076": [geokey_vlr((HORIZONTAL, METRE))],
    "3076 and 4099": [geokey_vlr((1024, 1), (HORIZONTAL, METRE), (VERTICAL, METRE))],
    "with a WKT text": [
        wkt_vlr('LOCAL_CS["made up",UNIT["foot",0.3048]]'),
        geokey_vlr((HORIZONTAL, METRE)),
    ],
    "next to a text with the name of the record": [
        k2.vlr(b"vendor", 7, b'{"user_id": "LASF_Projection"}'),
        geokey_vlr((HORIZONTAL, METRE)),
    ],
    "named at the end of a block": [*_vendors(MIB - 18), geokey_vlr((HORIZONTAL, METRE))],
}
NOT_METRES = {
    "foot": ([geokey_vlr((HORIZONTAL, FOOT))], "GeoKey 3076 is 9002 (foot)"),
    "US foot": ([geokey_vlr((HORIZONTAL, US_FOOT))], "9003 (US survey foot)"),
    "foot up": (
        [geokey_vlr((HORIZONTAL, METRE), (VERTICAL, FOOT))],
        "vertical unit that is not the metre: GeoKey 4099 is 9002 (foot)",
    ),
    "another number": ([geokey_vlr((HORIZONTAL, 9030))], "GeoKey 3076 is 9030,"),
    "foot with a WKT text": ([wkt_vlr(), geokey_vlr((HORIZONTAL, FOOT))], "9002 (foot)"),
    "foot under a damaged user id": (
        [geokey_vlr((HORIZONTAL, FOOT)).replace(b"LASF_Projection\0", b"LASF_Projection\1")],
        "9002 (foot)",
    ),
}
UNREADABLE = {
    "WKT only": ([wkt_vlr()], None),
    "no 3076": ([geokey_vlr((1024, 1), (VERTICAL, METRE))], None),
    "cut record": ([geokey_vlr((HORIZONTAL, METRE), count=2)], None),
    "record of 4 bytes": ([k2.vlr(b"LASF_Projection", 34735, bytes(4))], None),
    "user-defined": ([geokey_vlr((HORIZONTAL, 32767))], None),
    "undefined up": ([geokey_vlr((HORIZONTAL, METRE), (VERTICAL, 0))], None),
    "value elsewhere": ([geokey_vlr((HORIZONTAL, METRE), location=34736)], None),
    "two directories": ([geokey_vlr((HORIZONTAL, METRE))] * 2, None),
    "3076 twice": ([geokey_vlr((HORIZONTAL, FOOT), (HORIZONTAL, METRE))], None),
    "4099 twice": (
        [geokey_vlr((HORIZONTAL, METRE), (VERTICAL, FOOT), (VERTICAL, METRE))],
        None,
    ),
    "hidden by the count": ([FEET], 0),
    "hidden by the count over a block edge": ([bytes(MIB - 10), FEET], 0),
    "hidden by the length of another record": ([_claims(VENDOR, 20 + len(FEET)), FEET], 1),
    "hidden by one bit of a length": ([_claims(VENDOR, 20 ^ 32), FEET_3], 2),
    "hidden inside another record": ([k2.vlr(b"vendor", 7, b"abcd" + FEET)], 1),
    # the listed one is read as a record in spite of its last id byte, and is not the one searched
    "one found with a damaged id, one hidden by a length": (
        [
            _patched(geokey_vlr((HORIZONTAL, METRE)), 17, b"\x01"),
            _claims(VENDOR, 20 + len(FEET)),
            FEET,
        ],
        2,
    ),
    "metres hidden by the count": ([geokey_vlr((HORIZONTAL, METRE))], 0),
    "one hidden, one not": ([geokey_vlr((HORIZONTAL, METRE)), geokey_vlr((HORIZONTAL, FOOT))], 1),
}
GIVEN = pytest.mark.parametrize("options", [(), ("--unit", "m")], ids=["no-unit", "unit-m"])


def _with_records(tmp_path: Path, vlrs, n_vlrs=None) -> Path:
    return k2.write_las(tmp_path / "map.las", 50, vlrs=vlrs, n_vlrs=n_vlrs)


@pytest.mark.parametrize(
    "vlrs",
    [[], [VENDOR, k2.vlr(b"vendor", 8, b'{"user_id": "LASF_Projection"}')]],
    ids=["no records", "records of a vendor"],
)
def test_t153_a_declared_unit_is_recorded_as_declared(tmp_path, vlrs):
    record, _, out = imported(_with_records(tmp_path, vlrs), tmp_path / "out", "--unit", "m")
    assert record["unit_evidence"] == {"kind": "declared_by_human", "value": "m", "note": DECLARED}
    assert f"unit m: declared_by_human ({DECLARED})" in out


@pytest.mark.parametrize("which", list(METRES))
@GIVEN
def test_t153_metres_in_the_header_are_the_header_s_evidence(tmp_path, which, options):
    record, _, out = imported(_with_records(tmp_path, METRES[which]), tmp_path / "out", *options)
    evidence = record["unit_evidence"]
    assert (evidence["kind"], evidence["value"]) == ("las_geokey", "m")
    assert "3076" in evidence["note"] and "9001" in evidence["note"]
    assert "unit m: las_geokey" in out and DECLARED not in out


@pytest.mark.parametrize("which", list(NOT_METRES))
@GIVEN
def test_t153_another_unit_is_refused_whatever_is_declared(tmp_path, which, options):
    vlrs, fragment = NOT_METRES[which]
    las = _with_records(tmp_path, vlrs)
    refused(las, tmp_path / "out", fragment, "not the metre", options=options)


@pytest.mark.parametrize("which", list(UNREADABLE))
@GIVEN
def test_t153_an_unreadable_unit_is_refused_whatever_is_declared(tmp_path, which, options):
    las = _with_records(tmp_path, *UNREADABLE[which])
    refused(las, tmp_path / "out", "no linear unit can be read", options=options)


def test_a_unit_hidden_in_a_longer_header_is_found(tmp_path):
    """The header's own size names the start of the records, so it can hide one as well."""
    record = geokey_vlr((HORIZONTAL, FOOT))
    las = _with_records(tmp_path, [record], 0)
    data = las.read_bytes()
    las.write_bytes(_patched(data, 94, struct.pack("<H", k2.HEADER_BYTES + len(record))))
    refused(las, tmp_path / "out", "no linear unit can be read")


@pytest.mark.parametrize("unit", ["ft", "M", "mm", ""])
def test_t153_the_option_takes_only_m(tmp_path, unit):
    las = _with_records(tmp_path, METRES["3076"])
    refused(las, tmp_path / "out", "--unit takes only m", options=("--unit", unit))


# ---------------------------------------------------------------- other forms


def _ply(path: Path, *names: str) -> Path:
    head = ["ply", "format binary_little_endian 1.0", "element vertex 1"]
    head += [f"property float {n}" for n in names] + ["end_header\n"]
    path.write_bytes("\n".join(head).encode("ascii") + bytes(4 * len(names)))
    return path


XYZ = ("x", "y", "z")
GAUSSIAN = (
    *XYZ,
    *(f"f_dc_{i}" for i in range(3)),
    *(f"f_rest_{i}" for i in range(9)),
    "opacity",
    *(f"scale_{i}" for i in range(3)),
    *(f"rot_{i}" for i in range(4)),
)


def test_t63_without_a_unit_nothing_is_imported(tmp_path):
    """P10-T63: a LAS without a unit and without ``--unit`` (as §13.9 reads it), US feet, a PLY
    cloud, and a folder that holds only a proprietary file."""
    out = tmp_path / "out"
    las = k2.write_las(tmp_path / "map.las")
    refused(las, out, "the LAS header has no unit", "--unit m", "no default", options=())
    feet = k2.write_las(tmp_path / "feet.las", vlrs=[geokey_vlr((HORIZONTAL, US_FOOT))])
    refused(feet, out, "US survey foot", options=())
    ply = _ply(tmp_path / "cloud.ply", *XYZ)
    refused(ply, out, "a PLY point cloud", "no field for the unit")
    export = tmp_path / "export"
    export.mkdir()
    (export / "scan.lcc").write_bytes(b"made up")
    refused(export, out, "without a LAS or LAZ file", "STOP S3", "export the point cloud as LAS")


@pytest.mark.parametrize(
    "names",
    [
        GAUSSIAN,
        tuple(n for n in GAUSSIAN if n != "rot_3"),
        (*GAUSSIAN, "f_rest_9"),
        (*GAUSSIAN, "vendor_attribute"),
        (*XYZ, "f_rest_0"),
    ],
    ids=["standard", "no-rot_3", "ten-f_rest", "vendor", "f_rest-only"],
)
def test_t64_every_3dgs_ply_is_refused(tmp_path, names):
    """P10-T64: M2 opens no 3DGS PLY at all, so this is no test of a loader."""
    refused(_ply(tmp_path / "model.ply", *names), tmp_path / "out", "3DGS PLY")


NO_TIME = np.dtype([field for field in k2.POINT.descr if field[0] != "gps_time"])
TWO_MORE = np.dtype([*k2.POINT.descr, ("extra", "V2")])


def _las14(path: Path) -> Path:
    """LAS 1.4 with point format 7 (36 B records), written by laspy: it is refused by its header."""
    import laspy

    las = laspy.create(point_format=7, file_version="1.4")
    las.x = las.y = las.z = np.arange(50.0)
    las.write(str(path))
    return path


OTHER_FORMS = {
    "LAS 1.4 format 7": (_las14, ("LAS 1.4", "point format 7", "36 B")),
    "LAS 1.2 format 2": (
        lambda p: p.write_bytes(k2.las_bytes(np.zeros(50, NO_TIME), point_format=2)),
        ("LAS 1.2", "point format 2", "26 B"),
    ),
    "LAS 1.2 format 2 in 34 B": (
        lambda p: p.write_bytes(k2.las_bytes(np.zeros(50, k2.POINT), point_format=2)),
        ("LAS 1.2", "point format 2", "34 B"),
    ),
    "LAS 1.3 format 3": (
        lambda p: p.write_bytes(k2.las_bytes(k2.points(50), version=(1, 3))),
        ("LAS 1.3", "point format 3"),
    ),
    "extra bytes": (
        lambda p: p.write_bytes(k2.las_bytes(np.zeros(50, TWO_MORE))),
        ("LAS 1.2", "point format 3", "36 B"),
    ),
    "unknown compression": (
        lambda p: p.write_bytes(k2.las_bytes(k2.points(50), point_format=0x43)),
        ("compression bits 1",),
    ),
}


@pytest.mark.parametrize("which", list(OTHER_FORMS))
def test_t157_another_version_or_point_format_is_refused(tmp_path, which):
    write, fragments = OTHER_FORMS[which]
    write(tmp_path / "map.las")
    refused(tmp_path / "map.las", tmp_path / "out", *fragments, "only LAS 1.2 with point format 3")


def test_t157_proprietary_files_folders_and_missing_files_are_refused(tmp_path):
    export = tmp_path / "export"
    k2.write_las(export / "map.LAS")
    (export / "scan.xbin").write_bytes(b"\x01\x02 made up")
    (export / "empty.las").write_bytes(b"")
    out = tmp_path / "out"
    refused(export / "scan.xbin", out, "not a LAS or LAZ file", "'.xbin'", "STOP S3")
    refused(export / "empty.las", out, "not a LAS or LAZ file")
    refused(export, out, "is a folder; name the file to import", "map.LAS")
    refused(export / "nowhere.las", out, "no file at")


@pytest.mark.parametrize("which", ["file", "folder", "--out-root"])
def test_a_path_that_is_no_utf_8_is_refused_before_any_work(tmp_path, monkeypatch, which):
    """A ZIP with cp949 names leaves such a path; neither the record nor the console can hold it."""
    cp949 = os.fsdecode("스캔".encode("cp949"))
    las = k2.write_las(tmp_path / (cp949 if which == "folder" else "k2") / "map.las", 50)
    if which == "file":
        las = las.rename(las.with_name(f"{cp949}.las"))
    out = tmp_path / (cp949 + "_out" if which == "--out-root" else "out")

    def work(*a):
        raise AssertionError("the file is read")

    monkeypatch.setattr(k2_cloud, "sha256_file", work)
    what = "--out-root" if which == "--out-root" else "the K2 file"
    refused(las, out, f"{what} '", r"\udcbd", "not valid UTF-8", "rename the file or folder")


def test_ad26_a_file_inside_a_phase_8_or_9_tree_is_refused(tmp_path):
    las = k2.write_las(tmp_path / "tree" / "deep" / "map.las")
    (tmp_path / "tree" / "visual.json").write_text("{}", encoding="utf-8")
    refused(las, tmp_path / "out", "inside a Phase 8/9 output tree")


# ---------------------------------------------------------------- the dependency


def test_t158_a_laz_needs_lazrs_too(tmp_path, monkeypatch):
    laz = _laz(tmp_path)[0]
    monkeypatch.setitem(sys.modules, "lazrs", None)
    refused(laz, tmp_path / "out", "'lazrs' is required", "pip install 'minegs[k2]'", code=4)
    imported(tmp_path / "map.las", tmp_path / "ok", "--unit", "m")


def test_t158_without_laspy_only_this_command_stops(tmp_path):
    """P10-T158: exit 4 names ``minegs[k2]``; nothing else needs laspy (``ingest k2 register``:
    ``test_t158_the_registration_needs_no_laspy``). A new process each time, so that an import at
    the head of any module of minegs would show."""
    las = k2.write_las(tmp_path / "map.las", 50)
    site = ps.write_site(tmp_path / "site")
    out = tmp_path / "out"
    done = k2.run_without_laspy("ingest", "k2", "cloud", las, "--unit", "m", "--out-root", out)
    assert done.returncode == 4, done.stderr
    err = plain(done.stderr)
    assert "'laspy' is required" in err and "pip install 'minegs[k2]'" in err
    assert not out.exists()
    for argv in (["--help"], ["ingest", "k2", "cloud", "--help"], ["site", "validate", site]):
        done = k2.run_without_laspy(*argv)
        assert done.returncode == 0, done.stderr


def test_t158_the_command_line_loads_no_reader_at_startup():
    done = k2.python(
        "import sys\n"
        "import minegs.cli.main\n"
        "bad = [m for m in sys.modules if m.startswith(('minegs.site', 'laspy', 'lazrs', 'cv2'))]\n"
        "sys.exit(repr(bad) if bad else 0)\n"
    )
    assert done.returncode == 0, done.stderr


# ---------------------------------------------------------------- what is not carried


def test_t160_no_header_text_coordinate_or_sibling_file_is_carried(tmp_path):
    """P10-T160: the texts of the header, the files next to it, the offset and the bounds appear
    neither on the console nor in the record; nor does a refusal quote them."""
    export = tmp_path / "export"
    offset = (31415.9265, -27182.8182, 1618.0339)
    las = k2.write_las(
        export / "map.las", system=b"MARK-SYSTEM", software=b"MARK-SOFTWARE", offset=offset
    )
    for name in ("project_data/log/project.json", "project_data/poses.csv", "gnss.csv"):
        path = export / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"MARK-SIBLING {name}", encoding="utf-8")
    _, directory, out = imported(las, tmp_path / "out", "--unit", "m")
    text = out + (directory / "k2_import.json").read_text(encoding="utf-8")
    xyz, _ = k2.read_las(las)
    numbers = [*offset, *xyz.min(axis=0), *xyz.max(axis=0)]
    for word in ["MARK-", *(f"{abs(v):.1f}"[:-1] for v in numbers)]:
        assert word not in text, word
    data = las.read_bytes()
    las.write_bytes(_patched(data, 155, struct.pack("<d", 1.5e308) * 3))
    las.write_bytes(_patched(las.read_bytes(), 131, struct.pack("<d", 1e299) * 3))
    err = refused(las, tmp_path / "out2", "scale and offset of x")
    assert "MARK-" not in err and "e+308" not in err


# ---------------------------------------------------------------- write once


def _state(directory: Path) -> dict[str, tuple[bytes, int]]:
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in sorted(directory.iterdir())}


def test_t117_an_existing_output_is_refused_before_the_file_is_parsed(tmp_path, monkeypatch):
    las = k2.write_las(tmp_path / "map.las", 50)
    out = tmp_path / "out"
    _, directory, _ = imported(las, out, "--unit", "m")
    complete = _state(directory)

    def parsed(*a):
        raise AssertionError("the file is parsed")

    monkeypatch.setattr(k2_las, "read_head", parsed)
    r = cloud(las, out, "--unit", "m")
    assert r.code == 2 and f"already computed at {directory}" in r.err
    assert _state(directory) == complete
    for name in complete:
        (directory / name).unlink()
    mtime = directory.stat().st_mtime_ns
    r = cloud(las, out, "--unit", "m")
    assert r.code == 2 and "미완료" in r.err
    assert list(directory.iterdir()) == [] and directory.stat().st_mtime_ns == mtime


def test_the_declaration_is_part_of_the_output_id(tmp_path):
    """§12.2: a file with metres in its header gives two sets, with and without ``--unit m``."""
    las = _with_records(tmp_path, METRES["3076"])
    out = tmp_path / "out"
    assert [cloud(las, out, *o).code for o in ((), ("--unit", "m"), ("--unit", "m"))] == [0, 0, 2]
    a, b = (d / "k2_SOURCE.ply" for d in sorted(out.iterdir()))
    assert a.read_bytes() == b.read_bytes()


def _with_hook(monkeypatch, **hooks):
    monkeypatch.setattr(
        k2_cloud, "publish_set", lambda *a, **kw: real_publish_set(*a, **kw, **hooks)
    )


def test_t118_an_exception_while_publishing_leaves_nothing(tmp_path, monkeypatch):
    def boom(name):
        raise RuntimeError(f"injected after {name}")

    _with_hook(monkeypatch, _after_member=boom)
    with pytest.raises(RuntimeError, match=r"injected after k2_SOURCE\.ply"):
        cloud(k2.write_las(tmp_path / "map.las", 50), tmp_path / "out", "--unit", "m")
    assert not (tmp_path / "out").exists()


def test_t119_a_file_changed_after_it_was_read_is_refused(tmp_path, monkeypatch):
    las = k2.write_las(tmp_path / "map.las", 50)

    def edit():
        with open(las, "ab") as f:
            f.write(b"\n")

    _with_hook(monkeypatch, _before_rehash=edit)
    refused(las, tmp_path / "out", "changed after it was read")


@pytest.mark.parametrize("where", ["sha256_file", "read_chunks"])
def test_a_file_that_cannot_be_read_is_exit_2(tmp_path, monkeypatch, where):
    """An I/O error at the first read and between two blocks."""

    def fails(*a):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(k2_cloud if where == "sha256_file" else k2_las, where, fails)
    las = k2.write_las(tmp_path / "map.las", 50)
    refused(las, tmp_path / "out", "cannot be read", "nothing was written")


# ---------------------------------------------------------------- records, texts, options


def test_t122_t123_the_record(tmp_path):
    """No NaN token, no null without its reason, no maturity field; every float is strict."""
    las = k2.write_las(tmp_path / "best run" / "map.las", 50)  # a user's word, kept verbatim
    record, directory, _ = imported(las, tmp_path / "out", "--unit", "m")
    text = (directory / "k2_import.json").read_text(encoding="utf-8")
    assert "NaN" not in text and "Infinity" not in text and "best run" in text
    assert _nulls_without_reason(record, K2ImportRecord.VERBATIM_KEYS) == []
    assert record["null_reasons"] == {
        "sh_degree": "not_3dgs",
        "has_panoramas": "export_folder_not_read",
        "has_trajectory": "export_folder_not_read",
    }
    assert [k for k in _keys(record) if MATURITY_KEY.search(k)] == []
    assert record["contract"] == {
        "document": "docs/PHASE10_CONTRACT.md",
        "thresholds_id": "phase10-m0",
    }
    assert ranking_violations(minegs_strings(record, K2ImportRecord.VERBATIM_KEYS)) == []
    assert "scan_angle" in record["point_attributes"]  # laspy's own name for it is refused
    bare: list[str] = []
    for cls in K2_RECORD_MODELS:
        _bare_floats(cls, [], cls.__name__, set(), bare)
    assert bare == []


def test_the_record_refuses_what_the_command_never_writes(tmp_path):
    xyz, rgb = np.zeros((3, 3)), np.zeros((3, 3), np.uint8)
    pub = k2.publish_import(tmp_path / "out", xyz, rgb)
    assert load_set(pub.directory, K2ImportRecord).record.n_points == 3
    evidence = {"kind": "declared_by_human", "value": "m", "note": "m"}
    file = {"path": "map.las", "sha256": ps.sha("map.las"), "format": "las"}
    for i, (over, message) in enumerate(
        [
            ({"unit_evidence": evidence}, "note of kind declared_by_human"),
            ({"unit_evidence": {**evidence, "value": "ft"}}, "Input should be 'm'"),
            ({"frame": "TLS_GLOBAL"}, "Input should be 'SOURCE'"),
            ({"n_points": 0}, "greater than 0"),
            ({"files": [file, file]}, "exactly one file"),
            ({"files": [{**file, "sha256": ps.sha("other")}]}, "not the sha256 of the input"),
        ]
    ):
        with pytest.raises(ValidationError, match=message):
            k2.publish_import(tmp_path / f"bad{i}", xyz, rgb, **over)
    record = json.loads((pub.directory / "k2_import.json").read_text(encoding="utf-8"))
    for names in ([], ["k2.ply"], ["k2_SOURCE.ply", "more.ply"]):
        members = [{"name": n, "sha256": ps.sha(n)} for n in names]
        with pytest.raises(ValidationError, match=r"members\[\] of a K2 import is k2_SOURCE.ply"):
            K2ImportRecord.model_validate({**record, "members": members})


def test_t120_t124_texts_help_and_options(tmp_path):
    las = k2.write_las(tmp_path / "map.las", 50)
    _, _, out = imported(las, tmp_path / "out", "--unit", "m")
    assert len(out.splitlines()) == 4 and ranking_violations(out.splitlines()) == []
    assert ranking_violations(k2_cloud.TEMPLATES.values()) == []
    assert ranking_violations(_message_literals(CLI)) == []
    helps = [run("ingest", "k2", "--help"), run("ingest", "k2", "cloud", "--help")]
    assert [r.code for r in helps] == [0, 0]
    assert ranking_violations([plain(r.out) for r in helps]) == []
    assert "cloud" in plain(helps[0].out) and "register" in plain(helps[0].out)
    for name in ("OUT_ROOT/k2_<id>/k2_SOURCE.ply", "k2_import.json", "--unit", "minegs[k2]"):
        assert name in plain(helps[1].out), name


def test_the_commands_have_these_options_and_run_guarded():
    """§7.1: no ``--overwrite``, ``--no-hash``, ``--diagnostic``, threshold or block size, and no
    ``--tags`` (P10-39: only a CSV of picked corners registers a K2 cloud)."""
    group = typer.main.get_command(app).commands["ingest"].commands["k2"]
    options = {
        name: sorted(o for p in cmd.params for o in p.opts) for name, cmd in group.commands.items()
    }
    assert options == {
        "cloud": ["--out-root", "--unit", "file"],
        "register": ["--out-root", "--picked", "--site", "k2_dir"],
    }
    for fn in _commands(CLI):
        calls = [n.func for n in ast.walk(fn) if isinstance(n, ast.Call)]
        assert "run_guarded" in [f.id for f in calls if isinstance(f, ast.Name)], fn.name
