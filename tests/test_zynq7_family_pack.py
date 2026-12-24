# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-36/02 (D-178): the Zynq-7000 family pack (VCCO per I/O standard, UG471 Table 1-55)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from skewgate.checks.t2.fpga_pins import reference_pins
from skewgate.constraints.packs import find_pack, load_pack
from skewgate.constraints.schema import IoStandards
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder

# Table 1-55, Output column: one standard per voltage and bank type
TABLE_1_55 = {"LVCMOS33": 3.3, "LVDS_25": 2.5, "LVDS": 1.8, "HSTL_I": 1.5, "SSTL135_T_DCI": 1.35, "DIFF_SSTL12": 1.2}
SRC = '{document: "d", revision: "1", section: "s"}'


def _fam(name: str = "zynq7") -> IoStandards:
    pack = load_pack(find_pack(name))
    assert [e.name for e in pack.io_standards] == [name]
    return pack.io_standards[0]


def test_values_and_source() -> None:
    fam = _fam()
    assert fam.verified and fam.source is not None and "UG471" in fam.source.document
    assert "Table 1-55" in fam.source.section and len(fam.vcco) == 79
    assert {k: fam.vcco[k] for k in TABLE_1_55} == TABLE_1_55
    assert _fam("artix7").vcco.items() <= fam.vcco.items()  # the same table


@pytest.mark.parametrize(
    ("function", "bank"),
    [
        ("IO_L1P_T0_AD0P_35", "35"),
        ("IO_0_13", "13"),
        ("IO_L12N_T1_MRCC_13_AD20", "13"),
        ("PS_MIO12_500", None),
        ("PS_DDR_DQ3_502", None),
    ],
)
def test_io_bank(function: str, bank: str | None) -> None:
    m = re.search(_fam().io_bank, function)
    assert (m.group(1) if m else None) == bank


@pytest.mark.parametrize(
    ("function", "bank"),
    [("VCCO_34", "34"), ("VCCO_13[6]_AF21", "13"), ("VCCO_DDR_502[9]_H25", None), ("VCCO_MIO0_500", None)],
)
def test_vcco_pin(function: str, bank: str | None) -> None:
    m = re.search(_fam().vcco_pin, function)
    assert (m.group(1) if m else None) == bank


@pytest.mark.parametrize(("volts", "found"), [("+1V8", 0), ("+3V3", 1)])
def test_bank_supply_against_the_standard(tmp_path: Path, volts: str, found: int) -> None:
    b = BoardBuilder()
    b.pad("U1", "A1", "LED", (0, 0), function="IO_L1P_T0_13_A1")
    b.pad("U1", "B1", volts, (1, 0), function="VCCO_13[6]_B1")
    b.pad("U1", "D1", "VREF_DDR", (3, 0), function="IO_L6N_T0_VREF_13_D1")  # reference voltage, no port either
    b.pad("U1", "C1", "GND", (2, 0), function="PS_MIO0_500_C1")  # a processor pin, in no XDC
    (tmp_path / "p.xdc").write_text("set_property -dict {PACKAGE_PIN A1 IOSTANDARD LVCMOS18} [get_ports LED]\n")
    c = tmp_path / "c.yaml"
    c.write_text(
        "version: 1\nincludes: [zynq7]\nfpga:\n  - name: F\n    refdes: U1\n    family: zynq7\n    xdc: p.xdc\n"
        f"    verified: true\n    source: {SRC}\n"
    )
    findings = [f for f in run_board(b.build(), "x", 2, c).findings if f.rule_id == "t2.fpga_pins"]
    assert len(findings) == found, [f.message for f in findings]


def _bank(*parts: tuple[str, str, str]) -> set[str]:
    """Reference pins of U1: VREF pins A1, A2, a VRN pin B1 and a VRP pin B2 of bank 34 (supply +1V5), whose
    nets are named after the pin unless given; `parts` are resistors or others (refdes, net, net)."""
    b = BoardBuilder()
    pins = {"A1": "IO_L6N_T0_VREF_34", "A2": "IO_L19N_T3_VREF_34", "B1": "IO_0_VRN_34_B1", "B2": "IO_25_VRP_34"}
    nets = dict(pair for pair in (p[1:] for p in parts if p[0] == "NET"))
    for x, (pin, function) in enumerate(pins.items()):
        b.pad("U1", pin, nets.get(pin, f"S_{pin}"), (x, 0), function=function)
    for y, (ref, one, two) in enumerate(p for p in parts if p[0] != "NET"):
        b.pad(ref, "1", one, (0, y + 2)).pad(ref, "2", two, (1, y + 2))
    board = b.build()
    fpga = next(f for f in board.footprints if f.refdes == "U1")
    return reference_pins(board, fpga, {"34": "+1V5"}, _fam().io_bank)


@pytest.mark.parametrize(
    ("parts", "pins"),
    [
        ((), set[str]()),
        ((("NET", "A1", "DDR_VREF"),), {"A1"}),
        ((("NET", "A1", "V_DRAMREF"), ("NET", "A2", "V_DRAMREF")), {"A1", "A2"}),  # butterstick's name for it
        ((("NET", "A1", "IO_L6_VREF_N_34"),), set[str]()),  # a signal named after its pin, as on zynq7020-som
        ((("R1", "S_B1", "+1V5"), ("R2", "S_B2", "GND")), {"B1", "B2"}),
        ((("R1", "S_B1", "GND"), ("R2", "S_B2", "+1V5")), set[str]()),  # the wrong way round
        ((("R1", "S_B1", "+3V3"), ("C2", "S_B2", "GND")), set[str]()),
        ((("R1", "S_B1", "+1V5"), ("J1", "S_B1", "X")), set[str]()),  # a pull-up on a signal
    ],
)
def test_reference_pins_are_no_ports(parts: tuple[tuple[str, str, str], ...], pins: set[str]) -> None:
    assert _bank(*parts) == pins


def test_other_7_series_families() -> None:
    """phase-48/01 (D-221): Kintex-7, Virtex-7 and Spartan-7 have the table of UG471 under their own names."""
    pack = load_pack(find_pack("7series"))
    assert [e.name for e in pack.io_standards] == ["kintex7", "virtex7", "spartan7"]
    for entry in pack.io_standards:
        assert entry.model_copy(update={"name": "zynq7"}) == _fam()
