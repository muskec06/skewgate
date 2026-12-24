# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""What the nets of a DDR3 bus are on the memory's balls, where their names say something else or nothing (D-226).

A x16 DDR3 SDRAM in the 96-ball package has the same function on the same ball whoever makes it. `aliases` compares the
groups that init made from net names with the balls and returns pack-style names for the nets of a bus that does not
agree.
"""

from __future__ import annotations

import fnmatch
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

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
BALLS = {
    f"{row[0]}{col}": f for row in _X16.split("\n") if row for col, f in zip("123789", row.split()[1:], strict=True)
}
COMMANDS = re.compile(r"(?:A|BA)\d+|RAS|CAS|WE|(?:CS|ODT|CKE)1?")
_LOW = {"RAS", "CAS", "WE", "CS", "CS1"}


@dataclass(frozen=True)
class Dram:
    refdes: str
    nets: dict[str, str]  # function -> net, signals with at least two pads only

    def data(self, byte: int) -> set[str]:
        return {self.nets[f"DQ{8 * byte + i}"] for i in range(8)}

    def pair(self, name: str) -> tuple[str, str]:
        return self.nets[name], self.nets[f"{name}/"]

    def commands(self) -> dict[str, str]:
        return {f: n for f, n in self.nets.items() if COMMANDS.fullmatch(f)}


def drams(board: Board) -> list[Dram]:
    """The DDR3 x16 devices: all balls there, VSS balls on one net and no VDD ball on it, data and pairs connected."""
    pads_on = Counter(p.net for p in board.pads)
    out: list[Dram] = []
    for fp in sorted(board.footprints, key=lambda f: f.refdes):
        on: dict[str, str | None] = {}
        for p in fp.pads:
            on[p.pin] = on.get(p.pin) or p.net
        if not BALLS.keys() <= on.keys():
            continue
        power: dict[str, set[str]] = defaultdict(set)
        for ball, f in BALLS.items():
            if f.startswith(("VSS", "VDD")) and (net := on[ball]):
                power[f[:3]].add(net)
        if len(power["VSS"]) != 1 or power["VSS"] & power["VDD"]:
            continue
        rails = power["VSS"] | power["VDD"]
        nets = {f: n for b, f in BALLS.items() if (n := on[b]) and f != "-" and n not in rails and pads_on[n] > 1}
        signals = [*(f"DQ{i}" for i in range(16)), "LDQS", "LDQS/", "UDQS", "UDQS/", "CK", "CK/"]
        if all(f in nets for f in signals) and len({nets[f] for f in signals}) == len(signals):
            out.append(Dram(fp.refdes, nets))
    return out


def _buses(chips: list[Dram]) -> list[list[Dram]]:
    """Devices that share address nets or data nets are on one bus."""
    out: list[list[Dram]] = []
    for chip in chips:
        mine = {*chip.commands().values(), *chip.data(0)}
        near = [b for b in out if any(len(mine & {*c.commands().values(), *c.data(0)}) >= 8 for c in b)]
        out = [b for b in out if b not in near] + [[*(c for b in near for c in b), chip]]
    return out


def _far_end(board: Board, bus: list[Dram]) -> str | None:
    """The one part besides the memories on most data nets of every device: the controller, or None."""
    chips = {c.refdes for c in bus}
    on: dict[str, set[str]] = defaultdict(set)
    for p in board.pads:
        if p.net and p.refdes not in chips:
            on[p.refdes].add(p.net)
    fits = [r for r, nets in on.items() if all(len(nets & c.data(b)) >= 6 for c in bus for b in (0, 1))]
    return min(fits, key=lambda r: (-len(on[r]), r), default=None)


def _suffixed(pair: tuple[str, str]) -> bool:
    return any(pair_base(n) != n for n in pair)


def _agrees(bus: list[Dram], groups: list[tuple[Group, set[str]]], names: set[str]) -> tuple[bool, bool]:
    """(lanes, commands) of the groups agree with the balls."""
    pairs = {g.name: find_pair(g.relative_to, names) if g.relative_to else None for g, _ in groups}
    every = {n for c in bus for b in (0, 1) for n in c.data(b)}
    lanes = True
    for c in bus:
        for b, x in enumerate("LU"):
            mask = {c.nets[f"{x}DM"]} if f"{x}DM" in c.nets else set[str]()
            want = c.data(b)
            lanes &= any(
                want | mask <= nets and not nets & (every - want) and set(pairs[g.name] or ()) == set(c.pair(f"{x}DQS"))
                for g, nets in groups
            )
    # the packs know no pair CK/~{CK}: such nets need a name before a pair group takes them
    lanes &= all(_suffixed(c.pair(x)) for c in bus for x in ("LDQS", "UDQS"))
    clocks = [set(c.pair("CK")) for c in bus]
    timed = {n for g, nets in groups if set(pairs[g.name] or ()) in clocks for n in nets}
    return lanes, all(set(c.commands().values()) <= timed and _suffixed(c.pair("CK")) for c in bus)


def _lane_names(bus: list[Dram], prefix: str) -> dict[str, str]:
    """Data, strobe and mask nets -> DQ<n>, DQS<k>_P/_N, DM<k>. A lane keeps the number its nets have, if any."""
    out: dict[str, str] = {}
    used: set[int] = set()
    lanes: list[tuple[Dram, int, int | None]] = []
    for c in bus:
        for b in (0, 1):
            if c.nets[f"DQ{8 * b}"] in {d.nets[f"DQ{8 * k}"] for d, k, _ in lanes} or any(
                c.data(b) == d.data(k) for d, k, _ in lanes
            ):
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
            out[net] = f"{prefix}DQ{int(number[1]) if own is not None and number else 8 * k + i}"
        x = "LU"[b]
        out |= dict(zip(c.pair(f"{x}DQS"), (f"{prefix}DQS{k}_P", f"{prefix}DQS{k}_N"), strict=True))
        if f"{x}DM" in c.nets:
            out[c.nets[f"{x}DM"]] = f"{prefix}DM{k}"
    return out


def _command_names(bus: list[Dram], prefix: str) -> dict[str, str]:
    """Command nets and clocks -> A<n>, RAS_N, CS<k>_N, CK<k>_P/_N; numbered when the devices have nets of their own."""
    of: dict[str, list[str]] = defaultdict(list)
    seen: set[str] = set()
    clocks: list[tuple[str, str]] = []
    for c in bus:
        for f, net in c.commands().items():
            if net not in seen:
                seen.add(net)
                of[f].append(net)
        if c.pair("CK") not in clocks:
            clocks.append(c.pair("CK"))
    out: dict[str, str] = {}
    for f, nets in of.items():
        for i, net in enumerate(nets):
            out[net] = f"{prefix}{f}{i if len(nets) > 1 else ''}{'_N' if f in _LOW else ''}"
    for i, pair in enumerate(clocks):
        number = i if len(clocks) > 1 else ""
        out |= dict(zip(pair, (f"{prefix}CK{number}_P", f"{prefix}CK{number}_N"), strict=True))
    return out


def aliases(board: Board, groups: tuple[Group, ...], prefixes: tuple[str, ...]) -> tuple[dict[str, str], list[str]]:
    """(net -> pack-style name, notes) for the DDR3 buses whose groups do not agree with the memory's balls."""
    names = {n.name for n in board.nets}
    tied = board.tie_chains()
    with_nets = [(g, {n for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets)}) for g in groups]
    out: dict[str, str] = {}
    notes: list[str] = []
    for bus in _buses(drams(board)):
        lanes, commands = _agrees(bus, with_nets, names)
        if lanes and commands:
            continue
        refs = ", ".join(c.refdes for c in bus)
        data = {n for c in bus for b in (0, 1) for n in c.data(b)}
        if any(n in tied for c in bus for n in c.nets.values()):
            notes.append(f"{refs}: the groups differ from the memory's balls; nets behind series parts are not renamed")
            continue
        if _far_end(board, bus) is None:
            notes.append(
                f"{refs}: no part shares the data nets with the memory (series resistors?); write groups by hand"
            )
            continue
        found = next((p for p in sorted(prefixes, key=len, reverse=True) if all(n.startswith(p) for n in data)), None)
        prefix = found if found is not None else min(data)[: min(data).rfind("/") + 1] + "DDR_"
        new = {} if lanes else _lane_names(bus, prefix)
        new |= {} if commands else _command_names(bus, prefix)
        same_name = [k for k, n in Counter(new.values()).items() if n > 1]
        if same_name or {*new.values()} & (names - new.keys()) or new.keys() & out.keys():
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
