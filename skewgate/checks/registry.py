# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check registry and runner. A check is `(board, constraints) -> list[Finding]`."""

from __future__ import annotations

import importlib
import time
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from skewgate.board.model import Board
from skewgate.constraints.model import Constraints
from skewgate.report.model import CheckRun, DeviceRow, Finding, Margin


@dataclass(frozen=True)
class CheckResult:
    """Findings plus a one-line note for the summary (e.g. "connections: 9 complete, 1 open")."""

    findings: list[Finding]
    note: str | None = None
    not_checked: tuple[str, ...] = ()  # what the check left out, one line each (phase-20/01)
    devices: tuple[DeviceRow, ...] = ()  # per-DRAM summary rows (t1.skew, phase-27/03)
    margins: tuple[Margin, ...] = ()  # worst value per group and limit (phase-64/01)


type CheckFn = Callable[[Board, Constraints], list[Finding] | CheckResult]
type FileCheckFn = Callable[[Path], list[Finding] | CheckResult]
type Outcome = tuple[list[Finding], CheckRun]


LISTED = 5  # nets a note names when there is no limit to judge by


class SkipCheck(Exception):
    """Raise inside a check when it cannot run (e.g. missing constraint or tool). `note`: what it measured all the
    same, for the summary; the check still counts as not run (D-251)."""

    def __init__(self, reason: str, note: str | None = None) -> None:
        super().__init__(reason)
        self.reason = reason
        self.note = note


@dataclass(frozen=True)
class CheckSpec:
    rule_id: str
    tier: int
    fn: CheckFn
    # A check that needs only the board file (an external tool such as kicad-cli): it runs in a
    # background thread next to the other checks and can start before the board is parsed.
    file_fn: FileCheckFn | None = None


REGISTRY: dict[str, CheckSpec] = {}
_TIER_PACKAGES = ("skewgate.checks.t1", "skewgate.checks.t2", "skewgate.checks.t3")


def check[F: CheckFn](rule_id: str, tier: int) -> Callable[[F], F]:
    """Register a check under a unique rule id and tier (1, 2 or 3)."""
    if tier not in (1, 2, 3):
        raise ValueError(f"tier must be 1, 2 or 3, got {tier}")

    def register(fn: F) -> F:
        known = REGISTRY.get(rule_id)
        if known is not None and known.fn is not fn:
            raise ValueError(f"duplicate check id {rule_id}")
        REGISTRY[rule_id] = CheckSpec(rule_id, tier, fn)
        return fn

    return register


def file_check[F: FileCheckFn](rule_id: str, tier: int) -> Callable[[F], F]:
    """Register a check that reads only the board file; it runs concurrently (D-097)."""
    if tier not in (1, 2, 3):
        raise ValueError(f"tier must be 1, 2 or 3, got {tier}")

    def register(fn: F) -> F:
        known = REGISTRY.get(rule_id)
        if known is not None and known.file_fn is not fn:
            raise ValueError(f"duplicate check id {rule_id}")

        def on_board(board: Board, constraints: Constraints) -> list[Finding] | CheckResult:
            del constraints
            if not board.source:
                raise SkipCheck("board was not read from a file")
            return fn(Path(board.source))

        REGISTRY[rule_id] = CheckSpec(rule_id, tier, on_board, fn)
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


def _outcome(spec: CheckSpec, call: Callable[[], list[Finding] | CheckResult]) -> Outcome:
    """Run one check; a skip or a crash is recorded, never raised."""
    start = time.perf_counter()
    try:
        result = call()
    except SkipCheck as exc:
        return [], CheckRun(rule_id=spec.rule_id, tier=spec.tier, status="skipped", reason=exc.reason, note=exc.note)
    except Exception as exc:  # a crashing check must not hide the others
        reason = f"{type(exc).__name__}: {exc}"
        return [], CheckRun(rule_id=spec.rule_id, tier=spec.tier, status="failed", reason=reason)
    seconds = round(time.perf_counter() - start, 3)
    found, note = (result.findings, result.note) if isinstance(result, CheckResult) else (result, None)
    gaps = result.not_checked if isinstance(result, CheckResult) else ()
    run = CheckRun(
        rule_id=spec.rule_id,
        tier=spec.tier,
        status="ok",
        seconds=seconds,
        findings=len(found),
        note=note,
        not_checked=gaps,
        devices=result.devices if isinstance(result, CheckResult) else (),
        margins=result.margins if isinstance(result, CheckResult) else (),
    )
    return list(found), run


class FileChecks:
    """File checks started in background threads, before or while the board is parsed (D-097)."""

    def __init__(self, path: Path | None, specs: Iterable[CheckSpec]) -> None:
        self._pool: ThreadPoolExecutor | None = None
        self.futures: dict[str, Future[Outcome]] = {}
        for spec in specs:
            file_fn = spec.file_fn
            if file_fn is None or path is None:
                continue
            if self._pool is None:
                self._pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="skewgate-file-check")
            self.futures[spec.rule_id] = self._pool.submit(_outcome, spec, lambda f=file_fn: f(path))

    def close(self) -> None:
        """Wait for every started check and end the threads (before any process pool forks)."""
        for future in self.futures.values():
            future.exception()
        if self._pool is not None:
            self._pool.shutdown(wait=True)
            self._pool = None


def run_checks(
    board: Board,
    constraints: Constraints,
    specs: Iterable[CheckSpec],
    started: FileChecks | None = None,
) -> tuple[list[Finding], list[CheckRun]]:
    """Run checks in the given order; a skip or a crash is recorded, never raised.

    File checks (kicad-cli) run in background threads: `started` holds those launched before the
    board was parsed, the rest start here. They are joined before the first check of a higher tier
    and their findings and CheckRun entries keep their place in the order (D-097)."""
    ordered = list(specs)
    own = started or FileChecks(None, ())
    pending = [s for s in ordered if s.file_fn is not None and s.rule_id not in own.futures]
    extra = FileChecks(Path(board.source) if board.source else None, pending)
    futures: Mapping[str, Future[Outcome]] = {**own.futures, **extra.futures}
    last_tier = max((s.tier for s in ordered if s.rule_id in futures), default=0)
    outcomes: dict[int, Outcome] = {}
    try:
        for i, spec in enumerate(ordered):
            if spec.rule_id in futures:
                continue
            if spec.tier > last_tier:
                own.close()
                extra.close()
            outcomes[i] = _outcome(spec, lambda s=spec: s.fn(board, constraints))
    finally:
        own.close()
        extra.close()
    findings: list[Finding] = []
    runs: list[CheckRun] = []
    for i, spec in enumerate(ordered):
        found, run = futures[spec.rule_id].result() if spec.rule_id in futures else outcomes[i]
        findings.extend(found)
        runs.append(run)
    return findings, runs
