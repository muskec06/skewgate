# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Glue: load board and constraints, run the checks of a tier, build the Report."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from skewgate import __version__
from skewgate.board import load_board
from skewgate.board.model import Board
from skewgate.checks.registry import CheckSpec, load_builtin_checks, run_checks, select
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import resolve, unverified
from skewgate.report.model import Report
from skewgate.report.write import sort_findings


def run_pipeline(
    board_path: Path,
    tier: int,
    constraints_path: Path | None = None,
    specs: Iterable[CheckSpec] | None = None,
) -> Report:
    """Run checks of tiers 1..tier. Raises BoardFormatError/ConstraintsError/OSError."""
    return run_board(load_board(board_path), board_path.name, tier, constraints_path, specs)


def run_board(
    board: Board,
    name: str,
    tier: int,
    constraints_path: Path | None = None,
    specs: Iterable[CheckSpec] | None = None,
) -> Report:
    """As run_pipeline, on a board model already loaded (or modified, e.g. by skewgate.eval)."""
    constraints, notes = resolve(load_constraints(constraints_path), board)
    open_limits = unverified(constraints)
    if open_limits:
        notes.append(f"constraints: {len(open_limits)} limit(s) not verified against their source")
    if specs is None:
        load_builtin_checks()
    findings, runs = run_checks(board, constraints, select(tier, specs))
    return Report(
        board=name,
        constraints=constraints.source,
        constraints_sha256=constraints.sha256,
        tool_version=__version__,
        tiers=tuple(range(1, tier + 1)),
        checks=tuple(runs),
        findings=sort_findings(findings),
        notes=tuple(notes),
    )
