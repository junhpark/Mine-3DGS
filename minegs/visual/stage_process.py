"""A frame or SfM stage of ``visual run`` in a child interpreter that holds the write locks
(docs/PHASE9_CONTRACT.md §4.1, §6, AD-10, #18).

Phase 3 starts ffmpeg (frame extraction) and COLMAP (SfM) itself, with ``subprocess`` defaults
(``close_fds=True``), and Phase 3 is not changed (#18): neither tool holds a descriptor of
WORKDIR's write lock. Were the ``visual run`` process killed by SIGKILL while such a tool still
wrote into ``frameset.partial/`` or ``sfm.partial/``, the OS would release the lock at once, and
the next lock holder would remove, as a dead process's leftover (§4.1), a ``.partial`` that a live
tool still writes into by path.

So on POSIX a stage that starts one of those tools runs in a **stage process**: this interpreter
(``sys.executable``) calling Phase 3's ``build_frameset`` or ``run_sfm`` unchanged, handed every
write lock this process holds (``held_lock_fds``, as the native trainer is). The stage process
waits for its tool, so the lock stays taken until the tool has ended and the stage process has
exited, whatever happens to the ``visual run`` process meanwhile. The ``visual run`` process waits
for the stage process and then renames or removes the ``.partial`` itself (AD-10).

* The result comes back on a pipe as one JSON object: done, or the error the stage raised,
  which is raised again here as the same kind (a minegs error of the same class and text,
  ffmpeg's ``CalledProcessError``, an ``OSError``, ``KeyboardInterrupt``); anything else is a
  ``RuntimeError`` carrying the stage process's traceback (exit 1, a bug, §6).
* The stage process runs this process's minegs package: its program puts that package first when
  its own ``sys.path`` would find another, and it refuses to run a stage under any other one.
* On an interrupt (or any other exception while waiting) the stage process is given SIGINT, which
  Phase 3 answers by killing its tool (``subprocess.run`` for a ``--kind video360`` file's
  extraction and for COLMAP; the sample decoder of a ``--kind video`` file, Phase 10 P10-33, kills
  ffmpeg and waits for it), then ``STAGE_STOP_GRACE`` seconds, then SIGKILL; the exception goes on
  once the stage process is reaped.

Limits, recorded (§12): a SIGKILL of the stage process itself leaves its tool running without the
lock (this process then reports the stage process's end and removes the ``.partial``, and the next
lock holder may meet the tool's late writes); ``subprocess.run`` kills its tool on an interrupt but
does not wait for it to be gone (the ``--kind video`` sample decoder does wait); native Windows runs
the stage in this process (no descriptor can be handed to a child there, see
``minegs.visual.lock``).
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import traceback
from pathlib import Path
from typing import Any

import minegs
from minegs.core import errors as errors_mod
from minegs.core.errors import ContractError, MinegsError
from minegs.visual.lock import held_lock_fds

#: Seconds a stage process gets to stop once the interrupt is passed on to it, before SIGKILL.
STAGE_STOP_GRACE = 10.0
#: The stages a stage process runs (``minegs.visual.run.run_stage_in_child``).
STAGE_NAMES: tuple[str, ...] = ("frameset", "sfm")

#: The stage process's program (``python -c``; argv[1] is the minegs package directory of the
#: process that starts it). ``-c`` puts the working directory first on ``sys.path``; it is taken
#: out again so that nothing there can stand in for a module. When the interpreter's own path
#: would find another minegs first (the starting process put its own on ``sys.path`` in code),
#: that package's parent directory goes first; ``child_main`` then checks the package it runs.
_BOOT = (
    "import sys\n"
    "if not getattr(sys.flags, 'safe_path', False):\n"
    "    del sys.path[0]\n"
    "import importlib.util\n"
    "from pathlib import Path\n"
    "spec = importlib.util.find_spec('minegs')\n"
    "if spec is None or spec.origin is None or str(Path(spec.origin).resolve().parent) != "
    "sys.argv[1]:\n"
    "    sys.path.insert(0, str(Path(sys.argv[1]).parent))\n"
    "from minegs.visual.stage_process import child_main\n"
    "sys.exit(child_main(sys.argv[1:]))\n"
)


def _package_dir() -> str:
    """The minegs package this process runs (the stage process must run the same one)."""
    return str(Path(minegs.__file__).resolve().parent)


# ---------------------------------------------------------------- errors across the pipe


def _simple(value: Any) -> bool:
    return value is None or isinstance(value, (str, int, float, bool))


def encode_error(e: BaseException) -> dict[str, Any]:
    """What the stage process sends for an exception the stage raised (JSON-ready)."""
    if isinstance(e, KeyboardInterrupt):
        return {"kind": "interrupt"}
    if isinstance(e, subprocess.CalledProcessError):
        cmd = e.cmd if isinstance(e.cmd, str) else [os.fsdecode(c) for c in e.cmd]
        return {"kind": "called_process", "returncode": e.returncode, "cmd": cmd}
    if isinstance(e, MinegsError):
        # The nearest class of minegs.core.errors keeps the exit code (run_guarded, §6).
        cls = next(c for c in type(e).__mro__ if c.__module__ == errors_mod.__name__)
        attrs = {k: v for k, v in vars(e).items() if isinstance(k, str) and _simple(v)}
        return {"kind": "minegs", "class": cls.__name__, "message": str(e), "attrs": attrs}
    if isinstance(e, OSError):
        return {
            "kind": "os",
            "errno": e.errno,
            "strerror": e.strerror,
            "filename": None if e.filename is None else os.fsdecode(e.filename),
            "message": str(e),
        }
    return {
        "kind": "other",
        "class": f"{type(e).__module__}.{type(e).__qualname__}",
        "message": str(e),
        "traceback": "".join(traceback.format_exception(type(e), e, e.__traceback__)),
    }


def decode_error(stage: str, err: dict[str, Any]) -> BaseException:
    """The exception to raise here for what the stage process sent (``encode_error``)."""
    kind = err.get("kind")
    if kind == "interrupt":
        return KeyboardInterrupt()
    if kind == "called_process":
        return subprocess.CalledProcessError(int(err["returncode"]), err["cmd"])
    if kind == "minegs":
        cls = getattr(errors_mod, str(err.get("class")), None)
        if not (isinstance(cls, type) and issubclass(cls, MinegsError)):
            cls = MinegsError
        e = cls.__new__(cls)
        Exception.__init__(e, str(err["message"]))
        for key, value in dict(err.get("attrs") or {}).items():
            setattr(e, key, value)
        return e
    if kind == "os":
        if err.get("errno") is None:
            return OSError(str(err.get("message")))
        return OSError(int(err["errno"]), err.get("strerror"), err.get("filename"))
    return RuntimeError(
        f"the {stage} stage's process failed: {err.get('class')}: {err.get('message')}\n"
        f"{err.get('traceback', '')}"
    )


def _no_result(stage: str, code: int) -> ContractError:
    how = f"was ended by signal {-code}" if code < 0 else f"ended with exit code {code}"
    return ContractError(
        f"the {stage} stage's process {how} and gave no result (its error output, if any, is "
        f"above); the {stage} stage is not written"
    )


def _result(stage: str, data: bytes, code: int) -> None:
    try:
        result = json.loads(data.decode("utf-8", errors="replace")) if data else None
    except ValueError:
        result = None
    if not isinstance(result, dict):
        raise _no_result(stage, code)
    if result.get("ok") is True:
        return
    raise decode_error(stage, dict(result.get("error") or {}))


# ---------------------------------------------------------------- this process's side


def _stop(proc: subprocess.Popen[bytes]) -> None:
    """Pass the interrupt on (Phase 3 then kills its tool), give the stage process
    ``STAGE_STOP_GRACE`` seconds, then kill it; return once it is reaped."""
    try:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
        proc.wait(timeout=STAGE_STOP_GRACE)
    except subprocess.TimeoutExpired:
        pass
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def run_stage_process(stage: str, request: dict[str, Any]) -> None:
    """Run ``stage`` (``"frameset"`` or ``"sfm"``) of the ``visual run`` request ``request``
    (``minegs.visual.run.request_payload``) in a stage process; return when it is done, or raise
    what it raised. The caller holds WORKDIR's write lock, and the stage process holds it too."""
    if stage not in STAGE_NAMES:
        raise ContractError(f"unknown stage {stage!r} (one of: {', '.join(STAGE_NAMES)})")
    locks = held_lock_fds()
    if not locks:
        raise ContractError(
            f"the {stage} stage runs only under its WORKDIR's write lock "
            "(docs/PHASE9_CONTRACT.md §4.1); it did not run"
        )
    payload = json.dumps({"stage": stage, "request": request})
    read_fd, write_fd = os.pipe()
    with open(read_fd, "rb") as reader:
        try:
            proc = subprocess.Popen(
                [sys.executable, "-c", _BOOT, _package_dir(), str(write_fd), payload],
                stdin=subprocess.DEVNULL,
                pass_fds=(*locks, write_fd),
            )
        except OSError as e:
            raise ContractError(
                f"could not start the {stage} stage's process ({e}); the {stage} stage did not run"
            ) from e
        finally:
            os.close(write_fd)
        try:
            data = reader.read()
            code = proc.wait()
        except BaseException:
            _stop(proc)
            raise
    _result(stage, data, code)


# ---------------------------------------------------------------- the stage process's side


def child_main(argv: list[str]) -> int:
    """The stage process: run the stage, send the outcome on the pipe, exit (0 done, 1 not)."""
    package_dir, fd, payload = argv
    outcome: dict[str, Any] = {"ok": True}
    try:
        here = _package_dir()
        if here != package_dir:
            raise ContractError(
                f"this stage process imports minegs from {here}, not {package_dir} as the "
                "visual run that started it; the stage did not run"
            )
        data = json.loads(payload)
        from minegs.visual.run import run_stage_in_child

        run_stage_in_child(str(data["stage"]), dict(data["request"]))
    except BaseException as e:  # every outcome is sent back, interrupts too
        # A second interrupt must not cut the report short.
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        outcome = {"ok": False, "error": encode_error(e)}
    try:
        with open(int(fd), "wb") as out:
            out.write(json.dumps(outcome).encode("ascii"))
    except OSError:
        pass  # the visual run that waited for this result is gone; nobody reads it
    return 0 if outcome["ok"] else 1


__all__ = [
    "STAGE_NAMES",
    "STAGE_STOP_GRACE",
    "child_main",
    "decode_error",
    "encode_error",
    "run_stage_process",
]
