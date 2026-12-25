# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Reports give places as the board file has them; findings.json keeps the model's (phase-61/01, D-266)."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.model import FileAxes
from skewgate.report import summary
from skewgate.report.html import render_html
from skewgate.report.model import Finding, Report, Severity
from skewgate.report.names import area, place
from skewgate.report.write import to_json

IPC = Path(__file__).parent / "data" / "four_layer.xml"
MM, INCH, MIL = (FileAxes(unit=u, mm_per_unit=k) for u, k in (("mm", 1), ("in", 25.4), ("mil", 0.0254)))


def _report(axes: FileAxes | None) -> Report:
    f = Finding(
        rule_id="t2.via_stub",
        tier=2,
        severity=Severity.ERROR,
        subject="DQ0",
        x=50.8,
        y=-25.4,
        layer="F.Cu",
        measured=2,
        limit=1,
        unit="mm",
        source="test",
        message="m",
    )
    note = "longest 1.2 mm on DQ0 at 50.8/-25.4 and 3 more nets"
    return Report(
        board="b", tool_version="0", tiers=(1, 2), findings=(f,), notes=(note,), file_axes=axes, extent=(0, -50, 99, 0)
    )


@pytest.mark.parametrize(
    ("axes", "finding", "note"),
    [
        (None, "(50.8, -25.4", "at 50.8/-25.4 and"),
        (MM, "(50.8, 25.4", "at 50.8/25.4 and"),
        (INCH, "(2, 1 in", "at 2.000/1.000 in and"),
        (MIL, "(2000, 1000 mil", "at 2000/1000 mil and"),
    ],
)
def test_all_reports_use_the_file(axes: FileAxes | None, finding: str, note: str) -> None:
    report = _report(axes)
    text, page, data = summary(report), render_html(report), to_json(report)
    assert f"{finding}, F.Cu)" in text and note in text
    assert f"{finding}) F.Cu" in page and note in page
    line = f"places: in the coordinates of the file, y pointing up, {axes.unit}" if axes else "places: "
    assert (line in text, line in page) == ((True, True) if axes else (False, False))
    assert '"y": -25.4' in data and ("file_axes" in data) == (axes is not None)
    assert Report.model_validate_json(data) == report


def test_the_map_says_which_part_it_shows() -> None:
    assert area(_report(None), (1, -9, 5, -2)) == "x 1.0 to 5.0, y -9.0 to -2.0 mm"
    assert area(_report(MM), (1, -9, 5, 0)) == "x 1.0 to 5.0, y 0.0 to 9.0 mm"
    assert "x 1.000 to 2.000, y 1.000 to 3.000 in" in area(_report(INCH), (25.4, -76.2, 50.8, -25.4))


@pytest.mark.parametrize("scale", [1.0, 25.4])
def test_a_pad_lies_where_the_file_has_it(tmp_path: Path, scale: float) -> None:
    text = IPC.read_text()
    if scale != 1:  # the same numbers, called inches
        text = re.sub(r'units="MILLIMETER"', 'units="INCH"', text)
    path = tmp_path / "b.xml"
    path.write_text(text)
    board = load_board(path)
    axes = board.file_axes
    assert axes is not None and (axes.unit, axes.mm_per_unit) == (("mm", 1) if scale == 1 else ("in", 25.4))
    report = _report(axes)
    there = {
        tuple(f"{float(e.get(k, '0')):g}" for k in ("x", "y"))
        for e in ET.fromstring(text).iter()
        if e.tag.endswith("Location")
    }
    for pad in board.pads:
        shown = place(report, pad.position.x, pad.position.y).removesuffix(" in").split(", ")
        assert tuple(shown) in there


def test_kicad_boards_have_the_axes_of_the_model() -> None:
    assert load_board(IPC.with_suffix(".kicad_pcb")).file_axes is None
