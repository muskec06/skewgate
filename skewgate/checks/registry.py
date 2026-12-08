# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check registry and runner. A check is `(board, constraints) -> list[Finding]`."""

from __future__ import annotations

import importlib
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from skewgate.board.model import Board
from skewgate.constraints.model import Constraints
from skewgate.report.model import CheckRun, Finding


@dataclass(frozen=True)
class CheckResult:
    """Findings plus a one-line note for the summary (e.g. "connections: 9 complete, 1 open")."""

    findings: list[Finding]
    note: str | None = None


type CheckFn = Callable[[Board, Constraints], list[Finding] | CheckResult]


class SkipCheck(Exception):
    """Raise inside a check when it cannot run (e.g. missing constraint or tool)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class CheckSpec:
    rule_id: str
    tier: int
    fn: CheckFn


REGISTRY: dict[str, CheckSpec] = {}
_TIER_PACKAGES = ("skewgate.checks.t1", "skewgate.checks.t2", "skewgate.checks.t3")


def check(rule_id: str, tier: int) -> Callable[[CheckFn], CheckFn]:
    """Register a check under a unique rule id and tier (1, 2 or 3)."""
    if tier not in (1, 2, 3):
        raise ValueError(f"tier must be 1, 2 or 3, got {tier}")

    def register(fn: CheckFn) -> CheckFn:
        known = REGISTRY.get(rule_id)
        if known is not None and known.fn is not fn:
            raise ValueError(f"duplicate check id {rule_id}")
        REGISTRY[rule_id] = CheckSpec(rule_id, tier, fn)
        return fn

    return register


def load_builtin_checks() -> None:
    """Import the tier packages so their checks register themselves."""
    for name in _TIER_PACKAGES:
        importlib.import_module(name)


def select(tier: int, specs: Iterable[CheckSpec] | None = None) -> list[CheckSpec]:
    """Checks of tiers 1..tier, ordered by tier then rule id."""
    pool = REGISTRY.values() if specs is None else specs
    return sorted((s for s in pool if s.tier <= tier), key=lambda s: (s.tier, s.rule_id))


def run_checks(
    board: Board, constraints: Constraints, specs: Iterable[CheckSpec]
) -> tuple[list[Finding], list[CheckRun]]:
    """Run checks one by one; a skip or a crash is recorded, never raised."""
    findings: list[Finding] = []
    runs: list[CheckRun] = []
    for spec in specs:
        start = time.perf_counter()
        try:
            result = spec.fn(board, constraints)
        except SkipCheck as exc:
            runs.append(CheckRun(rule_id=spec.rule_id, tier=spec.tier, status="skipped", reason=exc.reason))
            continue
        except Exception as exc:  # a crashing check must not hide the others
            reason = f"{type(exc).__name__}: {exc}"
            runs.append(CheckRun(rule_id=spec.rule_id, tier=spec.tier, status="failed", reason=reason))
            continue
        seconds = round(time.perf_counter() - start, 3)
        found, note = (result.findings, result.note) if isinstance(result, CheckResult) else (result, None)
        findings.extend(found)
        runs.append(
            CheckRun(rule_id=spec.rule_id, tier=spec.tier, status="ok", seconds=seconds, findings=len(found), note=note)
        )
    return findings, runs
