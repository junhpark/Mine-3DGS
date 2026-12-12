from __future__ import annotations

from pathlib import Path

import typer
from rich.markup import escape

from minegs.cli._common import console, dump_json, run_guarded

app = typer.Typer(no_args_is_help=True)


@app.command()
def preflight(
    gate: list[str] = typer.Option(
        [],
        "--gate",
        "-g",
        help="gate key (0b 0c 0d 1 2 3-acceptance 3 4 5 6 8); repeat; default all",
    ),
    config: Path | None = typer.Option(None, "--config", help="the runner config that will train"),
    native: bool = typer.Option(False, help="check the --native training route instead of docker"),
    work_dir: Path = typer.Option(
        Path("."), "--work-dir", help="where the gate's artifacts will go"
    ),
    min_free_gb: float | None = typer.Option(
        None,
        "--min-free-gb",
        help="free space the gate's survey needs at --work-dir (yours; none is assumed)",
    ),
    out: Path | None = typer.Option(None, "--out", help="also write the report as JSON"),
) -> None:
    """What each real-data gate needs, checked on this machine. Looks only: no pull, no run, no
    provider call; a secret's presence is reported, never its value (docs/GATES.md)."""
    from minegs.core.errors import ContractError
    from minegs.gates.preflight import as_json
    from minegs.gates.preflight import preflight as run_preflight
    from minegs.train.runner.base import RunnerConfig

    def go() -> None:
        if config is not None and not config.is_file():
            raise ContractError(f"runner config {config} does not exist")
        rc = RunnerConfig.load(config) if config else None
        reports = run_preflight(
            list(gate),
            rc,
            native=native or bool(rc and rc.native),
            work_dir=work_dir,
            min_free_gb=min_free_gb,
        )
        for r in reports:
            mark = "[green]ready[/]" if r.ready else "[red]not ready[/]"
            # emoji=False: names like "config:runner:" are text, not ":runner:" shortcodes
            console.print(f"[bold]{r.gate}[/] {escape(r.title)}: {mark}", emoji=False)
            for c in r.checks:
                colour = {"ok": "green", "missing": "red", "unknown": "yellow"}.get(
                    c.status, "cyan"
                )
                line = f"  [{colour}]{c.status:<7}[/] {escape(c.name)}: {escape(c.detail)}"
                if c.remedy and c.status != "ok":
                    line += f"  [dim]-> {escape(c.remedy)}[/]"
                console.print(line, emoji=False)
        if out is not None:
            dump_json(as_json(reports), out)
        blocked = [r.gate for r in reports if not r.ready]
        if blocked:
            raise ContractError(f"not ready on this machine: {blocked}")

    run_guarded(go)
