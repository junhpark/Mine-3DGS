"""COLMAP >= 4.0 ``global_mapper`` (GLOMAP merged upstream; standalone repo archived 2026-03).
Repetitive / low-texture drifts may need the incremental fallback (§6.2).

With a rig (360 crops) the mapper's model is not the result (docs/PHASE10_CONTRACT.md P10-36).
Its bundle adjustment holds the rig relation, but the rotation averaging and the positioning in
front of it estimate that relation again, and no option of 4.0.4 stops them. So the mapper writes
to ``mapper/``, ``rig_configurator`` puts the configured relation back into that model as
``sparse/0``, and ``bundle_adjuster`` fits the poses and points to it with the relation held.
"""

from __future__ import annotations

from pathlib import Path

from minegs.ingest.video.sfm.base import (
    MAPPER_DIR,
    SfMBackend,
    SfMOptions,
    free_rig_commands,
    model_to_text,
    rig_bundle_adjuster,
)
from minegs.ingest.video.sfm.colmap_incremental import _common


class COLMAPGlobal(SfMBackend):
    name = "colmap_global"

    def commands(self, images_dir: Path, work_dir: Path, opts: SfMOptions) -> list[list[str]]:
        cmds = _common(images_dir, work_dir, opts)
        database = work_dir / "database.db"
        sparse = work_dir / "sparse"
        model = sparse / "0"
        mapper_dir = work_dir / MAPPER_DIR if opts.rig_config else sparse
        mapper = [
            "colmap",
            "global_mapper",
            "--database_path",
            str(database),
            "--image_path",
            str(images_dir),
            "--output_path",
            str(mapper_dir),
        ]
        if opts.fix_intrinsics:
            mapper += [
                "--GlobalMapper.ba_refine_focal_length",
                "0",
                "--GlobalMapper.ba_refine_principal_point",
                "0",
                "--GlobalMapper.ba_refine_extra_params",
                "0",
            ]
        for k, v in opts.extra.items():
            mapper += [f"--{k}", v]
        cmds.append(mapper)
        if opts.rig_config:
            cmds.append(
                [
                    "colmap",
                    "rig_configurator",
                    "--database_path",
                    str(database),
                    "--rig_config_path",
                    str(opts.rig_config),
                    "--input_path",
                    str(mapper_dir / "0"),
                    "--output_path",
                    str(model),
                ]
            )
            # rig_configurator also resets K to the crop records' values, so without
            # fix_intrinsics K would be estimated again here, from those. run_sfm refuses that.
            cmds.append(
                rig_bundle_adjuster(
                    model, model, refine_rig=False, fix_intrinsics=opts.fix_intrinsics
                )
            )
        cmds.append(model_to_text(model))
        if opts.rig_config:
            cmds += free_rig_commands(work_dir)
        return cmds

    def output_dirs(self, work_dir: Path, opts: SfMOptions) -> list[Path]:
        dirs = super().output_dirs(work_dir, opts)
        if opts.rig_config:
            dirs += [work_dir / MAPPER_DIR, work_dir / "sparse" / "0"]
        return dirs
