"""The visual path's write lock (docs/PHASE9_CONTRACT.md §4.1, AD-15; V-T51 unit part).

One writer per directory: an exclusive, non-blocking OS lock on an empty ``.minegs-write.lock``.
Another holder → ``ContractError`` "another minegs process is writing in <dir>", and nothing in
the directory is touched. A process that dies (SIGKILL included) releases it. A failure to lock
that is not contention is reported as what it is, never as another writer.
"""

from __future__ import annotations

import errno
import os
import subprocess
import sys
import time
import types
from pathlib import Path

import pytest
from minegs.core.errors import ContractError
from minegs.visual import lock as lock_mod
from minegs.visual.lock import LOCK_FILE, write_lock

CONTENTION = "another minegs process is writing in"
NOT_TAKEN = "could not take the write lock in"

_HOLDER = """
import sys, time
from pathlib import Path
from minegs.visual.lock import write_lock

directory, marker = Path(sys.argv[1]), Path(sys.argv[2])
with write_lock(directory):
    marker.write_text("held", encoding="utf-8")
    time.sleep(600)
"""


def _folded(text: str) -> str:
    return " ".join(text.split())


def _child_env() -> dict[str, str]:
    """The child imports the same minegs tree as this test run."""
    root = str(Path(lock_mod.__file__).resolve().parents[2])
    path = [root, *filter(None, [os.environ.get("PYTHONPATH")])]
    return {**os.environ, "PYTHONPATH": os.pathsep.join(path), "PYTHONDONTWRITEBYTECODE": "1"}


def _start_holder(directory: Path, marker: Path) -> subprocess.Popen[bytes]:
    proc = subprocess.Popen(
        [sys.executable, "-c", _HOLDER, str(directory), str(marker)],
        env=_child_env(),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    deadline = time.monotonic() + 60
    while not marker.exists():
        if proc.poll() is not None:
            _, err = proc.communicate()
            raise AssertionError(f"the lock holder exited early: {err.decode(errors='replace')}")
        if time.monotonic() > deadline:
            _kill(proc)
            raise AssertionError("the lock holder did not take the lock within 60 s")
        time.sleep(0.05)
    return proc


def _kill(proc: subprocess.Popen[bytes]) -> None:
    """SIGKILL on POSIX: none of the holder's own cleanup runs. Reaps it and closes its pipe."""
    if proc.poll() is None:
        proc.kill()
    proc.communicate(timeout=60)


def _listing(directory: Path) -> dict[str, bytes | None]:
    return {
        p.relative_to(directory).as_posix(): (p.read_bytes() if p.is_file() else None)
        for p in sorted(directory.rglob("*"))
    }


def test_the_lock_file_is_empty_and_is_all_the_lock_writes(tmp_path):
    with write_lock(tmp_path) as held:
        assert held == tmp_path / LOCK_FILE
        assert LOCK_FILE == ".minegs-write.lock"
        assert _listing(tmp_path) == {LOCK_FILE: b""}
    # left in place after release (deleting it would race with a process that just opened it)
    assert _listing(tmp_path) == {LOCK_FILE: b""}


def test_a_second_writer_is_refused_until_the_holder_is_killed(tmp_path):
    """V-T51 unit: contention is refused and touches nothing; SIGKILL releases the lock."""
    work = tmp_path / "work"
    work.mkdir()
    stale = work / "visual_20261216_0a1b2c.partial"
    stale.mkdir()
    (stale / "visual.json").write_bytes(b"{}")
    holder = _start_holder(work, tmp_path / "held")
    try:
        before = _listing(work)
        with pytest.raises(ContractError) as ei, write_lock(work):
            raise AssertionError("the lock was taken while another process held it")
        msg = _folded(str(ei.value))
        assert f"{CONTENTION} {work};" in msg
        assert "nothing was written or deleted" in msg
        assert NOT_TAKEN not in msg
        assert _listing(work) == before  # the .partial and the empty lock file, untouched
        assert (work / LOCK_FILE).read_bytes() == b""
        assert holder.poll() is None  # still holding: the refusal came from the lock
    finally:
        _kill(holder)
    assert holder.returncode != 0  # killed, not finished
    with write_lock(work):
        assert stale.is_dir()  # taking the lock deletes nothing; the caller decides
    assert _listing(work) == before


def test_the_same_directory_cannot_be_locked_twice_by_one_process(tmp_path):
    with write_lock(tmp_path), pytest.raises(ContractError, match=CONTENTION), write_lock(tmp_path):
        raise AssertionError("taken twice")


def test_the_lock_is_released_on_exit_and_on_an_exception(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    with write_lock(d):
        pass
    with write_lock(d):  # released by a normal exit
        pass

    class BoomError(Exception):
        pass

    with pytest.raises(BoomError), write_lock(d):
        raise BoomError
    with write_lock(d):  # released by an exception, which still propagates
        pass
    _kill(_start_holder(d, tmp_path / "held"))  # and another process can take it


def test_two_directories_are_locked_independently(tmp_path):
    a, b = tmp_path / "a", tmp_path / "a" / "visual"
    b.mkdir(parents=True)
    with write_lock(a), write_lock(b):
        assert (a / LOCK_FILE).is_file() and (b / LOCK_FILE).is_file()


@pytest.mark.parametrize("code", [errno.ENOLCK, errno.EINVAL, errno.EBADF, errno.EIO])
def test_a_lock_failure_that_is_not_contention_says_so(tmp_path, monkeypatch, code):
    """A filesystem without locks is not "another minegs process" (D42)."""

    def no_locks(fd, op):
        raise OSError(code, os.strerror(code))

    monkeypatch.setattr("fcntl.flock", no_locks)
    monkeypatch.setattr(lock_mod, "_IMPL", lock_mod._POSIX)
    with pytest.raises(ContractError) as ei, write_lock(tmp_path):
        raise AssertionError("locked without a lock")
    msg = _folded(str(ei.value))
    assert f"{NOT_TAKEN} {tmp_path} ({os.strerror(code)});" in msg
    assert "nothing was written or deleted" in msg
    assert CONTENTION not in msg
    assert _listing(tmp_path) == {LOCK_FILE: b""}


@pytest.mark.parametrize("code", [errno.EWOULDBLOCK, errno.EAGAIN])
def test_posix_contention_is_the_blocking_error(tmp_path, monkeypatch, code):
    def held(fd, op):
        raise BlockingIOError(code, os.strerror(code))

    monkeypatch.setattr("fcntl.flock", held)
    monkeypatch.setattr(lock_mod, "_IMPL", lock_mod._POSIX)
    with pytest.raises(ContractError, match=CONTENTION), write_lock(tmp_path):
        raise AssertionError("locked while held")


def test_a_missing_directory_is_not_created(tmp_path):
    gone = tmp_path / "no" / "such"
    with pytest.raises(ContractError) as ei, write_lock(gone):
        raise AssertionError("locked a directory that does not exist")
    msg = _folded(str(ei.value))
    assert f"{NOT_TAKEN} {gone}" in msg and CONTENTION not in msg
    assert not (tmp_path / "no").exists()


def test_the_lock_never_reads_or_rewrites_an_existing_lock_file(tmp_path):
    (tmp_path / LOCK_FILE).write_bytes(b"left by somebody\n")
    with write_lock(tmp_path):
        pass
    assert (tmp_path / LOCK_FILE).read_bytes() == b"left by somebody\n"


def test_the_lock_descriptor_is_not_inherited(tmp_path, monkeypatch):
    seen: list[int] = []
    real = lock_mod._IMPL.lock

    def spy(fd: int) -> None:
        seen.append(fd)
        real(fd)

    monkeypatch.setattr(
        lock_mod,
        "_IMPL",
        lock_mod._Locker(spy, lock_mod._IMPL.unlock, lock_mod._IMPL.is_contention),
    )
    with write_lock(tmp_path):
        assert seen and os.get_inheritable(seen[0]) is False


# ------------------------------------------------- the Windows branch, against a stand-in msvcrt


class _FakeMsvcrt(types.ModuleType):
    LK_UNLCK = 0
    LK_NBLCK = 2

    def __init__(self, fail_errno: int | None) -> None:
        super().__init__("msvcrt")
        self.fail_errno = fail_errno
        self.calls: list[tuple[int, int, int]] = []

    def locking(self, fd: int, mode: int, nbytes: int) -> None:
        self.calls.append((os.lseek(fd, 0, os.SEEK_CUR), mode, nbytes))
        if mode == self.LK_NBLCK and self.fail_errno is not None:
            raise OSError(self.fail_errno, os.strerror(self.fail_errno))


def _windows(monkeypatch, fail_errno: int | None) -> _FakeMsvcrt:
    fake = _FakeMsvcrt(fail_errno)
    monkeypatch.setitem(sys.modules, "msvcrt", fake)
    monkeypatch.setattr(lock_mod, "_IMPL", lock_mod._WINDOWS)
    return fake


def test_windows_locks_and_unlocks_the_first_byte(tmp_path, monkeypatch):
    fake = _windows(monkeypatch, None)
    with write_lock(tmp_path):
        assert fake.calls == [(0, fake.LK_NBLCK, 1)]
    assert fake.calls == [(0, fake.LK_NBLCK, 1), (0, fake.LK_UNLCK, 1)]
    assert (tmp_path / LOCK_FILE).read_bytes() == b""


def test_windows_locks_byte_zero_whatever_the_file_holds(tmp_path, monkeypatch):
    """Every holder must lock the same byte, so the region cannot depend on the file's size."""
    (tmp_path / LOCK_FILE).write_bytes(b"left by somebody\n")
    fake = _windows(monkeypatch, None)
    with write_lock(tmp_path):
        pass
    assert fake.calls == [(0, fake.LK_NBLCK, 1), (0, fake.LK_UNLCK, 1)]
    assert (tmp_path / LOCK_FILE).read_bytes() == b"left by somebody\n"


@pytest.mark.parametrize("code", [errno.EACCES, errno.EDEADLK])
def test_windows_contention_is_eacces_or_edeadlock(tmp_path, monkeypatch, code):
    _windows(monkeypatch, code)
    with pytest.raises(ContractError) as ei, write_lock(tmp_path):
        raise AssertionError("locked while held")
    msg = _folded(str(ei.value))
    assert f"{CONTENTION} {tmp_path};" in msg and NOT_TAKEN not in msg


@pytest.mark.parametrize("code", [errno.EINVAL, errno.EBADF, errno.ENOLCK])
def test_windows_other_failures_are_not_contention(tmp_path, monkeypatch, code):
    _windows(monkeypatch, code)
    with pytest.raises(ContractError) as ei, write_lock(tmp_path):
        raise AssertionError("locked without a lock")
    msg = _folded(str(ei.value))
    assert f"{NOT_TAKEN} {tmp_path} ({os.strerror(code)});" in msg and CONTENTION not in msg
