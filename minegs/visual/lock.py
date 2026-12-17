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
it. Its descriptor is not inheritable (PEP 446), so a child process does not hold it unless it is
handed over on purpose.

A lock is held per open file, not per process: a process must not take the same directory's
lock twice (the second attempt is refused like any other writer's).

**A writing child holds the lock too.** A child process that writes in a ``.partial`` (the
native trainer) must not outlive the lock: if the holder were killed (SIGKILL, OOM) while the
child kept writing, the next holder would see that ``.partial`` as a dead process's leftover and
delete it under a live writer. So the code that starts such a child passes it the descriptors of
every lock this process holds (``held_lock_fds()``, POSIX ``Popen(pass_fds=…)``). A ``flock``
belongs to the open file, which the child then shares: the lock is released only when the holder
*and* every process holding that file have exited, so "the lock is free" again means "every
writer is dead". ``holds_lock`` lets a function that writes under a lock check that its caller
took it.

Limits of the premise above, open (recorded for §12):

* Windows: ``msvcrt.locking`` locks a byte range for the process that took it and
  ``subprocess`` cannot hand a descriptor to a child there (``pass_fds`` is POSIX only), so a
  child does not hold the lock on native Windows. The PO's route is WSL2 Linux (#2 (d)).
* A child started by code that closes every other descriptor (Phase 3's ffmpeg and COLMAP calls,
  ``subprocess`` defaults, ``close_fds=True``) does not hold the lock, and Phase 3 code is not
  changed (#18). So ``visual run`` runs such a stage in a stage process that is handed the lock
  and waits for its tool (``minegs.visual.stage_process``); a SIGKILL of that stage process
  itself still leaves its tool running without the lock.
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
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from minegs.core.errors import ContractError

LOCK_FILE = ".minegs-write.lock"

#: The locks this process holds now: descriptor → the locked directory (resolved).
_HELD: dict[int, Path] = {}
_HELD_GUARD = threading.Lock()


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
        fd = fh.fileno()
        with _HELD_GUARD:
            _HELD[fd] = Path(os.path.realpath(directory))
        try:
            yield path
        finally:
            with _HELD_GUARD:
                _HELD.pop(fd, None)
            # Closing the file releases the lock as well; the explicit unlock also covers a
            # descriptor that a child still shares (``held_lock_fds``): by the time the block
            # ends the writer that started the child has waited for it.
            with contextlib.suppress(OSError):
                impl.unlock(fd)


def held_lock_fds() -> tuple[int, ...]:
    """The descriptors of every write lock this process holds now, for ``Popen(pass_fds=…)``.

    A child given these shares the locked files, so the OS keeps each lock until this process
    and the child have both exited (see the module text).
    """
    with _HELD_GUARD:
        return tuple(sorted(_HELD))


def holds_lock(directory: str | Path) -> bool:
    """Whether this process holds ``directory``'s write lock now (taken with ``write_lock``)."""
    want = Path(os.path.realpath(directory))
    with _HELD_GUARD:
        return want in _HELD.values()


__all__ = ["LOCK_FILE", "held_lock_fds", "holds_lock", "write_lock"]
