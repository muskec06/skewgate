# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-49/02b (D-225): memory buses without `_` before the signal, with D<n> for data, with lettered strobes."""

from __future__ import annotations

import pytest
import yaml

from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.init import build as init_build
from skewgate.constraints.init import buses, memory_pack
from skewgate.constraints.packs import resolve
from skewgate.constraints.schema import Group
from tests.fixtures.builder import BoardBuilder

COMMAND = [*(f"A{i}" for i in range(13)), "BA0", "RAS", "CAS", "WE", "CS0", "ODT0", "CKE0", "CK_P", "CK_N"]


def _board(nets: list[str], part: str, single: tuple[str, ...] = ()) -> Board:
    b = BoardBuilder()
    for i, net in enumerate(nets):
        b.pad("U1", f"A{i}", net, (i, 0)).pad("U2", f"B{i}", net, (i, 20)).track(net, [(i, 0), (i, 20)])
    for i, net in enumerate(single):
        b.pad("U1", f"C{i}", net, (i, 40))
    board = b.build()
    feet = tuple(f.model_copy(update={"value": part}) if f.refdes == "U1" else f for f in board.footprints)
    return board.model_copy(update={"footprints": feet})


def _groups(board: Board, pack: str) -> dict[str, Group]:
    result = init_build(board, "x.kicad_pcb")
    assert result.packs[0] == pack
    spec = resolve(constraints_from_data(yaml.safe_load(result.text)), board)[0].spec
    return {g.name: g for g in spec.groups}


@pytest.mark.parametrize(("part", "pack"), [("SoC", "ddr3"), ("XC7K160T", "ddr3"), ("LFE5U-85F", "ecp5-ddr3")])
def test_prefix_without_underscore(part: str, pack: str) -> None:
    strobes = [f"DQS{n}_{s}" for n in (0, 1) for s in "PN"]
    names = [*(f"DQ{i}" for i in range(16)), "DQM0", "DQM1", *strobes, *COMMAND]
    groups = _groups(_board([f"/S0S{n}" for n in names], part), pack)
    for lane in (0, 1):
        g = groups[f"DQ_lane{lane}"]
        assert g.relative_to == f"/S0SDQS{lane}" and f"/S0SDQM{lane}" in g.nets and len(g.nets) == 9
    assert groups["ADDR_CMD"].relative_to == "/S0SCK" and len(groups["ADDR_CMD"].nets) == len(COMMAND) - 2


@pytest.mark.parametrize(
    ("part", "pack", "extra", "strobe"),
    [
        ("LFE5U-25F", "ecp5-ddr3", "RST", "{b}DQS"),
        *(
            (part, pack, extra, strobe)
            for part, pack, extra in (
                ("SoC", "ddr3", "RST"),
                ("XCZU3EG", "ultrascale-ddr3", "RST"),
                ("SoC", "ddr4", "BG0"),
            )
            for strobe in ("{b}DQS", "DQS{b}")
        ),
    ],
)
def test_data_called_d_and_lettered_strobes(part: str, pack: str, extra: str, strobe: str) -> None:
    strobes = [f"{strobe.format(b=b)}{s}" for b in "LU" for s in "+-"]
    names = [*(f"D{i}" for i in range(16)), "LDM", "UDM", *strobes, *COMMAND, extra]
    groups = _groups(_board([f"RAM_{n}" for n in names], part), pack)
    for lane, b in enumerate("LU"):
        g = groups[f"DQ_lane{lane}"]
        assert g.relative_to == "RAM_" + strobe.format(b=b)
        assert {f"RAM_D{8 * lane}", f"RAM_D{8 * lane + 7}", f"RAM_{b}DM"} <= set(g.nets) and len(g.nets) == 9
    assert {f"RAM_{s}" for s in strobes} <= {n for g in groups.values() if g.pairs for n in g.nets}


def test_other_buses_are_no_memory() -> None:
    """NAND flash and LCD data, and a controller's unused half, do not count."""
    nand = [f"NAND-DQ{i}" for i in range(8)] + ["NAND-DQS"]
    lcd = [f"LCD_D{i}" for i in range(24)] + [f"LCD_A{i}" for i in range(12)]
    assert memory_pack([*nand, *lcd]) is None and buses([*nand, *lcd]) == []
    ddr = [f"/S0SDQ{i}" for i in range(16)] + [f"/S0SA{i}" for i in range(13)]
    assert memory_pack([*nand, *lcd, *ddr]) == ("ddr3", "/S0S") and buses([*nand, *lcd, *ddr]) == ["/S0S"]
    names = [f"/D/DQ{i}" for i in range(16)] + [f"/D/S{n}" for n in COMMAND] + ["/D/DQS0_P", "/D/DQS0_N"]
    result = init_build(_board(names, "SoC", tuple(f"/D/SDQ{i}" for i in range(16, 32))), "x.kicad_pcb")
    assert yaml.safe_load(result.text)["prefixes"] == {"ddr3": "/D/"}


def test_d_beside_dq_is_not_data() -> None:
    names = [*(f"DQ{i}" for i in range(8)), "DQS0_P", "DQS0_N", *COMMAND, *(f"D{i}" for i in range(14))]
    lanes = [g for n, g in _groups(_board(names, "SoC"), "ddr3").items() if n.startswith("DQ_lane")]
    assert [set(g.nets) for g in lanes] == [{f"DQ{i}" for i in range(8)}]


def test_notes_on_a_foreign_controller() -> None:
    """phase-49/02c: whose limits are used, and a plane of the memory's supply; both only without a known FPGA."""
    names = [f"/S0S{n}" for n in [*(f"DQ{i}" for i in range(8)), "DQS0_P", "DQS0_N", *COMMAND]]
    b = BoardBuilder()
    for i, net in enumerate([*names, *["VDDQ"] * 4, "GND"]):
        b.pad("U1", f"A{i}", net, (i, 0)).pad("U2", f"B{i}", net, (i, 20))
    area = ((0, 0), (40, 0), (40, 20), (0, 20))
    b.zone("GND", "In1.Cu", area).zone("VDDQ", "In2.Cu", area)
    board = b.build()
    notes = init_build(board, "x.kicad_pcb").notes
    assert any("its limits are AMD's" in n for n in notes)
    assert any("reference is GND alone; VDDQ, the memory's supply, has a plane on In2.Cu" in n for n in notes)
    feet = tuple(f.model_copy(update={"value": "XC7A100T"}) if f.refdes == "U1" else f for f in board.footprints)
    known = init_build(board.model_copy(update={"footprints": feet}), "x.kicad_pcb").notes
    assert not any("AMD's" in n or "supply" in n for n in known)
