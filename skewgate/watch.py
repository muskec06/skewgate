# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate watch`: rerun the checks whenever the board or constraints file changes.

Polls modification times (no new dependency). A change is acted on once the file has stopped
changing for one poll, so a half-written export is not read. After the first run only the
findings that are new, gone or changed since the previous good run are printed (`full` keeps
printing the whole summary as well); out/ always holds the full report. With `use_cache` tier-3
sections are reused from `<out>/cache/t3` like `skewgate check` (D-104), and the field-solve note
("N from cache") is printed after the changes.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from skewgate.board import BoardFormatError
from skewgate.constraints import ConstraintsError
from skewgate.pipeline import run_pipeline
from skewgate.report import summary, write_report
from skewgate.report.diff import diff_reports, lines
from skewgate.report.model import Report
from skewgate.sim import cache


def _stamp(paths: list[Path]) -> tuple[tuple[float, int], ...]:
    out: list[tuple[float, int]] = []
    for p in paths:
        try:
            st = p.stat()
            out.append((st.st_mtime, st.st_size))
        except OSError:
            out.append((0.0, -1))
    return tuple(out)


def _changes(previous: Report, report: Report) -> list[str]:
    """`skewgate diff` lines against the previous run, headed by a count line."""
    d = diff_reports(previous, report)
    c = d.counts()
    head = f"since last run: {c['new']} new, {c['gone']} gone, {c['changed']} changed, {c['same']} same"
    return [head, *lines(d)[1:]]


def watch(
    board: Path,
    tier: int,
    constraints: Path | None,
    out: Path,
    interval: float = 1.0,
    max_runs: int | None = None,
    echo: Callable[[str], None] = print,
    sleep: Callable[[float], None] = time.sleep,
    full: bool = False,
    use_cache: bool = False,
) -> int:
    """Run once, then again after every settled change; returns the number of runs."""
    cache.set_cache_dir(out / "cache" / "t3" if use_cache else None)
    try:
        return _loop(board, tier, constraints, out, interval, max_runs, echo, sleep, full)
    finally:
        cache.set_cache_dir(None)


def _loop(
    board: Path,
    tier: int,
    constraints: Path | None,
    out: Path,
    interval: float,
    max_runs: int | None,
    echo: Callable[[str], None],
    sleep: Callable[[float], None],
    full: bool,
) -> int:
    paths = [board] + ([constraints] if constraints else [])
    runs = 0
    last: tuple[tuple[float, int], ...] | None = None
    previous: Report | None = None
    while max_runs is None or runs < max_runs:
        now = _stamp(paths)
        if now != last:
            sleep(interval)
            if _stamp(paths) != now:  # still being written
                continue
            last = now
            runs += 1
            echo(f"--- run {runs}: {board.name} (tier {tier}) ---")
            try:
                report = run_pipeline(board, tier, constraints)
            except (BoardFormatError, ConstraintsError, OSError) as exc:
                echo(f"error: {exc}")
                continue
            write_report(report, out)
            if previous is None or full:
                echo(summary(report))
            if previous is not None:
                for line in _changes(previous, report):
                    echo(line)
                if not full:
                    for r in report.checks:
                        if r.rule_id == "t3.field_solve" and r.note:
                            echo(r.note)
            previous = report
            continue
        sleep(interval)
    return runs
