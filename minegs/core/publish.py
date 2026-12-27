"""Write-once publication of Phase 10 outputs (docs/PHASE10_CONTRACT.md AD-14, §8.1, P10-26).

Every Phase 10 write command takes ``--out-root DIR`` and writes one directory
``DIR/<prefix>_<16 hex>/``: member files first, then the record JSON, which names every member
and its sha256. A directory with its record is a complete set; a directory without one is
incomplete ("미완료"): consumers refuse it, nothing deletes it, and a rerun with the same id is
refused naming it.

* :func:`publish_once` writes one file and never over an existing name: the bytes go to an
  ``O_EXCL`` temporary file beside the target, which is then hard-linked into place
  (``os.link`` never replaces a name). Where the filesystem has no hard links the target is
  created exclusively instead (``open(target, "xb")``). This is the algorithm of
  ``minegs/cli/eval_cmd.py`` ``_publish``; that module's ``_write_once`` stays where it is
  (``docs/PHASE7_CONTRACT.md`` cites it) and its refusal is Phase 7's, so nothing is imported
  from it.
* :func:`publish_set` makes the set directory with ``os.mkdir`` (an existing one is refused:
  the single-writer lock), publishes the members one by one, re-hashes every input it was
  given (one that changed since it was read is refused and nothing stays published), and
  publishes the record last. An exception removes what this call wrote and nothing else.
* A member too large for memory is a :data:`MemberStream`: its blocks go to a temporary file in
  the set directory (hashed while written), and the file gets its name only after the inputs were
  hashed again. Without hard links the finished file is copied into an exclusively created target,
  so such a disk needs twice the space while the set is written.
* :func:`refuse_existing` is the early check of §8.1: called once the input sha256s that decide
  the output id are known, before any input is parsed or anything is computed.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
import secrets
import shutil
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file

PublishMethod = Literal["link", "exclusive_create"]

#: AD-14: the prefixes of every Phase 10 write command (each stage uses its own).
PREFIXES: tuple[str, ...] = (
    "det",
    "tags",
    "sheet",
    "ref",
    "datum",
    "regchk",
    "k2",
    "k2reg",
    "cmp",
    "cal",
    "cp",
    "vcmp",
)
_SET_ID = re.compile(r"[0-9a-f]{16}")
#: A member is a plain file name inside the set directory (no path, not hidden).
_MEMBER_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")

_REF = "docs/PHASE10_CONTRACT.md AD-14"


def set_directory(out_root: str | Path, prefix: str, set_id: str) -> Path:
    """``<out_root>/<prefix>_<set_id>``, after checking the prefix and the 16-hex id."""
    if prefix not in PREFIXES:
        raise ValueError(f"unknown Phase 10 output prefix {prefix!r}")
    if not _SET_ID.fullmatch(set_id):
        raise ValueError(f"an output id is 16 lower-case hex digits, got {set_id!r}")
    return Path(out_root) / f"{prefix}_{set_id}"


def existing_output_refusal(directory: Path, record_name: str) -> ContractError:
    """The refusal for an output directory that is already there (complete or not)."""
    if directory.is_dir() and not directory.is_symlink():
        if os.path.lexists(directory / record_name):
            return ContractError(
                f"already computed at {directory} (its {record_name} is there); nothing was "
                f"written. A Phase 10 output is written once ({_REF})"
            )
        return ContractError(
            f"already computed at {directory}, but incomplete (미완료): it has no {record_name}, "
            "so a run stopped before finishing it. minegs never deletes it; look at it and remove "
            f"it yourself to compute again. Nothing was written ({_REF})"
        )
    return ContractError(
        f"{directory} exists and is not an output directory; nothing was written. Move it away "
        f"to compute this output ({_REF})"
    )


def refuse_existing(out_root: str | Path, prefix: str, set_id: str, record_name: str) -> Path:
    """The set directory this output would get, refused when anything is already there.

    §8.1: call it once the input sha256s the output id needs are known and before any input is
    parsed or anything is computed. An empty directory is refused like a complete one.
    """
    directory = set_directory(out_root, prefix, set_id)
    if os.path.lexists(directory):
        raise existing_output_refusal(directory, record_name)
    return directory


def publish_once(
    target: str | Path, data: bytes, *, method: PublishMethod | None = None
) -> PublishMethod:
    """Publish *data* at *target*, never over an existing name; the method used is returned.

    ``method=None`` links and falls back to an exclusive create where the filesystem has no
    hard links; ``"link"`` or ``"exclusive_create"`` uses only that one (:func:`publish_set`
    fixes one method for a whole set). The directory of *target* must exist. Every failure is a
    ``ContractError`` that leaves neither *target* nor a temporary file behind.
    """
    if not isinstance(data, bytes):
        raise TypeError(f"publish_once writes bytes, got {type(data).__name__}")
    target = Path(target)
    if method is None or method == "link":
        try:
            if _link_publish(target, data):
                return "link"
        except _NoHardLinkError as e:
            if method == "link":
                raise ContractError(
                    f"cannot publish {target} by hard link ({e.__cause__}); nothing was written"
                ) from None
    _exclusive_publish(target, data)
    return "exclusive_create"


class _NoHardLinkError(Exception):
    """``os.link`` failed for a reason other than an existing name."""


def _tmp_beside(target: Path) -> tuple[Path, int]:
    """An ``O_EXCL`` temporary file beside *target* (0o666 under the umask, like other records)."""
    tmp = target.parent / f".{target.name}.{secrets.token_hex(8)}.partial"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(tmp, flags, 0o666)
    except OSError as e:
        raise ContractError(f"cannot write in {target.parent}: {e}; nothing was written") from e
    return tmp, fd


def _link_publish(target: Path, data: bytes) -> bool:
    """Write a temporary file and hard-link it to *target*; ``True`` once linked."""
    tmp, fd = _tmp_beside(target)
    try:
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
        except OSError as e:
            raise ContractError(f"cannot write {tmp}: {e}; nothing was written") from e
        try:
            os.link(tmp, target)
        except FileExistsError:
            raise ContractError(
                f"already computed at {target}; it is not overwritten ({_REF})"
            ) from None
        except OSError as e:
            raise _NoHardLinkError() from e
        return True
    finally:
        with contextlib.suppress(OSError):
            os.unlink(tmp)


def _exclusive_publish(target: Path, data: bytes) -> None:
    """Create *target* exclusively and write *data*; removed again if the write fails."""
    try:
        fh = open(target, "xb")  # noqa: SIM115 -- closed below; removed if the write fails
    except FileExistsError:
        raise ContractError(
            f"already computed at {target}; it is not overwritten ({_REF})"
        ) from None
    except OSError as e:
        raise ContractError(f"cannot write {target}: {e}; nothing was written") from e
    try:
        with fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
    except BaseException as e:
        with contextlib.suppress(OSError):
            target.unlink()
        if isinstance(e, OSError):
            raise ContractError(f"cannot write {target}: {e}; nothing was written") from e
        raise


def _probe_method(directory: Path) -> PublishMethod:
    """Whether *directory* takes hard links: the one method a whole set is published with."""
    tmp, fd = _tmp_beside(directory / "probe")
    linked = directory / f".probe.{secrets.token_hex(8)}.partial"
    try:
        os.close(fd)
        try:
            os.link(tmp, linked)
        except OSError:
            return "exclusive_create"
        return "link"
    finally:
        for p in (tmp, linked):
            with contextlib.suppress(OSError):
                os.unlink(p)


@dataclass(frozen=True)
class Rehash:
    """An input to hash again right before the record is published (AD-14, P10-T119)."""

    path: Path
    sha256: str
    what: str = "input"
    digest: Callable[[Path], str] = field(default=sha256_file)


@dataclass(frozen=True)
class Published:
    """What :func:`publish_set` wrote."""

    directory: Path
    publish_method: PublishMethod
    members: tuple[tuple[str, str], ...]  # (name, sha256) in the order they were given
    record_name: str
    record_sha256: str


RecordMaker = Callable[[list[tuple[str, str]], PublishMethod], bytes]
#: A member too large for memory: called once, it yields the bytes of the file in order.
MemberStream = Callable[[], Iterable[bytes]]


@contextlib.contextmanager
def _writing(path: Path) -> Iterator[None]:
    """A failed write is refused as one; an ``OSError`` of the stream (a read) stays itself."""
    try:
        yield
    except OSError as e:
        raise ContractError(f"cannot write {path}: {e}; nothing was written") from e


def _write_stream(tmp: Path, fd: int, stream: MemberStream) -> str:
    """Write *stream* to the temporary file *tmp* (open as *fd*); the sha256 of what was written.

    An exception of the stream itself (a refused input) passes through unchanged.
    """
    digest = hashlib.sha256()
    f = os.fdopen(fd, "wb")
    try:
        for block in stream():
            digest.update(block)
            with _writing(tmp):
                f.write(block)
        with _writing(tmp):
            f.flush()
            os.fsync(f.fileno())
            f.close()
    except BaseException:
        with contextlib.suppress(OSError):  # closing writes the rest of the buffer again
            f.close()
        raise
    return digest.hexdigest()


def _name_streamed(tmp: Path, target: Path, method: PublishMethod) -> None:
    """Give the finished temporary file its name with the set's one method, never over a name."""
    try:
        if method == "link":
            os.link(tmp, target)
        else:
            with open(tmp, "rb") as src, open(target, "xb") as dst:
                try:
                    shutil.copyfileobj(src, dst, 1 << 20)
                    dst.flush()
                    os.fsync(dst.fileno())
                except BaseException:
                    with contextlib.suppress(OSError):
                        target.unlink()
                    raise
    except FileExistsError:
        raise ContractError(
            f"already computed at {target}; it is not overwritten ({_REF})"
        ) from None
    except OSError as e:
        raise ContractError(f"cannot publish {target}: {e}; nothing was written") from e


def publish_set(
    out_root: str | Path,
    prefix: str,
    set_id: str,
    members: Sequence[tuple[str, bytes | MemberStream]],
    record_name: str,
    make_record: RecordMaker,
    rehash: Sequence[Rehash] = (),
    *,
    _after_member: Callable[[str], None] | None = None,
    _before_rehash: Callable[[], None] | None = None,
) -> Published:
    """Publish one output set ``<out_root>/<prefix>_<set_id>/`` (AD-14).

    *members* are ``(file name, bytes)`` in publication order; a :data:`MemberStream` instead of
    the bytes is written as it is made and named after the re-hash. *make_record* gets the
    ``(name, sha256)`` list in the order of *members* and the publication method and returns the
    record JSON bytes, which are published last as *record_name*, after every input of *rehash*
    was hashed again.
    The keyword-only hooks exist for the tests of P10-T118/T119 only (no CLI reaches them).
    """
    directory = set_directory(out_root, prefix, set_id)
    names = [name for name, _ in members]
    for name in [*names, record_name]:
        if not _MEMBER_NAME.fullmatch(name):
            raise ValueError(f"a set member is a plain file name, got {name!r}")
    if len(set(names)) != len(names) or record_name in names:
        raise ValueError(f"set member names must be distinct and differ from {record_name}")
    for _, data in members:
        if not isinstance(data, bytes) and not callable(data):
            raise TypeError("set members are bytes, or a callable that yields them")

    made = _make_parents(Path(out_root))
    try:
        os.mkdir(directory)
    except FileExistsError:
        _remove_dirs(made)
        raise existing_output_refusal(directory, record_name) from None
    except OSError as e:
        _remove_dirs(made)
        raise ContractError(f"cannot create {directory}: {e}; nothing was written") from e

    written: list[Path] = []
    staged: dict[str, Path] = {}  # streamed members, unnamed until the inputs were hashed again
    try:
        method = _probe_method(directory)
        shas: dict[str, str] = {}
        for name, data in members:
            target = directory / name
            if isinstance(data, bytes):
                publish_once(target, data, method=method)
                written.append(target)
                shas[name] = hashlib.sha256(data).hexdigest()
                if _after_member is not None:
                    _after_member(name)
            else:
                tmp, fd = _tmp_beside(target)
                staged[name] = tmp
                shas[name] = _write_stream(tmp, fd, data)
        if _before_rehash is not None:
            _before_rehash()
        for item in rehash:
            _require_unchanged(item)
        for name, tmp in staged.items():
            _name_streamed(tmp, directory / name, method)
            written.append(directory / name)
            with _writing(tmp):
                tmp.unlink()
            if _after_member is not None:
                _after_member(name)
        published = [(name, shas[name]) for name in names]
        record = make_record(list(published), method)
        if not isinstance(record, bytes):
            raise TypeError("make_record returns the record JSON as bytes")
        target = directory / record_name
        publish_once(target, record, method=method)
        written.append(target)
        return Published(
            directory=directory,
            publish_method=method,
            members=tuple(published),
            record_name=record_name,
            record_sha256=hashlib.sha256(record).hexdigest(),
        )
    except BaseException:
        for p in [*reversed(written), *staged.values()]:
            with contextlib.suppress(OSError):
                p.unlink()
        _remove_dirs([directory, *made])
        raise


def _require_unchanged(item: Rehash) -> None:
    try:
        now = item.digest(item.path)
    except OSError as e:
        raise ContractError(
            f"{item.what} {item.path} can no longer be read ({e}); it changed after it was read, "
            f"so nothing was published ({_REF})"
        ) from None
    if now != item.sha256:
        raise ContractError(
            f"{item.what} {item.path} changed after it was read (sha256 {item.sha256} when read, "
            f"{now} now); nothing was published ({_REF})"
        )


def _make_parents(out_root: Path) -> list[Path]:
    """Create *out_root* (with its missing parents); the directories made, deepest first."""
    made: list[Path] = []
    p = out_root
    while not os.path.lexists(p) and p.parent != p:
        made.append(p)
        p = p.parent
    if os.path.lexists(out_root) and not out_root.is_dir():
        raise ContractError(f"--out-root {out_root} is not a directory; nothing was written")
    for d in reversed(made):
        try:
            os.mkdir(d)
        except FileExistsError:
            continue
        except OSError as e:
            _remove_dirs([m for m in made if m != d])
            raise ContractError(f"cannot create {d}: {e}; nothing was written") from e
    return made


def _remove_dirs(dirs: Sequence[Path]) -> None:
    """Remove the given directories, deepest first, where empty (``rmdir`` only removes empty)."""
    for d in dirs:
        with contextlib.suppress(OSError):
            os.rmdir(d)


__all__ = [
    "PREFIXES",
    "MemberStream",
    "PublishMethod",
    "Published",
    "Rehash",
    "existing_output_refusal",
    "publish_once",
    "publish_set",
    "refuse_existing",
    "set_directory",
]
