"""``minegs ingest tags``: Phase 10 tag detection and triangulation (docs/PHASE10_CONTRACT.md
§6.2, §6.4, §7.1).

Every command wraps its work in ``run_guarded`` (exit 2 ContractError, 4 MissingDependencyError)
and imports its library inside the command, so ``minegs --help`` and the other command groups
never import Phase 10 code or OpenCV.
"""

from __future__ import annotations

import typer

from minegs.cli._common import run_guarded

app = typer.Typer(
    no_args_is_help=True,
    help="Phase 10 tags: detect tag36h11 in a Phase 3 frame set or a 0C e57_pinhole dataset, "
    "triangulate them with the poses of a Phase 3 SfM or of that dataset",
)


@app.command("detect")
def detect(
    source_dir: str = typer.Argument(
        ...,
        help="a Phase 3 frame set (frameset.json) or a 0C e57_pinhole dataset (manifest.json + "
        "build_config.json); kept verbatim in the record",
    ),
    family: str = typer.Option(..., "--family", help="tag family: tag36h11 (the only one)"),
    out_root: str = typer.Option(
        ..., "--out-root", help="writes `OUT_ROOT/det_<id>/tag_detections.json`, once"
    ),
    ids: str | None = typer.Option(
        None, "--ids", help="declared tag ids, e.g. 0-13 or 0-13,20 (others: undeclared_id)"
    ),
) -> None:
    """Detect tag36h11 tags with OpenCV 4.11 (opencv-python-headless, `pip install 'minegs[tags]'`).

    The source is verified through its record (every image re-hashed). Detection also runs on the
    left-right flipped images: a set with mirrored detections >= 1 and >= the normal ones is
    refused (mirrored_input). Corners are stored as corners_cv and corners_uv = corners_cv + 0.5.
    Exit 0 written (rejected detections inside); 2 family, input record, sha256, Phase 8/9 tree,
    mirrored_input, output exists; 4 OpenCV missing or outside 4.11.
    """

    def go() -> None:
        from minegs.tags.detect import detect_tags
        from minegs.tags.idlist import parse_id_list, require_family

        require_family(family)
        declared = None if ids is None else parse_id_list(ids, "--ids")
        result = detect_tags(source_dir, out_root, family=family, ids=declared)
        for line in result.lines:
            typer.echo(line)

    run_guarded(go)


@app.command("triangulate")
def triangulate(
    det_dir: str = typer.Argument(
        ...,
        help="a `tags detect` output `det_<id>/` (tag_detections.json) of a Phase 3 frame set or a "
        "0C e57_pinhole dataset",
    ),
    sfm: str | None = typer.Option(
        None,
        "--sfm",
        help="the Phase 3 SfM output (sfm.json) of the frame set the detections were made from",
    ),
    e57_dataset: str | None = typer.Option(
        None,
        "--e57-dataset",
        help="the 0C e57_pinhole dataset the detections were made from (instead of --sfm)",
    ),
    out_root: str = typer.Option(
        ...,
        "--out-root",
        help="writes `OUT_ROOT/tags_<id>/targets_SFM_INTERNAL.csv`, corners_SFM_INTERNAL.csv "
        "(when a tag is accepted; both named TLS_GLOBAL with --e57-dataset) and tags.json, once",
    ),
) -> None:
    """Triangulate the detected tag corners with known camera poses (numpy only).

    Give exactly one pose source; it decides the frame: --sfm gives SFM_INTERNAL, --e57-dataset
    gives TLS_GLOBAL. The 0C dataset must be the one the detections were made from, with camera mode
    e57_pinhole and every camera centre under 4096 m in the E57's own coordinates.

    With --sfm the frame set is the one the detections name (found as `tags detect` was given it:
    run from the same folder, or give detect an absolute path), bound to the SfM by id and digest.
    Cameras must be PINHOLE or SIMPLE_PINHOLE. A 360 frame set first prints one line with the
    measured TH7-TH10 values (K match, view completeness, panorama centre spread, rotation
    disagreement) and is refused when one fails. A tag needs 3 optical centres, a 20 deg angle and a
    4 mrad reprojection RMS; rejected tags stay in tags.json with their reasons and in no CSV.
    Exit 0 written (rejected tags inside); 2 binding, camera model, image size, 360
    preconditions, coordinate size, Phase 8/9 tree, output exists.
    """

    def go() -> None:
        from minegs.core.errors import ContractError
        from minegs.tags.e57pose import triangulate_e57
        from minegs.tags.tagset import triangulate_tags

        if (sfm is None) == (e57_dataset is None):
            raise ContractError(
                "give exactly one pose source: --sfm SFM_DIR or --e57-dataset DATASET_DIR "
                "(docs/PHASE10_CONTRACT.md §7.1)"
            )
        if sfm is not None:
            result = triangulate_tags(det_dir, sfm, out_root, emit=typer.echo)
        else:
            result = triangulate_e57(det_dir, e57_dataset, out_root)
        for line in result.lines:
            typer.echo(line)

    run_guarded(go)
