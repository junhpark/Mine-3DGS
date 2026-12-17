"""``minegs visual``: the visual path's commands (docs/PHASE9_CONTRACT.md §6).

``visual train`` is the training gate ``minegs.visual.train.train_visual`` as a command: every
call writes a new ``OUT_ROOT/<visual_id>/`` (write-once, AD-10) under ``OUT_ROOT``'s write lock
(§4.1), with the native trainer only. A substitute trainer is injected from Python, never by an
option or an environment variable (§5.3 8, AD-3), so this command always checks CUDA and the
trainer file (§5.3 9). Exit codes are ``run_guarded``'s (§6): 0 done, 2 every refusal and
handled failure (``NoGpuError`` included), 4 a missing dependency.

``visual run`` is ``minegs.visual.run.visual_run`` as a command: frame set, SfM and training in
one WORKDIR under its write lock, each stage skipped when its record is complete for the request,
refused when it differs or is damaged (§6, AD-14). It substitutes nothing either: ffmpeg, COLMAP
and the native trainer are the ones that run, so a run that reaches the train stage checks CUDA
and the trainer file first.

What it prints passes the §5.2 wording guard: lines are written as they are (no markup, never
wrapped), counts only, no length and no unit, and a successful run ends with the
``NOT_METRIC_BANNER`` line (§1, D43). A ``--camera theta`` run also says that the preset is
unverified and what projection evidence SOURCE carries, ``absent`` included (§5.5, #23).
``--help`` never says "metric" at all.
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING

import typer

from minegs.cli._common import console, run_guarded
from minegs.viz.wording import NOT_METRIC_BANNER

if TYPE_CHECKING:
    from minegs.visual.records import VisualRunRecord

app = typer.Typer(no_args_is_help=True)


class VisualProfile(str, Enum):
    """``--profile`` (§5.7): the two visual profiles."""

    preview = "preview"
    full = "full"


class DataFactor(str, Enum):
    """``--data-factor`` (§6): 1, 2 or 4 at the parser; the frame set's kind narrows it (§5.7)."""

    one = "1"
    two = "2"
    four = "4"


class VisualKind(str, Enum):
    """``visual run --kind`` (§6)."""

    video = "video"
    video360 = "video360"
    image_set = "image_set"


class Camera(str, Enum):
    """``visual run --camera`` (§5.5): the one 360 camera preset."""

    theta = "theta"


class LastStage(str, Enum):
    """``visual run``'s last stage (§6): frameset, sfm or train."""

    frameset = "frameset"
    sfm = "sfm"
    train = "train"


_DATA_FACTOR_HELP = (
    "image downscale factor for the trainer. Allowed: video360 1; video and image_set 4 or 2. "
    "Default: video360 1, otherwise 4"
)


def _say(line: str) -> None:
    """One console line as written: no markup, highlighting or emoji codes, and never wrapped,
    so a path or a trainer log line stays one line."""
    console.print(line, markup=False, highlight=False, emoji=False, soft_wrap=True)


@app.command()
def train(
    frameset_dir: Path = typer.Argument(..., help="frame set directory (frameset.json)"),
    sfm_dir: Path = typer.Argument(
        ..., help="SfM directory reconstructed from that frame set (sfm.json)"
    ),
    out_root: Path = typer.Argument(..., help="directory that receives the new visual run"),
    profile: VisualProfile = typer.Option(
        ..., "--profile", help="preview (7000 steps) or full (30000 steps)"
    ),
    data_factor: DataFactor | None = typer.Option(None, "--data-factor", help=_DATA_FACTOR_HELP),
) -> None:
    """Train the pinned upstream gsplat trainer on a frame set and its SfM, for display only.

    Writes a new OUT_ROOT/visual_YYYYMMDD_hex/ every time. The model keeps the SfM's own
    coordinates (SFM_INTERNAL, arbitrary scale), and no evaluation, dataset or e2e command
    accepts it. Needs a CUDA device; without one it is refused and nothing is written.
    """

    def go() -> None:
        from minegs.visual.train import train_visual

        rec, run_dir = train_visual(
            frameset_dir,
            sfm_dir,
            out_root,
            profile=profile.value,
            data_factor=None if data_factor is None else int(data_factor.value),
            echo=_say,
        )
        _say(f"visual run {rec.visual_id} written to {run_dir}")
        _say_record(rec)
        _say(NOT_METRIC_BANNER)

    run_guarded(go)


def _say_record(rec: VisualRunRecord) -> None:
    """The two summary lines of a visual run: how it was trained, and counts (no length, no
    unit)."""
    real = "true" if rec.execution.real_training_execution else "false"
    _say(f"real_training_execution: {real} (runner {rec.execution.runner})")
    _say(
        f"profile {rec.trainer.profile.name}, data_factor {rec.trainer_input.data_factor}, "
        f"{rec.trainer_input.images} images, {rec.model.gaussian_count} Gaussians"
    )


@app.command()
def run(
    source: Path = typer.Argument(
        ..., help="a video file, or a folder of photos or of 360 panoramas"
    ),
    workdir: Path = typer.Argument(
        ..., help="work folder that receives frameset/, sfm/ and visual/ (one input per folder)"
    ),
    kind: VisualKind = typer.Option(..., "--kind", help="video, video360 or image_set"),
    camera: Camera | None = typer.Option(
        None, "--camera", help="360 camera preset, video360 only: theta (an unverified preset)"
    ),
    fps: float | None = typer.Option(
        None,
        "--fps",
        help="frames per second taken from a video file (default 2.0); not for a folder",
    ),
    max_frames: int | None = typer.Option(
        None, "--max-frames", help="keep at most this many frames"
    ),
    nadir_el_deg: float | None = typer.Option(
        None,
        "--nadir-el-deg",
        help="video360 only: hide what lies below this elevation in degrees from SfM",
    ),
    profile: VisualProfile | None = typer.Option(
        None,
        "--profile",
        help="preview (7000 steps) or full (30000 steps); needed when the train stage runs",
    ),
    data_factor: DataFactor | None = typer.Option(None, "--data-factor", help=_DATA_FACTOR_HELP),
    sfm_cpu: bool = typer.Option(
        False,
        "--sfm-cpu",
        help="COLMAP's feature extraction and matching on the CPU; training is not affected",
    ),
    stop_after: LastStage = typer.Option(
        LastStage.train, "--stop-after", help="last stage to run: frameset, sfm or train"
    ),
) -> None:
    """Frames, SfM (COLMAP) and 3DGS training for display only, in one work folder.

    A stage whose record is complete for this request is skipped. One that holds another input
    or setting is refused, and a damaged one is named and left for you to move or delete. The
    model keeps the SfM's own coordinates (SFM_INTERNAL, arbitrary scale), and no evaluation,
    dataset or e2e command accepts it. The train stage needs a CUDA device; without one it is
    refused and nothing is written.
    """

    def go() -> None:
        from minegs.visual.run import visual_run
        from minegs.visual.theta import describe_evidence

        result = visual_run(
            source,
            workdir,
            kind=kind.value,
            camera=None if camera is None else camera.value,
            fps=fps,
            max_frames=max_frames,
            nadir_el_deg=nadir_el_deg,
            profile=None if profile is None else profile.value,
            data_factor=None if data_factor is None else int(data_factor.value),
            sfm_cpu=sfm_cpu,
            stop_after=stop_after.value,
            echo=_say,
        )
        if result.projection_evidence is not None:
            _say(describe_evidence(result.projection_evidence, is_file=result.source_is_file))
        if result.record is not None:
            _say_record(result.record)
        _say(NOT_METRIC_BANNER)

    run_guarded(go)


__all__ = [
    "Camera",
    "DataFactor",
    "LastStage",
    "VisualKind",
    "VisualProfile",
    "app",
    "run",
    "train",
]
