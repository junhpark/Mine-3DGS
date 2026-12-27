"""``minegs site``: the Phase 10 site project (docs/PHASE10_CONTRACT.md §6.1, §7.1).

Every command wraps its work in ``run_guarded`` (exit 2 ContractError, 3 ProtocolViolation,
4 MissingDependencyError) and imports its library inside the command, so ``minegs --help`` and
the other command groups never import Phase 10 code or OpenCV.
"""

from __future__ import annotations

from pathlib import Path

import typer

from minegs.cli._common import run_guarded

app = typer.Typer(
    no_args_is_help=True,
    help="Phase 10 site project: validate site.yaml, print tag sheets, check the datum",
)


@app.command()
def validate(
    site_yaml: Path = typer.Argument(
        ..., help="the site.yaml of the site (docs/PHASE10_CONTRACT.md §6.1)"
    ),
) -> None:
    """Read site.yaml and the digest of every pin it names; print the normalised site.

    Paths are resolved against the site.yaml folder, never the current folder. Prints the
    split_sha256, the tag_spec_sha256 and a binding summary of every sensor in site.yaml order.
    Writes nothing. Exit 0 valid; 2 refused (site.yaml rules, a pin whose sha256 does not hold);
    3 the split differs from the one the pinned DatumRecord or K2 registration was made for. Free
    text (description, exclude reasons, frame_label, tool, operator) is kept verbatim and never
    printed.
    """

    def go() -> None:
        from minegs.site.validate import validate_site

        for line in validate_site(str(site_yaml)):
            typer.echo(line)

    run_guarded(go)


@app.command("tag-sheet")
def tag_sheet(
    family: str = typer.Option(..., "--family", help="tag family: tag36h11 (the only one)"),
    ids: str = typer.Option(..., "--ids", help="tag ids to print, e.g. 0-13 or 0-13,20"),
    side_mm: float = typer.Option(
        ..., "--side-mm", help="black outer side of each printed tag, in mm"
    ),
    page: str | None = typer.Option(
        None, "--page", help="A4 or A3 portrait; left out: a page sized to the tag"
    ),
    out_root: str = typer.Option(
        ..., "--out-root", help="writes `OUT_ROOT/sheet_<id>/page_<k>.svg` and tag_sheet.json, once"
    ),
) -> None:
    """Write the printing originals: one SVG page per tag (OpenCV 4.11, `pip install 'minegs[tags]'`).

    The pattern is cv2.aruco generateImageMarker's, with a white quiet zone of 2 cells, the
    corner labels `T<n>.c0..c3` in cv2.aruco order outside it, the id and a 100 mm scale bar.
    Measure the printed black side and the bar with a ruler and write the side into site.yaml.
    Exit 0 written; 2 an id outside the dictionary or named twice, a page too small; 4 OpenCV
    missing or outside 4.11.
    """

    def go() -> None:
        from minegs.tags.idlist import parse_id_list, require_family
        from minegs.tags.sheet import write_tag_sheet

        require_family(family)
        numbers = parse_id_list(ids, "--ids")
        result = write_tag_sheet(out_root, family=family, ids=numbers, side_mm=side_mm, page=page)
        for line in result.lines:
            typer.echo(line)

    run_guarded(go)


@app.command("datum-check")
def datum_check(
    site_yaml: Path = typer.Argument(
        ..., help="the site.yaml of the site (docs/PHASE10_CONTRACT.md §6.1, §6.9)"
    ),
    out_root: str | None = typer.Option(
        None,
        "--out-root",
        help="writes `OUT_ROOT/datum_<id>/` (targets_TLS_GLOBAL_control.csv, "
        "targets_TLS_GLOBAL_check.csv, pnp_points_TLS_GLOBAL.csv, datum.json) once, on a pass; "
        "left out: read only",
    ),
) -> None:
    """Check the site datum: control and check tags in TLS_GLOBAL, the frame of the 0C dataset.

    Reads the datum inputs site.yaml pins (the 0C e57_pinhole dataset, the reference cloud, the
    E57 tag set or picked CSV, the centerline and, with basis survey, the survey CSV). Basis
    survey fits survey -> TLS_GLOBAL on the control .ctr with SE3 (no scale, no RANSAC): every
    control leave-one-out residual under 0.10 m, no better reflection, |s_sim3 - 1| <= 0.01.
    Both bases check the tag diagonals and sides, the control layout (n >= 5, coverage >= 0.80,
    s2/s1 >= 0.03, s3/s1 >= 0.005, sigma3 >= 0.10 m) and every split tag within 10 m of the
    centerline. Prints every computed number. Exit 0 pass; 2 refused (the failed rules are named;
    an existing output). Numpy only.
    """

    def go() -> None:
        from minegs.site.datum import datum_check as check

        check(str(site_yaml), out_root, emit=typer.echo)

    run_guarded(go)
