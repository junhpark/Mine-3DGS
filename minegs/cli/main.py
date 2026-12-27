from __future__ import annotations

import codecs
import sys

import typer

import minegs
from minegs.cli import (
    dataset,
    e2e_cmd,
    eval_cmd,
    gate,
    ingest,
    site,
    site_tls,  # noqa: F401 -- adds its commands to site.app
    sync,
    train,
    visual,
    viz,
)


def _tolerate_console_encoding() -> None:
    """Never let a non-UTF-8 console kill a command over a character it cannot encode.

    On Korean Windows a redirected or piped stdout is cp949, which has no em dash, ``≈``, ``✓``
    or ``µ`` — all of which appear in this CLI's own messages (rich already falls back to ASCII
    box drawing there, the text it frames is the problem). Printing one raised
    UnicodeEncodeError mid-run, so ``minegs ... > log.txt`` could abort a gate after the work was
    half done (G2 pre-flight R1). The stream keeps its encoding — Korean paths stay readable in
    the log — and only characters it lacks are written as ``\\uXXXX``.
    """
    for stream in (sys.stdout, sys.stderr):
        encoding = getattr(stream, "encoding", None)
        try:
            if encoding is None or codecs.lookup(encoding).name == "utf-8":
                continue
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, LookupError, ValueError, OSError):
            continue  # not a TextIOWrapper, unknown codec, or already detached


_tolerate_console_encoding()

app = typer.Typer(
    name="minegs",
    help="Metric Gaussian Splatting for underground tunnels — ingest / dataset / train / eval / viz / sync.",
    no_args_is_help=True,
    rich_markup_mode="markdown",
)
app.add_typer(ingest.app, name="ingest", help="raw (E57 / video / 360) -> intermediate products")
app.add_typer(
    dataset.app,
    name="dataset",
    help="dataset contract: synthetic / validate / info / migrate / chunk-plan",
)
app.add_typer(train.app, name="train", help="submit and inspect training runs (local / RunPod)")
app.add_typer(
    eval_cmd.app,
    name="eval",
    help="protocol / register / render-depth / surface-depth / geometry / sections / volume / change / render",
)
app.add_typer(
    e2e_cmd.app,
    name="e2e",
    help="one E57 survey through the whole chain: run / status / report",
)
app.add_typer(viz.app, name="viz", help="viewer / overlay / export")
app.add_typer(sync.app, name="sync", help="rclone push (dataset only) / pull (runs)")
app.add_typer(
    gate.app, name="gate", help="real-data gate preparation: preflight (looks only, runs nothing)"
)
app.add_typer(
    visual.app,
    name="visual",
    help="visual-only 3DGS in SfM coordinates (arbitrary scale), for display: train, run",
)
app.add_typer(
    site.app,
    name="site",
    help="Phase 10 site project (site.yaml): validate, tag-sheet, reference-cloud, datum-check, "
    "register-check",
)


def _version(value: bool) -> None:
    if value:
        typer.echo(f"minegs {minegs.__version__}")
        raise typer.Exit()


@app.callback()
def _root(
    version: bool = typer.Option(
        False, "--version", "-V", callback=_version, is_eager=True, help="Print version and exit."
    ),
) -> None:
    """minegs command line."""


if __name__ == "__main__":  # pragma: no cover
    app()
