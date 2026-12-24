# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""The map of the findings in report.html (phase-44/02)."""

from __future__ import annotations

import re

from skewgate.report.html import render_html
from skewgate.report.model import Finding, Report, Severity


def _f(rule: str, subject: str, layer: str | None, x: float | None, y: float | None, **more: object) -> Finding:
    data: dict[str, object] = {"rule_id": rule, "subject": subject, "layer": layer, "x": x, "y": y}
    data |= {"tier": 1, "severity": Severity.ERROR, "source": "s", "message": "m"}
    return Finding.model_validate(data | more)


FOUND = (
    _f("t1.skew", "A<1>", "B.Cu", 20.0, 30.0, measured=12.5, unit="ps"),
    _f("t2.impedance", "B", "In10.Cu", 40.0, 35.0, severity=Severity.WARNING),
    _f("t2.impedance", "C", "In2.Cu", 21.0, 31.0, severity=Severity.WARNING),
    _f("t1.delay", "D", None, None, None),
    _f("kicad.clearance", "E", "F.Cu", 90.0, 90.0),
)


def _page(*found: Finding, extent: tuple[float, float, float, float] | None = (0.0, 0.0, 100.0, 80.0)) -> str:
    return render_html(Report(board="b", tool_version="0", tiers=(1,), findings=found, extent=extent))


def test_one_mark_per_placed_finding_that_links_to_its_row() -> None:
    page = _page(*FOUND)
    names = re.findall(r"<figcaption>([^:<]+):", page)
    assert names == ["the part of the board shown", "In2.Cu", "In10.Cu", "B.Cu"]  # top to bottom, KiCad's DRC not drawn
    marks = re.findall(r'<a href="#(f\d+)" class="(\w+)"><title>([^<]+)</title>', page)
    assert sorted(m[2] for m in marks) == [
        "error t1.skew A&lt;1&gt; 12.5 ps",
        "warning t2.impedance B",
        "warning t2.impedance C",
    ]
    for row, severity, title in marks:
        line = next(ln for ln in page.splitlines() if ln.startswith(f'<tr id="{row}">'))
        assert severity in line and title.split()[2] in line
    assert "1 finding without a place. Not drawn: 1 of KiCad's DRC." in page
    assert "x 18.0 to 42.0, y 28.0 to 37.0 mm" in page  # 2 mm around the findings
    assert "<script" not in page and "http" not in page


def test_no_map_without_places() -> None:
    for page in (_page(), _page(FOUND[3], FOUND[4]), _page(*FOUND, extent=None)):
        assert "<svg" not in page
