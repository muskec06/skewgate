# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-74/04a (D-310): what a board file does not hold is said at the head of the report, not judged."""

from __future__ import annotations

import json
from html import unescape
from pathlib import Path

import pytest

from skewgate.board.kicad_drc import parse_drc
from skewgate.board.model import Board
from skewgate.constraints.init import build
from skewgate.pipeline import run_board
from skewgate.report.causes import causes
from skewgate.report.html import render_html
from skewgate.report.model import Change, Finding, Report, Severity
from skewgate.report.write import summary
from tests.fixtures.builder import BoardBuilder

SRC = "source: {document: d, revision: r, section: s}"
YAML = f"""version: 1
layers: [{{name: In1.Cu, role: plane, nets: [GND], {SRC}}}]
groups: [{{name: G, nets: ["D*"], max_skew: 5 ps, reference: [GND], {SRC}}}]
impedance: [{{name: Z, target: 40 ohm, tolerance: 10 %, layers: [F.Cu], {SRC}}}]
"""


def _run(board: Board, tmp_path: Path, tier: int = 2) -> Report:
    path = tmp_path / "c.yaml"
    path.write_text(YAML)
    return run_board(board, "x", tier, path)


def _board(epsilon_r: float = 4.2, length: float = 20) -> Board:
    b = BoardBuilder(copper=4, epsilon_r=epsilon_r)
    for i in range(3):
        b.pad("U1", f"{i}", f"D{i}", (0, i)).pad("U2", f"{i}", f"D{i}", (length, i))
        b.track(f"D{i}", [(0, i), (length, i)])
    return b.zone("GND", "In1.Cu", [(-5, -5), (30, -5), (30, 10), (-5, 10)]).build()


def _missing(report: Report) -> list[str]:
    lines = summary(report).split("\n")
    at = [i for i, line in enumerate(lines) if line.startswith("MISSING: ")]
    assert at == [*range(4, 4 + len(at))]  # right after the counts
    assert all(m in unescape(render_html(report)) for m in report.missing_input)
    return [lines[i].split(":")[1].split()[0] for i in at]


def test_no_stackup(tmp_path: Path) -> None:
    board = _board().model_copy(update={"stackup": None})
    assert _missing(_run(board, tmp_path)) == ["t1.skew", "t2.impedance", "t2.reference_plane"]


@pytest.mark.parametrize(("epsilon_r", "severity"), [(4.5, Severity.INFO), (4.2, Severity.WARNING)])
def test_impedance_on_a_made_up_stackup(epsilon_r: float, severity: Severity, tmp_path: Path) -> None:
    """KiCad's own stackup: the value is listed, not judged."""
    report = _run(_board(epsilon_r), tmp_path)
    (found,) = [f for f in report.findings if f.rule_id == "t2.impedance"]
    assert found.severity == severity and ("nobody entered" in found.message) == (epsilon_r == 4.5)
    assert ("t2.impedance" in _missing(report)) == (epsilon_r == 4.5)


@pytest.mark.parametrize(("length", "severity"), [(1.9, Severity.INFO), (2.1, Severity.WARNING)])
def test_impedance_of_a_short_way(length: float, severity: Severity, tmp_path: Path) -> None:
    report = _run(_board(length=length), tmp_path)
    assert [f.severity for f in report.findings if f.rule_id == "t2.impedance"] == [severity]


def test_filled_zones_and_no_limits(tmp_path: Path) -> None:
    board = _board()
    full = board.model_copy(update={"zones": tuple(z.model_copy(update={"fills": ()}) for z in board.zones)})
    assert "t2.reference_plane" in _missing(_run(board, tmp_path))
    assert _missing(_run(full, tmp_path)) == []


@pytest.mark.parametrize(("end", "found"), [(0.2, []), (0.6, ["D0"])])
def test_a_track_inside_a_via(end: float, found: list[str], tmp_path: Path) -> None:
    b = BoardBuilder(copper=4).pad("U1", "1", "D0", (0, 0)).via("D0", (0, 0)).track("D0", [(0, 0), (end, 0)], "In1.Cu")
    report = _run(b.build(), tmp_path)
    assert [f.subject for f in report.findings if f.rule_id == "t2.layer_role"] == found


def test_excluded_violations() -> None:
    row = {"type": "clearance", "severity": "error", "description": "x", "items": []}
    report = parse_drc(json.dumps({"coordinate_units": "mm", "violations": [row, row | {"excluded": True}]}))
    assert len(report.violations) == 1 and report.excluded == 1


def test_init_asks_for_them() -> None:
    b = BoardBuilder(copper=4, epsilon_r=4.5)
    for i in range(8):
        b.pad("U1", f"{i}", f"DDR3_DQ{i}", (i, 0)).pad("U2", f"{i}", f"DDR3_DQ{i}", (i, 20))
        b.track(f"DDR3_DQ{i}", [(i, 0), (i, 20)])
    board = b.zone("GND", "In1.Cu", [(-5, -5), (30, -5), (30, 30), (-5, 30)]).build()
    notes = " ".join(build(board, "x.kicad_pcb", ("ddr3",)).notes)
    assert "KiCad fills in itself" in notes and "no zone is filled" in notes
    bare = " ".join(build(board.model_copy(update={"stackup": None}), "x.kicad_pcb", ("ddr3",)).notes)
    assert "the board has no stackup" in bare


@pytest.mark.parametrize(("family", "said"), [("kintex7", True), ("ecp5", False)])
@pytest.mark.parametrize("longer", [0.0, 5.0])
def test_package_delays(family: str, said: bool, longer: float, tmp_path: Path) -> None:
    """phase-74/04b (D-312): AMD's limits count the package; said once, with the way to get the delays."""
    b = BoardBuilder(copper=4)
    for i in range(3):
        end = 20 + longer * (i == 0)
        b.pad("U1", f"{i}", f"D{i}", (0, i)).pad("U2", f"{i}", f"D{i}", (end, i)).track(f"D{i}", [(0, i), (end, i)])
    board = b.build()
    path = tmp_path / "c.yaml"
    path.write_text(YAML + f"fpga: [{{name: F, refdes: U1, family: {family}, {SRC}}}]\n")
    said_lines = [m for m in run_board(board, "x", 1, path).missing_input if m.startswith("package delays of U1")]
    assert len(said_lines) == (said and longer > 0)
    assert not said_lines or "1 t1 finding(s)" in said_lines[0]


def test_findings_that_are_not_about_copper() -> None:
    rows = ["kicad.silk_overlap", "kicad.lib_footprint_issues", "kicad.clearance"]
    found = [Finding(rule_id=r, tier=2, severity=Severity.WARNING, subject="a", source="s", message="m") for r in rows]
    text = summary(Report(board="b", tool_version="0", tiers=(1, 2), findings=tuple(found)))
    assert "KiCad's own DRC: 2 of these on libraries, silkscreen and text" in text


def test_findings_a_hair_over_the_limit() -> None:
    found = [
        Finding(
            rule_id="t1.skew",
            tier=1,
            severity=Severity.ERROR,
            subject=f"D{mm}",
            source="s",
            message="m",
            group="G",
            change=Change(action="shorten", mm=mm),
        )
        for mm in (0.004, 0.09, 0.1, 2)
    ]
    (cause,) = causes(tuple(found))
    assert cause.text() == "t1.skew G: 4 findings, to shorten by 0.01 to 2.00 mm, 2 less than 0.1 mm over"
