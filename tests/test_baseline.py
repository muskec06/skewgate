# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate check --baseline` and the Action's --baseline (phase-14/03, D-086)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from skewgate.ci import main as ci_main
from skewgate.cli import app
from skewgate.report.baseline import BaselineError, compare, load_triage

ROOT = Path(__file__).resolve().parent.parent
HDI = ROOT / "boards" / "hdi-fixture"
TRIAGE = ROOT / "docs" / "triage" / "hdi-fixture.yaml"
runner = CliRunner()


def _check(tmp_path: Path, baseline: Path) -> tuple[int, str]:
    args = ["check", str(HDI / "hdi-fixture.kicad_pcb"), "--tier", "3", "--constraints", str(HDI / "constraints.yaml")]
    res = runner.invoke(app, [*args, "--out", str(tmp_path / "o"), "--baseline", str(baseline)])
    return res.exit_code, res.output


def test_compare_problems_in_order() -> None:
    triage = {("t1.skew", "DQ3"): "true", ("t2.x", "A"): "false", ("t2.y", "B"): "true", ("t2.z", "C"): "undecided"}
    keys = [("t2.x", "A"), ("t2.z", "C"), ("t1.open_net", "N"), ("t1.skew", "DQ3"), ("kicad.drc", "U1")]
    r = compare(keys, triage)
    assert r.problems == ("false: t2.x A", "untriaged: t1.open_net N", "missed: t2.y B")
    assert r.counts == {"true": 1, "false": 1, "undecided": 1, "untriaged": 1} and not r.ok


def test_load_triage_errors(tmp_path: Path) -> None:
    bad = tmp_path / "t.yaml"
    bad.write_text("findings: [{rule: a, subject: b, verdict: maybe}]")
    with pytest.raises(BaselineError, match="verdict"):
        load_triage(bad)
    bad.write_text("board: x")
    with pytest.raises(BaselineError, match="findings"):
        load_triage(bad)
    assert load_triage(TRIAGE)[("t1.skew", "DQ3")] == "true"


def test_cli_baseline_ok_and_fail(tmp_path: Path) -> None:
    code, out = _check(tmp_path, TRIAGE)
    assert code == 0, out  # the fixture's error findings are all triaged true
    assert "baseline: OK" in out
    rows = yaml.safe_load(TRIAGE.read_text())
    rows["findings"] = [r for r in rows["findings"] if r["subject"] != "DQ3"]  # DQ3 becomes untriaged
    rows["findings"].append({"rule": "t2.via_stub", "subject": "DQ0", "verdict": "true", "reason": "x"})
    edited = tmp_path / "edited.yaml"
    edited.write_text(yaml.safe_dump(rows))
    code, out = _check(tmp_path, edited)
    assert code == 1
    assert "untriaged: t1.skew DQ3" in out and "missed: t2.via_stub DQ0" in out and "baseline: FAIL" in out


def test_cli_baseline_unreadable(tmp_path: Path) -> None:
    code, out = _check(tmp_path, tmp_path / "none.yaml")
    assert code == 2 and "error" in out


def test_action_baseline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    args = ["--board", str(HDI / "hdi-fixture.kicad_pcb"), "--constraints", str(HDI / "constraints.yaml")]
    assert ci_main([*args, "--tier", "3", "--out", str(tmp_path / "o"), "--baseline", str(TRIAGE)]) == 0
    assert ci_main([*args, "--tier", "3", "--out", str(tmp_path / "o"), "--baseline", ""]) == 1  # errors, no baseline


def test_unquoted_yaml_booleans(tmp_path: Path) -> None:
    from skewgate.report.baseline import load_triage

    path = tmp_path / "t.yaml"
    path.write_text("findings:\n- {rule: a, subject: x, verdict: true}\n- {rule: b, subject: y, verdict: false}\n")
    assert load_triage(path) == {("a", "x"): "true", ("b", "y"): "false"}
