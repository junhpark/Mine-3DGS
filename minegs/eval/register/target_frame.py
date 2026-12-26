"""The ``frame`` column of a target CSV given to ``eval register`` (docs/PHASE10_CONTRACT.md AD-10, P10-19).

Phase 10 writes every target CSV with a fifth column ``frame`` (§6.5). ``eval register`` reads
the coordinates with ``load_targets_csv`` exactly as before; this module adds the one refusal
P10-19 asks for, before anything is fitted or written:

* a CSV with a ``frame`` column whose value is not the frame of the role it is given for —
  ``--targets`` takes SFM_INTERNAL, ``--targets-tls`` takes TLS_GLOBAL — is refused (exit 2);
* a CSV without a ``frame`` column (the four columns ``id,x,y,z``) is not looked at further, so
  it behaves exactly as it did before P10-19.

The header is parsed with ``csv.reader`` over the text with ``newline=""`` (the reader of
``load_targets_csv``), so a UTF-8 BOM and Excel's CRLF line ends read as they do there. M1a
readings (fail closed, recorded in §12.2): every data row must carry the role's frame, so an
empty cell or a file that mixes frames is refused; a header cell that is ``frame`` only after
trimming spaces or ignoring case (``Frame``, `` frame``) is refused by name instead of being
taken as a fifth, ignored column; a header naming ``frame`` twice is refused.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Literal

from minegs.core.errors import ContractError
from minegs.core.textio import read_user_text

Role = Literal["targets", "targets_tls"]

#: The frame each role's CSV holds, and the option it is given with.
ROLE_FRAME: dict[str, tuple[str, str]] = {
    "targets": ("SFM_INTERNAL", "--targets"),
    "targets_tls": ("TLS_GLOBAL", "--targets-tls"),
}
FRAME_COLUMN = "frame"


def require_role_frame(path: str | Path, role: Role) -> str | None:
    """Refuse *path* when its ``frame`` column contradicts *role*; the frame it names, or None.

    ``None`` means the CSV has no ``frame`` column (the four-column form), which is not refused.
    """
    want, option = ROLE_FRAME[role]
    text = read_user_text(path, "target CSV")
    rows = csv.reader(io.StringIO(text, newline=""))
    header = next(rows, None)
    if header is None:
        return None  # empty: load_targets_csv refuses it as before ("no targets")
    near = [c for c in header if c != FRAME_COLUMN and c.strip().casefold() == FRAME_COLUMN]
    if near:
        raise ContractError(
            f"{path}: the header names a column {near[0]!r}; the frame column of a Phase 10 "
            f"target CSV is spelt exactly {FRAME_COLUMN!r} (lower case, no spaces) "
            "(docs/PHASE10_CONTRACT.md §6.5, P10-19)"
        )
    if header.count(FRAME_COLUMN) == 0:
        return None
    if header.count(FRAME_COLUMN) > 1:
        raise ContractError(f"{path}: the header names the {FRAME_COLUMN!r} column twice")
    col = header.index(FRAME_COLUMN)
    n = 0
    for line, row in enumerate(rows, start=2):
        if not row:
            continue  # a blank line, which csv.DictReader skips too
        n += 1
        value = row[col] if col < len(row) else ""
        if value == "":
            raise ContractError(
                f"{path}: row {line} has no value in the {FRAME_COLUMN!r} column; every row of a "
                f"target CSV with a frame column names its frame ({option} takes {want})"
            )
        if value != want:
            raise ContractError(
                f"{path}: row {line} says frame {value!r}, but {option} takes {want} targets; "
                f"give {option} the CSV whose frame column says {want} "
                "(docs/PHASE10_CONTRACT.md AD-10, P10-19)"
            )
    return want if n else None


__all__ = ["FRAME_COLUMN", "ROLE_FRAME", "require_role_frame"]
