# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""What the nets of a DDR3 or DDR4 bus are on the memory's balls, where their names say something else (D-226).

An x16 SDRAM in the 96-ball package and an x8 one in the 78-ball package have the same function on the same ball whoever
makes them; DDR3 and DDR4 share the balls and differ in where the supplies are (D-232). `aliases` compares the
groups that init made from net names with the balls and returns pack-style names for the nets of a bus that does not
agree.
"""

from __future__ import annotations

import fnmatch
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from skewgate.board.model import Arc, Board, Pad, Segment, Via, Zone
from skewgate.constraints.pairs import find_pair, pair_base
from skewgate.constraints.schema import Group

# JEDEC JESD79-3 names, x16 balls, columns 1 2 3 7 8 9 (`/`: the complement of a pair; ODT1, CKE1, CS1: two-die
# parts). Read from the pin functions of MT41K256M16 and AS4C256M16D3 symbols on three boards; six more parts agree.
_X16 = """
A VDDQ DQ13 DQ15 DQ12 VDDQ VSS
B VSSQ VDD VSS UDQS/ DQ14 VSSQ
C VDDQ DQ11 DQ9 UDQS DQ10 VDDQ
D VSSQ VDDQ UDM DQ8 VSSQ VDD
E VSS VSSQ DQ0 LDM VSSQ VDDQ
F VDDQ DQ2 LDQS DQ1 DQ3 VSSQ
G VSSQ DQ6 LDQS/ VDD VSS VSSQ
H VREFDQ VDDQ DQ4 DQ7 DQ5 VDDQ
J ODT1 VSS RAS CK VSS CKE1
K ODT VDD CAS CK/ VDD CKE
L CS1 CS WE A10 ZQ -
M VSS BA0 BA2 A15 VREFCA VSS
N VDD A3 A0 A12 BA1 VDD
P VSS A5 A2 A1 A4 VSS
R VDD A7 A9 A11 A6 VDD
T VSS RESET A13 A14 A8 VSS
"""
# JESD79-3 names, x8. Read from three symbols of MT41K512M8 and MT41K256M8; `-`: no connection, or TDQS#.
_DDR3_X8 = """
A VSS VDD - - VSS VDD
B VSS VSSQ DQ0 DM VSSQ VDDQ
C VDDQ DQ2 DQS DQ1 DQ3 VSSQ
D VSSQ DQ6 DQS/ VDD VSS VSSQ
E VREFDQ VDDQ DQ4 DQ7 DQ5 VDDQ
F - VSS RAS CK VSS -
G ODT VDD CAS CK/ VDD CKE
H - CS WE A10 ZQ -
J VSS BA0 BA2 A15 VREFCA VSS
K VDD A3 A0 A12 BA1 VDD
L VSS A5 A2 A1 A4 VSS
M VDD A7 A9 A11 A6 VDD
N VSS RESET A13 A14 A8 VSS
"""
# JESD79-4 names, x16; A14, A15 and A16 are also WE, CAS and RAS. Read from symbols of MT40A512M16TD and MT40A1G16TB and
# the pin functions of K4A4G165WE on a board.
_DDR4_X16 = """
A VDDQ VSSQ DQ8 UDQS/ VSSQ VDDQ
B VPP VSS VDD UDQS DQ9 VDD
C VDDQ DQ12 DQ10 DQ11 DQ13 VSSQ
D VDD VSSQ DQ14 DQ15 VSSQ VDDQ
E VSS UDM VSSQ LDM VSSQ VSS
F VSSQ VDDQ LDQS/ DQ1 VDDQ ZQ
G VDDQ DQ0 LDQS VDD VSS VDDQ
H VSSQ DQ4 DQ2 DQ3 DQ5 VSSQ
J VDD VDDQ DQ6 DQ7 VDDQ VDD
K VSS CKE ODT CK CK/ VSS
L VDD A14 ACT CS A16 VDD
M VREFCA BG0 A10 A12 A15 VSS
N VSS BA0 A4 A3 BA1 TEN
P RESET A6 A0 A1 A5 ALERT
R VDD A8 A2 A9 A7 VPP
T VSS A11 PAR - A13 VDD
"""
# x8, read from symbols of H5AN8G8NAFR and MT40A1G8SA; ODT1, CKE1, CS1 are chip numbers C2, C0, C1 on stacks.
_DDR4_X8 = """
A VDD VSSQ - DM VSSQ VSS
B VPP VDDQ DQS/ DQ1 VDDQ ZQ
C VDDQ DQ0 DQS VDD VSS VDDQ
D VSSQ DQ4 DQ2 DQ3 DQ5 VSSQ
E VSS VDDQ DQ6 DQ7 VDDQ VSS
F VDD ODT1 ODT CK CK/ VDD
G VSS CKE1 CKE CS CS1 TEN
H VDD A14 ACT A15 A16 VSS
J VREFCA BG0 A10 A12 BG1 VDD
K VSS BA0 A4 A3 BA1 VSS
L RESET A6 A0 A1 A5 ALERT
M VDD A8 A2 A9 A7 VPP
N VSS A11 PAR A17 A13 VDD
"""


def table(text: str, columns: Sequence[str] = "123789") -> dict[str, str]:
    """Ball -> function, from rows of a ball map."""
    rows = [row.split() for row in text.split("\n") if row]
    return {f"{row[0]}{col}": f for row in rows for col, f in zip(columns, row[1:], strict=True)}


BALLS = table(_X16)
# (table, the letter before DQS and DM for each byte)
PACKAGES = {
    "ddr3 x16": (BALLS, ("L", "U")),
    "ddr3 x8": (table(_DDR3_X8), ("",)),
    "ddr4 x16": (table(_DDR4_X16), ("L", "U")),
    "ddr4 x8": (table(_DDR4_X8), ("",)),
}
COMMANDS = re.compile(r"(?:A|BA|BG)\d+|RAS|CAS|WE|ACT|PAR|(?:CS|ODT|CKE)1?")
_LOW = {"RAS", "CAS", "WE", "ACT", "CS", "CS1"}


@dataclass(frozen=True)
class Dram:
    refdes: str
    nets: dict[str, str]  # function -> net, signals with at least two pads only
    letters: tuple[str, ...] = ("L", "U")  # one for each byte: LDQS, UDQS; "" on an x8 part

    @property
    def bytes(self) -> range:
        return range(len(self.letters))

    def data(self, byte: int) -> set[str]:
        return {self.nets[f"DQ{8 * byte + i}"] for i in range(8)}

    def every(self) -> set[str]:
        return {n for b in self.bytes for n in self.data(b)}

    def pair(self, name: str) -> tuple[str, str]:
        return self.nets[name], self.nets[f"{name}/"]

    def strobe(self, byte: int) -> tuple[str, str]:
        return self.pair(f"{self.letters[byte]}DQS")

    def mask(self, byte: int) -> str | None:
        return self.nets.get(f"{self.letters[byte]}DM")

    def commands(self) -> dict[str, str]:
        return {f: n for f, n in self.nets.items() if COMMANDS.fullmatch(f)}


def supplied(on: Mapping[str, str | None], balls: dict[str, str], pads_on: Counter[str]) -> dict[str, str] | None:
    """Function -> net of the connected signals when the part has the table's supplies: VSS on one net, no VDD on it."""
    if not balls.keys() <= on.keys():
        return None
    power: dict[str, set[str]] = defaultdict(set)
    for ball, f in balls.items():
        if f.startswith(("VSS", "VDD", "VPP")) and (net := on[ball]):
            power[f[:3]].add(net)
    supply = power["VDD"] | power["VPP"]
    if len(power["VSS"]) != 1 or power["VSS"] & supply:
        return None
    rails = power["VSS"] | supply
    return {f: n for b, f in balls.items() if (n := on[b]) and f != "-" and n not in rails and pads_on[n] > 1}


def _as(
    on: dict[str, str | None], balls: dict[str, str], letters: tuple[str, ...], pads_on: Counter[str]
) -> dict[str, str] | None:
    """Function -> net when the part fits the table: supplies as in the table, data and pairs connected."""
    nets = supplied(on, balls, pads_on)
    if nets is None:
        return None
    pairs = [*(f"{x}DQS" for x in letters), "CK"]
    signals = [*(f"DQ{i}" for i in range(8 * len(letters))), *pairs, *(f"{x}/" for x in pairs)]
    return nets if all(f in nets for f in signals) and len({nets[f] for f in signals}) == len(signals) else None


def drams(board: Board) -> list[Dram]:
    """The DDR3 and DDR4 devices that fit exactly one of the packages."""
    pads_on = Counter(p.net for p in board.pads if p.net)
    out: list[Dram] = []
    for fp in sorted(board.footprints, key=lambda f: f.refdes):
        if len(fp.pads) < 78:
            continue
        on: dict[str, str | None] = {}
        for p in fp.pads:
            on[p.pin] = on.get(p.pin) or p.net
        fits = [Dram(fp.refdes, n, x) for t, x in PACKAGES.values() if (n := _as(on, t, x, pads_on)) is not None]
        if len(fits) == 1:
            out += fits
    return out


type _Chains = dict[str, tuple[str, ...]]  # net -> the nets it is joined to through series parts, itself included


def _signals(nets: Iterable[str], chains: _Chains) -> set[tuple[str, ...]]:
    return {chains.get(n, (n,)) for n in nets}


def _buses(chips: list[Dram], chains: _Chains) -> list[list[Dram]]:
    """Devices that share address or data signals are on one bus."""
    out: list[list[Dram]] = []
    for chip in chips:
        mine = _signals([*chip.commands().values(), *chip.data(0)], chains)
        near = [
            b for b in out if any(len(mine & _signals([*c.commands().values(), *c.data(0)], chains)) >= 8 for c in b)
        ]
        out = [b for b in out if b not in near] + [[*(c for b in near for c in b), chip]]
    return out


def without_ties(board: Board, refdes: str, commands: dict[str, str], chains: _Chains) -> set[str]:
    """The functions of `commands` (-> net) that reach no other part than small ones, as resistors: tied off. When most
    command nets reach nothing else, the board is not finished: none."""
    size = {f.refdes: len(f.pads) for f in board.footprints}
    on: dict[tuple[str, ...], set[str]] = defaultdict(set)
    for p in board.pads:
        if p.net and size[p.refdes] > 8:
            on[chains.get(p.net, (p.net,))].add(p.refdes)
    tied = {f for f, n in commands.items() if not on[chains.get(n, (n,))] - {refdes}}
    return set[str]() if 2 * len(tied) > len(commands) else tied


def _without_straps(chips: list[Dram], board: Board, chains: _Chains) -> list[Dram]:
    """The devices without command nets that end at a resistor: a PAR or ODT tied off is no signal of the bus. When
    most command nets reach nothing else, the board is not finished and all stay."""
    out: list[Dram] = []
    for c in chips:
        tied = without_ties(board, c.refdes, c.commands(), chains)
        out.append(replace(c, nets={f: n for f, n in c.nets.items() if f not in tied}))
    return out


def _far_end(board: Board, bus: list[Dram], chains: _Chains) -> str | None:
    """The one part besides the memories on most data nets of every device: the controller, or None."""
    chips = {c.refdes for c in bus}
    on: dict[str, set[tuple[str, ...]]] = defaultdict(set)
    for p in board.pads:
        if p.net and p.refdes not in chips:
            on[p.refdes].add(chains.get(p.net, (p.net,)))
    fits = [
        r for r, nets in on.items() if all(len(nets & _signals(c.data(b), chains)) >= 6 for c in bus for b in c.bytes)
    ]
    return min(fits, key=lambda r: (-len(on[r]), r), default=None)


def _suffixed(pair: tuple[str, str]) -> bool:
    return any(pair_base(n) != n for n in pair)


def _agrees(bus: list[Dram], groups: list[tuple[Group, set[str]]], names: set[str]) -> tuple[bool, bool]:
    """(lanes, commands) of the groups agree with the balls."""
    pairs = {g.name: find_pair(g.relative_to, names) if g.relative_to else None for g, _ in groups}
    every = {n for c in bus for n in c.every()}
    lanes = True
    for c in bus:
        for b in c.bytes:
            mask = {m} if (m := c.mask(b)) else set[str]()
            want = c.data(b)
            lanes &= any(
                want | mask <= nets and not nets & (every - want) and set(pairs[g.name] or ()) == set(c.strobe(b))
                for g, nets in groups
            )
    # the packs know no pair CK/~{CK}: such nets need a name before a pair group takes them
    lanes &= all(_suffixed(c.strobe(b)) for c in bus for b in c.bytes)
    clocks = [set(c.pair("CK")) for c in bus]
    timed = {n for g, nets in groups if set(pairs[g.name] or ()) in clocks for n in nets}
    return lanes, all(set(c.commands().values()) <= timed and _suffixed(c.pair("CK")) for c in bus)


def _cut(base: str, end: str, net: str, chains: _Chains) -> dict[str, str]:
    """The name for every net of a signal: with several a letter before the ending, RAS_A_N and RAS_B_N, whose common
    name is RAS_N."""
    signal = chains.get(net, (net,))
    return {n: f"{base}{'_' + chr(65 + i) if len(signal) > 1 else ''}{end}" for i, n in enumerate(signal)}


def _at_dram(base: str, end: str, net: str, chains: _Chains) -> dict[str, str]:
    """As _cut, but `net`, the part at the memory, keeps the plain name: a data net goes to one place."""
    return _cut(base, end, net, chains) | {net: f"{base}{end}"}


def _lane_names(bus: list[Dram], prefix: str, chains: _Chains) -> dict[str, str]:
    """Data, strobe and mask nets -> DQ<n>, DQS<k>_P/_N, DM<k>. A lane keeps the number its nets have, if any."""
    out: dict[str, str] = {}
    used: set[int] = set()
    lanes: list[tuple[Dram, int, int | None]] = []
    for c in bus:
        for b in c.bytes:
            if any(_signals(c.data(b), chains) & _signals(d.data(k), chains) for d, k, _ in lanes):
                continue  # the second rank on the same data nets
            numbers = sorted(int(m[1]) if (m := re.search(r"(\d+)\D*$", n)) else -1 for n in c.data(b))
            k = numbers[0] // 8
            own = k if numbers == list(range(8 * k, 8 * k + 8)) and k not in used else None
            used |= {own} if own is not None else set()
            lanes.append((c, b, own))
    for c, b, own in lanes:
        k = own if own is not None else next(i for i in range(len(lanes) * 2) if i not in used)
        used.add(k)
        for i in range(8):
            net = c.nets[f"DQ{8 * b + i}"]
            number = re.search(r"(\d+)\D*$", net)
            out |= _at_dram(f"{prefix}DQ{int(number[1]) if own is not None and number else 8 * k + i}", "", net, chains)
        for net, end in zip(c.strobe(b), ("_P", "_N"), strict=True):
            out |= _at_dram(f"{prefix}DQS{k}", end, net, chains)
        if mask := c.mask(b):
            out |= _at_dram(f"{prefix}DM{k}", "", mask, chains)
    return out


def _command_names(bus: list[Dram], prefix: str, chains: _Chains) -> dict[str, str]:
    """Command nets and clocks -> A<n>, RAS_N, CS<k>_N, CK<k>_P/_N; numbered when the devices have signals of their
    own."""
    of: dict[str, list[tuple[str, ...]]] = defaultdict(list)
    seen: set[tuple[str, ...]] = set()
    clocks: list[tuple[tuple[str, ...], tuple[str, ...]]] = []
    for c in bus:
        for f, net in c.commands().items():
            signal = chains.get(net, (net,))
            if signal not in seen:
                seen.add(signal)
                of[f].append(signal)
        a, b = c.pair("CK")
        clock = (chains.get(a, (a,)), chains.get(b, (b,)))
        if clock not in clocks:
            clocks.append(clock)
    named = [
        (f"{prefix}{f}{i if len(signals) > 1 else ''}", "_N" if f in _LOW else "", signal)
        for f, signals in of.items()
        for i, signal in enumerate(signals)
    ]
    for i, clock in enumerate(clocks):
        base = f"{prefix}CK{i if len(clocks) > 1 else ''}"
        named += [(base, end, signal) for end, signal in zip(("_P", "_N"), clock, strict=True)]
    out: dict[str, str] = {}
    for base, end, signal in named:
        out |= _cut(base, end, signal[0], chains)
    return out


def aliases(board: Board, groups: tuple[Group, ...], prefixes: tuple[str, ...]) -> tuple[dict[str, str], list[str]]:
    """(net -> pack-style name, notes) for the DDR3 and DDR4 buses whose groups do not agree with the memory's balls."""
    names = {n.name for n in board.nets}
    chains = board.tie_chains()
    with_nets = [(g, {n for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets)}) for g in groups]
    out: dict[str, str] = {}
    notes: list[str] = []
    buses = _buses(_without_straps(drams(board), board, chains), chains)
    for i, bus in enumerate(buses):
        lanes, commands = _agrees(bus, with_nets, names)
        if lanes and commands:
            continue
        refs = ", ".join(c.refdes for c in bus)
        data = {n for c in bus for n in c.every()}
        if _far_end(board, bus, chains) is None:
            notes.append(
                f"{refs}: no part shares the data nets with the memory (series resistors?); write groups by hand"
            )
            continue
        found = next((p for p in sorted(prefixes, key=len, reverse=True) if all(n.startswith(p) for n in data)), None)
        sheet = min(data)[: min(data).rfind("/") + 1]
        others = [sheet + (f"M{i}_" if len(buses) > 1 else "DDR_"), f"{sheet}BUS{i}_"]
        for prefix in [found, *others] if found is not None else others:
            keep = prefix == found  # under another prefix the nets that agree need their names there too
            new = {} if lanes and keep else _lane_names(bus, prefix, chains)
            new |= {} if commands and keep else _command_names(bus, prefix, chains)
            twice = len(set(new.values())) < len(new)
            if not twice and not {*new.values()} & (names - new.keys()) and not new.keys() & out.keys():
                break
        else:
            notes.append(
                f"{refs}: the groups differ from the memory's balls, and the names for them are taken; set `names`"
            )
            continue
        new = {n: a for n, a in sorted(new.items()) if n != a}
        out |= new
        what = " and ".join(w for w, ok in (("lanes", lanes), ("commands", commands)) if not ok)
        notes.append(
            f"{refs}: net names do not give the {what} the memory's balls have; {len(new)} nets listed in `names`"
        )
    return out, notes


def renamed(board: Board, new: dict[str, str]) -> Board:
    """The board with other net names in every place that holds one."""

    def one[T: (Pad, Segment, Arc, Via, Zone)](x: T) -> T:
        return x.model_copy(update={"net": new[x.net]}) if x.net in new else x

    return board.model_copy(
        update={
            "nets": tuple(n.model_copy(update={"name": new.get(n.name, n.name)}) for n in board.nets),
            "footprints": tuple(f.model_copy(update={"pads": tuple(one(p) for p in f.pads)}) for f in board.footprints),
            "segments": tuple(one(x) for x in board.segments),
            "arcs": tuple(one(x) for x in board.arcs),
            "vias": tuple(one(x) for x in board.vias),
            "zones": tuple(one(x) for x in board.zones),
        }
    )
