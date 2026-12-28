# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-73/01 (D-304): the limits come from the part that has the memory, not from one that is only on the board."""

from __future__ import annotations

import pytest

from skewgate.board.model import Board
from skewgate.constraints.init import FAMILIES
from tests.fixtures.builder import BoardBuilder
from tests.test_lpddr4_init import _made  # pyright: ignore[reportPrivateUsage]
from tests.test_polarfire_pack import COMMANDS

NETS = [*(f"DQ{i}" for i in range(16)), *(f"DQS{i}_{s}" for i in (0, 1) for s in "PN"), "DM0", "DM1"]
NETS += [*(f"A{i}" for i in range(14)), *COMMANDS, "BG0", "ACT_N", "CK_P", "CK_N"]


def _board(owners: dict[str, str], parts: dict[str, str], pads: int = 250, resistors: bool = False) -> Board:
    """`owners`: prefix of a DDR4 bus -> its controller; `parts`: reference -> value, each with `pads` more pads."""
    b = BoardBuilder()
    for k, (prefix, cpu) in enumerate(owners.items()):
        for i, n in enumerate(NETS):
            y = i + 60 * k
            far = f"{prefix}{n}"
            near = f"CPU{k}_{i}" if resistors else far
            if resistors:
                b.pad(f"R{k}{i}", "1", near, (4, y)).pad(f"R{k}{i}", "2", far, (5, y)).value(f"R{k}{i}", "22")
            b.pad(cpu, f"{k}-{i}", near, (0, y)).pad(f"M{k}", str(i), far, (9, y))
    for j, (ref, value) in enumerate(parts.items()):
        for i in range(pads):
            b.pad(ref, f"x{i}", None, (100 + 50 * j + i % 20, i // 20))
        b.value(ref, value)
    return b.build()


@pytest.mark.parametrize("value", ["MPF5302AMDA0ES", "MPF0100F0AEP", "MPF7100BVMA0ES"])
def test_power_chips_are_no_fpga(value: str) -> None:
    assert not any(f.part.search(value) for f in FAMILIES.values())


@pytest.mark.parametrize("resistors", [False, True])
@pytest.mark.parametrize("known", ["MPF300T-FCG1152", "AM6254", "XC7A100T-2FGG484"])
def test_a_known_part_beside_the_memory(known: str, resistors: bool) -> None:
    """Behind series resistors too, where the controller's nets have other names (found by gate 73)."""
    result, groups, _ = _made(_board({"D_": "U1"}, {"U1": "MIMX943", "U9": known}, resistors=resistors))
    assert [p for p in result.packs if "ddr4" in p] == ["ddr4"]
    assert ("artix7" in result.packs) == known.startswith("XC7A")  # its I/O standards stay
    if known != "AM6254":
        (note,) = [n for n in result.notes if n.startswith("memory pack")]
        assert "the memory is on U1 (MIMX943)" in note
    assert groups and "U9" not in result.text.partition("endpoints:")[2].partition("\n")[0]
    assert resistors or "[U1, M0]" in result.text


@pytest.mark.parametrize(("part", "pack"), [("MPF300T-FCG1152", "polarfire-ddr4"), ("AM6254", "ti-am62x-ddr4")])
@pytest.mark.parametrize("resistors", [False, True])
def test_the_owner_keeps_its_limits(part: str, pack: str, resistors: bool) -> None:
    """Behind series resistors too, where its nets have other names, and with another large part on the board."""
    result, _, _ = _made(_board({"D_": "U1"}, {"U1": part, "U9": "MIMX943"}, resistors=resistors))
    assert result.packs == [pack]
    assert not any("the memory is on" in n for n in result.notes)


def test_each_memory_has_its_own_limits() -> None:
    result, groups, _ = _made(_board({"F_": "U1", "P_": "U2"}, {"U1": "MPF300T-FCG1152", "U2": "AM6254"}))
    assert sorted(result.packs) == ["polarfire-ddr4", "ti-am62x-ddr4"]
    units = {nets_g[1].max_skew.unit for n, nets_g in groups.items() if n.startswith("DQ_lane") and nets_g[1].max_skew}
    assert units == {"ps", "mm"}  # TI's DDR4 limits are lengths
    assert "[U1, M0]" in result.text and "[U2, M1]" in result.text
    assert "[U1, M1]" not in result.text and "[U2, M0]" not in result.text


def test_a_small_part_on_the_nets_is_no_controller() -> None:
    """A part with no more pads than a memory may be one that no table of balls knows; the known part is kept."""
    result, _, _ = _made(_board({"D_": "U1"}, {"U9": "MPF300T-FCG1152"}))
    assert result.packs == ["polarfire-ddr4"]
