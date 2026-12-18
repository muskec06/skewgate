# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Dummy checks flow through registry, runner, JSON and summary."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.board import kicad_drc
from skewgate.board.model import Board
from skewgate.checks.registry import REGISTRY, CheckSpec, SkipCheck, check, select
from skewgate.cli import app
from skewgate.constraints import Constraints
from skewgate.pipeline import run_pipeline
from skewgate.report import Finding, Severity, summary, write_report

BOARD = Path(__file__).parent / "data" / "four_layer.kicad_pcb"


def _finding(rule: str, sev: Severity, subject: str, measured: float, x: float = 1.0) -> Finding:
    return Finding(
        rule_id=rule, tier=1, severity=sev, subject=subject, x=x, y=2.0, layer="F.Cu",
        measured=measured, limit=1.0, unit="mm", source="test doc rev A sec 1", message="dummy",
    )  # fmt: skip


def dummy_lengths(board: Board, constraints: Constraints) -> list[Finding]:
    del constraints
    found = [_finding("T-LEN", Severity.WARNING, n.name, 1.1) for n in board.nets]
    return [*found, _finding("T-LEN", Severity.ERROR, "DDR_DQ0", 3.0), _finding("T-LEN", Severity.ERROR, "A", 1.5)]


def dummy_skip(board: Board, constraints: Constraints) -> list[Finding]:
    raise SkipCheck("no constraints for group DQ")


def dummy_crash(board: Board, constraints: Constraints) -> list[Finding]:
    raise RuntimeError("boom")


def dummy_t2(board: Board, constraints: Constraints) -> list[Finding]:
    return [_finding("T-T2", Severity.INFO, "U1", 0.5)]


SPECS = [
    CheckSpec("T-LEN", 1, dummy_lengths),
    CheckSpec("T-SKIP", 1, dummy_skip),
    CheckSpec("T-T2", 2, dummy_t2),
]


def test_runner_json_and_summary(tmp_path: Path) -> None:
    report = run_pipeline(BOARD, 1, specs=SPECS)
    assert [r.status for r in report.checks] == ["ok", "skipped"]
    assert report.exit_code() == 1
    first = report.findings[:2]
    assert [(f.severity, f.subject) for f in first] == [(Severity.ERROR, "A"), (Severity.ERROR, "DDR_DQ0")]
    json_path, text_path = write_report(report, tmp_path)
    data = json.loads(json_path.read_text())
    assert data["tiers"] == [1] and len(data["findings"]) == 6
    assert data["findings"][0]["source"] == "test doc rev A sec 1"
    text = summary(report)
    assert text == text_path.read_text().rstrip("\n")
    lines = text.splitlines()
    assert len(lines) <= 30
    worst = lines[lines.index("worst:") + 1]
    assert "DDR_DQ0" in worst and "measured 3 mm, limit 1 mm" in worst
    assert "  T-SKIP (T1): skipped, no constraints for group DQ" in lines
    assert "  tiers not run: 2, 3" in lines


def test_tier_selection_and_determinism() -> None:
    a = run_pipeline(BOARD, 2, specs=SPECS)
    b = run_pipeline(BOARD, 2, specs=reversed(SPECS))
    assert [r.rule_id for r in a.checks] == ["T-LEN", "T-SKIP", "T-T2"]
    assert a.findings == b.findings


def test_crash_gives_exit_2() -> None:
    report = run_pipeline(BOARD, 1, specs=[CheckSpec("T-CRASH", 1, dummy_crash)])
    assert report.checks[0].status == "failed" and "boom" in (report.checks[0].reason or "")
    assert report.exit_code() == 2


def test_summary_is_capped() -> None:
    many = [CheckSpec(f"T-S{i:02d}", 1, dummy_skip) for i in range(40)]
    report = run_pipeline(BOARD, 1, specs=many)
    lines = summary(report).splitlines()
    assert len(lines) <= 30
    assert len(report.not_checked) == 41  # 40 skipped checks + tiers 2, 3 not run
    assert lines[-1] == "  ... 34 more in findings.json"  # 8 lines: 7 shown + this one


def test_decorator_registers_and_rejects_duplicates() -> None:
    @check("T-REG", 3)
    def reg(board: Board, constraints: Constraints) -> list[Finding]:
        return []

    try:
        assert REGISTRY["T-REG"].tier == 3
        assert select(2, [REGISTRY["T-REG"]]) == []
        with pytest.raises(ValueError, match="duplicate"):
            check("T-REG", 1)(dummy_t2)
        with pytest.raises(ValueError, match="tier"):
            check("T-BAD", 4)
    finally:
        del REGISTRY["T-REG"]


def test_cli_check_writes_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # the fixture board has real DRC errors; without kicad-cli the run is clean (exit 0)
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    out = tmp_path / "out"
    result = CliRunner().invoke(app, ["check", str(BOARD), "--tier", "1", "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert (out / "findings.json").is_file() and (out / "summary.txt").is_file()
    assert "screening, not sign-off" in result.output


def test_cli_check_bad_inputs(tmp_path: Path) -> None:
    bad = tmp_path / "c.yaml"
    bad.write_text("- just a list\n")
    runner = CliRunner()
    assert runner.invoke(app, ["check", str(tmp_path / "none.kicad_pcb")]).exit_code == 2
    result = runner.invoke(app, ["check", str(BOARD), "--constraints", str(bad), "--out", str(tmp_path)])
    assert result.exit_code == 2
    good = tmp_path / "ok.yaml"
    good.write_text("board: {name: test}\n")
    report = run_pipeline(BOARD, 1, good, specs=[])
    assert report.constraints_sha256 is not None and len(report.constraints_sha256) == 64
