# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Differential pair names: the one place that knows the net-name suffixes of a pair (D-145)."""

from __future__ import annotations

import re
from collections.abc import Container

# (true, complement); JEDEC DDR4 names CK_t/CK_c and DQS_t/DQS_c, KiCad takes CK+/CK- as a pair too (D-216), and P/N
# without `_` or with a number after it: DQS0P/DQS0N, DQS_P0/DQS_N0 (D-224). The first match wins.
PAIR_SUFFIXES = (("_P", "_N"), ("_T", "_C"), ("+", "-"))
_ENDS = (*PAIR_SUFFIXES, ("P", "N"), ("_p", "_n"), ("_t", "_c"))  # lower case since D-230
_NUMBERED = (("_P", "_N"), ("_T", "_C"), ("P", "N"), ("_p", "_n"), ("_t", "_c"))
_NUMBER = re.compile(r"(.*?)(\d*)")
_TIMED = re.compile(r"(?:DQS|CK|CLK)_?\d*$", re.IGNORECASE)  # NXP: DRAM_SDQS0 and DRAM_SDQS0_B, DRAM_SDCLK_0_B

# LPDDR4: DQS0_t_A, CK_c_b, DQS0P_A (phase-52/01, 03)
_CHANNEL = re.compile(r"(.*(?:DQS|CK|CLK)\d*(?:_?[PNTC])?)(_[AB])", re.IGNORECASE)


def _split(net: str) -> tuple[str, str]:
    """`net` without the number at its end, and that number: ("DQS_P", "0") for DQS_P0; for a strobe or clock of an
    LPDDR channel the channel is that end: ("DQS0_T", "_A") for DQS0_T_A."""
    if m := _CHANNEL.fullmatch(net):
        return m[1], m[2]
    m = _NUMBER.fullmatch(net)
    return (m[1], m[2]) if m else (net, "")


def _overbar(net: str) -> str | None:
    """KiCad's active-low form of a name, the last part under the bar: DDR3_~{CK} for DDR3_CK."""
    m = re.fullmatch(r"(.*[_/])?(\w+?)", net)
    return f"{m[1] or ''}~{{{m[2]}}}" if m else None


def _low_forms(net: str) -> tuple[str, ...]:
    """Names of the complement that add to `net` itself: KiCad's bar; for a strobe or clock also _B (D-230)."""
    bar = _overbar(net)
    return (*((bar,) if bar else ()), *((f"{net}_B",) if _TIMED.search(net) else ()))


def _side(net: str, side: int) -> tuple[str, str, str] | None:
    """(base, true net, complement net) when `net` is named as side 0 (true) or 1 (complement) of a pair."""
    stem, number = _split(net)
    for ends in _NUMBERED if number else _ENDS:
        rest = stem.removesuffix(ends[side])
        if rest != stem and rest:
            return rest + number, rest + ends[0] + number, rest + ends[1] + number
    if side == 1 and (m := re.fullmatch(r"(.*[_/])?~\{(\w+)\}", net)):
        true = (m[1] or "") + m[2]
        return true, true, net
    if side == 1 and net.endswith("_B") and _TIMED.search(net[:-2]):
        return net[:-2], net[:-2], net
    if side == 0 and _side(net, 1) is None and (other := _overbar(net)):
        return net, net, other
    return None


def pair_names(base: str) -> tuple[tuple[str, str], ...]:
    """The net-name pairs that `base` can stand for: (base_P, base_N), (base_T, base_C), (base+, base-), (baseP, baseN);
    for a base with a number at its end DQS0 also (DQS_P0, DQS_N0), (DQS_T0, DQS_C0), (DQSP0, DQSN0); for one of a
    channel DQS0_A also (DQS0_T_A, DQS0_C_A); (base, ~{base}) with KiCad's bar over the last part of the name (D-226);
    (base, base_B) for a strobe or clock."""
    stem, number = _split(base)
    inside = _NUMBERED if number and stem else ()
    return (
        *((base + p, base + n) for p, n in _ENDS),
        *((stem + p + number, stem + n + number) for p, n in inside),
        *((base, low) for low in _low_forms(base)),
    )


def find_pair(base: str, names: Container[str]) -> tuple[str, str] | None:
    """The pair of `base` whose two nets are both in `names`."""
    return next(((p, n) for p, n in pair_names(base) if p in names and n in names), None)


def is_net_or_pair(base: str, names: Container[str]) -> bool:
    return base in names or find_pair(base, names) is not None


def complement(net: str, names: Container[str] | None = None) -> str | None:
    """The complement net's name when `net` is named as the true side of a pair (CK_P -> CK_N). Many names end in P:
    it is a pair only when the board has the other net. With `names`: the form that is among them."""
    side = _side(net, 0)
    if side and names is not None and side[2] not in names:
        return next((n for n in _low_forms(net) if n in names), None)
    return side[2] if side else None


def partner(net: str, names: Container[str]) -> str | None:
    """The other net of the pair, from either side, when it is in `names`."""
    sides = (_side(net, 0), _side(net, 1))
    others = (sides[0] and sides[0][2], sides[1] and sides[1][1], *_low_forms(net))
    return next((o for o in others if o and o in names), None)


def pair_base(net: str) -> str:
    """The name of the pair with the true side `net`: CK for CK_P, CK_T or CK+, DQS0 for DQS_P0."""
    side = _side(net, 0)
    return side[0] if side else net


def same_pair(a: str, b: str) -> bool:
    return complement(a) == b or complement(b) == a or b in _low_forms(a) or a in _low_forms(b)
