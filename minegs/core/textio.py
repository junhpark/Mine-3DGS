"""Reading text that people write by hand: mapping, centerline and target CSVs.

These files come out of Excel, Notepad and PowerShell, not out of minegs. UTF-8 is accepted with
or without the BOM those tools add (Excel "CSV UTF-8", PowerShell 5.1 ``Out-File -Encoding
utf8``). Anything else — typically Excel's default "CSV (comma delimited)", which on Korean
Windows is cp949 — is refused with a sentence naming the file and the fix, instead of a decode
traceback, or of being read in whatever the locale happens to be.
"""

from __future__ import annotations

from pathlib import Path

from minegs.core.errors import ContractError


def read_user_text(path: str | Path, what: str) -> str:
    """The text of *path*, decoded as UTF-8 (BOM tolerated) or refused."""
    path = Path(path)
    data = path.read_bytes()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise ContractError(
            f"{path}: {what} is not UTF-8 text (undecodable byte at offset {e.start}); save it "
            "as UTF-8 — in Excel, 'CSV UTF-8 (comma delimited)'"
        ) from None
