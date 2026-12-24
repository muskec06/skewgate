# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Findings summed up by cause (phase-42/03, D-201)."""

from __future__ import annotations

from typing import Literal

from skewgate.report.causes import causes
from skewgate.report.model import Change, Finding, Report, Severity
from skewgate.report.write import MAX_LINES, summary

Action = Literal["lengthen", "shorten", "width", "move away"]


def _f(
    rule: str, subject: str, group: str | None = None, change: tuple[Action, float] | None = None, **more: object
) -> Finding:
    data: dict[str, object] = {"rule_id": rule, "subject": subject, "group": group, "tier": 1, "source": "s"}
    data |= {"severity": Severity.ERROR, "message": "m"}
    if change:
        data["change"] = Change(action=change[0], mm=change[1])
    return Finding.model_validate(data | more)


def test_one_line_per_cause() -> None:
    found = (
        _f("kicad.clearance", "x"),
        *(_f("t1.skew", f"A{i}", "ADDR", ("lengthen", 1.0 + i)) for i in range(3)),
        _f("t1.skew", "A9", "ADDR", ("shorten", 0.4)),
        _f("t1.skew", "D0", "DQ", ("shorten", 2.5)),
        _f("t1.clock_lag", "DQS0_P", "DQS0", ("shorten", 2.0)),
        _f("t1.clock_lag", "DQS1_P", "DQS1", ("shorten", 3.0)),
        _f("t2.reference_plane", "D1", "DDR", measured=0.5, unit="mm"),
        _f("t2.reference_plane", "D2", "DDR", measured=3.25, unit="mm"),
        *(
            _f("t2.impedance", f"D{i} {la}", "se", ("width", w), layer=la, severity=Severity.WARNING)
            for i, (la, w) in enumerate((("F.Cu", 0.47), ("F.Cu", 0.4701), ("In1.Cu", 0.2051)))
        ),
    )
    assert [f"{c.severity.value} {c.text()}" for c in causes(found)] == [
        "error t1.skew ADDR: 4 findings, 3 to lengthen by 1.00 to 3.00 mm, 1 to shorten by 0.40 mm",
        "error t1.clock_lag: 2 findings in 2 groups, to shorten by 2.00 to 3.00 mm",
        "error t2.reference_plane DDR: 2 findings, measured 0.5 to 3.25 mm",
        "error t1.skew DQ: 1 finding, to shorten by 2.50 mm",
        "warning t2.impedance se: 3 findings, target met at width 0.470 mm on F.Cu, 0.205 mm on In1.Cu",
        "error kicad.clearance: 1 finding",
    ]
    assert causes(tuple(reversed(found)))[0].rule_id == "t1.skew"
    assert sum(len(c.findings) for c in causes(found)) == len(found)  # each finding once
    assert causes(()) == []


def test_a_long_summary_still_says_what_was_not_checked() -> None:
    """Gate 20 (phase-42/04): the causes had pushed the block off the end."""
    found = tuple(_f(f"t9.rule{i}", "N", f"G{i}") for i in range(20))
    notes = tuple(f"note {i}" for i in range(20))
    gaps = tuple(f"gap {i}" for i in range(20))
    report = Report(board="b", tool_version="0", tiers=(1,), findings=found, notes=notes, not_checked=gaps)
    lines = summary(report).splitlines()
    assert len(lines) == MAX_LINES
    assert lines[-10].startswith("... ") and lines[-10].endswith(" more lines in findings.json")
    assert lines[-9].startswith("not checked") and lines[-1] == "  ... 13 more in findings.json"
