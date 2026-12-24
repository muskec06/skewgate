# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-47/03a (D-216): KiCad's other pair names (CK+, CK-), active-low names with # and planes with a few tracks."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from skewgate.board.model import Fill
from skewgate.checks.t2.fpga_pins import norm
from skewgate.constraints import constraints_from_data
from skewgate.constraints.init import build, layer_roles
from skewgate.constraints.packs import resolve
from skewgate.constraints.pairs import complement, is_net_or_pair, pair_base, partner, same_pair
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder


def test_plus_and_minus_are_a_pair() -> None:
    assert complement("/PS_DDR/DDR_CK+") == "/PS_DDR/DDR_CK-" and complement("CK-") is None
    assert is_net_or_pair("CK", {"CK+", "CK-"}) and not is_net_or_pair("CK", {"CK+"})
    assert partner("CK-", {"CK+", "CK-"}) == "CK+" and same_pair("CK-", "CK+")
    assert [pair_base(n) for n in ("CK_P", "CK_T", "CK+")] == ["CK"] * 3


def test_number_and_bare_letter() -> None:
    """phase-49/02a (D-224): DQS_P0/DQS_N0 and SDQS0P/SDQS0N are the pairs DQS0 and SDQS0."""
    for true, other, base in (
        ("/D/DDR_DQS_P0", "/D/DDR_DQS_N0", "/D/DDR_DQS0"),
        ("DQS_T12", "DQS_C12", "DQS12"),
        ("DQSP1", "DQSN1", "DQS1"),
        ("/D/SDQS0P", "/D/SDQS0N", "/D/SDQS0"),
        ("SCKP", "SCKN", "SCK"),
    ):
        names = {true, other}
        assert complement(true) == other and complement(other) is None and pair_base(true) == base
        assert is_net_or_pair(base, names) and partner(other, names) == true and partner(true, names) == other
        assert same_pair(other, true) and not is_net_or_pair(base, {true})
    assert complement("P0") is None and complement("P") is None and partner("LOOP", {"LOOP"}) is None


@pytest.mark.parametrize("form", ["DQS_{s}{n}", "DQS{n}{s}", "DQS{s}{n}"])
@pytest.mark.parametrize(
    ("part", "pack"),
    [("XC7A100T", "ddr3"), ("LFE5UM-85F", "ecp5-ddr3"), ("XCZU3EG", "ddr4"), ("XCZU3EG", "ultrascale-ddr3")],
)
def test_lanes_find_such_strobes(part: str, pack: str, form: str) -> None:
    b = BoardBuilder()
    strobes = [form.format(s=s, n=n) for n in (0, 1) for s in "PN"]
    nets = [*(f"DQ{i}" for i in range(16)), *strobes, *(f"A{i}" for i in range(12)), "CKP", "CKN"]
    for i, net in enumerate([*nets, "ACT_N" if pack == "ddr4" else "WE_N"]):
        b.pad("U1", f"A{i}", net, (i, 0)).pad("U2", f"B{i}", net, (i, 20)).track(net, [(i, 0), (i, 20)])
    board = b.build()
    feet = tuple(f.model_copy(update={"value": part}) if f.refdes == "U1" else f for f in board.footprints)
    board = board.model_copy(update={"footprints": feet})
    result = build(board, "x.kicad_pcb")
    assert result.packs[0] == pack
    spec, notes = resolve(constraints_from_data(yaml.safe_load(result.text)), board)
    groups = {g.name: g for g in spec.spec.groups}
    assert [groups[f"DQ_lane{n}"].relative_to for n in (0, 1)] == ["DQS0", "DQS1"]
    assert groups["ADDR_CMD"].relative_to == "CK" and not any("no DQS" in n for n in notes)
    paired = {n for g in groups.values() if g.pairs or g.max_pair_skew for n in g.nets}
    assert {*strobes, "CKP", "CKN"} <= paired


@pytest.mark.parametrize(
    ("net", "port"),
    [("/PS_GTR/REFCLK+", "refclk_p"), ("REFCLK-", "refclk_n"), ("DDR_CS#", "ddr_cs_n"), ("+1V2", "1v2")],
)
def test_ports_of_such_nets(net: str, port: str) -> None:
    assert norm(net) == norm(port)


@pytest.mark.parametrize(
    ("part", "extra", "pack"),
    [
        ("XCZU3EG", ("BG0", "ACT#", "CS#", "RAS#", "A16"), "ddr4"),
        ("XCZU3EG", ("BA0", "CS#", "RAS#", "WE#"), "ultrascale-ddr3"),
        ("XC7A100T", ("BA0", "CS#", "RAS#", "WE#"), "ddr3"),
        ("LFE5UM-85F", ("BA0", "CS#", "RAS#", "WE#"), "ecp5-ddr3"),
    ],
)
def test_groups_and_findings(part: str, extra: tuple[str, ...], pack: str, tmp_path: Path) -> None:
    """CS# belongs to the command group; the lane has its strobe, the group its clock; CK- is 1 mm longer than CK+."""
    b = BoardBuilder()
    nets = [*(f"M_DQ{i}" for i in range(8)), "M_DQS0+", "M_DQS0-", *(f"M_A{i}" for i in range(12))]
    for i, net in enumerate([*nets, "M_CK+", "M_CK-", *(f"M_{x}" for x in extra)]):
        end = 21 if net == "M_CK-" else 20
        b.pad("U1", f"A{i}", net, (i, 0)).pad("U2", f"B{i}", net, (i, end)).track(net, [(i, 0), (i, end)])
    board = b.build()
    feet = tuple(f.model_copy(update={"value": part}) if f.refdes == "U1" else f for f in board.footprints)
    board = board.model_copy(update={"footprints": feet})
    result = build(board, "x.kicad_pcb")
    assert result.packs[0] == pack and not any("fit no" in n for n in result.notes)
    groups = {g.name: g for g in resolve(constraints_from_data(yaml.safe_load(result.text)), board)[0].spec.groups}
    assert groups["DQ_lane0"].relative_to == "M_DQS0" and groups["ADDR_CMD"].relative_to == "M_CK"
    assert "M_CS#" in groups["ADDR_CMD"].nets
    path = tmp_path / "c.yaml"
    path.write_text(result.text)
    pair = [f for f in run_board(board, "x", 1, path).findings if f.rule_id == "t1.pair_skew"]
    assert len(pair) == 1 and "pair M_CK (+ minus -) -" in pair[0].message


@pytest.mark.parametrize(("length", "role"), [(1.0, "plane"), (8.0, "mixed")])
def test_plane_with_many_short_tracks(length: float, role: str) -> None:
    """Ten nets with short pieces on a ground plane leave it a plane; as many long tracks do not."""
    b = BoardBuilder()
    b.pad("U1", "1", "GND", (0, 0)).pad("U2", "1", "GND", (40, 40)).zone("GND", "In1.Cu", ((0, 0), (40, 40)))
    for i in range(10):
        b.track(f"S{i}", [(2, 2 + 3 * i), (2 + length, 2 + 3 * i)], "In1.Cu", 0.1)
    board = b.build()
    fill = Fill(layer="In1.Cu", xy=(0, 0, 40, 0, 40, 40, 0, 40))
    board = board.model_copy(update={"zones": tuple(z.model_copy(update={"fills": (fill,)}) for z in board.zones)})
    assert layer_roles(board) == [("In1.Cu", role, ["GND"])]
