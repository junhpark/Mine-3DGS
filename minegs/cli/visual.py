"""``minegs visual``: the visual path's commands (docs/PHASE9_CONTRACT.md §6).

``visual train`` is the training gate ``minegs.visual.train.train_visual`` as a command: every
call writes a new ``OUT_ROOT/<visual_id>/`` (write-once, AD-10) under ``OUT_ROOT``'s write lock
(§4.1), with the native trainer only. A substitute trainer is injected from Python, never by an
option or an environment variable (§5.3 8, AD-3), so this command always checks CUDA and the
trainer file (§5.3 9). Exit codes are ``run_guarded``'s (§6): 0 done, 2 every refusal and
handled failure (``NoGpuError`` included), 4 a missing dependency.

What it prints passes the §5.2 wording guard: lines are written as they are (no markup, never
wrapped), counts only, no length and no unit, and a successful run ends with the
``NOT_METRIC_BANNER`` line (§1, D43). ``--help`` never says "metric" at all.
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path

import typer

from minegs.cli._common import console, run_guarded
from minegs.viz.wording import NOT_METRIC_BANNER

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
    data_factor: DataFactor | None = typer.Option(
        None,
        "--data-factor",
        help=(
            "image downscale factor for the trainer. Allowed: video360 1; video and image_set "
            "4 or 2. Default: video360 1, otherwise 4"
        ),
    ),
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
        real = "true" if rec.execution.real_training_execution else "false"
        _say(f"visual run {rec.visual_id} written to {run_dir}")
        _say(f"real_training_execution: {real} (runner {rec.execution.runner})")
        _say(
            f"profile {rec.trainer.profile.name}, data_factor {rec.trainer_input.data_factor}, "
            f"{rec.trainer_input.images} images, {rec.model.gaussian_count} Gaussians"
        )
        _say(NOT_METRIC_BANNER)

    run_guarded(go)


__all__ = ["DataFactor", "VisualProfile", "app", "train"]
