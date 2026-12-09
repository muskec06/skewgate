# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""IPC-2581 reader (D-047): the hand-written four_layer.xml is the design of four_layer.kicad_pcb."""

from pathlib import Path

import pytest

from skewgate.board import BoardFormatError, load_board
from skewgate.board.length import net_lengths
from skewgate.board.model import Board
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
