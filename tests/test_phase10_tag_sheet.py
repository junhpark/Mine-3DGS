"""``minegs site tag-sheet`` (docs/PHASE10_CONTRACT.md §6.3, §7.1, P10-3, P10-31, AD-16, D8, AC-12;
P10-T7, P10-T9, P10-T12 sheet part, P10-T117–T124 for ``sheet_``).

The SVG is read back as a printer would: its cells are compared with ``generateImageMarker``,
drawn at 0/90/180/270° and detected with cv2.aruco, and each corner label must be nearest to the
corner OpenCV numbers the same (an AprilRobotics-numbered sheet, 180° off, fails). Every CLI run
asserts its exit code and that no traceback was printed (P10-T124).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import textwrap
import types
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest
import typer
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.publish import publish_set as real_publish_set
from minegs.site.guard import minegs_strings
from minegs.site.records import TagSheetRecord, load_tag_sheet
from minegs.tags import sheet as sheet_mod
from minegs.tags.detector import ArucoBackend, detect_image
from minegs.tags.sheet import MEASURE_NOTE, write_tag_sheet
from minegs.viz.wording import ranking_violations
from typer.testing import CliRunner

import phase10_scene as ps

REPO = Path(__file__).resolve().parents[1]
SVG = "{http://www.w3.org/2000/svg}"


@pytest.fixture(scope="module")
def cv2():
    from minegs.tags.cv2gate import require_cv2

    return require_cv2()


def _runner() -> CliRunner:
    try:
        return CliRunner(mix_stderr=False)
    except TypeError:
        return CliRunner()


def run(*argv):
    res = _runner().invoke(app, [str(a) for a in argv], env={"COLUMNS": "400"})
    err = res.stderr if res.stderr_bytes is not None else ""
    assert "Traceback" not in res.output and "Traceback" not in err, res.output + err
    assert res.exit_code != 1, res.output + err
    return res, " ".join((res.output + err).split())


def sheet_cli(out_root: Path, *args: str, code: int = 0) -> str:
    res, text = run("site", "tag-sheet", "--family", "tag36h11", "--out-root", out_root, *args)
    assert res.exit_code == code, text
    return text


def only_set(out_root: Path) -> Path:
    sets = sorted(out_root.glob("sheet_*"))
    assert len(sets) == 1, sets
    return sets[0]


def parse_page(data: bytes) -> dict:
    """The parts of one page: cells (8 × 8, True black), geometry in mm, label anchors."""
    root = ET.fromstring(data)
    assert root.tag == f"{SVG}svg"
    w, h = (float(root.get(k).removesuffix("mm")) for k in ("width", "height"))
    assert root.get("width").endswith("mm") and root.get("viewBox") == f"0 0 {_n(w)} {_n(h)}"
    by_id = {el.get("id"): el for el in root.iter() if el.get("id")}
    quiet = {k: float(by_id["quiet-zone"].get(k)) for k in ("x", "y", "width", "height")}
    runs = re.findall(
        r"M([-\d.]+) ([-\d.]+)h([\d.]+)v([\d.]+)h(-[\d.]+)z", by_id["tag-cells"].get("d")
    )
    assert runs and "".join(f"M{a} {b}h{c}v{d}h{e}z" for a, b, c, d, e in runs) == by_id[
        "tag-cells"
    ].get("d")
    cell = float(runs[0][2])
    xs = [float(r[0]) for r in runs]
    ys = [float(r[1]) for r in runs]
    x0, y0 = min(xs), min(ys)
    cells = np.zeros((8, 8), bool)
    for x, y, c, d, e in runs:
        assert float(c) == float(d) == -float(e) == cell
        col, row = round((float(x) - x0) / cell), round((float(y) - y0) / cell)
        assert abs((float(x) - x0) / cell - col) < 1e-6 and abs((float(y) - y0) / cell - row) < 1e-6
        cells[row, col] = True
    labels = {
        k.removeprefix("label-"): (float(el.get("x")), float(el.get("y")), el.text)
        for k, el in by_id.items()
        if k.startswith("label-")
    }
    bar = {k: float(by_id["scale-bar"].get(k)) for k in ("x", "y", "width", "height")}
    return {
        "page": (w, h),
        "cells": cells,
        "cell": cell,
        "tag": (x0, y0),
        "quiet": quiet,
        "labels": labels,
        "bar": bar,
        "text": data.decode("utf-8"),
    }


def _n(v: float) -> str:
    return f"{v:.4f}".rstrip("0").rstrip(".")


def _rot_point(x: float, y: float, size: float, k: int) -> tuple[float, float]:
    """Where continuous point (x, y) of a square image of *size* px lands after np.rot90(·, k)."""
    for _ in range(k % 4):
        x, y = y, size - x
    return x, y


# ---------------------------------------------------------------- P10-T7


def test_t7_svg_cells_equal_generate_image_marker_and_corner_labels_follow_opencv(cv2, tmp_path):
    """P10-T7: the SVG's cells are ``generateImageMarker``'s; drawn at 0/90/180/270° and detected,
    each label T<n>.c<i> is nearest the corner OpenCV calls c<i> (AprilRobotics' numbering is 180°
    off and fails); the white quiet zone is ≥ 2 cells and holds nothing but the tag; labels and the
    100 mm bar are outside it; ``notes`` carry the AD-16 note for 186·314·487·548 and the AC-12
    sentence."""
    ids = [0, 5, 186, 314, 487, 548]
    sheet_cli(tmp_path / "out", "--ids", "0,5,186,314,487,548", "--side-mm", "120", "--page", "A4")
    d = only_set(tmp_path / "out")
    rec = load_tag_sheet(d).record
    assert rec.ids == [f"T{n}" for n in ids] and rec.quiet_zone_cells == 2
    assert rec.labels_outside_margin is True and rec.scale_bar_mm == 100
    assert rec.notes[0] == MEASURE_NOTE
    assert any(
        all(str(n) in note for n in (186, 314, 487, 548)) and "인쇄 비권장" in note
        for note in rec.notes
    )
    backend = ArucoBackend(cv2)
    for page, n in zip(rec.pages, ids, strict=True):
        assert page.ids == [f"T{n}"]
        p = parse_page((d / page.file).read_bytes())
        assert p["page"] == (210.0, 297.0)
        assert np.array_equal(p["cells"], ps.marker_cells(cv2, n))
        c = p["cell"]
        assert c * 8 == pytest.approx(120.0)  # --side-mm is the black outer side
        q, (tx, ty) = p["quiet"], p["tag"]
        margins = (
            (tx - q["x"]) / c,
            (ty - q["y"]) / c,
            (q["x"] + q["width"] - tx - 8 * c) / c,
            (q["y"] + q["height"] - ty - 8 * c) / c,
        )
        assert all(m >= 2 - 1e-9 for m in margins), margins
        for name, (x, y, _text) in p["labels"].items():
            inside = q["x"] <= x <= q["x"] + q["width"] and q["y"] <= y <= q["y"] + q["height"]
            assert not inside, name
        bar = p["bar"]
        assert bar["width"] == 100 and bar["y"] > q["y"] + q["height"]
        assert p["labels"]["scale-bar"][2] == "100 mm"
        assert [p["labels"][f"c{i}"][2] for i in range(4)] == [f"T{n}.c{i}" for i in range(4)]
        # raster: the quiet-zone square and a grey surround, 10 px per cell
        ppc, pad = 10, 3
        size = (12 + 2 * pad) * ppc
        img = np.full((size, size), 128, np.uint8)
        off = (pad * ppc, pad * ppc)
        img[off[1] : off[1] + 12 * ppc, off[0] : off[0] + 12 * ppc] = 255
        for r in range(8):
            for k in range(8):
                if p["cells"][r, k]:
                    y = off[1] + (2 + r) * ppc
                    x = off[0] + (2 + k) * ppc
                    img[y : y + ppc, x : x + ppc] = 0
        anchors = {
            i: ((p["labels"][f"c{i}"][0] - q["x"]) / c * ppc + off[0],
                (p["labels"][f"c{i}"][1] - q["y"]) / c * ppc + off[1])
            for i in range(4)
        }  # fmt: skip
        for k in range(4):
            rot = np.ascontiguousarray(np.rot90(img, k))
            normal, _others, _mirrored = detect_image(backend, rot)
            assert [qd.marker_id for qd in normal] == [n], (n, k)
            corners = np.asarray(normal[0].corners) + 0.5
            for i, (ax, ay) in anchors.items():
                rx, ry = _rot_point(ax, ay, size, k)
                nearest = int(np.argmin(np.linalg.norm(corners - [rx, ry], axis=1)))
                assert nearest == i, (n, k, i, nearest)


def test_t7_notes_without_the_weak_ids_hold_only_the_ac12_sentence(cv2, tmp_path):
    sheet_cli(tmp_path / "out", "--ids", "0-2", "--side-mm", "100")
    rec = load_tag_sheet(only_set(tmp_path / "out")).record
    assert rec.notes == [MEASURE_NOTE]
    assert [p.file for p in rec.pages] == ["page_1.svg", "page_2.svg", "page_3.svg"]


def test_t7_168_mm_needs_a3(cv2, tmp_path):
    """P10-T7 optional addition (P10-31): with 2 white cells the A4 black side is at most 140 mm,
    so ``--side-mm 168 --page A4`` is exit 2 and ``--page A3`` exit 0; A3 holds at most 198 mm."""
    text = sheet_cli(tmp_path / "a4", "--ids", "0", "--side-mm", "168", "--page", "A4", code=2)
    assert "does not fit --page A4" in text and "largest black side on A4 is 140 mm" in text
    assert not (tmp_path / "a4").exists()
    sheet_cli(tmp_path / "a3", "--ids", "0", "--side-mm", "168", "--page", "A3")
    assert load_tag_sheet(only_set(tmp_path / "a3")).record.page == "A3"
    sheet_cli(tmp_path / "a4ok", "--ids", "0", "--side-mm", "140", "--page", "A4")
    sheet_cli(tmp_path / "a4no", "--ids", "0", "--side-mm", "140.1", "--page", "A4", code=2)
    sheet_cli(tmp_path / "a3ok", "--ids", "0", "--side-mm", "198", "--page", "A3")
    text = sheet_cli(tmp_path / "a3no", "--ids", "0", "--side-mm", "198.1", "--page", "A3", code=2)
    assert "largest black side on A3 is 198 mm" in text


def test_page_left_out_is_a_page_sized_to_the_tag(cv2, tmp_path):
    """§7.1's example ``--side-mm 200`` (no page holds it with 2 white cells): without ``--page``
    the page is sized to the tag and recorded as ``fit`` (M1a reading, PQ2)."""
    sheet_cli(tmp_path / "out", "--ids", "0-13", "--side-mm", "200")
    d = only_set(tmp_path / "out")
    rec = load_tag_sheet(d).record
    assert rec.page == "fit" and rec.side_mm == 200.0 and len(rec.pages) == 14
    p = parse_page((d / "page_1.svg").read_bytes())
    assert p["page"][0] >= p["quiet"]["width"] == pytest.approx(300.0)
    assert p["bar"]["y"] + p["bar"]["height"] < p["page"][1]


# ---------------------------------------------------------------- P10-T12, T9, T124


@pytest.mark.parametrize(
    "args, fragment",
    [
        (("--ids", "0-600", "--side-mm", "100"), "ids 587–600 outside the tag36h11 dictionary"),
        (("--ids", "587", "--side-mm", "100"), "id 587 outside"),
        (("--ids", "0-3,2", "--side-mm", "100"), "id 2 named twice"),
        (("--ids", "0", "--side-mm", "168", "--page", "A4"), "does not fit --page A4"),
        (("--ids", "0", "--side-mm", "0"), "positive length"),
        (("--ids", "0", "--side-mm", "-5"), "positive length"),
        (("--ids", "0", "--side-mm", "nan"), "positive length"),
        (("--ids", "0", "--side-mm", "inf"), "positive length"),
        (("--ids", "0", "--side-mm", "100", "--page", "A5"), "A4 or A3"),
        (("--ids", "0", "--side-mm", "100", "--page", "a4"), "A4 or A3"),
        (("--ids", "x", "--side-mm", "100"), "is not an id or a range"),
    ],
)
def test_t12_tag_sheet_refuses_ids_0_600_duplicates_and_small_pages(cv2, tmp_path, args, fragment):
    """P10-T12 (sheet part) and P10-T124: ids outside 0–586 (checked before OpenCV, whose
    ``generateImageMarker(587)`` raises), an id twice, a page too small, a side that is not a
    positive finite length and an unknown page are exit 2 naming the problem, nothing written."""
    text = sheet_cli(tmp_path / "out", *args, code=2)
    assert fragment in text
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("family", ["tag16h5", "tagStandard41h12"])
def test_tag_sheet_prints_tag36h11_only(tmp_path, monkeypatch, family):
    """TH6 / P10-31: the sheet is tag36h11 only (checked before OpenCV is needed)."""
    monkeypatch.setitem(sys.modules, "cv2", None)
    res, text = run(
        "site", "tag-sheet", "--family", family, "--ids", "0", "--side-mm", "100",
        "--out-root", tmp_path / "out",
    )  # fmt: skip
    assert res.exit_code == 2 and "P10-31" in text and "S4" not in text, text


def test_t9_tag_sheet_without_cv2_is_exit_4(tmp_path, monkeypatch):
    """P10-T9 (sheet): no OpenCV, or a version outside 4.11, is exit 4 naming ``minegs[tags]``."""
    fake = types.ModuleType("cv2")
    fake.__version__ = "5.1.0"
    fake.aruco = types.SimpleNamespace()
    for mod in (None, fake):
        monkeypatch.setitem(sys.modules, "cv2", mod)
        text = sheet_cli(tmp_path / "out", "--ids", "0-3", "--side-mm", "100", code=4)
        assert "pip install 'minegs[tags]'" in text
        assert not (tmp_path / "out").exists()


# ---------------------------------------------------------------- P10-T117 … T123 for sheet_


def test_tag_sheet_outputs_pass_ranking_and_write_once(cv2, tmp_path):
    """P10-T117 (sheet_): the same sheet again is exit 2 "already computed at <dir>", the record
    and pages unchanged (bytes and mtime); an existing empty ``sheet_<id>/`` is refused too and
    left as it is. P10-T120/T122/T123: the record, the SVG text and the console pass AD-25; no
    NaN token; every null has a reason; the contract block is the §6.0 one; no G2 or PASS."""
    out = tmp_path / "out"
    text = sheet_cli(out, "--ids", "0-2", "--side-mm", "120", "--page", "A4")
    assert ranking_violations([text]) == []
    d = only_set(out)
    files = sorted(d.iterdir())
    before = {f.name: (f.read_bytes(), f.stat().st_mtime_ns) for f in files}
    assert [f.name for f in files] == ["page_1.svg", "page_2.svg", "page_3.svg", "tag_sheet.json"]
    again = sheet_cli(out, "--ids", "0-2", "--side-mm", "120", "--page", "A4", code=2)
    assert "already computed at" in again and str(d) in again
    assert {f.name: (f.read_bytes(), f.stat().st_mtime_ns) for f in sorted(d.iterdir())} == before

    for f in files:
        raw = f.read_text(encoding="utf-8")
        assert not re.search(r"\b(NaN|Infinity)\b", raw)
        assert not ("G2" in raw and "PASS" in raw) and "maturity" not in raw
        if f.suffix == ".svg":
            assert ranking_violations([raw]) == []
    data = json.loads((d / "tag_sheet.json").read_text(encoding="utf-8"))
    assert data["contract"] == {
        "document": "docs/PHASE10_CONTRACT.md",
        "thresholds_id": "phase10-m0",
    }
    assert ranking_violations(minegs_strings(data, TagSheetRecord.VERBATIM_KEYS)) == []
    assert data["inputs"] == [] and "null_reasons" not in json.dumps(data)
    assert data["members"] == [{"name": p["file"], "sha256": p["sha256"]} for p in data["pages"]]
    assert data["cv2_version"] == data["provenance"]["cv2"]

    out2 = tmp_path / "out2"
    sheet_cli(out2, "--ids", "4", "--side-mm", "120")
    d2 = only_set(out2)
    for f in d2.iterdir():
        f.unlink()
    text = sheet_cli(out2, "--ids", "4", "--side-mm", "120", code=2)
    assert "already computed at" in text and "incomplete (미완료)" in text
    assert d2.is_dir() and list(d2.iterdir()) == []


def test_t118_an_exception_after_a_page_leaves_nothing(cv2, tmp_path, monkeypatch):
    """P10-T118 (a) for sheet_: an exception after the first page was published removes that
    page, the set directory and the out-root the call made; no record."""

    def failing(*a, **kw):
        def boom(name):
            raise RuntimeError(f"injected after {name}")

        return real_publish_set(*a, **kw, _after_member=boom)

    monkeypatch.setattr(sheet_mod, "publish_set", failing)
    with pytest.raises(RuntimeError, match=re.escape("injected after page_1.svg")):
        write_tag_sheet(tmp_path / "deep" / "out", family="tag36h11", ids=[0, 1], side_mm=100)
    assert not (tmp_path / "deep").exists()


def test_t118_a_killed_run_leaves_an_incomplete_sheet_that_is_named_not_deleted(cv2, tmp_path):
    """P10-T118 (b) for sheet_: a process killed after the first page leaves ``sheet_<id>/``
    with that page and no record; the consumer reports 미완료, the CLI rerun is refused naming
    the leftover, and nothing deletes it."""
    out = tmp_path / "out"
    child = textwrap.dedent(
        f"""
        import os
        from minegs.core.publish import publish_set
        from minegs.tags import sheet as m

        def dying(*a, **kw):
            return publish_set(*a, **kw, _after_member=lambda name: os._exit(9))

        m.publish_set = dying
        m.write_tag_sheet({str(out)!r}, family="tag36h11", ids=[0, 1], side_mm=100.0)
        """
    )
    proc = subprocess.run(
        [sys.executable, "-c", child],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join(filter(None, [str(REPO), os.environ.get("PYTHONPATH")])),
        },
        check=False,
    )
    assert proc.returncode == 9, proc.stdout + proc.stderr
    (left,) = list(out.glob("sheet_*"))
    assert [p.name for p in left.iterdir()] == ["page_1.svg"]
    with pytest.raises(ContractError, match="미완료"):
        load_tag_sheet(left)
    text = sheet_cli(out, "--ids", "0-1", "--side-mm", "100", code=2)
    assert "incomplete (미완료)" in text and str(left) in text
    assert [p.name for p in left.iterdir()] == ["page_1.svg"]


# ---------------------------------------------------------------- CLI surface


def test_tag_sheet_options_and_help():
    """§7.1: the options of ``site tag-sheet`` are exactly its five (no --overwrite, --no-hash,
    --diagnostic or threshold option); its help passes AD-25 and ``site --help`` lists it."""
    cmd = typer.main.get_command(app).commands["site"].commands["tag-sheet"]
    assert sorted(p.name for p in cmd.params) == ["family", "ids", "out_root", "page", "side_mm"]
    for argv in (("site", "--help"), ("site", "tag-sheet", "--help")):
        res, text = run(*argv)
        assert res.exit_code == 0 and ranking_violations([res.output]) == [], text
    assert "tag-sheet" in run("site", "--help")[0].output
