# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-52/02 (D-237): init on LPDDR4 buses, from net names and from the balls of the 200-ball package."""

from __future__ import annotations

import fnmatch
import re
from collections import Counter

import pytest
import yaml

from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.init import InitResult, build
from skewgate.constraints.lpballs import LPDDR4_BALLS, lpddr4s, memories
from skewgate.constraints.packs import resolve
from skewgate.constraints.pairs import find_pair
from skewgate.constraints.schema import Group
from tests.fixtures.builder import BoardBuilder

type Named = dict[str, str]  # function -> net


def _board(name: str = "/w{i}", channels: str = "AB", shared: bool = False, value: str = "SoC") -> tuple[Board, Named]:
    b = BoardBuilder()
    net_of = _add(b, name, channels, shared)
    return b.value("U1", value).build(), net_of


def _add(
    b: BoardBuilder,
    name: str,
    channels: str = "AB",
    shared: bool = False,
    ref: str = "U2",
    cut: str = "",
    balls: Named = LPDDR4_BALLS,
) -> Named:
    """One memory and its controller. `name` may use {f}, the function, and {i}, a number; `shared`: one set of
    commands for both channels; nets of functions that start with `cut` have a series resistor."""
    net_of = dict[str, str]()
    for i, (ball, f) in enumerate(balls.items()):
        rail = {"VSS": "GND", "VDD": f[:4]}.get(f[:3])
        channel = re.search(r"_([AB])(?:_[PN])?$", f)
        if rail or not channel or channel[1] not in channels or f[:3] == "CS1" or f[:4] == "CKE1":
            b.pad(ref, ball, rail or f"nc-{ref}-{ball}", (0, i))
            continue
        same = re.sub(r"_B(?=_|$)", "_A", f) if shared and f[0] == "C" else f
        stem, side = (same[:-2], same[-1]) if same[-2:] in ("_P", "_N") else (same, "")
        number = list(balls.values()).index(f"{stem}_P" if side else same)
        shown = re.sub(r"_A$", "", stem) if shared and f[0] == "C" else stem
        net = name.format(f=shown, i=number) + (f"_{side}" if side else "")
        net_of[f] = net
        far = f"{net[: -len(side) - 1]}_R_{side}" if side else f"{net}_R"
        if cut and f.startswith(cut):
            b.pad(f"R{ref}{i}", "1", net, (40, i)).pad(f"R{ref}{i}", "2", far, (41, i)).value(f"R{ref}{i}", "10")
        b.pad(ref, ball, net, (0, i)).pad("U1", f"{ref}-{i}", far if cut and f.startswith(cut) else net, (90, i))
    return net_of


def _made(board: Board) -> tuple[InitResult, dict[str, tuple[set[str], Group]], list[str]]:
    result = build(board, "b.kicad_pcb")
    c, notes = resolve(constraints_from_data(yaml.safe_load(result.text)), board)
    names = [n.name for n in board.nets]
    return (
        result,
        {g.name: ({n for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets)}, g) for g in c.spec.groups},
        notes,
    )


def _check(board: Board, net: Named, channels: str = "AB") -> InitResult:
    """Every byte, strobe, mask, command and clock of the balls is in a group with the right reference."""
    result, groups, _ = _made(board)
    assert result.packs[0] == "lpddr4", result.notes
    names = {n.name for n in board.nets}
    clocks = {c: {net[f"CK_{c}_P"], net[f"CK_{c}_N"]} for c in channels}
    for c in channels:
        for k in (0, 1):
            want = {net[f"DQ{8 * k + i}_{c}"] for i in range(8)} | {net[f"DMI{k}_{c}"]}
            strobe = {net[f"DQS{k}_{c}_P"], net[f"DQS{k}_{c}_N"]}
            (lane,) = [g for nets, g in groups.values() if nets == want]
            assert lane.relative_to and set(find_pair(lane.relative_to, names) or ()) == strobe
            assert lane.max_skew and lane.max_skew.value == 5.0
            (pair,) = [g for nets, g in groups.values() if nets == strobe]
            assert pair.clock and set(find_pair(pair.clock, names) or ()) == clocks[c]
        commands = {n for f, n in net.items() if re.fullmatch(rf"C[AKS][E\d]\d?_{c}", f)}
        timed = [
            nets
            for nets, g in groups.values()
            if g.relative_to and set(find_pair(g.relative_to, names) or ()) == clocks[c]
        ]
        assert len(commands) == 8 and commands <= set[str]().union(*timed)
    return result


def test_the_table() -> None:
    assert len(LPDDR4_BALLS) == 200
    count = Counter(LPDDR4_BALLS.values())
    signals = {f: n for f, n in count.items() if re.search(r"_[AB](_[PN])?$", f)}
    assert set(signals.values()) == {1} and len(signals) == 2 * (16 + 2 + 4 + 2 + 6 + 4)
    swap = {"A": "B", "B": "A"}  # channel B mirrors channel A about the middle of the package
    rows = ["A", "B", "C", "D", "E", "F", "G", "H", "J", "K", "N", "P", "R", "T", "U", "V", "W", "Y", "AA", "AB"]
    for ball, f in LPDDR4_BALLS.items():
        if m := re.search(r"_([AB])(?=_[PN]$|$)", f):
            row, column = re.fullmatch(r"([A-Z]+)(\d+)", ball).groups()  # type: ignore[union-attr]
            other = f"{rows[len(rows) - 1 - rows.index(row)]}{column}"
            assert LPDDR4_BALLS[other] == f[: m.start()] + "_" + swap[m[1]] + f[m.end() :]


@pytest.mark.parametrize("name", ["/w{i}", "Net-(U1-P{i})", "/mem/{i}X"])
@pytest.mark.parametrize("shared", [False, True])
def test_names_that_say_nothing(name: str, shared: bool) -> None:
    board, net = _board(name, shared=shared)
    result = _check(board, net)
    assert yaml.safe_load(result.text)["names"] and any("net names do not give" in n for n in result.notes)
    assert memories(board) == {"U2"} and lpddr4s(board)[0].channels == "AB"


@pytest.mark.parametrize("shared", [False, True])
def test_usual_names_need_no_list(shared: bool) -> None:
    board, net = _board("LP4_{f}", shared=shared)
    made = yaml.safe_load(_check(board, net).text)
    assert "names" not in made and made["prefixes"] == {"lpddr4": "LP4_"} and made["endpoints"]["*"] == ["U1", "U2"]


def test_one_channel() -> None:
    board, net = _board(channels="A")
    _check(board, net, "A")
    assert lpddr4s(board)[0].channels == "A"


def test_names_of_a_controller_with_address_pins() -> None:
    """AMD's PS: A0 to A5 and A10 to A15 are the CA nets of the channels (UG583 Table 47): no DDR3 bus."""
    board, net = _board("PS_{f}")
    new = {net[f"CA{i}_{c}"]: f"PS_A{i + k}" for i in range(6) for c, k in (("A", 0), ("B", 10))}
    new |= {net[f"DQ{i}_{c}"]: f"PS_DQ{i + k}" for i in range(16) for c, k in (("A", 0), ("B", 16))}
    new |= {net[f"DMI{i}_{c}"]: f"PS_DM{i + k}" for i in (0, 1) for c, k in (("A", 0), ("B", 2))}
    for s in "PN":
        new |= {net[f"DQS{i}_{c}_{s}"]: f"PS_DQS{i + k}_{s}" for i in (0, 1) for c, k in (("A", 0), ("B", 2))}
        new |= {net[f"CK_{c}_{s}"]: f"PS_CK{k}_{s}" for c, k in (("A", 0), ("B", 1))}
    b = BoardBuilder()
    for f in board.footprints:
        for p in f.pads:
            b.pad(f.refdes, p.pin, new.get(p.net or "", p.net), (p.position.x, p.position.y))
    _check(b.build(), {f: new.get(n, n) for f, n in net.items()})


@pytest.mark.parametrize("name", ["X{n}_{{f}}", "/x{n}w{{i}}"])
def test_two_memories_on_one_controller(name: str) -> None:
    b = BoardBuilder()
    nets = [_add(b, name.format(n=n), ref=f"U{n + 2}") for n in (0, 1)]
    board = b.value("U1", "SoC").build()
    for net in nets:
        _check(board, net)


@pytest.mark.parametrize("name", ["LP4_{f}", "/w{i}"])
def test_a_clock_with_series_resistors(name: str) -> None:
    b = BoardBuilder()
    net = _add(b, name, cut="CK_")
    _check(b.value("U1", "SoC").build(), net)


def _renamed(board: Board, new: Named) -> Board:
    b = BoardBuilder()
    for f in board.footprints:
        for p in f.pads:
            b.pad(f.refdes, p.pin, new.get(p.net or "", p.net), (p.position.x, p.position.y))
    return b.build()


@pytest.mark.parametrize("form", ["{x}_{s}_{c}", "{x}{S}_{C}"])
def test_side_before_the_channel(form: str) -> None:
    """DQS0_t_a and DQS0P_A are pairs by name (fifth blind round)."""
    board, net = _board("LP4_{f}")
    sides = {"P": ("t", "P"), "N": ("c", "N")}
    new = dict[str, str]()
    for f, n in net.items():
        if m := re.fullmatch(r"(DQS\d|CK)_([AB])_([PN])", f):
            low, up = sides[m[3]]
            new[n] = "LP4_" + form.format(x=m[1], s=low, S=up, c=m[2].lower(), C=m[2])
    result = _check(_renamed(board, new), {f: new.get(n, n) for f, n in net.items()})
    assert not any("no pair by name" in n for n in result.notes)


def test_strobes_that_end_at_the_memory() -> None:
    """The data nets of channel B count without its strobes, and init says which are missing."""
    board, net = _board("LP4_{f}")
    b = BoardBuilder()
    for f in board.footprints:
        for p in f.pads:
            b.pad(
                f.refdes,
                p.pin,
                "nc-" + p.pin if f.refdes == "U1" and (p.net or "").startswith("LP4_DQS1_B") else p.net,
                (p.position.x, p.position.y),
            )
    cut = b.build()
    assert lpddr4s(cut)[0].channels == "AB"
    result, groups, _ = _made(cut)
    assert any(n.startswith("U2: DQS1_B of the memory reach no other part") for n in result.notes)
    want = {net[f"DQ{i}_B"] for i in range(8, 16)} | {net["DMI1_B"]}
    assert want in [nets for nets, _ in groups.values()]


ADDRESSES = [f"H_A{i}" for i in range(13)]


@pytest.mark.parametrize(
    ("extra", "packs", "note"),
    [
        ([], [], "strobe pair or addresses"),
        (["H_DQS"], [], "strobe pair or addresses"),  # a PSRAM, sixth blind round
        (["H_DQS_P", "H_DQS_N"], ["ddr3"], None),
        (ADDRESSES, [], "SDR SDRAM"),
        (["H_DQS", *ADDRESSES], ["ddr3"], None),
        (["H_DQ_S0", *ADDRESSES], ["ddr3"], None),
    ],
)
def test_eight_data_nets_alone_are_no_dram(extra: list[str], packs: list[str], note: str | None) -> None:
    """HyperRAM and PSRAM have no strobe pair and no addresses, SDR SDRAM has no strobe (D-238, D-246)."""
    b = BoardBuilder()
    for i, n in enumerate([*(f"H_DQ{i}" for i in range(8)), "H_CKP", "H_CKN", "H_RWDS", *extra]):
        b.pad("U1", str(i), n, (0, i)).pad("U2", str(i), n, (9, i))
    result = build(b.build(), "b.kicad_pcb")
    said = [n for n in result.notes if "no memory pack" in n]
    assert result.packs == packs and [note in n for n in said if note] == ([True] if note else [])


@pytest.mark.parametrize(("value", "told"), [("XCZU3EG-SBVA484", False), ("XC7A100T", True), ("SoC", True)])
def test_whose_limits_they_are(value: str, told: bool) -> None:
    result = build(_board("LP4_{f}", value=value)[0], "b.kicad_pcb")
    assert result.packs[0] == "lpddr4"
    assert any(n.startswith("memory pack lpddr4: its limits are AMD's") for n in result.notes) == told


@pytest.mark.parametrize("last", [6, 9])
def test_other_memories_with_command_nets_get_no_pack(last: int) -> None:
    b = BoardBuilder()
    nets = [f"D_DQ{i}" for i in range(16)] + [f"D_CA{i}" for i in range(last + 1)] + ["D_DQS0_P", "D_DQS0_N"]
    for i, n in enumerate(nets):
        b.pad("U1", str(i), n, (0, i)).pad("U2", str(i), n, (9, i))
    result = build(b.build(), "b.kicad_pcb")
    assert result.packs == [] and any(f"D_CA0 to CA{last}" in n for n in result.notes)
