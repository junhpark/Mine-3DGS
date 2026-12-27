"""``minegs site reference-cloud`` and ``site register-check``: the M1b commands of the ``site``
group (docs/PHASE10_CONTRACT.md §6.8, §6.10, §7.1).

It is registered on the group of :mod:`minegs.cli.site`, whose module holds the M1a commands. As
there, the work runs in ``run_guarded`` and the library is imported inside the command.
"""

from __future__ import annotations

from pathlib import Path

import typer

from minegs.cli._common import run_guarded
from minegs.cli.site import app


@app.command("reference-cloud")
def reference_cloud(
    dataset_dir: str = typer.Argument(
        ...,
        help="the 0C dataset (manifest.json + build_config.json) whose source_frame declares "
        "TLS_GLOBAL; kept verbatim in the record",
    ),
    staging: str = typer.Option(
        ...,
        "--staging",
        help="the Phase 0B staging tree (`minegs ingest e57 extract`) that dataset was built from",
    ),
    out_root: str = typer.Option(
        ...,
        "--out-root",
        help="writes `OUT_ROOT/ref_<id>/reference_TLS_GLOBAL.ply`, reference_TLS_GLOBAL_reg.ply "
        "and reference.json, once",
    ),
) -> None:
    """Write the dense TLS_GLOBAL reference cloud from the registered scans of an E57 (numpy only).

    Every scan of the staging tree is moved by the dataset's T_tls_from_source in float64. The
    _reg cloud, the input of `minegs eval register`, holds all points or 2,000,000 of them drawn
    with a fixed seed. The staging tree must be the one the dataset was built from: a second
    extraction of the same E57 is refused. The whole cloud is held in memory (24 bytes a point,
    27 with colour); up to 10 more bytes a point are needed while the _reg points are drawn, and
    about 105 for each point of the scan being read. Exit 0 written; 2 the staging tree is not the
    dataset's, is unregistered (raw), has no digests, was edited or holds a scan that cannot be
    read, Phase 8/9 tree, output exists.
    """

    def go() -> None:
        from minegs.site.refcloud import write_reference_cloud

        for line in write_reference_cloud(dataset_dir, staging, out_root).lines:
            typer.echo(line)

    run_guarded(go)


@app.command("register-check")
def register_check(
    site_yaml: Path = typer.Argument(
        ..., help="the site.yaml of the site (docs/PHASE10_CONTRACT.md §6.1, §6.10)"
    ),
    sensor: str = typer.Option(
        ...,
        "--sensor",
        help="the sensor_id (theta360 or iphone) whose pinned registration is checked",
    ),
    out_root: str | None = typer.Option(
        None,
        "--out-root",
        help="writes `OUT_ROOT/regchk_<id>/register_check.json` once, on a pass; left out: "
        "read only",
    ),
) -> None:
    """Check the registration of one sensor against the datum: is it the fit it says it is?

    Reads the DatumRecord, the tag set and the registration site.yaml pins and makes the fit of
    `minegs eval register` again from the same two CSVs. The recorded transform must agree within
    1e-9 m at every tag, and the control tags that fit used must pass the layout and reflection
    rules (n >= 5, coverage >= 0.80, s2/s1 >= 0.03, s3/s1 >= 0.005, sigma3 >= 0.10 m). A control
    tag RANSAC dropped is listed, not refused. ICP, another SfM model, reference cloud, basis or
    target ranges are refused. Prints every computed number, coordinates included. Exit 0 pass;
    2 refused (the failed rules are named; an existing output); 3 a check tag is, or may be, in the
    fit: the registration used another control CSV, that CSV names a check tag, or the split
    changed. Numpy only.
    """

    def go() -> None:
        from minegs.site.regcheck import register_check as check

        check(str(site_yaml), sensor, out_root, emit=typer.echo)

    run_guarded(go)
