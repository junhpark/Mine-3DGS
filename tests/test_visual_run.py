"""``visual run``: the three stages in one WORKDIR, their judgement and resume (Phase 9 V1, WP4a;
docs/PHASE9_CONTRACT.md §6, §4.1, AD-10, AD-14).

* G1 (a) for a video file and a photo folder: the library ``visual_run`` with ffmpeg, COLMAP and
  the trainer substituted runs to the end, and every record says what was substituted (§9 (a)).
* The request alone is refused before anything is written: V-T26 (``--nadir-el-deg`` outside
  video360), V-T61 (run part: the data factor outside the kind's set), ``--camera``, ``--fps``
  for a directory, SOURCE and WORKDIR holding each other, ``--profile`` when training runs.
* V-T27 resume: a complete stage is skipped (the extractor, the SfM and the trainer are not
  called again), a ``.partial`` left by a dead process is removed and the stage runs again, a
  damaged stage is refused, named and kept, a request with another input or setting is refused,
  ``--sfm-cpu`` alone is not compared, the train stage is judged by SfM, profile and data factor.
* Locks: WORKDIR's for the run, ``visual/``'s for the train stage; the native trainer of a
  ``visual run`` holds both, so a run killed by SIGKILL keeps them until its trainer exits.
* The command: its usage errors, its stage lines and the ``NOT_METRIC_BANNER`` line.
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError, MissingDependencyError, NoGpuError
from minegs.core.provenance import sha256_file
from minegs.ingest.common.equirect import RingCropSpec
from minegs.ingest.video.build import build_frameset, copy_extractor
from minegs.ingest.video.models import FrameSetRecord, load_frameset
from minegs.ingest.video.sfm.base import SfMOptions
from minegs.ingest.video.sfm.models import load_sfm
from minegs.ingest.video.sfm.run import run_sfm
from minegs.visual import run as run_mod
from minegs.visual import train as train_mod
from minegs.visual.lock import LOCK_FILE, held_lock_fds, holds_lock, write_lock
from minegs.visual.records import VISUAL_FILE, check_visual, find_visual_runs
from minegs.visual.run import (
    DEFAULT_FPS,
    VISUAL_RING,
    check_run_args,
    visual_run,
    visual_sfm_options,
)
from minegs.visual.theta import THETA_PRESET
from minegs.visual.train import train_visual, tree_digest
from minegs.viz.wording import (
    FORBIDDEN,
    NOT_METRIC_BANNER,
    visual_unit_violations,
    visual_violations,
)
from typer.testing import CliRunner

from visual_fakes import (
    StandInSfm,
    StandInTrainer,
    build_visual_run,
    dummy_video,
    resave_record,
    textured_frames,
)

runner = CliRunner()

CONTENTION = "another minegs process is writing in"
DAMAGED = "move or delete it, then run again"
DIFFERS = "differs from this request"
#: SGR colour codes. Typer forces a colour terminal when GITHUB_ACTIONS / FORCE_COLOR /
#: PY_COLORS is set, and its help and usage panels then split option names such as "--kind"
#: into "-" and "-kind" with codes between them (as tests/test_change_pair_cli.py notes).
_SGR = re.compile(r"\x1b\[[0-9;]*m")


def _folded(text: object) -> str:
    return " ".join(str(text).split())


def _plain(text: str) -> str:
    """CLI output with colour codes and rich's box drawing removed and whitespace folded."""
    return _folded("".join(" " if "\u2500" <= c <= "\u257f" else c for c in _SGR.sub("", text)))


@pytest.fixture(autouse=True)
def _no_host_trainer(tmp_path, monkeypatch):
    """Host-independent trainer lookup: ``MINEGS_GSPLAT_TRAINER`` names a file that does not
    exist, so no test finds whatever upstream script the host has (§5.3 8)."""
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(tmp_path / "no_such_trainer.py"))
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)


class ExtractorSpy:
    """The copy extractor of ``src`` (it stands in for ffmpeg on a video file), counting calls.
    ``raise_`` makes it raise that exception once it has written the frames."""

    def __init__(self, src: Path, raise_: BaseException | None = None) -> None:
        self.copy = copy_extractor(src)
        self.raise_ = raise_
        self.calls: list[dict] = []

    def __call__(self, video: Path, out_dir: Path, settings: dict) -> list[Path]:
        self.calls.append(dict(settings))
        frames = self.copy(video, out_dir, settings)
        if self.raise_ is not None:
            raise self.raise_
        return frames


class _Crash(BaseException):
    """What a process killed in the middle of a stage looks like to the stage: nothing handles
    it, so the ``.partial`` stays."""


class Case:
    """One WORKDIR, its SOURCE and the substitutes; ``run`` is ``visual_run`` with them."""

    def __init__(self, root: Path, kind: str = "video", n: int = 3, seed: int = 0) -> None:
        self.root = root
        self.kind = kind
        self.src = root / "frames_src"
        size = (256, 128) if kind == "video360" else (64, 48)
        textured_frames(self.src, n, size, equirect=kind == "video360", seed=seed)
        self.file = kind != "image_set"
        self.source = dummy_video(root / "clip.mp4") if self.file else self.src
        self.wd = root / "workdir"
        self.extractor = ExtractorSpy(self.src) if self.file else None
        self.sfm = StandInSfm()
        self.trainer = StandInTrainer()
        self.lines: list[str] = []

    def run(self, **kw):
        kw.setdefault("profile", "preview")
        kw.setdefault("extractor", self.extractor)
        kw.setdefault("sfm_executor", self.sfm)
        kw.setdefault("trainer_executor", self.trainer)
        if self.kind == "video360":
            kw.setdefault("camera", "theta")
        source = kw.pop("source", self.source)
        wd = kw.pop("workdir", self.wd)
        return visual_run(source, wd, kind=self.kind, echo=self.lines.append, **kw)


def _listing(root: Path) -> dict[str, str | None]:
    return {
        p.relative_to(root).as_posix(): (
            "->" + os.readlink(p) if p.is_symlink() else sha256_file(p) if p.is_file() else None
        )
        for p in sorted(root.rglob("*"))
    }


def _cli(*args: str):
    return runner.invoke(app, ["visual", "run", *map(str, args)])


# ---------------------------------------------------------------- G1 (a)


def test_g1a_a_video_file_runs_end_to_end_with_every_tool_substituted(tmp_path):
    """§9 (a): the library run with the extraction, SfM and trainer injected; every record says
    what was substituted. A file SOURCE: the copy extractor, at the explicit default fps."""
    wd, vdir, rec = build_visual_run(tmp_path, "video")
    assert sorted(p.name for p in wd.iterdir()) == [LOCK_FILE, "frameset", "sfm", "visual"]
    assert sorted(p.name for p in (wd / "visual").iterdir()) == [LOCK_FILE, vdir.name]
    assert check_visual(vdir) == rec
    rec_fs, _ = load_frameset(wd / "frameset")
    assert rec_fs.extraction.method == "copy" and rec_fs.extraction.real_execution is False
    assert rec_fs.extraction.fps == DEFAULT_FPS == 2.0
    rec_sfm, _ = load_sfm(wd / "sfm")
    assert rec_sfm.real_sfm_execution is False
    assert rec_sfm.backend == "substituted_colmap_global"
    assert rec_sfm.options["camera_model"] == "SIMPLE_PINHOLE"
    assert rec_sfm.options["use_gpu"] is True
    assert rec.execution.real_training_execution is False
    assert rec.execution.runner == "substituted_stand_in_trainer"
    src = rec.source
    assert (src.source_type, src.source_tree_sha256) == ("file", None)
    assert (src.extraction.method, src.extraction.real_execution) == ("copy", False)
    assert src.extraction.fps == 2.0
    assert src.source_sha256 == sha256_file(tmp_path / "clip.mp4")
    assert (src.camera_preset, src.preset_status, src.projection_evidence) == (None, None, None)
    assert rec.sfm.sfm_id == rec_sfm.sfm_id and rec.source.frameset_id == rec_fs.frameset_id
    assert rec.trainer_input.data_factor == 4 and rec.trainer.profile.name == "preview"
    assert not list(wd.rglob("*.partial"))


def test_g1a_a_photo_folder_runs_end_to_end(tmp_path):
    """§9 (a): a directory SOURCE has no extraction to substitute (``method "none"``, Phase 3's
    own ``real_execution``); the record carries the SOURCE tree digest (§6)."""
    wd, vdir, rec = build_visual_run(tmp_path, "image_set")
    assert check_visual(vdir) == rec
    rec_fs, fs_root = load_frameset(wd / "frameset")
    assert rec_fs.extraction.method == "none" and rec_fs.extraction.fps is None
    assert rec_fs.source_sha256 is None
    src = rec.source
    assert src.source_type == "directory"
    assert src.source_tree_sha256 == tree_digest(tmp_path / "source")
    assert src.source_tree_sha256 == tree_digest(fs_root / "frames")
    assert src.extraction.method == "none"
    assert src.extraction.real_execution is rec_fs.extraction.real_execution
    assert rec.sfm.real_sfm_execution is False
    assert rec.execution.real_training_execution is False
    assert not list(wd.rglob("*.partial"))


def test_a_360_run_carries_the_theta_preset_through_every_stage(tmp_path):
    """360 plumbing: the frame set is cut with the THETA preset and Phase 3's CLI ring, SfM fixes
    the crop intrinsics, the record says theta, unverified, data factor 1, and the evidence
    ``"absent"`` (the stand-in video is no MP4; the evidence and 2:1 checks are pinned in
    ``tests/test_visual_theta.py``). A resume asking for a nadir mask differs."""
    case = Case(tmp_path, "video360", n=2)
    res = case.run()
    assert res.stages == {"frameset": "written", "sfm": "written", "train": "written"}
    rec_fs, _ = load_frameset(case.wd / "frameset")
    assert rec_fs.pano_convention == THETA_PRESET
    assert rec_fs.crop_spec == VISUAL_RING.model_dump(mode="json")
    assert len(rec_fs.images) == 16 and {(c.width, c.height) for c in rec_fs.crops} == {
        (1200, 1200)
    }
    rec_sfm, _ = load_sfm(case.wd / "sfm")
    assert rec_sfm.options["fix_intrinsics"] is True
    assert rec_sfm.options["extra"] == {"GlobalMapper.skip_retriangulation": "1"}
    rec = res.record
    assert (rec.source.camera_preset, rec.source.preset_status) == ("theta", "unverified")
    assert rec.source.projection_evidence == "absent"
    assert rec.source.pano_convention.model_dump() == dataclasses.asdict(THETA_PRESET)
    assert rec.trainer_input.data_factor == 1
    before = _listing(case.wd)
    with pytest.raises(ContractError) as e:
        case.run(nadir_el_deg=-30.0)
    assert DIFFERS in _folded(e.value) and "nadir_el_deg: recorded None, requested -30.0" in (
        _folded(e.value)
    )
    assert _listing(case.wd) == before


def test_a_360_nadir_mask_is_part_of_the_frame_stage_s_setting(tmp_path):
    """§6 "공통: … nadir": a 360 frame set masked at one elevation is complete for a request of
    that elevation (an int is the same value), and differs from another one or from none."""
    case = Case(tmp_path, "video360", n=1)
    first = case.run(nadir_el_deg=-30.0, stop_after="frameset")
    rec_fs, _ = load_frameset(case.wd / "frameset")
    assert len(rec_fs.masks) == len(rec_fs.images) == 8
    assert {m.method for m in rec_fs.masks} == {"nadir_crop"}
    again = case.run(nadir_el_deg=-30, stop_after="frameset")
    assert first.stages == {"frameset": "written"} and again.stages == {"frameset": "skipped"}
    before = _listing(case.wd)
    for nadir, recorded in [(-20.0, "requested -20.0"), (None, "requested None")]:
        with pytest.raises(ContractError) as e:
            case.run(nadir_el_deg=nadir, stop_after="frameset")
        msg = _folded(e.value)
        assert DIFFERS in msg and f"nadir_el_deg: recorded -30.0, {recorded}" in msg
    assert _listing(case.wd) == before and len(case.extractor.calls) == 1


# ---------------------------------------------------------------- the request alone


@pytest.mark.parametrize("kind", ["video", "image_set"])
def test_vt26_a_nadir_mask_is_refused_outside_video360(tmp_path, kind):
    """V-T26: Phase 3 ignores ``nadir_el_deg`` for these kinds without a word; the visual run
    refuses it, before anything is written."""
    case = Case(tmp_path, kind)
    res = _cli(case.source, case.wd, "--kind", kind, "--nadir-el-deg", "-30")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert f"--nadir-el-deg is only for --kind video360, not {kind}" in text
    assert "nothing was written" in text and NOT_METRIC_BANNER not in text
    assert not case.wd.exists()
    with pytest.raises(ContractError, match="--nadir-el-deg is only for --kind video360"):
        case.run(nadir_el_deg=-30.0, stop_after="frameset")
    assert not case.wd.exists()


def test_the_camera_preset_is_for_video360_and_video360_needs_it(tmp_path):
    case = Case(tmp_path, "video")
    res = _cli(case.source, case.wd, "--kind", "video", "--camera", "theta", "--profile", "preview")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert "--camera theta is only for --kind video360, not video" in _plain(res.output)
    res = _cli(case.source, case.wd, "--kind", "video360", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert "a 360 run needs --camera theta" in _plain(res.output)
    res = _cli(case.source, case.wd, "--kind", "video360", "--camera", "ricoh")
    assert res.exit_code == 2 and "Invalid value" in _plain(res.output)
    assert not case.wd.exists()
    with pytest.raises(ContractError, match="unknown --camera 'ricoh'"):
        check_run_args(case.source, case.wd, kind="video360", camera="ricoh")


@pytest.mark.parametrize(
    ("kind", "value"), [("video360", 2), ("video360", 4), ("video", 1), ("image_set", 1)]
)
def test_vt61_run_a_data_factor_outside_the_kind_s_set_is_refused_before_anything(
    tmp_path, monkeypatch, kind, value
):
    """V-T61 (run part): §5.7's per-kind set from ``--kind``, refused before WORKDIR exists and
    before the CUDA check (the probe is reported False here)."""
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: False)
    case = Case(tmp_path, "image_set" if kind == "image_set" else "video")
    extra = ["--camera", "theta"] if kind == "video360" else []
    res = _cli(
        case.source,
        case.wd,
        "--kind",
        kind,
        *extra,
        "--profile",
        "preview",
        "--data-factor",
        str(value),
    )
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert f"--data-factor {value} is not allowed for kind {kind}" in text
    assert "CUDA" not in text and NOT_METRIC_BANNER not in text
    assert not case.wd.exists()


def test_vt61_run_library_refuses_a_data_factor_outside_the_set(tmp_path):
    case = Case(tmp_path, "image_set")
    for stop in ("frameset", "train"):
        with pytest.raises(
            ContractError, match="--data-factor 1 is not allowed for kind image_set"
        ):
            case.run(data_factor=1, stop_after=stop)
        assert not case.wd.exists()
    assert case.sfm.calls == [] and case.trainer.calls == []


@pytest.mark.parametrize(
    ("extra", "fragment"),
    [
        (["--kind", "image_set", "--data-factor", "3"], "Invalid value for '--data-factor'"),
        (["--kind", "image_set", "--data-factor", "0"], "Invalid value for '--data-factor'"),
        (["--kind", "pictures"], "Invalid value for '--kind'"),
        (["--kind", "image_set", "--stop-after", "export"], "Invalid value for '--stop-after'"),
        (["--kind", "image_set", "--profile", "light"], "Invalid value for '--profile'"),
        (["--kind", "image_set", "--max-frames", "two"], "Invalid value for '--max-frames'"),
        (["--stop-after", "frameset"], "Missing option '--kind'"),
    ],
)
def test_options_outside_the_command_s_choices_are_usage_errors(tmp_path, extra, fragment):
    case = Case(tmp_path, "image_set")
    res = _cli(case.source, case.wd, *extra)
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert fragment in _plain(res.output)
    assert not case.wd.exists()


def test_vt27_a_directory_source_takes_no_fps(tmp_path):
    case = Case(tmp_path, "image_set")
    res = _cli(
        case.source, case.wd, "--kind", "image_set", "--fps", "2", "--stop-after", "frameset"
    )
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert "--fps is only for a video file" in _plain(res.output)
    assert not case.wd.exists()
    video = Case(tmp_path / "v", "video")
    with pytest.raises(ContractError, match="--fps is only for a video file"):
        check_run_args(video.src, video.wd, kind="video", fps=2.0)


@pytest.mark.parametrize("fps", [0, -1.0, math.nan, math.inf, True, "2"])
def test_fps_is_a_finite_rate_above_zero(tmp_path, fps):
    case = Case(tmp_path, "video360")
    with pytest.raises(ContractError, match="--fps must be a finite number > 0"):
        case.run(fps=fps, stop_after="frameset")
    assert not case.wd.exists() and case.extractor.calls == []


@pytest.mark.parametrize("max_frames", [0, -2, True, 1.5])
def test_max_frames_is_at_least_one(tmp_path, max_frames):
    case = Case(tmp_path, "video")
    with pytest.raises(ContractError, match="--max-frames must be an integer of at least 1"):
        case.run(max_frames=max_frames, stop_after="frameset")
    assert not case.wd.exists()


def test_a_given_fps_reaches_the_extraction_record(tmp_path):
    case = Case(tmp_path, "video360")
    case.run(fps=5.0, max_frames=2, stop_after="frameset")
    assert [c["fps"] for c in case.extractor.calls] == [5.0]
    rec_fs, _ = load_frameset(case.wd / "frameset")
    assert rec_fs.extraction.fps == 5.0 and rec_fs.selection.max_frames == 2
    assert rec_fs.selection.kept == 2


@pytest.mark.parametrize("nadir", [math.nan, math.inf, "low"])
def test_a_nadir_elevation_is_a_finite_number(tmp_path, nadir):
    case = Case(tmp_path, "video")
    with pytest.raises(ContractError, match="--nadir-el-deg must be a finite number"):
        check_run_args(case.source, case.wd, kind="video360", camera="theta", nadir_el_deg=nadir)


@pytest.mark.parametrize("layout", ["same", "workdir_in_source", "source_in_workdir", "via_link"])
def test_vt27_source_and_workdir_must_not_hold_each_other(tmp_path, layout):
    """§6: ``find_images`` walks sub-folders, so a WORKDIR inside SOURCE would put its own
    frames into SOURCE's tree digest; judged on resolved paths."""
    case = Case(tmp_path, "image_set")
    src = case.source
    if layout == "same":
        wd = src
    elif layout == "workdir_in_source":
        wd = src / "work"
    elif layout == "source_in_workdir":
        wd = tmp_path
    else:
        (tmp_path / "link").symlink_to(src, target_is_directory=True)
        wd = tmp_path / "link" / "work"
    before = _listing(tmp_path)
    res = _cli(src, wd, "--kind", "image_set", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert "are the same directory or one holds the other" in _plain(res.output)
    assert _listing(tmp_path) == before
    with pytest.raises(ContractError, match="one holds the other"):
        case.run(workdir=wd, stop_after="frameset")
    assert _listing(tmp_path) == before


def test_the_train_stage_needs_a_profile_and_a_given_one_is_checked(tmp_path):
    case = Case(tmp_path, "image_set")
    res = _cli(case.source, case.wd, "--kind", "image_set")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert "reaches the train stage, which needs --profile (preview or full)" in _plain(res.output)
    assert not case.wd.exists()
    with pytest.raises(ContractError, match="unknown visual profile 'light'"):
        case.run(profile="light", stop_after="frameset")
    assert not case.wd.exists()
    res = case.run(profile=None, stop_after="sfm")
    assert res.stages == {"frameset": "written", "sfm": "written"} and res.visual_dir is None


def test_what_source_and_workdir_must_be(tmp_path):
    case = Case(tmp_path, "image_set")
    with pytest.raises(ContractError, match="does not exist"):
        check_run_args(tmp_path / "nope", case.wd, kind="image_set", stop_after="frameset")
    video = dummy_video(tmp_path / "clip.bin")
    with pytest.raises(ContractError, match="--kind image_set takes a folder of photos"):
        check_run_args(video, case.wd, kind="image_set")
    (tmp_path / "afile").write_bytes(b"x")
    with pytest.raises(ContractError, match="exists and is not a directory"):
        case.run(workdir=tmp_path / "afile", stop_after="frameset")
    with pytest.raises(ContractError, match="unknown --kind 'pictures'"):
        check_run_args(case.source, case.wd, kind="pictures")
    with pytest.raises(ContractError, match="unknown last stage 'export'"):
        check_run_args(case.source, case.wd, kind="image_set", stop_after="export")
    with pytest.raises(ContractError, match="an extractor stands in for ffmpeg on a video file"):
        case.run(extractor=ExtractorSpy(case.src), stop_after="frameset")
    assert not case.wd.exists()


def test_a_run_that_reaches_training_checks_cuda_and_the_trainer_before_workdir_exists(
    tmp_path, monkeypatch
):
    """D24: the native trainer's preconditions come before the frame and SfM stages, so a run
    that must stop at training never spends them. Stopping earlier needs neither."""
    case = Case(tmp_path, "image_set")
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: False)
    with pytest.raises(NoGpuError, match=r"CUDA is not available \(torch.cuda.is_available"):
        case.run(trainer_executor=None)
    assert not case.wd.exists()
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: True)
    with pytest.raises(ContractError, match="gsplat trainer not found at"):
        case.run(trainer_executor=None)
    assert not case.wd.exists() and case.sfm.calls == []
    res = case.run(trainer_executor=None, stop_after="sfm")
    assert res.stages == {"frameset": "written", "sfm": "written"}


# ---------------------------------------------------------------- V-T27: resume


@pytest.mark.parametrize("kind", ["video", "image_set"])
def test_vt27_each_stage_is_skipped_once_it_is_complete(tmp_path, kind):
    """L2 → L3 → L4: each call runs one more stage and skips the ones before it; the extractor
    (ffmpeg's stand-in), the SfM and the trainer each run once."""
    case = Case(tmp_path, kind)
    r1 = case.run(stop_after="frameset")
    assert r1.stages == {"frameset": "written"} and r1.visual_dir is None
    frameset_json = sha256_file(case.wd / "frameset" / "frameset.json")
    r2 = case.run(stop_after="sfm")
    assert r2.stages == {"frameset": "skipped", "sfm": "written"}
    sfm_json = sha256_file(case.wd / "sfm" / "sfm.json")
    r3 = case.run()
    assert r3.stages == {"frameset": "skipped", "sfm": "skipped", "train": "written"}
    r4 = case.run()
    assert r4.stages == {"frameset": "skipped", "sfm": "skipped", "train": "skipped"}
    assert r4.visual_dir == r3.visual_dir and r4.record == r3.record
    assert sha256_file(case.wd / "frameset" / "frameset.json") == frameset_json
    assert sha256_file(case.wd / "sfm" / "sfm.json") == sfm_json
    if case.extractor is not None:
        assert len(case.extractor.calls) == 1
    assert len(case.sfm.calls) == 1 and len(case.trainer.calls) == 1
    assert [d for _, d in find_visual_runs(case.wd / "visual")] == [r3.visual_dir]
    assert any("frameset: skipped" in s and "is complete for this request" in s for s in case.lines)


def test_vt27_a_frame_stage_left_by_a_dead_process_is_removed_and_run_again(tmp_path):
    case = Case(tmp_path, "video")
    case.extractor.raise_ = _Crash()
    with pytest.raises(_Crash):
        case.run(stop_after="frameset")
    partial = case.wd / "frameset.partial"
    assert (partial / "frames").is_dir() and not (case.wd / "frameset").exists()
    case.extractor.raise_ = None
    res = case.run(stop_after="frameset")
    assert res.stages == {"frameset": "written"}
    assert not partial.exists()
    assert (
        f"removed {partial}: an unfinished frameset stage left by a process that no longer runs"
        in case.lines
    )


def test_vt27_an_sfm_stage_left_by_a_dead_process_is_removed_and_run_again(tmp_path):
    case = Case(tmp_path, "image_set")
    case.run(stop_after="frameset")
    partial = case.wd / "sfm.partial"
    (partial / "sparse" / "0").mkdir(parents=True)  # what a SIGKILLed run leaves
    (partial / "database.db").write_bytes(b"half a database")
    res = case.run(stop_after="sfm")
    assert res.stages == {"frameset": "skipped", "sfm": "written"}
    assert not partial.exists()
    assert any(s.startswith(f"removed {partial}: an unfinished sfm stage") for s in case.lines)


def test_a_source_folder_edited_while_it_is_copied_is_refused(tmp_path, monkeypatch):
    """The SOURCE tree digest is read once, at the start; the frame set's ``frames/`` must
    digest to it, or the record's ``source_tree_sha256`` would name another tree (§6)."""
    case = Case(tmp_path, "image_set")
    real = run_mod.build_frameset

    def edit_then_build(out_dir, **kw):
        img = sorted(case.source.iterdir())[0]
        img.write_bytes(img.read_bytes() + b"\0")
        return real(out_dir, **kw)

    monkeypatch.setattr(run_mod, "build_frameset", edit_then_build)
    with pytest.raises(ContractError, match="SOURCE was edited while it was read"):
        case.run(stop_after="frameset")
    assert sorted(p.name for p in case.wd.iterdir()) == [LOCK_FILE]


def test_a_partial_name_held_by_a_file_is_not_removed_and_blocks_its_stage(tmp_path):
    case = Case(tmp_path, "image_set")
    case.wd.mkdir()
    (case.wd / "frameset.partial").write_bytes(b"not ours")
    with pytest.raises(ContractError, match="is in the way"):
        case.run(stop_after="frameset")
    assert (case.wd / "frameset.partial").read_bytes() == b"not ours"


def _damage(wd: Path, what: str) -> Path:
    """Damage one stage of a complete WORKDIR; return the stage directory."""
    fs, sfm = wd / "frameset", wd / "sfm"
    if what == "frameset_json_truncated":
        p = fs / "frameset.json"
        p.write_bytes(p.read_bytes()[:200])
        return fs
    if what == "frameset_json_missing":
        (fs / "frameset.json").unlink()
        return fs
    if what == "frameset_image_edited":
        img = sorted((fs / "images").iterdir())[0]
        img.write_bytes(img.read_bytes() + b"\0")
        return fs
    if what == "frameset_frames_missing":
        shutil.rmtree(fs / "frames")
        return fs
    if what == "frameset_is_a_file":
        shutil.rmtree(fs)
        fs.write_bytes(b"a file")
        return fs
    if what == "frameset_is_a_symlink":
        shutil.move(str(fs), str(wd.parent / "elsewhere"))
        fs.symlink_to(wd.parent / "elsewhere", target_is_directory=True)
        return fs
    if what == "sfm_json_truncated":
        p = sfm / "sfm.json"
        p.write_bytes(p.read_bytes()[:150])
        return sfm
    if what == "sfm_json_missing":
        (sfm / "sfm.json").unlink()
        return sfm
    if what == "sfm_model_edited":
        p = sfm / "sparse" / "0" / "points3D.txt"
        p.write_text(p.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        return sfm
    raise AssertionError(what)


@pytest.mark.parametrize(
    "what",
    [
        "frameset_json_truncated",
        "frameset_json_missing",
        "frameset_image_edited",
        "frameset_frames_missing",
        "frameset_is_a_file",
        "frameset_is_a_symlink",
        "sfm_json_truncated",
        "sfm_json_missing",
        "sfm_model_edited",
    ],
)
def test_vt27_a_damaged_stage_is_refused_named_and_kept(tmp_path, what):
    """AD-14: a stage directory under its final name whose record is missing, truncated or fails
    its checker is neither skipped nor removed; the refusal names it and what to do."""
    case = Case(tmp_path, "image_set")
    case.run(stop_after="sfm")
    stage_dir = _damage(case.wd, what)
    before = _listing(tmp_path)
    with pytest.raises(ContractError) as e:
        case.run(stop_after="sfm")
    msg = _folded(e.value)
    assert f"{stage_dir}:" in msg and DAMAGED in msg
    assert _listing(tmp_path) == before
    assert len(case.sfm.calls) == 1 and case.trainer.calls == []
    argv = ["visual", "run", str(case.source), str(case.wd), "--kind", "image_set"]
    # A terminal wide enough that rich never breaks the path in its error line, however long
    # the test's tmp path is (the default 80 columns split it).
    res = runner.invoke(app, [*argv, "--stop-after", "sfm"], env={"COLUMNS": "4096"})
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert str(stage_dir) in text and DAMAGED in text and NOT_METRIC_BANNER not in text
    assert _listing(tmp_path) == before


@pytest.mark.parametrize("what", ["truncated", "model_edited", "symlink"])
def test_vt27_a_damaged_visual_run_is_refused_named_and_kept(tmp_path, what):
    """D26: inside the ``visual/`` lock, a directory under a visual-run name that fails
    ``check_visual`` is damaged, whatever its settings; failed logs and other names are not
    stage directories."""
    case = Case(tmp_path, "image_set")
    first = case.run()
    vis = case.wd / "visual"
    (vis / "visual_20261217_aaaaaa.failed.log").write_bytes(b"a kept trainer log\n")
    (vis / "notes").mkdir()
    if what == "truncated":
        bad = first.visual_dir
        p = bad / VISUAL_FILE
        p.write_bytes(p.read_bytes()[:300])
    elif what == "model_edited":  # visual.json intact; the model is not the one it names
        bad = first.visual_dir
        (model,) = (bad / "model").iterdir()
        model.write_bytes(model.read_bytes() + b"\0")
    else:
        bad = vis / "visual_20261217_bbbbbb"
        bad.symlink_to(first.visual_dir, target_is_directory=True)
    before = _listing(tmp_path)
    with pytest.raises(ContractError) as e:
        case.run(profile="full")
    msg = _folded(e.value)
    assert f"{bad}:" in msg and DAMAGED in msg
    assert _listing(tmp_path) == before
    assert len(case.trainer.calls) == 1


@pytest.mark.parametrize("created_at", ["2026-12-17T01:02:03", "the day before"])
def test_vt27_a_visual_run_whose_time_the_gate_did_not_write_is_damaged(tmp_path, created_at):
    """§6 picks the newest ``created_at``; the gate writes it with its UTC offset. A run that
    passes ``check_visual`` but carries another time (no offset, not a time at all) cannot be
    ordered among the others: it is damaged, named and kept, never skipped to or compared
    into a crash."""
    case = Case(tmp_path, "image_set")
    first = case.run()
    resave_record(first.visual_dir, created_at=created_at)
    assert check_visual(first.visual_dir).created_at == created_at
    before = _listing(tmp_path)
    with pytest.raises(ContractError) as e:
        case.run()
    msg = _folded(e.value)
    assert f"{first.visual_dir}:" in msg and DAMAGED in msg and repr(created_at) in msg
    assert _listing(tmp_path) == before
    assert len(case.trainer.calls) == 1


def _other_video(case: Case) -> None:
    case.source.write_bytes(case.source.read_bytes() + b"another clip\n")


def _other_folder(case: Case) -> None:
    other = case.root / "other_src"
    textured_frames(other, 3, (64, 48), seed=7)
    case.source = other


def _edited_photo(case: Case) -> None:
    img = sorted(case.source.iterdir())[1]
    img.write_bytes(img.read_bytes() + b"\0")


def _extra_photo(case: Case) -> None:
    textured_frames(case.source / "sub", 1, (64, 48), seed=9)


@pytest.mark.parametrize(
    ("kind", "change", "field"),
    [
        ("video360", {"fps": 3.0}, "extraction.fps: recorded 2.0, requested 3.0"),
        ("video", {"max_frames": 2}, "selection.max_frames: recorded None, requested 2"),
        ("video", _other_video, "source_sha256"),
        ("image_set", _other_folder, "SOURCE tree digest"),
        ("image_set", _edited_photo, "SOURCE tree digest"),
        ("image_set", _extra_photo, "SOURCE tree digest"),
        ("image_set", {"max_frames": 2}, "selection.max_frames"),
    ],
    ids=["fps", "max_frames", "other_video", "other_folder", "edited", "extra", "max_frames_dir"],
)
def test_vt27_a_request_with_another_input_or_setting_is_refused(tmp_path, kind, change, field):
    case = Case(tmp_path, kind)
    case.run(stop_after="sfm")
    kw = change if isinstance(change, dict) else {}
    if callable(change):
        change(case)
    before = _listing(case.wd)
    with pytest.raises(ContractError) as e:
        case.run(stop_after="sfm", **kw)
    msg = _folded(e.value)
    assert f"{case.wd / 'frameset'}: frame set" in msg and DIFFERS in msg and field in msg
    assert _listing(case.wd) == before
    if case.extractor is not None:
        assert len(case.extractor.calls) == 1
    if kind == "image_set":
        args = [case.source, case.wd, "--kind", kind, "--stop-after", "frameset"]
        args += ["--max-frames", "2"] if kw else []
        res = _cli(*args)
        assert res.exit_code == 2 and res.exit_code != 1, res.output
        assert DIFFERS in _plain(res.output) and field in _plain(res.output)
        assert _listing(case.wd) == before


def test_vt27_stages_written_with_other_phase3_settings_differ(tmp_path):
    """D16: a frame set or SfM a Phase 3 command wrote into the WORKDIR with values a visual run
    never uses is "differs", never "done" (fail-closed)."""
    case = Case(tmp_path, "image_set")
    case.wd.mkdir()
    build_frameset(case.wd / "frameset", kind="image_set", image_dir=case.src, blur_threshold=50.0)
    with pytest.raises(ContractError, match=r"selection\.blur_threshold: recorded 50\.0"):
        case.run(stop_after="frameset")
    shutil.rmtree(case.wd / "frameset")
    build_frameset(
        case.wd / "frameset", kind="image_set", image_dir=case.src, mask_boxes=[(0, 0, 8, 8)]
    )
    with pytest.raises(ContractError) as e:
        case.run(stop_after="frameset")
    assert "nadir_el_deg: recorded 'masks other than one nadir mask per image'" in (
        _folded(e.value)
    )
    shutil.rmtree(case.wd / "frameset")
    case.run(stop_after="frameset")
    for options, mapper, field in [
        (SfMOptions(), "global", "options.camera_model: recorded 'PINHOLE'"),
        (visual_sfm_options("image_set"), "incremental", "backend: recorded"),
        (
            SfMOptions(camera_model="SIMPLE_PINHOLE", extra={"Mapper.x": "1"}),
            "global",
            "options.extra",
        ),
        (
            SfMOptions(camera_model="SIMPLE_PINHOLE", vocab_tree=tmp_path / "vocab.bin"),
            "global",
            "options.vocab_tree: recorded 'vocab.bin'",
        ),
        (
            SfMOptions(camera_model="SIMPLE_PINHOLE", camera_params=[60.0, 32.0, 24.0]),
            "global",
            "options.camera_params",
        ),
    ]:
        run_sfm(
            case.wd / "frameset",
            case.wd / "sfm",
            options=options,
            mapper=mapper,
            executor=StandInSfm(),
        )
        with pytest.raises(ContractError) as e:
            case.run(stop_after="sfm")
        assert DIFFERS in _folded(e.value) and field in _folded(e.value)
        shutil.rmtree(case.wd / "sfm")
    assert case.sfm.calls == []


@pytest.mark.parametrize(
    ("setting", "field"),
    [
        ({"scale_width": 32}, "extraction.scale_width: recorded 32, requested None"),
        ({"start_s": 1.0}, "extraction.start_s"),
        ({"duration_s": 4.0}, "extraction.duration_s"),
        ({"pattern": "f_%04d.png"}, "extraction.pattern"),
        ({"interval_s": 1.0}, "selection.interval_s: recorded 1.0, requested 0.5"),
    ],
)
def test_vt27_a_video_frame_set_with_other_extraction_settings_differs(tmp_path, setting, field):
    """D16 for a video file: extraction settings ``visual run`` never sets (Phase 3's CLI
    can) are compared with Phase 3's defaults."""
    case = Case(tmp_path, "video")
    case.wd.mkdir()
    build_frameset(
        case.wd / "frameset",
        kind="video",
        video=case.source,
        synthetic_fps=DEFAULT_FPS,
        extractor=copy_extractor(case.src),
        **setting,
    )
    with pytest.raises(ContractError) as e:
        case.run(stop_after="frameset")
    assert DIFFERS in _folded(e.value) and field in _folded(e.value)
    assert case.extractor.calls == []


def test_vt27_an_sfm_without_its_frame_set_is_refused_before_the_frame_stage(tmp_path):
    case = Case(tmp_path, "video")
    case.run(stop_after="sfm")
    shutil.rmtree(case.wd / "frameset")
    before = _listing(case.wd)
    with pytest.raises(ContractError) as e:
        case.run(stop_after="frameset")
    msg = _folded(e.value)
    assert f"{case.wd / 'sfm'}: SfM" in msg and DIFFERS in msg and "frameset/ is absent" in msg
    assert _listing(case.wd) == before and len(case.extractor.calls) == 1


def test_vt27_an_sfm_of_another_frame_set_differs(tmp_path):
    """The SfM stage is bound to the frame set (§5.3 1): a frame set of the same images made
    again has another id, so the SfM beside it is not its reconstruction."""
    case = Case(tmp_path, "image_set")
    case.run(stop_after="sfm")
    old = load_frameset(case.wd / "frameset")[0]
    shutil.rmtree(case.wd / "frameset")
    build_frameset(case.wd / "frameset", kind="image_set", image_dir=case.src)
    new = load_frameset(case.wd / "frameset")[0]
    assert new.images_sha256 == old.images_sha256 and new.frameset_id != old.frameset_id
    with pytest.raises(ContractError) as e:
        case.run(stop_after="sfm")
    assert DIFFERS in _folded(e.value) and f"frameset_id: recorded '{old.frameset_id}'" in (
        _folded(e.value)
    )


def test_vt27_sfm_cpu_alone_is_not_compared(tmp_path):
    """§6: ``use_gpu`` changes how COLMAP runs, not what it reconstructs; the record keeps the
    value the SfM ran with."""
    case = Case(tmp_path, "image_set")
    case.run(stop_after="sfm", sfm_cpu=True)
    assert case.sfm.calls[0][2].use_gpu is False
    res = case.run(stop_after="sfm")
    assert res.stages == {"frameset": "skipped", "sfm": "skipped"} and len(case.sfm.calls) == 1
    assert load_sfm(case.wd / "sfm")[0].options["use_gpu"] is False


def test_vt27_the_train_stage_is_judged_by_its_profile(tmp_path):
    case = Case(tmp_path, "image_set")
    preview = case.run()
    again = case.run()
    assert again.stages["train"] == "skipped" and again.visual_dir == preview.visual_dir
    full = case.run(profile="full")
    assert full.stages["train"] == "written" and full.visual_dir != preview.visual_dir
    assert full.record.trainer.profile.max_steps == 30000
    back = case.run(profile="preview")
    assert back.stages["train"] == "skipped" and back.visual_dir == preview.visual_dir
    assert len(case.trainer.calls) == 2
    assert len(find_visual_runs(case.wd / "visual")) == 2


def test_vt61_a_data_factor_only_rerun_writes_a_new_visual_run(tmp_path):
    case = Case(tmp_path, "image_set")
    f4 = case.run()
    assert f4.record.trainer_input.data_factor == 4
    f2 = case.run(data_factor=2)
    assert f2.stages == {"frameset": "skipped", "sfm": "skipped", "train": "written"}
    assert f2.visual_dir != f4.visual_dir and f2.record.trainer_input.data_factor == 2
    assert case.run(data_factor=2).visual_dir == f2.visual_dir
    assert case.run(data_factor=4).visual_dir == f4.visual_dir
    assert len(case.trainer.calls) == 2


def test_the_newest_complete_run_is_the_one_skipped_to(tmp_path):
    """§6: "여럿이면 가장 최근 created_at". ``visual train`` always writes a new run, so two
    runs of the same settings can sit side by side."""
    case = Case(tmp_path, "image_set")
    case.run(stop_after="sfm")
    made = []
    for _ in range(2):
        rec, d = train_visual(
            case.wd / "frameset",
            case.wd / "sfm",
            case.wd / "visual",
            profile="preview",
            trainer_executor=StandInTrainer(),
            echo=lambda _l: None,
        )
        made.append((rec.created_at, d))
    newest = max(made)[1]
    res = case.run()
    assert res.stages["train"] == "skipped" and res.visual_dir == newest
    assert case.trainer.calls == []


# ---------------------------------------------------------------- handled failures, rename


@pytest.mark.parametrize(
    ("error", "expect", "fragment"),
    [
        (ContractError("stand-in extraction refused"), ContractError, "stand-in extraction"),
        (
            subprocess.CalledProcessError(1, ["ffmpeg", "-i", "clip.mp4"]),
            ContractError,
            "ffmpeg exited with code 1 while extracting frames from",
        ),
        (
            MissingDependencyError("ffmpeg", "video", "frame extraction"),
            MissingDependencyError,
            "ffmpeg",
        ),
        (KeyboardInterrupt(), KeyboardInterrupt, ""),
    ],
    ids=["contract", "ffmpeg_exit_1", "no_ffmpeg", "interrupt"],
)
def test_a_handled_frame_stage_failure_leaves_no_partial(tmp_path, error, expect, fragment):
    """AD-10: a handled failure removes the stage's ``.partial``. ffmpeg's non-zero exit is a
    ``CalledProcessError`` out of Phase 3 (exit 1 there); the visual boundary makes it 2 (§6)."""
    case = Case(tmp_path, "video")
    case.extractor.raise_ = error
    with pytest.raises(expect) as e:
        case.run(stop_after="frameset")
    assert fragment in _folded(e.value)
    assert sorted(p.name for p in case.wd.iterdir()) == [LOCK_FILE]


def test_a_handled_sfm_stage_failure_leaves_no_partial(tmp_path):
    case = Case(tmp_path, "image_set")
    case.sfm = StandInSfm(fail=True)
    with pytest.raises(ContractError, match="stand-in SfM: asked to fail"):
        case.run(stop_after="sfm")
    assert sorted(p.name for p in case.wd.iterdir()) == [LOCK_FILE, "frameset"]


@pytest.mark.parametrize("stage", ["frameset", "sfm"])
def test_a_final_name_taken_during_a_stage_is_not_written_over(tmp_path, stage):
    """AD-10: a stage is written once. If its final name appears while the stage runs (an empty
    directory, which a POSIX rename would replace without a word), the stage is refused and its
    complete ``.partial`` removed as a handled failure; the directory found there is kept."""
    case = Case(tmp_path, "video")
    final = case.wd / stage

    def take_the_name() -> None:
        final.mkdir()

    if stage == "frameset":
        copy = case.extractor.copy

        def extract(video, out_dir, settings):
            take_the_name()
            return copy(video, out_dir, settings)

        case.extractor.copy = extract
    else:
        case.run(stop_after="frameset")
        sfm = case.sfm

        def reconstruct(images_dir, work_dir, opts):
            take_the_name()
            return sfm(images_dir, work_dir, opts)

        case.sfm = reconstruct
    with pytest.raises(ContractError, match=f"{final} already exists; a stage is written once"):
        case.run(stop_after=stage)
    assert final.is_dir() and list(final.iterdir()) == []
    assert not (case.wd / f"{stage}.partial").exists()


@pytest.mark.parametrize("stage", ["frameset", "sfm"])
def test_a_failed_rename_leaves_the_stage_partial_for_the_next_run(tmp_path, monkeypatch, stage):
    """AD-10's one exception: the rename fails → ``ContractError``, the complete ``.partial``
    stays (no retry), and the next lock holder removes it and runs the stage again."""
    case = Case(tmp_path, "image_set")
    partial = case.wd / f"{stage}.partial"
    real = os.replace
    tries: list[str] = []

    def failing(src, dst):
        if Path(src) == partial:
            tries.append(str(src))
            raise OSError(16, "Device or resource busy")
        return real(src, dst)

    monkeypatch.setattr(run_mod.os, "replace", failing)
    with pytest.raises(ContractError) as e:
        case.run(stop_after=stage)
    assert f"could not rename {partial}" in _folded(e.value)
    assert "is left in place" in _folded(e.value)
    assert len(tries) == 1 and partial.is_dir() and not (case.wd / stage).exists()
    monkeypatch.setattr(run_mod.os, "replace", real)
    res = case.run(stop_after=stage)
    assert res.stages[stage] == "written" and not partial.exists()
    assert any(s.startswith(f"removed {partial}: an unfinished {stage} stage") for s in case.lines)


# ---------------------------------------------------------------- locks


def test_a_workdir_another_writer_holds_is_left_untouched(tmp_path):
    case = Case(tmp_path, "image_set")
    case.run(stop_after="frameset")
    (case.wd / "sfm.partial").mkdir()
    before = _listing(case.wd)
    with write_lock(case.wd):
        with pytest.raises(ContractError) as e:
            case.run(stop_after="sfm")
        assert f"{CONTENTION} {case.wd}" in _folded(e.value)
    assert _listing(case.wd) == before and case.lines[-1].startswith("frameset: written")


def test_visual_partials_are_left_to_the_holder_of_the_visual_lock(tmp_path):
    """§4.1, D25: ``visual/*.partial`` is removed only under ``visual/``'s own lock, which a
    ``visual train`` into ``WORKDIR/visual`` may hold while this run holds WORKDIR's."""
    case = Case(tmp_path, "image_set")
    case.run(stop_after="sfm")
    vis = case.wd / "visual"
    stale = vis / "visual_20261217_cccccc.partial"
    (stale / "trainer").mkdir(parents=True)
    with write_lock(vis):
        before = _listing(vis)
        with pytest.raises(ContractError) as e:
            case.run()
        assert f"{CONTENTION} {vis}" in _folded(e.value)
    assert _listing(vis) == before and case.trainer.calls == []
    res = case.run()
    assert res.stages["train"] == "written" and not stale.exists()
    assert any(s.startswith(f"removed {stale}: an unfinished visual run") for s in case.lines)


def test_each_stage_runs_under_the_lock_of_the_directory_it_writes(tmp_path):
    """§4.1: the frame and SfM stages run while this process holds WORKDIR's lock (and not yet
    ``visual/``'s); the trainer runs while it holds both. What Phase 3 starts for the first two
    (ffmpeg, COLMAP) does not inherit the lock: a recorded limit (run.py, §12)."""
    case = Case(tmp_path, "video")
    seen: dict[str, tuple[bool, bool]] = {}

    def locks() -> tuple[bool, bool]:
        return holds_lock(case.wd), holds_lock(case.wd / "visual")

    copy = case.extractor.copy

    def extract(video, out_dir, settings):
        seen["frameset"] = locks()
        return copy(video, out_dir, settings)

    case.extractor.copy = extract
    sfm = case.sfm

    def reconstruct(images_dir, work_dir, opts):
        seen["sfm"] = locks()
        return sfm(images_dir, work_dir, opts)

    stand_in = case.trainer

    class Trainer:
        name = stand_in.name

        def __call__(self, argv, env, log_path):
            seen["train"] = locks()
            return stand_in(argv, env, log_path)

    res = case.run(sfm_executor=reconstruct, trainer_executor=Trainer())
    assert res.stages == {"frameset": "written", "sfm": "written", "train": "written"}
    assert seen == {"frameset": (True, False), "sfm": (True, False), "train": (True, True)}
    assert held_lock_fds() == () and not holds_lock(case.wd)


_FIXTURE_TRAINER = "# fixture trainer file: its digest stands for the pinned upstream one\n"


class NativeSeam:
    """What replaces ``NativeTrainer`` in a test: records the inodes of the write locks this
    process holds when the native trainer would start, then lets a ``StandInTrainer`` do
    upstream's part."""

    def __init__(self) -> None:
        self.stand_in = StandInTrainer()
        self.held: list[list[int]] = []

    def factory(self):
        seam = self

        class Recorder:
            name = "native"

            def __call__(self, argv, env, log_path):
                seam.held.append(sorted(os.fstat(fd).st_ino for fd in held_lock_fds()))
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
    seam = NativeSeam()
    monkeypatch.setattr(train_mod, "NativeTrainer", seam.factory)
    return seam


def test_the_native_trainer_of_a_visual_run_holds_both_write_locks(tmp_path, native):
    """Carry-forward of the lock review: the native trainer is handed every lock this process
    holds (``held_lock_fds``); during a ``visual run``'s train stage those are WORKDIR's and
    ``visual/``'s, so neither directory's ``.partial`` can be judged dead while it runs."""
    case = Case(tmp_path, "image_set")
    res = case.run(trainer_executor=None)
    assert res.stages["train"] == "written" and res.record.execution.runner == "native"
    want = sorted(os.stat(d / LOCK_FILE).st_ino for d in (case.wd, case.wd / "visual"))
    assert native.held == [want]
    assert held_lock_fds() == ()


def test_the_command_trains_through_the_native_route_and_prints_the_run(tmp_path, native):
    """The command substitutes nothing: with the frame set and SfM already complete (made by the
    library with the SfM stand-in), ``visual run`` skips them and trains on the native route."""
    case = Case(tmp_path, "image_set")
    case.run(stop_after="sfm")
    res = _cli(
        case.source, case.wd, "--kind", "image_set", "--profile", "preview", "--data-factor", "2"
    )
    assert res.exit_code == 0, res.output
    ((rec, d),) = find_visual_runs(case.wd / "visual")
    assert res.output.splitlines() == [
        f"frameset: skipped, {case.wd / 'frameset'} is complete for this request (frame set "
        f"{rec.source.frameset_id})",
        f"sfm: skipped, {case.wd / 'sfm'} is complete for this request (SfM {rec.sfm.sfm_id})",
        f"train: written {d} (visual run {rec.visual_id})",
        "real_training_execution: false (runner native)",
        "profile preview, data_factor 2, 3 images, 600 Gaussians",
        NOT_METRIC_BANNER,
    ]
    assert rec.source.source_tree_sha256 == tree_digest(case.source)
    assert len(native.held) == 1 and len(native.stand_in.calls) == 1
    res = _cli(
        case.source, case.wd, "--kind", "image_set", "--profile", "preview", "--data-factor", "2"
    )
    assert res.exit_code == 0, res.output
    assert res.output.splitlines()[2:] == [
        f"train: skipped, {d} is complete for this request (visual run {rec.visual_id})",
        "real_training_execution: false (runner native)",
        "profile preview, data_factor 2, 3 images, 600 Gaussians",
        NOT_METRIC_BANNER,
    ]
    assert len(native.stand_in.calls) == 1


_BLOCKING_TRAINER = """
import os, sys, time
from pathlib import Path

here = Path(__file__).resolve().parent
tmp = here / "started.tmp"
tmp.write_text(str(os.getpid()), encoding="utf-8")
tmp.replace(here / "started")
deadline = time.monotonic() + 120
while not (here / "release").exists() and time.monotonic() < deadline:
    time.sleep(0.05)
sys.exit(0)
"""

_RUN = """
import hashlib, sys
from pathlib import Path

import minegs.visual.train as train
from minegs.visual.run import visual_run

source, workdir, script = sys.argv[1:4]
# The native route on a CPU host: the pinned digest is the fixture trainer's, CUDA is reported.
train.UPSTREAM_TRAINER_SHA256 = hashlib.sha256(Path(script).read_bytes()).hexdigest()
train.torch_cuda_available = lambda: True
train.gsplat_version = lambda: None
train.cuda_gpu_model = lambda: None
visual_run(source, workdir, kind="image_set", profile="preview")
"""


def _child_env(**extra: str) -> dict[str, str]:
    """The child imports the same minegs tree as this test run."""
    root = str(Path(run_mod.__file__).resolve().parents[2])
    path = [root, *filter(None, [os.environ.get("PYTHONPATH")])]
    return {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(path),
        "PYTHONDONTWRITEBYTECODE": "1",
        **extra,
    }


def _wait_for(path: Path, proc: subprocess.Popen, what: str) -> None:
    deadline = time.monotonic() + 60
    while not path.exists():
        if proc.poll() is not None:
            _, err = proc.communicate()
            raise AssertionError(f"{what} exited early: {err.decode(errors='replace')}")
        if time.monotonic() > deadline:
            raise AssertionError(f"{what} did not start within 60 s")
        time.sleep(0.05)


def _lock_is_free(directory: Path) -> bool:
    try:
        with write_lock(directory):
            return True
    except ContractError:
        return False


def test_a_trainer_that_outlives_its_killed_visual_run_keeps_both_locks(tmp_path):
    """§4.1 premise, end to end: a ``visual run`` killed by SIGKILL in its train stage (none of
    its cleanup runs) leaves WORKDIR and ``visual/`` locked until the orphaned trainer exits, so
    the next run neither judges nor removes anything under it. Then it removes the dead run's
    ``visual/<id>.partial`` and trains."""
    case = Case(tmp_path, "image_set")
    case.run(stop_after="sfm")
    tdir = tmp_path / "trainer"
    tdir.mkdir()
    script = tdir / "simple_trainer.py"
    script.write_text(_BLOCKING_TRAINER, encoding="utf-8")
    child = subprocess.Popen(
        [sys.executable, "-c", _RUN, str(case.source), str(case.wd), str(script)],
        env=_child_env(MINEGS_GSPLAT_TRAINER=str(script)),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        _wait_for(tdir / "started", child, "the visual run")
        trainer_pid = int((tdir / "started").read_text(encoding="utf-8"))
        (partial,) = (case.wd / "visual").glob("visual_*.partial")
        before = _listing(case.wd)
        child.kill()  # SIGKILL
        child.communicate(timeout=60)
        assert child.returncode == -signal.SIGKILL
        os.kill(trainer_pid, 0)  # the trainer still runs, orphaned

        with pytest.raises(ContractError) as e:
            case.run()
        assert f"{CONTENTION} {case.wd}" in _folded(e.value)
        assert case.lines[-1].startswith("sfm: written")  # nothing judged or printed
        assert _listing(case.wd) == before
        assert not _lock_is_free(case.wd / "visual")
    finally:
        (tdir / "release").write_text("go\n", encoding="utf-8")
        if child.poll() is None:
            child.kill()
            child.communicate(timeout=60)

    deadline = time.monotonic() + 60
    while not (_lock_is_free(case.wd) and _lock_is_free(case.wd / "visual")):
        assert time.monotonic() < deadline, "the trainer did not release the locks within 60 s"
        time.sleep(0.05)
    res = case.run()
    assert res.stages == {"frameset": "skipped", "sfm": "skipped", "train": "written"}
    assert not partial.exists()
    assert any(s.startswith(f"removed {partial}: an unfinished visual run") for s in case.lines)
    check_visual(res.visual_dir)


# ---------------------------------------------------------------- the command, the constants


def test_the_command_prints_each_stage_and_ends_with_the_banner(tmp_path):
    case = Case(tmp_path, "image_set")
    res = _cli(case.source, case.wd, "--kind", "image_set", "--stop-after", "frameset")
    assert res.exit_code == 0, res.output
    lines = res.output.splitlines()
    rec_fs, _ = load_frameset(case.wd / "frameset")
    assert lines == [
        f"frameset: written {case.wd / 'frameset'} (frame set {rec_fs.frameset_id}, 3 images)",
        NOT_METRIC_BANNER,
    ]
    res = _cli(
        case.source,
        case.wd,
        "--kind",
        "image_set",
        "--stop-after",
        "frameset",
        "--profile",
        "full",
        "--data-factor",
        "2",
        "--sfm-cpu",
    )
    assert res.exit_code == 0, res.output
    assert res.output.splitlines() == [
        f"frameset: skipped, {case.wd / 'frameset'} is complete for this request (frame set "
        f"{rec_fs.frameset_id})",
        NOT_METRIC_BANNER,
    ]


def test_the_help_of_visual_run_names_no_unit_and_no_metric(tmp_path):
    """The §5.2 patterns over the whole help; the Phase 8 words over it with exactly the option
    name ``--stop-after`` taken out (D27; the full V-T7 check is WP8's)."""
    res = runner.invoke(app, ["visual", "run", "--help"])
    assert res.exit_code == 0, res.output
    text = _plain(res.output)
    assert "metric" not in text.lower()
    assert visual_unit_violations([text]) == []
    assert text.count("--stop-after") == 1
    assert not FORBIDDEN.search(text.replace("--stop-after", " "))


def test_the_constants_are_phase3_s_defaults():
    """§5.9: the fps passed for a video360 file is Phase 3's extraction default; §5.5: the 360
    ring is the Phase 3 ``video frameset`` command's default ring; D16: the selection defaults,
    which Phase 3's resolver gives (the CLI's are None; Phase 10 P10-33: the threshold method's
    60/6, the window method's 0.5 s out of a 10 per second sample)."""
    from minegs.cli import ingest as ingest_cli
    from minegs.ingest.video import build as build_mod

    params = inspect.signature(ingest_cli.video_frameset).parameters
    opts = {name: p.default.default for name, p in params.items()}
    ring = RingCropSpec(
        n_yaw=opts["n_yaw"],
        fov_deg=opts["fov_deg"],
        width=opts["size"],
        height=opts["size"],
        pitches_deg=[float(v) for v in opts["pitches_deg"].split(",")],
        yaw_offset_deg=opts["yaw_offset_deg"],
    )
    assert ring == VISUAL_RING
    assert (opts["blur"], opts["hamming"], opts["interval_s"]) == (None, None, None)
    assert (run_mod.BLUR_THRESHOLD, run_mod.HAMMING_THRESHOLD) == (
        build_mod.THRESHOLD_BLUR,
        build_mod.THRESHOLD_HAMMING,
    )
    assert (run_mod.BLUR_THRESHOLD, run_mod.HAMMING_THRESHOLD) == (60.0, 6)
    assert run_mod.INTERVAL_S == 0.5 and run_mod.CANDIDATE_FPS == 10.0
    assert DEFAULT_FPS == 2.0 and run_mod.FRAME_PATTERN == "v_%06d.png"


def test_the_visual_sfm_options_are_section_5_4_s_and_fresh_each_time():
    a = visual_sfm_options("video")
    assert (a.camera_model, a.fix_intrinsics, a.extra, a.use_gpu) == (
        "SIMPLE_PINHOLE",
        False,
        {},
        True,
    )
    assert visual_sfm_options("image_set") == a
    b = visual_sfm_options("video360", sfm_cpu=True)
    assert (b.camera_model, b.fix_intrinsics, b.use_gpu) == ("PINHOLE", True, False)
    assert b.extra == {"GlobalMapper.skip_retriangulation": "1"}
    assert (a.matcher, a.vocab_tree, a.camera_params) == ("sequential", None, None)
    a.extra["x"] = "1"
    assert visual_sfm_options("video").extra == {} and visual_sfm_options("video") is not a
    with pytest.raises(ContractError, match="unknown kind"):
        visual_sfm_options("pictures")


def _non_docstring_literals(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docs = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        and node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
    }
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs
    ]


def test_every_message_fragment_passes_the_visual_wording_guard():
    """§5.2 over every literal of ``visual run``'s code; the Phase 8 words too, where only the
    option name ``--stop-after`` itself is exempt (D27)."""
    strings = _non_docstring_literals(Path(run_mod.__file__))
    assert strings and visual_violations(strings) == []
    from minegs.cli import visual as cli_visual

    cli_strings = _non_docstring_literals(Path(cli_visual.__file__))
    assert "--stop-after" in cli_strings
    assert visual_unit_violations(cli_strings) == []
    assert visual_violations([s for s in cli_strings if s != "--stop-after"]) == []
    assert json.dumps(cli_strings, ensure_ascii=False).count("--stop-after") == 1


# ---------------------------------------------------------------- WP3-4 review: what resume compares
#
# Each comparison of §6 and D16 that a resume makes is pinned by a case where it alone differs:
# the train stage's SfM (AD-14 "같은 sfm_id"), the frame stage's kind, panorama convention, ring
# and nadir coverage. A train-stage refusal says the frame and SfM stages are kept, and the stage
# process's own messages pass the wording guard.

from minegs.ingest.common.geometry import PanoConvention  # noqa: E402
from minegs.ingest.video.models import check_frameset  # noqa: E402
from minegs.visual import stage_process as stage_mod  # noqa: E402
from minegs.visual.theta import THETA_PRESET_SOURCE  # noqa: E402


def test_vt27_a_visual_run_of_another_sfm_is_not_the_train_stage_of_this_one(tmp_path):
    """AD-14, §6 "학습 단계: 같은 sfm_id …": once ``sfm/`` is another reconstruction (the old one
    moved away, the SfM stage run again), the visual run trained on the old one is not this
    request's train stage. A new run is written on the new SfM, and the old one stays as it is."""
    case = Case(tmp_path, "image_set")
    first = case.run()
    old_run = _listing(first.visual_dir)
    shutil.move(str(case.wd / "sfm"), str(tmp_path / "old_sfm"))
    again = case.run()
    assert again.stages == {"frameset": "skipped", "sfm": "written", "train": "written"}
    new_sfm, _ = load_sfm(case.wd / "sfm")
    assert new_sfm.sfm_id != first.record.sfm.sfm_id
    assert again.record.sfm.sfm_id == new_sfm.sfm_id
    assert again.visual_dir != first.visual_dir
    assert _listing(first.visual_dir) == old_run and check_visual(first.visual_dir) == first.record
    assert len(case.sfm.calls) == 2 and len(case.trainer.calls) == 2
    third = case.run()
    assert third.stages["train"] == "skipped" and third.visual_dir == again.visual_dir
    assert len(case.trainer.calls) == 2


def test_vt27_a_folder_written_as_another_kind_differs(tmp_path):
    """§6 "공통: kind": one folder as a video's frames (D22) and as a photo set gives frame sets
    that differ in their kind alone (same images, no extraction, same SfM options), so the kind is
    what refuses the second request."""
    case = Case(tmp_path, "image_set")
    first = visual_run(case.source, case.wd, kind="video", stop_after="frameset", echo=print)
    assert first.stages == {"frameset": "written"}
    before = _listing(case.wd)
    with pytest.raises(ContractError) as e:
        case.run(stop_after="frameset")
    msg = _folded(e.value)
    assert "differs from this request (kind: recorded 'video', requested 'image_set')" in msg
    assert _listing(case.wd) == before
    res = _cli(case.source, case.wd, "--kind", "image_set", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert "kind: recorded 'video', requested 'image_set'" in _plain(res.output)
    assert _listing(case.wd) == before


@pytest.mark.parametrize(
    ("other", "field"),
    [("convention", "pano_convention: recorded"), ("ring", "crop_spec: recorded")],
)
def test_vt27_a_360_frame_set_of_another_convention_or_ring_differs(tmp_path, other, field):
    """§6 "공통: … preset 값 (pano_convention)" and D16 ``crop_spec``: a 360 frame set that Phase 3
    wrote with the THETA source string but ``az_sign`` +1, or with the THETA preset but a six-yaw
    ring, is not the frame stage of a ``--camera theta`` request; that value alone differs."""
    case = Case(tmp_path, "video360", n=1)
    ring = VISUAL_RING.model_copy(deep=True)
    convention = THETA_PRESET
    if other == "convention":
        convention = PanoConvention(
            az_sign=+1,
            el_flip=False,
            az_offset_deg=180.0,
            source=THETA_PRESET_SOURCE,
            vendor="RICOH THETA",
        )
    else:
        ring = RingCropSpec(
            n_yaw=6, fov_deg=90.0, width=1200, height=1200, pitches_deg=[0.0], yaw_offset_deg=0.0
        )
    case.wd.mkdir()
    build_frameset(
        case.wd / "frameset",
        kind="video360",
        video=case.source,
        fps=DEFAULT_FPS,
        extractor=copy_extractor(case.src),
        ring=ring,
        pano_convention=convention,
    )
    before = _listing(case.wd)
    with pytest.raises(ContractError) as e:
        case.run(stop_after="frameset")
    msg = _folded(e.value)
    assert DIFFERS in msg and field in msg and msg.count(": recorded ") == 1
    after_refusal = _listing(case.wd)
    assert after_refusal.pop(LOCK_FILE) == sha256_file(case.wd / LOCK_FILE)  # the run's empty lock
    assert after_refusal == before and case.extractor.calls == []


def test_vt27_nadir_masks_on_some_images_only_differ(tmp_path):
    """§6 "공통: … nadir": a frame set counts as masked at one elevation only when every image
    has its nadir mask. One whose record lists the masks of all but one image (another writer's;
    still a valid frame set) differs from a request for that elevation."""
    case = Case(tmp_path, "video360", n=1)
    case.run(nadir_el_deg=-30.0, stop_after="frameset")
    fs = case.wd / "frameset"
    rec, _ = load_frameset(fs)
    assert len(rec.masks) == len(rec.images) == 8
    dropped = rec.masks[0]
    fewer = rec.model_copy(update={"masks": rec.masks[1:]})
    (fs / "frameset.json").write_text(fewer.model_dump_json(indent=2), encoding="utf-8")
    (fs / rec.masks_dir / dropped.mask_file).unlink()
    check_frameset(*load_frameset(fs))
    before = _listing(case.wd)
    with pytest.raises(ContractError) as e:
        case.run(nadir_el_deg=-30.0, stop_after="frameset")
    msg = _folded(e.value)
    assert DIFFERS in msg and msg.count(": recorded ") == 1
    want = "nadir_el_deg: recorded 'masks other than one nadir mask per image', requested -30.0"
    assert want in msg
    assert _listing(case.wd) == before and len(case.extractor.calls) == 1


_KEPT = "in the train stage; frameset/ and sfm/ in {wd} are kept as they are"


def test_a_train_stage_refusal_says_the_frame_and_sfm_stages_are_kept(tmp_path):
    """The train stage refuses with what ``prepare_visual_training`` says (V-T15: 66x50 frames at
    the default factor 4), after this same run wrote ``frameset/`` and ``sfm/``. "Nothing was
    written" is said of the train stage, and the two stages are named as kept: they are."""
    case = Case(tmp_path, "image_set")
    odd = tmp_path / "odd_photos"
    textured_frames(odd, 3, (66, 50))
    case.source = odd
    with pytest.raises(ContractError) as e:
        case.run()
    msg = _folded(e.value)
    assert "data_factor 4 does not divide camera 1 66x50" in msg
    assert msg.endswith("; nothing was written " + _KEPT.format(wd=case.wd))
    assert [s.split(" ")[:2] for s in case.lines] == [
        ["frameset:", "written"],
        ["sfm:", "written"],
    ]
    assert sorted(p.name for p in case.wd.iterdir()) == [LOCK_FILE, "frameset", "sfm"]
    assert case.trainer.calls == []


def test_the_command_says_so_too(tmp_path, native):
    """The same refusal through ``visual run`` (the native route, frame set and SfM complete): the
    stage lines, then the refusal of the train stage with what is kept; exit 2, no banner."""
    case = Case(tmp_path, "image_set")
    odd = tmp_path / "odd_photos"
    textured_frames(odd, 3, (66, 50))
    case.source = odd
    case.run(stop_after="sfm")
    res = _cli(case.source, case.wd, "--kind", "image_set", "--profile", "preview")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    squashed = "".join(res.output.split())
    want = "nothing was written " + _KEPT.format(wd=case.wd)
    assert "".join(want.split()) in squashed
    assert res.output.splitlines()[0].startswith("frameset: skipped")
    assert NOT_METRIC_BANNER not in res.output and native.held == []


def test_the_visual_lock_refusal_says_the_frame_and_sfm_stages_are_kept(tmp_path):
    """§4.1: another writer holds ``visual/``. Nothing there was written or deleted, and the
    frame and SfM stages this run judged or wrote are kept; the refusal says both."""
    case = Case(tmp_path, "image_set")
    case.run(stop_after="sfm")
    vis = case.wd / "visual"
    vis.mkdir()
    with write_lock(vis), pytest.raises(ContractError) as e:
        case.run()
    assert _folded(e.value) == (
        f"{CONTENTION} {vis}; nothing was written or deleted " + _KEPT.format(wd=case.wd)
    )


def test_the_stage_process_messages_pass_the_visual_wording_guard():
    """§5.2 and the Phase 8 words over every literal of the stage process's code."""
    strings = _non_docstring_literals(Path(stage_mod.__file__))
    assert strings and visual_violations(strings) == []


# ---------------------------------------------------------------- final review: what cannot be read


def _wide(*args: str):
    """``_cli`` on a console wide enough that rich never breaks a path in the middle."""
    return runner.invoke(app, ["visual", "run", *map(str, args)], env={"COLUMNS": "4096"})


def _names(root: Path) -> list[str]:
    return sorted(p.name for p in root.iterdir())


def _denied(monkeypatch, module, refuse) -> None:
    """``module.sha256_file`` raises EACCES for each path ``refuse(path)`` names: ``chmod 000``
    stops no read for root, so the error an ordinary user meets is given by hand."""
    real = module.sha256_file

    def sha256_file_(p, *args, **kwargs):
        if refuse(Path(p)):
            raise PermissionError(13, "Permission denied", str(p))
        return real(p, *args, **kwargs)

    monkeypatch.setattr(module, "sha256_file", sha256_file_)


def test_a_source_image_that_cannot_be_read_is_refused_with_no_stage_written(tmp_path, monkeypatch):
    """§6, §7 (exit 1 is a bug): the SOURCE tree digest is read under WORKDIR's lock ahead of
    the stages; an image there this process may not read is a refusal (2) naming SOURCE, with
    nothing written but the lock file (final review: a ``PermissionError`` traceback, exit 1)."""
    case = Case(tmp_path, "image_set")
    denied = case.src / "v_000002.png"
    _denied(monkeypatch, train_mod, lambda p: p == denied)
    res = _wide(case.source, case.wd, "--kind", "image_set", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert f"cannot read SOURCE {case.src} (PermissionError: " in text
    assert "no stage was written" in text
    assert NOT_METRIC_BANNER not in text and "Traceback" not in text
    assert _names(case.wd) == [LOCK_FILE]
    with pytest.raises(ContractError, match="cannot read SOURCE"):
        case.run(stop_after="frameset")
    assert _names(case.wd) == [LOCK_FILE]


def test_a_source_file_name_that_is_not_utf8_is_refused_with_no_stage_written(tmp_path):
    """A SOURCE image whose name is not valid UTF-8 (media written by an older camera or tool)
    cannot enter the tree digest, which encodes names: a refusal (2) that says so, with nothing
    written but the lock file (final review: a ``UnicodeEncodeError`` traceback, exit 1)."""
    case = Case(tmp_path, "image_set")
    odd = os.fsencode(case.src) + b"/\xe9t\xe9.png"
    with open(odd, "wb") as f:
        f.write((case.src / "v_000001.png").read_bytes())
    res = _wide(case.source, case.wd, "--kind", "image_set", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert f"cannot read SOURCE {case.src} (a file name in it is not valid UTF-8: " in text
    assert "UnicodeEncodeError" in text and "no stage was written" in text
    assert NOT_METRIC_BANNER not in text and "Traceback" not in text
    assert _names(case.wd) == [LOCK_FILE]


def test_a_video_source_that_cannot_be_read_on_resume_is_refused_and_its_frame_set_kept(
    tmp_path, monkeypatch
):
    """On resume the frame set of a video SOURCE is compared with SOURCE's sha256 (§6); a SOURCE
    that cannot be read then is a refusal (2), and the complete frame set is left as it is
    (final review: a ``PermissionError`` traceback, exit 1)."""
    case = Case(tmp_path, "video")
    case.run(stop_after="frameset")
    before = _listing(tmp_path)
    _denied(monkeypatch, run_mod, lambda p: p == case.source)
    res = _wide(case.source, case.wd, "--kind", "video", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert f"cannot read SOURCE {case.source} (PermissionError: " in text
    assert NOT_METRIC_BANNER not in text and "Traceback" not in text
    assert _listing(tmp_path) == before


def test_a_frame_set_whose_frames_cannot_be_read_on_resume_is_damaged(tmp_path, monkeypatch):
    """AD-14: a complete ``frameset/`` whose ``frames/`` cannot be read back for the SOURCE
    digest comparison (§6) is damaged: named, kept, "move or delete it" (2), never a traceback
    (final review)."""
    case = Case(tmp_path, "image_set")
    case.run(stop_after="frameset")
    frames = case.wd / "frameset" / "frames"
    assert frames.is_dir()
    before = _listing(tmp_path)
    _denied(monkeypatch, train_mod, lambda p: p.parent == frames)
    rec_fs, _ = load_frameset(case.wd / "frameset")
    want = f"cannot read frame set {rec_fs.frameset_id}'s frames/ (PermissionError: "
    with pytest.raises(ContractError) as e:
        case.run(stop_after="frameset")
    msg = _folded(e.value)
    assert f"{case.wd / 'frameset'}: {want}" in msg and DAMAGED in msg
    res = _wide(case.source, case.wd, "--kind", "image_set", "--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert want in text and DAMAGED in text and "Traceback" not in text
    assert _listing(tmp_path) == before


@pytest.mark.parametrize("how", ["eacces", "nested"])
def test_a_visual_run_whose_record_cannot_be_read_is_damaged_named_and_kept(
    tmp_path, monkeypatch, native, how
):
    """D26, AD-14: under ``visual/``'s lock a run whose ``visual.json`` cannot be read (EACCES,
    or nested too deeply for the JSON decoder) fails ``check_visual`` like any damaged run: the
    train stage names it, keeps it and says "move or delete it" (2), from the library and from
    the command on the native route (final review: ``PermissionError``/``RecursionError``
    tracebacks, exit 1)."""
    case = Case(tmp_path, "image_set")
    first = case.run()
    bad = first.visual_dir
    vj = bad / VISUAL_FILE
    if how == "eacces":
        real = Path.read_text

        def read_text(self, *args, **kwargs):
            if self == vj:
                raise PermissionError(13, "Permission denied", str(vj))
            return real(self, *args, **kwargs)

        monkeypatch.setattr(Path, "read_text", read_text)
        why = "PermissionError"
    else:
        vj.write_text("[" * 100_000 + "]" * 100_000, encoding="utf-8")
        why = "RecursionError"
    before = _listing(tmp_path)
    with pytest.raises(ContractError) as e:
        case.run()
    msg = _folded(e.value)
    assert f"{bad}: {bad}: cannot read {VISUAL_FILE} ({why}: " in msg and DAMAGED in msg
    res = _wide(case.source, case.wd, "--kind", "image_set", "--profile", "preview")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert f"cannot read {VISUAL_FILE} ({why}: " in text and DAMAGED in text
    assert NOT_METRIC_BANNER not in text and "Traceback" not in text
    assert _listing(tmp_path) == before
    assert native.held == [] and len(case.trainer.calls) == 1


# ---------------------------------------------------------------- Phase 10 P10-33: V-T64, V-T66, V-T67
#
# A ``--kind video`` file keeps one frame per 0.5 s window of Phase 3's fixed 10 per second
# sample (docs/PHASE10_CONTRACT.md §13.6 P10-33, PO Q48 (b) of 2026-12-22). ``visual run``
# refuses ``--fps`` for it (⑨), hands a substituted extraction ``synthetic_fps`` (③), and a
# frame set written before the change differs while every other input's stays done (⑫).

from minegs.ingest.video.build import (  # noqa: E402
    extract_frames_recorded,
    select_frames_recorded,
)
from minegs.ingest.video.models import FRAMESET_FILE, INTERVAL_METHOD  # noqa: E402

from visual_fakes import isolated_path  # noqa: E402

KIND_VIDEO_FPS = (
    "--fps is not taken for a --kind video file: Phase 3 keeps one frame per 0.5 s window out "
    "of a fixed 10 per second sample (docs/PHASE10_CONTRACT.md §13.6 P10-33, Q48 b); nothing "
    "was written"
)
#: The fields FrameSetRecord 1.1 adds (Phase 10 P10-33 ⑪), on the selection and on its rows.
WINDOW_FIELDS = ("method", "interval_s", "windows", "empty_windows", "max_gap_s")
ROW_FIELDS = ("sample", "window")


@pytest.mark.parametrize(
    ("fps", "arg"), [(2.0, "2"), (10.0, "10"), (0.0, "0"), (math.nan, "nan")], ids=str
)
def test_vt64_fps_on_a_kind_video_file_is_refused_before_workdir_exists(
    tmp_path, monkeypatch, fps, arg
):
    """⑨ (Q18): ``--fps`` for a ``--kind video`` file is refused, exit 2, before WORKDIR exists
    and before any tool is looked up (PATH holds nothing) or the extractor is called, in the
    library (``check_run_args``, ``visual_run``) and in the command, with no traceback. It is
    the same refusal for a value that is no rate at all (it comes before the finiteness check).
    A ``--kind video`` directory still gets the directory's refusal ("--fps is only for a video
    file"), which comes first. Rules that must make this fail: no refusal (the given rate is
    then silently not used); the refusal placed before the directory check."""
    isolated_path(monkeypatch, tmp_path / "empty_bin")
    case = Case(tmp_path, "video")
    with pytest.raises(ContractError) as e:
        check_run_args(case.source, case.wd, kind="video", fps=fps)
    assert str(e.value) == KIND_VIDEO_FPS
    with pytest.raises(ContractError) as e:
        case.run(fps=fps, stop_after="frameset")
    assert str(e.value) == KIND_VIDEO_FPS
    assert not case.wd.exists() and case.extractor.calls == []
    for last in ("frameset", "sfm"):
        res = _cli(case.source, case.wd, "--kind", "video", "--fps", arg, "--stop-after", last)
        assert res.exit_code == 2 and res.exit_code != 1, res.output
        assert _folded(KIND_VIDEO_FPS) in _plain(res.output)
        assert "Traceback" not in res.output and NOT_METRIC_BANNER not in res.output
        assert not case.wd.exists()
    res = _cli(case.source, case.wd, "--kind", "video", "--stop-after", "frameset")
    assert res.exit_code == 4, res.output  # without --fps the request goes on, to ffmpeg

    folder = Case(tmp_path / "folder", "image_set")
    with pytest.raises(ContractError, match="--fps is only for a video file"):
        check_run_args(folder.source, folder.wd, kind="video", fps=fps)
    res = _cli(folder.source, folder.wd, "--kind", "video", "--fps", arg)
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert "--fps is only for a video file" in _plain(res.output)
    assert "not taken for a --kind video file" not in _plain(res.output)
    assert not folder.wd.exists()


def test_vt66_a_substituted_kind_video_file_is_spaced_at_synthetic_fps_2(tmp_path):
    """③: ``visual run`` hands a substituted extraction of a ``--kind video`` file
    ``synthetic_fps`` ``DEFAULT_FPS`` (2.0) and no ``fps``. Its three frames are then one per
    0.5 s window: three windows, all three kept under their own names, recorded as ``copy`` with
    rate 2.0 (and the window method's 0.0 / -1), and a second run skips the stage. Rules that
    must make this fail: passing the candidate rate 10 (the three frames fall in one window and
    one is kept); passing ``fps`` (Phase 3 refuses it)."""
    case = Case(tmp_path, "video")
    res = case.run(stop_after="frameset")
    assert res.stages == {"frameset": "written"}
    assert case.extractor.calls == [{"pattern": "v_%06d.png", "synthetic_fps": DEFAULT_FPS}]
    assert DEFAULT_FPS == 2.0
    rec, _ = load_frameset(case.wd / "frameset")
    ex, sel = rec.extraction, rec.selection
    assert (ex.method, ex.real_execution, ex.fps, ex.tool_version) == ("copy", False, 2.0, None)
    assert (sel.method, sel.interval_s, sel.blur_threshold, sel.hamming_threshold) == (
        INTERVAL_METHOD,
        0.5,
        0.0,
        -1,
    )
    assert [(d.name, d.sample, d.window, d.keep) for d in sel.decisions] == [
        (f"v_{k + 1:06d}.png", k, k, True) for k in range(3)
    ]
    assert (sel.considered, sel.kept, sel.windows, sel.empty_windows, sel.max_gap_s) == (
        3,
        3,
        3,
        [],
        0.5,
    )
    again = case.run(stop_after="frameset")
    assert again.stages == {"frameset": "skipped"} and len(case.extractor.calls) == 1


def _as_1_0(fs: Path) -> dict:
    """Rewrite ``fs``'s threshold-method record as FrameSetRecord 1.0 had it: schema "1.0" and
    none of 1.1's fields (they are all None on the threshold method, which is checked)."""
    path = fs / FRAMESET_FILE
    data = json.loads(path.read_text(encoding="utf-8"))
    sel = data["selection"]
    assert sel["method"] == "threshold" and [sel[k] for k in WINDOW_FIELDS[1:]] == [None] * 4
    data["schema_version"] = "1.0"
    for key in WINDOW_FIELDS:
        del sel[key]
    for row in sel["decisions"]:
        assert [row[k] for k in ROW_FIELDS] == [None, None]
        for key in ROW_FIELDS:
            del row[key]
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _kind_video_frame_set_before_p10_33(case: Case) -> None:
    """``WORKDIR/frameset`` as ``visual run`` wrote it for this ``--kind video`` file before
    Phase 10 P10-33 (b8814fe): the substituted extraction at fps 2.0 and the threshold method
    (blur 60, dHash 6), in FrameSetRecord 1.0. The images are the same three frames; the
    extraction and selection records are made by the threshold path's own functions, which
    P10-33 did not change."""
    fs = case.wd / "frameset"
    build_frameset(
        fs,
        kind="video",
        video=case.source,
        synthetic_fps=DEFAULT_FPS,
        extractor=copy_extractor(case.src),
    )
    frames, extraction = extract_frames_recorded(
        case.source,
        case.root / "threshold_frames",
        fps=DEFAULT_FPS,
        extractor=copy_extractor(case.src),
    )
    selection = select_frames_recorded(
        frames,
        case.root / "threshold_frames",
        blur_threshold=run_mod.BLUR_THRESHOLD,
        hamming_threshold=run_mod.HAMMING_THRESHOLD,
        max_frames=None,
    )
    path = fs / FRAMESET_FILE
    data = json.loads(path.read_text(encoding="utf-8"))
    data["extraction"] = extraction.model_dump(mode="json")
    data["selection"] = selection.model_dump(mode="json")
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    _as_1_0(fs)


def test_vt67_a_frame_set_written_before_p10_33_differs_and_others_stay_done(tmp_path):
    """⑫: a ``--kind video`` file's frame set written before P10-33 (the threshold method at
    fps 2.0, FrameSetRecord 1.0) loads, migrated, as the threshold method and passes
    ``check_frameset``, so its WORKDIR is not damaged; it differs from a ``visual run`` request
    by its method first, then by the thresholds and the window length it does not have. The
    library and the command refuse it (exit 2) and leave the WORKDIR byte-identical (the run
    adds only its lock file), and the extractor is not called. Rules that must make this fail:
    no 1.0→1.1 migration (damaged instead of differs); no ``selection.method`` comparison."""
    case = Case(tmp_path, "video")
    case.wd.mkdir()
    _kind_video_frame_set_before_p10_33(case)
    on_disk = json.loads((case.wd / "frameset" / FRAMESET_FILE).read_text(encoding="utf-8"))
    assert on_disk["schema_version"] == "1.0" and "method" not in on_disk["selection"]
    rec, root = load_frameset(case.wd / "frameset")
    assert (rec.schema_version, rec.selection.method, rec.extraction.fps) == (
        FrameSetRecord.SCHEMA_VERSION,
        "threshold",
        2.0,
    )
    assert (rec.selection.blur_threshold, rec.selection.hamming_threshold) == (60.0, 6)
    assert rec.selection.kept == 3
    check_frameset(rec, root)

    want = (
        "differs from this request (selection.method: recorded 'threshold', requested "
        "'interval_max_blur'; selection.blur_threshold: recorded 60.0, requested 0.0; "
        "selection.hamming_threshold: recorded 6, requested -1; selection.interval_s: recorded "
        "None, requested 0.5)"
    )
    before = _listing(case.wd)
    with pytest.raises(ContractError) as e:
        case.run(stop_after="frameset")
    before[LOCK_FILE] = sha256_file(case.wd / LOCK_FILE)  # the run's own lock file
    msg = _folded(e.value)
    assert f"{case.wd / 'frameset'}: frame set {rec.frameset_id} {want}" in msg
    assert DAMAGED not in msg
    assert _listing(case.wd) == before and case.extractor.calls == []
    argv = ["visual", "run", str(case.source), str(case.wd), "--kind", "video"]
    res = runner.invoke(app, [*argv, "--stop-after", "frameset"], env={"COLUMNS": "4096"})
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert want in _plain(res.output) and "Traceback" not in res.output
    assert _listing(case.wd) == before


@pytest.mark.parametrize(
    ("kind", "source"),
    [("video360", "file"), ("image_set", "folder"), ("video", "folder")],
    ids=["video360_file", "image_set", "kind_video_folder"],
)
def test_vt67_a_1_0_frame_set_of_every_other_input_stays_done(tmp_path, kind, source):
    """⑫: a FrameSetRecord 1.0 frame stage of a ``--kind video360`` file, a photo folder or a
    ``--kind video`` folder (D22) is still this request's frame stage: skipped, its files kept,
    the extractor not called again. These inputs keep the threshold method. Rules that must
    make this fail: no 1.0→1.1 migration (damaged); the window method for any of these."""
    case = Case(tmp_path, "image_set" if source == "folder" else kind, n=1)

    def run():
        return visual_run(
            case.source,
            case.wd,
            kind=kind,
            stop_after="frameset",
            extractor=case.extractor,
            camera="theta" if kind == "video360" else None,
            echo=case.lines.append,
        )

    assert run().stages == {"frameset": "written"}
    _as_1_0(case.wd / "frameset")
    rec, _ = load_frameset(case.wd / "frameset")
    assert (rec.schema_version, rec.selection.method) == (
        FrameSetRecord.SCHEMA_VERSION,
        "threshold",
    )
    before = _listing(case.wd)
    assert run().stages == {"frameset": "skipped"}
    assert _listing(case.wd) == before
    if case.extractor is not None:
        assert len(case.extractor.calls) == 1


# ---------------------------------------------------------------- Phase 10 P10-36: V-T76
#
# Phase 3 holds and checks the relation between the crops of a panorama, and writes
# ``options.rig_relation "fixed"`` for a 360 set only (docs/PHASE10_CONTRACT.md P10-36 ⑭). A
# resume compares that key for video360 only.

from minegs.ingest.video.sfm.models import SFM_FILE  # noqa: E402

NO_RELATION = "options.rig_relation: recorded '(missing)', requested 'fixed'"


def _sfm_before_p10_36(sfm: Path) -> None:
    """Rewrite ``sfm.json`` as Phase 3 wrote it before P10-36: SfmRecord 1.0, with no relation,
    no focal length diagnostic and no ``rig_relation`` option."""
    path = sfm / SFM_FILE
    data = json.loads(path.read_text(encoding="utf-8"))
    data["schema_version"] = "1.0"
    del data["rig_relation"], data["focal_diagnostics"]
    data["options"].pop("rig_relation", None)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def test_vt76_a_360_sfm_from_before_p10_36_differs(tmp_path):
    """⑭: a complete 360 SfM stage is skipped; the same stage without ``options.rig_relation``
    differs, by that key alone, in the library and in the command (exit 2), and every byte stays."""
    case = Case(tmp_path, "video360", n=2)
    assert case.run(stop_after="sfm").stages == {"frameset": "written", "sfm": "written"}
    assert load_sfm(case.wd / "sfm")[0].options["rig_relation"] == "fixed"
    assert case.run(stop_after="sfm").stages == {"frameset": "skipped", "sfm": "skipped"}

    _sfm_before_p10_36(case.wd / "sfm")
    rec, _ = load_sfm(case.wd / "sfm")
    want = f"SfM {rec.sfm_id} differs from this request ({NO_RELATION})"
    before = _listing(case.wd)
    with pytest.raises(ContractError) as e:
        case.run(stop_after="sfm")
    assert want in _folded(e.value) and DAMAGED not in _folded(e.value)
    argv = ["--kind", "video360", "--camera", "theta", "--stop-after", "sfm"]
    res = _cli(case.source, case.wd, *argv)
    assert res.exit_code == 2 and "Traceback" not in res.output, res.output
    assert want in _plain(res.output)
    assert _listing(case.wd) == before and len(case.sfm.calls) == 1


@pytest.mark.parametrize("kind", ["video", "image_set"])
def test_vt76_the_sfm_of_the_other_kinds_stays_done(tmp_path, kind):
    """⑭: Phase 3 writes no ``rig_relation`` option for video and image_set, so neither a new
    SfM stage nor one from before P10-36 differs."""
    case = Case(tmp_path, kind)
    case.run(stop_after="sfm")
    assert "rig_relation" not in load_sfm(case.wd / "sfm")[0].options
    assert case.run(stop_after="sfm").stages == {"frameset": "skipped", "sfm": "skipped"}
    _sfm_before_p10_36(case.wd / "sfm")
    before = _listing(case.wd)
    assert case.run(stop_after="sfm").stages == {"frameset": "skipped", "sfm": "skipped"}
    assert _listing(case.wd) == before and len(case.sfm.calls) == 1
