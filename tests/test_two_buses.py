# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-47/02b (D-215): two memory buses of one pack, as on a Zynq UltraScale+ with DDR4 on processor and logic."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.init import build
from skewgate.constraints.packs import bus_labels, find_pack, load_pack, resolve
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder

LANE = [*(f"DQ{i}" for i in range(8)), "DM0", "DQS0_P", "DQS0_N"]
ADDR = [*(f"A{i}" for i in range(14)), "CK_P", "CK_N"]


def _board(buses: dict[str, tuple[str, float]], extra: tuple[str, ...], part: str, socket: str = "x:BGA") -> Board:
    """Each bus prefix: its memory's refdes and how much longer its A0 is; all other nets have one length."""
    b, x = BoardBuilder(), 0
    for prefix, (dram, longer) in buses.items():
        for net in [*LANE, *ADDR, *extra]:
            end = 20 + (longer if net == "A0" else 0)
            b.pad("U1", f"P{x}", prefix + net, (x, 0)).pad(dram, f"B{x}", prefix + net, (x, end))
            b.track(prefix + net, [(x, 0), (x, end)])
            x += 1
    for i in range(8):
        b.pad("U1", f"N{i}", f"NAND_DQ{i}", (x + i, 0)).pad("U9", f"{i}", f"NAND_DQ{i}", (x + i, 20))
    board = b.build()
    feet = tuple(
        f.model_copy(update={"value": part} if f.refdes == "U1" else {"lib_id": socket}) for f in board.footprints
    )
    return board.model_copy(update={"footprints": feet})


@pytest.mark.parametrize(
    ("part", "extra", "pack"),
    [
        ("XCZU7EV-2FFVC1156E", ("BG0", "ACT_N"), "ddr4"),
        ("XCKU040-2FFVA1156E", ("BA0", "RAS_N"), "ultrascale-ddr3"),
        ("XC7A200T-2FBG676C", ("BA0", "RAS_N"), "ddr3"),
    ],
)
def test_both_buses_are_checked(part: str, extra: tuple[str, ...], pack: str, tmp_path: Path) -> None:
    """A0 of the second bus is 10 mm longer: one finding there, none on the first; the NAND bus is left out."""
    board = _board({"PL_": ("U2", 0.0), "PS_": ("U3", 10.0)}, extra, part)
    result = build(board, "x.kicad_pcb")
    assert f'prefixes: {{{pack}: ["PL_", "PS_"]}}' in result.text and result.packs[0] == pack
    assert "NAND" not in result.text
    spec = resolve(constraints_from_data(yaml.safe_load(result.text)), board)[0].spec
    ends = {g.name: spec.endpoints_for(g.name) for g in spec.groups if not g.name.endswith("_T2")}
    want = {"DQ_lane0", "DQS0_pair", "ADDR_CMD", "CK_pair"}
    assert ends == {f"{n}_{p}": ("U1", u) for n in want for p, u in (("PL", "U2"), ("PS", "U3"))}
    for g in spec.groups:
        if g.name.startswith("ADDR_CMD"):
            assert g.relative_to == g.name.removeprefix("ADDR_CMD_") + "_CK"
    path = tmp_path / "c.yaml"
    path.write_text(result.text)
    skew = [f for f in run_board(board, "x", 1, path).findings if f.rule_id == "t1.skew"]
    assert [f.subject for f in skew] == ["PS_A0"] and "ADDR_CMD_PS" in skew[0].message


def test_two_sockets_take_the_dimm_limits() -> None:
    board = _board({"C0_": ("J1", 0.0), "C1_": ("J2", 0.0)}, ("BG0", "ACT_N"), "XCVU9P", "x:DDR4_DIMM_288")
    result = build(board, "x.kicad_pcb")
    assert "topology: {ddr4: dimm}" in result.text
    spec = resolve(constraints_from_data(yaml.safe_load(result.text)), board)[0].spec
    lag = {g.name: g.max_clock_lag.value for g in spec.groups if g.max_clock_lag}
    assert lag == {"DQS0_pair_C0": 150.0, "DQS0_pair_C1": 150.0}


def test_labels() -> None:
    """Names stay as they are unless two buses would share one; then all of these end in their prefix."""
    ddr4, ps = load_pack(find_pack("ddr4")), load_pack(find_pack("zynq-ps-ddr3"))
    nets = [p + n for p in ("/A/D4_", "/B/D4_", "") for n in LANE]
    assert bus_labels([(ddr4, "/A/D4_")], nets) == [""]
    assert bus_labels([(ddr4, "/A/D4_"), (ps, "/B/D4_")], nets) == ["", ""]  # PS_... names of their own
    assert bus_labels([(ddr4, "/A/D4_"), (ddr4, "/B/D4_"), (ddr4, "")], nets) == ["_A_D4", "_B_D4", "_BUS2"]
    assert bus_labels([(ddr4, None), (ddr4, "/B/D4_")], nets) == ["", ""]  # no prefix: any net, names kept
