# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-23/01: the Lattice ECP5 DDR3 pack and x16 L/U lane names (D-120)."""

from __future__ import annotations

import fnmatch
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.constraints import constraints_from_data, load_constraints
from skewgate.constraints.packs import derive_groups, find_pack, load_pack, resolve
from skewgate.constraints.schema import Derive, DeriveMember

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "boards" / "butterstick" / "ButterStick.kicad_pcb"
PREFIX = "/FPGA-DDR3L/"


def test_pack_validates_and_cites() -> None:
    pack = load_pack(find_pack("ecp5-ddr3"))
    assert pack.pack.name == "ecp5-ddr3"
    for t in pack.templates:
        assert t.verified and t.source is not None and "FPGA-TN-02038" in t.source.document, t.name
    assert {d.name for d in pack.derive} == {"DQ_lane{lane}", "DQS_lanes", "DQS_pairs", "ADDR_CMD", "CK_pairs"}


def test_lane_names() -> None:
    pack = load_pack(find_pack("ecp5-ddr3"))
    nets = [f"M_DQ{i}" for i in range(16)] + ["M_LDM", "M_UDM", "M_XDM", "M_LDQS_P", "M_LDQS_N", "M_UDQS_P", "M_UDQS_N"]
    lanes = next(d for d in pack.derive if d.name == "DQ_lane{lane}")
    groups, notes = derive_groups(pack, lanes, nets, "M_")
    assert [g.name for g in groups] == ["DQ_lane0", "DQ_lane1"]
    assert "M_LDM" in groups[0].nets and "M_UDM" in groups[1].nets
    assert all("M_XDM" not in g.nets for g in groups)  # a name outside lane_names is not taken
    assert groups[0].relative_to == "M_LDQS" and groups[1].relative_to == "M_UDQS" and not notes


def test_numbered_lanes_still_work() -> None:
    pack = load_pack(find_pack("ecp5-ddr3"))
    nets = [f"DQ{i}" for i in range(8)] + ["DM0", "DQS0_P", "DQS0_N"]
    lanes = next(d for d in pack.derive if d.name == "DQ_lane{lane}")
    groups, _ = derive_groups(pack, lanes, nets)
    assert len(groups) == 1 and "DM0" in groups[0].nets and groups[0].relative_to == "DQS0"


def test_lane_name_defaults_to_number() -> None:
    pack = load_pack(find_pack("ecp5-ddr3"))
    member = DeriveMember(regex=r"N(?P<lane>\d)")
    derive = Derive(template="dq_lane", name="G{lane}", relative_to="S{lane_name}", members=(member,))
    groups, _ = derive_groups(pack, derive, ["N1", "S1"])
    assert groups[0].relative_to == "S1"


def test_butterstick_groups_equal_the_hand_written_ones() -> None:
    if not BOARD.is_file():
        pytest.skip("ButterStick.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    board = load_board(BOARD)
    data = {
        "version": 1,
        "includes": ["ecp5-ddr3"],
        "prefixes": {"ecp5-ddr3": PREFIX},
        "endpoints": {"*": ["U4", "U11"]},
    }
    ours, notes = resolve(constraints_from_data(data), board)
    theirs, _ = resolve(load_constraints(BOARD.parent / "constraints.yaml"), board)
    nets = [n.name for n in board.nets]

    def matched(globs: tuple[str, ...]) -> set[str]:
        return {n for n in nets if any(fnmatch.fnmatchcase(n, g) for g in globs)}

    mine = {g.name: g for g in ours.spec.groups}
    for g in theirs.spec.groups:
        if g.name in ("DDR3_T2", "ADDR_CMD_R1", "CK_pairs_R1"):  # board entries (T2 reference, rank 1; D-129)
            continue
        m = mine[g.name]
        assert (m.relative_to, m.max_skew, m.max_pair_skew, m.pairs) == (
            g.relative_to,
            g.max_skew and m.max_skew and g.max_skew.model_copy(update={"source": m.max_skew.source}),
            g.max_pair_skew
            and m.max_pair_skew
            and g.max_pair_skew.model_copy(update={"source": m.max_pair_skew.source}),
            g.pairs,
        ), g.name
        if g.name == "ADDR_CMD":  # the board file measures rank 0 only (step 03 keeps it)
            assert matched(m.nets) - matched(g.nets) == {PREFIX + x for x in ("CS1", "CKE1", "ODT1")}
        elif g.name == "CK_pairs":  # rank 0 pair only since phase-25/02 (D-130)
            assert matched(m.nets) - matched(g.nets) == {PREFIX + x for x in ("CK1_P", "CK1_N")}
        else:
            assert matched(m.nets) == matched(g.nets), g.name
    assert notes == []
