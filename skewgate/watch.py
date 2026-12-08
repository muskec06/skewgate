# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate watch`: rerun the checks whenever the board or constraints file changes.

Polls modification times (no new dependency). A change is acted on once the file has stopped
changing for one poll, so a half-written export is not read.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from skewgate.board import BoardFormatError
from skewgate.constraints import ConstraintsError
from skewgate.pipeline import run_pipeline
from skewgate.report import summary, write_report


def _stamp(paths: list[Path]) -> tuple[tuple[float, int], ...]:
    out: list[tuple[float, int]] = []
    for p in paths:
        try:
            st = p.stat()
            out.append((st.st_mtime, st.st_size))
        except OSError:
            out.append((0.0, -1))
    return tuple(out)


def watch(
    board: Path,
    tier: int,
    constraints: Path | None,
    out: Path,
    interval: float = 1.0,
    max_runs: int | None = None,
    echo: Callable[[str], None] = print,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Run once, then again after every settled change; returns the number of runs."""
    paths = [board] + ([constraints] if constraints else [])
    runs = 0
    last: tuple[tuple[float, int], ...] | None = None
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
            echo(summary(report))
            continue
        sleep(interval)
    return runs
