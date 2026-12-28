# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-74/02 (D-309): a memory bus on two sheets of the schematic, to a socket called by its part number."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.init import build
from skewgate.constraints.packs import resolve
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder

DATA = [*(f"DQ{i}" for i in range(32)), *(f"DM{i}" for i in range(4)), *(f"A{i}" for i in range(14)), "BA0"]
REST = [*(f"DQS{i}_{s}" for i in range(4) for s in "PN"), "CK_P", "CK_N", "RAS_N", "CAS_N", "WE_N"]


def _board(part: str, longer: dict[str, float], extra: tuple[str, ...] = (), socket: str = "J1") -> Board:
    """Data and addresses on sheet FPGA, the rest on sheet MEM; `longer`: net -> mm on top of the 20 of all others."""
    b = BoardBuilder()
    for x, net in enumerate([*(f"/FPGA/D3_{n}" for n in DATA), *(f"/MEM/D3_{n}" for n in REST), *extra]):
        end = 20 + longer.get(net, 0)
        b.pad("U1", f"P{x}", net, (x, 0)).pad(socket, f"{x}", net, (x, end)).track(net, [(x, 0), (x, end)])
    for i in range(40):  # the controller has more pads than the socket
        b.pad("U1", f"G{i}", "GND", (i, -5))
    b.pad("R1", "1", "/MEM/D3_VREF", (0, 40)).pad("R2", "1", "/MEM/D3_VREF", (1, 40))
    board = b.build()
    feet = tuple(
        f.model_copy(update={"value": part} if f.refdes == "U1" else {"lib_id": "x:2-2013022-1"})
        for f in board.footprints
    )
    return board.model_copy(update={"footprints": feet})


@pytest.mark.parametrize("socket", ["J1", "V1"])
@pytest.mark.parametrize("part", ["XC7K160T-2FFG676C", "A523"])
def test_strobes_of_the_other_sheet(part: str, socket: str, tmp_path: Path) -> None:
    """Each byte is measured to its strobe and the commands to the clock, though these are on another sheet; the board's
    own names are in the findings. The controller is the larger part, known or not."""
    longer = {"/FPGA/D3_DQ9": 5.0, "/MEM/D3_RAS_N": 9.0}
    board = _board(part, longer, socket=socket)
    result = build(board, "x.kicad_pcb")
    made = yaml.safe_load(result.text)
    assert made["names"] == {f"/MEM/D3_{n}": f"/FPGA/D3_{n}" for n in REST}  # VREF is not on the memory's bus
    assert made["topology"] == {"ddr3": "dimm"}
    assert any("several sheets: 13 nets of /MEM/" in n for n in result.notes)
    assert not any("window skew" in n or "give a strobe" in n for n in result.notes)
    spec = resolve(constraints_from_data(made), board)[0].spec
    assert {spec.endpoints_for(g.name) for g in spec.groups} == {("U1", socket)}
    path = tmp_path / "c.yaml"
    path.write_text(result.text)
    found = {f.subject: f.message for f in run_board(board, "x", 1, path).findings if f.rule_id == "t1.skew"}
    assert found.keys() == longer.keys()
    assert "/MEM/D3_DQS1" in found["/FPGA/D3_DQ9"] and "/MEM/D3_CK" in found["/MEM/D3_RAS_N"]


def test_a_namesake_on_the_first_sheet() -> None:
    """A strobe of that name with the data nets: two nets would be one, so nothing is renamed."""
    board = _board("XC7K160T-2FFG676C", {}, ("/FPGA/D3_DQS0_P", "/FPGA/D3_DQS0_N"))
    assert "names" not in yaml.safe_load(build(board, "x.kicad_pcb").text)
