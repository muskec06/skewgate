# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-35/02a (D-172): a net cut by a series resistor is measured end to end."""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.delay import StackupDelays
from skewgate.board.length import net_lengths
from skewgate.constraints.init import build
from tests.fixtures.builder import BoardBuilder


def _cut(value: str, ref: str = "R1", nets: tuple[str, str] = ("A0", "A0_T")) -> BoardBuilder:
    """U1 -10 mm- R1 (1 mm between pads) -5 mm- U2."""
    b = BoardBuilder().pad("U1", "1", nets[0], (0, 0)).track(nets[0], [(0, 0), (10, 0)])
    b.pad(ref, "1", nets[0], (10, 0)).pad(ref, "2", nets[1], (11, 0)).value(ref, value)
    return b.track(nets[1], [(11, 0), (16, 0)]).pad("U2", "1", nets[1], (16, 0))


def test_measured_through_the_resistor(tmp_path: Path) -> None:
    for board in (_cut("22R").build(), load_board(_cut("22R").write(tmp_path / "r.kicad_pcb"))):
        (r,) = net_lengths(board, ["A0", "A0_T"], ("U1", "U2"))
        assert (r.path, r.ties) == ("U1.1-U2.1", ("R1",))
        assert r.length_mm == pytest.approx(16.0)
        per_mm = StackupDelays(board).track_ps_per_mm("F.Cu", 0.127)
        assert per_mm is not None and r.delay_ps == pytest.approx(16 * per_mm)


@pytest.mark.parametrize("value", ["22R", "R_22R_0402", "33", "0", "2R2", "47 Ohm", "22Ω", "0R 1%"])
def test_series_values(value: str) -> None:
    assert _cut(value).build().tie_chains() == {"A0": ("A0", "A0_T"), "A0_T": ("A0", "A0_T")}


@pytest.mark.parametrize("value", ["100R", "10k", "4K7", "R", "", "DNP", "2.2k", "240"])
def test_other_values_join_nothing(value: str) -> None:
    assert _cut(value).build().tie_chains() == {}


def test_what_is_no_series_resistor() -> None:
    assert _cut("22", ref="C1").build().tie_chains() == {}  # 22 pF
    assert _cut("22R", nets=("CK_P", "CK_N")).build().tie_chains() == {}  # termination across a pair
    supply = _cut("0R").zone("A0_T", "F.Cu", [(11, -1), (16, -1), (16, 1), (11, 1)])
    assert supply.build().tie_chains() == {}
    crowd = _cut("0R")
    for k in range(8):
        crowd.pad(f"C{k}", "1", "A0", (0, 1 + k))
    assert crowd.build().tie_chains() == {}


def _zynq(die: float | None = None) -> BoardBuilder:
    """A PS DDR3 byte lane, its clock and two address nets behind 22 Ohm, KiCad overbar names."""
    b = BoardBuilder().value("U1", "XC7Z020-1CLG400C")
    lane = [*(f"DQ{k}" for k in range(8)), "DM0", "DQS0_P", "DQS0_N", "CK_P", "CK_N"]
    for k, n in enumerate(lane):
        net = f"/DDR/DDR_{n}"
        b.pad("U1", f"A{k}", net, (0, k), die_length=die, function=f"PS_DDR_{n}_502").track(net, [(0, k), (20, k)])
        b.pad("U2", f"B{k}", net, (20, k))
    for k, n in enumerate(("A0", "~{CAS}", "CK_E"), 20):
        near, far = f"/DDR/DDR_{n}", f"/DDR/DDR_{n}_T"
        b.pad("U1", f"A{k}", near, (0, k), function="PS_DDR").track(near, [(0, k), (10, k)])
        b.pad(f"R{k}", "1", near, (10, k)).pad(f"R{k}", "2", far, (11, k)).value(f"R{k}", "22R")
        b.track(far, [(11, k), (20, k)]).pad("U2", f"B{k}", far, (20, k))
    return b


def test_init_writes_the_nets_at_the_dram() -> None:
    import yaml

    result = build(_zynq().build(), "z.kicad_pcb")
    groups = {g["name"]: g for g in yaml.safe_load(result.text)["groups"]}
    assert groups["PS_ADDR_CMD"]["nets"] == ["/DDR/DDR_A0_T", "/DDR/DDR_CK_E_T", "/DDR/DDR_~{CAS}_T"]
    assert "PS_ADDR_CMD_U2" not in groups  # the pack's own group on the FPGA side is replaced
    assert any("(CK_N, CK_P)" in n for n in result.notes)
    assert "die length" not in result.text


def test_init_names_the_die_lengths_on_the_pads() -> None:
    result = build(_zynq(die=7.0).build(), "z.kicad_pcb")
    assert "# 11 of 14 U1 pads on lane nets store a die length." in result.text
    assert any("die_length_ps_per_mm" in n for n in result.notes)


def test_die_delays_on_the_pads_need_no_speed() -> None:
    """Sixth blind round: with delays in ps on the pads the die lengths beside them are not used."""
    board = _zynq(die=7.0).build()
    fps = [
        f.model_copy(update={"pads": tuple(p.model_copy(update={"die_delay": 40.0}) for p in f.pads)})
        if f.refdes == "U1"
        else f
        for f in board.footprints
    ]
    result = build(board.model_copy(update={"footprints": tuple(fps)}), "z.kicad_pcb")
    assert "die_length_ps_per_mm" not in result.text + "".join(result.notes)
