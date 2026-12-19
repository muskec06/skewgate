# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-24/01: the Lattice ECP5 family pack (VCCIO per IO_TYPE, FPGA-TN-02032; D-124)."""

from __future__ import annotations

import re

from skewgate.constraints.packs import find_pack, load_pack

# Table 3.1 VCCIO column, verbatim (output requirement)
TABLE_3_1 = {"LVTTL33": 3.3, "LVCMOS33": 3.3, "LVCMOS25": 2.5, "LVCMOS18": 1.8, "LVCMOS15": 1.5, "LVCMOS12": 1.2}


def _fam():  # type: ignore[no-untyped-def]
    pack = load_pack(find_pack("ecp5"))
    assert [e.name for e in pack.io_standards] == ["ecp5"]
    return pack.io_standards[0]


def test_values_and_source() -> None:
    fam = _fam()
    assert fam.verified and fam.source is not None
    assert "FPGA-TN-02032" in fam.source.document and "Table 3.1" in fam.source.section
    for std, volts in TABLE_3_1.items():
        assert fam.vcco[std] == volts
    names = {"33": 3.3, "25": 2.5, "18": 1.8, "15": 1.5, "135": 1.35, "12": 1.2}
    for std, volts in fam.vcco.items():  # Table 5.1: the VCCIO is in the attribute name
        digits = re.search(r"\d+", std)
        assert volts == (2.5 if std == "LVDS" else names[digits.group(0) if digits else ""]), std


def test_pin_patterns() -> None:
    fam = _fam()
    assert re.search(fam.vcco_pin, "VCCIO2[3]") and re.search(fam.vcco_pin, "VCCIO2[3]").group(1) == "2"  # type: ignore[union-attr]
    assert re.search(fam.clock_pin, "PL44A/PCLKT7_1/LDQ41") and re.search(fam.clock_pin, "PR44B/PCLKC2_1/RDQ41")
    assert not re.search(fam.clock_pin, "PL41A/GR_PCLK7_1/LDQS41")  # general routing clock, not a primary clock pin
    assert not re.search(fam.io_bank, "PL35C/VREF1_7/LDQ41")  # no bank in the pin function (pack notes)
