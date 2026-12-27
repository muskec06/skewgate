# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""IPC-2581 reader (D-047): the hand-written four_layer.xml is the design of four_layer.kicad_pcb."""

import re
from pathlib import Path

import numpy as np
import pytest

from skewgate.board import BoardFormatError, load_board
from skewgate.board.foreign import foreign_copper
from skewgate.board.length import net_lengths
from skewgate.board.model import Board, Pad
from skewgate.board.planes import Planes
from skewgate.pipeline import run_pipeline

DATA = Path(__file__).parent / "data"
KICAD = DATA / "four_layer.kicad_pcb"
IPC = DATA / "four_layer.xml"


def _cu(layers: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(la for la in layers if la.endswith(".Cu"))


def _pads(board: Board) -> list[tuple[object, ...]]:
    return sorted(
        (p.refdes, p.pin, p.net, round(p.position.x, 4), round(p.position.y, 4), p.kind, p.size, p.drill, _cu(p.layers))
        for f in board.footprints
        for p in f.pads
    )


def test_same_model_as_kicad() -> None:
    a, b = load_board(KICAD), load_board(IPC)
    assert b.generator == "IPC-2581 rev B" and b.source == str(IPC)
    assert [la.name for la in b.layers] == [la.name for la in a.layers if la.is_copper]
    assert b.layer_aliases == {"F.Cu": "TOP", "In1.Cu": "GND1", "In2.Cu": "SIG2", "B.Cu": "BOTTOM"}
    assert [n.name for n in b.nets] == ["GND", "DDR_DQ0", "DDR_CK_P", "DDR_CK_N"]
    assert {n.name for n in b.nets} == {n.name for n in a.nets}
    assert sorted(s.model_dump_json() for s in b.segments) == sorted(s.model_dump_json() for s in a.segments)
    (arc,) = b.arcs
    assert (arc.mid.x, arc.mid.y) == pytest.approx((a.arcs[0].mid.x, a.arcs[0].mid.y), abs=1e-4)
    assert _pads(b) == _pads(a)
    vias = sorted((v.position.x, v.position.y, v.size, v.drill, v.layers, v.net) for v in b.vias)
    assert vias == sorted((v.position.x, v.position.y, v.size, v.drill, v.layers, v.net) for v in a.vias)
    assert [v.via_type for v in sorted(b.vias, key=lambda v: v.position.x)] == ["through", "blind", "blind"]
    kinds = sorted((v.position.x, v.position.y, v.via_type) for v in a.vias)
    assert kinds == sorted((v.position.x, v.position.y, v.via_type) for v in b.vias)  # phase-12/01
    (zone,) = b.zones
    assert zone.net == "GND" and zone.layers == ("In1.Cu",) and len(zone.outline) == 4
    assert b.stackup is not None and b.thickness == 1.6
    assert [(s.type, s.epsilon_r) for s in b.stackup.layers if s.type != "copper"] == [
        ("prepreg", 4.4),
        ("core", 4.6),
        ("prepreg", 4.4),
    ]
    assert {f.refdes: f.value for f in b.footprints} == {"U1": "XC7A35T", "J1": ""}


def test_same_delay_as_kicad() -> None:
    (la,) = net_lengths(load_board(KICAD), ["DDR_DQ0"])
    (lb,) = net_lengths(load_board(IPC), ["DDR_DQ0"])
    # die length is not in IPC-2581, so only the routed part matches
    assert lb.delay_ps == pytest.approx(la.delay_ps, abs=1e-3)
    assert lb.length_mm == pytest.approx(la.length_mm - la.die_mm, abs=1e-4)  # KiCad mid is rounded
    assert (lb.path, lb.layers, lb.vias) == (la.path, la.layers, la.vias)


def test_same_tier1_findings() -> None:
    a, b = run_pipeline(KICAD, 1, None), run_pipeline(IPC, 1, None)
    key = [(f.rule_id, f.subject, f.measured) for f in a.findings if not f.rule_id.startswith("kicad.")]
    assert [(f.rule_id, f.subject, f.measured) for f in b.findings if not f.rule_id.startswith("kicad.")] == key


def test_units(tmp_path: Path) -> None:
    text = IPC.read_text().replace('<CadHeader units="MILLIMETER">', '<CadHeader units="INCH">')
    path = tmp_path / "inch.xml"
    path.write_text(text)
    b = load_board(path)
    seg = next(s for s in b.segments if s.net == "GND")
    assert (seg.start.x, seg.start.y) == pytest.approx((254.0, 533.4))
    assert seg.width == pytest.approx(0.2 * 25.4)  # inline LineDesc follows CadHeader
    assert b.segments[0].width == pytest.approx(0.127)  # dictionary in MICRON keeps its own units


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('<IPC-2581 revision="B"><Ecad/></IPC-2581>', "CadData"),
        ('<IPC-2581 revision="B"><Ecad><CadData><Step name="s"/></CadData></Ecad></IPC-2581>', "no copper"),
        ('<IPC-2581 revision="B"><Ecad', "not valid XML"),
    ],
)
def test_errors(tmp_path: Path, text: str, message: str) -> None:
    path = tmp_path / "bad.xml"
    path.write_text(text)
    with pytest.raises(BoardFormatError, match=message):
        load_board(path)


_SHARP = 'upperRight="false" upperLeft="false" lowerRight="false" lowerLeft="false"'


def _with_square_pads(tmp_path: Path, shape: str, more: str = "", first: str = "TH_RECT") -> list[Pad]:
    """The pads that are 1.7 mm squares in the file, now `shape`; the first of them in the file is `first`."""
    text = IPC.read_text()
    square = '<RectCenter width="1.7" height="1.7"/>'
    assert text.count(square) == 1
    head, tail = text.replace(square, shape).split("</EntryStandard>", 1)
    tail = more + tail.replace('<StandardPrimitiveRef id="TH_RECT"/>', f'<StandardPrimitiveRef id="{first}"/>', 1)
    path = tmp_path / "corners.xml"
    path.write_text(f"{head}</EntryStandard>{tail}")
    before = {(p.refdes, p.pin) for p in load_board(IPC).pads if p.shape == "rect"}
    return [p for p in load_board(path).pads if (p.refdes, p.pin) in before]


@pytest.mark.parametrize(
    ("words", "shape", "ratio"),
    [
        ('radius="0.17"', "roundrect", 0.1),
        ('radius="0.85" upperRight="true" upperLeft="true" lowerRight="true" lowerLeft="true"', "roundrect", 0.5),
        ('radius="9"', "roundrect", 0.5),  # no more than a half circle
        ("", "roundrect", None),  # not said: graph.py takes a quarter
        ('radius="0"', "rect", None),
        (f'radius="0.17" {_SHARP}', "rect", None),
    ],
)
def test_corner_radius_is_that_of_the_file(tmp_path: Path, words: str, shape: str, ratio: float | None) -> None:
    pads = _with_square_pads(tmp_path, f'<RectRound width="1.7" height="1.7" {words}/>')
    assert pads and {(p.shape, p.corner_ratio, p.size) for p in pads} == {(shape, ratio, (1.7, 1.7))}


def test_another_corner_radius_on_one_layer(tmp_path: Path) -> None:
    other = '<EntryStandard id="B"><RectRound width="1.7" height="1.7" radius="0.34"/></EntryStandard>'
    pads = _with_square_pads(tmp_path, '<RectRound width="1.7" height="1.7" radius="0.17"/>', other, first="B")
    (pad,) = [p for p in pads if p.stack]
    corners = {la: pad.on(la).corner_ratio for la in pad.layers}
    assert sorted(corners.values(), key=str) == [0.1] * (len(pad.layers) - 1) + [0.2]


def test_namespace_in_any_form(tmp_path: Path) -> None:
    """Of the root, of the root and one element, and as a prefix: the same board."""
    text = IPC.read_text()
    space = re.search(r'\sxmlns="([^"]*)"', text)
    bare = text if space is None else text.replace(space[0], "", 1)
    uri = "http://webstds.ipc.org/2581"
    forms = {
        "bare": bare,
        "root": bare.replace("<IPC-2581", f'<IPC-2581 xmlns="{uri}"', 1),
        "single": bare.replace("<IPC-2581", f"<IPC-2581 xmlns='{uri}'", 1),
        "twice": bare.replace("<IPC-2581", f'<IPC-2581 xmlns="{uri}"', 1).replace("<Ecad", f'<Ecad xmlns="{uri}"', 1),
        "prefix": re.sub(r"<(/?)(?=[A-Z])", r"<\1i:", bare).replace("<i:IPC-2581", f'<i:IPC-2581 xmlns:i="{uri}"', 1),
    }
    boards: list[Board] = []
    for name, form in forms.items():
        path = tmp_path / f"{name}.xml"
        path.write_text(form)
        boards.append(load_board(path).model_copy(update={"source": ""}))
    assert boards[0].pads and all(b == boards[0] for b in boards[1:])


def _renamed_nets(tmp_path: Path, layer: str) -> set[str]:
    text = (
        IPC.read_text().replace('net="GND"', 'net="GND_2"').replace('LogicalNet name="GND"', 'LogicalNet name="GND_2"')
    )
    text = text.replace('"GND1"', f'"{layer}"')
    path = tmp_path / "renamed.xml"
    path.write_text(text)
    board = load_board(path)
    return {s.net for s in board.segments if s.net} | {p.net for f in board.footprints for p in f.pads if p.net}


def test_exporter_suffix_undone(tmp_path: Path) -> None:
    # KiCad 9 writes net GND as GND_2 when a layer is named GND (D-056).
    nets = _renamed_nets(tmp_path, "GND")
    assert "GND" in nets and "GND_2" not in nets


def test_suffix_kept_without_collision(tmp_path: Path) -> None:
    nets = _renamed_nets(tmp_path, "GND1")
    assert "GND_2" in nets and "GND" not in nets


FILLED = """<Contour>
  <Polygon><PolyBegin x="0.1" y="-0.1"/><PolyStepSegment x="49.9" y="-0.1"/><PolyStepSegment x="49.9" y="-39.9"/>
    <PolyStepSegment x="0.1" y="-39.9"/><PolyStepSegment x="0.1" y="-0.1"/></Polygon>
  <Cutout><PolyBegin x="22.5" y="-22"/>
    <PolyStepCurve x="21.5" y="-22" centerX="22" centerY="-22" clockwise="false"/>
    <PolyStepCurve x="22.5" y="-22" centerX="22" centerY="-22" clockwise="false"/></Cutout>
  <Cutout><PolyBegin x="38.9" y="-18.9"/><PolyStepSegment x="41.1" y="-18.9"/><PolyStepSegment x="41.1" y="-21.1"/>
    <PolyStepSegment x="38.9" y="-21.1"/><PolyStepSegment x="38.9" y="-18.9"/></Cutout>
</Contour>"""


def test_contours_with_cutouts_are_fills(tmp_path: Path) -> None:
    assert all(z.fills is None for z in load_board(IPC).zones)  # a drawn outline: it runs over the via and pad of DQ0
    path = tmp_path / "filled.xml"
    path.write_text(re.sub(r"<Contour>.*?</Contour>", FILLED, IPC.read_text(), count=1, flags=re.S))
    board = load_board(path)
    planes = Planes(board, ["GND"])
    assert planes.filled
    turns = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    ring = np.stack((np.cos(turns), np.sin(turns)), axis=1)
    centre = np.array([22.0, 22.0])
    assert not planes.over(centre + 0.49 * ring, ["GND"], ["In1.Cu"]).any()  # round, not the chord between its corners
    assert planes.over(centre + 0.51 * ring, ["GND"], ["In1.Cu"]).all()
    square = np.array([[40.0, 20.0], [41.0, 21.0], [41.2, 20.0], [10.0, 10.0], [22.0, 5.0], [50.5, 20.0]])
    assert planes.over(square, ["GND"], ["In1.Cu"]).tolist() == [False, False, True, True, True, False]
    assert foreign_copper(board) == []
