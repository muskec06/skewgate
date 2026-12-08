# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Run seeded variants against a baseline and score hit / miss / extra findings."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from skewgate.board import load_board
from skewgate.checks.registry import load_builtin_checks
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import resolve
from skewgate.eval.seed import NOT_SEEDED, SEEDERS
from skewgate.pipeline import run_board
from skewgate.report.model import Report


def _keys(report: Report) -> set[tuple[str, str]]:
    """(rule id, subject) of the skewgate findings (KiCad DRC left out)."""
    return {(f.rule_id, f.subject) for f in report.findings if f.rule_id != "kicad.drc"}


def _hit(expected: tuple[str, str], found: set[tuple[str, str]]) -> bool:
    rule, net = expected
    return any(r == rule and (s == net or net in s.split(" ")) for r, s in found)


def evaluate(board_path: Path, constraints_path: Path | None, seeds: int, tier: int = 2) -> dict[str, Any]:
    """Baseline run, then `seeds` variants per fault type; detection per fault type."""
    load_builtin_checks()
    board = load_board(board_path)
    constraints, _ = resolve(load_constraints(constraints_path), board)
    start = time.perf_counter()
    base = run_board(board, board_path.name, tier, constraints_path)
    base_s = time.perf_counter() - start
    baseline = _keys(base)
    variants: list[dict[str, Any]] = []
    per_fault: dict[str, dict[str, int]] = {}
    for fault, seeder in SEEDERS.items():
        made = seeder(board, constraints, baseline, seeds)
        stats = per_fault.setdefault(fault, {"seeded": 0, "hit": 0, "extra": 0})
        for v in made:
            report = run_board(v.board, board_path.name, tier, constraints_path)
            found = _keys(report)
            new = found - baseline
            hits = [e for e in v.expected if _hit(e, new)]
            extra = sorted(k for k in new if not any(_hit(e, {k}) for e in v.expected))
            skipped = sorted(c.rule_id for c in report.checks if c.status == "skipped")
            stats["seeded"] += 1
            stats["hit"] += len(hits) == len(v.expected)
            stats["extra"] += len(extra)
            variants.append(
                {
                    "fault": fault,
                    "description": v.description,
                    "expected": [list(e) for e in v.expected],
                    "hit": len(hits) == len(v.expected),
                    "extra": [list(k) for k in extra],
                    "missing_check": [r for r in skipped if any(r == e[0] for e in v.expected)],
                }
            )
    return {
        "board": board_path.name,
        "constraints": str(constraints_path) if constraints_path else None,
        "tier": tier,
        "baseline_findings": len(baseline),
        "baseline_s": round(base_s, 2),
        "per_fault": per_fault,
        "not_seeded": NOT_SEEDED,
        "variants": variants,
    }
