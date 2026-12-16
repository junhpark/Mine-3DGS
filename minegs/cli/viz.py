from __future__ import annotations

from pathlib import Path

import typer

from minegs.cli._common import console, run_guarded

app = typer.Typer(no_args_is_help=True)


@app.command()
def view(
    dataset_dir: Path = typer.Argument(..., help="the dataset directory (strict layout)"),
    run: list[Path] = typer.Option(
        [], "--run", help="a succeeded run of this dataset (repeatable; one layer each)"
    ),
    tls: Path | None = typer.Option(None, "--tls", help="a TLS_GLOBAL PLY"),
    golden_gate: Path | None = typer.Option(
        None, "--golden-gate", help="a golden-gate report dir bound to this dataset"
    ),
    surface: Path | None = typer.Option(None, "--surface", help="a verified surface dir"),
    sections: list[Path] = typer.Option(
        [], "--sections", help="a SectionRecord JSON of this dataset (repeatable)"
    ),
    chunk_plan: Path | None = typer.Option(None, "--chunk-plan", help="a verified chunk plan"),
    chunk_set: Path | None = typer.Option(
        None, "--chunk-set", help="a chunk run set of that plan (needs --chunk-plan)"
    ),
    heatmap_max_m: float | None = typer.Option(
        None, "--heatmap-max-m", help="distance colour scale in metres (no default)"
    ),
    heatmap_all_chainage: bool = typer.Option(
        False, "--heatmap-all-chainage", help="colour the whole tunnel, trained geometry included"
    ),
    no_init: bool = typer.Option(False, "--no-init", help="do not load init points"),
    max_points: int = typer.Option(1_000_000, "--max-points", help="display cap per layer"),
    port: int = typer.Option(8080, "--port", help="port on 127.0.0.1"),
    describe: Path | None = typer.Option(
        None, "--describe", help="write the scene description JSON here and exit (no server)"
    ),
) -> None:
    """Display-only Viser viewer on 127.0.0.1: cameras, init points, run splats, TLS, centreline.

    Nothing shown is a measurement or a claim. For a remote machine, forward the same port number
    over SSH (ssh -L 8080:127.0.0.1:8080; from another local port the page's Origin differs and
    the viewer refuses it). Not verified by this project.
    """
    from minegs.core.errors import ContractError

    def go() -> None:
        from minegs.viz.scene import build_scene

        if describe is not None and describe.exists():
            raise ContractError(f"{describe} already exists; the description is written once")
        if describe is not None and any(p.exists() and not p.is_dir() for p in describe.parents):
            raise ContractError(f"--describe {describe}: a parent path is not a directory")
        if describe is None and not 0 <= port <= 65535:
            raise ContractError(f"--port {port} is not a TCP port (0-65535)")
        scene = build_scene(
            dataset_dir,
            runs=run,
            tls=tls,
            golden_gate=golden_gate,
            surface=surface,
            sections=sections,
            chunk_plan=chunk_plan,
            chunk_set=chunk_set,
            heatmap_max_m=heatmap_max_m,
            heatmap_all_chainage=heatmap_all_chainage,
            no_init=no_init,
            max_points=max_points,
        )
        if describe is not None:
            try:
                describe.parent.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                raise ContractError(f"cannot create {describe.parent}: {e}") from e
            scene.description.save(describe)
            console.print(f"wrote {describe}")
            return
        from minegs.viz.viser_adapter import serve, wait

        served = serve(scene, port)
        console.print(f"viewer at {served.url} (127.0.0.1 only; Ctrl-C to stop)")
        wait(served)

    run_guarded(go)


@app.command()
def overlay(
    pano: Path = typer.Argument(...),
    scan_ply: Path = typer.Argument(...),
    out: Path = typer.Argument(...),
    az_sign: int = typer.Option(1),
    el_flip: bool = typer.Option(False),
    az_offset: float = typer.Option(0.0),
) -> None:
    """Reproject scanner-frame points onto a panorama with a given PanoConvention (an estimation aid)."""
    import numpy as np
    from PIL import Image

    from minegs.core.pointcloud import read_ply
    from minegs.ingest.common.geometry import PanoConvention
    from minegs.viz.overlay import render_overlay, save_overlay

    def go() -> None:
        img = np.asarray(Image.open(pano).convert("RGB"))
        p = save_overlay(
            out,
            render_overlay(
                img, read_ply(scan_ply).xyz, PanoConvention(az_sign, el_flip, az_offset)
            ),
        )
        console.print(f"wrote {p}")

    run_guarded(go)


@app.command()
def export(
    run_dir: Path = typer.Argument(..., help="a succeeded run of the dataset"),
    dataset: Path = typer.Option(..., "--dataset", help="the dataset the run was trained on"),
    fmt: list[str] = typer.Option(
        ..., "--format", help="ply | splat | spz (repeatable; required, no default)"
    ),
    spz_version: int = typer.Option(4, "--spz-version", help="4 (native, zstd) or 3 (legacy gzip)"),
    out_root: Path | None = typer.Option(
        None, "--out-root", help="export root (default: <dataset parent>/export)"
    ),
    chunk_set: Path | None = typer.Option(
        None, "--chunk-set", help="the chunk run set this chunk run belongs to"
    ),
) -> None:
    """Export one run's 3DGS model for distribution, with export.json (minegs never reads it)."""
    from minegs.viz.export import export_run

    def go() -> None:
        out, rec = export_run(
            run_dir, dataset, fmt, spz_version=spz_version, out_root=out_root, chunk_set=chunk_set
        )
        console.print(f"export {rec.export_id}: {out}")
        for f in rec.files:
            console.print(f"  {f.path}  sha256 {f.sha256}  {f.size_bytes} bytes")

    run_guarded(go)


@app.command("verify-export")
def verify_export_cmd(
    export_dir: Path = typer.Argument(..., help="an export/<export_id> directory"),
) -> None:
    """Re-hash and decode every file export.json lists (the run and dataset are not re-checked)."""
    from minegs.viz.export import verify_export

    def go() -> None:
        rec = verify_export(export_dir)
        console.print(
            f"export {rec.export_id}: {len(rec.files)} file(s) match export.json; "
            "the run and dataset were not re-checked"
        )

    run_guarded(go)
