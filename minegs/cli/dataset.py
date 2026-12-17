from __future__ import annotations

from pathlib import Path

import typer
from rich.table import Table

from minegs.cli._common import console, dump_json, run_guarded

app = typer.Typer(no_args_is_help=True)


@app.command()
def synthetic(
    root: Path = typer.Argument(..., help="Output root: <root>/raw, <root>/dataset"),
    length_m: float = typer.Option(120.0, help="Tunnel length"),
    radius_m: float = typer.Option(2.5),
    n_stations: int | None = typer.Option(None, help="Overrides station spacing"),
    station_spacing_m: float = typer.Option(15.0),
    image_size: int = typer.Option(96),
    seed: int = typer.Option(0),
) -> None:
    """Generate the synthetic tunnel dataset (Phase 0A gate)."""
    from minegs.core.synthetic import SyntheticSpec, generate

    spacing = length_m / n_stations if n_stations else station_spacing_m
    spec = SyntheticSpec(
        length_m=length_m,
        radius_m=radius_m,
        station_spacing_m=spacing,
        image_size=image_size,
        seed=seed,
    )

    def go() -> None:
        r = generate(root, spec)
        console.print(
            f"dataset [bold]{r.manifest.dataset_id}[/] -> {r.dataset_dir}  images={len(r.manifest.all_images())} tls_points={len(r.tls_points_global)}"
        )

    run_guarded(go)


@app.command()
def validate(
    dataset_dir: Path = typer.Argument(...),
    strict: bool = typer.Option(False, help="Fail on consistency issues too"),
) -> None:
    """Check the on-disk layout + manifest schema, then report consistency issues (§4)."""
    from minegs.core.errors import ContractError
    from minegs.core.manifest import Manifest

    def go() -> None:
        from minegs.core.provenance import sha256_tree
        from minegs.train.runner.base import DATASET_HASH_PATTERNS

        m = Manifest.load_dataset(dataset_dir)
        issues = m.consistency_issues()
        console.print(
            f"[green]layout + schema OK[/]  dataset_id={m.dataset_id} schema={m.schema_version} groups={len(m.capture_groups)} images={len(m.all_images())}"
        )
        # The identity every run records (run.json dataset_hash) and every runbook compares
        # against: the same function and patterns as Runner.prepare, not a second definition.
        console.print(f"dataset_hash={sha256_tree(dataset_dir, DATASET_HASH_PATTERNS)}")
        for i in issues:
            console.print(f"  [yellow]issue:[/] {i}")
        if issues and strict:
            raise ContractError(f"{len(issues)} consistency issue(s)")
        if not issues:
            console.print("[green]no consistency issues[/]")

    run_guarded(go)


@app.command()
def info(
    dataset_dir: Path = typer.Argument(...), as_json: bool = typer.Option(False, "--json")
) -> None:
    """Summarise a dataset: frames, groups, split, chunks, protocol."""
    from minegs.core.manifest import Manifest
    from minegs.eval.protocol import judge

    def go() -> None:
        m = Manifest.load_dataset(dataset_dir, strict_layout=False)
        j = judge(m)
        if as_json:
            dump_json({"manifest": m, "judgement": j}, None)
            return
        t = Table(title=f"{m.dataset_id}  (schema {m.schema_version}, source={m.source})")
        t.add_column("group")
        t.add_column("type")
        t.add_column("#img", justify="right")
        t.add_column("chainage")
        t.add_column("role")
        for gid, g in m.capture_groups.items():
            role = (
                "test"
                if gid in m.split.test_groups
                else "train"
                if gid in m.split.train_groups
                else "-"
            )
            if gid in m.initialization.groups:
                role += "+init"
            t.add_row(gid, g.type, str(len(g.members)), str(g.span()), role)
        console.print(t)
        console.print(f"T_tls_from_local t = {m.T_tls_from_local.t.round(3).tolist()}   unit=m")
        if m.chunks:
            console.print(f"chunks: {[(c.id, c.range_m) for c in m.chunks.items]}")
        console.print(
            f"protocols: {[p.value for p in j.protocols]}   claims: {[c.value for c in j.claims]}"
        )
        for r in j.reasons:
            console.print(f"  [dim]{r}[/]")
        for r in j.refusals:
            console.print(f"  [red]refused:[/] {r}")

    run_guarded(go)


@app.command()
def migrate(
    manifest: Path = typer.Argument(...),
    out: Path | None = typer.Option(None, help="Default: in place"),
) -> None:
    """Migrate manifest.json to the current schema_version."""
    from minegs.core.manifest import Manifest

    def go() -> None:
        m = Manifest.load(manifest)
        p = m.save(out or manifest)
        console.print(f"schema_version -> {m.schema_version}: {p}")

    run_guarded(go)


@app.command()
def chunks(
    dataset_dir: Path = typer.Argument(...),
    length_m: float = typer.Option(80.0),
    overlap_m: float = typer.Option(15.0),
    write: bool = typer.Option(
        False, help="refused: a plan in manifest.json would change dataset identity"
    ),
) -> None:
    """Preview legacy overlapping chainage windows (§10). Training uses `dataset chunk-plan`."""
    from minegs.core.centerline import Centerline
    from minegs.core.chunking import assign_groups, plan_chunks
    from minegs.core.errors import ContractError
    from minegs.core.manifest import Manifest

    def go() -> None:
        if write:
            raise ContractError(
                "writing chunks into manifest.json changes the dataset hash, so every run, "
                "surface and section made before it would stop matching its dataset. A chunk "
                "plan is a separate artifact now: `minegs dataset chunk-plan` (Phase 5 AD-1)."
            )
        m = Manifest.load_dataset(dataset_dir, strict_layout=False)
        if m.centerline is None:
            raise ContractError("manifest has no centerline; import one first")
        cl = Centerline.from_csv(
            dataset_dir / m.centerline.file, m.centerline.frame, m.centerline.source
        )
        plan = assign_groups(
            plan_chunks(cl.s_start, cl.s_end, length_m, overlap_m, cl), m.group_chainage()
        )
        for c in plan.items:
            console.print(f"{c.id}: {c.range_m}  groups={c.groups}")

    run_guarded(go)


@app.command("chunk-plan")
def chunk_plan(
    dataset_dir: Path = typer.Argument(...),
    core_length_m: float = typer.Option(..., help="chainage each chunk owns (an execution choice)"),
    overlap_m: float = typer.Option(..., help="training context on each side; not ownership"),
    out: Path | None = typer.Option(None, help="default <dataset>/chunks/<plan_id>"),
) -> None:
    """Cut a dataset into training chunks along chainage (Phase 5 AD-1…AD-3).

    The plan is written outside the dataset hash and records the dataset and axis it was made
    against. The same dataset, axis and parameters always give the same plan.
    """
    from minegs.chunks.plan import build_chunk_plan

    def go() -> None:
        rec, path = build_chunk_plan(dataset_dir, core_length_m, overlap_m, out)
        console.print(f"[green]chunk plan[/] {rec.plan_id} -> {path}")
        for c in rec.chunks:
            console.print(
                f"  {c.chunk_id}: core {c.core_range_m[0]:g}-{c.core_range_m[1]:g} m, support "
                f"{c.support_range_m[0]:g}-{c.support_range_m[1]:g} m, {len(c.images)} train "
                f"images in {len(c.capture_groups)} groups (image support "
                f"{c.actual_image_support_m[0]:g}-{c.actual_image_support_m[1]:g} m)"
            )

    run_guarded(go)


@app.command("chunk-plan-verify")
def chunk_plan_verify(
    dataset_dir: Path = typer.Argument(...),
    plan: Path = typer.Argument(..., help="a chunks/<plan_id> directory or its chunk_plan.json"),
) -> None:
    """Re-derive a chunk plan from the dataset as it is now; refuse any difference."""
    from minegs.chunks.plan import verify_chunk_plan

    def go() -> None:
        rec = verify_chunk_plan(dataset_dir, plan)
        console.print(f"[green]verified[/] {rec.plan_id} ({len(rec.chunks)} chunks)")

    run_guarded(go)


@app.command("centerline-extract")
def centerline_extract(
    ply: Path = typer.Argument(...),
    out: Path = typer.Argument(...),
    bin_m: float = typer.Option(2.0),
) -> None:
    """Extract a centerline from a TLS cloud (fallback when no design line exists, §10)."""
    from minegs.core.centerline import Centerline
    from minegs.core.frames import Frame, require_metric_frame
    from minegs.core.gaussian_ply import refuse_commentless_gaussians
    from minegs.core.pointcloud import read_ply

    def go() -> None:
        pc = read_ply(ply)
        # An SfM reconstruction's own arbitrary-scale coordinates have no length (Phase 9 #15,
        # R9). Only SFM_INTERNAL: require_metric_frame would also refuse SOURCE and the other
        # frames this command has always read.
        if pc.frame == Frame.SFM_INTERNAL.value:
            require_metric_frame(pc.frame, str(ply))
        # No frame comment and a 3D Gaussian property: not a scanner cloud, so not read as
        # TLS_GLOBAL below (Phase 9 §5.1 2a, R16). Nothing is written.
        refuse_commentless_gaussians(pc, str(ply))
        cl = Centerline.extract_from_points(
            pc.xyz, bin_m=bin_m, frame=pc.frame if pc.frame != "UNKNOWN" else "TLS_GLOBAL"
        )
        cl.to_csv(out)
        console.print(f"centerline length={cl.length:.1f} m vertices={len(cl.vertices)} -> {out}")

    run_guarded(go)


# ---------------------------------------------------------------- Phase 0C


@app.command("synthetic-staging")
def synthetic_staging(
    root: Path = typer.Argument(..., help="Output root: <root>/raw, <root>/staging"),
    length_m: float = typer.Option(90.0),
    station_spacing_m: float = typer.Option(15.0),
    image_size: int = typer.Option(96),
    image_mode: str = typer.Option("pinhole_cube", help="pinhole_cube | spherical"),
    seed: int = typer.Option(0),
) -> None:
    """Write a synthetic Phase 0B.3 staging tree (the Phase 0C G1 fixture)."""
    from minegs.core.errors import ContractError
    from minegs.core.synthetic_staging import StagingSpec, generate_staging

    def go() -> None:
        if image_mode not in ("pinhole_cube", "spherical"):
            raise ContractError("image_mode must be pinhole_cube or spherical")
        r = generate_staging(
            root,
            StagingSpec(
                length_m=length_m,
                station_spacing_m=station_spacing_m,
                image_size=image_size,
                image_mode=image_mode,  # type: ignore[arg-type]
                seed=seed,
            ),
        )
        console.print(
            f"staging -> {r.staging_dir}  stations={len(r.station_poses)} images={len(r.image_poses_cam)}"
        )

    run_guarded(go)


@app.command("calibrate-camera")
def calibrate_camera(
    staging: Path = typer.Argument(..., help="Phase 0B.3 staging tree"),
    out: Path = typer.Option(Path("camera_convention.json"), "--out"),
    stations: int = typer.Option(
        3, help="spatially separated stations to sample (>= 3; fewer is refused)"
    ),
    max_points: int = typer.Option(150_000),
    min_margin: float = typer.Option(5.0, help="required lead of the best convention (RGB units)"),
) -> None:
    """Golden gate step 1: measure the E57 pinhole axis convention against the TLS points."""
    from minegs.dataset.calibrate import calibrate_camera_convention
    from minegs.dataset.staging_input import load_staging

    def go() -> None:
        cal = calibrate_camera_convention(
            load_staging(staging), n_stations=stations, max_points=max_points, min_margin=min_margin
        )
        cal.save(out)
        label = cal.convention.label if cal.convention else "-"
        console.print(
            f"status=[bold]{cal.status}[/] convention={label} scoring={cal.scoring} "
            f"best={cal.best_score:.2f} runner_up={cal.runner_up_score} margin={cal.margin}"
        )
        for s in cal.stations:
            console.print(f"  {s.station_id}: best={s.best_label} margin={s.margin}")
        for n in cal.notes:
            console.print(f"  [yellow]{n}[/]")
        console.print(f"wrote {out}")
        if cal.status != "selected":
            from minegs.core.errors import ContractError

            raise ContractError(f"camera convention not selected ({cal.status}); see {out}")

    run_guarded(go)


@app.command("from-e57")
def from_e57(
    staging: Path = typer.Argument(..., help="Phase 0B.3 staging tree"),
    out: Path = typer.Argument(..., help="dataset/ directory to create"),
    config: Path = typer.Option(..., "--config", help="build config YAML/JSON (see --example)"),
    overwrite: bool = typer.Option(False, "--overwrite"),
) -> None:
    """Materialise the staging tree into the dataset contract (Phase 0C)."""
    from minegs.dataset.build_config import load_build_config
    from minegs.dataset.materialize import build_dataset

    def go() -> None:
        cfg = load_build_config(config)
        r = build_dataset(staging, out, cfg, overwrite=overwrite, config_path=config)
        rep = r.report
        console.print(
            f"dataset [bold]{rep['dataset_id']}[/] -> {r.dataset_dir}  stations={rep['n_stations']} "
            f"images={rep['n_images']} init_points={rep['initialization']['points_out']}"
        )
        console.print(
            f"T_tls_from_local t={[round(v, 3) for v in rep['frames']['local_origin_tls']]}  "
            f"source_mode={rep['frames']['source_mode']}"
        )
        if rep["camera_convention"]:
            console.print(
                f"camera convention: {rep['camera_convention']['label']} ({rep['camera_convention']['source']})"
            )
        console.print(f"protocols={rep['protocols']} claims={rep['claims']}")
        for x in rep["refusals"]:
            console.print(f"  [red]refused:[/] {x}")

    run_guarded(go)


@app.command("build-config-example")
def build_config_example() -> None:
    """Print an example Phase 0C build config."""
    import yaml

    from minegs.dataset.build_config import example_config

    console.print(yaml.safe_dump(example_config(), sort_keys=False))


@app.command("from-sfm")
def from_sfm(
    frameset_dir: Path = typer.Argument(..., help="a frame set from `ingest video frameset`"),
    sfm_dir: Path = typer.Argument(..., help="an SfM artifact from `ingest video sfm`"),
    registration_dir: Path = typer.Argument(..., help="a registration from `eval register`"),
    out_dir: Path = typer.Argument(..., help="where the dataset is written"),
    dataset_id: str = typer.Option(...),
    source: str = typer.Option("video", help="video | video360"),
    group_size: int = typer.Option(8, help="frames per capture group on the plain-video path"),
    test_groups: str = typer.Option("", help="comma-separated group ids held out from training"),
    holdout_m: str = typer.Option("", help="geometry holdout chainage, e.g. '30:38'"),
    holdout_images_excluded: bool = typer.Option(
        False,
        help="extrapolation test: keep the holdout's images out of training too. Off is the "
        "reconstruction test, where those images are trained on and the held-out TLS geometry "
        "is what the result is measured against.",
    ),
    centerline: Path | None = typer.Option(None, help="design centerline CSV in TLS_GLOBAL"),
    init_voxel_m: float = typer.Option(0.02),
    overwrite: bool = typer.Option(False),
) -> None:
    """Build a dataset from a registered image/360 reconstruction (§Phase 3).

    The result satisfies the same contract `from-e57` produces, so it trains, validates and
    evaluates through the existing path. What it does not do is borrow TLS geometry:
    `init_points.ply` is this reconstruction's own points, and the builder verifies that rather
    than taking the manifest's word for it.
    """
    from minegs.dataset.from_sfm import SfmDatasetConfig, build_dataset_from_sfm

    def go() -> None:
        from minegs.cli.eval_cmd import _ranges

        cfg = SfmDatasetConfig(
            dataset_id=dataset_id,
            source=source,  # type: ignore[arg-type]
            group_size=group_size,
            test_groups=[g for g in test_groups.split(",") if g.strip()],
            geometry_holdout_m=_ranges(holdout_m) or [],
            holdout_images_excluded=holdout_images_excluded,
            centerline_file=str(centerline) if centerline else None,
            centerline_source="design" if centerline else "extracted",
            init_voxel_m=init_voxel_m,
        )
        manifest, ds = build_dataset_from_sfm(
            frameset_dir, sfm_dir, registration_dir, out_dir, cfg, overwrite=overwrite
        )
        console.print(f"dataset [bold]{manifest.dataset_id}[/] in {ds}")
        console.print(f"  source={manifest.source}  init={manifest.initialization.source}")
        console.print(f"  scale basis={manifest.scale.basis} factor={manifest.scale.factor:.5f}")
        reg = manifest.registration
        if reg is not None:
            console.print(
                f"  registration {reg.registration_id}: claim_allowed={reg.claim_allowed}, "
                f"support={reg.support_ranges_m}"
            )
        ho = manifest.split.geometry_holdout
        console.print(
            f"  {len(manifest.capture_groups)} capture groups, "
            f"{len(manifest.split.train_groups)} training"
            + (f", holdout images excluded: {ho.images_excluded}" if ho else "")
        )

    run_guarded(go)


@app.command("golden-gate")
def golden_gate(
    dataset_dir: Path = typer.Argument(...),
    staging: Path | None = typer.Option(
        None, "--staging", help="TLS path: the staging tree the dataset was built from"
    ),
    out: Path = typer.Option(..., "--out", help="report directory"),
    stations: int = typer.Option(3),
    max_points: int = typer.Option(150_000),
    reference_ply: Path | None = typer.Option(
        None, "--reference-ply", help="image-only path: TLS reference to project into the views"
    ),
) -> None:
    """Golden gate: reprojection overlays, numerical checks, report.json, Viser TLS sample.

    Which gate runs follows the dataset's source. A TLS dataset gets the station-scan
    reprojection gate. An image-only dataset has no station scans, so it gets the image-only
    gate — its own reconstruction's visibility, its registration, and the reference projected
    through the registered cameras — and the report says which gate it was.
    """
    from minegs.core.manifest import Manifest
    from minegs.dataset.golden_gate import run_golden_gate

    def go() -> None:
        from minegs.core.errors import ContractError

        manifest = Manifest.load_dataset(dataset_dir, strict_layout=False)
        if manifest.source in ("video", "video360"):
            from minegs.dataset.golden_gate_sfm import run_image_only_gate

            rep = run_image_only_gate(
                dataset_dir,
                out,
                reference_ply=reference_ply,
                n_views=stations,
                max_reference_points=max_points,
                raise_on_fail=False,
            )
            console.print(f"gate_kind=[bold]{rep['gate_kind']}[/]")
            console.print(
                f"structural_result=[bold]{rep['structural_result']}[/]  "
                f"real_data_validation_status={rep['real_data_validation_status']}"
            )
            console.print(
                f"  registration claim_allowed={rep['registration']['claim_allowed']}  "
                f"support={rep['registration']['support_ranges_m']}"
            )
            console.print(
                f"  real SfM execution: {rep['execution']['real_sfm_execution']}  "
                f"real frame extraction: {rep['execution']['frame_extraction_real']}"
            )
            for p in rep["problems"]:
                console.print(f"  [red]{p}[/]")
            if rep["structural_result"] != "pass":
                raise ContractError(
                    f"image-only golden gate structural_result=fail; see {out} "
                    f"({len(rep['problems'])} problem(s))"
                )
            return
        if staging is None:
            raise ContractError(
                "a TLS dataset's golden gate reprojects each station's own scan, so it needs "
                "--staging (the tree the dataset was built from)"
            )
        rep = run_golden_gate(
            dataset_dir,
            staging,
            out,
            n_stations=stations,
            max_points=max_points,
            raise_on_fail=False,
        )
        console.print(
            f"structural_result=[bold]{rep['structural_result']}[/]  "
            f"real_data_validation_status={rep['real_data_validation_status']}"
        )
        for p in rep["structural_problems"]:
            console.print(f"  [red]{p}[/]")
        for s in rep["stations"]:
            console.print(
                f"  {s['station_id']}: best_convention={s.get('best_convention')} margin={s.get('margin')}"
            )
        console.print(f"overlays: {len(rep['overlays'])} -> {out / 'overlays'}")
        console.print(f"viser: {rep['viser']}")
        if rep["structural_result"] != "pass":
            from minegs.core.errors import ContractError

            raise ContractError(
                f"golden gate structural_result=fail; diagnostics written to {out} "
                f"({len(rep['structural_problems'])} problem(s))"
            )

    run_guarded(go)


@app.command("depth-supervision")
def depth_supervision(
    dataset_dir: Path = typer.Argument(...),
    source: str = typer.Option(..., help="sfm_tracks (image-only) | tls_projection (TLS)"),
    cloud: Path | None = typer.Option(
        None, help="tls_projection: a materialised TLS cloud PLY (frame LOCAL_METRIC/TLS_GLOBAL)"
    ),
    out: Path | None = typer.Option(None, help="default: <dataset>/supervision/depth/<id>"),
    max_samples_per_image: int | None = typer.Option(None),
) -> None:
    """Build a DepthSupervisionRecord (Phase 4 C1), then verify what was written."""
    from minegs.core.errors import ContractError
    from minegs.train.supervision.build import build_sfm_tracks, build_tls_projection

    def go() -> None:
        if source == "sfm_tracks":
            if cloud is not None:
                raise ContractError("sfm_tracks takes no --cloud; its depth is the SfM's own")
            v = build_sfm_tracks(dataset_dir, out, max_samples_per_image=max_samples_per_image)
        elif source == "tls_projection":
            if cloud is None:
                raise ContractError("tls_projection needs --cloud, the TLS cloud to project")
            kw = (
                {}
                if max_samples_per_image is None
                else {"max_samples_per_image": max_samples_per_image}
            )
            v = build_tls_projection(dataset_dir, cloud, out, **kw)
        else:
            raise ContractError(
                f"unknown source {source!r}: sfm_tracks or tls_projection (sensor_depth has no "
                "builder and is refused)"
            )
        r = v.record
        console.print(
            f"[green]verified[/] {r.supervision_id} -> {v.path}\n"
            f"  source={r.source_kind} samples={r.n_samples} in_loss={r.n_samples_in_loss} "
            f"images={len(r.images)} confidence={r.confidence_semantics}\n"
            f"  support_ranges_m={r.support_ranges_m} holdout={r.excluded_holdout_ranges_m}\n"
            f"  exclusions={r.exclusions}\n  artifact_sha256={v.artifact_sha256}"
        )

    run_guarded(go)


@app.command("depth-supervision-verify")
def depth_supervision_verify(
    dataset_dir: Path = typer.Argument(...),
    artifact: Path = typer.Argument(..., help="a supervision/depth/<id> directory"),
) -> None:
    """Re-derive a depth supervision artifact against a dataset (Phase 4 AD-3/AD-4)."""
    from minegs.train.supervision.depth import verify_depth_supervision

    def go() -> None:
        v = verify_depth_supervision(dataset_dir, artifact)
        console.print(f"[green]verified[/] {v.record.supervision_id}")
        dump_json(v.summary(), None)

    run_guarded(go)
