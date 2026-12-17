# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""D-097: file checks (kicad-cli DRC) run in a background thread next to the own checks."""

from __future__ import annotations

import time
from pathlib import Path

from skewgate.board.model import Board
from skewgate.checks.registry import CheckSpec, FileChecks, SkipCheck, run_checks
from skewgate.constraints.model import Constraints
from skewgate.pipeline import run_pipeline
from skewgate.report.model import Finding, Severity
from tests.fixtures.boards import bus_skewed

DELAY_S = 0.4


def _finding(rule: str, subject: str) -> Finding:
    return Finding(rule_id=rule, tier=1, severity=Severity.WARNING, subject=subject, source="test", message=rule)


def _drc(path: Path) -> list[Finding]:
    time.sleep(DELAY_S)
    return [_finding("kicad.fake", path.name)]


def _own(board: Board, constraints: Constraints) -> list[Finding]:
    del board, constraints
    time.sleep(DELAY_S)
    return [_finding("t1.own", "A")]


def _skip(board: Board, constraints: Constraints) -> list[Finding]:
    raise SkipCheck("nothing to do")


def _later(board: Board, constraints: Constraints) -> list[Finding]:
    return [_finding("t2.later", "B")]


def _as_board_check(path: Path) -> CheckSpec:
    return CheckSpec("kicad.drc", 1, lambda b, c: _drc(path))


THREADED = CheckSpec("kicad.drc", 1, lambda b, c: _drc(Path(b.source or "")), _drc)
OTHERS = [CheckSpec("t1.own", 1, _own), CheckSpec("t1.skip", 1, _skip), CheckSpec("t2.later", 2, _later)]


def _write(tmp_path: Path) -> Path:
    path = tmp_path / "board.kicad_pcb"
    bus_skewed().write(path)
    return path


def _strip(runs: list[object]) -> list[tuple[str, str, int]]:
    return [(r.rule_id, r.status, r.findings) for r in runs]  # type: ignore[attr-defined]


def test_same_findings_and_order_as_sequential(tmp_path: Path) -> None:
    path = _write(tmp_path)
    seq = run_pipeline(path, 2, specs=[_as_board_check(path), *OTHERS])
    start = time.perf_counter()
    par = run_pipeline(path, 2, specs=[THREADED, *OTHERS])
    wall = time.perf_counter() - start
    assert par.findings == seq.findings
    assert _strip(list(par.checks)) == _strip(list(seq.checks))
    assert [r.rule_id for r in par.checks] == ["kicad.drc", "t1.own", "t1.skip", "t2.later"]
    assert wall < 2 * DELAY_S  # DRC and the own check overlap


def test_started_before_board_is_parsed(tmp_path: Path) -> None:
    path = _write(tmp_path)
    started = FileChecks(path, [THREADED, *OTHERS])
    assert list(started.futures) == ["kicad.drc"]
    started.close()
    assert started.futures["kicad.drc"].done()


def test_failure_in_thread_is_failed_check(tmp_path: Path) -> None:
    def broken(path: Path) -> list[Finding]:
        raise RuntimeError(f"no tool for {path.name}")

    path = _write(tmp_path)
    spec = CheckSpec("kicad.drc", 1, lambda b, c: broken(path), broken)
    report = run_pipeline(path, 1, specs=[spec])
    (run,) = report.checks
    assert run.status == "failed" and run.reason == "RuntimeError: no tool for board.kicad_pcb"


def test_run_checks_without_started(tmp_path: Path) -> None:
    from skewgate.board import load_board
    from skewgate.constraints import load_constraints

    path = _write(tmp_path)
    findings, runs = run_checks(load_board(path), load_constraints(None), [THREADED, *OTHERS])
    assert [f.rule_id for f in findings] == ["kicad.fake", "t1.own", "t2.later"]
    assert len(runs) == 4


def test_runtimes_record_t1_wall() -> None:
    """Every board that ran in evals/runtimes.json has a measured t1_wall (D-097)."""
    import json

    data = json.loads((Path(__file__).resolve().parent.parent / "evals" / "runtimes.json").read_text())
    ran = {name: row for name, row in data["boards"].items() if row.get("status") == "ran"}
    assert ran and all("t1_wall" in row["tiers_s"] for row in ran.values())
