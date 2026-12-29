# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Glue: load board and constraints, run the checks of a tier, build the Report."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from skewgate import __version__
from skewgate.board import load_board
from skewgate.board.model import Board
from skewgate.checks.registry import CheckSpec, FileChecks, load_builtin_checks, run_checks, select
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import resolve, unverified, unverified_sources
from skewgate.report.coverage import missing_input, not_checked
from skewgate.report.model import Report
from skewgate.report.write import sort_findings


def run_pipeline(
    board_path: Path,
    tier: int,
    constraints_path: Path | None = None,
    specs: Iterable[CheckSpec] | None = None,
) -> Report:
    """Run checks of tiers 1..tier. Raises BoardFormatError/ConstraintsError/OSError.

    Checks that need only the board file (kicad-cli DRC) start before the board is parsed (D-097)."""
    if specs is None:
        load_builtin_checks()
    chosen = select(tier, specs)
    started = FileChecks(board_path, chosen)
    try:
        board = load_board(board_path)
        return run_board(board, board_path.name, tier, constraints_path, chosen, started)
    finally:
        started.close()


def run_board(
    board: Board,
    name: str,
    tier: int,
    constraints_path: Path | None = None,
    specs: Iterable[CheckSpec] | None = None,
    started: FileChecks | None = None,
) -> Report:
    """As run_pipeline, on a board model already loaded (or modified, e.g. by skewgate.eval)."""
    constraints, notes = resolve(load_constraints(constraints_path), board)
    other = {model: name for model, name in board.layer_aliases.items() if model != name}
    if other:
        notes.append(f"layers here and in the file: {', '.join(f'{model} = {name}' for model, name in other.items())}")
    open_limits = unverified(constraints)
    if open_limits:
        notes.append(f"constraints: {len(open_limits)} limit(s) not verified against their source")
    if specs is None:
        load_builtin_checks()
    findings, runs = run_checks(board, constraints, select(tier, specs), started)
    tiers = tuple(range(1, tier + 1))
    return Report(
        board=name,
        constraints=constraints.source,
        constraints_sha256=constraints.sha256,
        tool_version=__version__,
        tiers=tiers,
        checks=tuple(runs),
        findings=sort_findings(findings),
        extent=board.extent(),
        notes=tuple(notes),
        not_checked=tuple(not_checked(board, constraints, tiers, runs)),
        missing_input=tuple(missing_input(board, constraints, runs, findings)),
        devices=tuple(d for run in runs for d in run.devices),
        margins=tuple(m for run in runs for m in run.margins),
        layer_names=other,
        file_axes=board.file_axes,
        unverified=tuple(s for s in unverified_sources(constraints) if any(f.source == s for f in findings)),
    )
