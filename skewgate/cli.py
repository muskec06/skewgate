# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Command line entry point: `skewgate`."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from skewgate import __version__
from skewgate.board import BoardFormatError, load_board
from skewgate.constraints import ConstraintsError
from skewgate.pipeline import run_pipeline
from skewgate.report import summary, write_report

app = typer.Typer(no_args_is_help=True, add_completion=False, help="Tiered board checks.")


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"skewgate {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option("--version", callback=_version_callback, is_eager=True, help="Show version."),
    ] = False,
) -> None:
    """skewgate: screening checks for FPGA + DDR boards (not sign-off)."""


@app.command()
def check(
    board: Annotated[Path, typer.Argument(help="Path to a .kicad_pcb file.")],
    tier: Annotated[int, typer.Option("--tier", min=1, max=3, help="Run tiers 1..N.")] = 1,
    constraints: Annotated[Path | None, typer.Option("--constraints", help="Per-board constraints.yaml.")] = None,
    out: Annotated[Path, typer.Option("--out", help="Output directory.")] = Path("out"),
) -> None:
    """Run the checks of tiers 1..N; write findings.json and summary.txt.

    Exit code: 0 no errors, 1 errors found, 2 could not run.
    """
    try:
        report = run_pipeline(board, tier, constraints)
    except (BoardFormatError, ConstraintsError, OSError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    write_report(report, out)
    typer.echo(summary(report))
    raise typer.Exit(report.exit_code())


@app.command()
def info(board: Annotated[Path, typer.Argument(help="Path to a .kicad_pcb file.")]) -> None:
    """Print object counts of a board."""
    try:
        b = load_board(board)
    except (BoardFormatError, OSError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    typer.echo(f"board: {board.name} (version {b.version})")
    typer.echo(f"layers: {len(b.copper_layers)} copper, {len(b.layers)} total")
    typer.echo(f"nets: {len(b.nets)}")
    typer.echo(f"segments: {len(b.segments)} (+{len(b.arcs)} arcs)")
    typer.echo(f"vias: {len(b.vias)}")
    typer.echo(f"pads: {len(b.pads)} on {len(b.footprints)} footprints")
    typer.echo(f"zones: {len(b.zones)}")
