"""A member of ``publish_set`` too large for memory (docs/PHASE10_CONTRACT.md AD-14, §13.9 "P10-39").

The streamed member goes to a temporary file, gets its name only after every input was hashed
again, and the record comes last. A failure at any point leaves nothing. ``bytes`` members behave
as ``tests/test_phase10_infra.py`` fixes them.
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from minegs.core.errors import ContractError
from minegs.core.publish import Rehash, publish_set, refuse_existing, set_directory
from minegs.site.k2_records import K2ImportRecord
from minegs.site.records import load_set

ROOT = Path(__file__).resolve().parents[1]
SET_ID = "0123456789abcdef"
BLOCKS = [b"head\n", b"\x00\x01" * 3000, b"", b"tail"]
CLOUD = b"".join(BLOCKS)


def _record(published, method):
    return json.dumps({"members": published, "publish_method": method}).encode("utf-8")


def publish(out, members, rehash=(), **hooks):
    return publish_set(out, "k2", SET_ID, members, "rec.json", _record, rehash, **hooks)


def names(directory: Path) -> list[str]:
    return sorted(p.name for p in directory.iterdir())


@pytest.fixture(params=["link", "exclusive_create"])
def method(request, monkeypatch):
    """Both kinds of disk: with hard links and without."""
    if request.param == "exclusive_create":

        def no_link(src, dst):
            raise OSError(errno.EPERM, "Operation not permitted")

        monkeypatch.setattr(os, "link", no_link)
    return request.param


def test_a_streamed_member_is_named_after_the_rehash_and_before_the_record(tmp_path, method):
    out = tmp_path / "out"
    directory = set_directory(out, "k2", SET_ID)
    seen = []

    def cloud():
        yield from BLOCKS
        seen.append(("stream", names(directory)))

    pub = publish(
        out,
        [("a.csv", b"a\n"), ("cloud.ply", cloud), ("b.csv", b"b\n")],
        _after_member=lambda name: seen.append((name, names(directory))),
        _before_rehash=lambda: seen.append(("rehash", names(directory))),
    )
    (_, before), (_, streaming), (_, second), (_, rehash), (_, named) = seen
    assert [name for name, _ in seen] == ["a.csv", "stream", "b.csv", "rehash", "cloud.ply"]
    assert before == ["a.csv"]
    partial = [n for n in streaming if n != "a.csv"]
    assert len(partial) == 1 and partial[0].startswith(".cloud.ply.")
    assert partial[0].endswith(".partial")
    assert second == rehash == sorted(["a.csv", "b.csv", *partial])
    assert named == ["a.csv", "b.csv", "cloud.ply"]  # no record yet, no partial file any more

    assert names(directory) == ["a.csv", "b.csv", "cloud.ply", "rec.json"]
    assert (directory / "cloud.ply").read_bytes() == CLOUD
    want = [("a.csv", b"a\n"), ("cloud.ply", CLOUD), ("b.csv", b"b\n")]
    assert pub.members == tuple((n, hashlib.sha256(d).hexdigest()) for n, d in want)
    rec = json.loads((directory / "rec.json").read_bytes())
    assert rec == {"members": [list(m) for m in pub.members], "publish_method": method}


def _refusing():
    yield BLOCKS[0]
    raise ContractError("the input is refused")


def _failing_read():
    yield BLOCKS[0]
    raise OSError(errno.EIO, "Input/output error")


def _interrupted():
    yield BLOCKS[0]
    raise KeyboardInterrupt


@pytest.mark.parametrize(
    ("stream", "error"),
    [(_refusing, ContractError), (_failing_read, OSError), (_interrupted, KeyboardInterrupt)],
)
def test_an_exception_of_the_stream_passes_through_and_leaves_nothing(
    tmp_path, method, stream, error
):
    out = tmp_path / "made_by_the_call"
    with pytest.raises(error):
        publish(out, [("a.csv", b"a\n"), ("cloud.ply", stream)])
    assert not out.exists()


def test_a_changed_input_or_a_late_exception_leaves_nothing(tmp_path, method):
    src = tmp_path / "map.las"
    src.write_bytes(b"points")
    item = Rehash(src, hashlib.sha256(b"points").hexdigest(), "the K2 file")
    out = tmp_path / "out"
    members = [("cloud.ply", lambda: BLOCKS)]
    with pytest.raises(ContractError, match=r"the K2 file .*map\.las changed after it was read"):
        publish(out, members, [item], _before_rehash=lambda: src.write_bytes(b"other"))
    assert not out.exists()

    def boom(name):
        raise RuntimeError(f"injected after {name}")

    with pytest.raises(RuntimeError, match=r"injected after cloud\.ply"):
        publish(out, members, _after_member=boom)
    assert not out.exists()


@pytest.mark.parametrize("where", ["os.fsync", "write"])
def test_a_full_disk_is_a_refusal_and_leaves_nothing(tmp_path, monkeypatch, where):
    """ENOSPC while the member is written, or when its last bytes go to the disk."""
    real_fdopen = os.fdopen

    def full(*a):
        raise OSError(errno.ENOSPC, "No space left on device")

    class FullDisk:
        def __init__(self, f):
            self._f = f

        def __getattr__(self, name):
            return full if name == "write" else getattr(self._f, name)

    if where == "write":
        monkeypatch.setattr(os, "fdopen", lambda fd, mode: FullDisk(real_fdopen(fd, mode)))
    else:
        monkeypatch.setattr(os, "fsync", full)
    out = tmp_path / "out"
    with pytest.raises(ContractError, match=r"cannot write .*cloud\.ply.*No space left"):
        publish(out, [("cloud.ply", lambda: BLOCKS)])
    assert not out.exists()


def test_a_copy_that_does_not_fit_leaves_nothing(tmp_path, monkeypatch):
    """Without hard links the finished file is copied; a disk that fills then leaves nothing."""

    def no_link(src, dst):
        raise OSError(errno.EPERM, "Operation not permitted")

    def full(src, dst, length):
        dst.write(b"half")
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "link", no_link)
    monkeypatch.setattr("minegs.core.publish.shutil.copyfileobj", full)
    out = tmp_path / "out"
    with pytest.raises(ContractError, match=r"cannot publish .*cloud\.ply.*No space left"):
        publish(out, [("cloud.ply", lambda: BLOCKS)])
    assert not out.exists()


def test_a_name_that_appears_while_streaming_is_never_overwritten(tmp_path, method):
    """AD-14: another process made the target name meanwhile. The set is refused, that file keeps
    its bytes and its directory, and no record or partial file is left."""
    out = tmp_path / "out"
    target = set_directory(out, "k2", SET_ID) / "cloud.ply"

    def cloud():
        yield from BLOCKS
        target.write_bytes(b"of another process")

    with pytest.raises(ContractError, match=r"already computed at .*cloud\.ply"):
        publish(out, [("cloud.ply", cloud)])
    assert names(target.parent) == ["cloud.ply"]
    assert target.read_bytes() == b"of another process"


def test_a_killed_child_leaves_an_incomplete_directory(tmp_path):
    """P10-T118 (b): killed after the cloud got its name: a consumer says 미완료, a rerun is
    refused by name, and nothing deletes the directory."""
    out = tmp_path / "out"
    code = (
        "import os, sys\n"
        "from minegs.core.publish import publish_set\n"
        "publish_set(sys.argv[1], 'k2', sys.argv[2], [('k2_SOURCE.ply', lambda: [b'ply'])],\n"
        "            'k2_import.json', lambda m, k: b'{}', _after_member=lambda n: os._exit(17))\n"
    )
    res = subprocess.run(
        [sys.executable, "-c", code, str(out), SET_ID],
        cwd=ROOT,
        capture_output=True,
        timeout=120,
        check=False,
    )
    assert res.returncode == 17, res.stderr
    leftover = out / f"k2_{SET_ID}"
    with pytest.raises(ContractError, match=r"incomplete \(미완료\).*no k2_import\.json"):
        load_set(leftover, K2ImportRecord)
    with pytest.raises(ContractError, match=r"already computed at .*미완료"):
        refuse_existing(out, "k2", SET_ID, "k2_import.json")
    assert names(leftover) == ["k2_SOURCE.ply"]


def test_a_member_is_bytes_or_a_stream(tmp_path):
    with pytest.raises(TypeError, match="bytes, or a callable"):
        publish(tmp_path / "out", [("cloud.ply", "text")])
    assert not (tmp_path / "out").exists()
