"""``minegs site tag-sheet``: the printing originals of the tags (docs/PHASE10_CONTRACT.md §6.3, §7.1,
P10-3, P10-31, AD-16, D8, AC-12, P10-T7, P10-T12).

One SVG page per tag (no PDF dependency, D8), in millimetres (``width="…mm"`` with a matching
``viewBox``, so 1 user unit = 1 mm):

* the pattern is ``cv2.aruco.generateImageMarker(dict, id, 8, borderBits=1)``: 8 × 8 cells, the
  6 × 6 data cells inside a one-cell black border; ``--side-mm`` is the black outer side (AC-12:
  the side measured on the print goes to ``tags.side_m``). The black cells are one ``<path>``;
* a white quiet zone of 2 cells on every side (``<rect id="quiet-zone">``, 1.5 × the black
  side), with nothing else drawn inside it (§2.4 #12);
* corner labels ``T<n>.c0`` … ``T<n>.c3`` outside the quiet zone, at the corners of the pattern
  in cv2.aruco order (c0 the pattern's top-left, then clockwise; AprilRobotics' PNGs are this
  pattern turned 180°, so their corners are not the numbering, §2.4 #6), c0 and c1 above, c3
  and c2 below; the id above them; a 100 mm scale bar below.

Page (M1a reading, PO 확인 PQ2): ``--page A4`` (210 × 297 mm) and ``A3`` (297 × 420 mm) portrait
hold the quiet-zone square edge to edge across the width, so the largest black side is 140 mm
on A4 and 198 mm on A3; a tag that does not fit is refused (exit 2). Without ``--page`` the
page is sized to the tag (recorded ``page: "fit"``).

``tag_sheet.json`` names every page; ``notes`` hold the fixed AC-12 sentence (Q4) and, when the
ids include 186, 314, 487 or 548, the AD-16 note that their mirror image is 1 bit from
themselves. Ids outside the dictionary and duplicates are refused before OpenCV is asked.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.publish import Published, publish_set, refuse_existing
from minegs.site import ids as site_ids
from minegs.site.guard import require_clean
from minegs.site.records import TagSheetRecord, current_provenance, record_bytes
from minegs.tags.detector import DICTIONARY
from minegs.tags.idlist import require_family, require_ids

RECORD_FILE = TagSheetRecord.RECORD_FILE
PREFIX = TagSheetRecord.PREFIX
#: Cells across the pattern (6 data + 2 border) and of white quiet zone on each side.
PATTERN_CELLS = 8
QUIET_ZONE_CELLS = 2
SCALE_BAR_MM = 100
#: Portrait page sizes (width, height) in mm.
PAGES: dict[str, tuple[float, float]] = {"A4": (210.0, 297.0), "A3": (297.0, 420.0)}
#: Bands around the quiet-zone square, in mm: above (id and c0/c1), below (c3/c2), scale bar.
TOP_BAND_MM = 22.0
BOTTOM_BAND_MM = 12.0
BAR_BAND_MM = 20.0
BAR_HEIGHT_MM = 4.0
#: ids whose mirror code is 4 bits from their own (AD-16): one more bit error reads them mirrored.
MIRROR_MARGIN_ONE_BIT: tuple[int, ...] = (186, 314, 487, 548)
#: Q4 (a): the fixed note of every sheet.
MEASURE_NOTE = "인쇄한 검은 테두리 한 변과 100 mm 막대를 자로 재서 site.yaml 에 적는다"

TEMPLATES: dict[str, str] = {
    "wrote": "site tag-sheet: wrote {directory}",
    "layout": (
        "  {n_pages} page(s), page {page}: black side {side_mm} mm, white quiet zone "
        "{quiet} cells ({quiet_mm} mm) on every side, scale bar {bar} mm"
    ),
    "page": "  {file}: {tags}",
    "note": "  note: {note}",
}


def _line(key: str, **values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], "site tag-sheet console")
    return template.format(**values)


def _num(v: float) -> str:
    """A coordinate in mm for the SVG: at most 4 decimals, no trailing zeros."""
    text = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


@dataclass(frozen=True)
class Layout:
    """Where everything of one page goes (mm)."""

    page: str
    width: float
    height: float
    side: float
    cell: float
    quiet_x: float  # left of the quiet-zone square
    quiet_y: float  # top of the quiet-zone square
    quiet: float  # its side

    @property
    def tag_x(self) -> float:
        return self.quiet_x + QUIET_ZONE_CELLS * self.cell

    @property
    def tag_y(self) -> float:
        return self.quiet_y + QUIET_ZONE_CELLS * self.cell


def layout(side_mm: float, page: str | None) -> Layout:
    """The page layout of one tag of black side *side_mm*; refused when the page is too small."""
    cell = side_mm / PATTERN_CELLS
    quiet = (PATTERN_CELLS + 2 * QUIET_ZONE_CELLS) * cell
    needed_w = max(quiet, SCALE_BAR_MM + 20.0)
    needed_h = TOP_BAND_MM + quiet + BOTTOM_BAND_MM + BAR_BAND_MM
    if page is None:
        name, width, height = "fit", needed_w + 20.0, needed_h + 20.0
    else:
        if page not in PAGES:
            raise ContractError(f"--page {page!r}: A4 or A3 (portrait), or leave it out")
        name = page
        width, height = PAGES[page]
        if quiet > width or needed_h > height:
            largest = (
                min(
                    width / (PATTERN_CELLS + 2 * QUIET_ZONE_CELLS),
                    (height - TOP_BAND_MM - BOTTOM_BAND_MM - BAR_BAND_MM)
                    / (PATTERN_CELLS + 2 * QUIET_ZONE_CELLS),
                )
                * PATTERN_CELLS
            )
            raise ContractError(
                f"--side-mm {_num(side_mm)} does not fit --page {page} ({_num(width)} × "
                f"{_num(height)} mm): the tag with its white quiet zone of {QUIET_ZONE_CELLS} cells "
                f"is {_num(quiet)} mm square and the page needs {_num(needed_h)} mm of height with "
                f"the labels and the {SCALE_BAR_MM} mm bar; the largest black side on {page} is "
                f"{_num(math.floor(largest * 10) / 10)} mm. Use a larger page, a smaller "
                "--side-mm, or leave --page out for a page sized to the tag"
            )
    top = (height - needed_h) / 2
    return Layout(
        page=name,
        width=width,
        height=height,
        side=side_mm,
        cell=cell,
        quiet_x=(width - quiet) / 2,
        quiet_y=top + TOP_BAND_MM,
        quiet=quiet,
    )


def pattern_cells(cv2: Any, marker_id: int) -> np.ndarray:
    """The 8 × 8 cells of ``generateImageMarker`` (``True`` = black), the printed pattern."""
    ar = cv2.aruco
    d = ar.getPredefinedDictionary(getattr(ar, DICTIONARY))
    img = ar.generateImageMarker(d, int(marker_id), PATTERN_CELLS, borderBits=1)
    img = np.asarray(img)
    if img.shape != (PATTERN_CELLS, PATTERN_CELLS):
        raise ContractError(
            f"cv2.aruco.generateImageMarker returned a {img.shape} pattern for id {marker_id}; "
            f"expected {PATTERN_CELLS} × {PATTERN_CELLS}"
        )
    return img == 0


def page_svg(tag: str, cells: np.ndarray, lay: Layout) -> bytes:
    """One page: quiet zone, the black cells as one path, labels, scale bar (UTF-8 bytes)."""
    c = lay.cell
    runs: list[str] = []
    for r in range(PATTERN_CELLS):
        for k in range(PATTERN_CELLS):
            if cells[r, k]:
                x = lay.tag_x + k * c
                y = lay.tag_y + r * c
                runs.append(f"M{_num(x)} {_num(y)}h{_num(c)}v{_num(c)}h{_num(-c)}z")
    left, right = lay.tag_x, lay.tag_x + PATTERN_CELLS * c
    above = lay.quiet_y - 3.0
    below = lay.quiet_y + lay.quiet + 7.0
    bar_x = (lay.width - SCALE_BAR_MM) / 2
    bar_y = lay.quiet_y + lay.quiet + BOTTOM_BAND_MM + 2.0
    font = 'font-family="DejaVu Sans, Arial, sans-serif"'
    labels = [
        ("c0", left, above, "start"),
        ("c1", right, above, "end"),
        ("c2", right, below, "end"),
        ("c3", left, below, "start"),
    ]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{_num(lay.width)}mm" '
            f'height="{_num(lay.height)}mm" viewBox="0 0 {_num(lay.width)} {_num(lay.height)}">'
        ),
        f'<rect id="page" x="0" y="0" width="{_num(lay.width)}" height="{_num(lay.height)}" '
        'fill="#ffffff"/>',
        f'<rect id="quiet-zone" x="{_num(lay.quiet_x)}" y="{_num(lay.quiet_y)}" '
        f'width="{_num(lay.quiet)}" height="{_num(lay.quiet)}" fill="#ffffff"/>',
        f'<path id="tag-cells" fill="#000000" d="{"".join(runs)}"/>',
        f'<text id="label-id" x="{_num(lay.width / 2)}" y="{_num(above - 7.0)}" {font} '
        f'font-size="7" text-anchor="middle">{tag} ({site_ids.TAG_FAMILY} id {tag[1:]})</text>',
    ]
    for name, x, y, anchor in labels:
        lines.append(
            f'<text id="label-{name}" x="{_num(x)}" y="{_num(y)}" {font} font-size="5" '
            f'text-anchor="{anchor}">{tag}.{name}</text>'
        )
    lines += [
        f'<rect id="scale-bar" x="{_num(bar_x)}" y="{_num(bar_y)}" width="{SCALE_BAR_MM}" '
        f'height="{_num(BAR_HEIGHT_MM)}" fill="#000000"/>',
        f'<text id="label-scale-bar" x="{_num(lay.width / 2)}" '
        f'y="{_num(bar_y + BAR_HEIGHT_MM + 6.0)}" {font} font-size="5" '
        f'text-anchor="middle">{SCALE_BAR_MM} mm</text>',
        "</svg>",
        "",
    ]
    text = "\n".join(lines)
    require_clean([text], "tag sheet SVG")
    return text.encode("utf-8")


def sheet_notes(tag_numbers: Sequence[int]) -> list[str]:
    notes = [MEASURE_NOTE]
    weak = [n for n in tag_numbers if n in MIRROR_MARGIN_ONE_BIT]
    if weak:
        notes.append(
            f"id {'·'.join(str(n) for n in weak)} 은 거울상 여유가 1 비트라 인쇄 비권장 "
            "(docs/PHASE10_CONTRACT.md AD-16)"
        )
    return notes


@dataclass(frozen=True)
class SheetResult:
    published: Published
    record: TagSheetRecord
    lines: list[str]


def _side(side_mm: object) -> float:
    if isinstance(side_mm, bool) or not isinstance(side_mm, (int, float)):
        raise ContractError(f"--side-mm {side_mm!r} is not a number of millimetres")
    v = float(side_mm)
    if not math.isfinite(v) or v <= 0:
        raise ContractError(f"--side-mm {side_mm!r}: the black side is a positive length in mm")
    return v


def write_tag_sheet(
    out_root: str | Path,
    *,
    family: str,
    ids: Sequence[int],
    side_mm: float,
    page: str | None = None,
) -> SheetResult:
    """Publish ``<out_root>/sheet_<id>/page_<k>.svg`` and ``tag_sheet.json`` (one tag per page)."""
    family = require_family(family)
    numbers = sorted(require_ids(ids))  # range and duplicates, before OpenCV
    side = _side(side_mm)
    lay = layout(side, page)

    from minegs.tags.cv2gate import require_cv2

    cv2 = require_cv2()
    provenance = current_provenance(cv2_version=str(cv2.__version__))
    tags = [f"T{n}" for n in numbers]
    parameters = {
        "family": family,
        "ids": tags,
        "side_mm": side,
        "page": lay.page,
        "quiet_zone_cells": QUIET_ZONE_CELLS,
        "scale_bar_mm": SCALE_BAR_MM,
        "cv2_version": provenance.cv2,
    }
    sheet_id = site_ids.output_id(PREFIX, [], parameters, provenance=provenance)
    refuse_existing(out_root, PREFIX, sheet_id, RECORD_FILE)

    members = [
        (f"page_{k}.svg", page_svg(tag, pattern_cells(cv2, n), lay))
        for k, (tag, n) in enumerate(zip(tags, numbers, strict=True), start=1)
    ]
    notes = sheet_notes(numbers)
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def make(published: list[tuple[str, str]], method: str) -> bytes:
        record = TagSheetRecord.model_validate(
            {
                "sheet_id": sheet_id,
                "created_at": created_at,
                "inputs": [],
                "members": [{"name": n, "sha256": s} for n, s in published],
                "publish_method": method,
                "provenance": provenance.model_dump(mode="json"),
                "family": family,
                "ids": tags,
                "side_mm": side,
                "page": lay.page,
                "cv2_version": provenance.cv2,
                "quiet_zone_cells": QUIET_ZONE_CELLS,
                "labels_outside_margin": True,
                "scale_bar_mm": SCALE_BAR_MM,
                "pages": [
                    {"file": n, "sha256": s, "ids": [tag]}
                    for (n, s), tag in zip(published, tags, strict=True)
                ],
                "notes": notes,
            }
        )
        return record_bytes(record)

    published = publish_set(out_root, PREFIX, sheet_id, members, RECORD_FILE, make)
    record = TagSheetRecord.model_validate_json((published.directory / RECORD_FILE).read_bytes())
    lines = [
        _line("wrote", directory=published.directory),
        _line(
            "layout",
            n_pages=len(record.pages),
            page=record.page,
            side_mm=_num(side),
            quiet=QUIET_ZONE_CELLS,
            quiet_mm=_num(QUIET_ZONE_CELLS * lay.cell),
            bar=SCALE_BAR_MM,
        ),
        *(_line("page", file=p.file, tags=", ".join(p.ids)) for p in record.pages),
        *(_line("note", note=n) for n in record.notes),
    ]
    return SheetResult(published, record, lines)


__all__ = [
    "MEASURE_NOTE",
    "MIRROR_MARGIN_ONE_BIT",
    "PAGES",
    "QUIET_ZONE_CELLS",
    "SCALE_BAR_MM",
    "Layout",
    "SheetResult",
    "layout",
    "page_svg",
    "pattern_cells",
    "sheet_notes",
    "write_tag_sheet",
]
