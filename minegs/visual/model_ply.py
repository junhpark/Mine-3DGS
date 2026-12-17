"""Which files are PLY, and the one frame label every PLY of the visual path carries.

AD-2 and §5.1 2 (docs/PHASE9_CONTRACT.md): upstream gsplat writes its Gaussian PLY without any
frame comment, and a PLY without one is read by the raw-PLY diagnostic commands as
``UNKNOWN`` → assumed ``LOCAL_METRIC``. So the visual path labels the trained model
``comment minegs frame=SFM_INTERNAL`` and leaves no unlabelled PLY in its tree.

"PLY" here means what ``read_ply`` (``core/pointcloud.py``) would read: any file whose first line,
stripped of ASCII whitespace, is ``ply`` — whatever its name or extension. The evaluation
commands do not look at extensions, so renaming a file (``.ply.raw``) does not take it out of
their reach, and the tree walk in ``check_visual`` must find exactly the files they would read,
not a narrower set.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from minegs.core.errors import ContractError
from minegs.core.pointcloud import read_ply

SFM_INTERNAL = "SFM_INTERNAL"
#: The header line the visual path writes into every PLY it leaves (AD-2).
SFM_INTERNAL_COMMENT = b"comment minegs frame=SFM_INTERNAL"

#: ``bytes.strip()`` removes ASCII whitespace: these five and the newline, which ends
#: ``readline()`` and so ends the first line.
_LINE_WS = b" \t\r\x0b\x0c"
_CHUNK = 64
#: Longest header line read before a file is refused as not a PLY header (upstream's lines are
#: tens of bytes).
_MAX_LINE = 1 << 16
#: Most header bytes read before a file is refused (upstream's header is a few kilobytes).
_MAX_HEADER = 1 << 20


def is_ply_file(path: str | Path) -> bool:
    """``read_ply``'s own first-line test, ``f.readline().strip() == b"ply"``, streamed.

    Leading whitespace other than a newline, then ``ply``, then whitespace up to the first
    newline or the end of the file. Any other byte ends the check, so a large image is rejected
    after its first few bytes. Raises ``OSError`` when the file cannot be read.
    """
    with open(path, "rb") as f:
        seen = b""  # the non-whitespace bytes of the first line so far (a prefix of b"ply")
        trailing = False  # whitespace seen once the non-whitespace run had started
        while True:
            chunk = f.read(_CHUNK)
            if not chunk:
                return seen == b"ply"
            for byte in chunk:
                if byte == 0x0A:
                    return seen == b"ply"
                if byte in _LINE_WS:
                    trailing = trailing or bool(seen)
                    continue
                if trailing or len(seen) >= 3:
                    return False
                seen += bytes((byte,))
                if not b"ply".startswith(seen):
                    return False


def _is_frame_comment(line: bytes) -> bool:
    """A ``comment`` header line with any ``frame=`` token (``read_ply`` reads the third)."""
    tok = line.split()
    return bool(tok) and tok[0] == b"comment" and any(t.startswith(b"frame=") for t in tok[1:])


def _header_lines(f, path: Path) -> list[bytes] | None:
    """Header lines after the first, up to and including ``end_header``; None if there is none."""
    lines: list[bytes] = []
    size = 0
    while True:
        line = f.readline(_MAX_LINE)
        if not line:
            return None
        size += len(line)
        if size > _MAX_HEADER or (len(line) == _MAX_LINE and not line.endswith(b"\n")):
            raise ContractError(
                f"{path}: PLY header is not a header (a line or the header is too long)"
            )
        lines.append(line)
        tok = line.split()
        if tok and tok[0] == b"end_header":
            return lines


def label_sfm_internal(src: str | Path, dst: str | Path) -> None:
    """Write *dst* = *src* with one header line ``comment minegs frame=SFM_INTERNAL`` added.

    The line goes right after the ``format`` line; every other header byte and the whole payload
    are copied unchanged. *src* must be a PLY without any ``comment … frame=`` line (upstream
    writes none): a file that already names a frame is not relabelled. *dst* must not exist.
    """
    src, dst = Path(src), Path(dst)
    if dst.exists() or dst.is_symlink():
        raise ContractError(f"{dst}: already exists; the frame label is written once")
    with open(src, "rb") as f:
        first = f.readline(_MAX_LINE)
        if first.strip() != b"ply":
            raise ContractError(f"{src}: not a PLY file")
        header = _header_lines(f, src)
        if header is None:
            raise ContractError(f"{src}: truncated PLY header (no end_header line)")
        named = [ln.strip().decode("ascii", "replace") for ln in header if _is_frame_comment(ln)]
        if named:
            raise ContractError(
                f"{src}: already names a frame ({'; '.join(named)}); only an unlabelled "
                "trainer PLY is labelled"
            )
        at = next((i for i, ln in enumerate(header) if ln.split()[:1] == [b"format"]), None)
        if at is None:
            raise ContractError(f"{src}: PLY header has no format line")
        dst.parent.mkdir(parents=True, exist_ok=True)
        created = False
        try:
            with open(dst, "xb") as out:  # exclusive: never another writer's file
                created = True
                out.write(first)
                out.writelines(header[: at + 1])
                out.write(SFM_INTERNAL_COMMENT + b"\n")
                out.writelines(header[at + 1 :])
                shutil.copyfileobj(f, out, 1 << 20)
        except BaseException:
            if created:  # only the file this call created
                dst.unlink(missing_ok=True)
            raise


def has_sfm_internal_line(path: str | Path) -> bool:
    """True when the PLY header of *path* holds the line ``comment minegs frame=SFM_INTERNAL``."""
    path = Path(path)
    with open(path, "rb") as f:
        if f.readline(_MAX_LINE).strip() != b"ply":
            return False
        header = _header_lines(f, path)
    return header is not None and any(ln.rstrip(b"\r\n") == SFM_INTERNAL_COMMENT for ln in header)


def require_sfm_internal_ply(path: str | Path) -> None:
    """Refuse a PLY that is not labelled ``SFM_INTERNAL`` the way the visual path labels it.

    Two conditions, both needed: the header holds the literal line the visual path writes, and
    ``read_ply`` — the reader every evaluation command uses — reads the file as
    ``SFM_INTERNAL``. ``read_ply`` takes the frame from any ``comment <writer> frame=`` line and
    the last one wins, so the label line alone is not enough: a later ``comment x
    frame=TLS_GLOBAL`` overrides it. A file ``read_ply`` cannot read is refused too.
    """
    path = Path(path)
    if not has_sfm_internal_line(path):
        raise ContractError(
            f"{path}: a PLY file without the line "
            f"'{SFM_INTERNAL_COMMENT.decode('ascii')}'; every PLY in a visual tree must carry "
            "it, whatever its name (docs/PHASE9_CONTRACT.md §5.1 2)"
        )
    try:
        frame = read_ply(path).frame
    except ContractError:
        raise
    except Exception as e:  # a reader crash on a PLY-looking file is a refusal, not a pass
        raise ContractError(f"{path}: not readable as a PLY ({type(e).__name__}: {e})") from e
    if frame != SFM_INTERNAL:
        raise ContractError(
            f"{path}: carries the SFM_INTERNAL label line but read_ply reads it as frame {frame} "
            "(the last 'comment <writer> frame=' line wins); every PLY in a visual tree must "
            "read as SFM_INTERNAL (docs/PHASE9_CONTRACT.md §5.1 2)"
        )


__all__ = [
    "SFM_INTERNAL",
    "SFM_INTERNAL_COMMENT",
    "has_sfm_internal_line",
    "is_ply_file",
    "label_sfm_internal",
    "require_sfm_internal_ply",
]
