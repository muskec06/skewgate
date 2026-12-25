# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-56/01 (D-248): the report starts with skewgate's findings; KiCad's DRC is counted apart."""

from __future__ import annotations

import pytest

from skewgate.report.causes import capped, headline
from skewgate.report.html import render_html
from skewgate.report.model import Finding, Report, Severity
from skewgate.report.write import summary

E, W, INFO = Severity.ERROR, Severity.WARNING, Severity.INFO


def _finding(rule: str, severity: Severity, subject: str = "N", measured: float = 2.0) -> Finding:
    place = {"subject": subject, "measured": measured, "limit": 1.0, "unit": "mm"}
    return Finding.model_validate(
        {"rule_id": rule, "tier": 2, "severity": severity, "source": "s", "message": "m"} | place
    )


def _report(*findings: Finding) -> Report:
    return Report(board="b.kicad_pcb", tool_version="0", tiers=(1, 2), findings=findings)


def _drc(rule: str, n: int, severity: Severity = E) -> list[Finding]:
    return [_finding(f"kicad.{rule}", severity, f"K{i}", 100.0) for i in range(n)]


def test_kicad_is_counted_apart() -> None:
    report = _report(_finding("t1.skew", E), _finding("t2.impedance", W), *_drc("clearance", 3), *_drc("silk", 2, W))
    lines = summary(report).splitlines()
    k = lines.index("findings: 1 error, 1 warning, 0 info")
    assert lines[k + 1] == "KiCad's own DRC: 3 error, 2 warning, 0 info"
    page = render_html(report)
    assert '<li>findings: <span class="error">1 error</span>' in page
    assert "KiCad&#x27;s own DRC" in page and page.index("<h3>t2.impedance") < page.index("<h3>kicad.clearance")
    assert sum(report.counts().values()) == 7 and report.exit_code() == 1


def test_no_line_for_kicad_without_its_findings() -> None:
    assert [who for who, _ in headline([_finding("t1.skew", E)])] == ["findings"]
    assert headline([]) == [("findings", {E: "0", W: "0", INFO: "0"})]


@pytest.mark.parametrize(
    ("rule", "n", "more"),
    [
        ("clearance", 498, False),
        ("clearance", 499, True),
        ("unconnected_items", 199, False),
        ("text_height", 199, True),
    ],
)
def test_a_count_at_kicads_limit_is_no_count(rule: str, n: int, more: bool) -> None:
    assert capped(f"kicad.{rule}", n) == more
    report = _report(*_drc(rule, n), *_drc("hole", 2, W))
    text = summary(report)
    shown = f"{n} or more" if more else str(n)
    assert f"KiCad's own DRC: {shown} error, 2 warning, 0 info" in text
    assert f"error kicad.{rule}: {shown} findings" in text
    assert f"<h3>kicad.{rule} ({shown} error)</h3>" in render_html(report)


def test_own_counts_have_no_limit() -> None:
    report = _report(*(_finding("t1.skew", E, f"N{i}") for i in range(600)))
    assert "findings: 600 error" in summary(report) and "or more" not in summary(report)


def test_worst_starts_with_own_findings() -> None:
    lines = summary(_report(*_drc("clearance", 9), _finding("t2.impedance", W))).splitlines()
    worst = lines[lines.index("worst:") + 1 :]
    assert "t2.impedance" in worst[0] and all("kicad.clearance" in x for x in worst[1:5])
