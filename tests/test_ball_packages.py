# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-51/01, 02 (D-232): DDR3 x8, DDR4 x16 and DDR4 x8 buses from the memory's balls."""

from __future__ import annotations

import fnmatch

import pytest
import yaml

from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.balls import COMMANDS, PACKAGES, drams
from skewgate.constraints.init import build
from skewgate.constraints.packs import resolve
from skewgate.constraints.pairs import find_pair
from skewgate.constraints.schema import Group
from tests.fixtures.builder import BoardBuilder

SUPPLY = {"VSS": "GND", "VDD": "VDDQ", "VPP": "VPP"}
OPEN = ("ZQ", "TEN", "ALERT", "VREF", "RESET", "-")


def _builder(
    kind: str, chips: int = 2, skip: tuple[str, ...] = (), tied: tuple[str, ...] = ()
) -> tuple[BoardBuilder, dict[tuple[str, str], str]]:
    """`chips` memories with their own data and common commands; no net name says anything. (part, function) -> net."""
    balls, letters = PACKAGES[kind]
    b, net_of, number = BoardBuilder(), dict[tuple[str, str], str](), dict[str, int]()
    data = {f"DQ{i}" for i in range(16)} | {f"{x}{f}" for x in letters for f in ("DQS", "DM")}
    for k in range(chips):
        for i, (ball, f) in enumerate(balls.items()):
            if f[:3] in SUPPLY:
                b.pad(f"U{k + 2}", ball, SUPPLY[f[:3]], (20 * k, i))
                continue
            if f.startswith(OPEN) or f in skip:
                b.pad(f"U{k + 2}", ball, f"nc{k}-{ball}", (20 * k, i))
                continue
            if f in tied:
                b.pad(f"U{k + 2}", ball, f"tie{k}", (20 * k, i)).pad(f"R{k}", "1", f"tie{k}", (20 * k + 5, i))
                b.pad(f"R{k}", "2", "GND", (20 * k + 6, i))
                continue
            stem = f.rstrip("/")
            wire = number.setdefault(f"{stem}{k if stem in data else ''}", len(number))
            net = f"/w{wire}" + (("-" if f.endswith("/") else "+") if f"{stem}/" in balls.values() else "")
            net_of[f"U{k + 2}", f] = net
            b.pad(f"U{k + 2}", ball, net, (20 * k, i))
            if k == 0 or stem in data:
                b.pad("U1", f"P{k}-{i}", net, (90, i + 100 * k))
    return b, net_of


def _board(
    kind: str, chips: int = 2, skip: tuple[str, ...] = (), tied: tuple[str, ...] = ()
) -> tuple[Board, dict[tuple[str, str], str]]:
    b, net_of = _builder(kind, chips, skip, tied)
    return b.build(), net_of


def _groups(board: Board) -> tuple[dict[str, Group], dict[str, set[str]], str]:
    text = build(board, "x.kicad_pcb").text
    groups = resolve(constraints_from_data(yaml.safe_load(text)), board)[0].spec.groups
    names = [n.name for n in board.nets]
    return (
        {g.name: g for g in groups},
        {g.name: {n for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets)} for g in groups},
        text,
    )


@pytest.mark.parametrize("kind", ["ddr3 x8", "ddr4 x16", "ddr4 x8"])
def test_bus_from_the_balls(kind: str) -> None:
    board, net = _board(kind)
    letters = PACKAGES[kind][1]
    assert [(d.refdes, d.letters) for d in drams(board)] == [("U2", letters), ("U3", letters)]
    groups, nets, text = _groups(board)
    names = {n.name for n in board.nets}
    assert f"includes: [{kind[:4]}]" in text
    lanes = {k: v for k, v in nets.items() if k.startswith("DQ_lane")}
    want = [
        {*(net[ref, f"DQ{8 * b + i}"] for i in range(8)), net[ref, f"{x}DM"]}
        for ref in ("U2", "U3")
        for b, x in enumerate(letters)
    ]
    assert len(lanes) == len(want) and all(w in lanes.values() for w in want)
    for ref in ("U2", "U3"):
        command = {n for (r, f), n in net.items() if r == ref and COMMANDS.fullmatch(f)}
        clock = {net[ref, "CK"], net[ref, "CK/"]}
        mine = [g for g in groups.values() if nets[g.name] == command]
        assert mine and all(set(find_pair(g.relative_to or "", names) or ()) == clock for g in mine)
        for x in letters:
            pair = {net[ref, f"{x}DQS"], net[ref, f"{x}DQS/"]}
            lane = next(k for k, v in lanes.items() if net[ref, "DQ8" if x == "U" else "DQ0"] in v)
            assert set(find_pair(groups[lane].relative_to or "", names) or ()) == pair


def test_each_package_fits_itself_only() -> None:
    """DDR3 and DDR4 have the same balls: the supplies tell them apart."""
    for kind, (_, letters) in PACKAGES.items():
        board, net = _board(kind, chips=1)
        found = drams(board)
        assert [d.letters for d in found] == [letters]
        assert found[0].nets["DQ5"] == net["U2", "DQ5"] and found[0].pair("CK") == (net["U2", "CK"], net["U2", "CK/"])


def test_a_tied_off_ball_is_no_command() -> None:
    """leaf-rv1126: PAR goes to a resistor only; the group must not take it."""
    board, net = _board("ddr4 x16", chips=1, tied=("PAR",))
    assert drams(board)[0].nets["PAR"] == "tie0"
    _, nets, text = _groups(board)
    assert "tie0" not in text and "tie0" not in set().union(*nets.values()) and net["U2", "A3"] in nets["ADDR_CMD"]


def test_an_unfinished_bus_keeps_its_commands() -> None:
    """SDR_Gen2: the address nets go to their terminations and not yet to the FPGA."""
    address = tuple(f for f in PACKAGES["ddr3 x8"][0].values() if f[0] in "AB" or f in ("RAS", "CAS", "WE", "CS"))
    balls = {f: b for b, f in PACKAGES["ddr3 x8"][0].items()}
    b = _builder("ddr3 x8", chips=1, skip=address)[0]
    for i, f in enumerate(address):
        b.pad(f"R{i}", "1", f"nc0-{balls[f]}", (5, i)).pad(f"R{i}", "2", "VTT", (6, i))
    _, nets, _ = _groups(b.build())
    assert {f"nc0-{balls[f]}" for f in address} <= nets["ADDR_CMD"]


def test_four_bit_parts_are_not_read() -> None:
    """An x4 part has the balls of x8 with DQ4 to DQ7 not connected."""
    assert drams(_board("ddr4 x8", chips=1, skip=("DQ4", "DQ5", "DQ6", "DQ7"))[0]) == []
