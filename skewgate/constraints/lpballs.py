# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""LPDDR4 memories by their balls, and names for the nets of a bus whose names say something else (phase-52/02, D-237).

The 200-ball package has two channels of 16 bits, each with commands and a clock of its own; a one-channel part leaves
channel B open. As in balls.py, the groups that init made from net names are compared with the balls.
"""

from __future__ import annotations

import fnmatch
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

from skewgate.board.model import Board
from skewgate.constraints.balls import drams, supplied, table, without_ties
from skewgate.constraints.pairs import find_pair, pair_base
from skewgate.constraints.schema import Group

# JESD209-4 names as the lpddr4 pack writes them, columns 1 2 3 4 5 8 9 10 11 12. Read from the pin functions of
# MT53E1G32D2, MT53D512M16D1, IS43LQ32256A and H9HCNNN8KUMLHR on boards; `-`: no connection or a second or third rank.
_X32 = """
A - - VSS VDD2 - - VDD2 VSS - -
B - DQ0_A VDDQ DQ7_A VDDQ VDDQ DQ15_A VDDQ DQ8_A -
C VSS DQ1_A DMI0_A DQ6_A VSS VSS DQ14_A DMI1_A DQ9_A VSS
D VDDQ VSS DQS0_A_P VSS VDDQ VDDQ VSS DQS1_A_P VSS VDDQ
E VSS DQ2_A DQS0_A_N DQ5_A VSS VSS DQ13_A DQS1_A_N DQ10_A VSS
F VDD1 DQ3_A VDDQ DQ4_A VDD2 VDD2 DQ12_A VDDQ DQ11_A VDD1
G VSS - VSS VDD1 VSS VSS VDD1 VSS - VSS
H VDD2 CA0_A CS1_A CS0_A VDD2 VDD2 CA2_A CA3_A CA4_A VDD2
J VSS CA1_A VSS CKE0_A CKE1_A CK_A_P CK_A_N VSS CA5_A VSS
K VDD2 VSS VDD2 VSS - - VSS VDD2 VSS VDD2
N VDD2 VSS VDD2 VSS - - VSS VDD2 VSS VDD2
P VSS CA1_B VSS CKE0_B CKE1_B CK_B_P CK_B_N VSS CA5_B VSS
R VDD2 CA0_B CS1_B CS0_B VDD2 VDD2 CA2_B CA3_B CA4_B VDD2
T VSS - VSS VDD1 VSS VSS VDD1 VSS - VSS
U VDD1 DQ3_B VDDQ DQ4_B VDD2 VDD2 DQ12_B VDDQ DQ11_B VDD1
V VSS DQ2_B DQS0_B_N DQ5_B VSS VSS DQ13_B DQS1_B_N DQ10_B VSS
W VDDQ VSS DQS0_B_P VSS VDDQ VDDQ VSS DQS1_B_P VSS VDDQ
Y VSS DQ1_B DMI0_B DQ6_B VSS VSS DQ14_B DMI1_B DQ9_B VSS
AA - DQ0_B VDDQ DQ7_B VDDQ VDDQ DQ15_B VDDQ DQ8_B -
AB - - VSS VDD2 VSS VSS VDD2 VSS - -
"""
LPDDR4_BALLS = table(_X32, ("1", "2", "3", "4", "5", "8", "9", "10", "11", "12"))
COMMANDS = re.compile(r"(?:CA|CS|CKE)\d_[AB]")


@dataclass(frozen=True)
class Lpddr4:
    refdes: str
    nets: dict[str, str]  # function -> net, signals with at least two pads only
    channels: str  # "AB", or the one whose data nets are connected

    @property
    def bytes(self) -> list[tuple[int, str]]:
        return [(i, c) for c in self.channels for i in (0, 1)]

    def data(self, byte: tuple[int, str]) -> set[str]:
        k, c = byte
        return {self.nets[f"DQ{8 * k + i}_{c}"] for i in range(8)}

    def pair(self, name: str) -> tuple[str, str] | None:
        """The nets of a strobe or clock, None when one of them ends at the memory."""
        p, n = self.nets.get(f"{name}_P"), self.nets.get(f"{name}_N")
        return (p, n) if p and n else None

    def commands(self, channel: str) -> dict[str, str]:
        return {f: n for f, n in self.nets.items() if COMMANDS.fullmatch(f) and f.endswith(channel)}


def lpddr4s(board: Board) -> list[Lpddr4]:
    """The devices on the 200-ball land pattern: a channel counts with all its data nets, and one of them has its
    strobes and clock too."""
    pads_on = Counter(p.net for p in board.pads if p.net)
    out: list[Lpddr4] = []
    for fp in sorted(board.footprints, key=lambda f: f.refdes):
        if len(fp.pads) < len(LPDDR4_BALLS):
            continue
        nets = supplied({p.pin: p.net for p in reversed(fp.pads)}, LPDDR4_BALLS, pads_on)
        if nets is None:
            continue
        channels = "".join(c for c in "AB" if all(f"DQ{i}_{c}" in nets for i in range(16)))
        kept = {f: n for f, n in nets.items() if channels and re.search(rf"_[{channels}](?:_[PN])?$", f)}
        data = [n for f, n in kept.items() if f.startswith("D")]  # a clock or a command may serve both channels
        chip = Lpddr4(fp.refdes, kept, channels)
        whole = any(all(chip.pair(f"{x}_{c}") for x in ("DQS0", "DQS1", "CK")) for c in channels)
        if whole and len(set(data)) == len(data):
            out.append(chip)
    return out


def memories(board: Board) -> set[str]:
    """Reference designators of the memories known by their balls."""
    return {c.refdes for c in (*drams(board), *lpddr4s(board))}


def _suffixed(pair: tuple[str, str] | None) -> bool:
    return pair is None or any(pair_base(n) != n for n in pair)


def _agrees(chip: Lpddr4, groups: list[tuple[Group, set[str]]], names: set[str]) -> tuple[bool, bool]:
    """(lanes, commands) of the groups agree with the balls."""
    pairs = {g.name: set(find_pair(g.relative_to, names) or ()) if g.relative_to else set[str]() for g, _ in groups}
    every = {n for b in chip.bytes for n in chip.data(b)}
    lanes = commands = True
    for k, c in chip.bytes:
        want, strobe = chip.data((k, c)), chip.pair(f"DQS{k}_{c}")
        mask = {m} if (m := chip.nets.get(f"DMI{k}_{c}")) else set[str]()
        lanes &= _suffixed(strobe) and any(
            want | mask <= nets and not nets & (every - want) and pairs[g.name] == set(strobe or ())
            for g, nets in groups
        )
        lanes &= strobe is None or any(set(strobe) <= nets for g, nets in groups if not g.relative_to)
    clocks = [set(p) for c in chip.channels if (p := chip.pair(f"CK_{c}"))]
    timed = {n for g, nets in groups if pairs[g.name] in clocks for n in nets}
    for c in chip.channels:
        commands &= _suffixed(chip.pair(f"CK_{c}")) and set(chip.commands(c).values()) <= timed
    return lanes, commands


def _names(
    chip: Lpddr4, prefix: str, chains: dict[str, tuple[str, ...]], lanes: bool, commands: bool
) -> dict[str, str]:
    """Net -> pack-style name for the asked parts of the bus; a net that both channels share has no channel in it."""
    of: dict[str, list[str]] = defaultdict(list)
    for f, net in chip.nets.items():
        if lanes if f.startswith("D") else commands:
            of[net].append(f)
    out: dict[str, str] = {}
    for net, functions in of.items():
        shared = {re.sub(r"_[AB](?=_[PN]$|$)", "", f) for f in functions}
        base = shared.pop() if len(functions) > 1 and len(shared) == 1 else functions[0]
        stem, side = (base[:-2], base[-2:]) if re.search(r"_[PN]$", base) else (base, "")
        out[net] = f"{prefix}{base}"
        for i, other in enumerate(n for n in chains.get(net, ()) if n != net):  # beyond a series part
            out[other] = f"{prefix}{stem}_S{i}{side}"
    return out


def lpddr4_aliases(
    board: Board, groups: tuple[Group, ...], prefixes: tuple[str, ...]
) -> tuple[dict[str, str], list[str]]:
    """(net -> pack-style name, notes) for the LPDDR4 devices whose groups do not agree with their balls."""
    names = {n.name for n in board.nets}
    chains = board.tie_chains()
    with_nets = [(g, {n for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets)}) for g in groups]
    chips = lpddr4s(board)
    out: dict[str, str] = {}
    notes: list[str] = []
    for i, chip in enumerate(chips):
        tied = without_ties(
            board, chip.refdes, {f: n for c in chip.channels for f, n in chip.commands(c).items()}, chains
        )
        chip = Lpddr4(chip.refdes, {f: n for f, n in chip.nets.items() if f not in tied}, chip.channels)
        pairs = [f"{x}_{c}" for c in chip.channels for x in ("DQS0", "DQS1", "CK")]
        if open_pairs := [x for x in pairs if chip.pair(x) is None]:
            notes.append(
                f"{chip.refdes}: {', '.join(open_pairs)} of the memory reach no other part, while the data nets of the "
                "channel do; check the net names"
            )
        lanes, commands = _agrees(chip, with_nets, names)
        if lanes and commands:
            continue
        data = {n for b in chip.bytes for n in chip.data(b)}
        found = next((p for p in sorted(prefixes, key=len, reverse=True) if all(n.startswith(p) for n in data)), None)
        sheet = min(data)[: min(data).rfind("/") + 1]
        others = [sheet + (f"M{i}_" if len(chips) > 1 else "DDR_"), f"{sheet}BUS{i}_"]
        for prefix in [found, *others] if found is not None else others:
            keep = prefix == found
            new = _names(chip, prefix, chains, not (lanes and keep), not (commands and keep))
            twice = len(set(new.values())) < len(new)
            if not twice and not {*new.values()} & (names - new.keys()) and not new.keys() & out.keys():
                break
        else:
            notes.append(
                f"{chip.refdes}: the groups differ from the memory's balls, and the names for them are taken; "
                "set `names`"
            )
            continue
        new = {n: a for n, a in sorted(new.items()) if n != a}
        out |= new
        what = " and ".join(w for w, ok in (("lanes", lanes), ("commands", commands)) if not ok)
        notes.append(
            f"{chip.refdes}: net names do not give the {what} the memory's balls have; "
            f"{len(new)} nets listed in `names`"
        )
    return out, notes
