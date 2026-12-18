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
    gaps = tuple(g for g in report.not_checked if not g.startswith("kicad.drc"))
    return report.model_copy(update={"constraints": "bus.yaml", "checks": checks, "not_checked": gaps})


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
    assert "not sign-off" in text and "<h2>Not checked</h2>" not in text
    gaps = Report(board="b", tool_version="0", tiers=(1,), not_checked=("tiers not run: 2, 3", "a < b"))
    text = render_html(gaps)
    assert "<h2>Not checked</h2>" in text and "<li>tiers not run: 2, 3</li>" in text and "a &lt; b" in text


def test_cli_html(tmp_path: Path) -> None:
    board = DATA / "four_layer.kicad_pcb"
    out = tmp_path / "r" / "report.html"
    res = CliRunner().invoke(app, ["check", str(board), "--out", str(tmp_path / "o"), "--html", str(out)])
    assert res.exit_code in (0, 1), res.output
    assert out.read_text().startswith("<!DOCTYPE html>")


TRIAGE = {("t1.skew", "DQ7"): "true", ("t1.skew", "DQ9"): "true"}


def _earlier() -> Report:
    """The same run without the DQ7 finding and with one finding the new run no longer has."""
    report = _report()
    gone = Finding(rule_id="t1.skew", tier=1, severity=Severity.ERROR, subject="DQ3", source="s", message="m")
    kept = tuple(f for f in report.findings if f.subject != "DQ7")
    return report.model_copy(update={"findings": (*kept, gone)})


def test_golden_with_baseline() -> None:
    text = render_html(_report(), triage=TRIAGE)
    assert text == (DATA / "golden" / "bus_skewed_baseline.html").read_text()
    assert "<th>verdict</th>" in text and "missed: t1.skew DQ9" in text and "FAIL (1 problem(s))" in text


def test_golden_with_previous() -> None:
    text = render_html(_report(), previous=_earlier())
    assert text == (DATA / "golden" / "bus_skewed_previous.html").read_text()
    assert '<span class="new">new</span>' in text and "gone: t1.skew DQ3" in text
    assert "1 new, 1 gone, 0 changed" in text


def test_cli_html_baseline_and_previous(tmp_path: Path) -> None:
    board = tmp_path / "bus_skewed.kicad_pcb"
    FIXTURES["bus_skewed"]().write(board)
    first = tmp_path / "a"
    args = ["check", str(board), "--constraints", str(BUS)]
    assert CliRunner().invoke(app, [*args, "--out", str(first)]).exit_code in (0, 1)
    triage = tmp_path / "triage.yaml"
    triage.write_text("findings:\n- {rule: t1.skew, subject: DQ7, verdict: true}\n")
    html = tmp_path / "report.html"
    more = ["--out", str(tmp_path / "b"), "--html", str(html), "--baseline", str(triage)]
    res = CliRunner().invoke(app, [*args, *more, "--previous", str(first / "findings.json")])
    assert res.exit_code in (0, 1), res.output
    text = html.read_text()
    assert "<th>verdict</th><th>change</th>" in text and "0 new, 0 gone" in text
    bad = CliRunner().invoke(app, [*args, *more, "--previous", str(tmp_path / "nope.json")])
    assert bad.exit_code == 2
