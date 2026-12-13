"""Phase 8 H1 preparation: the hand-made sample bundle (scripts/phase8_h1_sample.py).

docs/PHASE8_CONTRACT.md §9 (H1) and §12.7; docs/PHASE8_ACCEPTANCE.md (H1 and the usability-only
section). The generator runs end to end in a temporary directory whose path has spaces and
Korean in it, under a console that cannot show Korean. Every export passes verify-export. The
files are decoded here from the format definitions (not with the writers), and what the reviewer
reads is compared with them: h1_sample.json and the H1_SAMPLE.md file table (ids, digests,
counts, SH degrees, spz versions), the colour/axis key in H1_SAMPLE.md, h1_sample.json and the
ACCEPTANCE H1.2 table, and the SH-variant reading (a reference SH evaluation of the decoded
coefficients). The labels and provenance sentences, and every prose line of H1_SAMPLE.md, are
pinned word for word; the viewer command the bundle prints runs and the ACCEPTANCE walk-through
matches the scene it builds; the bundle names a tool only in three fixed strings. The refusals
(checkout and data/ however reached, an OUT that cannot be made, numpy or minegs missing,
zstandard missing, a non-UTF-8 locale) write nothing, and an unexpected error ends with exit 1
and the delete advice. The Phase 8 docs carry no tool claim from the word lists below (a line
guard, not a proof: see test_the_phase8_docs_claim_no_tool), and the status test pins every
sentence the record PR rewrites (ACCEPTANCE H1.0).
"""

from __future__ import annotations

import ast
import gzip
import importlib.util
import itertools
import json
import math
import os
import re
import struct
import subprocess
import sys
from datetime import date
from pathlib import Path, PurePosixPath

import numpy as np
import pytest
import zstandard
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.train.runner.base import RunRecord, RunStatus, real_gpu_evidence
from minegs.viz import wording
from minegs.viz.export import ExportRecord
from typer.testing import CliRunner

from test_text_encoding import _ascii_locale_env, needs_posix, unspecified_encoding

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "phase8_h1_sample.py"
DOCS = REPO / "docs"
N = 52  # 1 origin + (8 + 1) + (16 + 1) + (24 + 1)
RUNNER, PROFILE = "handwritten_no_execution", "h1_handmade_not_trained"
BACKEND = {
    "name": "handmade_h1_sample", "version": "1", "generator": "scripts/phase8_h1_sample.py",
    "trained": "no", "note": "Gaussian parameters written by hand; no training run, no GPU, no real data",
}  # fmt: skip
STATUS = (
    "External-tool compatibility (H1): NOT VERIFIED (H1 not performed)",
    "Human review (G2): NOT PERFORMED",
)
#: The status contract §12.7 records for the day of the H1 preparation: a dated record, which a
#: record PR does not rewrite (ACCEPTANCE H1.0), unlike STATUS.
STATUS_AT_PREPARATION = (
    "External-tool compatibility (H1): NOT VERIFIED (H1 not performed)",
    "Human review (G2): NOT PERFORMED",
)
OVERCLAIM = re.compile(
    r"\b(observed|verified|validated?|validation|compatible|compatibility|passed)\b", re.I
)
#: External tools, by name or by the contract's words for them (§9, §13 #6). The record PR adds
#: the PO-designated names that are missing (ACCEPTANCE H1.0). The name ends at any character
#: that is not an ASCII letter, digit or underscore: a Korean particle written straight after it
#: ("SuperSplat에서") is not a word character to stop at, as \b would treat it.
TOOL = re.compile(
    r"(?<![A-Za-z0-9_])(SuperSplat|antimatter15|PlayCanvas|Polycam|Luma|Scaniverse|Niantic"
    r"|CloudCompare|MeshLab|Blender|SIBR|Postshot|Spark|three\.js|Babylon|GaussianSplats3D)"
    r"(?![A-Za-z0-9_])|spz reference"
    r"|reference loader|외부 도구|external[- ]tool",
    re.I,
)
#: The only places the bundle names a tool: the status line, the .splat format_version that
#: export.json records, and the fixture note on axes.reader_assumption.
BUNDLE_TOOL_MENTIONS = (
    "External-tool compatibility (H1): NOT VERIFIED (H1 not performed)",
    "antimatter15 32-byte",
    "the contract's reading of the spz reference (contract §5.4.5), not a record of any tool",
)
PROVENANCE = (
    "Hand-made Gaussian pattern. No training run, no gsplat, no GPU, no real dataset and no real "
    "tunnel produced it. The dataset is the minegs synthetic fixture, present only because an "
    "export binds a run to a dataset."
)
FIXTURE_NOTES = [
    "dataset/manifest.json is the minegs synthetic fixture (core/synthetic.py, the function behind "
    "`minegs dataset synthetic`): its source 'tls', pano_convention source 'E57Embedded', "
    "capture_epoch and scale basis are fixture constants, not a scan, a camera or a survey.",
    "export.json T_tls_from_local is that manifest's transform: core/synthetic.py's float32 stress "
    "offset (318300, 4012300, 120) plus the fixture tunnel's centroid. It is not a location.",
    "provenance.tool_versions in run.json and export.json lists packages installed on the "
    "generating machine (torch, for example, whenever it is installed); being listed there does "
    "not say that a package was used.",
    "run.json status 'succeeded' is the export binding's precondition (contract AD-3). Here it "
    "means the record is complete and its final model exists, not that anything was trained.",
    "export.json notes carry the fixed sentences every export carries about the antialiased flag; "
    "they do not say that gsplat produced this model.",
    "export.json axes.reader_assumption is the contract's reading of the spz reference (contract "
    "§5.4.5), not a record of any tool.",
]
COORDINATES = {
    "frame": "LOCAL_METRIC",
    "unit": "m",
    "stored": "as written; no axis conversion (export.json axes.conversion: none)",
    "assumed_up": "+z is the minegs viewer's assumption; the frame contract does not fix an up "
    "axis (contract §13 #1)",
    "reviewer_records": "the stored axis (+x, -x, +y, -y, +z, -z), 'none' or 'n/a' a tool shows "
    "as up",
}
VIEWER_SENTENCE = (
    "What this shows is usability only: it is not G2 (contract §9) and says nothing about any "
    "other tool."
)
NOT_EXPORTED = [
    {
        "what": "h1_axes_sh3 as .splat",
        "why": ".splat cannot carry SH (f_rest is dropped, contract §5.4.3); the file would be "
        "byte-identical to h1_axes_sh0.splat",
    }
]
COLOUR = {(1, 1, 1): "white", (1, 0, 0): "red", (0, 1, 0): "green", (0, 0, 1): "blue"}
COLOUR_KO = {"white": "흰색", "red": "빨강", "green": "초록", "blue": "파랑"}
SH_C0, SH_C1 = 0.28209479177387814, 0.4886025119029199  # the 3DGS reference constants
UP_NOTE = "+z up assumed (not part of the frame contract)"
H1_HEADER = (
    "| date | reviewer | export_id | file sha256 | format | tool + version/commit/URL | "
    "loads (Y/N) | count shown | observed up axis | screenshots | notes |"
)
G2_HEADER = (
    "| date | reviewer | dataset_id / dataset_hash | run_ids | SceneDescription sha256 | "
    "§10 항목별 pass/fail/notes | 0C G2 Viser 항목 pass/fail/notes | export_ids |"
)
USABILITY_HEADER = (
    "| date | reviewer | minegs commit | describe 파일 sha256 | 실행한 명령 | 본 것 | notes |"
)
NOTES = (
    "colours={key/other(...)}; arm order by length/beads={Y/N}; "
    "xy-turn from +z tip={ccw/cw/unsure}; tips along arms={Y/N}"
)
NOTES_SH = "; sh: from -z side={redder/less red/same/other(...)}"

_loaded = itertools.count()


def load_generator():
    """A fresh copy of the script as a module (so a test's monkeypatch stays its own)."""
    spec = importlib.util.spec_from_file_location(f"phase8_h1_sample_{next(_loaded)}", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_script(out: Path, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(out)], capture_output=True, env=env, timeout=300
    )


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    """Spaces and Korean in the path, and a console that cannot show Korean
    (PYTHONIOENCODING=ascii, as a redirected cp949 console cannot show some characters): a
    finished bundle must still exit 0."""
    out = tmp_path_factory.mktemp("h1") / "검토 H1 sample (공백)"
    proc = run_script(out, env={**os.environ, "PYTHONIOENCODING": "ascii"})
    log = proc.stdout.decode("utf-8", "replace") + proc.stderr.decode("utf-8", "replace")
    assert proc.returncode == 0, log
    return out, json.loads((out / "h1_sample.json").read_text(encoding="utf-8")), log


def files_of(m):
    return [(e, f) for e in m["exports"] for f in e["files"]]


def acc_doc() -> str:
    return (DOCS / "PHASE8_ACCEPTANCE.md").read_text(encoding="utf-8")


def file_named(m, name: str, fmt_version=None) -> str:
    hits = [
        f["path"]
        for _, f in files_of(m)
        if PurePosixPath(f["path"]).name == name
        and (fmt_version is None or f["format_version"] == fmt_version)
    ]
    assert len(hits) == 1, (name, fmt_version, hits)
    return hits[0]


# ---------------------------------------------------------------- independent decoders


def ply_decode(path: Path, frame: str | None = None):
    """A binary PLY from the definition: exact header lines, then N float32 records. An export is
    canonical (no comment); a run's model carries the one minegs frame comment, given as *frame*."""
    data = path.read_bytes()
    end = data.index(b"end_header\n") + len(b"end_header\n")
    head = data[:end].decode("ascii").split("\n")[:-1]
    assert head[:2] == ["ply", "format binary_little_endian 1.0"] and head[-1] == "end_header"
    if frame is not None:
        assert head.pop(2) == f"comment minegs frame={frame}"
    n = int(head[2].split()[2])
    names = [h.split()[2] for h in head[3:-1]]
    assert all(h.startswith("property float ") for h in head[3:-1])
    rec = np.frombuffer(data[end:], np.dtype([(k, "<f4") for k in names]))
    assert len(rec) == n
    return n, names, rec


def spz_decode(path: Path):
    """(version, numPoints, shDegree, uncompressed streams) from either container."""
    data = path.read_bytes()
    if data[:2] == b"\x1f\x8b":
        raw = gzip.decompress(data)
        magic, version, n, deg, bits, _flags, _res = struct.unpack_from("<IIIBBBB", raw)
        dim = {0: 0, 1: 3, 2: 8, 3: 15}[deg]
        sizes = [n * 9, n, n * 3, n * 3, n * 4] + ([n * dim * 3] if dim else [])
        off = np.cumsum([16, *sizes])
        assert len(raw) == off[-1]
        streams = [raw[off[i] : off[i + 1]] for i in range(len(sizes))]
    else:
        magic, version, n, deg, bits, _flags, ns, tbo = struct.unpack_from("<IIIBBBBI", data)
        assert data[20:32] == bytes(12)
        off, streams = tbo + 16 * ns, []
        for i in range(ns):
            csize, usize = struct.unpack_from("<QQ", data, tbo + 16 * i)
            raw = zstandard.ZstdDecompressor().decompress(
                data[off : off + csize], max_output_size=usize
            )
            assert len(raw) == usize
            streams.append(raw)
            off += csize
        assert off == len(data)
    assert magic == 0x5053474E and bits == 12
    return version, n, deg, streams


SPLAT = np.dtype([("pos", "<f4", 3), ("scale", "<f4", 3), ("rgba", "u1", 4), ("rot", "u1", 4)])


def fenced_block_after(md: str, heading: str) -> list[str]:
    tail = md[md.index(heading) :]
    start = tail.index("```\n") + len("```\n")
    return tail[start : tail.index("```", start)].splitlines()


def cells(row: str) -> list[str]:
    assert row.startswith("| ") and row.endswith(" |"), row
    return [c.strip() for c in row.split("|")[1:-1]]


def table_after(md: str, heading: str) -> list[list[str]]:
    """The first Markdown table after *heading*: header cells, then each row's cells."""
    lines = md[md.index(heading) :].splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("| "))
    rows = list(itertools.takewhile(lambda ln: ln.startswith("|"), lines[start:]))
    assert set(rows[1]) <= set("|-"), rows[1]
    return [cells(rows[0]), *(cells(r) for r in rows[2:])]


def reference_red(r, campos) -> np.ndarray:
    """The red channel of the 3DGS reference SH evaluation through degree 1, from a decoded PLY:
    0.5 + C0*dc - C1*y*sh1 + C1*z*sh2 - C1*x*sh3, (x, y, z) the unit camera-to-Gaussian
    direction, clipped at 0. f_rest is channel-major, so red's degree-1 coefficients are
    f_rest_0..2 (the caller asserts that every higher one is zero)."""
    xyz = np.stack([r["x"], r["y"], r["z"]], 1).astype(np.float64)
    d = xyz - campos
    x, y, z = (d / np.linalg.norm(d, axis=1, keepdims=True)).T
    dc, *sh = (r[k].astype(np.float64) for k in ("f_dc_0", "f_rest_0", "f_rest_1", "f_rest_2"))
    red = 0.5 + SH_C0 * dc - SH_C1 * y * sh[0] + SH_C1 * z * sh[1] - SH_C1 * x * sh[2]
    return np.maximum(red, 0.0)


def expected_row(e, f) -> list[str]:
    """The contract §4.4 columns in order, written out here rather than taken from the script."""
    name = PurePosixPath(f["path"]).name
    fmt = f"spz v{f['format_version']}" if f["format"] == "spz" else f["format"]
    return [
        "{YYYY-MM-DD}",
        "{reviewer}",
        e["export_id"],
        f["sha256"],
        f"{fmt} ({name})",
        "{tool + version/commit/URL}",
        "{Y/N}",
        "{count or 'not shown'}",
        "{+x/-x/+y/-y/+z/-z/none/n/a}",
        "{screenshot name + attachment URL}",
        NOTES + (NOTES_SH if f["sh_degree_written"] else ""),
    ]


# ---------------------------------------------------------------- end to end


def test_the_bundle_is_written_and_every_export_passes_verify_export(bundle):
    out, m, log = bundle
    # no scene.json, no review/: the viewer command the bundle prints writes a new file
    assert sorted(p.name for p in out.iterdir()) == [
        "H1_SAMPLE.md", "dataset", "export", "h1_sample.json", "raw", "runs",
    ]  # fmt: skip
    assert sorted(p.name for p in (out / "export").iterdir()) == sorted(
        e["export_id"] for e in m["exports"]
    )
    assert len(m["exports"]) == 4
    for e in m["exports"]:
        res = CliRunner().invoke(app, ["viz", "verify-export", str(out / e["dir"])])
        assert res.exit_code == 0, res.output
    assert STATUS[0] in log and STATUS[1] in log
    assert "\\u" in log  # the Korean path was escaped for the ascii console, not fatal
    for name in ("h1_sample.json", "H1_SAMPLE.md"):
        raw = (out / name).read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf") and b"\r" not in raw
        text = raw.decode("utf-8")
        # relative POSIX paths only: neither the bundle's location nor a Windows separator
        assert str(out) not in text and out.as_posix() not in text and "\\" not in text


def test_the_manifest_is_the_files(bundle):
    out, m, _ = bundle
    on_disk = {p.relative_to(out).as_posix() for p in (out / "export").rglob("*") if p.is_file()}
    listed = {f["path"] for _, f in files_of(m)} | {f"{e['dir']}/export.json" for e in m["exports"]}
    assert on_disk == listed
    seen, table = set(), []
    for i, (e, f) in enumerate(files_of(m), 1):
        p = out / f["path"]
        rec = ExportRecord.load(out / e["dir"] / "export.json")
        assert rec.export_id == e["export_id"] == PurePosixPath(e["dir"]).name
        entry = next(x for x in rec.files if x.path == p.name)
        digest = sha256_file(p)
        assert f["sha256"] == digest == entry.sha256
        assert f["size_bytes"] == p.stat().st_size == entry.size_bytes
        run_sh = {"h1_axes_sh0": 0, "h1_axes_sh3": 3}[e["run_id"]]
        fmt = p.suffix[1:]
        if fmt == "ply":
            n, names, _ = ply_decode(p)  # asserts the header's format line
            version = "binary_little_endian 1.0"
            deg = {0: 0, 45: 3}[sum(k.startswith("f_rest_") for k in names)]
        elif fmt == "splat":
            assert p.stat().st_size % 32 == 0
            version = "antimatter15 32-byte"  # header-less: the contract's name (§5.4.3)
            n, deg = len(np.frombuffer(p.read_bytes(), SPLAT)), 0
        else:
            version, n, deg, streams = spz_decode(p)
            assert version == e["spz_version"]
            assert len(streams) == (6 if deg else 5)
        assert fmt == f["format"] and version == f["format_version"]
        assert n == N == f["gaussian_count"] == entry.gaussian_count
        assert deg == f["sh_degree_written"] == (0 if f["format"] == "splat" else run_sh)
        seen.add((e["run_id"], f["format"], f["format_version"]))
        # H1_SAMPLE.md's file table, the one the reviewer compares digests with (ACCEPTANCE
        # H1.3 step 2): every cell from the file on disk, none from h1_sample.json
        rel = p.relative_to(out).as_posix()
        table.append([str(i), f"`{rel}`", fmt, str(version), str(deg), str(n), f"`{digest}`",
                      f"`{p.parent.name}`"])  # fmt: skip
    assert seen == {
        ("h1_axes_sh0", "ply", "binary_little_endian 1.0"), ("h1_axes_sh0", "splat", "antimatter15 32-byte"),
        ("h1_axes_sh0", "spz", 4), ("h1_axes_sh0", "spz", 3),
        ("h1_axes_sh3", "ply", "binary_little_endian 1.0"), ("h1_axes_sh3", "spz", 4), ("h1_axes_sh3", "spz", 3),
    }  # fmt: skip
    assert m["gaussians_per_file"] == N
    assert sum(k["gaussians"] for k in m["key"]) == N
    for r in m["runs"]:
        run_dir = out / r["path"]
        assert r["gaussian_count"] == N == ply_decode(run_dir / r["final_model"], "LOCAL_METRIC")[0]
        assert r["final_model_sha256"] == sha256_file(run_dir / r["final_model"])
        assert r["run_json_sha256"] == sha256_file(run_dir / "run.json")
    md = (out / "H1_SAMPLE.md").read_text(encoding="utf-8")
    file_table = table_after(md, "## Files to open in a tool")
    assert file_table[0] == [
        "#", "file", "format", "version", "SH degree", "Gaussians", "sha256", "export_id",
    ]  # fmt: skip
    assert file_table[1:] == table
    model_files = sorted(p for p in on_disk if not p.endswith("/export.json"))
    assert len(table) == len(model_files) == 7
    counts = {int(row[5]) for row in table}
    assert len(counts) == 1
    assert f"Open only these {len(model_files)} files, {counts.pop()} Gaussians in each." in (
        md.splitlines()
    )
    for e in m["exports"]:
        assert f"minegs viz verify-export {e['dir']}" in md
    # the row templates: one per file, every cell where the ACCEPTANCE H1 table has it
    rows = fenced_block_after(md, "## Rows for the H1 table")
    acc = (DOCS / "PHASE8_ACCEPTANCE.md").read_text(encoding="utf-8")
    assert H1_HEADER in acc.splitlines()
    assert [cells(r) for r in rows] == [expected_row(e, f) for e, f in files_of(m)]
    assert all(len(cells(r)) == len(cells(H1_HEADER)) for r in rows)


def sigma(log_scale) -> str:
    return f"{math.exp(float(log_scale)):.3f}"


def test_the_pattern_is_the_documented_key(bundle):
    """Decoded from the exported PLY: positive-only arms +x red (8 beads), +y green (16), +z blue
    (24), beads every 0.125 m, a white origin, tips laid along their arms; the SH 3 variant holds
    f_rest_1 = 0.5 and nothing else, in the .ply and (re-ordered) in both .spz versions. What the
    reviewer reads (the key in h1_sample.json, the H1_SAMPLE.md key table and sentences, the
    ACCEPTANCE H1.2 table and SH reading) is built here from the decoded values and compared."""
    out, m, _ = bundle
    md = (out / "H1_SAMPLE.md").read_text(encoding="utf-8")
    md_lines = md.splitlines()
    acc = " ".join((DOCS / "PHASE8_ACCEPTANCE.md").read_text(encoding="utf-8").split())
    n, _, r = ply_decode(out / file_named(m, "h1_axes_sh0.ply"))
    assert n == N
    xyz = np.stack([r["x"], r["y"], r["z"]], 1).astype(np.float64)
    dc = np.stack([r[f"f_dc_{c}"] for c in range(3)], 1)
    ls = np.stack([r[f"scale_{c}"] for c in range(3)], 1)
    assert (xyz >= 0).all()  # positive side only: the sign of every axis is readable
    assert (r["opacity"] == 3.0).all()
    assert set(np.abs(dc).ravel().tolist()) == {float(np.float32(1.6))}  # 0.951 or 0.049

    def colour(rows) -> str:
        (lit,) = {tuple(int(v) for v in row > 0) for row in rows}  # one colour per part
        return COLOUR[lit]

    origin = np.all(xyz == 0, axis=1)
    assert origin.sum() == 1
    assert colour(dc[origin]) == "white" and (ls[origin] == -3.25).all()
    md_key = [["origin", "white", "1", "(0, 0, 0)", f"round, sigma {sigma(ls[origin][0, 0])} m"]]
    acc_key = []
    arms = []  # (length, colour, beads)
    for i, (axis, colour_name, beads) in enumerate([("+x", "red", 8), ("+y", "green", 16), ("+z", "blue", 24)]):  # fmt: skip
        on = (xyz[:, i] > 0) & np.all(np.delete(xyz, i, axis=1) == 0, axis=1)
        assert on.sum() == beads + 1
        along = np.sort(xyz[on, i])
        assert np.array_equal(along / 0.125, np.arange(1, beads + 2))
        assert colour(dc[on]) == colour_name
        tip = on & (xyz[:, i] == along[-1])
        assert (ls[on & ~tip] == -3.75).all()
        assert ls[tip].tolist() == [[-3.0, -4.5, -4.5]]
        w, x, y, z = (float(r[f"rot_{k}"][tip][0]) for k in range(4))
        long_axis = [1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)]
        assert np.allclose(long_axis, np.eye(3)[i], atol=1e-6)
        k = next(k for k in m["key"] if k["part"] == f"{axis} arm")
        assert (k["colour"], k["beads"], k["gaussians"]) == (colour_name, beads, beads + 1)
        assert k["tip_at_m"] == (beads + 1) * 0.125
        # the reader's key, from the decoded arm
        first, last, end = (float(v) for v in (along[0], along[-2], along[-1]))
        step = float(np.diff(along)[0])
        tip_ls = ls[tip][0]
        md_key.append([
            f"{axis} arm", colour(dc[on]), str(int(on.sum())),
            f"{len(along) - 1} beads from {first} to {last} every {step}, tip at {end}",
            f"round beads, sigma {sigma(ls[on & ~tip][0, 0])} m; one tip, sigma "
            f"{sigma(tip_ls[0])} x {sigma(tip_ls[1])} m, laid along the arm by its rotation",
        ])  # fmt: skip
        acc_key.append([
            f"{axis} 팔", f"{axis[1]} = {first} … {last} ({step} 간격), 끝 {end}",
            COLOUR_KO[colour(dc[on])], f"구슬 {len(along) - 1} + 끝 1",
        ])  # fmt: skip
        arms.append((end, colour(dc[on]), len(along) - 1))
    key_table = table_after(md, "## Colour and axis key")
    assert key_table[0] == ["part", "colour", "Gaussians", "stored position (m)", "shape"]
    assert key_table[1:] == md_key
    h12 = table_after(acc_doc(), "### H1.2")[1:]
    assert [row[:4] for row in h12] == [
        ["원점", "(0, 0, 0)", COLOUR_KO["white"], "1"], *acc_key,
    ]  # fmt: skip
    # the shape column and the spacing sentence, from the decoded scales (the last arm's beads and
    # tip; every arm has the same, asserted above and by the H1_SAMPLE.md key table)
    o_ls, b_ls = float(ls[origin][0, 0]), float(ls[on & ~tip][0, 0])
    long_ratio = math.exp(float(tip_ls[0]) - float(tip_ls[1]))
    assert [row[4] for row in h12] == [
        f"둥글다 (σ {sigma(o_ls)} m)",
        f"둥근 구슬 (σ {sigma(b_ls)} m). 끝은 팔 방향으로 길쭉하다 (σ {sigma(tip_ls[0])} × "
        f"{sigma(tip_ls[1])} m, 약 {long_ratio:.1f} : 1)",
        "같다",
        "같다",
    ]
    gap = 0.125 / math.exp(o_ls)
    assert f"원점 (σ {sigma(o_ls)} m) 과 첫 구슬 (0.125 m) 사이는 약 {gap:.1f}σ 다." in acc
    arms.sort()
    beads = [b for _, _, b in arms]
    assert (
        "Arms exist on the positive side only. An arm can be named by its colour, by its bead "
        f"count ({beads[0]}, {beads[1]} or {beads[2]} beads, which no projection alters) or by its "
        f"length order ({arms[0][1]} shortest, {arms[-1][1]} longest)."
    ) in md_lines
    ko = {c: COLOUR_KO[c] for _, c, _ in arms}
    assert f"길이 순서로 ({ko[arms[0][1]]}이 가장 짧고 {ko[arms[-1][1]]}이 가장 길다)" in acc

    n3, names3, r3 = ply_decode(out / file_named(m, "h1_axes_sh3.ply"))
    assert n3 == N
    assert [k for k in names3 if k.startswith("f_rest_")] == [f"f_rest_{j}" for j in range(45)]
    for k in [*"xyz", "f_dc_0", "f_dc_1", "f_dc_2", "opacity", "scale_0", "scale_1", "scale_2",
              "rot_0", "rot_1", "rot_2", "rot_3"]:  # fmt: skip
        assert np.array_equal(r3[k], r[k]), k
    for j in range(45):
        assert (r3[f"f_rest_{j}"] == (0.5 if j == 1 else 0.0)).all(), j
    # .spz SH stream: coefficient-major, channel-inner; f_rest_1 (red, coefficient 1) is
    # byte round(0.5 * 128) + 128 = 192, every other coefficient byte 128 (zero)
    want = np.full((N, 15, 3), 128, np.uint8)
    want[:, 1, 0] = 192
    for version in (4, 3):
        v, n, deg, streams = spz_decode(out / file_named(m, "h1_axes_sh3.spz", version))
        assert (v, n, deg) == (version, N, 3)
        assert np.array_equal(np.frombuffer(streams[5], np.uint8).reshape(N, 15, 3), want)

    # The SH reading the bundle and ACCEPTANCE give, from a reference evaluation of the decoded
    # coefficients: a camera far below (-z), far above (+z), and beside each Gaussian (z = 0).
    dc_only = np.maximum(0.5 + SH_C0 * r3["f_dc_0"].astype(np.float64), 0.0)
    xyz3 = np.stack([r3["x"], r3["y"], r3["z"]], 1).astype(np.float64)
    seen = {
        "-z": reference_red(r3, np.array([0.0, 0.0, -100.0])),
        "+z": reference_red(r3, np.array([0.0, 0.0, 100.0])),
    }
    (rises,) = [s for s, red in seen.items() if (red > dc_only).all()]
    (falls,) = [s for s, red in seen.items() if (red < dc_only).all()]
    beside = xyz3 + np.array([100.0, 0.0, 0.0])  # level with each Gaussian
    assert np.array_equal(reference_red(r3, beside), dc_only)
    reading = (
        f"the red channel rises when seen from the stored {rises} side, falls when seen from "
        f"{falls} and stays the same when seen from the side"
    )
    assert reading in m["sh_variant"]["reference_evaluation"] and reading in md
    rest = [k for k in names3 if k.startswith("f_rest_")]
    (nonzero,) = [k for k in rest if (r3[k] != 0).any()]
    (value,) = set(r3[nonzero].tolist())
    j = int(nonzero.removeprefix("f_rest_"))
    channel, component = ("red", "green", "blue")[j // 15], ("y", "z", "x")[j % 15]
    assert m["sh_variant"]["stored"] == (
        f"f_rest_{j} = {value} on every Gaussian ({channel} channel, the degree-1 coefficient "
        f"multiplied by the {component} component of the camera-to-Gaussian direction); the other "
        f"{len(rest) - 1} f_rest values are 0; positions and DC as in h1_axes_sh0"
    )
    assert f"SH degree 3 files ({m['sh_variant']['run_id']}): {m['sh_variant']['stored']}." in md
    blue = (xyz3[:, 2] > 0) & (xyz3[:, 2] < 3.125)  # blue beads, under the camera on -z
    below = reference_red(r3, xyz3 - np.array([0.0, 0.0, 100.0]))[blue]
    (base,), (below_red,) = set(np.round(dc_only[blue], 3)), set(np.round(below, 2))
    minus = rises.replace("-", "−")
    assert (
        f"저장 좌표의 {minus} 쪽에서 볼 때 더 빨갛고, {falls.replace('-', '−')} 쪽에서 볼 때 덜 "
        f"빨갛고, 옆에서 (z 성분 0) 볼 때 그대로다. 예: 파랑 구슬의 빨강 값은 {base} 에서 {minus} "
        f"쪽 정면이면 약 {below_red}, "
    ) in acc


def test_the_labels_say_nothing_was_trained(bundle):
    """backend, runner, profile, the provenance sentence and the fixture notes word for word, in
    run.json, h1_sample.json and H1_SAMPLE.md; every execution field empty."""
    out, m, _ = bundle
    md_lines = (out / "H1_SAMPLE.md").read_text(encoding="utf-8").splitlines()
    for r in m["runs"]:
        rec = RunRecord.load(out / r["path"] / "run.json")
        assert rec.backend == BACKEND == r["backend"]
        assert rec.runner == RUNNER == r["runner"]
        profile = {
            "name": PROFILE,
            "sh_degree": r["sh_degree"],
            "note": "not a training profile; the hand-made H1 pattern",
        }
        assert rec.profile == r["profile"] == profile
        # the manifest names the commit the run records (one tree, check_minegs_checkout)
        assert m["git_commit"] == rec.provenance.git_commit
        labels = json.dumps([rec.backend, rec.runner, rec.profile]).lower()
        assert "gsplat" not in labels and "6999" not in labels and "light" not in labels
        assert rec.status is RunStatus.SUCCEEDED and r["status"] == "succeeded"
        assert rec.final_model == "point_cloud/h1_axes.ply" and rec.outputs == [rec.final_model]
        assert rec.dataset_id == "h1_sample_synthetic_v001"
        # every execution field stays empty: nothing ran
        assert rec.command == [] and rec.command_env == {} and rec.runtime == {}
        assert rec.trainer == {} and rec.trainer_config == {} and rec.capabilities == {}
        assert rec.expected_trainer_config == {} and rec.staged == {} and rec.extents == {}
        assert rec.checkpoints == [] and rec.renders == []
        for field in ("docker_digest", "image", "started_at", "completed_at", "duration_s",
                      "max_steps", "observed_final_step", "final_checkpoint", "checkpoint_step",
                      "peak_gpu_memory_gb", "train_seconds", "failure_reason",
                      "trainer_config_sha256", "depth_supervision", "metric_compensation",
                      "optimised_images", "chunk", "remote_execution", "remote_sync"):  # fmt: skip
            assert getattr(rec, field) is None, field
        assert not real_gpu_evidence(rec)
        assets = [
            a for a in rec.provenance.source_assets if a.path == "scripts/phase8_h1_sample.py"
        ]
        assert len(assets) == 1 and assets[0].sha256 == sha256_file(SCRIPT)
    for e in m["exports"]:
        rec = ExportRecord.load(out / e["dir"] / "export.json")
        assert rec.run.runner == RUNNER and rec.run.profile == PROFILE
        assert rec.run.real_gpu_training is False and rec.claims == []
        assert rec.run.final_model == "point_cloud/h1_axes.ply"
        assert set(rec.compatibility.values()) == {"NOT_VERIFIED"}
    assert m["provenance"] == PROVENANCE and PROVENANCE in md_lines
    assert m["fixture_values_not_claims"] == FIXTURE_NOTES
    notes_at = md_lines.index("Values in this bundle that are fixture values, not claims:")
    assert md_lines[notes_at + 2 : notes_at + 2 + len(FIXTURE_NOTES)] == [
        f"* {x}" for x in FIXTURE_NOTES
    ]
    # why h1_axes_sh3 has no .splat (and none exists: test_the_manifest_is_the_files)
    assert m["not_exported"] == NOT_EXPORTED
    assert "* h1_axes_sh3 as .splat: " + NOT_EXPORTED[0]["why"] in md_lines
    assert f"at commit `{m['git_commit']}` " in " ".join(md_lines)


def test_nothing_claims_compatibility(bundle):
    """No claim word anywhere; a tool named only in BUNDLE_TOOL_MENTIONS; the status block, the
    coordinates and the viewer's scope word for word. A sentence about an unnamed tool ("the usual
    viewers") is not caught by the word lists: every line of H1_SAMPLE.md is pinned instead (the
    prose by test_the_bundle_prose_is_pinned, each table and fenced block by the test that
    checks it, the status block here)."""
    out, m, _ = bundle
    assert m["status"] == {"h1": STATUS[0], "g2": STATUS[1]}
    texts = {
        "H1_SAMPLE.md": (out / "H1_SAMPLE.md").read_text(encoding="utf-8"),
        "h1_sample.json": (out / "h1_sample.json").read_text(encoding="utf-8"),
        "generator": SCRIPT.read_text(encoding="utf-8"),
    }
    md = texts["H1_SAMPLE.md"]
    assert md.count(STATUS[0]) == 1 and md.count(STATUS[1]) == 1
    assert fenced_block_after(md, "# minegs Phase 8 H1 sample") == list(STATUS)
    for name, t in texts.items():
        for s in STATUS:
            t = t.replace(s, "")
        assert not OVERCLAIM.search(t), (name, OVERCLAIM.search(t))
        if name != "generator":  # the bundle's own words keep to the viewer's guard (§5.3.4)
            assert not wording.FORBIDDEN.search(t), (name, wording.FORBIDDEN.search(t))
            for s in BUNDLE_TOOL_MENTIONS:
                t = t.replace(s, "")
            assert not TOOL.search(t), (name, t[TOOL.search(t).start() - 80 :][:200])
    # the generator's source names a tool on two lines only (the status constant, the note)
    assert [ln.strip() for ln in texts["generator"].splitlines() if TOOL.search(ln)] == [
        f'STATUS_H1 = "{STATUS[0]}"',
        "\"export.json axes.reader_assumption is the contract's reading of the spz reference "
        '(contract "',
    ]
    # what the stored coordinates are, never a tool's convention (contract §13 #1)
    assert m["coordinates"] == COORDINATES
    c = COORDINATES
    assert (
        f"Frame {c['frame']}, unit {c['unit']}, {c['stored']}. {c['assumed_up']}. Record "
        f"{c['reviewer_records']}."
    ) in md.splitlines()
    assert m["viewer"]["use"] == "usability only; not G2 (PHASE8 §9)"
    viewer = md[md.index("## minegs viewer (usability only, not G2)") :]
    assert VIEWER_SENTENCE in viewer[: viewer.index("```")]


def bundle_prose(md: str) -> list[str]:
    """H1_SAMPLE.md's lines outside fenced blocks and tables, blank lines dropped, with what
    changes from run to run (time, commit, minegs version, export ids, digests) replaced by a
    name. Each fenced block and each table stands as one marker line (`<block>`, `<table>`), so
    the number and the places of the blocks and tables are pinned too."""
    out, fenced, in_table = [], False, False
    for ln in md.splitlines():
        if ln.startswith("```"):
            if not fenced:
                out.append("<block>")
            fenced = not fenced
            continue
        if fenced:
            continue
        if ln.startswith("|"):
            if not in_table:
                out.append("<table>")
            in_table = True
            continue
        in_table = False
        if not ln.strip():
            continue
        ln = re.sub(r"generated \S+ by", "generated <time> by", ln)
        ln = re.sub(r"at commit `[^`]*` \(minegs [^)]*\)", "at commit `<commit>` (minegs <v>)", ln)
        ln = re.sub(r"export_\d{8}_[0-9a-f]{6}", "<export_id>", ln)
        out.append(re.sub(r"\b[0-9a-f]{64}\b", "<sha256>", ln))
    return out


#: Every prose line of H1_SAMPLE.md, in order, and where each block and table stands (their lines
#: are pinned by the tests that check them: status block, file table, key table, re-check block,
#: viewer block, row block)
BUNDLE_PROSE = [
    "# minegs Phase 8 H1 sample",
    "<block>",
    "Pattern version 1, generated <time> by `scripts/phase8_h1_sample.py` at commit `<commit>` "
    "(minegs <v>).",
    PROVENANCE,
    "Recording procedure: docs/PHASE8_ACCEPTANCE.md, section H1, in the minegs repository.",
    "Values in this bundle that are fixture values, not claims:",
    *[f"* {x}" for x in FIXTURE_NOTES],
    "## Files to open in a tool",
    f"Open only these 7 files, {N} Gaussians in each.",
    "<table>",
    "Not exported:",
    "* h1_axes_sh3 as .splat: " + NOT_EXPORTED[0]["why"],
    "## Colour and axis key (stored coordinates)",
    f"Frame {COORDINATES['frame']}, unit {COORDINATES['unit']}, {COORDINATES['stored']}. "
    f"{COORDINATES['assumed_up']}. Record {COORDINATES['reviewer_records']}.",
    "<table>",
    "Arms exist on the positive side only. An arm can be named by its colour, by its bead count "
    "(8, 16 or 24 beads, which no projection alters) or by its length order (red shortest, blue "
    "longest).",
    "SH degree 3 files (h1_axes_sh3): f_rest_1 = 0.5 on every Gaussian (red channel, the "
    "degree-1 coefficient multiplied by the z component of the camera-to-Gaussian direction); "
    "the other 44 f_rest values are 0; positions and DC as in h1_axes_sh0. Read as stored values, "
    "under the 3DGS reference evaluation (0.5 + C0*dc - C1*y*sh1 + C1*z*sh2 - C1*x*sh3) the red "
    "channel rises when seen from the stored -z side, falls when seen from +z and stays the same "
    "when seen from the side; this describes the stored values, not any tool.",
    "## Re-check every export (run from `<OUT>`, the directory holding this file)",
    "Each must exit 0. Then compute the sha256 of the file you open and compare it with the table "
    "above.",
    "<block>",
    "## minegs viewer (usability only, not G2)",
    "Run from `<OUT>` with the viz extra installed. The first command writes a new scene "
    "description: replace `{YYYYMMDD}` with the date (an existing file is refused). The second "
    "serves the same scene on 127.0.0.1:8080 until Ctrl-C. " + VIEWER_SENTENCE,
    "<block>",
    "## Rows for the H1 table in docs/PHASE8_ACCEPTANCE.md",
    "One row per file and tool version, cells in the order of that table (contract §4.4). "
    "export_id, file sha256 and format are filled in; fill every `{...}` cell (a row with a "
    "`{...}` left is not a record). Keep `|` out of the cells and separate note items with `;`.",
    "<block>",
]


def test_the_bundle_prose_is_pinned(bundle):
    """What the reviewer reads in H1_SAMPLE.md outside its tables and fenced blocks is exactly
    BUNDLE_PROSE, with each table and block where BUNDLE_PROSE has its marker: a new sentence
    (about a tool, named or not), table or block fails here. The lines inside the tables and
    blocks are pinned by the tests that check them."""
    out, _, _ = bundle
    assert bundle_prose((out / "H1_SAMPLE.md").read_text(encoding="utf-8")) == BUNDLE_PROSE


def test_the_bundle_viewer_command_runs(bundle, monkeypatch):
    """The describe command H1_SAMPLE.md prints, run as printed from the bundle directory; the
    bundle's viewer and re-check blocks line for line; the ACCEPTANCE command blocks start as the
    bundle's do (cd "<OUT>", quoted)."""
    out, m, _ = bundle
    md = (out / "H1_SAMPLE.md").read_text(encoding="utf-8")
    block = fenced_block_after(md, "## minegs viewer (usability only, not G2)")
    assert block == ['cd "<OUT>"', m["viewer"]["describe_command"], m["viewer"]["serve_command"]]
    # H1.3 step 1 points at the bundle's re-check block by its heading
    recheck = fenced_block_after(md, "## Re-check every export")
    assert recheck == [block[0], *(f"minegs viz verify-export {e['dir']}" for e in m["exports"])]
    h13 = _section(acc_doc(), "### H1.3", r"^##+ ")
    assert '"Re-check every export"' in h13
    step1 = h13[h13.index("```bash\n") + len("```bash\n") :]
    step1 = [ln.strip() for ln in step1[: step1.index("```")].splitlines() if ln.strip()]
    assert step1 == [recheck[0], 'minegs viz verify-export "export/<export_id>"']
    _, describe, serve = block
    assert describe.startswith(serve + " --describe ") and "not G2" in m["viewer"]["use"]
    # ACCEPTANCE's walk-through runs these two lines as printed, one placeholder spelling
    usability = _section(acc_doc(), "## usability only", r"^## ")
    start = usability.index("```bash\n") + len("```bash\n")
    walk = usability[start : usability.index("```", start)].splitlines()
    assert walk[0] == block[0]
    assert [ln for ln in walk if ln.startswith("minegs ")] == [describe, serve]
    assert "{YYYYMMDD}" in describe and "<YYYYMMDD>" not in acc_doc()
    stamp = date.today().strftime("%Y%m%d")
    argv = describe.replace("{YYYYMMDD}", stamp).split()
    assert argv[:3] == ["minegs", "viz", "view"]
    monkeypatch.chdir(out)
    try:
        res = CliRunner().invoke(app, argv[1:])
        assert res.exit_code == 0, res.output
        d = json.loads((out / "review" / f"scene_{stamp}.json").read_text(encoding="utf-8"))
        runs = [ly for ly in d["layers"] if ly["name"].startswith("runs/")]
        assert [(ly["name"], ly["total"], ly["shown"]) for ly in runs] == [
            ("runs/h1_axes_sh0", N, N)
        ]
        assert runs[0]["values"]["profile"] == PROFILE
        assert d["display"]["up"] == UP_NOTE
    finally:
        for p in (out / "review").glob("*"):
            p.unlink()
        if (out / "review").exists():
            (out / "review").rmdir()


def test_the_viewer_walkthrough_matches_the_scene(bundle):
    """What ACCEPTANCE says the minegs viewer draws around the pattern (usability only), from the
    scene build_scene makes for the bundle: the layers, the synthetic tunnel wall between the +y
    and +z tips, the yellow centreline beside the +x arm, two blue frustums about 1.3 m away."""
    from minegs.viz.scene import build_scene

    out, _, _ = bundle
    walk = " ".join(_section(acc_doc(), "## usability only", r"^## ").split())
    scene = build_scene(out / "dataset", runs=[out / "runs" / "h1_axes_sh0"])
    layers = {ly.name: ly for ly in scene.layers}
    assert list(layers) == ["centerline", "holdout", "cameras", "init", "runs/h1_axes_sh0"]
    assert "layers 목록: `centerline`·`holdout`·`cameras`·`init`·`runs/h1_axes_sh0`" in walk
    assert "`init`·`centerline`·`holdout`·`cameras` checkbox 를 모두 끈다" in walk
    init = layers["init"].arrays["points"].astype(np.float64)
    wall = np.linalg.norm(init, axis=1).min()
    assert 2.125 < wall < 3.125  # past the +x and +y tips, short of the +z tip
    on_z = init[(np.abs(init[:, 0]) < 0.2) & (np.abs(init[:, 1]) < 0.2) & (init[:, 2] > 0), 2]
    assert 2.125 < on_z.min() < 3.0  # the wall crosses the +z arm before its last bead
    assert f"원점에서 약 {wall:.1f} m 부터" in walk and "+z 팔 (끝 3.125 m)" in walk
    centreline = layers["centerline"].arrays["segments"].astype(np.float64)
    a, b = centreline[:, 0], centreline[:, 1]
    t = np.clip(np.einsum("ij,ij->i", -a, b - a) / np.einsum("ij,ij->i", b - a, b - a), 0, 1)
    gap = np.linalg.norm(a + t[:, None] * (b - a), axis=1)
    near = int(gap.argmin())
    direction = (b - a)[near] / np.linalg.norm((b - a)[near])
    assert gap[near] < 0.05 and direction[0] > math.cos(math.radians(15))  # along +x
    assert tuple(layers["centerline"].arrays["colour"].tolist()) == (255, 200, 0)  # yellow
    assert f"원점에서 약 {gap[near]:.2f} m 옆을 지나" in walk
    cams = layers["cameras"]
    dist = np.linalg.norm(cams.arrays["positions"].astype(np.float64), axis=1)
    close = np.flatnonzero(dist < 2.0)
    assert len(close) == 2 and set(np.round(dist[close], 1)) == {1.3}
    assert {cams.meta["roles"][i] for i in close} == {"train"}
    assert {tuple(cams.arrays["colours"][i].tolist()) for i in close} == {(80, 160, 255)}
    assert "파랑 train camera frustum 둘이 원점에서 약 1.3 m" in walk


def test_the_exported_ply_bytes_are_the_pattern_version(bundle):
    """The .ply payload is exact float32 values, so its bytes are the pattern. If these digests
    move, earlier H1 records cite other bytes: bump PATTERN_VERSION and say so in
    docs/PHASE8_ACCEPTANCE.md. (.splat and .spz bytes can differ with numpy, zstandard, zlib, the
    Python version and the OS: the .spz v3 gzip header records an OS byte, which Python 3.10 and
    3.11 write differently.)"""
    _, m, _ = bundle
    got = {
        PurePosixPath(f["path"]).name: f["sha256"] for _, f in files_of(m) if f["format"] == "ply"
    }
    assert got == {
        "h1_axes_sh0.ply": "93016d22f183c24b30bf0b944bd456bf022eb856e43a1a802d98cf7d90f68426",
        "h1_axes_sh3.ply": "df85114f7e2f3c2e56ccc535be3cffa92eb116e45141bf1f7fe3c175d8238867",
    }
    assert m["pattern_version"] == "1"


# ---------------------------------------------------------------- refusals


def test_a_non_empty_out_dir_is_refused(tmp_path, capsys):
    (tmp_path / "keep.txt").write_text("x", encoding="utf-8")
    assert load_generator().main([str(tmp_path)]) == 2
    err = capsys.readouterr().err
    assert "not an empty directory" in err and "Nothing was written" in err
    assert "delete" not in err  # never advice to delete a directory the generator did not make
    assert sorted(p.name for p in tmp_path.iterdir()) == ["keep.txt"]


def stand_in_checkout(root: Path, data: bool = True) -> Path:
    fake = root / "checkout"
    fake.mkdir(parents=True)
    (fake / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    if data:
        (fake / "data").mkdir()
    return fake


def link_or_skip(link: Path, target: Path) -> None:
    try:
        link.symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError) as e:  # Windows without the symlink privilege
        pytest.skip(f"cannot create a symlink here: {e}")


def test_an_out_dir_inside_the_checkout_is_refused(tmp_path, monkeypatch, capsys):
    """Against a stand-in checkout only, so a regression writes into tmp, never into this one.
    data/ holds original data: a hand-made sample is refused there too."""
    gen = load_generator()
    fake = stand_in_checkout(tmp_path)
    for inside in (fake, fake / "docs" / "h1", fake / "data", fake / "data" / "h1"):
        with pytest.raises(ContractError, match="inside the repository checkout"):
            gen.check_out_dir(inside, fake)
    outside = tmp_path / "elsewhere" / "h1"
    assert gen.check_out_dir(outside, fake) == outside.resolve()
    assert not outside.exists()
    # and through main, which refuses before it writes anything
    monkeypatch.setattr(gen, "REPO", fake)
    monkeypatch.setattr(gen, "check_minegs_checkout", lambda repo=None: None)
    for inside in (fake / "docs" / "h1", fake / "data" / "h1"):
        assert gen.main([str(inside)]) == 2
        assert "inside the repository checkout" in capsys.readouterr().err
    assert sorted(p.name for p in fake.rglob("*")) == ["data", "pyproject.toml"]
    # relative OUT, as in the documented `python scripts/phase8_h1_sample.py <OUT>` run from the
    # checkout: resolved before the check (data/ is git-ignored, the rest of the checkout is not)
    monkeypatch.chdir(fake)
    for rel in ("h1", "data/h1", "elsewhere/../h1", "."):
        with pytest.raises(ContractError, match="inside the repository checkout"):
            gen.check_out_dir(Path(rel), fake)
    for rel in ("data/h1", "h1"):
        assert gen.main([rel]) == 2
        assert "inside the repository checkout" in capsys.readouterr().err
    assert sorted(p.name for p in fake.rglob("*")) == ["data", "pyproject.toml"]


def test_the_checkout_reached_through_a_link_is_refused(tmp_path, monkeypatch, capsys):
    """data/ can be a link (or a junction) to another disk, and a link elsewhere can lead into
    the checkout: OUT is compared as typed and as resolved, with the checkout and data/ as given
    and as resolved. Against a stand-in checkout only."""
    gen = load_generator()
    fake = stand_in_checkout(tmp_path, data=False)
    bigdisk = tmp_path / "bigdisk" / "minegs-data"
    bigdisk.mkdir(parents=True)
    link_or_skip(fake / "data", bigdisk)  # data/ on another disk
    link_or_skip(tmp_path / "to_data", fake / "data")  # an outside link into the checkout
    link_or_skip(tmp_path / "to_new", fake / "docs" / "h1")  # the same, to a name not made yet
    link_or_skip(fake / "out_link", tmp_path / "outside" / "sub")  # leads out of the checkout
    (tmp_path / "outside" / "sub").mkdir(parents=True)
    refused = [
        fake / "data" / "h1",  # typed inside; resolved on the other disk
        bigdisk / "h1",  # data/'s real place, by that name
        tmp_path / "to_data" / "h1",  # typed outside; resolved inside data/
        tmp_path / "to_new",  # a link that leads nowhere yet, into the checkout
        fake / "out_link" / ".." / "h1",  # typed inside; '..' after the link lands outside
    ]
    for out in refused:
        with pytest.raises(ContractError, match="inside the repository checkout"):
            gen.check_out_dir(out, fake)
    monkeypatch.chdir(fake)
    with pytest.raises(ContractError, match="inside the repository checkout"):
        gen.check_out_dir(Path("data/h1"), fake)
    # through main, which refuses before it writes anything
    monkeypatch.setattr(gen, "REPO", fake)
    monkeypatch.setattr(gen, "check_minegs_checkout", lambda repo=None: None)
    for out in ("data/h1", *map(str, refused)):
        assert gen.main([out]) == 2, out
        err = capsys.readouterr().err
        assert "inside the repository checkout" in err and "Nothing was written" in err
    assert list(bigdisk.iterdir()) == [] and not (fake / "docs").exists()
    assert list((tmp_path / "outside").iterdir()) == [tmp_path / "outside" / "sub"]
    # data/'s disk not mounted: the link leads nowhere, and its target is still data/
    bigdisk.rmdir()
    with pytest.raises(ContractError, match="inside the repository checkout"):
        gen.check_out_dir(bigdisk / "h1", fake)


def test_another_name_for_the_checkout_is_refused(tmp_path, monkeypatch):
    """Another name for the same directory that path resolution does not unify (another spelling
    on a case-insensitive volume, a bind mount) is found by identity: every existing directory on
    OUT's way up is compared with the checkout and data/ (os.path.samefile). Simulated here by a
    link that resolution is told not to follow; on a case-insensitive volume, also for real."""
    gen = load_generator()
    fake = stand_in_checkout(tmp_path)
    link_or_skip(tmp_path / "alias", fake)
    monkeypatch.setattr(gen, "_real", gen._abs)  # resolution sees no link
    # existing directories below the checkout and below data/: the nearest existing directory on
    # OUT's way up is then not the checkout or data/ itself, so every one up the chain is compared
    (fake / "docs").mkdir()
    (fake / "data" / "e57").mkdir()
    alias = tmp_path / "alias"
    for out in (alias / "data" / "h1", alias / "docs" / "h1", alias / "data" / "e57" / "h1"):
        with pytest.raises(ContractError, match="inside the repository checkout"):
            gen.check_out_dir(out, fake)
    assert gen.check_out_dir(tmp_path / "elsewhere", fake) == tmp_path / "elsewhere"
    # data/ on another disk, reached by another name that never passes through the checkout: only
    # the identity comparison with data/ itself (not with the checkout) finds it
    fake2 = stand_in_checkout(tmp_path / "second", data=False)
    disk = tmp_path / "bigdisk"
    (disk / "minegs-data").mkdir(parents=True)
    link_or_skip(fake2 / "data", disk / "minegs-data")
    link_or_skip(tmp_path / "disk_alias", disk)
    with pytest.raises(ContractError, match="inside the repository checkout"):
        gen.check_out_dir(tmp_path / "disk_alias" / "minegs-data" / "h1", fake2)
    assert gen.check_out_dir(tmp_path / "disk_alias" / "other", fake2)
    monkeypatch.undo()
    swapped = Path(str(fake / "data").swapcase())
    if os.path.exists(swapped):  # a case-insensitive volume (macOS, Windows): the real case
        with pytest.raises(ContractError, match="inside the repository checkout"):
            gen.check_out_dir(swapped / "h1", fake)


def test_an_out_dir_that_cannot_be_made_is_refused_before_writing(tmp_path, monkeypatch, capsys):
    """A path under a regular file, and a directory the file system refuses to make (here a
    simulated PermissionError after a parent was made): exit 2, nothing written, no advice to
    delete a directory that does not exist. Only the directories the run made are removed: an
    empty directory that was there before stays."""
    gen = load_generator()
    afile = tmp_path / "afile"
    afile.write_text("x", encoding="utf-8")
    for out in (afile / "sub", afile / "sub" / "deeper"):
        assert gen.main([str(out)]) == 2
        err = capsys.readouterr().err
        assert "is not a directory" in err and "Nothing was written" in err
        assert "delete" not in err
    (tmp_path / "was_there").mkdir()  # existing and empty
    target, real_mkdir = tmp_path / "was_there" / "new" / "out", Path.mkdir

    def refuse(self, *a, **kw):
        if self == target:
            real_mkdir(self.parent)  # a parent is made, then the file system refuses
            raise PermissionError(13, "Permission denied", str(self))
        return real_mkdir(self, *a, **kw)

    monkeypatch.setattr(Path, "mkdir", refuse)
    assert gen.main([str(target)]) == 2
    err = capsys.readouterr().err
    assert "cannot be created" in err and "Nothing was written" in err and "delete" not in err
    assert sorted(p.name for p in tmp_path.iterdir()) == ["afile", "was_there"]
    assert list((tmp_path / "was_there").iterdir()) == []  # the made parent is gone
    assert afile.read_text(encoding="utf-8") == "x"


def test_a_link_loop_is_refused_before_writing(tmp_path, monkeypatch, capsys):
    """A link loop on the way to OUT fails resolution (Python up to 3.12) or leads nowhere (3.13
    resolves it without an error): exit 2, nothing written. A resolution error of either kind is
    a refusal."""
    gen = load_generator()
    link_or_skip(tmp_path / "loopA", tmp_path / "loopB")
    link_or_skip(tmp_path / "loopB", tmp_path / "loopA")
    for out in (tmp_path / "loopA" / "out", tmp_path / "loopA"):
        assert gen.main([str(out)]) == 2, out
        err = capsys.readouterr().err
        assert err.startswith("refused: ") and "Nothing was written" in err, err
        assert "Traceback" not in err
    assert sorted(p.name for p in tmp_path.iterdir()) == ["loopA", "loopB"]
    for error in (RuntimeError("Symlink loop from 'x'"), OSError(40, "Too many levels of links")):

        def failing(p, error=error):
            raise error

        monkeypatch.setattr(gen, "_real", failing)
        with pytest.raises(ContractError, match="cannot be resolved"):
            gen.check_out_dir(tmp_path / "x", tmp_path)


@pytest.mark.parametrize("hidden", ["numpy", "minegs"])
def test_a_missing_numpy_or_minegs_is_a_refusal(tmp_path, hidden):
    """Only the standard library is imported before the argument is read: without numpy or
    minegs (a stub that raises ImportError stands first on PYTHONPATH), exit 2, OUT not made."""
    stub = tmp_path / "stub"
    stub.mkdir()
    (stub / f"{hidden}.py").write_text(f"raise ImportError('{hidden} hidden')\n", encoding="utf-8")
    path = [str(stub), *filter(None, [os.environ.get("PYTHONPATH")])]
    out = tmp_path / "o"
    proc = run_script(out, env={**os.environ, "PYTHONPATH": os.pathsep.join(path)})
    err = proc.stderr.decode("utf-8", "replace")
    assert proc.returncode == 2, err
    assert f"refused: {hidden} is not importable" in err and "Nothing was written" in err
    assert 'pip install -e ".[export]"' in err and "Traceback" not in err
    assert not out.exists()


def test_a_minegs_from_another_checkout_is_refused(tmp_path, monkeypatch, capsys):
    """The run records the script's digest and the imported minegs's commit: one tree."""
    gen = load_generator()
    monkeypatch.setattr(gen, "REPO", tmp_path / "another_checkout")
    out = tmp_path / "o"
    assert gen.main([str(out)]) == 2
    assert 'pip install -e ".[export]"' in capsys.readouterr().err
    assert not out.exists()


def test_without_zstandard_nothing_is_written(tmp_path, monkeypatch, capsys):
    gen = load_generator()
    monkeypatch.setitem(sys.modules, "zstandard", None)
    out = tmp_path / "o"
    assert gen.main([str(out)]) == 4
    err = capsys.readouterr().err
    # the install ACCEPTANCE's exit table names: this checkout, editable
    assert f'In this checkout ({gen.REPO}) run pip install -e ".[export]"' in err
    assert "Nothing was written" in err and not out.exists()


def test_the_manifest_is_written_json_first_markdown_last(bundle, tmp_path, monkeypatch):
    """H1_SAMPLE.md is the completion marker (ACCEPTANCE H1.1, exit 0), so it is written after
    h1_sample.json; written again from the parsed JSON, both files come out byte-identical."""
    out, m, _ = bundle
    order, real = [], Path.write_text

    def recording(self, *a, **kw):
        order.append(self.name)
        return real(self, *a, **kw)

    monkeypatch.setattr(Path, "write_text", recording)
    load_generator().write_manifest(tmp_path, m)
    assert order == ["h1_sample.json", "H1_SAMPLE.md"]
    for name in order:
        assert (tmp_path / name).read_bytes() == (out / name).read_bytes(), name


def test_an_export_that_does_not_read_back_stops_the_bundle(tmp_path, monkeypatch, capsys):
    """Every export is read back with verify_export before anything is listed, and the manifest
    is written last: one flipped byte in the second export leaves an unfinished bundle (exit 2,
    no h1_sample.json, no H1_SAMPLE.md) and says to delete it."""
    import minegs.viz.export as export_mod

    real, made = export_mod.export_run, []

    def export_then_flip_a_byte(*a, **kw):
        out, rec = real(*a, **kw)
        made.append(out)
        if len(made) == 2:
            f = out / rec.files[0].path
            data = bytearray(f.read_bytes())
            data[-1] ^= 0xFF
            f.write_bytes(bytes(data))
        return out, rec

    monkeypatch.setattr(export_mod, "export_run", export_then_flip_a_byte)
    out = tmp_path / "o"
    assert load_generator().main([str(out)]) == 2
    err = " ".join(capsys.readouterr().err.split())
    assert "sha256 differs" in err and f"delete {out.resolve()} before running again" in err
    assert len(made) == 2
    assert not (out / "h1_sample.json").exists() and not (out / "H1_SAMPLE.md").exists()


@pytest.mark.parametrize(
    "where, error",
    [("minegs.viz.export:export_run", OSError(28, "No space left on device")),
     ("minegs.viz.scene:build_scene", RuntimeError("simulated failure"))],
)  # fmt: skip
def test_an_unexpected_error_while_writing_is_exit_1_with_the_delete_advice(
    tmp_path, monkeypatch, capsys, where, error
):
    """The generic branch: an error that is not a minegs refusal, raised once writing has begun
    (the second export, or the viewer preflight after all exports), ends with exit 1, says so,
    and says to delete the unfinished OUT by its resolved path (OUT is given relative here); the
    manifests are never written."""
    module_name, name = where.split(":")
    module = importlib.import_module(module_name)
    real, calls = getattr(module, name), []

    def fail_later(*a, **kw):
        calls.append(name)
        if name == "build_scene" or len(calls) == 2:
            raise error
        return real(*a, **kw)

    monkeypatch.setattr(module, name, fail_later)
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "o"
    assert load_generator().main(["o"]) == 1
    err = " ".join(capsys.readouterr().err.split())
    assert "unexpected error" in err and f"delete {out.resolve()} before running again" in err
    assert type(error).__name__ in err  # the traceback is printed
    assert out.is_dir() and not (out / "h1_sample.json").exists()
    assert not (out / "H1_SAMPLE.md").exists()


@needs_posix
def test_a_non_utf8_locale_refuses_an_unwritable_path_and_writes_an_ascii_one(tmp_path):
    """A non-UTF-8 locale that Python does not coerce (EUC-KR, for example) cannot name a path
    whose bytes it cannot decode. Plain LC_ALL=C does not show this: under C and POSIX, Python
    3.10+ uses UTF-8 (PEP 538 locale coercion, PEP 540 UTF-8 mode), so the test also disables
    both (_ascii_locale_env) to stand in for such a locale. The refusal advises an ASCII path or a UTF-8 locale."""
    coerced = {k: v for k, v in _ascii_locale_env().items() if not k.startswith("PYTHON")}
    probe = subprocess.run(
        [sys.executable, "-c", "import sys; print(sys.getfilesystemencoding())"],
        env=coerced,
        capture_output=True,
    )
    assert probe.stdout.decode("ascii", "replace").strip().lower() == "utf-8"
    env = _ascii_locale_env()
    probe = subprocess.run(
        [sys.executable, "-c", "import sys; print(sys.getfilesystemencoding())"],
        env=env,
        capture_output=True,
    )
    fs = probe.stdout.decode("ascii", "replace").strip()
    if fs.lower().replace("-", "").replace("_", "") == "utf8":
        pytest.skip(f"the filesystem encoding stays {fs} under the forced locale (e.g. macOS)")
    bad = tmp_path / "한글"
    proc = run_script(bad, env=env)
    assert proc.returncode == 2, proc.stderr.decode("utf-8", "replace")
    assert b"choose an ASCII path, or switch the terminal to a UTF-8 locale" in proc.stderr
    assert b"Nothing was written" in proc.stderr and not bad.exists()
    ok = tmp_path / "with space" / "out"
    proc = run_script(ok, env=env)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    assert (ok / "H1_SAMPLE.md").is_file()


def test_the_generator_names_an_encoding_and_runs_no_shell():
    src = SCRIPT.read_text(encoding="utf-8")
    tree = ast.parse(src, str(SCRIPT))
    assert [n.lineno for n in ast.walk(tree) if unspecified_encoding(n)] == []
    imported = {
        a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names
    }
    imported |= {
        n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module
    }
    assert not imported & {"subprocess", "shlex", "pty", "asyncio"}, imported
    for n in ast.walk(tree):  # no process or shell from the script itself
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "os":
            assert not re.match(r"system|popen|spawn|exec|startfile|fork", n.attr), n.attr
        if isinstance(n, ast.keyword):
            assert n.arg != "shell", n.lineno
    writes = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "write_text"
    ]  # fmt: skip
    assert len(writes) == 2
    for n in writes:  # UTF-8 without BOM, LF on every platform
        kw = {k.arg: k.value.value for k in n.keywords}
        assert kw == {"encoding": "utf-8", "newline": "\n"}


# ---------------------------------------------------------------- docs


def _section(text: str, start: str, stop: str) -> str:
    i = text.index(start)
    m = re.compile(stop, re.M).search(text, i + len(start))
    return text[i : m.start() if m else len(text)]


def _line(text: str, prefix: str) -> str:
    (row,) = [ln for ln in text.splitlines() if ln.startswith(prefix)]
    return row


def table_data_rows(lines: list[str], header: str) -> list[str]:
    """The rows under *header* and its separator line."""
    i = lines.index(header)
    return list(itertools.takewhile(lambda ln: ln.startswith("|"), lines[i + 2 :]))


def without_record_rows(text: str) -> str:
    """ACCEPTANCE without the data rows of the H1, G2 and usability tables: a recorded cell
    (`not shown`, a copied error message, a pressed button) is data, and its shape is checked by
    test_acceptance_rows_are_complete, not by the claim guard."""
    lines = text.splitlines()
    rows = {r for h in (H1_HEADER, G2_HEADER, USABILITY_HEADER) for r in table_data_rows(lines, h)}
    return "\n".join(ln for ln in lines if ln not in rows)


def phase8_doc_sections() -> dict[str, str]:
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    roadmap = (DOCS / "ROADMAP.md").read_text(encoding="utf-8")
    arch = (DOCS / "ARCHITECTURE.md").read_text(encoding="utf-8")
    contract = (DOCS / "PHASE8_CONTRACT.md").read_text(encoding="utf-8")
    acc = (DOCS / "PHASE8_ACCEPTANCE.md").read_text(encoding="utf-8")
    return {
        "README Phase 8": _section(readme, "## 시각화 · export (Phase 8)", r"^## "),
        "README status row": _line(readme, "| 8 Viewer"),
        "ROADMAP Phase 8": _section(roadmap, "### Phase 8 — Viewer", r"^##+ "),
        "ROADMAP status row": _line(roadmap, "| 8 | Viewer"),
        "ARCHITECTURE 12": _section(arch, "## 12. 시각화", r"^## "),
        "PHASE8_ACCEPTANCE": without_record_rows(acc),
        "PHASE8_CONTRACT 12.7": _section(contract, "### 12.7 H1 준비", r"^##+ "),
    }


CLAIM_EN = re.compile(r"\b(compatib\w*|verified|validated|observed|passed)\b", re.I)
#: English verbs and verdicts that, on a line naming a tool, say what the tool did with a file
TOOL_VERB_EN = re.compile(
    r"\b(load|open|show|display|render|work|accept|support|import|view|read)(s|ed|ing|n)?\b"
    r"|\b(tested|confirmed|checked|handles|handled|parses|parsed)\b"
    r"|\b(success\w*|correct(ly)?|fine|ok)\b",
    re.I,
)
#: Korean claim verbs, on a line naming a tool; one inflection group per stem
CLAIM_KO = re.compile(
    r"(관찰|검증|확인|표시|로드)(했|됐|됨|된|되었|되어|한다|된다|함|하였)"
    r"|호환|열린다|열렸|열림|통과|문제\s*없|보였|보인다|보임|불러왔|불러온다|불러와"
    r"|읽힌다|읽혔|읽었|(?<!비)정상|지원|연다|동작|작동|성공|그려졌|나타났"
)
#: G2 and G3 as the subject of a verdict, a Korean particle attached or not ("G2는")
GATE = re.compile(r"(?<![A-Za-z0-9_])G[23](?![A-Za-z0-9_])")
GATE_CLAIM = re.compile(r"통과|\b(passed|performed)\b", re.I)
#: Korean negation, read in the clause it stands in, after the ALLOWED phrases are removed
NEGATED = re.compile(r"않았다|않는다|아니다|전에는|뒤에만|미지정|하지 않")
CLAUSE = re.compile(r"[;:,()\[\]]|\.\s|\s[—–]\s|(?:였으나|이지만|지만|으나)\s")
#: Exact phrases whose claim word is negated, a template or a column name; longest first. Only
#: the phrase is removed: a claim elsewhere on the same line is still found. The record PR adds
#: its new status sentence here verbatim (ACCEPTANCE H1.0).
ALLOWED = (
    "외부 도구 (SuperSplat 등) 호환은 **NOT VERIFIED**",
    "External-tool compatibility (H1): NOT VERIFIED",
    "external-tool compatibility: NOT VERIFIED",
    "external-tool compatibility NOT VERIFIED",
    '상태 문구는 기록을 더하는 PR 에서만 "observed"·"validated" 로 바뀐다',  # contract §9, quoted
    "<format> observed loading in <tool> <version>",
    "외부 도구 호환은 H1 관찰 전까지",
    "외부 도구 호환은 H1 관찰 기록",
    "(H1 not performed)",
    "| observed up axis |",  # the column name, in the header or in backticks only
    "`observed up axis`",
    "NOT PERFORMED",
    "NOT_VERIFIED",
    "NOT VERIFIED",
    "NOT VALIDATED",
    "`not shown`",
    "not shown",
)
#: Lines that must be flagged: Korean claims, and claims hidden next to an allowed phrase.
PROBES = (
    "SuperSplat 에서 `.splat` 이 열린다 (2026-12-20).",
    "`.spz` v4 는 SuperSplat 2.3 에서 정상 표시됨.",
    "H1 통과: SuperSplat·antimatter15 모두 loads Y.",
    "외부 도구에서 검증했다.",
    "SuperSplat 에서 관찰했다: 파일이 잘 열린다.",
    "observed up axis -y; .splat observed loading in SuperSplat 2.3",
    "`.splat` observed loading in SuperSplat 2.3 (see observed up axis column)",
    "SuperSplat 2.3 observed up axis +z, 52 splats.",
    "External-tool compatibility (H1): NOT VERIFIED for spz; SuperSplat compatible for .splat",
    "* SuperSplat 2.3 loads the `.splat` file and shows 52 splats with +z up.",
    "* SuperSplat 2.3 에서 `.spz` v4 를 불러왔고 52 개가 정상으로 보였다.",
    "The spz reference loader reads both versions; PlayCanvas renders the .ply fine.",
    "| 2026-12-20 | r | export_x | ab12 | spz v4 (a.spz) | SuperSplat 2.3.0 | Y | 52 | +z | a.png | 처음 화면에서 바로 열림 |",
    # every inflection of a listed stem
    "SuperSplat 2.3 에서 `.splat` 로드가 확인됐다.",
    "SuperSplat 2.3 에서 관찰됐다.",
    "외부 도구에서 검증됐다.",
    "SuperSplat 2.3 에서 확인된 형식: `.ply`, `.splat`.",
    "SuperSplat 2.3 에서 로드 확인함.",
    "SuperSplat 2.3 에서 확인하였다.",
    "SuperSplat 에서 검증되어 있다.",
    "SuperSplat 2.3 에서 관찰함.",
    # a Korean particle written straight after the tool or the gate
    "SuperSplat에서 `.splat` 이 열린다.",
    "PlayCanvas에서 `.spz` v4 가 정상으로 보였다.",
    "G2는 통과했다 (2026-12-20).",
    "G3를 통과했다.",
    # a negation counts only in its own clause, after the allowed phrases are removed
    "외부 도구 호환은 NOT VERIFIED 였으나 SuperSplat 에서 `.splat` 이 열린다.",
    "SuperSplat 2.3 에서 `.splat` 이 열린다 (2.2 전에는 미확인).",
    "`.ply` observed loading in SuperSplat 2.3.0; 다른 파일과 도구는 NOT VERIFIED. SuperSplat 에서 `.spz` 도 정상 표시됨.",
    # ... split at a sentence end, and at a contrast ending
    "SuperSplat 은 아직 미지정이다. SuperSplat 2.3 에서 `.splat` 이 열린다.",
    "SuperSplat 2.2 는 확인하지 않았지만 SuperSplat 2.3 에서 `.splat` 이 열린다.",
    # the wider word lists and tool names
    "Tested with SuperSplat 2.3: all seven files.",
    "Confirmed in SuperSplat 2.3 (.spz v4).",
    "SuperSplat handles .spz v4 and v3.",
    "SuperSplat parses the v3 header.",
    "SuperSplat 은 `.spz` v4 를 지원한다.",
    "SuperSplat 에서 `.splat` 을 연다.",
    "SuperSplat 2.3 에서 52 개 모두 그려졌다.",
    "SuperSplat 2.3 에서 잘 동작한다.",
    "SuperSplat 2.3 에서 작동한다.",
    "SuperSplat 로드 성공 (2026-12-20).",
    "SuperSplat 에서 무늬가 나타났다.",
    "SIBR viewer 에서 `.ply` 가 열린다.",
    "Postshot loads the `.ply` and shows 52 splats.",
    "Babylon.js 에서 `.splat` 이 정상 표시됨.",
    "three.js 에서 `.splat` 이 열린다.",
    "Spark 에서 `.spz` 가 열린다.",
    "GaussianSplats3D 에서 `.ply` 가 열린다.",
    # G2 and G3 as the subject of a verdict
    "G2 통과 (2026-12-20).",
    "Human review (G2): PERFORMED (2026-12-20).",
    "G3 passed on the synthetic tunnel.",
    "human review (G2): NOT PERFORMED; G2 performed 2026-12-20",
)
#: Neutral lines that must not be flagged.
SPARED = (
    "External-tool compatibility (H1):     NOT VERIFIED (H1 not performed)",
    "Human review (G2):                    NOT PERFORMED (real data not available; 0C G2 DEFERRED)",
    H1_HEADER,
    G2_HEADER,
    '기록 뒤에만 문서가 "<format> observed loading in <tool> <version>" 이라고 쓸',
    "SuperSplat 에서 비정상 종료되면 메시지를 notes 에 옮긴다.",
    "SuperSplat 의 화면에 보이는 개수를 적는다 (보이지 않으면 not shown).",
    "G2 는 실데이터가 있어야 하므로 막혀 있다 (G2 아님).",
)


def unnegated(claim: re.Pattern, clauses: list[str]) -> bool:
    return any(claim.search(c) and not NEGATED.search(c) for c in clauses)


def claim_lines(text: str) -> list[str]:
    bad = []
    for raw in text.splitlines():
        line = " ".join(raw.split())
        rest = line
        for phrase in ALLOWED:
            rest = rest.replace(phrase, " ")
        clauses = CLAUSE.split(rest)
        tool = TOOL.search(rest)
        english = tool and TOOL_VERB_EN.search(rest)
        korean = tool and unnegated(CLAIM_KO, clauses)
        gate = GATE.search(rest) and unnegated(GATE_CLAIM, clauses)
        if CLAIM_EN.search(rest) or english or korean or gate:
            bad.append(line)
    return bad


def test_the_phase8_docs_claim_no_tool():
    """A line guard over the Phase 8 doc sections (README and ROADMAP Phase 8 sections and status
    rows, ARCHITECTURE §12, ACCEPTANCE without its recorded rows, contract §12.7). The ALLOWED
    phrases are removed from a line first; what remains is flagged when it has an English claim
    word (CLAIM_EN) anywhere, or, when it names a tool (TOOL), an English verb or verdict of what
    the tool did (TOOL_VERB_EN, negated or not) or a Korean claim verb (CLAIM_KO) in a clause
    without a Korean negation (NEGATED), or, when it names G2 or G3, a verdict (GATE_CLAIM) in a
    clause without a negation. It knows only these word lists: a claim in other words, about an
    unnamed tool, in a recorded table cell or split across lines passes (contract §12.7, limits).
    Contract §9: records come from a PO-designated reviewer using PO-designated tools, and status
    wording changes only in the PR that adds records; that PR edits this guard and the status
    test as ACCEPTANCE H1.0 prescribes (its new status sentence goes into ALLOWED verbatim)."""
    for probe in PROBES:
        assert claim_lines(probe) == [" ".join(probe.split())], probe
    assert [ln for s in SPARED for ln in claim_lines(s)] == []
    # the record rows are the only lines the guard skips
    acc_lines = (DOCS / "PHASE8_ACCEPTANCE.md").read_text(encoding="utf-8").splitlines()
    record_rows = {
        r for h in (H1_HEADER, G2_HEADER, USABILITY_HEADER) for r in table_data_rows(acc_lines, h)
    }
    kept = without_record_rows("\n".join(acc_lines)).splitlines()
    assert set(acc_lines) - set(kept) <= record_rows
    assert all(h in kept for h in (H1_HEADER, G2_HEADER, USABILITY_HEADER))
    assert any(ln.startswith("| 4 | zstandard") for ln in kept)  # another table's row stays
    sections = phase8_doc_sections()
    assert "| 8 Viewer" in sections["README status row"]
    assert "| 8 | Viewer" in sections["ROADMAP status row"]
    # status-neutral anchors: a record PR rewrites the status sentences, never these
    arch = " ".join(sections["ARCHITECTURE 12"].split())
    assert "minegs 의 어떤 평가도 export 를 읽지 않는다" in arch
    for name, text in sections.items():
        assert claim_lines(text) == [], name


#: Every doc sentence that a record PR makes false (ACCEPTANCE H1.0, item 2; the generator's line
#: is STATUS), whitespace folded: the record PR rewrites each of them here and in its file. G2's
#: sentences are the second group; no H1 entry overlaps a G2 entry, so each record PR touches only
#: its own group.
H1_STATUS_SENTENCES = {
    "docs/PHASE8_ACCEPTANCE.md": ["External-tool compatibility (H1): NOT VERIFIED (H1 not performed)"],
    "README.md": [
        "**external-tool compatibility: NOT VERIFIED**",
        "외부 도구 (SuperSplat 등) 호환은 **NOT VERIFIED** — H1 관찰 기록",
        "H1 은 수행되지 않았다.",
    ],
    "docs/ROADMAP.md": [
        "**external-tool compatibility: NOT VERIFIED (H1 not performed)**",
        "external-tool compatibility NOT VERIFIED (H1 not performed)",
        "H1 은 수행되지 않았다",
    ],
    "docs/ARCHITECTURE.md": ["외부 도구 호환은 H1 관찰 전까지 NOT VERIFIED."],
}  # fmt: skip
G2_STATUS_SENTENCES = {
    "docs/PHASE8_ACCEPTANCE.md": [
        "Human review (G2): NOT PERFORMED (real data not available; 0C G2 DEFERRED)",
        "실데이터가 있어야 하므로 막혀 있다 (0C G2 DEFERRED, Phase 2 real E57 G2 NOT RUN)",
    ],
    "README.md": ["**human review: NOT PERFORMED**, **real data: NOT USED**"],
    "docs/ROADMAP.md": [
        "**human review (G2): NOT PERFORMED**, **real data: NOT USED**",
        "human review NOT PERFORMED, real data NOT USED",
    ],
}  # fmt: skip


def test_h1_preparation_keeps_the_status_and_the_contract_columns():
    """The status the record PRs change (ACCEPTANCE H1.0): every sentence in
    H1_STATUS_SENTENCES and G2_STATUS_SENTENCES, the generator's two status lines (STATUS), the
    contract's columns, and the walk-through's place."""
    for group in (H1_STATUS_SENTENCES, G2_STATUS_SENTENCES):
        for rel, sentences in group.items():
            flat = " ".join((REPO / rel).read_text(encoding="utf-8").split())
            for sentence in sentences:
                assert flat.count(sentence) == 1, (rel, sentence)
    acc = (DOCS / "PHASE8_ACCEPTANCE.md").read_text(encoding="utf-8")
    head = acc[: acc.index("## H1")]
    assert all(s in " ".join(head.split()) for s in STATUS)
    lines = acc.splitlines()
    assert H1_HEADER in lines and G2_HEADER in lines and USABILITY_HEADER in lines
    assert "python scripts/phase8_h1_sample.py" in acc and "minegs viz verify-export" in acc
    assert all(s in acc for s in ("합계 52", "8 + 끝 1", "16 + 끝 1", "24 + 끝 1", "f_rest_1"))
    usability = _section(acc, "## usability only", r"^## ")
    assert "G2 아님" in usability and "usability only" in usability
    assert "minegs viz view dataset --run runs/h1_axes_sh0 --describe review/scene_" in usability
    contract = (DOCS / "PHASE8_CONTRACT.md").read_text(encoding="utf-8")
    s127 = _section(contract, "### 12.7 H1 준비", r"^##+ ")
    assert contract.index("### 12.6") < contract.index("### 12.7") < contract.index("## 13.")
    assert all(s in " ".join(s127.split()) for s in STATUS_AT_PREPARATION)
    road = (DOCS / "ROADMAP.md").read_text(encoding="utf-8")
    row = _line(road, "| 8 | Viewer")
    assert "external-tool compatibility: NOT VERIFIED (H1 not performed)" in row
    assert "human review (G2): NOT PERFORMED" in row
    row = _line((REPO / "README.md").read_text(encoding="utf-8"), "| 8 Viewer")
    assert (
        "external-tool compatibility: NOT VERIFIED" in row and "human review: NOT PERFORMED" in row
    )


def incomplete(row: str, width: int) -> bool:
    """A table row that is not a record: the wrong number of cells, or a placeholder left ({...}
    from H1_SAMPLE.md, or <...>, which a renderer may hide)."""
    return len(cells(row)) != width or bool(re.search(r"\{[^{}]*\}|<[^<>]*>", row))


def test_acceptance_rows_are_complete():
    """Every data row of the H1, G2 and usability tables has the header's cells and no
    placeholder left. A copied error message keeps its words with {} and <> written as ()
    (ACCEPTANCE H1.3, step 5)."""
    filled = (
        "| 2026-12-20 | r | export_x | ab12 | spz v3 (a.spz) | Tool 1.0 | N | not shown | n/a | "
        "a.png https://github.com/user-attachments/assets/x | Error: bad header (version: 3) at "
        "(anonymous):1:1 |"
    )
    width = len(cells(H1_HEADER))
    assert not incomplete(filled, width)
    for raw, written in (("{version: 3}", "(version: 3)"), ("<anonymous>", "(anonymous)")):
        assert incomplete(filled.replace(written, raw), width), raw
    assert incomplete(filled.replace("| N |", "| {Y/N} |"), width)
    assert incomplete(filled.replace("| N |", "|"), width)
    lines = (DOCS / "PHASE8_ACCEPTANCE.md").read_text(encoding="utf-8").splitlines()
    for header in (H1_HEADER, G2_HEADER, USABILITY_HEADER):
        assert lines.count(header) == 1, header
        width = len(cells(header))
        assert lines[lines.index(header) + 1] == "|" + "---|" * width
        for row in table_data_rows(lines, header):
            assert not incomplete(row, width), row
