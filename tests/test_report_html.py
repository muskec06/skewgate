# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""HTML report (D-050): golden file, escaping, self-contained, CLI option."""

from pathlib import Path

from typer.testing import CliRunner

from skewgate.cli import app
from skewgate.pipeline import run_board
from skewgate.report import Finding, Report, Severity
from skewgate.report.html import render_html
from tests.fixtures.boards import FIXTURES

DATA = Path(__file__).parent / "data"
BUS = Path(__file__).parent / "fixtures" / "constraints" / "bus.yaml"


def _report() -> Report:
    report = run_board(FIXTURES["bus_skewed"]().build(), "bus_skewed.kicad_pcb", 2, BUS)
    # path-independent golden; kicad.drc depends on kicad-cli being installed
    checks = tuple(c for c in report.checks if c.rule_id != "kicad.drc")
    return report.model_copy(update={"constraints": "bus.yaml", "checks": checks})


def test_golden() -> None:
    text = render_html(_report())
    assert text == (DATA / "golden" / "bus_skewed.html").read_text()
    assert text == render_html(_report())  # deterministic


def test_self_contained_and_escaped() -> None:
    bad = Finding(
        rule_id="t1.skew",
        tier=1,
        severity=Severity.ERROR,
        subject="<script>alert(1)</script>",
        source="doc & rev",
        message='"quoted" <b>',
        measured=1.5,
        limit=1.0,
        unit="ps",
    )
    text = render_html(Report(board="b<1>.kicad_pcb", tool_version="0", tiers=(1,), findings=(bad,)))
    assert "<script>" not in text and "&lt;script&gt;" in text and "doc &amp; rev" in text
    assert "http://" not in text and "https://" not in text and "<link" not in text
    assert "not sign-off" in text and "Tiers not run: 2, 3." in text


def test_cli_html(tmp_path: Path) -> None:
    board = DATA / "four_layer.kicad_pcb"
    out = tmp_path / "r" / "report.html"
    res = CliRunner().invoke(app, ["check", str(board), "--out", str(tmp_path / "o"), "--html", str(out)])
    assert res.exit_code in (0, 1), res.output
    assert out.read_text().startswith("<!DOCTYPE html>")
