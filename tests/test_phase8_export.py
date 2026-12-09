"""Phase 8 C3a: bound export, the three formats, export.json and verify-export.

docs/PHASE8_CONTRACT.md §8 T32–T44 (and the export halves of T1, T9). The decoders in this file
are written from the format definitions (§5.4.3, §5.4.4), not imported from the writers (L1),
and the golden bytes are derived by hand in each docstring (L2): header, TOC uncompressed sizes
and the uncompressed stream bytes are compared, never compressed bytes.
"""

from __future__ import annotations

import gzip
import json
import re
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
import pytest
import zstandard
from minegs.cli.main import app
from minegs.core.errors import ContractError, MissingDependencyError
from minegs.core.pointcloud import PointCloud, read_ply
from minegs.core.provenance import sha256_file
from minegs.viz import export as export_mod
from minegs.viz.export import export_run, verify_export
from minegs.viz.formats import spz
from typer.testing import CliRunner

from phase8_scene import FINAL, gaussian_cloud, init_centre, write_gaussian_run

runner = CliRunner()
SH_C0 = 0.28209479177387814
SQRT1_2 = np.float32(0.707106781186547524401)


def cli(*args):
    return runner.invoke(app, ["viz", *map(str, args)])


def refused(res, code=2, match=None):
    assert res.exit_code == code, res.output
    assert res.exit_code != 1
    if match:
        assert match in " ".join(res.output.split()), res.output


@pytest.fixture
def ds(synthetic):
    return synthetic.dataset_dir


@pytest.fixture
def run(ds, tmp_path):
    d = tmp_path / "runs" / "run_x"
    write_gaussian_run(ds, d, run_id="run_x", n=300)
    return d


def one_gaussian(
    xyz=(0.0, 0.0, 0.0), *, opacity=0.0, scale=(-3.0, -3.0, -3.0), wxyz=(1.0, 0, 0, 0),
    dc=(0.0, 0.0, 0.0), f_rest=None,
) -> PointCloud:  # fmt: skip
    extra = {f"f_dc_{i}": np.array([dc[i]], "f4") for i in range(3)}
    for i, v in enumerate(f_rest or []):
        extra[f"f_rest_{i}"] = np.array([v], "f4")
    extra["opacity"] = np.array([opacity], "f4")
    for i in range(3):
        extra[f"scale_{i}"] = np.array([scale[i]], "f4")
    for i in range(4):
        extra[f"rot_{i}"] = np.array([wxyz[i]], "f4")
    return PointCloud(np.array([xyz], np.float64), extra=extra, frame="LOCAL_METRIC")


def cloud_of(pcs: list[PointCloud]) -> PointCloud:
    xyz = np.concatenate([p.xyz for p in pcs])
    extra = {k: np.concatenate([p.extra[k] for p in pcs]) for k in pcs[0].extra}
    return PointCloud(xyz, extra=extra, frame="LOCAL_METRIC")


def export_one(ds, tmp_path, pc, fmts, name="g", **kw):
    d = tmp_path / "runs" / name
    write_gaussian_run(ds, d, run_id=name, cloud=pc)
    out, rec = export_run(d, ds, fmts, out_root=tmp_path / "export", **kw)
    return out, rec


# ---------------------------------------------------------------- independent decoders (L1)


def decode_v4(path: Path):
    """NGSP v4 from the definition: 32-byte header, TOC of (u64, u64), one zstd frame each."""
    data = path.read_bytes()
    magic, ver, n, deg, bits, flags, ns, tbo = struct.unpack_from("<IIIBBBBI", data)
    reserved = data[20:32]
    toc = [struct.unpack_from("<QQ", data, tbo + 16 * i) for i in range(ns)]
    off, streams = tbo + 16 * ns, []
    d = zstandard.ZstdDecompressor()
    for csize, usize in toc:
        streams.append(d.decompress(data[off : off + csize], max_output_size=usize))
        off += csize
    assert off == len(data)
    return dict(magic=magic, version=ver, n=n, deg=deg, bits=bits, flags=flags, ns=ns, tbo=tbo,
                reserved=reserved, toc=toc, streams=streams, head=data[:32])  # fmt: skip


def decode_v3(path: Path):
    raw = gzip.decompress(path.read_bytes())
    magic, ver, n, deg, bits, flags, _res = struct.unpack_from("<IIIBBBB", raw)
    dim = {0: 0, 1: 3, 2: 8, 3: 15}[deg]
    sizes = [n * 9, n, n * 3, n * 3, n * 4] + ([n * dim * 3] if dim else [])
    off = np.cumsum([16, *sizes])
    assert len(raw) == off[-1]
    streams = [raw[off[i] : off[i + 1]] for i in range(len(sizes))]
    return dict(magic=magic, version=ver, n=n, deg=deg, bits=bits, flags=flags, head=raw[:16], streams=streams)  # fmt: skip


SPLAT = np.dtype([("pos", "<f4", 3), ("scale", "<f4", 3), ("rgba", "u1", 4), ("rot", "u1", 4)])


# ---------------------------------------------------------------- T1, T9 (export halves), T32


def test_t1_export_refuses_a_directory_without_run_json(ds, tmp_path):
    (tmp_path / "x").mkdir()
    refused(cli("export", tmp_path / "x", "--dataset", ds, "--format", "ply"), 2, "no run.json")


def test_t9_non_finite_or_zero_quaternion_models_write_nothing(ds, tmp_path):
    for name in ("nan", "zeroq"):
        pc = gaussian_cloud(40, center=init_centre(ds))
        if name == "nan":
            pc.extra["scale_2"][5] = np.nan
        else:
            for i in range(4):
                pc.extra[f"rot_{i}"][9] = 0.0
        write_gaussian_run(ds, tmp_path / name, cloud=pc)
        for fmt in ("ply", "splat", "spz"):
            res = cli("export", tmp_path / name, "--dataset", ds, "--format", fmt,
                      "--out-root", tmp_path / "export")  # fmt: skip
            refused(res, 2)
    assert not (tmp_path / "export").exists() or not any((tmp_path / "export").iterdir())


def test_t32_format_is_required_and_known(ds, run, tmp_path):
    refused(cli("export", run, "--dataset", ds), 2)
    refused(
        cli("export", run, "--dataset", ds, "--format", "glb", "--out-root", tmp_path / "e"),
        2,
        "glb",
    )
    refused(
        cli(
            "export",
            run,
            "--dataset",
            ds,
            "--format",
            "ply",
            "--format",
            "ply",
            "--out-root",
            tmp_path / "e",
        ),
        2,
        "twice",
    )
    with pytest.raises(ContractError, match="no default"):
        export_run(run, ds, [])


# ---------------------------------------------------------------- T33 write-once, atomic


def test_t33_an_export_is_written_once_and_atomically(ds, run, tmp_path, monkeypatch):
    root = tmp_path / "export"
    a, ra = export_run(run, ds, ["ply"], out_root=root)
    b, rb = export_run(run, ds, ["ply"], out_root=root)
    assert ra.export_id != rb.export_id and a.parent == b.parent == root
    assert sorted(p.name for p in a.iterdir()) == ["export.json", "run_x.ply"]

    # the target already exists: refused, nothing touched
    monkeypatch.setattr(export_mod, "make_id", lambda prefix: ra.export_id)
    before = {p.name: p.read_bytes() for p in a.iterdir()}
    with pytest.raises(ContractError, match="already exists"):
        export_run(run, ds, ["splat"], out_root=root)
    assert {p.name: p.read_bytes() for p in a.iterdir()} == before
    monkeypatch.undo()

    # a crash after the payload and before export.json leaves only a .partial
    def boom(*a, **k):
        raise RuntimeError("simulated crash")

    monkeypatch.setattr(export_mod.ExportRecord, "save", boom)
    with pytest.raises(RuntimeError):
        export_run(run, ds, ["ply"], out_root=tmp_path / "crash")
    left = list((tmp_path / "crash").iterdir())
    assert len(left) == 1 and left[0].name.endswith(".partial")
    assert (left[0] / "run_x.ply").is_file() and not (left[0] / "export.json").exists()
    monkeypatch.undo()
    refused(cli("verify-export", left[0]), 2, "unfinished export")
    renamed = tmp_path / "crash" / left[0].name.removesuffix(".partial")
    left[0].rename(renamed)
    refused(cli("verify-export", renamed), 2, "no export.json")


# ---------------------------------------------------------------- T34 .ply


def test_t34_ply_is_a_canonical_header_and_the_source_payload(ds, run, tmp_path):
    out, rec = export_run(run, ds, ["ply"], out_root=tmp_path / "e")
    f = out / "run_x.ply"
    data = f.read_bytes()
    head, payload = data.split(b"end_header\n", 1)
    src = (run / FINAL).read_bytes()
    assert payload == src.split(b"end_header\n", 1)[1]
    assert b"comment" not in head
    assert head.decode().splitlines()[:3] == [
        "ply",
        "format binary_little_endian 1.0",
        "element vertex 300",
    ]
    assert read_ply(f).frame == "UNKNOWN"
    assert rec.files[0].encoding["payload_sha256"] == rec.run.source_payload_sha256
    assert cli("verify-export", out).exit_code == 0

    flipped = tmp_path / "flipped"
    shutil.copytree(out, flipped / out.name)
    g = flipped / out.name / "run_x.ply"
    b = bytearray(g.read_bytes())
    b[-3] ^= 0x01
    g.write_bytes(bytes(b))
    refused(cli("verify-export", flipped / out.name), 2, "sha256 differs")

    edited = tmp_path / "edited"
    shutil.copytree(out, edited / out.name)
    j = json.loads((edited / out.name / "export.json").read_text())
    j["files"][0]["sha256"] = "0" * 64
    (edited / out.name / "export.json").write_text(json.dumps(j))
    refused(cli("verify-export", edited / out.name), 2, "sha256 differs")


# ---------------------------------------------------------------- T35 .splat


def test_t35_splat_from_the_layout_definition(ds, tmp_path):
    """Expected per Gaussian (§5.4.3), computed here without the writer:
    pos = stored f32; scale = exp(s) in f32; rgb = uint8(clip((0.5 + C0*dc)*255)) truncated;
    a = uint8(clip(sigmoid(o)*255)); rot = uint8(clip(q/|q|*128 + 128)) in w,x,y,z.
    Order: key = sigmoid(o)*prod(exp(s)) descending; ties keep file order (stable)."""
    pcs = [
        one_gaussian((0.0, 0.0, 0.0), opacity=0.0, dc=(4.0, -4.0, 0.0)),  # key k
        one_gaussian((1.0, 0.0, 0.0), opacity=2.0),  # larger key
        one_gaussian((2.0, 0.0, 0.0), opacity=0.0),  # tie with the first
        one_gaussian((3.0, 0.0, 0.0), opacity=0.0, wxyz=(0.0, 0.0, 0.0, -2.0)),  # tie, unnormalised
    ]
    pc = cloud_of(pcs)
    out, rec = export_one(ds, tmp_path, pc, ["splat"])
    raw = (out / "g.splat").read_bytes()
    assert len(raw) == 32 * 4
    s = np.frombuffer(raw, SPLAT)
    assert [float(x) for x in s["pos"][:, 0]] == [1.0, 0.0, 2.0, 3.0]
    assert np.array_equal(s["scale"][0], np.exp(np.float32(-3.0)) * np.ones(3, np.float32))
    first = s[1]  # the dc=(4,-4,0) Gaussian
    assert list(first["rgba"][:3]) == [255, 0, int((0.5 + SH_C0 * 0.0) * 255)]  # 127
    assert first["rgba"][3] == 127  # sigmoid(0)*255 = 127.5 -> truncated
    assert list(s[0]["rgba"][3:]) == [int(255 / (1 + np.exp(np.float32(-2.0))))]
    assert list(first["rot"]) == [255, 128, 128, 128]  # (1,0,0,0)*128+128 clipped
    assert list(s[3]["rot"]) == [128, 128, 128, 0]  # (0,0,0,-1)*128+128
    assert rec.files[0].encoding["sort_kind"] == "stable"
    names = [loss["name"] for loss in rec.files[0].losses]
    assert "f_rest dropped" in names and "colour clipped to 0..255" in names
    clipped = next(x for x in rec.files[0].losses if x["name"] == "colour clipped to 0..255")
    assert clipped["count"] == 2


# ---------------------------------------------------------------- T36 .spz golden bytes


def _v4_streams(ds, tmp_path, pcs, name="g"):
    out, rec = export_one(ds, tmp_path, cloud_of(pcs), ["spz"], name=name)
    return decode_v4(out / f"{name}.spz"), rec


def test_t36_header_and_toc_for_one_degree0_gaussian(ds, tmp_path):
    """One Gaussian, SH degree 0. Header (LE): 4E 47 53 50 | 04 00 00 00 | 01 00 00 00 | 00 |
    0C | 00 | 05 | 20 00 00 00 | twelve 00. TOC uncompressed sizes: 9, 1, 3, 3, 4."""
    d, rec = _v4_streams(ds, tmp_path, [one_gaussian()])
    assert d["head"] == bytes.fromhex("4E475350 04000000 01000000 00 0C 00 05 20000000") + bytes(12)
    assert [u for _, u in d["toc"]] == [9, 1, 3, 3, 4]
    assert rec.files[0].sh_degree_written == 0 and rec.files[0].encoding["zstd_level"] == 3


def test_t36_position_bytes(ds, tmp_path):
    """round(x*4096) half away from zero, 24-bit two's complement LE:
    1/8192 -> 0.5 -> 1 -> 01 00 00; -1/8192 -> -1 -> FF FF FF; 5/8192 -> 2.5 -> 3 -> 03 00 00
    (half-to-even would give 2); -1.0 -> -4096 = 0xFFF000 -> 00 F0 FF; -2048 -> -2^23 -> 00 00 80;
    (2^23-1)/4096 -> FF FF 7F."""
    xs = [(1 / 8192, -1 / 8192, 5 / 8192), (-1.0, -2048.0, (2**23 - 1) / 4096)]
    d, _ = _v4_streams(ds, tmp_path, [one_gaussian(x) for x in xs])
    assert d["streams"][0] == bytes.fromhex("010000 FFFFFF 030000 00F0FF 000080 FFFF7F")


def test_t36_scale_alpha_colour_bytes(ds, tmp_path):
    """scale toUint8((s+10)*16): -9.96875 -> 0.5 -> 1; -11 -> -16 -> 0; 7 -> 272 -> 255.
    alpha toUint8(sigmoid(a)*255): 0 -> 127.5 -> 128; 40 -> 255; -40 -> 0.
    colour toUint8(c*38.25 + 127.5): 0 -> 128; 4 -> 280.5 -> 255; -4 -> -25.5 -> 0."""
    pcs = [
        one_gaussian(opacity=0.0, scale=(-9.96875, -11.0, 7.0), dc=(0.0, 4.0, -4.0)),
        one_gaussian(opacity=40.0),
        one_gaussian(opacity=-40.0),
    ]
    d, rec = _v4_streams(ds, tmp_path, pcs)
    assert d["streams"][3][:3] == bytes([1, 0, 255])
    assert d["streams"][1] == bytes([128, 255, 0])
    assert d["streams"][2][:3] == bytes([128, 255, 0])
    losses = {x["name"]: x["count"] for x in rec.files[0].losses}
    assert losses["log-scale byte clamped"] == 2 and losses["colour byte clamped"] == 2


def test_t36_rotation_bytes(ds, tmp_path):
    """Smallest three on unit quaternions (xyzw = rot_1, rot_2, rot_3, rot_0):
    wxyz (1,0,0,0) -> xyzw (0,0,0,1): iLargest 3, comp 3<<30 -> 00 00 00 C0.
    xyzw (1,0,0,0): comp 0 -> 00 00 00 00.  (0,1,0,0): 1<<30 -> 00 00 00 40.
    (0,0,1,0): 2<<30 -> 00 00 00 80.
    (0,0,0,-1): negate; each zero component gets negbit = (0<0) xor 1 = 1 and mag 0:
      comp = 3<<30 | 1<<29 | 1<<19 | 1<<9 = 0xE0080200 -> 00 02 08 E0.
    (0.5,0.5,0.5,0.5): tie -> index 0; mag = (uint32)(511*(0.5/sqrt1_2)+0.5) = 361 for each:
      comp = 361<<20 | 361<<10 | 361."""
    wxyz = [
        (1, 0, 0, 0),
        (0, 1, 0, 0),
        (0, 0, 1, 0),
        (0, 0, 0, 1),
        (-1, 0, 0, 0),
        (0.5, 0.5, 0.5, 0.5),
    ]
    d, _ = _v4_streams(ds, tmp_path, [one_gaussian(wxyz=q) for q in wxyz])
    mag = int(np.float32(511) * (np.float32(0.5) / SQRT1_2) + np.float32(0.5))
    assert mag == 361
    tie = (361 << 20) | (361 << 10) | 361
    want = bytes.fromhex("000000C0 00000000 00000040 00000080 000208E0") + struct.pack("<I", tie)
    assert d["streams"][4] == want


def test_t36_sh_streams_degree3_order_and_clamp(ds, tmp_path):
    """f_rest is channel-major (f_rest[c*15 + k]); SPZ is coefficient-major, channel-inner
    (sh[k*3 + c]). q = round(x*128)+128, then (q + b/2)/b*b with b = 8 for k < 3, 16 after,
    clamped. x = 0 -> 128 -> 128. x = 2 -> 384 -> 255 (clamp). x = -2 -> -128 -> 0.
    x = 0.1 -> 13 + 128 = 141: b=8 -> (145)/8 = 18 -> 144; b=16 -> (149)/16 = 9 -> 144.
    Here f_rest[c*15 + k] = 0.1 if (k, c) == (1, 2) or (5, 0); 2 at (0, 0); -2 at (14, 1).
    x = 0.05 separates the buckets: round(6.4) = 6 -> 134; b=8 -> (138)/8 = 17 -> 136, b=16 ->
    (142)/16 = 8 -> 128. It sits at (2, 1) (degree 1, b=8 -> 136) and (7, 2) (b=16 -> 128)."""
    f_rest = [0.0] * 45
    f_rest[2 * 15 + 1] = 0.1
    f_rest[0 * 15 + 5] = 0.1
    f_rest[0 * 15 + 0] = 2.0
    f_rest[1 * 15 + 14] = -2.0
    f_rest[1 * 15 + 2] = 0.05
    f_rest[2 * 15 + 7] = 0.05
    d, rec = _v4_streams(ds, tmp_path, [one_gaussian(f_rest=f_rest)])
    assert d["ns"] == 6 and d["deg"] == 3 and [u for _, u in d["toc"]][5] == 45
    sh = np.frombuffer(d["streams"][5], np.uint8)
    want = np.full(45, 128, np.uint8)
    want[1 * 3 + 2] = 144
    want[5 * 3 + 0] = 144
    want[0 * 3 + 0] = 255
    want[14 * 3 + 1] = 0
    want[2 * 3 + 1] = 136  # degree-1 bucket (8)
    want[7 * 3 + 2] = 128  # higher-band bucket (16)
    assert np.array_equal(sh, want)
    assert {x["name"]: x["count"] for x in rec.files[0].losses}["SH byte clamped"] == 2


def test_l1_decoded_attributes_are_within_the_format_quantum(ds, run, tmp_path):
    out, _rec = export_run(run, ds, ["spz"], out_root=tmp_path / "e")
    d = decode_v4(out / "run_x.spz")
    from minegs.viz.gaussians import load_gaussians

    gs = load_gaussians(run / FINAL)
    t = np.frombuffer(d["streams"][0], np.uint8).reshape(-1, 3).astype(np.int64)
    v = t[:, 0] | (t[:, 1] << 8) | (t[:, 2] << 16)
    v = np.where(v >= 1 << 23, v - (1 << 24), v)
    pos = (v / 4096.0).reshape(-1, 3)
    assert np.abs(pos - gs.xyz).max() <= 0.5 / 4096
    a = np.frombuffer(d["streams"][1], np.uint8) / 255.0
    assert np.abs(a - 1 / (1 + np.exp(-gs.opacity.astype(np.float64)))).max() <= 0.5 / 255 + 1e-6
    col = np.frombuffer(d["streams"][2], np.uint8).reshape(-1, 3)
    raw = gs.f_dc * 38.25 + 127.5
    ok = (raw < 0) | (raw > 255) | (np.abs(col - raw) <= 0.5 + 1e-4)
    assert ok.all()
    # same input -> same uncompressed streams
    out2, _ = export_run(run, ds, ["spz"], out_root=tmp_path / "e")
    assert decode_v4(out2 / "run_x.spz")["streams"] == d["streams"]


# ---------------------------------------------------------------- T37–T39 spz range and reader


def test_t37_spz_refuses_what_the_reference_would_wrap(ds, tmp_path):
    pcs = [one_gaussian((2048.0, 0.0, 0.0)), one_gaussian()]
    write_gaussian_run(ds, tmp_path / "far", run_id="far", cloud=cloud_of(pcs))
    res = cli(
        "export", tmp_path / "far", "--dataset", ds, "--format", "spz", "--out-root", tmp_path / "e"
    )
    refused(res, 2, "1 Gaussian(s) lie beyond")
    assert not (tmp_path / "e").exists()
    out, _ = export_one(
        ds,
        tmp_path,
        cloud_of([one_gaussian((-2048.0, (2**23 - 1) / 4096, 0.0))]),
        ["spz", "ply", "splat"],
    )
    assert (out / "g.spz").is_file()
    # .ply and .splat carry the far Gaussian
    out, _ = export_run(tmp_path / "far", ds, ["ply", "splat"], out_root=tmp_path / "e2")
    assert verify_export(out)


def _valid_v4(ds, tmp_path) -> bytes:
    out, _ = export_one(
        ds, tmp_path, cloud_of([one_gaussian(), one_gaussian((1.0, 0, 0))]), ["spz"], name="v"
    )
    return (out / "v.spz").read_bytes()


def test_t38_the_reader_refuses_every_malformed_v4_file(ds, tmp_path):
    good = _valid_v4(ds, tmp_path)
    p = tmp_path / "x.spz"

    def bad(data: bytes, match: str):
        p.write_bytes(data)
        with pytest.raises(ContractError, match=match):
            spz.read(p)

    def patch(off: int, fmt: str, value) -> bytes:
        b = bytearray(good)
        struct.pack_into(fmt, b, off, value)
        return bytes(b)

    bad(b"XXXX" + good[4:], "not an SPZ file")
    bad(patch(4, "<I", 3), "version 3")
    bad(
        gzip.compress(struct.pack("<IIIBBBB", spz.MAGIC, 2, 1, 0, 12, 0, 0) + bytes(20), mtime=0),
        "version 2",
    )
    bad(patch(8, "<I", 0), "numPoints 0")
    bad(patch(8, "<I", len(good) * 1024 // 9 + 1), "exceeds")
    bad(patch(16, "<I", 16), "TOC at 16")
    bad(patch(16, "<I", len(good)), "not inside")
    bad(patch(15, "<B", 6), "6 streams")
    bad(good[:-1], "past the end|not a zstd|decompresses")
    bad(good + b"\x00", "trailing")
    bad(patch(32 + 8, "<Q", 10), "declares 10 bytes")
    bad(patch(20, "<B", 1), "reserved")
    bad(patch(14, "<B", spz.FLAG_HAS_EXTENSIONS), "extension")
    p.write_bytes(good)
    assert spz.read(p)[1].num_points == 2


def test_t39_a_cloud_the_reference_reader_would_refuse_is_not_exported(ds, tmp_path):
    n = 100_000
    pc = PointCloud(np.zeros((n, 3)), extra={k: np.full(n, v, "f4") for k, v in
                    {"f_dc_0": 0.0, "f_dc_1": 0.0, "f_dc_2": 0.0, "opacity": 0.0, "scale_0": -3.0,
                     "scale_1": -3.0, "scale_2": -3.0, "rot_0": 1.0, "rot_1": 0.0, "rot_2": 0.0,
                     "rot_3": 0.0}.items()}, frame="LOCAL_METRIC")  # fmt: skip
    write_gaussian_run(ds, tmp_path / "flat", run_id="flat", cloud=pc)
    res = cli(
        "export",
        tmp_path / "flat",
        "--dataset",
        ds,
        "--format",
        "spz",
        "--out-root",
        tmp_path / "e",
    )
    refused(res, 2, "exceeds what")
    assert not any((tmp_path / "e").iterdir())


# ---------------------------------------------------------------- T40–T41 dependency and v3


def test_t40_spz_v4_needs_the_export_extra_and_nothing_imports_pypi_spz(
    ds, run, tmp_path, monkeypatch
):
    monkeypatch.setitem(sys.modules, "zstandard", None)
    res = cli("export", run, "--dataset", ds, "--format", "spz", "--out-root", tmp_path / "e")
    refused(res, 4, "minegs[export]")
    with pytest.raises(MissingDependencyError):
        spz.require_zstandard()
    for fmt in ("ply", "splat"):
        assert (
            cli(
                "export", run, "--dataset", ds, "--format", fmt, "--out-root", tmp_path / "e"
            ).exit_code
            == 0
        )
    root = Path(__file__).resolve().parents[1] / "minegs"
    for py in root.rglob("*.py"):
        text = py.read_text()
        assert not re.search(r"^\s*(import spz\b|from spz\b)", text, re.M), py
        assert "pip install spz" not in text, py


def test_t41_spz_version_3_is_gzip_with_the_same_streams(ds, run, tmp_path, monkeypatch):
    """Legacy header (16 B LE): magic | 03 00 00 00 | N | shDegree | 0C | flags | 00, then the
    streams back to back, gzip-compressed. Streams are the v4 streams byte for byte."""
    v4, _ = export_run(run, ds, ["spz"], out_root=tmp_path / "e4")
    monkeypatch.setitem(sys.modules, "zstandard", None)
    res = cli(
        "export",
        run,
        "--dataset",
        ds,
        "--format",
        "spz",
        "--spz-version",
        "3",
        "--out-root",
        tmp_path / "e3",
    )
    assert res.exit_code == 0, res.output
    monkeypatch.undo()
    v3 = next((tmp_path / "e3").iterdir())
    f = v3 / "run_x.spz"
    assert f.read_bytes()[:2] == b"\x1f\x8b"
    d3, d4 = decode_v3(f), decode_v4(v4 / "run_x.spz")
    assert d3["head"] == struct.pack("<IIIBBBB", 0x5053474E, 3, 300, 3, 12, 0, 0)
    assert d3["streams"] == d4["streams"]
    assert cli("verify-export", v3).exit_code == 0
    rec = json.loads((v3 / "export.json").read_text())
    assert rec["files"][0]["encoding"]["container"] == "gzip"
    assert "zstandard" not in rec["provenance"]["tool_versions"]

    raw = gzip.decompress(f.read_bytes())
    p = tmp_path / "bad.spz"
    for b, match in (
        (b"XXXX" + raw[4:], "not SPZ"),
        (raw[:4] + struct.pack("<I", 2) + raw[8:], "version 2"),
        (raw[:-1], "need"),
        (raw[:14] + bytes([spz.FLAG_HAS_EXTENSIONS]) + raw[15:], "extensions"),
    ):
        p.write_bytes(gzip.compress(b, mtime=0))
        with pytest.raises(ContractError, match=match):
            spz.read(p)


# ---------------------------------------------------------------- T42–T44 record


def test_t42_the_antialiased_flag_follows_its_witnesses(ds, tmp_path):
    write_gaussian_run(ds, tmp_path / "aa", run_id="aa", n=20, trainer_config={"antialiased": True})
    out, rec = export_run(tmp_path / "aa", ds, ["spz"], out_root=tmp_path / "e")
    assert decode_v4(out / "aa.spz")["flags"] & spz.FLAG_ANTIALIASED
    assert rec.run.antialiased_witnesses == [
        {"source": "run.json trainer_config.antialiased", "value": True}
    ]
    assert any("NOT VERIFIED" in n for n in rec.notes)

    write_gaussian_run(ds, tmp_path / "cfg", run_id="cfg", n=20)
    (tmp_path / "cfg" / "trainer").mkdir()
    (tmp_path / "cfg" / "trainer" / "cfg.yml").write_text("antialiased: true\n")
    out, rec = export_run(tmp_path / "cfg", ds, ["spz"], out_root=tmp_path / "e")
    assert decode_v4(out / "cfg.spz")["flags"] & spz.FLAG_ANTIALIASED
    assert [w["source"] for w in rec.run.antialiased_witnesses] == ["trainer/cfg.yml"]

    write_gaussian_run(ds, tmp_path / "plain", run_id="plain", n=20)
    out, rec = export_run(tmp_path / "plain", ds, ["spz"], out_root=tmp_path / "e")
    assert decode_v4(out / "plain.spz")["flags"] == 0 and rec.run.antialiased_witnesses == []


def test_t43_the_record_names_only_what_was_read_and_claims_nothing(ds, tmp_path):
    write_gaussian_run(ds, tmp_path / "app", run_id="app", n=30, f_rest=0)
    out, rec = export_run(tmp_path / "app", ds, ["ply", "splat", "spz"], out_root=tmp_path / "e")
    j = json.loads((out / "export.json").read_text())
    assert j["provenance"]["parent_ids"] == [rec.dataset["dataset_id"], "app"]
    assert j["claims"] == [] and set(j["compatibility"].values()) == {"NOT_VERIFIED"}
    assert j["purpose"] == "distribution only; minegs evaluation never reads exports"
    assert j["frame"] == "LOCAL_METRIC" and j["transforms_applied"] == []
    assert j["axes"]["conversion"] == "none"
    spz_entry = next(f for f in j["files"] if f["format"] == "spz")
    assert spz_entry["sh_degree_written"] == 0 and decode_v4(out / "app.spz")["ns"] == 5
    assert j["run"]["source_sha256"] == sha256_file(tmp_path / "app" / FINAL)
    assert j["run"]["run_record_sha256"] == sha256_file(tmp_path / "app" / "run.json")
    assets = {a["path"] for a in j["provenance"]["source_assets"]}
    assert assets == {FINAL, "run.json"}
    assert "zstandard" in j["provenance"]["tool_versions"]
    assert cli("verify-export", out).exit_code == 0


def _chunk_set(ds, tmp_path, rec, sha, **over) -> Path:
    from minegs.core.provenance import sha256_tree
    from minegs.train.runner.base import DATASET_HASH_PATTERNS

    m = json.loads((ds / "manifest.json").read_text())
    body = {
        "schema_version": "1.0",
        "chunk_set_id": "cs_test",
        "plan_id": "plan_test",
        "plan_digest": "d" * 64,
        "dataset_id": m["dataset_id"],
        "dataset_hash": sha256_tree(ds, DATASET_HASH_PATTERNS),
        "profile": {"name": "light"},
        "chunks": [{"chunk_id": "c00", "ordinal": 0, "core_range_m": [0.0, 30.0],
                    "support_range_m": [0.0, 40.0], "run_id": rec.run_id, "status": "succeeded",
                    "model": {"path": FINAL, "sha256": sha, "gaussian_count": 50}}],
        "complete": False,
        "requested_core_length_m": 30.0,
        "completed_core_length_m": 30.0,
        "coverage_fraction": 1.0,
        "provenance": {},
    }  # fmt: skip
    body.update(over)
    p = tmp_path / f"cs_{len(list(tmp_path.glob('cs_*')))}.json"
    p.write_text(json.dumps(body))
    return p


def test_t44_a_chunk_run_is_exported_with_its_binding(ds, tmp_path):
    chunk = {"chunk_id": "c00", "plan_id": "plan_test", "plan_digest": "d" * 64,
             "core_range_m": [0.0, 30.0], "support_range_m": [0.0, 40.0]}  # fmt: skip
    rec = write_gaussian_run(ds, tmp_path / "c00", run_id="run_c00", n=50, chunk=chunk)
    sha = sha256_file(tmp_path / "c00" / FINAL)
    for bad_sha, why in ((None, "records no model digest"), ("0" * 64, "is not the file in")):
        cs = _chunk_set(ds, tmp_path, rec, bad_sha)
        refused(cli("export", tmp_path / "c00", "--dataset", ds, "--format", "ply",
                    "--chunk-set", cs, "--out-root", tmp_path / "e"), 2, why)  # fmt: skip
    cs = _chunk_set(ds, tmp_path, rec, sha, dataset_id="another")
    refused(cli("export", tmp_path / "c00", "--dataset", ds, "--format", "ply", "--chunk-set", cs,
                "--out-root", tmp_path / "e"), 2, "another dataset")  # fmt: skip
    other = _chunk_set(ds, tmp_path, rec, sha)
    j = json.loads(other.read_text())
    j["chunks"][0]["run_id"] = "someone_else"
    other.write_text(json.dumps(j))
    refused(cli("export", tmp_path / "c00", "--dataset", ds, "--format", "ply", "--chunk-set", other,
                "--out-root", tmp_path / "e"), 2, "not the set's run")  # fmt: skip

    cs = _chunk_set(ds, tmp_path, rec, sha)
    _out, r = export_run(tmp_path / "c00", ds, ["ply"], out_root=tmp_path / "e", chunk_set=cs)
    assert r.chunk_set == {"chunk_set_id": "cs_test", "plan_id": "plan_test", "plan_digest": "d" * 64,
                           "entry_model_sha256": sha}  # fmt: skip
    assert r.run.chunk["chunk_id"] == "c00"
    assert export_mod.CHUNK_NOTE in r.notes
    assert r.provenance.parent_ids == [r.dataset["dataset_id"], "run_c00", "cs_test", "plan_test"]
    # without --chunk-set the chunk binding and the note are still recorded
    _, r2 = export_run(tmp_path / "c00", ds, ["ply"], out_root=tmp_path / "e")
    assert r2.chunk_set is None and export_mod.CHUNK_NOTE in r2.notes


# ---------------------------------------------------------------- hostile-review regressions (§12.4)


def _base_splat(gs) -> bytes:
    """The base writer's formula (git d0792f0 viz/export.py:17-45), frozen here for comparison."""
    scale = np.exp(gs.log_scale).astype(np.float32)
    alpha = (1 / (1 + np.exp(-gs.opacity.astype(np.float64)))).astype(np.float32)
    rot = gs.rot_wxyz / np.linalg.norm(gs.rot_wxyz, axis=1, keepdims=True)
    rgb = np.clip((0.5 + SH_C0 * gs.f_dc) * 255, 0, 255).astype(np.uint8)
    out = bytearray()
    for i in np.argsort(-(alpha * np.prod(scale, axis=1)), kind="stable"):
        out += struct.pack("<3f", *gs.xyz.astype(np.float32)[i])
        out += struct.pack("<3f", *scale[i])
        out += struct.pack("<4B", *rgb[i], int(np.clip(alpha[i] * 255, 0, 255)))
        out += struct.pack("<4B", *np.clip(rot[i] * 128 + 128, 0, 255).astype(np.uint8))
    return bytes(out)


def test_review_splat_bytes_equal_the_base_writer_without_ties(ds, tmp_path):
    """export-formats-01: alpha is a float64 sigmoid cast to float32, as base computed it.
    opacity 1.5404447: float32 sigmoid*255 = 210.0 (byte 210), float64 = 209.99998 (byte 209)."""
    from minegs.viz.formats import splat
    from minegs.viz.gaussians import load_gaussians

    pc = gaussian_cloud(400, seed=6, center=init_centre(ds))
    pc.extra["opacity"][17] = np.float32(1.5404447)
    write_gaussian_run(ds, tmp_path / "r", cloud=pc)
    gs = load_gaussians(tmp_path / "r" / FINAL)
    key = (1 / (1 + np.exp(-gs.opacity.astype(np.float64)))).astype(np.float32) * np.prod(
        np.exp(gs.log_scale), axis=1
    )
    assert len(np.unique(key)) == len(key)  # no ties: base and stable order coincide
    data, _ = splat.encode(gs)
    assert data == _base_splat(gs)
    rec = np.frombuffer(data, SPLAT)
    i = int(np.argmax(np.all(rec["pos"] == gs.xyz.astype(np.float32)[17], axis=1)))
    assert rec["rgba"][i, 3] == 209


def test_review_splat_order_is_stable_over_many_ties(ds, tmp_path):
    """export-formats-08: 40 Gaussians in four equal-key groups; numpy's default sort is not stable
    above 16 elements, so only kind="stable" keeps file order inside each group."""
    keys = [0.0, 1.0, 2.0, 3.0]
    pcs = [one_gaussian((float(i), 0.0, 0.0), opacity=keys[i % 4]) for i in range(40)]
    out, _ = export_one(ds, tmp_path, cloud_of(pcs), ["splat"])
    s = np.frombuffer((out / "g.splat").read_bytes(), SPLAT)
    xs = [int(x) for x in s["pos"][:, 0]]
    want = [i for k in (3, 2, 1, 0) for i in range(40) if i % 4 == k]
    assert xs == want


def test_review_corrupt_legacy_deflate_is_refused_not_a_traceback(ds, run, tmp_path):
    """export-formats-02: zlib.error is neither OSError nor EOFError."""
    out, _ = export_run(run, ds, ["spz"], spz_version=3, out_root=tmp_path / "e")
    f = out / "run_x.spz"
    b = bytearray(f.read_bytes())
    b[10] = 0xFF
    f.write_bytes(bytes(b))
    with pytest.raises(ContractError, match="gzip"):
        spz.read(f)
    j = json.loads((out / "export.json").read_text())
    j["files"][0]["sha256"], j["files"][0]["size_bytes"] = sha256_file(f), f.stat().st_size
    (out / "export.json").write_text(json.dumps(j))
    refused(cli("verify-export", out), 2, "gzip")


def test_review_bytes_after_a_zstd_frame_inside_a_stream_are_refused(ds, tmp_path):
    """export-formats-03: one frame per stream, ending exactly at its TOC size."""
    good = _valid_v4(ds, tmp_path)
    _, _, _, _, _, _, ns, tbo = struct.unpack_from("<IIIBBBBI", good)
    last = tbo + 16 * (ns - 1)
    csize, _usize = struct.unpack_from("<QQ", good, last)
    for extra in (b"\x00\x01\x02\x03", zstandard.ZstdCompressor().compress(b"")):
        b = bytearray(good + extra)
        struct.pack_into("<Q", b, last, csize + len(extra))
        p = tmp_path / "x.spz"
        p.write_bytes(bytes(b))
        with pytest.raises(ContractError, match="not a zstd frame"):
            spz.read(p)


def test_review_malformed_records_exit_2(ds, run, tmp_path):
    """export-formats-04 / binding-frames-06: parse errors and missing keys are refusals."""
    out, _ = export_run(run, ds, ["ply"], out_root=tmp_path / "e")
    for name, edit in (
        ("notjson", lambda t: "{not json"),
        ("nosize", lambda t: t.replace('"size_bytes"', '"size_bytes_gone"', 1)),
        ("nopayload", lambda t: t.replace('"source_payload_sha256"', '"x_payload"', 1)),
    ):
        d = tmp_path / name / out.name
        shutil.copytree(out, d)
        (d / "export.json").write_text(edit((out / "export.json").read_text()))
        refused(cli("verify-export", d), 2)
    bad = tmp_path / "cs.json"
    bad.write_text("{broken")
    refused(cli("export", run, "--dataset", ds, "--format", "ply", "--chunk-set", bad,
                "--out-root", tmp_path / "e2"), 2)  # fmt: skip
    broken = tmp_path / "brokenrun"
    shutil.copytree(run, broken)
    (broken / "run.json").write_text("{not json")
    refused(
        cli("export", broken, "--dataset", ds, "--format", "ply", "--out-root", tmp_path / "e3"), 2
    )


def test_review_output_conflicts_exit_2(ds, run, tmp_path):
    """export-formats-05 / binding-frames-11."""
    f = tmp_path / "afile"
    f.write_text("x")
    refused(
        cli("export", run, "--dataset", ds, "--format", "ply", "--out-root", f),
        2,
        "not a directory",
    )
    refused(
        runner.invoke(app, ["viz", "view", str(ds), "--describe", str(f / "x.json")]),
        2,
        "not a directory",
    )


def test_review_a_run_id_is_one_file_name(ds, tmp_path):
    """export-formats-06: a run_id with path separators would write outside the export."""
    write_gaussian_run(ds, tmp_path / "r", run_id="../../escaped", n=20)
    refused(cli("export", tmp_path / "r", "--dataset", ds, "--format", "ply",
                "--out-root", tmp_path / "eF" / "x"), 2, "single file-name")  # fmt: skip
    assert not list(tmp_path.rglob("escaped.ply"))


@pytest.mark.parametrize("w", [1e-24, 1e20])
def test_review_quaternions_whose_float32_norm_fails_are_refused(ds, tmp_path, w):
    """export-formats-07: finite, nonzero, but the float32 norm under/overflows."""
    pc = gaussian_cloud(20, center=init_centre(ds))
    pc.extra["rot_0"][3], pc.extra["rot_1"][3] = np.float32(w), 0.0
    pc.extra["rot_2"][3] = pc.extra["rot_3"][3] = 0.0
    write_gaussian_run(ds, tmp_path / "r", cloud=pc)
    for fmt in ("splat", "spz"):
        refused(cli("export", tmp_path / "r", "--dataset", ds, "--format", fmt,
                    "--out-root", tmp_path / "e"), 2, "first index 3")  # fmt: skip


def test_review_l1_every_attribute_decodes_within_its_quantum(ds, tmp_path):
    """export-formats-10: non-unit quaternions (scaled by 0.3 and 7), scales, alpha, colour, SH.

    Quanta (§5.4.4): position 0.5/4096 m; log scale 0.5/16 inside [-10, 5.9375]; alpha 0.5/255
    (probability); colour 0.5/38.25 (dc) unclamped; SH (b/2 + 0.5)/128 with b = 8 (k < 3) or 16;
    rotation: each small component 0.5*sqrt(1/2)/511, the largest derived from the others."""
    from minegs.viz.gaussians import load_gaussians

    pc = gaussian_cloud(300, center=init_centre(ds), seed=3)
    for i in range(4):
        pc.extra[f"rot_{i}"] = (
            pc.extra[f"rot_{i}"] * np.where(np.arange(300) % 2, 0.3, 7.0)
        ).astype("f4")
    write_gaussian_run(ds, tmp_path / "r", cloud=pc)
    out, rec = export_run(tmp_path / "r", ds, ["spz"], out_root=tmp_path / "e")
    d = decode_v4(out / "run_p8.spz")
    gs = load_gaussians(tmp_path / "r" / FINAL)
    n = len(gs)
    # rotation: smallest-three inverse written here from spz_spec §6
    r = np.frombuffer(d["streams"][4], np.uint8).reshape(n, 4).astype(np.uint64)
    comp = (
        r[:, 0]
        | (r[:, 1] << np.uint64(8))
        | (r[:, 2] << np.uint64(16))
        | (r[:, 3] << np.uint64(24))
    )
    largest = (comp >> np.uint64(30)).astype(int)
    q = np.zeros((n, 4))
    for row in range(n):
        c, rest = int(comp[row]), 0.0
        for i in (3, 2, 1, 0):
            if i == largest[row]:
                continue
            mag, neg = c & 511, (c >> 9) & 1
            v = np.sqrt(0.5) * mag / 511
            q[row, i] = -v if neg else v
            rest += v * v
            c >>= 10
        q[row, largest[row]] = np.sqrt(max(0.0, 1 - rest))
    w, x, y, z = gs.rot_wxyz.astype(np.float64).T
    src = np.stack([x, y, z, w], 1)
    src /= np.linalg.norm(src, axis=1, keepdims=True)
    q *= np.where(np.sum(q * src, axis=1, keepdims=True) < 0, -1, 1)
    small = 0.5 * np.sqrt(0.5) / 511 + 1e-6
    for row in range(n):
        others = [i for i in range(4) if i != largest[row]]
        assert np.abs(q[row, others] - src[row, others]).max() <= small
    assert np.abs(q - src).max() <= 4 * small  # the derived largest stays within a few steps
    s = np.frombuffer(d["streams"][3], np.uint8).reshape(n, 3) / 16.0 - 10.0
    inside = (gs.log_scale >= -10) & (gs.log_scale <= 5.9375)
    assert np.abs(s - gs.log_scale)[inside].max() <= 0.5 / 16 + 1e-6
    sh = (np.frombuffer(d["streams"][5], np.uint8).reshape(n, 15, 3).astype(float) - 128) / 128
    src_sh = gs.sh_coefficient_major().astype(np.float64)
    ok = np.abs(src_sh) < 1.0
    err = np.abs(sh - src_sh)
    assert err[:, :3][ok[:, :3]].max() <= (4 + 0.5) / 128 + 1e-6
    assert err[:, 3:][ok[:, 3:]].max() <= (8 + 0.5) / 128 + 1e-6
    rt = rec.files[0].roundtrip
    assert rt["position_within_quantum"] is True and rt["streams_equal"] is True
    assert set(rt["per_attribute_max_abs_error"]) >= {
        "position_m", "alpha", "colour_dc_unclamped", "log_scale_unclamped", "rotation_xyzw", "sh_unclamped"
    }  # fmt: skip
    assert rt["per_attribute_max_abs_error"]["rotation_xyzw"] <= 4 * small


def test_review_every_cfg_witness_is_recorded_with_its_value(ds, tmp_path):
    """export-formats-14: a cfg.yml saying false is recorded, not dropped."""
    write_gaussian_run(ds, tmp_path / "off", run_id="off", n=20)
    (tmp_path / "off" / "trainer").mkdir()
    (tmp_path / "off" / "trainer" / "cfg.yml").write_text("antialiased: false\n")
    out, rec = export_run(tmp_path / "off", ds, ["spz"], out_root=tmp_path / "e")
    assert decode_v4(out / "off.spz")["flags"] == 0
    assert rec.run.antialiased_witnesses == [
        {"source": "trainer/cfg.yml", "value": False, "recorded": "false"}
    ]


@pytest.mark.parametrize("run_id", ["a\x00b", "r" * 300])
def test_reverify_a_run_id_the_os_cannot_name_is_refused_and_leaves_nothing(ds, tmp_path, run_id):
    """fix-correctness-08 / new-regressions-06: exit 2, no .partial left behind."""
    write_gaussian_run(ds, tmp_path / "r", run_id=run_id, n=20)
    refused(
        cli(
            "export",
            tmp_path / "r",
            "--dataset",
            ds,
            "--format",
            "ply",
            "--out-root",
            tmp_path / "e",
        ),
        2,
    )
    assert not (tmp_path / "e").exists() or not any((tmp_path / "e").iterdir())
