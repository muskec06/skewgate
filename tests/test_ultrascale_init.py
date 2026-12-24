# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-47/02 (D-214): `constraints init` for UltraScale and UltraScale+ parts, and their DDR3 pack (UG583)."""

from __future__ import annotations

import pytest
import yaml

from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.init import FAMILIES, build
from skewgate.constraints.packs import find_pack, load_pack, resolve
from skewgate.constraints.schema import Topology
from tests.fixtures.builder import BoardBuilder


@pytest.mark.parametrize(
    ("part", "family"),
    [
        ("XCKU040-2FFVA1156E", "ultrascale"),
        ("XCVU9P-L2FLGA2104E", "ultrascale"),
        ("XCAU15P-1FFVB676E", "ultrascale"),
        ("XCSU35P-2SBVB625E", "ultrascale"),
        ("XCZU3EG-1SBVA484E", "ultrascale"),
        ("XAZU5EV-1SFVC784I", "ultrascale"),
        ("XCK26-SFVC784-2LV-C", "ultrascale"),
        ("XC7Z020-1CLG400C", "zynq7"),
        ("XC7A35T-1CSG324C", "artix7"),
        ("XC7K325T-2FFG900C", "kintex7"),
        ("XC7VX690T-2FFG1761C", "virtex7"),
        ("XC7V585T-1FFG1157C", "virtex7"),
        ("XC7VH580T-1HCG1155C", "virtex7"),
        ("XC7S50-1CSGA324C", "spartan7"),
        ("XA7A35T-1CSG324Q", "artix7"),
        ("XQ7Z045-2RF900I", "zynq7"),
        ("XC6SLX9-2FTG256C", None),
        ("LFE5UM-25F", "ecp5"),
    ],
)
def test_part_names(part: str, family: str | None) -> None:
    assert [name for name, f in FAMILIES.items() if f.part.search(part)] == ([family] if family else [])


def _board(part: str, extra: tuple[str, ...], function: str) -> Board:
    b = BoardBuilder()
    nets = [*(f"DQ{i}" for i in range(16)), "DM0", "DM1", *(f"DQS{k}_{s}" for k in (0, 1) for s in "PN")]
    nets += [*(f"A{i}" for i in range(4)), "CK_P", "CK_N", *extra]
    for i, net in enumerate(nets):
        b.pad("U1", f"A{i}", net, (i, 0), function=function.format(i=i)).pad("U2", f"B{i}", net, (i, 20))
        b.track(net, [(i, 0), (i, 20)])
    board = b.build()
    feet = tuple(f.model_copy(update={"value": part}) if f.refdes == "U1" else f for f in board.footprints)
    return board.model_copy(update={"footprints": feet})


@pytest.mark.parametrize("function", ["IO_L1P_T0L_N0_{i}_66", "PS_DDR_DQ{i}_504"])
@pytest.mark.parametrize(
    ("extra", "pack", "addr_ps"), [(("BG0", "ACT_N"), "ddr4", 8.0), (("RAS_N",), "ultrascale-ddr3", 8.0)]
)
def test_packs_of_both_controllers(function: str, extra: tuple[str, ...], pack: str, addr_ps: float) -> None:
    """The processor's DDR controller has the limits of the logic's (UG583, "PL and PS"), unlike the Zynq-7000."""
    board = _board("XCZU3EG-1SBVA484E", extra, function)
    result = build(board, "x.kicad_pcb")
    assert result.packs == [pack, "ultrascale"] and "family: ultrascale" in result.text
    spec = resolve(constraints_from_data(yaml.safe_load(result.text)), board)[0].spec
    groups = {g.name: g for g in spec.groups}
    assert groups["ADDR_CMD"].max_skew is not None and groups["ADDR_CMD"].max_skew.value == addr_ps
    assert groups["DQ_lane1"].max_skew is not None and groups["DQ_lane1"].max_skew.value == 10.0


@pytest.mark.parametrize(("part", "pack"), [("XC7Z020-1CLG400C", "zynq-ps-ddr3"), ("XC7A35T-1CSG324C", "ddr3")])
def test_older_parts_keep_their_packs(part: str, pack: str) -> None:
    result = build(_board(part, ("RAS_N",), "PS_DDR_DQ{i}_502"), "x.kicad_pcb")
    assert result.packs[0] == pack


def test_ddr3_values() -> None:
    """UG583 v1.29 Tables 33, 34 (component) and 40, 41 (DIMM); Tables 29 to 31 (impedance)."""
    pack = load_pack(find_pack("ultrascale-ddr3"))
    cases: tuple[tuple[Topology, tuple[float, float]], ...] = (
        ("component", (-149.0, 1796.0)),
        ("dimm", (-150.0, 150.0)),
    )
    for topology, lag in cases:
        t = {x.name: x for x in pack.for_topology(topology).templates}
        limits = [t["dq_lane"].max_skew, t["addr_cmd"].max_skew, t["diff_pair"].max_pair_skew]
        limits += [t["dqs_pair"].max_pair_skew, t["dqs_pair"].min_clock_lag, t["dqs_pair"].max_clock_lag]
        assert [x.value for x in limits if x] == [10.0, 8.0, 2.0, 2.0, *lag]
        assert all(x.verified and x.source and "UG583" in x.source.document for x in t.values())
    assert [z.target.value for z in pack.impedance] == [39.0, 36.0, 50.0, 76.0, 86.0]
