"""The one-writer rule of the visual path (docs/PHASE9_CONTRACT.md §4.1, AD-15).

Every directory in which the visual path creates a ``.partial`` directory holds an empty file
``.minegs-write.lock``. A writer takes an exclusive, non-blocking OS lock on it (POSIX
``fcntl.flock``, Windows ``msvcrt.locking``) before it judges, cleans or writes anything there,
and keeps it until it is done. The OS releases the lock when the process dies, SIGKILL and
crashes included, so a ``.partial`` seen by the holder of its directory's lock was left by a
dead process, and only then may it be deleted (§4.2).

The lock file carries no state: it is never read and nothing is written into it (opened in
binary append mode, so no text encoding is involved and existing bytes are never truncated).
It is left in place after release; deleting it would race with a process that has just opened
it. Its descriptor is not inheritable (PEP 446), so a child process started under the lock does
not hold it.

A lock is held per open file, not per process: a process must not take the same directory's
lock twice (the second attempt is refused like any other writer's).

Two limits of the premise above, both open (recorded for §12):

* A child process started under the lock does not hold it. If the holder is killed (SIGKILL,
  OOM) while a child it started (the native trainer, ffmpeg or COLMAP) keeps writing in a
  ``.partial``, the next holder sees that ``.partial`` as a dead process's leftover. Tying a
  long-running child's lifetime to the lock is decided where children are started (the
  training gate and the stage runners), not here.
* Deleting ``.minegs-write.lock`` while a writer holds it is not detected: the next writer
  creates a new file at the same path and locks that one. Comparing the locked descriptor's
  inode with the path's afterwards does not see it (both name the new file), and locking the
  directory itself is not what §4.1 names (nor possible with ``msvcrt.locking``). The file is
  not to be deleted by hand while minegs runs.
"""

from __future__ import annotations

import contextlib
import errno
import os
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from minegs.core.errors import ContractError

LOCK_FILE = ".minegs-write.lock"


@dataclass(frozen=True)
class _Locker:
    lock: Callable[[int], None]
    unlock: Callable[[int], None]
    #: Whether a failed ``lock`` means that another holder has it (as opposed to a filesystem
    #: or system that cannot lock at all).
    is_contention: Callable[[OSError], bool]


def _posix_lock(fd: int) -> None:
    import fcntl

    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _posix_unlock(fd: int) -> None:
    import fcntl

    fcntl.flock(fd, fcntl.LOCK_UN)


def _posix_contention(e: OSError) -> bool:
    # flock(LOCK_NB) on a held lock fails with EWOULDBLOCK (== EAGAIN on Linux), which Python
    # raises as BlockingIOError. Anything else (ENOLCK, EINVAL on a filesystem without locks,
    # EBADF, EINTR) is not "somebody else is writing" and must not be reported as that.
    return isinstance(e, BlockingIOError)


def _windows_lock(fd: int) -> None:
    import msvcrt

    os.lseek(fd, 0, os.SEEK_SET)  # msvcrt.locking locks from the current position
    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)  # type: ignore[attr-defined]


def _windows_unlock(fd: int) -> None:
    import msvcrt

    os.lseek(fd, 0, os.SEEK_SET)
    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)  # type: ignore[attr-defined]


def _windows_contention(e: OSError) -> bool:
    # _locking(_LK_NBLCK) sets EACCES when the byte is locked by another handle; EDEADLOCK
    # (== EDEADLK) is what the retrying modes report for the same condition.
    return e.errno in (errno.EACCES, errno.EDEADLK)


_POSIX = _Locker(_posix_lock, _posix_unlock, _posix_contention)
_WINDOWS = _Locker(_windows_lock, _windows_unlock, _windows_contention)
_IMPL = _WINDOWS if os.name == "nt" else _POSIX


def _reason(e: OSError) -> str:
    if e.strerror:
        return e.strerror
    if e.errno:
        return os.strerror(e.errno)
    return repr(e)


def _not_taken(directory: Path, e: OSError) -> ContractError:
    return ContractError(
        f"could not take the write lock in {directory} ({_reason(e)}); nothing was written or "
        "deleted"
    )


@contextlib.contextmanager
def write_lock(directory: str | Path) -> Iterator[Path]:
    """Hold ``directory``'s write lock for the duration of the ``with`` block.

    ``directory`` must exist (the caller creates it). Another holder → ``ContractError``
    "another minegs process is writing in <directory>"; any other failure to lock (no such
    directory, a filesystem without locks) → ``ContractError`` "could not take the write lock
    in <directory> (<reason>)". Either way nothing has been judged, written or deleted. Yields
    the lock file's path.
    """
    directory = Path(directory)
    path = directory / LOCK_FILE
    try:
        # buffering=0: a raw file, so the descriptor's position is the file object's position.
        fh = open(path, "ab", buffering=0)  # noqa: SIM115 — closed below, after the unlock
    except OSError as e:
        raise _not_taken(directory, e) from e
    impl = _IMPL
    with fh:
        try:
            impl.lock(fh.fileno())
        except OSError as e:
            if impl.is_contention(e):
                raise ContractError(
                    f"another minegs process is writing in {directory}; nothing was written "
                    "or deleted"
                ) from e
            raise _not_taken(directory, e) from e
        try:
            yield path
        finally:
            # Closing the file releases the lock as well; the explicit unlock also covers a
            # descriptor that a forked child still shares.
            with contextlib.suppress(OSError):
                impl.unlock(fh.fileno())


__all__ = ["LOCK_FILE", "write_lock"]
