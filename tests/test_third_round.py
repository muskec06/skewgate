# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-50/03a (D-230): what the third blind round showed (docs/triage/blind-runs.md, problems 11 to 17)."""

from __future__ import annotations

import re

import pytest
import yaml

from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.balls import BALLS
from skewgate.constraints.init import build
from skewgate.constraints.packs import resolve
from skewgate.constraints.pairs import complement, find_pair, partner, same_pair
from skewgate.constraints.schema import Group
from tests.fixtures.builder import BoardBuilder
from tests.test_balls import GOOD


def _bus(nets: dict[str, str], extra: tuple[str, ...] = (), copies: int = 1) -> BoardBuilder:
    """A x16 DDR3 U5 with a ground net on some more bus pads than its controller U9 has."""
    b = BoardBuilder()
    for i, (ball, f) in enumerate(BALLS.items()):
        b.pad("U5", ball, nets.get(f) or {"VSS": "GND", "VDD": "VDDQ"}.get(f[:3]) or f"nc-{ball}", (0, i))
        for k in range(copies if f in nets else 0):
            b.pad("U9" if k == 0 else "U1", f"P{i}", nets[f], (20 + 20 * k, i))
    for n in extra:
        b.net(n)
    return b


def _groups(board: Board) -> tuple[dict[str, Group], str]:
    text = build(board, "x.kicad_pcb").text
    return {g.name: g for g in resolve(constraints_from_data(yaml.safe_load(text)), board)[0].spec.groups}, text


@pytest.mark.parametrize(
    ("true", "low", "base"),
    [
        ("DRAM_SDQS0", "DRAM_SDQS0_B", "DRAM_SDQS0"),
        ("SDCLK_0", "SDCLK_0_B", "SDCLK_0"),
        ("ddr_ck_p", "ddr_ck_n", "ddr_ck"),
        ("dqs_t0", "dqs_c0", "dqs0"),
    ],
)
def test_pairs_of_nxp_and_in_lower_case(true: str, low: str, base: str) -> None:
    names = {true, low, "X"}
    assert find_pair(base, names) == (true, low) and complement(true, names) == low
    assert partner(true, names) == low and partner(low, names) == true
    assert same_pair(true, low) and same_pair(low, true)


def test_only_strobes_and_clocks_pair_with_b() -> None:
    names = {"LED", "LED_B", "CS", "CS_B"}
    assert find_pair("LED", names) is None and partner("CS_B", names) is None and not same_pair("LED", "LED_B")


def test_names_of_unused_nets_are_not_taken() -> None:
    """rfsom01: DDR3_A1 of an older sheet beside DDR3_ADDR1, which is on the ball."""
    nets = {f: re.sub(r"^M_A(\d)", r"M_ADDR\1", n) for f, n in GOOD.items()}
    groups, text = _groups(_bus(nets, extra=("M_A1", "M_A2")).build())
    command = {n for f, n in nets.items() if re.fullmatch(r"B?A\d+|RAS|CAS|WE|CS|CKE|ODT", f)}
    assert set(groups["ADDR_CMD"].nets) == command and "names:" in text


def test_the_memory_is_never_the_controller() -> None:
    """iMX6-BareBones: the memory has more pads on the bus; sbc_nxp_ls1012a: two controllers on the same nets."""
    b = _bus(GOOD)
    b.pad("U5", "X1", "M_DQ0", (0, 200)).pad("U5", "X2", "M_DQ1", (0, 201))
    assert "[U9, U5]" in _groups(b.build())[1]
    _, text = _groups(_bus({f: n.replace("M_", "m-") for f, n in GOOD.items()}, copies=2).build())
    ends = next(line for line in text.splitlines() if line.startswith("endpoints:"))
    assert set(re.findall(r"\[(\w+), (\w+)\]", ends)) <= {("U1", "U5"), ("U9", "U5")}


def test_split_termination_joins_nothing() -> None:
    """gx85: 2 x 49.9 Ohm from CK_P and CK_N to a capacitor."""
    b = BoardBuilder().pad("U1", "1", "CK_P", (0, 0)).pad("U1", "2", "CK_N", (0, 1)).pad("C1", "1", "MID", (5, 0))
    for k, n in enumerate(("CK_P", "CK_N")):
        b.pad(f"R{k}", "1", n, (3, k)).pad(f"R{k}", "2", "MID", (4, k)).value(f"R{k}", "49.9R")
    assert b.build().tie_chains() == {}


def test_a_resistor_before_a_coupling_capacitor_joins() -> None:
    b = BoardBuilder().pad("U1", "1", "REF", (0, 0)).pad("R1", "1", "REF", (3, 0)).pad("R1", "2", "MID", (4, 0))
    b.pad("C1", "1", "MID", (5, 0)).pad("C1", "2", "OUT", (6, 0)).pad("J1", "1", "OUT", (9, 0)).value("R1", "0R")
    assert b.build().tie_chains() == {"REF": ("MID", "REF"), "MID": ("MID", "REF")}


def test_ddr4_nets_with_both_names_and_a_second_sheet() -> None:
    """leaf-rv1126: A14_~{WE}, and 49.9 Ohm in the way to a net on another sheet."""
    b = BoardBuilder()
    lanes = [f"DQ{i}" for i in range(8)] + ["DM0", "DQS0_P", "DQS0_N", "CK_P", "CK_N"]
    command = [*(f"A{i}" for i in range(14)), "A14_~{WE}", "A15_~{CAS}", "A16_~{RAS}", "BA0", "BG0", "~{ACT}", "CKE"]
    for i, n in enumerate(lanes):
        b.pad("U1", f"L{i}", f"/M/D4_{n}", (0, i)).pad("U2", f"L{i}", f"/M/D4_{n}", (20, i))
    for i, n in enumerate(command):
        near, far = f"/M/D4_{n}", f"/M/Chips/D4_{n}_B"
        b.pad("U1", f"C{i}", near, (0, 20 + i)).pad(f"R{i}", "1", near, (10, 20 + i)).value(f"R{i}", "49.9R")
        b.pad(f"R{i}", "2", far, (11, 20 + i)).pad("U2", f"C{i}", far, (20, 20 + i))
    groups, _ = _groups(b.build())
    assert set(next(g for n, g in groups.items() if "ADDR_CMD" in n).nets) == {f"/M/Chips/D4_{n}_B" for n in command}


def test_lpddr4_gets_no_ddr3_limits() -> None:
    """tau-zero-rpi-clone (fourth round): DQ nets beside CA0 to CA5 are no DDR3 bus."""
    b = BoardBuilder()
    for i, n in enumerate([*(f"DQ{i}" for i in range(16)), *(f"CA{i}" for i in range(6)), "CK_P", "CK_N"]):
        b.pad("U1", f"{i}", f"M_{n}", (0, i)).pad("U2", f"{i}", f"M_{n}", (20, i))
    result = build(b.build(), "x.kicad_pcb")
    assert "includes:" not in result.text and any("LPDDR or DDR5" in n for n in result.notes)
    forced = build(b.build(), "x.kicad_pcb", packs=("ddr3",))
    assert "includes: [ddr3]" in forced.text


def test_a_soldered_memory_is_no_dimm_socket() -> None:
    """The footprint of a module's memories may be called FBGA-78_..._DIMM (fourth round)."""
    b = _bus(GOOD).value("U5", "FBGA-96_DIMM")
    result = build(b.build(), "x.kicad_pcb")
    assert "topology" not in result.text and not any("DIMM socket" in n for n in result.notes)
