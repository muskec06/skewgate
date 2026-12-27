# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tests for the KiCad board reader."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.board import BoardFormatError, load_board
from skewgate.board.delay import StackupDelays
from skewgate.board.model import Board, Segment
from skewgate.cli import app
from tests.fixtures.builder import BoardBuilder

DATA = Path(__file__).parent / "data"
BOARD = DATA / "four_layer.kicad_pcb"


@pytest.fixture(scope="module")
def board() -> Board:
    return load_board(BOARD)


def test_layers_and_stackup(board: Board) -> None:
    assert board.version == 20241229
    assert board.copper_layers == ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
    assert board.stackup is not None
    names = [la.name for la in board.stackup.layers]
    assert names[:3] == ["F.SilkS", "F.Cu", "dielectric 1"]
    core = board.stackup.layers[4]
    assert (core.type, core.thickness, core.epsilon_r, core.loss_tangent) == ("core", 1.065, 4.6, 0.02)
    assert board.stackup.thickness == pytest.approx(1.5908)


def test_nets_and_classes(board: Board) -> None:
    assert [n.name for n in board.nets] == ["GND", "DDR_DQ0", "DDR_CK_P", "DDR_CK_N"]
    assert {n.name: n.netclass for n in board.nets}["DDR_CK_P"] == "DDR"
    assert {n.name: n.netclass for n in board.nets}["GND"] == "Default"
    ddr = {c.name: c for c in board.net_classes}["DDR"]
    assert ddr.track_width == 0.127 and ddr.diff_pair_gap == 0.15


def test_tracks_vias_zones(board: Board) -> None:
    assert len(board.segments) == 4 and len(board.arcs) == 1
    seg = board.segments[0]
    assert (seg.start.x, seg.end.x, seg.width, seg.layer, seg.net) == (10, 20, 0.127, "F.Cu", "DDR_DQ0")
    assert board.arcs[0].mid.x == pytest.approx(21.4142)
    blind = board.vias[1]
    assert blind.via_type == "blind" and blind.layers == ("In2.Cu", "B.Cu") and blind.drill == 0.2
    assert board.vias[0].via_type == "blind" and board.vias[2].via_type == "through"
    zone = board.zones[0]
    assert zone.net == "GND" and zone.layers == ("In1.Cu",) and len(zone.outline) == 4


def test_pads(board: Board) -> None:
    pads = {(p.refdes, p.pin): p for p in board.pads}
    assert len(pads) == 6
    a1 = pads[("U1", "A1")]
    # Footprint at (10, 20) rotated 90 deg: local (1, 0) moves to (10, 19).
    assert (a1.position.x, a1.position.y) == pytest.approx((10, 19))
    assert a1.die_length == 1.25 and a1.pin_function == "IO_L1P_T0_34" and a1.net == "DDR_DQ0"
    assert pads[("U1", "A2")].position.x == pytest.approx(11)
    j1 = pads[("J1", "2")]
    assert j1.layers[:4] == ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu") and j1.drill == 1.0
    assert j1.kind == "thru_hole" and j1.position.x == pytest.approx(42.54)


def test_net_by_name_without_table(tmp_path: Path) -> None:
    text = BOARD.read_text().replace('(net 0 "")', "").replace("(net 2)", '(net "DDR_DQ0")')
    for code, name in [(1, "GND"), (2, "DDR_DQ0"), (3, "DDR_CK_P"), (4, "DDR_CK_N")]:
        text = text.replace(f'(net {code} "{name}")\n', "").replace(f'(net {code} "{name}")', f'(net "{name}")')
    path = tmp_path / "named.kicad_pcb"
    path.write_text(text)
    b = load_board(path)
    assert b.segments[0].net == "DDR_DQ0"
    assert "GND" in [n.name for n in b.nets]
    assert all(n.netclass is None for n in b.nets)  # no .kicad_pro next to it


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("(kicad_pcb (version 20210228))", "kicad-cli pcb upgrade"),
        ("(kicad_pcb (generator x))", "version"),
        ("(kicad_sch (version 20241229))", "not a KiCad board"),
        ("(kicad_pcb (version 2024", "s-expression"),
    ],
)
def test_bad_files(tmp_path: Path, text: str, message: str) -> None:
    path = tmp_path / "bad.kicad_pcb"
    path.write_text(text)
    with pytest.raises(BoardFormatError, match=message):
        load_board(path)


def test_info_command() -> None:
    result = CliRunner().invoke(app, ["info", str(BOARD)])
    assert result.exit_code == 0
    assert "layers: 4 copper" in result.output
    assert "pads: 6 on 2 footprints" in result.output
    assert "zones: 1" in result.output


@pytest.mark.parametrize(
    ("keyword", "span", "kind"),
    [
        ("blind", ("F.Cu", "In2.Cu"), "blind"),
        ("blind", ("In2.Cu", "B.Cu"), "blind"),
        ("blind", ("In1.Cu", "In4.Cu"), "buried"),  # KiCad 9 writes buried vias as blind
        ("buried", ("In1.Cu", "In4.Cu"), "buried"),
        ("micro", ("F.Cu", "In1.Cu"), "micro"),
        ("through", ("F.Cu", "B.Cu"), "through"),
        ("blind", ("F.Cu", "B.Cu"), "through"),  # one such via on artix-dc-scm
    ],
)
def test_via_kind_from_span(keyword: str, span: tuple[str, str], kind: str) -> None:
    from skewgate.board.load import _via_kind  # pyright: ignore[reportPrivateUsage]

    assert _via_kind(keyword, span) == kind


def test_dielectric_of_several_sheets(tmp_path: Path) -> None:
    """KiCad writes a second prepreg sheet inside the layer, after `addsublayer` (phase-57/03, D-253)."""
    text = BoardBuilder().text()
    row = next(line for line in text.splitlines() if '"dielectric 2"' in line)
    more = '(thickness 0.1) (material "1080") (epsilon_r 3.9) (loss_tangent 0.02)'
    path = tmp_path / "b.kicad_pcb"

    def between(addition: str) -> tuple[float | None, tuple[float, float] | None, list[str]]:
        path.write_text(text.replace(row, row[:-1] + addition + ")"), encoding="utf-8")
        board = load_board(path)
        assert board.stackup is not None
        delays, names = StackupDelays(board), [la.name for la in board.stackup.layers if la.name[0] == "d"]
        return delays.via_length("In1.Cu", "In2.Cu"), delays.dielectric_between("In1.Cu", "In2.Cu"), names

    length, one, _ = between("")
    assert length is not None and one is not None
    longer, two, names = between(" addsublayer " + more)
    assert longer == pytest.approx(length + 0.1) and names[1:3] == ["dielectric 2", "dielectric 2 (2)"]
    assert two == pytest.approx((one[0] + 0.1, (one[0] * one[1] + 0.1 * 3.9) / (one[0] + 0.1)))
    # a sheet without eps_r: the height is known, the dielectric is not
    height, unknown, _ = between(" addsublayer (thickness 0.1)")
    assert height == longer and unknown is None


def test_graphics_off_copper_are_left_out_unread(tmp_path: Path) -> None:
    """They go before the file is parsed; what lies on copper, and every text, stays (phase-69/02)."""

    def line(layer: str, more: str = "") -> str:
        return f'(fp_line (start 0 0) (end 1 0) (stroke (width 0.1) (type solid)) (layer "{layer}"){more})'

    poly = '(gr_poly (pts (xy 0 0) (xy 1 0) (xy 1 1)) (stroke (width 0) (type solid)) (fill yes) (layer "{}") {})'
    head = """(kicad_pcb (version 20241229) (generator "x") (net 0 "") (net 1 "N")
      (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user) (25 "Edge.Cuts" user))"""
    word = r'"(fp_line (start 0 0) (end 1 0) (layer \"F.SilkS\"))"'
    pad = '(pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu") (net 1 "N"))'
    foot = '(footprint "L:P" (layer "F.Cu") (at 0 0) (property "Reference" "R1") (property "Value" {}) {} {})'

    def board(*graphics: str, polys: str = "") -> Board:
        path = tmp_path / "b.kicad_pcb"
        path.write_text(head + foot.format(word, " ".join(graphics), pad) + polys + ")")
        return load_board(path)

    silk = [line("F.SilkS"), line("F.SilkS", '\n (uuid "1-2")'), line("Edge.Cuts", " (locked yes)")]
    copper = [line("F.Cu"), line("B.Cu", " (tstamp 1)")]
    full = board(*silk, *copper, polys=poly.format("F.SilkS", "") + poly.format("F.Cu", '(net 1 "N")'))
    assert full == board(*copper, polys=poly.format("F.Cu", '(net 1 "N")'))
    assert [d.copper.layer for d in full.drawings if isinstance(d.copper, Segment)] == ["F.Cu", "B.Cu"]
    assert [z.layers for z in full.zones] == [("F.Cu",)]
    assert full.footprints[0].value == word[1:-1].replace("\\", "") and len(full.pads) == 1
