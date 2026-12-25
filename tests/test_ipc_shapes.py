# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Shapes, angles and teardrops of an IPC-2581 file, and stackups nobody entered (phase-58/03, D-257)."""

import gc
from pathlib import Path

import pytest

from skewgate.board import BoardFormatError, load_board
from skewgate.board.model import Board, Stackup, StackupLayer
from skewgate.constraints import constraints_from_data
from skewgate.report.coverage import not_checked
from tests.fixtures.builder import BoardBuilder

IPC = Path(__file__).parent / "data" / "four_layer.xml"
TRIANGLE = (
    '<Polygon><PolyBegin x="0" y="0"/><PolyStepSegment x="2" y="0"/><PolyStepSegment x="0" y="1"/>'
    '<PolyStepSegment x="0" y="0"/>{}</Polygon>'
)
HOLLOW = '<FillDesc fillProperty="HOLLOW"/>'
PEN = '<LineDesc lineWidth="0.2" lineEnd="ROUND"/>'


def _board(tmp_path: Path, features: str, user: str = "", standard: str = "") -> Board:
    """four_layer.xml with more sets on its top layer."""
    text = IPC.read_text()
    text = text.replace("    </DictionaryStandard>", standard + "    </DictionaryStandard>", 1)
    text = text.replace(
        "  </Content>",
        f'<DictionaryUser units="MILLIMETER"><EntryUser id="S"><UserSpecial>{user}</UserSpecial></EntryUser>'
        "</DictionaryUser></Content>",
        1,
    )
    text = text.replace('<LayerFeature layerRef="TOP">', f'<LayerFeature layerRef="TOP">{features}', 1)
    path = tmp_path / "b.xml"
    path.write_text(text)
    return load_board(path)


def _placed(net: str = 'net="X"') -> str:
    return f'<Set {net}><Features><Location x="20" y="-5"/><UserPrimitiveRef id="S"/></Features></Set>'


def test_shapes_from_the_dictionary(tmp_path: Path) -> None:
    filled = f"<Contour>{TRIANGLE.format('')}</Contour>"
    outline = f"<Contour>{TRIANGLE.format(PEN + HOLLOW)}</Contour>"
    board = _board(tmp_path, _placed(), filled + outline)  # as KiCad writes a filled polygon with a pen
    (zone,) = [z for z in board.zones if z.net == "X"]
    assert [(p.x, p.y) for p in zone.outline] == [(20, 5), (22, 5), (20, 4)]  # y points down on the board
    assert zone.drawn and not zone.teardrop
    assert [s.width for s in board.segments if s.net == "X"] == [0.2, 0.2, 0.2]
    board = _board(tmp_path, _placed(""), filled)  # without a net: no part of a connection
    assert not [z for z in board.zones if z.drawn]


@pytest.mark.parametrize(
    ("shape", "corners", "size"),
    [
        ('<RectCenter width="3" height="1"/>', 4, (3, 1)),
        ('<RectRound width="3" height="1" radius="0.2"/>', 36, (3, 1)),
        ('<Circle diameter="2"/>', 36, (2, 2)),
        ('<Oval width="1" height="4"/>', 36, (1, 4)),
    ],
)
def test_primitives_by_their_corners(tmp_path: Path, shape: str, corners: int, size: tuple[float, float]) -> None:
    (zone,) = [z for z in _board(tmp_path, _placed(), shape).zones if z.net == "X"]
    xs, ys = [p.x for p in zone.outline], [p.y for p in zone.outline]
    assert len(zone.outline) == corners
    assert (max(xs) - min(xs), max(ys) - min(ys)) == pytest.approx(size)
    assert ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2) == pytest.approx((20, 5))


@pytest.mark.parametrize(
    ("xform", "tip"),
    [
        ("", (32, 5)),
        ('<Xform rotation="90"/>', (30, 3)),
        ('<Xform mirror="true"/>', (28, 5)),
        ('<Xform rotation="90" mirror="true"/>', (30, 3)),  # turned first, then mirrored (D-260)
    ],
)
def test_pad_of_a_drawn_shape(tmp_path: Path, xform: str, tip: tuple[float, float]) -> None:
    pad = f'<Set net="X"><Pad>{xform}<Location x="30" y="-5"/><StandardPrimitiveRef id="C"/>'
    pad += '<PinRef componentRef="U1" pin="Z9"/></Pad></Set>'
    entry = f'<EntryStandard id="C"><Contour>{TRIANGLE.format("")}</Contour></EntryStandard>'
    (zone,) = [z for z in _board(tmp_path, pad, standard=entry).zones if z.net == "X"]
    assert (zone.outline[1].x, zone.outline[1].y) == pytest.approx(tip)
    assert zone.drawn and zone.teardrop  # neither a plane nor a supply


def test_pads_keep_their_angle(tmp_path: Path) -> None:
    turned = "".join(
        f'<Set net="X"><Pad><Xform rotation="{a}"/><Location x="{30 + i}" y="-5"/><RectCenter width="2" height="1"/>'
        f'<PinRef componentRef="U1" pin="Z{i}"/></Pad></Set>'
        for i, a in enumerate((45.0, 90.0, 315.0))
    )
    pads = [p for p in _board(tmp_path, turned).pads if p.net == "X"]
    assert [(p.angle, p.size) for p in pads] == [(45.0, (2, 1)), (0.0, (1, 2)), (315.0, (2, 1))]


def test_a_pad_without_copper_in_its_middle_stands_on_its_copper(tmp_path: Path) -> None:
    corners = ((-1, -2), (-1, 2), (2, 2), (2, 1), (0.5, 1), (0.5, -1), (2, -1), (2, -2), (-1, -2))
    shape = "".join(f'<PolyStepSegment x="{x - 0.8}" y="{y}"/>' for x, y in corners[1:])
    entry = '<EntryStandard id="C"><Contour><Polygon><PolyBegin x="-1.8" y="-2"/>' + shape
    entry += "</Polygon></Contour></EntryStandard>"
    pad = '<Set net="X"><Pad><Location x="30" y="-5"/><StandardPrimitiveRef id="C"/>'
    pad += '<PinRef componentRef="U1" pin="Z9"/></Pad></Set>'
    (at,) = [p.position for p in _board(tmp_path, pad, standard=entry).pads if p.net == "X"]
    assert (at.x, at.y) == pytest.approx((29.69, 5))  # its edge is at 29.70


@pytest.mark.parametrize(
    "mark",
    [' geometryUsage="TEARDROP" net="X">', ' net="X"><NonstandardAttribute name="FILLET" value="true" type="STRING"/>'],
)
def test_teardrops_are_no_supply(tmp_path: Path, mark: str) -> None:
    drop = f"<Set{mark}<Features><Contour>{TRIANGLE.format('')}</Contour></Features></Set>"
    (zone,) = [z for z in _board(tmp_path, drop).zones if z.net == "X"]
    assert zone.teardrop


def _gaps(*sheets: tuple[float, float]) -> list[str]:
    layers = [StackupLayer(name=f"d{i}", type="core", thickness=t, epsilon_r=er) for i, (t, er) in enumerate(sheets)]
    board = BoardBuilder().build().model_copy(update={"stackup": Stackup(layers=tuple(layers))})
    lines = not_checked(board, constraints_from_data({"version": 1}), (1, 2, 3), ())
    return [line for line in lines if line.startswith("stackup")]


def test_a_stackup_nobody_entered_is_named() -> None:
    (line,) = _gaps((0.48, 4.5), (0.48, 4.5), (0.48, 4.5))
    assert "all 3 dielectrics are 0.48 mm with er 4.5" in line
    assert _gaps((1.51, 4.5)) == []  # two layers: a usual board
    assert _gaps((0.1, 4.5), (1.2, 4.5), (0.1, 4.5)) == []
    assert _gaps((0.48, 4.2), (0.48, 4.2), (0.48, 4.2)) == []


def test_a_board_file_without_layers_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "empty.kicad_pcb"
    path.write_text('(kicad_pcb (version 20260206) (generator "pcbnew"))\n')
    with pytest.raises(BoardFormatError, match="empty board file"):
        load_board(path)


def test_track_free_of_mask_has_its_copper_layer(tmp_path: Path) -> None:
    path = tmp_path / "b.kicad_pcb"
    text = BoardBuilder().track("A", [(0, 0), (5, 0)], "B.Cu").text()
    assert text.count('(layer "B.Cu")') == 1
    path.write_text(text.replace('(layer "B.Cu")', '(layers "B.Cu" "B.Mask")'))
    assert [s.layer for s in load_board(path).segments] == ["B.Cu"]


@pytest.mark.parametrize("text", [None, "no board"])
def test_loading_leaves_the_garbage_collector_as_it_was(tmp_path: Path, text: str | None) -> None:
    path = tmp_path / "b.xml"
    path.write_text(text or IPC.read_text())
    assert gc.isenabled()
    try:
        load_board(path)
    except BoardFormatError:
        assert text
    assert gc.isenabled()


def test_rings_per_layer(tmp_path: Path) -> None:
    """Phase-65/02 (D-278): a via or pad has the copper that the file gives on each layer."""
    vias = {v.position.x: v for v in _board(tmp_path, "").vias}
    assert vias[9].size == 0.6 and dict(vias[9].rings) == {"F.Cu": 0.6}
    text = IPC.read_text()
    whole = '<Set net="GND" padUsage="VIA"><Pad><Location x="9" y="-20"/><Circle diameter="{}"/></Pad></Set>'
    assert whole.format("0.6") in text
    other = '<LayerFeature layerRef="{}">'
    bottom = "BOTTOM"
    path = tmp_path / "two.xml"
    path.write_text(text.replace(other.format(bottom), other.format(bottom) + whole.format("0.5"), 1))
    via = next(v for v in load_board(path).vias if v.position.x == 9)
    assert via.size == 0.6 and dict(via.rings) == {"F.Cu": 0.6, "B.Cu": 0.5}
