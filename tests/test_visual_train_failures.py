"""``visual train``: the command, the failure paths of the gate, write-once, CUDA, the native route
(Phase 9 V1, WP3b; docs/PHASE9_CONTRACT.md §4.2, §5.3, §6, §7, AD-9, AD-10).

* The CLI ``minegs visual train FRAMESET_DIR SFM_DIR OUT_ROOT --profile … [--data-factor …]``:
  its exit codes (``run_guarded``: 2 for every refusal and handled failure, never 1), its
  usage errors, its success lines and the ``NOT_METRIC_BANNER`` line.
* V-T15, V-T16 through the gate (nothing written, OUT_ROOT never created), V-T22 (V1) write-once
  (target exists; a crash before ``visual.json`` leaves only a ``.partial`` no reader takes),
  V-T23 (train part) CUDA, V-T52 a handled training failure, V-T61 (train part) the data factor.
* The §7 rows without a V-T number: a rename failure, ``trainer/ply`` that cannot be removed, a
  Gaussian property violation, a stray unlabelled PLY, the ``.jpg`` mode PNG set, no final PLY,
  ``.jpeg`` frames, an interrupt, and the stale ``.partial`` a later run removes and prints;
  one recorded limit: ``.jpg`` photos in sub-folders fail inside the trainer (handled).
* Final review: a ``frameset.partial/`` or ``sfm.partial/`` is refused as an input however the
  path names it (AD-10), and V-T12, V-T14, V-T16, V-T17, V-T18, V-T20, V-T22 and V-T24 are
  asserted through the command too: exit 2, not 1, with their wording (§8).
* The native route, host-independent: a fixture trainer file in ``tmp_path`` stands for the
  pinned upstream one, the CUDA probe is patched, and ``NativeTrainer`` is replaced by a recorder
  that hands the command to the trainer stand-in. No test reads a file outside ``tmp_path``.

The CLI has no way to substitute the trainer (§5.3 8): a CLI run that reaches training goes
through the native route above, in process.
"""

from __future__ import annotations

import errno
import os
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError, NoGpuError
from minegs.core.provenance import sha256_file
from minegs.ingest.video.build import build_frameset
from minegs.ingest.video.sfm.models import SfmRecord
from minegs.ingest.video.sfm.run import run_sfm
from minegs.train.backends.gsplat import PINNED_GSPLAT
from minegs.visual import records as records_mod
from minegs.visual import train as train_mod
from minegs.visual import trainer_input as ti_mod
from minegs.visual.lock import LOCK_FILE
from minegs.visual.records import VISUAL_FILE, VisualRunRecord, check_visual, find_visual_runs
from minegs.visual.train import FAILED_LOG_SUFFIX, TAIL_LINES, prepare_visual_training, train_visual
from minegs.viz.wording import NOT_METRIC_BANNER, visual_violations
from typer.testing import CliRunner

from visual_fakes import (
    StandInSfm,
    StandInTrainer,
    build_inputs,
    plant_bin_component,
    textured_frames,
    upstream_ply_bytes,
    visual_sfm_options,
)

runner = CliRunner()

SOURCE_OF = {"video": "file", "image_set": "folder", "video360": "file"}
#: A fixed, well-formed visual id for the write-once cases (``make_id`` patched).
FIXED_ID = "visual_20261217_abcdef"
STAND_IN_LAST_LINE = "[stand_in_trainer] exiting with code 1 during training"
_BOX = re.compile("[\u2500-\u257f]")
#: SGR colour codes. Typer forces a colour terminal when GITHUB_ACTIONS / FORCE_COLOR /
#: PY_COLORS is set, and its help and usage panels then split option names such as "--profile"
#: into "-" and "-profile" with codes between them (as tests/test_change_pair_cli.py notes).
_SGR = re.compile(r"\x1b\[[0-9;]*m")


def _folded(text: object) -> str:
    return " ".join(str(text).split())


def _plain(text: str) -> str:
    """CLI output with colour codes and rich's box drawing removed and whitespace folded (rich
    wraps and boxes usage errors)."""
    return _folded(_BOX.sub(" ", _SGR.sub("", text)))


@pytest.fixture(autouse=True)
def _no_host_trainer(tmp_path, monkeypatch):
    """Host-independent trainer lookup: ``MINEGS_GSPLAT_TRAINER`` names a file that does not
    exist, so no test finds whatever upstream script the host has (§5.3 8)."""
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(tmp_path / "no_such_trainer.py"))
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)


@pytest.fixture(scope="module")
def _built(tmp_path_factory):
    return {"root": tmp_path_factory.mktemp("failure_inputs"), "trees": {}}


@pytest.fixture
def make(_built, tmp_path):
    """``make(kind, **build_inputs kwargs)`` -> (frameset_dir, sfm_dir): a fresh copy of inputs
    built once per module for each distinct request."""

    def _make(kind: str = "video", **kw) -> tuple[Path, Path]:
        kw.setdefault("source", SOURCE_OF[kind])
        key = repr((kind, sorted((k, repr(v)) for k, v in kw.items())))
        trees = _built["trees"]
        if key not in trees:
            root = _built["root"] / f"b{len(trees)}"
            build_inputs(root, kind, **kw)
            trees[key] = root
        dst = tmp_path / f"in{len(list(tmp_path.glob('in*')))}"
        shutil.copytree(trees[key], dst)
        return dst / "frameset", dst / "sfm"

    return _make


def _train(fs: Path, sfm: Path, out: Path, trainer=None, **kw):
    trainer = trainer if trainer is not None else StandInTrainer()
    profile = kw.pop("profile", "preview")
    rec, d = train_visual(fs, sfm, out, profile=profile, trainer_executor=trainer, **kw)
    return rec, d, trainer


def _cli(fs: Path, sfm: Path, out: Path, *extra: str):
    return runner.invoke(app, ["visual", "train", str(fs), str(sfm), str(out), *extra])


def _names(root: Path) -> list[str]:
    return sorted(p.name for p in root.iterdir())


def _left_after_failure(out: Path, *, trainer_started: bool) -> Path | None:
    """A handled failure leaves the lock file and, once the trainer started, one failed log;
    never a ``.partial`` and never a run directory (AD-10). Returns the failed log."""
    logs = sorted(out.glob(f"visual_*{FAILED_LOG_SUFFIX}"))
    assert not list(out.glob("visual_*.partial"))
    assert [p for p in out.iterdir() if p.is_dir()] == []
    assert _names(out) == sorted([LOCK_FILE, *(p.name for p in logs)])
    assert len(logs) == (1 if trainer_started else 0)
    assert find_visual_runs(out) == []
    return logs[0] if logs else None


# ---------------------------------------------------------------- the native route, any host

_FIXTURE_TRAINER = "# fixture trainer file: its digest stands for the pinned upstream one\n"


class NativeSeam:
    """What replaces ``NativeTrainer`` in a test: records the command the gate hands the native
    trainer, then lets ``stand_in`` (a ``StandInTrainer``) do upstream's part."""

    def __init__(self, script: Path) -> None:
        self.script = script
        self.stand_in = StandInTrainer()
        self.calls: list[tuple[list[str], dict[str, str]]] = []

    def factory(self):
        seam = self

        class Recorder:
            name = "native"

            def __call__(self, argv, env, log_path):
                seam.calls.append((list(argv), dict(env)))
                return seam.stand_in(argv, env, log_path)

        return Recorder()


@pytest.fixture
def native(tmp_path, monkeypatch):
    """The native route on a CPU host: a fixture trainer file in ``tmp_path`` is the pinned one,
    CUDA is reported available, gsplat is absent, and ``NativeTrainer`` is the recorder."""
    script = tmp_path / "trainer_file" / "simple_trainer.py"
    script.parent.mkdir()
    script.write_text(_FIXTURE_TRAINER, encoding="utf-8")
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(script))
    monkeypatch.setattr(train_mod, "UPSTREAM_TRAINER_SHA256", sha256_file(script))
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: True)
    monkeypatch.setattr(train_mod, "gsplat_version", lambda: None)
    monkeypatch.setattr(train_mod, "cuda_gpu_model", lambda: None)
    seam = NativeSeam(script)
    monkeypatch.setattr(train_mod, "NativeTrainer", seam.factory)
    return seam


def test_the_native_route_runs_the_pinned_file_with_this_interpreter(make, tmp_path, native):
    fs, sfm = make("video")
    out = tmp_path / "out"
    rec, d = train_visual(fs, sfm, out, profile="preview")
    ((argv, env),) = native.calls
    assert argv[0] == sys.executable and argv[1] == str(native.script)
    assert env["CUDA_VISIBLE_DEVICES"] == "0"
    assert rec.execution.runner == "native"
    assert rec.execution.real_training_execution is False  # gsplat is not the pinned one here
    assert rec.execution.torch_cuda_available is True
    assert rec.execution.gpu_model is None
    assert rec.trainer.upstream_trainer_sha256 == sha256_file(native.script)
    assert rec.trainer.argv[:2] == ["<python>", "<upstream_trainer>"]
    assert check_visual(d) == rec


@pytest.mark.parametrize(
    ("gsplat", "real"),
    [(PINNED_GSPLAT, True), ("1.5.3+pt24cu124", False), (None, False)],
)
def test_the_native_route_records_real_training_only_with_the_pinned_gsplat(
    make, tmp_path, native, monkeypatch, gsplat, real
):
    """AD-9: real training is the native runner, the pinned trainer file, the pinned gsplat
    (compared as a string: a release wheel's ``1.5.3+pt…`` is not it, §2.4 W1a) and a CUDA
    device. The record's own cross-check is pointed at the fixture file's digest too."""
    monkeypatch.setattr(train_mod, "gsplat_version", lambda: gsplat)
    monkeypatch.setattr(train_mod, "cuda_gpu_model", lambda: "stand-in device 0")
    monkeypatch.setattr(records_mod, "UPSTREAM_TRAINER_SHA256", sha256_file(native.script))
    fs, sfm = make("image_set")
    rec, d = train_visual(fs, sfm, tmp_path / "out", profile="preview")
    assert rec.execution.real_training_execution is real
    assert rec.execution.gpu_model == "stand-in device 0"
    assert rec.trainer.gsplat_version == gsplat
    assert check_visual(d) == rec


def test_a_trainer_file_that_is_not_the_pinned_one_is_refused(make, tmp_path, native, monkeypatch):
    other = tmp_path / "other" / "simple_trainer.py"
    other.parent.mkdir()
    data = bytearray(native.script.read_bytes())
    data[0] ^= 0x01  # one byte changed
    other.write_bytes(bytes(data))
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(other))
    fs, sfm = make("video")
    out = tmp_path / "out"
    with pytest.raises(ContractError) as e:
        train_visual(fs, sfm, out, profile="preview")
    msg = _folded(e.value)
    assert f"hashes to {sha256_file(other)}, not the pinned upstream trainer" in msg
    assert "nothing was written" in msg
    assert native.calls == []
    assert not out.exists()


@pytest.mark.parametrize("where", ["missing", "directory"])
def test_a_trainer_file_that_is_not_there_is_refused(make, tmp_path, native, monkeypatch, where):
    target = tmp_path / "elsewhere" / "simple_trainer.py"
    if where == "directory":
        target.mkdir(parents=True)
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(target))
    fs, sfm = make("video")
    out = tmp_path / "out"
    with pytest.raises(ContractError) as e:
        train_visual(fs, sfm, out, profile="preview")
    msg = _folded(e.value)
    if where == "missing":
        assert f"gsplat trainer not found at {target}" in msg
    else:
        assert f"the upstream trainer {target} is not a file; nothing was written" in msg
    assert native.calls == []
    assert not out.exists()


# ---------------------------------------------------------------- the CLI


@pytest.mark.parametrize(
    ("kind", "option", "factor"),
    [("video", None, 4), ("image_set", "2", 2), ("video360", None, 1)],
)
def test_visual_train_writes_one_run_and_ends_with_the_banner(
    make, tmp_path, native, kind, option, factor
):
    fs, sfm = make(kind)
    out = tmp_path / "out"
    extra = ["--profile", "preview"] + ([] if option is None else ["--data-factor", option])
    res = _cli(fs, sfm, out, *extra)
    assert res.exit_code == 0, res.output
    ((rec, d),) = find_visual_runs(out)
    assert d == out.absolute() / rec.visual_id
    ((argv, _env),) = native.calls
    assert argv[argv.index("--data_factor") + 1] == str(factor)
    assert rec.trainer_input.data_factor == rec.trainer.profile.data_factor == factor

    lines = [ln.rstrip() for ln in res.output.splitlines() if ln.strip()]
    assert lines == [
        f"visual run {rec.visual_id} written to {d}",
        "real_training_execution: false (runner native)",
        f"profile preview, data_factor {factor}, {rec.trainer_input.images} images, "
        f"{rec.model.gaussian_count} Gaussians",
        NOT_METRIC_BANNER,
    ]
    assert _folded(res.output).count(NOT_METRIC_BANNER) == 1
    # §5.2 over what the command says (its paths are the caller's words, set aside).
    said = [ln.replace(str(d), "<run>") for ln in lines if ln != NOT_METRIC_BANNER]
    assert visual_violations(said) == []


@pytest.mark.parametrize(
    ("kind", "value"),
    [("video360", "2"), ("video360", "4"), ("video", "1"), ("image_set", "1")],
)
def test_vt61_a_data_factor_outside_the_kind_s_set_is_refused_before_anything(
    make, tmp_path, monkeypatch, kind, value
):
    """V-T61 (train part): §5.7's per-kind set, from the frame set's kind. A data refusal comes
    before the CUDA refusal (§6), so the probe is reported False here."""
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: False)
    fs, sfm = make(kind)
    out = tmp_path / "out"
    res = _cli(fs, sfm, out, "--profile", "preview", "--data-factor", value)
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert f"--data-factor {value} is not allowed for kind {kind}" in text
    assert "nothing was written" in text
    assert "CUDA" not in text and NOT_METRIC_BANNER not in text
    assert not out.exists()
    with pytest.raises(ContractError, match=f"--data-factor {value} is not allowed for kind"):
        _train(fs, sfm, out, data_factor=int(value))
    assert not out.exists()


@pytest.mark.parametrize(
    ("kind", "requested", "factor"),
    [
        ("video", None, 4),
        ("image_set", None, 4),
        ("video360", None, 1),
        ("video", 2, 2),
        ("image_set", 2, 2),
        ("video", 4, 4),
        ("video360", 1, 1),
    ],
)
def test_vt61_the_data_factor_reaches_the_trainer_and_the_record(
    make, tmp_path, kind, requested, factor
):
    fs, sfm = make(kind)
    rec, d, st = _train(fs, sfm, tmp_path / "out", data_factor=requested)
    argv = st.calls[0][0]
    assert argv.count("--data_factor") == 1
    assert argv[argv.index("--data_factor") + 1] == str(factor)
    assert rec.trainer.profile.data_factor == factor
    assert rec.trainer_input.data_factor == factor
    assert (d / "trainer_input" / f"images_{factor}").is_dir() == (factor > 1)


@pytest.mark.parametrize(
    ("extra", "fragment"),
    [
        (["--profile", "preview", "--data-factor", "3"], "Invalid value for '--data-factor'"),
        (["--profile", "preview", "--data-factor", "0"], "Invalid value for '--data-factor'"),
        (["--profile", "preview", "--data-factor", "four"], "Invalid value for '--data-factor'"),
        (["--profile", "light"], "Invalid value for '--profile'"),
        (["--profile", "Preview"], "Invalid value for '--profile'"),
        ([], "Missing option '--profile'"),
    ],
)
def test_options_outside_the_command_s_choices_are_usage_errors(make, tmp_path, extra, fragment):
    fs, sfm = make("video")
    out = tmp_path / "out"
    res = _cli(fs, sfm, out, *extra)
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert fragment in _plain(res.output)
    assert not out.exists()


def test_the_help_says_nothing_the_wording_guard_refuses():
    for argv in (["visual", "--help"], ["visual", "train", "--help"]):
        res = runner.invoke(app, argv)
        assert res.exit_code == 0, res.output
        text = _SGR.sub("", res.output)
        assert "metric" not in text.lower()
        assert visual_violations([_plain(text), *text.splitlines()]) == []
    assert "--data-factor" in _plain(runner.invoke(app, ["visual", "train", "--help"]).output)


# ---------------------------------------------------------------- V-T23 (train part): CUDA


@pytest.mark.parametrize(
    ("probe", "why"),
    [(False, "torch.cuda.is_available() is False"), (None, "torch does not import here")],
)
def test_vt23_visual_train_without_cuda_is_refused_and_writes_nothing(
    make, tmp_path, monkeypatch, probe, why
):
    """The CLI never substitutes the trainer, so it always checks CUDA (§5.3 9). The probe is
    patched so that a host with a GPU tests the same thing."""
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: probe)
    fs, sfm = make("video")
    out = tmp_path / "out"
    res = _cli(fs, sfm, out, "--profile", "preview")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert f"CUDA is not available ({why})" in text
    assert "nothing was written" in text and NOT_METRIC_BANNER not in text
    assert not out.exists()

    with pytest.raises(NoGpuError) as e:
        train_visual(fs, sfm, out, profile="preview", trainer_executor=None)
    assert f"CUDA is not available ({why})" in _folded(e.value)
    assert not out.exists()
    with pytest.raises(NoGpuError):
        prepare_visual_training(fs, sfm, profile="preview")


def test_an_injected_trainer_needs_no_cuda(make, tmp_path, monkeypatch):
    """§5.3 9: the CUDA check is the native trainer's precondition only; the injected run still
    records the real probe."""
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: False)
    fs, sfm = make("video")
    rec, _, _ = _train(fs, sfm, tmp_path / "out")
    assert rec.execution.torch_cuda_available is False
    assert rec.execution.real_training_execution is False


# ---------------------------------------------------------------- V-T15, V-T16 through the gate


def test_vt15_a_factor_that_does_not_divide_the_cameras_writes_nothing(make, tmp_path):
    fs, sfm = make("video", size=(66, 50))
    out = tmp_path / "out"
    st = StandInTrainer()
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=st)
    msg = _folded(e.value)
    assert "data_factor 4 does not divide camera 1 66x50" in msg
    assert "nothing was written" in msg
    assert not out.exists()
    assert st.calls == []
    rec, _, _ = _train(fs, sfm, out, data_factor=2)  # the factor that divides is accepted
    assert rec.trainer_input.data_factor == 2


def test_vt16_an_sfm_without_points_writes_nothing(make, tmp_path):
    fs, sfm = make("video", sfm=StandInSfm(points=0))
    out = tmp_path / "out"
    st = StandInTrainer()
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=st)
    msg = _folded(e.value)
    assert "has no 3D points (3 registered images)" in msg
    assert "nothing was written" in msg
    assert not out.exists()
    assert st.calls == []


# ---------------------------------------------------------------- V-T22 (V1): write-once


@pytest.mark.parametrize("target", ["directory", "empty_directory", "file", "dangling_symlink"])
def test_vt22_an_existing_target_is_refused_and_left_as_it_is(make, tmp_path, monkeypatch, target):
    monkeypatch.setattr(train_mod, "make_id", lambda kind: FIXED_ID)
    fs, sfm = make("video")
    out = tmp_path / "out"
    out.mkdir()
    final = out / FIXED_ID
    if target == "directory":
        final.mkdir()
        (final / "keep.txt").write_text("not a visual run\n", encoding="utf-8")
    elif target == "empty_directory":
        final.mkdir()
    elif target == "file":
        final.write_bytes(b"a file\n")
    else:
        final.symlink_to(tmp_path / "nowhere")
    before = {p.name: (p.is_symlink(), p.is_dir()) for p in out.iterdir()}
    st = StandInTrainer()
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=st)
    msg = _folded(e.value)
    assert f"{final} already exists" in msg and "nothing was written" in msg
    assert st.calls == []  # refused before the trainer
    assert {p.name: (p.is_symlink(), p.is_dir()) for p in out.iterdir() if p.name != LOCK_FILE} == (
        before
    )
    if target == "directory":
        assert _names(final) == ["keep.txt"]
        assert (final / "keep.txt").read_text(encoding="utf-8") == "not a visual run\n"
    if target == "empty_directory":
        assert _names(final) == []
    assert not (out / f"{FIXED_ID}.partial").exists()
    assert not (out / f"{FIXED_ID}{FAILED_LOG_SUFFIX}").exists()


class _Crash(BaseException):
    """A crash the gate does not handle (not a MinegsError, not KeyboardInterrupt)."""


def test_vt22_a_crash_before_visual_json_leaves_only_a_partial_no_reader_takes(
    make, tmp_path, monkeypatch, native
):
    fs, sfm = make("video")
    out = tmp_path / "out"

    def crash(self, path):
        raise _Crash(f"crashed before writing {path}")

    with monkeypatch.context() as m:
        m.setattr(train_mod, "make_id", lambda kind: FIXED_ID)
        m.setattr(VisualRunRecord, "save", crash)
        with pytest.raises(_Crash):
            _train(fs, sfm, out)
    partial = out / f"{FIXED_ID}.partial"
    assert _names(out) == sorted([LOCK_FILE, partial.name])
    assert _names(partial) == ["log", "model", "trainer", "trainer_input"]
    assert not (partial / VISUAL_FILE).exists()
    with pytest.raises(ContractError, match="unfinished write, not a visual run"):
        check_visual(partial)
    assert find_visual_runs(out) == []
    looks_final = tmp_path / "copied" / FIXED_ID
    shutil.copytree(partial, looks_final)
    with pytest.raises(ContractError, match=f"not a visual run \\(no {VISUAL_FILE}\\)"):
        check_visual(looks_final)

    # The crashed process is gone (its lock with it): the next `visual train` removes the
    # leftover and says so; a directory that is not a visual run's .partial stays.
    (out / "foo.partial").mkdir()
    res = _cli(fs, sfm, out, "--profile", "preview")
    assert res.exit_code == 0, res.output
    assert (
        f"removed {partial.absolute()}: an unfinished visual run left by a process that no "
        "longer runs"
    ) in res.output.splitlines()
    assert not partial.exists()
    assert (out / "foo.partial").is_dir()
    ((rec, _d),) = find_visual_runs(out)
    assert rec.visual_id != FIXED_ID


def test_a_failed_rename_leaves_the_partial_and_the_next_run_removes_it(
    make, tmp_path, monkeypatch
):
    """AD-10's one exception: the final rename fails → ContractError, the complete ``.partial``
    stays (not a result), no retry; the next holder of the lock removes it."""
    fs, sfm = make("video")
    out = tmp_path / "out"
    real_replace = os.replace
    tries: list[str] = []

    def replace(src, dst, *a, **kw):
        if Path(src).name.endswith(".partial") and Path(src).parent == out.absolute():
            tries.append(Path(src).name)
            raise OSError(errno.EACCES, "held open by another process", str(src))
        return real_replace(src, dst, *a, **kw)

    with monkeypatch.context() as m:
        m.setattr(train_mod.os, "replace", replace)
        with pytest.raises(ContractError) as e:
            _train(fs, sfm, out)
    (partial,) = out.glob("visual_*.partial")
    msg = _folded(e.value)
    assert f"could not rename {partial} to {out.absolute() / partial.name[: -len('.partial')]}" in (
        msg
    )
    assert "is left in place and is not a visual run" in msg
    assert tries == [partial.name]  # no retry
    assert _names(out) == sorted([LOCK_FILE, partial.name])
    assert (partial / VISUAL_FILE).is_file()  # complete, and still not a result
    with pytest.raises(ContractError, match="unfinished write"):
        check_visual(partial)
    assert find_visual_runs(out) == []

    said: list[str] = []
    _rec, d, _ = _train(fs, sfm, out, echo=said.append)
    assert not partial.exists()
    assert [s for s in said if str(partial) in s and "removed" in s] == [said[0]]
    check_visual(d)


# ---------------------------------------------------------------- V-T52: a handled training failure


def test_vt52_a_trainer_that_fails_leaves_a_failed_log_and_no_partial(make, tmp_path):
    fs, sfm = make("video")
    out = tmp_path / "out"
    said: list[str] = []
    st = StandInTrainer(exit_code=1)
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=st, echo=said.append)
    assert "the trainer exited with code 1; no result was written" in _folded(e.value)
    assert st.exit_codes == [1]
    failed = _left_after_failure(out, trainer_started=True)
    assert failed is not None
    log = failed.read_text(encoding="utf-8").splitlines()
    assert log[0].startswith("[stand_in_trainer] in-process stand-in")
    assert log[-1] == STAND_IN_LAST_LINE
    assert said[0] == f"trainer log kept as {failed}; its last {len(log)} lines:"
    assert said[1:] == log
    with pytest.raises(ContractError, match="not a visual run"):
        check_visual(failed)


def test_vt52_the_command_shows_the_failed_log_s_last_lines(make, tmp_path, native):
    native.stand_in = StandInTrainer(exit_code=1)
    fs, sfm = make("video")
    out = tmp_path / "out"
    res = _cli(fs, sfm, out, "--profile", "preview")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    failed = _left_after_failure(out, trainer_started=True)
    log = failed.read_text(encoding="utf-8").splitlines()
    lines = [ln.rstrip() for ln in res.output.splitlines()]
    at = lines.index(f"trainer log kept as {failed}; its last {len(log)} lines:")
    assert lines[at + 1 : at + 1 + len(log)] == log
    assert log[-1] == STAND_IN_LAST_LINE
    assert "the trainer exited with code 1; no result was written" in _plain(res.output)
    assert NOT_METRIC_BANNER not in res.output


class _Chatty:
    """An injected trainer that writes ``lines`` log lines and exits ``code``."""

    name = "chatty"

    def __init__(self, lines: int, code: int) -> None:
        self.lines, self.code = lines, code

    def __call__(self, argv, env, log_path):
        with open(log_path, "ab") as log:
            for i in range(1, self.lines + 1):
                log.write(f"trainer line {i:02d}\n".encode())
        return self.code


def test_only_the_last_lines_of_a_long_failed_log_are_shown(make, tmp_path):
    fs, sfm = make("video")
    out = tmp_path / "out"
    said: list[str] = []
    with pytest.raises(ContractError, match="exited with code 3"):
        _train(fs, sfm, out, trainer=_Chatty(30, 3), echo=said.append)
    failed = _left_after_failure(out, trainer_started=True)
    assert len(failed.read_text(encoding="utf-8").splitlines()) == 30  # the whole log is kept
    assert said[0] == f"trainer log kept as {failed}; its last {TAIL_LINES} lines:"
    assert said[1:] == [f"trainer line {i:02d}" for i in range(31 - TAIL_LINES, 31)]


class _Interrupted:
    """An injected trainer interrupted (Ctrl+C) while it runs."""

    name = "interrupted"

    def __call__(self, argv, env, log_path):
        with open(log_path, "ab") as log:
            log.write(b"step 1 of 7000\n")
        raise KeyboardInterrupt


def test_an_interrupted_training_keeps_its_log_and_leaves_no_partial(make, tmp_path):
    """D31: a POSIX cancel's KeyboardInterrupt is a handled failure (AD-10) and is raised on."""
    fs, sfm = make("video")
    out = tmp_path / "out"
    said: list[str] = []
    with pytest.raises(KeyboardInterrupt):
        _train(fs, sfm, out, trainer=_Interrupted(), echo=said.append)
    failed = _left_after_failure(out, trainer_started=True)
    assert failed.read_bytes() == b"step 1 of 7000\n"
    assert said[-1] == "step 1 of 7000"


# ---------------------------------------------------------------- §7 rows after the trainer ran


def test_trainer_ply_that_cannot_be_removed_writes_no_result(make, tmp_path, monkeypatch):
    """§5.3 7: an unlabelled PLY must not stay in the tree; if ``trainer/ply`` cannot be removed
    the run is refused, not written."""
    fs, sfm = make("video")
    out = tmp_path / "out"
    real_rmtree = shutil.rmtree
    refused: list[Path] = []

    def rmtree(path, *a, **kw):
        p = Path(path)
        if p.name == "ply" and p.parent.name == "trainer":
            refused.append(p)
            raise OSError(errno.EBUSY, "held open by another process", str(p))
        return real_rmtree(path, *a, **kw)

    monkeypatch.setattr(train_mod.shutil, "rmtree", rmtree)
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out)
    msg = _folded(e.value)
    (where,) = refused
    assert f"could not remove {where}" in msg
    assert str(Path("trainer") / "ply") in msg
    assert "an unlabelled PLY would stay in the visual tree" in msg
    assert "no result was written" in msg
    _left_after_failure(out, trainer_started=True)


@pytest.mark.parametrize(
    ("defect", "why"),
    [
        ("no_rot", "missing properties ['rot_0', 'rot_1', 'rot_2', 'rot_3']"),
        ("zero_quat", "zero quaternion(s)"),
    ],
)
def test_a_trainer_ply_outside_the_gaussian_property_contract_is_refused(
    make, tmp_path, defect, why
):
    fs, sfm = make("video")
    out = tmp_path / "out"
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=StandInTrainer(ply_defect=defect))
    msg = _folded(e.value)
    ply = str(Path("trainer") / "ply" / "point_cloud_6999.ply")
    assert f"{ply}: not a 3DGS model this project writes (" in msg
    assert why in msg
    _left_after_failure(out, trainer_started=True)


def test_a_stray_unlabelled_ply_anywhere_in_the_tree_is_refused(make, tmp_path):
    """AD-2: an unlabelled PLY under any name (here ``trainer/renders/extra.bin``) stops the
    run; a metric consumer reads PLY by content, not by extension."""
    fs, sfm = make("video")
    out = tmp_path / "out"
    stray = upstream_ply_bytes(np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]))
    st = StandInTrainer(extra_files={"renders/extra.bin": stray})
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=st)
    msg = _folded(e.value)
    assert str(Path("trainer") / "renders" / "extra.bin") in msg
    assert "a PLY file without the line 'comment minegs frame=SFM_INTERNAL'" in msg
    _left_after_failure(out, trainer_started=True)


def test_a_jpg_run_whose_upstream_png_set_is_short_is_refused(make, tmp_path):
    """§5.3 5 ``.jpg`` mode: upstream resizes into ``images_<f>_png/`` itself; a set other than
    the frame set's images means some image trained on another image's pixels."""
    fs, sfm = make("video", source="folder", suffix=".jpg")
    out = tmp_path / "out"
    st = StandInTrainer(drop_png="v_000002.jpg")
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=st)
    msg = _folded(e.value)
    assert "images_4_png: its files are not the same set" in msg
    assert "missing ['v_000002.png']" in msg
    _left_after_failure(out, trainer_started=True)
    rec, _, _ = _train(fs, sfm, out)  # the same input trains when the set is whole
    assert rec.trainer_input.downscale.mode == "upstream_resize_from_jpg"


def test_a_run_without_a_final_ply_is_refused(make, tmp_path):
    fs, sfm = make("video")
    out = tmp_path / "out"
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=StandInTrainer(write_ply=False))
    msg = _folded(e.value)
    assert "the trainer wrote no PLY under" in msg and "there is no model" in msg
    _left_after_failure(out, trainer_started=True)


def test_jpeg_frames_get_stage_downscaled_s_refusal_and_the_trainer_never_starts(make, tmp_path):
    fs, sfm = make("video", source="folder", suffix=".jpeg")
    out = tmp_path / "out"
    st = StandInTrainer()
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=st)
    msg = _folded(e.value)
    assert "data_factor 4 with image suffixes" in msg
    assert "which pixels it trains on is not defined" in msg
    assert st.calls == []
    assert _left_after_failure(out, trainer_started=False) is None


def test_nested_jpg_photos_fail_inside_the_trainer_as_a_handled_failure(tmp_path):
    """A limit, recorded (not a refusal before writing): ``.jpg`` photos in sub-folders at
    data_factor 4. Upstream resizes into ``images_4_png/<sub>/`` without creating the
    sub-folder, so the pinned trainer dies inside its parser (the stand-in reproduces it). The
    gate handles it like any trainer failure: ContractError (exit 2), the log kept, no
    ``.partial``."""
    src = tmp_path / "photos"
    textured_frames(src / "a", 3, (64, 48), suffix=".jpg", seed=1)
    textured_frames(src / "b", 3, (64, 48), suffix=".jpg", seed=2)
    fs, sfm = tmp_path / "frameset", tmp_path / "sfm"
    build_frameset(fs, kind="image_set", image_dir=src)
    run_sfm(fs, sfm, options=visual_sfm_options("image_set"), executor=StandInSfm())
    out = tmp_path / "out"
    st = StandInTrainer()
    with pytest.raises(ContractError, match="the trainer exited with code 1"):
        _train(fs, sfm, out, trainer=st)
    assert isinstance(st.errors[0], FileNotFoundError)
    assert "images_4_png" in str(st.errors[0])
    failed = _left_after_failure(out, trainer_started=True)
    assert "images_4_png" in failed.read_text(encoding="utf-8")


# ---------------------------------------------------------------- WP3-4 review: the second name check


def test_vt22_a_final_name_that_appears_while_training_is_not_written_over(
    make, tmp_path, monkeypatch
):
    """AD-10, §7 "대상 visual/<id>/ 가 이미 있음": the target is checked again just before the
    rename, because a POSIX rename replaces an empty directory without a word. One that appears
    while the trainer runs (after the first check) is refused as a handled failure: it stays as it
    is, the ``.partial`` is removed and the trainer log is kept."""
    monkeypatch.setattr(train_mod, "make_id", lambda kind: FIXED_ID)
    fs, sfm = make("video")
    out = tmp_path / "out"
    final = out / FIXED_ID
    stand_in = StandInTrainer()

    class TakesTheName:
        name = "takes_the_name"

        def __call__(self, argv, env, log_path):
            final.mkdir()
            return stand_in(argv, env, log_path)

    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=TakesTheName())
    assert f"{final} already exists; a visual run is written once (AD-10)" in _folded(e.value)
    assert len(stand_in.calls) == 1
    assert final.is_dir() and not final.is_symlink() and _names(final) == []
    assert not (out / f"{FIXED_ID}.partial").exists()
    assert (out / f"{FIXED_ID}{FAILED_LOG_SUFFIX}").is_file()
    assert _names(out) == sorted([LOCK_FILE, FIXED_ID, f"{FIXED_ID}{FAILED_LOG_SUFFIX}"])
    assert find_visual_runs(out) == []


# ---------------------------------------------------------------- final review: .partial inputs


def _cli_wide(fs: Path, sfm: Path, out: Path, *extra: str):
    """``_cli`` on a console wide enough that rich never breaks a path in the middle."""
    argv = ["visual", "train", str(fs), str(sfm), str(out), *extra]
    return runner.invoke(app, argv, env={"COLUMNS": "4096"})


@pytest.mark.parametrize("stage", ["frameset", "sfm"])
@pytest.mark.parametrize("how", ["name", "record_file", "symlink", "dotdot", "cwd"])
def test_a_partial_frame_set_or_sfm_is_refused_as_an_input(make, tmp_path, monkeypatch, stage, how):
    """V-T22 (V1: a ``.partial`` is never a result), AD-10 ("``.partial`` 은 결과가 아니고 모든
    소비자가 거부한다"), §4.1, for the training gate's inputs: a crash-left
    ``frameset.partial/`` or ``sfm.partial/`` is not a stage result, and the next ``visual run``
    on its WORKDIR removes it under WORKDIR's lock, which ``visual train`` does not hold (final
    review: the gate took both as its inputs and trained from them). The name is read after
    resolving, so the record file inside, a symlink, ``<x>.partial/<sub>/..`` and ``.`` (the
    working directory) are refused alike: the library and the command (2, never ``NoGpuError``,
    never 1), with nothing written."""
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: False)
    fs, sfm = make("video")
    partial = tmp_path / "wd" / f"{stage}.partial"
    partial.parent.mkdir()
    os.replace(fs if stage == "frameset" else sfm, partial)
    record = "frameset.json" if stage == "frameset" else "sfm.json"
    sub = "images" if stage == "frameset" else "sparse"
    assert (partial / record).is_file() and (partial / sub).is_dir()
    if how == "name":
        given = partial
    elif how == "record_file":
        given = partial / record
    elif how == "symlink":
        given = tmp_path / f"{stage}_link"
        given.symlink_to(partial, target_is_directory=True)
    elif how == "dotdot":
        given = partial / sub / ".."
    else:
        monkeypatch.chdir(partial)
        given = Path(".")
    if stage == "frameset":
        fs = given
    else:
        sfm = given
    out = tmp_path / "out"
    st = StandInTrainer()
    with pytest.raises(ContractError) as e:
        _train(fs, sfm, out, trainer=st)
    msg = _folded(e.value)
    want = "frame set" if stage == "frameset" else "SfM result"
    assert f"{partial}: a .partial directory is an unfinished write, not a {want}" in msg
    assert "nothing was written" in msg
    assert st.calls == [] and not out.exists()

    res = _cli_wide(fs, sfm, out, "--profile", "preview")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert f"a .partial directory is an unfinished write, not a {want} (AD-10)" in text
    assert "CUDA" not in text and NOT_METRIC_BANNER not in text and "Traceback" not in text
    assert not out.exists()
    assert (partial / record).is_file()  # the input is left as it is


# ---------------------------------------------------------------- final review: exit codes, §8


def _row_vt12(make, tmp_path, monkeypatch, request):
    fs, sfm = make("image_set")
    rec_sfm = SfmRecord.load(sfm / "sfm.json")
    rec_sfm.images_sha256 = "e" * 64  # the record now names another set of pictures
    rec_sfm.save(sfm / "sfm.json")
    return fs, sfm, "was reconstructed from image set eeeeeeeeeeee"


def _row_vt14(make, tmp_path, monkeypatch, request):
    request.getfixturevalue("native")
    real = ti_mod.stage_downscaled

    def injected(staged_dir, names, factor):
        out = real(staged_dir, names, factor)
        (Path(staged_dir) / f"images_{factor}" / "Thumbs.db").write_bytes(b"[x]\n")
        return out

    monkeypatch.setattr(ti_mod, "stage_downscaled", injected)
    fs, sfm = make("video")
    return fs, sfm, "images_4: its files are not the same set as"


def _row_vt16(make, tmp_path, monkeypatch, request):
    fs, sfm = make("video", sfm=StandInSfm(points=0))
    return fs, sfm, "has no 3D points (3 registered images)"


def _row_vt17(make, tmp_path, monkeypatch, request):
    fs, sfm = make("video")
    plant_bin_component(sfm, "1")
    return fs, sfm, "holds 2 model directories"


def _row_vt18(make, tmp_path, monkeypatch, request):
    fs, sfm = make("video", sfm=StandInSfm(camera_model="FULL_OPENCV"))
    return fs, sfm, "camera 1 is FULL_OPENCV"


def _row_vt20(make, tmp_path, monkeypatch, request):
    native = request.getfixturevalue("native")
    stray = upstream_ply_bytes(np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]))
    native.stand_in = StandInTrainer(extra_files={"renders/extra.bin": stray})
    fs, sfm = make("video")
    return fs, sfm, "a PLY file without the line 'comment minegs frame=SFM_INTERNAL'"


def _row_vt22(make, tmp_path, monkeypatch, request):
    native = request.getfixturevalue("native")
    monkeypatch.setattr(train_mod, "make_id", lambda kind: FIXED_ID)
    fs, sfm = make("video")
    (tmp_path / "out" / FIXED_ID).mkdir(parents=True)
    native.stand_in = StandInTrainer()
    return fs, sfm, f"{FIXED_ID} already exists"


def _row_vt24(make, tmp_path, monkeypatch, request):
    native = request.getfixturevalue("native")
    native.stand_in = StandInTrainer(cfg_override={"max_steps": 30000})
    fs, sfm = make("video")
    return fs, sfm, "did not run the configuration this visual run requested"


_ROWS = {
    "vt12": _row_vt12,
    "vt14": _row_vt14,
    "vt16": _row_vt16,
    "vt17": _row_vt17,
    "vt18": _row_vt18,
    "vt20": _row_vt20,
    "vt22": _row_vt22,
    "vt24": _row_vt24,
}


@pytest.mark.parametrize("row", list(_ROWS))
def test_vt12_to_vt24_refusals_exit_2_through_the_command(
    make, tmp_path, monkeypatch, request, row
):
    """§8: every refusal test asserts the exact exit code and a wording fragment, and that the
    code is not 1 (final review: these rows were asserted as ``ContractError`` from the library
    only, and the class reaches 2 through ``run_guarded``). V-T12, the injection of V-T14, V-T16,
    V-T17 and V-T18 are data refusals ahead of the CUDA check (the probe says False here);
    V-T20, V-T22 (target exists) and V-T24 come once training is under way, so they take the
    native route of this module (``native``). Nothing is left but the lock file and, once the
    trainer started, its failed log."""
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: False)
    fs, sfm, fragment = _ROWS[row](make, tmp_path, monkeypatch, request)
    out = tmp_path / "out"
    res = _cli_wide(fs, sfm, out, "--profile", "preview")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert fragment in text
    assert "CUDA is not available" not in text
    assert NOT_METRIC_BANNER not in text and "Traceback" not in text
    if row in ("vt12", "vt16", "vt17", "vt18"):
        assert not out.exists()
    else:
        assert not list(out.glob("visual_*.partial"))
        assert find_visual_runs(out) == []
