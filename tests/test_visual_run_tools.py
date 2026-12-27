"""``visual run`` at its tool boundaries, under its write locks, and without CUDA (Phase 9 V1,
WP4b; docs/PHASE9_CONTRACT.md §4.1, §5.9, §6, §7, §8 V-T23, V-T28, V-T30, V-T31, V-T51).

* The tools run through Phase 3's own code (``extract_frames``, the COLMAP backend) as stand-in
  ``ffmpeg`` and ``colmap`` executables on a PATH that holds nothing else (``isolated_path``), so
  no result depends on what the host has installed. V-T28: the ffmpeg version is the first line
  of ``ffmpeg -version``, in ``source.ffmpeg_version_probe`` and in
  ``provenance.tool_versions.ffmpeg``, never the ``-h`` banner. V-T30: no ffmpeg or no COLMAP →
  4; COLMAP 3.9.1 → 2; a COLMAP without ``global_mapper`` → 2 and no incremental fallback.
  V-T31: ffmpeg exiting non-zero → 2, not 1. Refusals of the request come before a missing tool.
* V-T51 with real processes: a ``visual run`` child holds WORKDIR's lock in its frame stage, a
  ``visual train`` child holds ``WORKDIR/visual``'s while it trains. The parent's run is refused
  and leaves the child's ``.partial`` as it is; after a SIGKILL the next run removes the dead
  child's ``.partial``, says so and runs the stage.
* V-T23 (run part): without CUDA the command is refused with ``NoGpuError`` (2) whatever the
  WORKDIR holds, and so is the library without an injected trainer, before anything is written.
* What Phase 3 starts (ffmpeg, COLMAP) runs while WORKDIR is locked but holds no descriptor of
  the lock (Phase 3 is not changed, #18); the stage process that starts it holds the lock and
  waits for it. The limit left (§12.6): a SIGKILL of the stage process alone.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError, MissingDependencyError, NoGpuError
from minegs.core.provenance import sha256_file
from minegs.ingest.video.build import copy_extractor
from minegs.ingest.video.models import check_frameset, load_frameset
from minegs.visual import run as run_mod
from minegs.visual import train as train_mod
from minegs.visual.lock import LOCK_FILE, held_lock_fds, write_lock
from minegs.visual.records import VISUAL_FILE, VisualRunRecord, check_visual
from minegs.visual.run import visual_run
from minegs.visual.theta import EVIDENCE_ABSENT, describe_evidence
from minegs.viz.wording import NOT_METRIC_BANNER
from typer.testing import CliRunner

from visual_fakes import (
    COLMAP_391_BANNER,
    COLMAP_404_BANNER,
    FAKE_FFMPEG_VERSION,
    FFMPEG_HELP_BANNER,
    StandInSfm,
    StandInTrainer,
    dummy_video,
    fake_colmap_script,
    fake_ffmpeg_script,
    install_fake_tool,
    isolated_path,
    read_calls,
    textured_frames,
)

runner = CliRunner()

CONTENTION = "another minegs process is writing in"
_BOX = re.compile("[\u2500-\u257f]")


def _folded(text: object) -> str:
    return " ".join(str(text).split())


def _plain(text: str) -> str:
    """CLI output with rich's box drawing removed and whitespace folded."""
    return _folded(_BOX.sub(" ", text))


def _squash(text: object) -> str:
    """Without any whitespace: rich may break a long path in the middle on an 80-column
    console, so fragments that hold a path are compared this way."""
    return "".join(str(text).split())


def _names(root: Path) -> list[str]:
    return sorted(p.name for p in root.iterdir())


def _listing(root: Path) -> dict[str, str | None]:
    return {
        p.relative_to(root).as_posix(): (
            "->" + os.readlink(p) if p.is_symlink() else sha256_file(p) if p.is_file() else None
        )
        for p in sorted(root.rglob("*"))
    }


@pytest.fixture(autouse=True)
def _no_host_trainer(tmp_path, monkeypatch):
    """Host-independent trainer lookup: ``MINEGS_GSPLAT_TRAINER`` names a file that does not
    exist, so no test finds whatever upstream script the host has (§5.3 8)."""
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(tmp_path / "no_such_trainer.py"))
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)


class Tools:
    """PATH = ``bin`` alone, and the stand-ins a test installs there; each records its argv."""

    def __init__(self, root: Path, monkeypatch) -> None:
        self.bin = isolated_path(monkeypatch, root / "bin")
        self.ffmpeg_calls = root / "ffmpeg_calls.jsonl"
        self.colmap_calls = root / "colmap_calls.jsonl"

    def ffmpeg(self, frames: Path, **kw) -> None:
        script = fake_ffmpeg_script(frames, calls=self.ffmpeg_calls, **kw)
        install_fake_tool(self.bin, "ffmpeg", script)

    def colmap(self, banner: str = COLMAP_404_BANNER, **kw) -> None:
        script = fake_colmap_script(banner, calls=self.colmap_calls, **kw)
        install_fake_tool(self.bin, "colmap", script)

    def colmap_commands(self) -> list[list[str]]:
        """COLMAP's subcommand calls, without the version probes (``--version``, ``-h``)."""
        return [a for a in read_calls(self.colmap_calls) if a and not a[0].startswith("-")]


@pytest.fixture
def tools(tmp_path, monkeypatch) -> Tools:
    return Tools(tmp_path / "tools", monkeypatch)


class Case:
    """A SOURCE (textured frames as a photo folder, or a stand-in video whose frames are those
    frames), a WORKDIR, and ``visual_run`` with the SfM and trainer stand-ins. The extractor is
    not substituted unless a call asks: a video file goes to Phase 3's ``extract_frames``, which
    runs whatever ``ffmpeg`` the PATH has."""

    def __init__(self, root: Path, kind: str = "video", n: int = 3) -> None:
        self.kind = kind
        size = (256, 128) if kind == "video360" else (64, 48)
        self.frames = root / "frames_src"
        textured_frames(self.frames, n, size, equirect=kind == "video360")
        self.source = self.frames if kind == "image_set" else dummy_video(root / "clip.mp4")
        self.wd = root / "workdir"
        self.sfm = StandInSfm()
        self.trainer = StandInTrainer()
        self.lines: list[str] = []

    def run(self, **kw):
        kw.setdefault("profile", "preview")
        kw.setdefault("sfm_executor", self.sfm)
        kw.setdefault("trainer_executor", self.trainer)
        if self.kind == "video360":
            kw.setdefault("camera", "theta")
        return visual_run(self.source, self.wd, kind=self.kind, echo=self.lines.append, **kw)

    def cli(self, *args: str):
        camera = ["--camera", "theta"] if self.kind == "video360" else []
        argv = ["visual", "run", str(self.source), str(self.wd), "--kind", self.kind, *camera]
        return runner.invoke(app, [*argv, *args])


class ExtractorSpy:
    """The copy extractor of ``src``, counting calls."""

    def __init__(self, src: Path) -> None:
        self.copy = copy_extractor(src)
        self.calls: list[dict] = []

    def __call__(self, video: Path, out_dir: Path, settings: dict) -> list[Path]:
        self.calls.append(dict(settings))
        return self.copy(video, out_dir, settings)


def _value(argv: list[str], flag: str) -> str:
    (i,) = [k for k, a in enumerate(argv) if a == flag]
    return argv[i + 1]


# ---------------------------------------------------------------- V-T28: the ffmpeg version


@pytest.mark.parametrize(("fps", "expect"), [(None, 2.0), (3.0, 3.0)], ids=["default", "given"])
def test_vt28_the_ffmpeg_version_is_the_first_line_of_dash_version_in_both_places(
    tmp_path, tools, fps, expect
):
    """§5.9, #20: ``ffmpeg --version`` fails and ``-h`` prints "Hyper fast Audio and Video
    encoder", which Phase 3 records as the tool version. The visual run reads ``ffmpeg
    -version`` once and records its first line twice: in ``source.ffmpeg_version_probe`` and,
    through ``stamp(tools=…)``, in ``provenance.tool_versions.ffmpeg``. The rate Phase 3 ran is
    the one passed, 2.0 when none is given; ``source.extraction`` has no ``argv``. A video360
    file: a ``--kind video`` file takes no ``--fps`` (Phase 10 P10-33; V-T65)."""
    case = Case(tmp_path, "video360")
    tools.ffmpeg(case.frames)
    res = case.run(fps=fps)  # no extractor: Phase 3 runs "ffmpeg" from PATH
    assert res.stages == {"frameset": "written", "sfm": "written", "train": "written"}

    rec_fs, _ = load_frameset(case.wd / "frameset")
    ex = rec_fs.extraction
    assert (ex.method, ex.real_execution, ex.fps) == ("ffmpeg", True, expect)
    assert ex.tool_version == FFMPEG_HELP_BANNER  # Phase 3's record, unchanged (§5.9)
    calls = read_calls(tools.ffmpeg_calls)
    (extraction,) = [a for a in calls if "-i" in a]
    assert _value(extraction, "-vf") == f"fps={expect}"
    assert _value(extraction, "-i") == str(case.source)
    assert calls.count(["-version"]) == 1  # probed once, by the training gate

    data = json.loads((res.visual_dir / VISUAL_FILE).read_text(encoding="utf-8"))
    source = data["source"]
    assert source["ffmpeg_version_probe"] == FAKE_FFMPEG_VERSION
    assert data["provenance"]["tool_versions"]["ffmpeg"] == FAKE_FFMPEG_VERSION
    assert "Hyper fast" not in json.dumps(data)
    assert source["extraction"] == {"method": "ffmpeg", "real_execution": True, "fps": expect}
    assert source["source_type"] == "file" and source["source_name"] == "clip.mp4"
    assert check_visual(res.visual_dir) == VisualRunRecord.load(res.visual_dir / VISUAL_FILE)


# ---------------------------------------------------------------- V-T30: missing and wrong tools


@pytest.mark.parametrize("kind", ["video", "video360"])
def test_vt30_no_ffmpeg_on_path_is_a_missing_dependency(tmp_path, tools, kind):
    """No ffmpeg (video input) → ``MissingDependencyError`` (4), from the frame stage that needs
    it; the stage's ``.partial`` is removed (a handled failure). A THETA run has said what
    evidence SOURCE carries before that (#23, final review): its one line."""
    case = Case(tmp_path, kind, n=1)
    res = case.cli("--stop-after", "frameset")
    assert res.exit_code == 4 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert "missing dependency: 'ffmpeg' is required for frame extraction" in text
    assert NOT_METRIC_BANNER not in text and "Traceback" not in res.output
    assert _names(case.wd) == [LOCK_FILE]
    said = [describe_evidence(EVIDENCE_ABSENT, is_file=True)] if kind == "video360" else []
    assert [ln for ln in res.output.splitlines() if ln.startswith("camera preset")] == said
    with pytest.raises(MissingDependencyError, match="'ffmpeg' is required"):
        case.run(stop_after="frameset")
    assert _names(case.wd) == [LOCK_FILE] and case.lines == said


@pytest.mark.parametrize("kind", ["image_set", "video"])
def test_vt30_no_colmap_on_path_is_a_missing_dependency(tmp_path, tools, kind):
    """No COLMAP → 4 from the SfM stage; the frame stage before it stays, and neither ``sfm/``
    nor ``sfm.partial/`` is left. The video's frame set was written by the library (ffmpeg's
    part substituted) and is skipped by the command."""
    case = Case(tmp_path, kind)
    if kind == "video":
        case.run(stop_after="frameset", extractor=copy_extractor(case.frames))
    res = case.cli("--stop-after", "sfm")
    assert res.exit_code == 4 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert "missing dependency: 'colmap' is required for SfM" in text
    assert text.startswith("frameset: skipped" if kind == "video" else "frameset: written")
    assert NOT_METRIC_BANNER not in text and "Traceback" not in res.output
    assert _names(case.wd) == [LOCK_FILE, "frameset"]
    with pytest.raises(MissingDependencyError, match="'colmap' is required"):
        case.run(stop_after="sfm", sfm_executor=None)
    assert _names(case.wd) == [LOCK_FILE, "frameset"] and case.sfm.calls == []


def test_a_theta_run_that_fails_at_sfm_has_said_what_evidence_source_carries(tmp_path, tools):
    """#23 ("증거가 없으면 … dual fisheye 를 못 거른다는 사실을 화면과 record 에 남긴다"): the
    evidence line is the run's first line, ahead of any stage, so a THETA run whose later stage
    fails (here: no COLMAP on PATH, 4) still shows that this panorama folder carries none and a
    dual-fisheye input cannot be told apart (final review: the line came only after a run that
    succeeded). The library says it through its echo the same way."""
    src = tmp_path / "panoramas"
    textured_frames(src, 3, (256, 128), equirect=True)  # 2:1, no GPano, no RICOH metadata
    wd = tmp_path / "workdir"
    argv = ["visual", "run", str(src), str(wd), "--kind", "video360", "--camera", "theta"]
    res = runner.invoke(app, [*argv, "--stop-after", "sfm"])
    assert res.exit_code == 4 and res.exit_code != 1, res.output
    line = describe_evidence(EVIDENCE_ABSENT, is_file=False)
    assert "projection evidence: absent" in line and "cannot be told" in line
    lines = res.output.splitlines()
    assert lines[0] == line and lines[1].startswith("frameset: written")
    assert "missing dependency: 'colmap' is required for SfM" in _plain(res.output)
    assert NOT_METRIC_BANNER not in res.output and "Traceback" not in res.output
    assert _names(wd) == [LOCK_FILE, "frameset"]
    said: list[str] = []
    with pytest.raises(MissingDependencyError, match="'colmap' is required"):
        visual_run(src, wd, kind="video360", camera="theta", stop_after="sfm", echo=said.append)
    assert said[0] == line and said[1].startswith("frameset: skipped")


def test_vt30_colmap_3_9_1_is_refused_before_any_command(tmp_path, tools):
    """COLMAP < 4.0 → ``ContractError`` (2) from Phase 3's version check
    (``sfm/base.py``): 3.9.1 has no ``global_mapper``. Only its version is asked."""
    case = Case(tmp_path, "image_set")
    tools.colmap(COLMAP_391_BANNER, has_global_mapper=False)
    res = case.cli("--stop-after", "sfm")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert "COLMAP 3.9.1 is installed, and these commands are written for COLMAP >= 4.0" in text
    assert NOT_METRIC_BANNER not in text and "Traceback" not in res.output
    assert tools.colmap_commands() == []
    assert ["-h"] in read_calls(tools.colmap_calls)
    assert _names(case.wd) == [LOCK_FILE, "frameset"]


def test_vt30_a_colmap_without_global_mapper_fails_and_nothing_else_is_tried(tmp_path, tools):
    """Directive §5.2: a COLMAP that has no ``global_mapper`` fails (2); the incremental
    ``mapper`` is never run in its place, and nothing of the SfM stage is left."""
    case = Case(tmp_path, "image_set")
    tools.colmap(COLMAP_404_BANNER, has_global_mapper=False)
    res = case.cli("--stop-after", "sfm")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert "colmap global_mapper failed with exit code 1" in text
    assert NOT_METRIC_BANNER not in text and "Traceback" not in res.output
    ran = [a[0] for a in tools.colmap_commands()]
    assert ran == ["feature_extractor", "sequential_matcher", "global_mapper"]
    assert "mapper" not in ran
    assert _names(case.wd) == [LOCK_FILE, "frameset"]
    with pytest.raises(ContractError, match="colmap global_mapper failed with exit code 1"):
        case.run(stop_after="sfm", sfm_executor=None)
    assert [a[0] for a in tools.colmap_commands()].count("mapper") == 0
    assert _names(case.wd) == [LOCK_FILE, "frameset"]


@pytest.mark.parametrize(
    ("kind", "sfm_cpu"),
    [("image_set", False), ("image_set", True), ("video360", False)],
    ids=["image_set", "image_set_sfm_cpu", "video360"],
)
def test_the_visual_sfm_options_reach_colmap_and_a_mapper_without_a_model_is_refused(
    tmp_path, tools, kind, sfm_cpu
):
    """§5.4 through Phase 3's real backend: one focal per folder (``SIMPLE_PINHOLE``) for
    photos, fixed crop intrinsics and no retriangulation for 360 crops, the sequential matcher,
    no vocabulary tree, the global mapper and nothing else; ``--sfm-cpu`` reaches COLMAP's SIFT
    as ``use_gpu 0``. A mapper that leaves no reconstruction is refused (2)."""
    case = Case(tmp_path, kind, n=1 if kind == "video360" else 3)
    if kind == "video360":
        case.run(stop_after="frameset", extractor=copy_extractor(case.frames))
    tools.colmap(COLMAP_404_BANNER)
    res = case.cli("--stop-after", "sfm", *(["--sfm-cpu"] if sfm_cpu else []))
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert "SfM produced no reconstruction" in _plain(res.output)
    cmds = tools.colmap_commands()
    names = [a[0] for a in cmds]
    if kind == "video360":
        assert names == [
            "feature_extractor",
            "rig_configurator",
            "sequential_matcher",
            "global_mapper",
            "rig_configurator",
            "bundle_adjuster",
            "model_converter",
            "bundle_adjuster",
            "model_converter",
        ]
    else:
        assert names == [
            "feature_extractor",
            "sequential_matcher",
            "global_mapper",
            "model_converter",
        ]
    fe, matcher = cmds[0], cmds[names.index("sequential_matcher")]
    mapper = cmds[names.index("global_mapper")]
    gpu = "0" if sfm_cpu else "1"
    assert _value(fe, "--FeatureExtraction.use_gpu") == gpu
    assert _value(matcher, "--FeatureMatching.use_gpu") == gpu
    assert _value(fe, "--ImageReader.single_camera_per_folder") == "1"
    assert not any("VocabTree" in t or "vocab_tree" in t for a in cmds for t in a)
    assert "--ImageReader.camera_params" not in fe
    extra = {t: mapper[i + 1] for i, t in enumerate(mapper) if t.startswith("--GlobalMapper.")}
    if kind == "video360":
        assert _value(fe, "--ImageReader.camera_model") == "PINHOLE"
        assert extra == {
            "--GlobalMapper.ba_refine_focal_length": "0",
            "--GlobalMapper.ba_refine_principal_point": "0",
            "--GlobalMapper.ba_refine_extra_params": "0",
            "--GlobalMapper.skip_retriangulation": "1",
        }
    else:
        assert _value(fe, "--ImageReader.camera_model") == "SIMPLE_PINHOLE"
        assert extra == {}
    assert _names(case.wd) == [LOCK_FILE, "frameset"]


# ---------------------------------------------------------------- V-T31: ffmpeg exits non-zero


@pytest.mark.parametrize("code", [1, 8])
def test_vt31_ffmpeg_that_exits_non_zero_is_refused_with_2_not_1(tmp_path, tools, code):
    """§6: Phase 3 lets ffmpeg's ``CalledProcessError`` out (exit 1 there); the visual run turns
    it into ``ContractError`` (2) at its boundary. The frames ffmpeg wrote before it failed go
    with the stage's ``.partial``."""
    case = Case(tmp_path, "video")
    tools.ffmpeg(case.frames, exit_code=code)
    res = case.cli("--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    want = f"ffmpeg exited with code {code} while extracting frames from {case.source}"
    assert _squash(want) in _squash(res.output)
    assert "no frame set was written" in text
    assert NOT_METRIC_BANNER not in text and "Traceback" not in res.output
    assert _names(case.wd) == [LOCK_FILE]
    with pytest.raises(ContractError) as e:
        case.run(stop_after="frameset")
    assert want in _folded(e.value)
    assert isinstance(e.value.__cause__, subprocess.CalledProcessError)
    assert e.value.__cause__.returncode == code
    assert _names(case.wd) == [LOCK_FILE]
    assert len([a for a in read_calls(tools.ffmpeg_calls) if "-i" in a]) == 2


# ---------------------------------------------------------------- the order of refusals


@pytest.mark.parametrize(
    ("kind", "args", "fragment"),
    [
        ("video", ["--data-factor", "1"], "--data-factor 1 is not allowed for kind video"),
        ("video", ["--nadir-el-deg", "-30"], "--nadir-el-deg is only for --kind video360"),
        ("image_set", ["--fps", "2"], "--fps is only for a video file"),
        ("video360", ["--data-factor", "4"], "--data-factor 4 is not allowed for kind video360"),
    ],
    ids=["data_factor", "nadir", "fps", "data_factor_360"],
)
@pytest.mark.parametrize("last", ["frameset", "sfm"])
def test_a_refused_request_is_refused_before_a_missing_tool(
    tmp_path, tools, kind, args, fragment, last
):
    """§6: data refusals come before a missing dependency. Neither ffmpeg nor COLMAP is on PATH,
    and the request is refused with 2, not 4, before WORKDIR exists."""
    case = Case(tmp_path, kind, n=1)
    res = case.cli(*args, "--stop-after", last)
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert fragment in text and "nothing was written" in text
    assert "required" not in text
    assert not case.wd.exists()


# ---------------------------------------------------------------- what Phase 3 starts, and the lock


def test_the_lock_probe_sees_a_descriptor_handed_over_and_one_taken_elsewhere(tmp_path, tools):
    """The probe of the next test, checked both ways: a child handed this process's lock
    descriptor (as ``NativeTrainer`` hands it, ``held_lock_fds``) reports that it holds it; a
    child started with ``subprocess`` defaults does not. Both see the lock taken."""
    d = tmp_path / "locked"
    d.mkdir()
    report = tmp_path / "probe.jsonl"
    textured_frames(tmp_path / "frames", 1, (64, 48))
    tools.ffmpeg(tmp_path / "frames", probe_lock=(d / LOCK_FILE, report))
    with write_lock(d):
        subprocess.run([str(tools.bin / "ffmpeg"), "-version"], check=True, capture_output=True)
        subprocess.run(
            [str(tools.bin / "ffmpeg"), "-version"],
            check=True,
            capture_output=True,
            pass_fds=held_lock_fds(),
        )
    seen = [json.loads(line) for line in report.read_text(encoding="utf-8").splitlines()]
    assert [(e["locked_by_another"], e["holds_lock_fd"]) for e in seen] == [
        (True, False),
        (True, True),
    ]


def test_phase3_tools_run_under_the_workdir_lock_and_hold_no_descriptor_of_it(tmp_path, tools):
    """§4.1 for the frame and SfM stages: every ffmpeg and COLMAP call Phase 3 makes during a
    ``visual run`` happens while the run holds WORKDIR's lock. Phase 3 starts them with
    ``subprocess`` defaults (``close_fds``) and is not changed (#18), so the tools themselves
    hold no descriptor of the lock. The stage process that starts them is handed the lock
    (``minegs.visual.stage_process``, ``pass_fds``) and waits for them, so a tool that outlives
    a SIGKILL of the ``visual run`` keeps WORKDIR locked through it
    (``test_a_tool_that_outlives_its_killed_visual_run_keeps_workdir_locked``). The limit left
    (§12.6): a SIGKILL of the stage process itself leaves its tool running without the lock
    (``test_a_stage_process_killed_on_its_own_is_reported_and_its_partial_removed``). If Phase 3
    ever hands the lock to its tools, the last assertion fails and that record is to be
    updated."""
    case = Case(tmp_path, "video")
    report = tmp_path / "probe.jsonl"
    probe = (case.wd / LOCK_FILE, report)
    tools.ffmpeg(case.frames, probe_lock=probe)
    tools.colmap(COLMAP_404_BANNER, probe_lock=probe)
    with pytest.raises(ContractError, match="SfM produced no reconstruction"):
        case.run(stop_after="sfm", sfm_executor=None)
    seen = [json.loads(line) for line in report.read_text(encoding="utf-8").splitlines()]
    assert any(e["tool"] == "ffmpeg" and "-i" in e["args"] for e in seen)
    assert {e["args"][0] for e in seen if e["tool"] == "colmap"} >= {
        "feature_extractor",
        "sequential_matcher",
        "global_mapper",
        "model_converter",
    }
    assert all(e["locked_by_another"] for e in seen)
    assert not any(e["holds_lock_fd"] for e in seen)


# ---------------------------------------------------------------- V-T51: two writers, real processes

_FRAME_STAGE_CHILD = """
import sys
import time
from pathlib import Path

from minegs.ingest.video.build import copy_extractor
from minegs.visual.run import visual_run

frames, video, workdir, started = sys.argv[1:5]
copy = copy_extractor(frames)


def extractor(video, out_dir, settings):
    copy(video, out_dir, settings)
    tmp = Path(started + ".tmp")
    tmp.write_text("frames written", encoding="utf-8")
    tmp.replace(started)
    while True:  # the frame stage never ends: the test kills this process here
        time.sleep(0.5)


visual_run(
    video, workdir, kind="video", stop_after="frameset", extractor=extractor, echo=lambda _l: None
)
"""

_TRAIN_CHILD = """
import sys

from minegs.visual.train import train_visual
from visual_fakes import StandInTrainer

frameset, sfm, out_root, started, release = sys.argv[1:6]
train_visual(
    frameset,
    sfm,
    out_root,
    profile="preview",
    trainer_executor=StandInTrainer(block=(started, release)),
    echo=lambda _l: None,
)
"""


def _child_env() -> dict[str, str]:
    """The child imports the same minegs tree as this test run, and ``visual_fakes``."""
    root = str(Path(run_mod.__file__).resolve().parents[2])
    tests = str(Path(__file__).resolve().parent)
    path = [root, tests, *filter(None, [os.environ.get("PYTHONPATH")])]
    return {**os.environ, "PYTHONPATH": os.pathsep.join(path), "PYTHONDONTWRITEBYTECODE": "1"}


def _child(script: str, *args: object) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-c", script, *map(str, args)],
        env=_child_env(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )


def _wait_for(path: Path, proc: subprocess.Popen, what: str) -> None:
    deadline = time.monotonic() + 60
    while not path.exists():
        if proc.poll() is not None:
            _, err = proc.communicate()
            raise AssertionError(f"{what} exited early: {err.decode(errors='replace')}")
        if time.monotonic() > deadline:
            raise AssertionError(f"{what} did not start within 60 s")
        time.sleep(0.05)


def _end(proc: subprocess.Popen) -> None:
    if proc.poll() is None:
        proc.kill()
        proc.communicate(timeout=60)


def test_vt51_a_run_is_refused_while_another_holds_workdir_and_cleans_up_after_it_dies(
    tmp_path, tools
):
    """V-T51: a ``visual run`` (a child process) holds WORKDIR's lock in the middle of its frame
    stage. A second run, library or command, is refused with "another minegs process is writing
    in WORKDIR" (2) and leaves the first one's ``frameset.partial`` as it is. The first is then
    killed with SIGKILL, so none of its cleanup runs; the OS releases its lock, and the next run
    takes it, removes the dead run's ``frameset.partial``, says so and runs the frame stage."""
    case = Case(tmp_path, "video")
    started = tmp_path / "started"
    partial = case.wd / "frameset.partial"
    spy = ExtractorSpy(case.frames)
    child = _child(_FRAME_STAGE_CHILD, case.frames, case.source, case.wd, started)
    try:
        _wait_for(started, child, "the first visual run")
        frames = sorted(p.name for p in (partial / "frames").iterdir())
        assert frames == ["v_000001.png", "v_000002.png", "v_000003.png"]
        before = _listing(case.wd)

        with pytest.raises(ContractError) as e:
            case.run(stop_after="frameset", extractor=spy)
        assert f"{CONTENTION} {case.wd}; nothing was written or deleted" in _folded(e.value)
        assert spy.calls == [] and case.lines == []
        assert _listing(case.wd) == before

        res = case.cli("--stop-after", "frameset")  # no ffmpeg on PATH: the lock comes first
        assert res.exit_code == 2 and res.exit_code != 1, res.output
        assert _squash(f"{CONTENTION} {case.wd}") in _squash(res.output)
        assert NOT_METRIC_BANNER not in _plain(res.output)
        assert _listing(case.wd) == before

        child.kill()  # SIGKILL
        child.communicate(timeout=60)
        assert child.returncode == -signal.SIGKILL
    finally:
        _end(child)

    assert _listing(case.wd) == before  # killed: its .partial is still there
    res = case.run(stop_after="frameset", extractor=spy)
    assert res.stages == {"frameset": "written"} and len(spy.calls) == 1
    assert case.lines[0] == (
        f"removed {partial}: an unfinished frameset stage left by a process that no longer runs"
    )
    assert not partial.exists()
    rec, root = load_frameset(case.wd / "frameset")
    check_frameset(rec, root)


def test_vt51_a_run_is_refused_while_visual_train_holds_the_visual_folder(tmp_path):
    """§4.1, V-T51 (``visual/`` case): ``visual train`` into ``WORKDIR/visual`` (a child
    process) holds that folder's lock while it trains. A ``visual run`` of the same WORKDIR
    holds WORKDIR's lock, skips the complete frame and SfM stages, and is refused at its train
    stage naming ``…/visual``; the child's ``visual/<id>.partial`` is left as it is (only the
    holder of ``visual/``'s lock may judge it). The child then completes, and the next run's
    train stage finds that visual run complete for this request and skips to it (§6)."""
    case = Case(tmp_path, "image_set")
    case.run(stop_after="sfm")
    vis = case.wd / "visual"
    started, release = tmp_path / "started", tmp_path / "release"
    child = _child(_TRAIN_CHILD, case.wd / "frameset", case.wd / "sfm", vis, started, release)
    try:
        _wait_for(started, child, "visual train")
        (partial,) = vis.glob("visual_*.partial")
        before = _listing(case.wd)
        case.lines.clear()

        with pytest.raises(ContractError) as e:
            case.run(stop_after="train")
        assert f"{CONTENTION} {vis}; nothing was written or deleted" in _folded(e.value)
        assert [s.split(",")[0] for s in case.lines] == ["frameset: skipped", "sfm: skipped"]
        assert case.trainer.calls == []
        assert _listing(case.wd) == before

        release.write_text("go\n", encoding="utf-8")
        _, err = child.communicate(timeout=120)
        assert child.returncode == 0, err.decode(errors="replace")
    finally:
        release.write_text("go\n", encoding="utf-8")
        _end(child)

    final = vis / partial.name.removesuffix(".partial")
    assert not partial.exists()
    rec = check_visual(final)
    res = case.run(stop_after="train")
    assert res.stages == {"frameset": "skipped", "sfm": "skipped", "train": "skipped"}
    assert res.visual_dir == final and res.record == rec and case.trainer.calls == []


# ---------------------------------------------------------------- V-T23 (run part): no CUDA

_FIXTURE_TRAINER = "# fixture trainer file: its digest stands for the pinned upstream one\n"


def _pin_fixture_trainer(tmp_path: Path, monkeypatch) -> None:
    """A fixture trainer file is the pinned one, and the native trainer must never start."""
    script = tmp_path / "trainer_file" / "simple_trainer.py"
    script.parent.mkdir()
    script.write_text(_FIXTURE_TRAINER, encoding="utf-8")
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(script))
    monkeypatch.setattr(train_mod, "UPSTREAM_TRAINER_SHA256", sha256_file(script))

    def never():
        raise AssertionError("the native trainer was started without CUDA")

    monkeypatch.setattr(train_mod, "NativeTrainer", never)


def _prepare(case: Case, state: str) -> dict[str, str | None] | None:
    """WORKDIR fresh, with complete frame and SfM stages, or with a complete visual run too
    (made by the library with the stand-ins); its listing, or None when it does not exist."""
    if state == "stages_done":
        case.run(stop_after="sfm")
    elif state == "all_done":
        case.run(stop_after="train")
    return _listing(case.wd) if case.wd.exists() else None


@pytest.mark.parametrize("state", ["fresh", "stages_done", "all_done"])
@pytest.mark.parametrize("trainer_file", ["missing", "pinned"])
def test_vt23_the_command_without_cuda_is_refused_and_writes_nothing(
    tmp_path, monkeypatch, tools, state, trainer_file
):
    """V-T23 (``visual run``): the command has no trainer substitute, so a run that reaches
    the train stage checks CUDA first (§5.3 9, D24) and, without it, is refused with
    ``NoGpuError`` (2) before WORKDIR is created, locked or judged, even when every stage there
    is complete. CUDA is checked before the trainer file. No tool is on PATH, so a run that got
    past the check would end differently."""
    case = Case(tmp_path, "image_set")
    before = _prepare(case, state)
    if trainer_file == "pinned":
        _pin_fixture_trainer(tmp_path, monkeypatch)
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: False)
    res = case.cli("--profile", "preview")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    text = _plain(res.output)
    assert "CUDA is not available (torch.cuda.is_available() is False)" in text
    assert "nothing was written" in text
    assert "trainer not found" not in text and NOT_METRIC_BANNER not in text
    if before is None:
        assert not case.wd.exists()
    else:
        assert _listing(case.wd) == before
    assert (case.wd / "visual").exists() is (state == "all_done")


def test_vt23_the_command_says_when_torch_does_not_import(tmp_path, monkeypatch, tools):
    case = Case(tmp_path, "image_set")
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: None)
    res = case.cli("--profile", "preview", "--data-factor", "2")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert "CUDA is not available (torch does not import here)" in _plain(res.output)
    assert not case.wd.exists()


@pytest.mark.parametrize("probe", [False, None], ids=["cuda_false", "no_torch"])
@pytest.mark.parametrize("state", ["fresh", "stages_done"])
def test_vt23_the_library_without_an_injected_trainer_is_refused_without_cuda(
    tmp_path, monkeypatch, state, probe
):
    """V-T23 (``visual_run(…, stop_after="train", trainer_executor=None)``): ``NoGpuError``
    before WORKDIR exists or is touched. With an injected trainer the same run needs no CUDA
    and records the probe as it is (§5.3 9, AD-9)."""
    case = Case(tmp_path, "image_set")
    before = _prepare(case, state)
    monkeypatch.setattr(train_mod, "torch_cuda_available", lambda: probe)
    why = "torch.cuda.is_available() is False" if probe is False else "torch does not import here"
    with pytest.raises(NoGpuError, match=re.escape(f"CUDA is not available ({why})")):
        case.run(stop_after="train", trainer_executor=None)
    if before is None:
        assert not case.wd.exists() and case.sfm.calls == []
    else:
        assert _listing(case.wd) == before and len(case.sfm.calls) == 1
    res = case.run(stop_after="train")
    assert res.stages["train"] == "written" and len(case.trainer.calls) == 1
    assert res.record.execution.torch_cuda_available is probe
    assert res.record.execution.real_training_execution is False


# ---------------------------------------------------------------- WP3-4 review: the stage process
#
# Phase 3 starts ffmpeg and COLMAP with ``close_fds`` (it is not changed, #18), so a frame or SfM
# stage that starts one of them runs in a stage process that is handed WORKDIR's lock and waits
# for its tool (``minegs.visual.stage_process``). The stand-in tool below blocks in its working
# call until the test releases it, and holds a lock of its own on ``alive`` while it lives, so the
# test can tell, without timing, whether the tool still runs. (The tools themselves still hold no
# descriptor of the lock, as ``test_phase3_tools_run_under_the_workdir_lock_and_hold_no_descriptor_
# of_it`` asserts; the stage process keeps WORKDIR locked for them: the first test below.)

import errno  # noqa: E402
import threading  # noqa: E402

from minegs.core.errors import FrameError, MinegsError  # noqa: E402
from minegs.visual import stage_process as stage_mod  # noqa: E402

_BLOCKING_PRELUDE = """\
import fcntl
import os
import sys
import time
from pathlib import Path

if {work!r} in sys.argv[1:]:
    _here = Path({here!r})
    _alive = open(_here / "alive", "ab")
    fcntl.flock(_alive.fileno(), fcntl.LOCK_EX)
    _tmp = _here / "started.tmp"
    _tmp.write_text("%d %d" % (os.getpid(), os.getppid()), encoding="utf-8")
    _tmp.replace(_here / "started")
    _deadline = time.monotonic() + 120
    while not (_here / "release").exists() and time.monotonic() < _deadline:
        time.sleep(0.02)
"""

_NATIVE_STAGE_CHILD = """
import sys

from minegs.visual.run import visual_run

source, workdir, kind, last = sys.argv[1:5]
visual_run(source, workdir, kind=kind, stop_after=last, echo=lambda _l: None)
"""


def _blocking_tool(tools: Tools, name: str, here: Path, script: str) -> None:
    """``name`` on the isolated PATH: the stand-in ``script``, which first blocks in its working
    call (ffmpeg's extraction, COLMAP's ``feature_extractor``) until ``here/release`` exists."""
    here.mkdir(parents=True, exist_ok=True)
    work = "-i" if name == "ffmpeg" else "feature_extractor"
    install_fake_tool(tools.bin, name, _BLOCKING_PRELUDE.format(work=work, here=str(here)) + script)


def _tool_alive(here: Path) -> bool:
    """Whether the blocking tool still runs: it holds ``here/alive`` locked until it exits."""
    import fcntl

    with open(here / "alive", "ab") as fh:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        return False


def _free(directory: Path) -> bool:
    try:
        with write_lock(directory):
            return True
    except ContractError:
        return False


def _until(check, what: str, seconds: float = 60.0) -> None:
    deadline = time.monotonic() + seconds
    while not check():
        assert time.monotonic() < deadline, what
        time.sleep(0.05)


@pytest.mark.parametrize("stage", ["frameset", "sfm"])
def test_a_tool_that_outlives_its_killed_visual_run_keeps_workdir_locked(tmp_path, tools, stage):
    """§4.1 premise for the frame and SfM stages: a ``visual run`` (a child process, the native
    route) is killed by SIGKILL while Phase 3's ffmpeg or COLMAP works for it. The tool runs on
    under the stage process, which holds WORKDIR's lock, so the next run neither judges nor
    removes anything; once the tool and the stage process are done, the lock is free and the next
    run removes what the dead run left and runs the stage."""
    kind = "video" if stage == "frameset" else "image_set"
    case = Case(tmp_path, kind)
    here = tmp_path / "tool"
    if stage == "frameset":
        script = fake_ffmpeg_script(case.frames, calls=tools.ffmpeg_calls)
        _blocking_tool(tools, "ffmpeg", here, script)
    else:
        case.run(stop_after="frameset")  # a photo folder: no tool
        script = fake_colmap_script(COLMAP_404_BANNER, calls=tools.colmap_calls)
        _blocking_tool(tools, "colmap", here, script)
    partial = case.wd / f"{stage}.partial"
    child = _child(_NATIVE_STAGE_CHILD, case.source, case.wd, kind, stage)
    try:
        _wait_for(here / "started", child, f"the {stage} tool of the visual run")
        _tool_pid, tool_parent = map(int, (here / "started").read_text(encoding="utf-8").split())
        assert tool_parent != child.pid  # the tool's parent is the stage process
        assert partial.is_dir()
        before = _listing(case.wd)
        child.kill()  # SIGKILL: none of the visual run's cleanup runs
        # wait, not communicate: the stage process and the tool still hold the stderr pipe
        assert child.wait(timeout=60) == -signal.SIGKILL
        assert _tool_alive(here)

        spy = {"extractor": ExtractorSpy(case.frames)} if stage == "frameset" else {}
        with pytest.raises(ContractError) as e:
            case.run(stop_after=stage, **spy)
        assert f"{CONTENTION} {case.wd}; nothing was written or deleted" in _folded(e.value)
        assert _listing(case.wd) == before and case.sfm.calls == []
    finally:
        (here / "release").write_text("go\n", encoding="utf-8")
        _end(child)

    _until(lambda: _free(case.wd), "WORKDIR stayed locked once the tool was released")
    assert not _tool_alive(here)
    case.lines.clear()
    if stage == "frameset":
        assert (partial / "frameset.json").is_file()  # complete, never renamed: not a result
        res = case.run(stop_after="frameset", extractor=ExtractorSpy(case.frames))
        assert res.stages == {"frameset": "written"}
        assert case.lines[0] == (
            f"removed {partial}: an unfinished frameset stage left by a process that no longer runs"
        )
    else:
        assert not partial.exists()  # run_sfm removed its own (the stand-in reconstructs nothing)
        res = case.run(stop_after="sfm")
        assert res.stages == {"frameset": "skipped", "sfm": "written"}
    assert not partial.exists()


def test_an_interrupted_visual_run_stops_its_stage_process_and_the_tool(tmp_path, tools):
    """D31, AD-10 for a stage in a stage process: an interrupt of the ``visual run`` process
    alone (SIGINT to it, not to its process group) is passed on to the stage process, where
    Phase 3 kills the tool it started. The tool is gone, the ``.partial`` is removed and the
    interrupt goes on; WORKDIR is left as it was."""
    assert signal.getsignal(signal.SIGINT) is signal.default_int_handler
    case = Case(tmp_path, "video")
    here = tmp_path / "tool"
    _blocking_tool(tools, "ffmpeg", here, fake_ffmpeg_script(case.frames))
    main = threading.main_thread().ident
    stop = threading.Event()

    def interrupt_when_the_tool_runs() -> None:
        deadline = time.monotonic() + 60
        while not (here / "started").exists():
            if stop.is_set() or time.monotonic() > deadline:
                return
            time.sleep(0.02)
        signal.pthread_kill(main, signal.SIGINT)

    thread = threading.Thread(target=interrupt_when_the_tool_runs, daemon=True)
    thread.start()
    try:
        with pytest.raises(KeyboardInterrupt):
            case.run(stop_after="frameset")
        stop.set()
        thread.join(timeout=60)
        assert (here / "started").exists()
        _until(lambda: not _tool_alive(here), "the tool still runs", seconds=30.0)
        assert _names(case.wd) == [LOCK_FILE] and _free(case.wd)
        assert case.lines == []
    finally:
        stop.set()
        (here / "release").write_text("go\n", encoding="utf-8")


def test_a_stage_process_killed_on_its_own_is_reported_and_its_partial_removed(tmp_path, tools):
    """A stage process that ends without a result (here: SIGKILL of that process alone) is a
    refusal of the stage (2) that names how it ended; the visual run removes the ``.partial``
    (AD-10). Its tool, orphaned, holds no lock: the recorded limit of the stage process."""
    case = Case(tmp_path, "video")
    here = tmp_path / "tool"
    _blocking_tool(tools, "ffmpeg", here, fake_ffmpeg_script(case.frames))
    stop = threading.Event()

    def kill_the_stage_process() -> None:
        deadline = time.monotonic() + 60
        while not (here / "started").exists():
            if stop.is_set() or time.monotonic() > deadline:
                return
            time.sleep(0.02)
        _tool, stage_pid = map(int, (here / "started").read_text(encoding="utf-8").split())
        if stage_pid == os.getpid():  # the stage ran in this process: never kill the test
            (here / "release").write_text("go\n", encoding="utf-8")
            return
        os.kill(stage_pid, signal.SIGKILL)

    thread = threading.Thread(target=kill_the_stage_process, daemon=True)
    thread.start()
    try:
        with pytest.raises(ContractError) as e:
            case.run(stop_after="frameset")
        msg = _folded(e.value)
        assert (
            f"the frameset stage's process was ended by signal {int(signal.SIGKILL)} and gave no "
            "result"
        ) in msg
        assert _names(case.wd) == [LOCK_FILE]
    finally:
        stop.set()
        thread.join(timeout=60)
        (here / "release").write_text("go\n", encoding="utf-8")
    _until(lambda: not _tool_alive(here), "the released tool did not end")


def test_a_stage_process_runs_this_minegs_or_refuses(tmp_path, tools, monkeypatch):
    """The stage process runs the stage with the minegs package of the visual run that starts
    it, or not at all: told to expect another package, it refuses (2) before Phase 3 runs."""
    case = Case(tmp_path, "video")
    tools.ffmpeg(case.frames)
    elsewhere = tmp_path / "elsewhere" / "minegs"
    monkeypatch.setattr(stage_mod, "_package_dir", lambda: str(elsewhere))
    with pytest.raises(ContractError) as e:
        case.run(stop_after="frameset")
    msg = _folded(e.value)
    here = Path(run_mod.__file__).resolve().parents[1]
    assert f"imports minegs from {here}, not {elsewhere}" in msg
    assert "the stage did not run" in msg
    assert read_calls(tools.ffmpeg_calls) == [] and _names(case.wd) == [LOCK_FILE]


class _OwnContractError(ContractError):
    """A ContractError subclass from outside ``minegs.core.errors``."""


@pytest.mark.parametrize(
    "error",
    [
        KeyboardInterrupt(),
        subprocess.CalledProcessError(8, [Path("ffmpeg"), "-i", "clip.mp4"]),
        MissingDependencyError("colmap", "video", "SfM (system binary >= 4.0)"),
        _OwnContractError("a refusal of the stage"),
        NoGpuError("no device"),
        FrameError("wrong frame"),
        OSError(errno.ENOSPC, "No space left on device", "/data/frames"),
        ValueError("a bug in the stage"),
    ],
    ids=["interrupt", "ffmpeg_exit", "no_colmap", "contract", "no_gpu", "frame", "os", "bug"],
)
def test_what_a_stage_process_raised_is_raised_again_as_the_same_kind(error):
    """The exit code the command gives (``run_guarded``, §6) depends on the kind of error: the
    stage process sends it as JSON and this process raises the same kind with the same text. A
    minegs error keeps its class in ``minegs.core.errors``; anything else is a bug (exit 1)."""
    try:
        raise error
    except BaseException as caught:  # the traceback the stage process would send
        sent = json.loads(json.dumps(stage_mod.encode_error(caught)))
    got = stage_mod.decode_error("frameset", sent)
    if isinstance(error, subprocess.CalledProcessError):
        assert type(got) is subprocess.CalledProcessError
        assert (got.returncode, got.cmd) == (8, ["ffmpeg", "-i", "clip.mp4"])
    elif isinstance(error, MinegsError):
        want = ContractError if isinstance(error, _OwnContractError) else type(error)
        assert type(got) is want and str(got) == str(error)
        if isinstance(error, MissingDependencyError):
            assert (got.package, got.extra) == ("colmap", "video")
    elif isinstance(error, OSError):
        assert type(got) is OSError
        assert (got.errno, got.strerror, got.filename) == (
            errno.ENOSPC,
            "No space left on device",
            "/data/frames",
        )
    elif isinstance(error, KeyboardInterrupt):
        assert type(got) is KeyboardInterrupt
    else:
        assert type(got) is RuntimeError
        text = str(got)
        assert (
            "the frameset stage's process failed: builtins.ValueError: a bug in the stage" in text
        )
        assert "Traceback" in text


@pytest.mark.parametrize(
    ("data", "code", "how"),
    [
        (b"", -9, "was ended by signal 9"),
        (b"", 1, "ended with exit code 1"),
        (b'{"ok": tr', 0, "ended with exit code 0"),
        (b"[]", 0, "ended with exit code 0"),
    ],
)
def test_a_stage_process_without_a_result_is_a_refusal_of_the_stage(data, code, how):
    with pytest.raises(ContractError) as e:
        stage_mod._result("sfm", data, code)
    assert f"the sfm stage's process {how} and gave no result" in _folded(e.value)
    assert stage_mod._result("sfm", b'{"ok": true}', 0) is None


def test_a_stage_process_is_started_only_under_a_write_lock(tmp_path):
    """The stage process shares the lock its caller holds; without one there is nothing to share
    and nothing may be written (§4.1)."""
    assert held_lock_fds() == ()
    with pytest.raises(ContractError, match="runs only under its WORKDIR's write lock"):
        stage_mod.run_stage_process("frameset", {})
    with write_lock(tmp_path), pytest.raises(ContractError, match="unknown stage 'train'"):
        stage_mod.run_stage_process("train", {})


# ---------------------------------------------------------------- Phase 10 P10-33: V-T65, V-T68
#
# A ``--kind video`` file through Phase 3's window method with the stand-in ffmpeg on PATH: its
# ``-vf fps=F … pipe:1`` answer is a 2 per second clip of the frames, so a 10 per second sample
# holds five copies of each frame, one frame per 0.5 s window (docs/PHASE10_CONTRACT.md §13.6
# P10-33, PO Q48 (b)).

import shutil  # noqa: E402

import numpy as np  # noqa: E402
from minegs.ingest.video.frames import sample_command  # noqa: E402
from minegs.ingest.video.models import INTERVAL_METHOD  # noqa: E402
from PIL import Image  # noqa: E402


def _decodes(tools: Tools) -> list[list[str]]:
    """ffmpeg's calls that read SOURCE (not the version probes)."""
    return [a for a in read_calls(tools.ffmpeg_calls) if "-i" in a]


def _pixels(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"))


def test_vt65_a_kind_video_file_takes_one_frame_per_window_from_a_ten_per_second_sample(
    tmp_path, tools
):
    """⑧, ③, §5.9: a ``--kind video`` file with no substitute runs Phase 3's sample decoder in
    the stage process: one ffmpeg call ``-vf fps=10.0 … -pix_fmt rgb24 -f image2pipe -c:v ppm
    pipe:1`` and no file extraction. Its 15 candidates fall in three 0.5 s windows; each window
    keeps one frame (the first of its five equal copies), written as ``v_%06d`` (window + 1) and
    equal to frame window + 1 of the clip. ``ExtractionRecord.fps`` is the sample rate 10.0 with
    Phase 3's tool version; ``source.extraction`` says ``ffmpeg``, real, 10.0, and the ffmpeg
    version is ``ffmpeg -version``'s first line in both places. A second run skips every stage
    and does not run ffmpeg again. Rules that must make this fail: recording or comparing
    another rate (``req.fps``, ``DEFAULT_FPS``) for an ffmpeg-made frame set; sampling at 2.0;
    a stand-in pipe that writes one copy per frame."""
    case = Case(tmp_path, "video")
    tools.ffmpeg(case.frames)
    res = case.run()  # no extractor: Phase 3 runs "ffmpeg" from PATH
    assert res.stages == {"frameset": "written", "sfm": "written", "train": "written"}

    (decode,) = _decodes(tools)
    assert ["ffmpeg", *decode] == sample_command(case.source)
    assert _value(decode, "-vf") == "fps=10.0" and _value(decode, "-pix_fmt") == "rgb24"
    assert decode[-1] == "pipe:1" and _value(decode, "-c:v") == "ppm"

    rec_fs, root = load_frameset(case.wd / "frameset")
    ex, sel = rec_fs.extraction, rec_fs.selection
    assert (ex.method, ex.real_execution, ex.fps) == ("ffmpeg", True, 10.0)
    assert ex.argv == sample_command(case.source) and ex.tool_version == FFMPEG_HELP_BANNER
    assert (sel.method, sel.interval_s, sel.blur_threshold, sel.hamming_threshold) == (
        INTERVAL_METHOD,
        0.5,
        0.0,
        -1,
    )
    assert (sel.considered, sel.windows, sel.kept, sel.empty_windows, sel.max_gap_s) == (
        15,
        3,
        3,
        [],
        0.5,
    )
    assert [d.window for d in sel.decisions] == [w for w in range(3) for _ in range(5)]
    assert [d.sample for d in sel.decisions if d.keep] == [0, 5, 10]
    written = ["v_000001.png", "v_000002.png", "v_000003.png"]
    assert _names(root / "frames") == written == [d.name for d in sel.decisions if d.keep]
    for name, frame in zip(written, sorted(case.frames.iterdir()), strict=True):
        assert np.array_equal(_pixels(root / "frames" / name), _pixels(frame))

    data = json.loads((res.visual_dir / VISUAL_FILE).read_text(encoding="utf-8"))
    source = data["source"]
    assert source["extraction"] == {"method": "ffmpeg", "real_execution": True, "fps": 10.0}
    assert source["ffmpeg_version_probe"] == FAKE_FFMPEG_VERSION
    assert data["provenance"]["tool_versions"]["ffmpeg"] == FAKE_FFMPEG_VERSION
    assert read_calls(tools.ffmpeg_calls).count(["-version"]) == 1

    again = case.run()
    assert again.stages == {"frameset": "skipped", "sfm": "skipped", "train": "skipped"}
    assert len(_decodes(tools)) == 1


def _phase3_frameset(case: Case, *extra: str) -> None:
    """Phase 3's own command writes ``WORKDIR/frameset`` from the clip (the stand-in ffmpeg)."""
    case.wd.mkdir(exist_ok=True)
    argv = ["ingest", "video", "frameset", str(case.source), str(case.wd / "frameset")]
    res = runner.invoke(app, [*argv, "--kind", "video", *extra])
    assert res.exit_code == 0, res.output


def test_vt68_a_window_frame_set_with_another_interval_differs(tmp_path, tools):
    """D16 for the window method: a frame set that Phase 3's command wrote from the same file
    with its defaults is the frame stage of a ``visual run`` request (skipped; ffmpeg does not
    run again); one written with ``--interval-s 1`` differs by ``selection.interval_s`` alone
    (both record the switched-off rules as 0.0 and -1, and the sample rate 10.0), in the
    library and the command (exit 2), and its files are kept. Rules that must make this fail:
    comparing the thresholds only; expecting ``DEFAULT_FPS`` as the rate of an ffmpeg-made
    ``--kind video`` frame set."""
    case = Case(tmp_path, "video")
    tools.ffmpeg(case.frames)
    _phase3_frameset(case)
    res = case.run(stop_after="frameset")
    assert res.stages == {"frameset": "skipped"} and len(_decodes(tools)) == 1

    shutil.rmtree(case.wd / "frameset")
    _phase3_frameset(case, "--interval-s", "1")
    rec_fs, _ = load_frameset(case.wd / "frameset")
    assert (rec_fs.selection.interval_s, rec_fs.selection.windows, rec_fs.selection.kept) == (
        1.0,
        2,
        2,
    )
    want = "differs from this request (selection.interval_s: recorded 1.0, requested 0.5)"
    before = _listing(case.wd / "frameset")
    with pytest.raises(ContractError) as e:
        case.run(stop_after="frameset")
    assert f"frame set {rec_fs.frameset_id} {want}" in _folded(e.value)
    res = case.cli("--stop-after", "frameset")
    assert res.exit_code == 2 and res.exit_code != 1, res.output
    assert _squash(want) in _squash(res.output) and "Traceback" not in res.output
    assert _listing(case.wd / "frameset") == before and len(_decodes(tools)) == 2
