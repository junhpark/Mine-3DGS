"""Phase 10 point CSVs (docs/PHASE10_CONTRACT.md §6.5–§6.7, AD-13, §8.1, §8.3).

* :func:`points_csv_bytes` writes the targets / corners / pnp_points CSV minegs produces: header
  ``id,x,y,z,frame``, ``T<n>.ctr`` rows only (targets) or ``T<n>.c0..c3`` rows only (corners and
  pnp points), tag-number order, ``repr(float(v))`` values (never numpy's ``np.float64(...)``
  repr, which ``load_targets_csv`` cannot read), UTF-8 without BOM, LF, finite values, no
  duplicate id, one frame on every row. Bad rows are a bug of the producer (``ValueError``).
* :func:`read_points_csv` reads such a CSV back and refuses (``ContractError``) anything that is
  not byte for byte what :func:`points_csv_bytes` would write for its rows.
* :func:`read_survey_csv` reads a survey (§6.6) or picked (§6.7) CSV a person made: UTF-8 with or
  without BOM, LF or CRLF, header exactly ``id,x,y,z`` with an optional ``sigma_m`` column, corner
  ids only. Every defect is a ``ContractError`` naming the file and row (exit 2), never the
  KeyError/ValueError of ``load_targets_csv`` (exit 1).
"""

from __future__ import annotations

import csv
import io
import math
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from minegs.core.errors import ContractError
from minegs.core.textio import read_user_text
from minegs.site import ids
from minegs.site.guard import require_clean

PointKind = Literal["ctr", "corner"]
Frame = Literal["SFM_INTERNAL", "TLS_GLOBAL"]
FRAMES: tuple[str, ...] = ("SFM_INTERNAL", "TLS_GLOBAL")
POINTS_HEADER = "id,x,y,z,frame"
SURVEY_HEADER: tuple[str, ...] = ("id", "x", "y", "z")
SURVEY_SIGMA = "sigma_m"

#: A decimal number as a person writes one: digits, one optional ``.``, an optional exponent.
#: (Python's ``float()`` would also read ``nan``, ``inf``, ``1_000`` and surrounding spaces.)
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def _xyz(v: object, where: str) -> tuple[float, float, float]:
    try:
        x, y, z = (float(c) for c in v)  # type: ignore[union-attr]
    except (TypeError, ValueError) as e:
        raise ValueError(f"{where}: a point is three numbers ({e})") from None
    if not all(math.isfinite(c) for c in (x, y, z)):
        raise ValueError(f"{where}: a coordinate is not finite")
    return x, y, z


def points_csv_bytes(
    points: Mapping[str, Iterable[float]] | Iterable[tuple[str, Iterable[float]]],
    frame: Frame,
    kind: PointKind,
) -> bytes:
    """The §6.5 CSV for *points* (``{point id: xyz}`` or ``(id, xyz)`` pairs)."""
    if frame not in FRAMES:
        raise ValueError(f"frame {frame!r} is not one of {FRAMES}")
    pairs = list(points.items()) if isinstance(points, Mapping) else list(points)
    rows: dict[str, tuple[float, float, float]] = {}
    for pid, v in pairs:
        _, suffix = ids.point_parts(pid)
        if (suffix == ids.CTR) != (kind == "ctr"):
            raise ValueError(
                f"{pid}: a {kind} CSV holds {'only .ctr' if kind == 'ctr' else 'only corner'} rows"
            )
        if pid in rows:
            raise ValueError(f"{pid} appears twice")
        rows[pid] = _xyz(v, pid)
    if not rows:
        raise ValueError("a points CSV has at least one row")
    lines = [POINTS_HEADER]
    for pid in sorted(rows, key=ids.point_sort_key):
        x, y, z = rows[pid]
        lines.append(f"{pid},{x!r},{y!r},{z!r},{frame}")
    require_clean(lines, "points CSV")
    return ("\n".join(lines) + "\n").encode("utf-8")


def read_points_csv(
    source: str | Path | bytes, *, frame: Frame, kind: PointKind
) -> dict[str, tuple[float, float, float]]:
    """``{point id: xyz}`` of a §6.5 CSV minegs wrote, in file order; anything else is refused."""
    what = "points CSV" if isinstance(source, bytes) else f"points CSV {source}"
    data = source if isinstance(source, bytes) else Path(source).read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise ContractError(f"{what}: not UTF-8") from None
    lines = text.split("\n")
    if not text.endswith("\n") or lines[0] != POINTS_HEADER:
        raise ContractError(f"{what}: not a Phase 10 points CSV (header {POINTS_HEADER}, LF lines)")
    out: dict[str, tuple[float, float, float]] = {}
    for n, line in enumerate(lines[1:-1], start=2):
        cells = line.split(",")
        if len(cells) != 5:
            raise ContractError(f"{what}: line {n} does not have 5 cells")
        pid, *xyz, row_frame = cells
        if row_frame != frame:
            raise ContractError(f"{what}: line {n} is in frame {row_frame!r}, not {frame}")
        if not all(_DECIMAL.fullmatch(c) for c in xyz):
            raise ContractError(f"{what}: line {n} has a value that is not a finite decimal number")
        if pid in out:
            raise ContractError(f"{what}: {pid!r} appears twice")
        out[pid] = (float(xyz[0]), float(xyz[1]), float(xyz[2]))
    try:
        canonical = points_csv_bytes(out, frame, kind)
    except (ContractError, ValueError) as e:
        raise ContractError(f"{what}: {e}") from None
    if canonical != data:
        raise ContractError(
            f"{what}: not in the form minegs writes (tag-number order, repr(float) values; §6.5)"
        )
    return out


@dataclass(frozen=True)
class SurveyTable:
    """A survey or picked CSV: corner points in file order, and ``sigma_m`` when the column exists."""

    path: Path
    points: dict[str, tuple[float, float, float]]
    sigma_m: dict[str, float] | None

    @property
    def n_rows(self) -> int:
        return len(self.points)


def read_survey_csv(path: str | Path, *, what: str = "survey CSV") -> SurveyTable:
    """§6.6/§6.7: the strict reader of a person's corner CSV (exit 2 on every defect)."""
    path = Path(path)
    label = f"{path}: {what}"
    text = read_user_text(path, what)
    if text.strip() == "":
        raise ContractError(f"{label} is empty")
    rows = list(csv.reader(io.StringIO(text, newline="")))
    header = rows[0]
    _check_survey_header(header, label)
    has_sigma = len(header) == 5
    points: dict[str, tuple[float, float, float]] = {}
    sigma: dict[str, float] = {}
    for n, row in enumerate(rows[1:], start=2):
        if len(row) != len(header):
            raise ContractError(
                f"{label}: row {n} has {len(row)} cells, the header has {len(header)} (an empty "
                "row counts; remove it)"
            )
        pid = row[0]
        if not isinstance(pid, str) or ids.CORNER_ID.fullmatch(pid) is None:
            raise ContractError(
                f"{label}: row {n} id {pid!r} is not a corner id T<n>.c0..c3 (upper-case T, n "
                "without zero padding, lower-case c, no spaces; .ctr is computed, never surveyed)"
            )
        ids.point_parts(pid, f"{label}: row {n} id")
        if pid in points:
            raise ContractError(f"{label}: id {pid} appears twice (rows {_row_of(rows, pid)})")
        values = []
        for col, cell in zip(header[1:], row[1:], strict=True):
            if _DECIMAL.fullmatch(cell) is None:
                raise ContractError(
                    f"{label}: row {n} column {col} is not a finite decimal number (metres, '.' "
                    "decimal point; NaN and inf are refused)"
                )
            values.append(float(cell))
        if not all(math.isfinite(v) for v in values):
            raise ContractError(f"{label}: row {n} has a value too large to be finite")
        points[pid] = (values[0], values[1], values[2])
        if has_sigma:
            if values[3] < 0:
                raise ContractError(f"{label}: row {n} sigma_m is negative")
            sigma[pid] = values[3]
    if not points:
        raise ContractError(f"{label} has a header and no rows")
    return SurveyTable(path=path, points=points, sigma_m=sigma if has_sigma else None)


def _check_survey_header(header: list[str], label: str) -> None:
    want = ", ".join(SURVEY_HEADER)
    if len(header) == 1 and ";" in header[0]:
        raise ContractError(
            f"{label} is separated by ';'; save it comma-separated with '.' as decimal point "
            f"(header {want}[, {SURVEY_SIGMA}])"
        )
    allowed = (list(SURVEY_HEADER), [*SURVEY_HEADER, SURVEY_SIGMA])
    if header in allowed:
        return
    lowered = [h.strip().lower() for h in header]
    if lowered in allowed:
        raise ContractError(
            f"{label} header {header!r} must be exactly {want}[, {SURVEY_SIGMA}] (lower case, no "
            "spaces)"
        )
    missing = [c for c in SURVEY_HEADER if c not in header]
    unknown = [h for h in header if h not in (*SURVEY_HEADER, SURVEY_SIGMA)]
    detail = []
    if missing:
        detail.append(f"missing column(s) {missing}")
    if unknown:
        detail.append(f"unknown column(s) {unknown!r}")
    if not detail:
        detail.append("columns repeated or out of order")
    raise ContractError(
        f"{label} header {header!r}: {'; '.join(detail)}; the header is {want}[, {SURVEY_SIGMA}]"
    )


def _row_of(rows: list[list[str]], pid: str) -> str:
    return ", ".join(str(i + 1) for i, r in enumerate(rows) if r and r[0] == pid)


__all__ = [
    "FRAMES",
    "POINTS_HEADER",
    "SURVEY_HEADER",
    "SurveyTable",
    "points_csv_bytes",
    "read_points_csv",
    "read_survey_csv",
]
