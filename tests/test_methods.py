# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-20/02: every finding says how its value was measured (D-111)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from skewgate.board import kicad_drc
from skewgate.pipeline import run_board, run_pipeline
from skewgate.report import methods
from skewgate.report.diff import diff_reports
from skewgate.report.html import render_html
from skewgate.report.write import describe
from tests.fixtures.boards import FIXTURES

ROOT = Path(__file__).resolve().parent.parent
HDI = ROOT / "boards" / "hdi-fixture"
BUS = ROOT / "tests" / "fixtures" / "constraints" / "bus.yaml"


def _finding_calls() -> list[tuple[str, int, ast.Call]]:
    out: list[tuple[str, int, ast.Call]] = []
    for path in sorted((ROOT / "skewgate" / "checks").rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Finding":
                out.append((path.name, node.lineno, node))
    return out


def test_every_finding_call_sets_a_known_method() -> None:
    calls = _finding_calls()
    assert len(calls) >= 16
    known = {name for name, value in vars(methods).items() if isinstance(value, str) and value in methods.METHODS}
    for name, line, call in calls:
        kw = {k.arg: k.value for k in call.keywords}
        assert "method" in kw, f"{name}:{line} has no method="
        value = kw["method"]
        for v in (value.body, value.orelse) if isinstance(value, ast.IfExp) else (value,):  # a if x else b: both
            assert isinstance(v, ast.Attribute) and v.attr in known, f"{name}:{line}"


def test_vocabulary_is_documented() -> None:
    text = (ROOT / "docs" / "rules.md").read_text()
    for method, description in methods.METHODS.items():
        assert f"| {method} | {description} |" in text, method


def test_findings_carry_methods(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    report = run_pipeline(HDI / "hdi-fixture.kicad_pcb", 3, HDI / "constraints.yaml")
    assert report.findings and all(f.method in methods.METHODS for f in report.findings)
    by_rule = {f.rule_id: f.method for f in report.findings}
    assert by_rule["t1.skew"] == methods.ROUTED_DELAY
    assert by_rule["t2.via_stub"] == methods.VIA_STUB
    worst = next(f for f in report.findings if f.rule_id == "t1.skew")
    assert f"({methods.ROUTED_DELAY})" in describe(worst, report)
    html = render_html(report)
    assert "<th>method</th>" in html and "<h2>Measurement methods</h2>" in html


def test_diff_ignores_method(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    new = run_board(FIXTURES["bus_skewed"]().build(), "bus.kicad_pcb", 1, BUS)
    old = new.model_copy(update={"findings": tuple(f.model_copy(update={"method": None}) for f in new.findings)})
    d = diff_reports(old, new)
    assert d.counts()["same"] == len(new.findings) and not d.new and not d.gone and not d.changed
