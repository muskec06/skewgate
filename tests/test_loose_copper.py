# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper without a net that joins two nets (phase-67/03, D-285)."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.model import Board, Drawing, Point, Segment
from skewgate.checks.t1.short import short
from skewgate.constraints import Constraints
from skewgate.report.model import Finding
from tests.fixtures.builder import BoardBuilder


def _two() -> BoardBuilder:
    """Tracks of A at y = 0 and of B at y = 1, each between two pads."""
    b = BoardBuilder().net("A", "B")
    for net, y in (("A", 0.0), ("B", 1.0)):
        b.track(net, [(0, y), (10, y)], width=0.2)
        b.pad(f"U{net}", "1", net, (0, y)).pad(f"V{net}", "1", net, (10, y))
    return b


def _load(tmp_path: Path, builder: BoardBuilder, *extra: str) -> Board:
    path = builder.write(tmp_path / "loose.kicad_pcb")
    path.write_text(path.read_text().rstrip()[:-1] + "\n".join(extra) + "\n)\n")
    return load_board(path)


def _found(board: Board) -> tuple[Finding, ...]:
    return tuple(short(board, Constraints()).findings)


def _line(a: tuple[float, float], b: tuple[float, float], layer: str = "F.Cu", kind: str = "segment") -> str:
    return f'({kind} (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (width 0.2) (layer "{layer}") (net 0))'


def _part(ref: str, *body: str, at: str = "5 0.5") -> str:
    name = f'(property "Reference" "{ref}" (at 0 0 0) (layer "F.SilkS"))'
    return f'(footprint "x:Y" (layer "F.Cu") (at {at}) {name} {" ".join(body)})'


@pytest.mark.parametrize("kind", ["segment", "gr_line"])
def test_a_line_across_two_nets(tmp_path: Path, kind: str) -> None:
    (f,) = _found(_load(tmp_path, _two(), _line((5, 0), (5, 1), kind=kind)))
    assert (f.subject, f.severity.value, f.layer) == ("A", "error", "F.Cu") and f.x == 5.0
    assert (
        f.message
        == "copper without a net (track) on F.Cu joins track of A and track of B, by 0.200 mm; the nets are shorted"
    )


def test_one_net_or_none_is_harmless(tmp_path: Path) -> None:
    assert not _found(_load(tmp_path, _two(), _line((5, 0), (5, 0.7)), _line((6, 0.3), (6, 0.7))))
    assert not _found(_load(tmp_path, _two(), _line((5, 0), (5, 1), "B.Cu")))


def test_a_chain_through_a_via(tmp_path: Path) -> None:
    """Up to the via on the front, on along the back, and up again at a pad without a net."""
    via = '(via (at 5 0.5) (size 0.3) (drill 0.1) (layers "F.Cu" "B.Cu") (net 0))'
    hole = '(pad "1" thru_hole circle (at 0 0) (size 0.4 0.4) (drill 0.2) (layers "*.Cu"))'
    chain = [_line((5, 0), (5, 0.5)), via, _line((5, 0.5), (7, 1), "B.Cu"), _part("J1", hole, at="7 1")]
    (f,) = _found(_load(tmp_path, _two(), *chain))
    assert f.subject == "A" and "joins track of A and track of B" in f.message
    for left_out in range(len(chain)):
        assert not _found(_load(tmp_path, _two(), *(c for k, c in enumerate(chain) if k != left_out)))


def test_three_nets_give_two_findings(tmp_path: Path) -> None:
    b = (
        _two()
        .net("C")
        .track("C", [(0, 2), (10, 2)], width=0.2)
        .pad("UC", "1", "C", (0, 2))
        .pad("VC", "1", "C", (10, 2))
    )
    b.pad("WB", "1", "B", (3, 1))
    found = _found(_load(tmp_path, b, _line((5, 0), (5, 2))))
    assert [re.findall(r"(?:track|pad \S+) of (\w)", f.message) for f in found] == [["A", "B"], ["B", "C"]]


def test_a_hole_without_copper(tmp_path: Path) -> None:
    hole = '(pad "" np_thru_hole circle (at 0 0) (size {0} {0}) (drill 1.4) (layers "*.Cu" "*.Mask"))'
    assert not _found(_load(tmp_path, _two(), _part("H1", hole.format(1.4))))
    (f,) = _found(_load(tmp_path, _two(), _part("H1", hole.format(1.6))))
    assert "(pad H1.)" in f.message


PADS = (
    '(pad "1" smd rect (at 0 -0.5) (size 0.4 0.4) (layers "F.Cu") (net 1 "A"))'
    ' (pad "2" smd rect (at 0 0.5) (size 0.4 0.4) (layers "F.Cu") (net 2 "B"))'
)
BAR = '(fp_poly (pts (xy -0.1 -0.5) (xy 0.1 -0.5) (xy 0.1 0.5) (xy -0.1 0.5)) (layer "F.Cu") (width 0) (fill solid))'


def test_a_closed_jumper_is_a_warning(tmp_path: Path) -> None:
    (f,) = _found(_load(tmp_path, _two(), _part("JP1", PADS, BAR)))
    assert f.severity.value == "warning" and "(area of JP1)" in f.message
    assert f.message.endswith("JP1 joins its own pads with it: meant for a closed solder jumper or an antenna")
    tie = '(net_tie_pad_groups "1,2")'
    assert not _found(_load(tmp_path, _two(), _part("JP1", tie, PADS, BAR)))
    (f,) = _found(
        _load(tmp_path, _two(), _part("JP1", PADS, BAR, BAR.replace("-0.1", "-0.2").replace(" 0.1", " -0.15")))
    )
    assert "(area of JP1)" in f.message  # two bars side by side: one jumper
    # drawn by hand between the pads, or by a part that has no pads of these nets
    (f,) = _found(_load(tmp_path, _two(), _part("JP1", PADS), _line((5, 0), (5, 1), kind="gr_line")))
    assert f.severity.value == "error"
    (f,) = _found(_load(tmp_path, _two(), _part("LOGO", BAR)))
    assert f.severity.value == "error"


def test_the_drawing_turns_with_its_part(tmp_path: Path) -> None:
    """A bar along x in a footprint that is turned by 90 degrees runs along y on the board."""
    bar = '(fp_line (start -0.5 0) (end 0.5 0) (layer "F.Cu") (stroke (width 0.2) (type solid)))'
    assert not _found(_load(tmp_path, _two(), _part("X1", bar)))
    board = _load(tmp_path, _two(), _part("X1", bar, at="5 0.5 90"))
    assert [(d.part, d.copper.net) for d in board.drawings] == [("X1", None)]
    assert len(_found(board)) == 1


def test_drawn_pad_without_a_net(tmp_path: Path) -> None:
    pad = (
        '(pad "9" smd custom (at 0 -0.5) (size 0.2 0.2) (layers "F.Cu") (options (anchor rect)) (primitives'
        " (gr_poly (pts (xy -0.1 0) (xy 0.1 0) (xy 0.1 1) (xy -0.1 1)) (width 0) (fill yes))))"
    )
    (f,) = _found(_load(tmp_path, _two(), _part("U9", pad)))
    assert "joins track of A and track of B" in f.message and f.severity.value == "error"


def test_a_net_with_one_pad_alone(tmp_path: Path) -> None:
    b = BoardBuilder().net("A", "NC").track("A", [(0, 0), (10, 0)], width=0.2)
    b.pad("U1", "1", "A", (0, 0)).pad("U2", "1", "A", (10, 0)).pad("U3", "7", "NC", (5, 1))
    (f,) = _found(_load(tmp_path, b, _line((5, 0), (5, 1))))
    assert f.severity.value == "warning" and "NC has one pad only" in f.message


def test_a_file_that_does_not_mark_net_ties(tmp_path: Path) -> None:
    """IPC-2581 names no part for a drawing: a shape between two pads of one part is taken as meant, and named."""
    board = _load(tmp_path, _two(), _part("NT1", PADS, BAR)).model_copy(update={"marks_net_ties": False})
    nameless = tuple(Drawing(copper=d.copper) for d in board.drawings)
    result = short(board.model_copy(update={"drawings": nameless}), Constraints())
    assert not result.findings
    assert (
        result.note is not None
        and "1 pair(s) of nets joined between pads of one part, taken as meant: NT1" in result.note
    )
    line = Segment(start=Point(x=2, y=0), end=Point(x=2, y=1), width=0.1, layer="F.Cu", net=None)
    (f,) = _found(board.model_copy(update={"drawings": (Drawing(copper=line),)}))
    assert f.severity.value == "error"


@pytest.mark.kicad
@pytest.mark.skipif(shutil.which("kicad-cli") is None, reason="kicad-cli not installed")
def test_as_kicad_exports_it(tmp_path: Path) -> None:
    """A drawn area across two nets, and a net tie, in the file and in kicad-cli's IPC-2581 export of it."""
    area = '(gr_poly (pts (xy 2 0) (xy 2.3 0) (xy 2.3 1) (xy 2 1)) (layer "F.Cu") (width 0) (fill solid))'
    tie = _part("NT1", '(net_tie_pad_groups "1,2")', PADS, BAR)
    for extra, places in (((area,), 1), ((tie,), 0)):
        board = _load(tmp_path, _two(), *extra)
        out = tmp_path / "loose.xml"
        command = ["kicad-cli", "pcb", "export", "ipc2581", "--units", "mm", "-o", str(out), str(board.source)]
        subprocess.run(command, check=True, capture_output=True)
        for b in (board, load_board(out)):
            assert [(f.subject, f.severity.value, f.x) for f in _found(b)] == [("A", "error", 2.15)] * places
