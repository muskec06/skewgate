# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-47/01 (D-213): the UltraScale and UltraScale+ family pack (VCCO per I/O standard, UG571 Table 1-77)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from skewgate.constraints.packs import find_pack, load_pack
from skewgate.constraints.schema import IoStandards
from skewgate.pipeline import run_board
from skewgate.report.model import Finding
from tests.fixtures.builder import BoardBuilder

# Table 1-77, Output column: one standard per voltage; the last two are of HD banks only (Tables 3-1, 3-2)
TABLE = {"LVCMOS33": 3.3, "LVDS_25": 2.5, "LVDS": 1.8, "SUB_LVDS": 1.8, "HSTL_I": 1.5, "SSTL135_DCI": 1.35}
TABLE |= {"POD12_DCI": 1.2, "DIFF_POD12": 1.2, "MIPI_DPHY_DCI": 1.2, "POD10": 1.0, "SSTL15_II": 1.5, "SSTL135_II": 1.35}
SRC = '{document: "d", revision: "1", section: "s"}'


def _fam() -> IoStandards:
    pack = load_pack(find_pack("ultrascale"))
    assert [e.name for e in pack.io_standards] == ["ultrascale"]
    return pack.io_standards[0]


def test_values_and_source() -> None:
    fam = _fam()
    assert fam.verified and fam.source is not None and "UG571" in fam.source.document
    assert "Table 1-77" in fam.source.section and len(fam.vcco) == 69 + 4
    assert {k: fam.vcco[k] for k in TABLE} == TABLE
    assert not {"LVPECL", "SLVS_400_18", "SLVS_400_25"} & fam.vcco.keys()  # inputs only: no output voltage
    older = load_pack(find_pack("zynq7")).io_standards[0].vcco
    assert all(older[k] == v for k, v in fam.vcco.items() if k in older)


@pytest.mark.parametrize(
    ("function", "bank", "clock"),
    [
        ("IO_L12P_T1U_N10_GC_66", "66", True),
        ("IO_L11N_T1U_N9_GC_66_M8", "66", True),
        ("IO_L8P_HDGC_45", "45", True),
        ("IO_L13P_T2L_N0_GC_QBC_64", "64", True),
        ("IO_L4P_T0U_N6_DBC_AD7P_66", "66", False),  # a strobe pin reaches the byte group, not the clock buffers
        ("IO_L1N_AD11N_45", "45", False),
        ("IO_T0U_N12_VRP_66", "66", False),
        ("VREF_66", None, False),
        ("PS_MIO12_500", None, False),
        ("PS_DDR_DQ3_504", None, False),
    ],
)
def test_io_pin_names(function: str, bank: str | None, clock: bool) -> None:
    m = re.search(_fam().io_bank, function)
    assert (m.group(1) if m else None) == bank
    assert bool(re.search(_fam().clock_pin, function)) == clock


@pytest.mark.parametrize(
    ("function", "bank"),
    [("VCCO_66", "66"), ("VCCO_45[2]_D3", "45"), ("VCCO_PSDDR_504", None), ("VCCO_PSIO0_500", None)],
)
def test_vcco_pin(function: str, bank: str | None) -> None:
    m = re.search(_fam().vcco_pin, function)
    assert (m.group(1) if m else None) == bank


def _findings(tmp_path: Path, supply: str, clock: str) -> list[Finding]:
    """A DDR4 bank 66 with a POD12 data pin, its VRP resistor, a VREF pin and a clock input on pin `clock`."""
    b = BoardBuilder()
    pins = {"A1": ("DQ0", "IO_L2P_T0L_N2_66"), "A2": ("CLK", "IO_L12P_T1U_N10_GC_66")}
    pins |= {"A3": ("CLK", "IO_L1P_T0L_N0_DBC_66")} if clock == "A3" else {}
    pins |= {"B1": (supply, "VCCO_66"), "B2": ("VREF", "VREF_66"), "B3": ("VRP", "IO_T0U_N12_VRP_66")}
    pins |= {"C1": ("PS_DQ0", "PS_DDR_DQ0_504")}
    for x, (pin, (net, function)) in enumerate(pins.items()):
        if clock == "A3" and pin == "A2":
            continue
        b.pad("U1", pin, net, (x, 0), function=function)
    b.pad("R1", "1", "VRP", (0, 3)).pad("R1", "2", "GND", (1, 3))
    (tmp_path / "p.xdc").write_text(
        "set_property -dict {PACKAGE_PIN A1 IOSTANDARD POD12_DCI} [get_ports DQ0]\n"
        f"set_property -dict {{PACKAGE_PIN {clock} IOSTANDARD LVCMOS12}} [get_ports CLK]\n"
        "create_clock -period 10 [get_ports CLK]\n"
    )
    c = tmp_path / "c.yaml"
    c.write_text(
        "version: 1\nincludes: [ultrascale]\nfpga:\n  - name: F\n    refdes: U1\n    family: ultrascale\n"
        f"    xdc: p.xdc\n    verified: true\n    source: {SRC}\n"
    )
    return [f for f in run_board(b.build(), "x", 2, c).findings if f.rule_id == "t2.fpga_pins"]


def test_ddr4_bank(tmp_path: Path) -> None:
    assert _findings(tmp_path, "+1V2", "A2") == []


def test_wrong_supply_and_wrong_clock_pin(tmp_path: Path) -> None:
    supply = _findings(tmp_path, "+1V8", "A2")
    assert [(f.subject, f.measured, f.limit) for f in supply] == [("CLK", 1.8, 1.2), ("DQ0", 1.8, 1.2)]
    clock = _findings(tmp_path, "+1V2", "A3")
    assert [f.subject for f in clock] == ["CLK"] and "not clock-capable" in clock[0].message
