"""``minegs ingest k2``: the XGRIDS K2 point cloud (docs/PHASE10_CONTRACT.md §7.1, §13.9 "P10-39").

Every command wraps its work in ``run_guarded`` and imports its library inside the command, so
``minegs --help`` and the other command groups never import Phase 10 code or laspy.
"""

from __future__ import annotations

import typer

from minegs.cli._common import run_guarded

app = typer.Typer(
    no_args_is_help=True,
    help="Phase 10 XGRIDS K2: import the LAS/LAZ point cloud of an export, register it to "
    "TLS_GLOBAL with picked tags",
)


@app.command("cloud")
def cloud(
    file: str = typer.Argument(
        ...,
        help="the LAS or LAZ file of the export (a file, not its folder); kept verbatim in the "
        "record",
    ),
    unit: str | None = typer.Option(
        None,
        "--unit",
        help="only `m`: you declare that the coordinates are metres. Needed when the LAS header "
        "has no unit; there is no default",
    ),
    out_root: str = typer.Option(
        ...,
        "--out-root",
        help="writes `OUT_ROOT/k2_<id>/k2_SOURCE.ply` and k2_import.json, once",
    ),
) -> None:
    """Import a K2 point cloud in the scanner's own frame SOURCE (laspy, `pip install 'minegs[k2]'`).

    Accepted: LAS 1.2 with point format 3 and 34 B records, or its LAZ. The unit is what the header
    says; a header without one needs `--unit m`, and one that says anything but metres is refused.
    Points are read in blocks and written as float64 xyz with 8-bit RGB, in the file's order. No
    other file of the export is opened, and no coordinate is printed.
    Exit 0 written; 2 form, unit, damaged or cut file, 16-bit colour, Phase 8/9 tree, output
    exists; 4 laspy or lazrs missing.
    """

    def go() -> None:
        from minegs.site.k2_cloud import import_cloud

        for line in import_cloud(file, out_root, unit=unit).lines:
            typer.echo(line)

    run_guarded(go)


@app.command("register")
def register(
    k2_dir: str = typer.Argument(
        ..., help="the `k2_<id>/` directory of `ingest k2 cloud`, pinned as a k2_import"
    ),
    site: str = typer.Option(
        ...,
        "--site",
        help="the site.yaml (SiteRecord 1.1) that pins K2_DIR, the picked CSV, the datum and the "
        "centerline",
    ),
    picked: str = typer.Option(
        ...,
        "--picked",
        help="CSV `id,x,y,z` of the tag corners a person picked in k2_SOURCE.ply; the file the "
        "sensor pins at artifacts.tags.picked",
    ),
    out_root: str = typer.Option(
        ...,
        "--out-root",
        help="writes `OUT_ROOT/k2reg_<id>/k2_TLS_GLOBAL.ply` and metric_registration.json, once",
    ),
) -> None:
    """Move a K2 cloud into TLS_GLOBAL with the SE3 measured on its picked control tags.

    Every control and check tag of the split has to be picked (c0+c2, c1+c3 or all four corners).
    The fit is SE3 on all control tags, no scale and no RANSAC. The Sim3 scale, the residuals and
    the drift along the axis are recorded and never corrected.
    Exit 0 written; 2 a pin or binding that does not hold, |s - 1| over 0.10 (a wrong unit), a
    picked diagonal, the control layout or a mirrored cloud, output exists; 3 a check tag in the
    control CSV, or another split than the datum's. Numpy only.
    """

    def go() -> None:
        from minegs.site.k2_register import register_cloud

        for line in register_cloud(k2_dir, site, picked, out_root).lines:
            typer.echo(line)

    run_guarded(go)
