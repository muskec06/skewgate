# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Differential pair names: the one place that knows the net-name suffixes of a pair (D-145)."""

from __future__ import annotations

from collections.abc import Container

# (true, complement); JEDEC DDR4 names CK_t/CK_c and DQS_t/DQS_c, KiCad takes CK+/CK- as a pair too (D-216).
# The first match wins.
PAIR_SUFFIXES = (("_P", "_N"), ("_T", "_C"), ("+", "-"))


def pair_names(base: str) -> tuple[tuple[str, str], ...]:
    """The net-name pairs that `base` can stand for: (base_P, base_N), (base_T, base_C), (base+, base-)."""
    return tuple((base + p, base + n) for p, n in PAIR_SUFFIXES)


def find_pair(base: str, names: Container[str]) -> tuple[str, str] | None:
    """The pair of `base` whose two nets are both in `names`."""
    return next(((p, n) for p, n in pair_names(base) if p in names and n in names), None)


def is_net_or_pair(base: str, names: Container[str]) -> bool:
    return base in names or find_pair(base, names) is not None


def complement(net: str) -> str | None:
    """The complement net's name when `net` is named as the true side of a pair (CK_P -> CK_N)."""
    return next((net[: -len(p)] + n for p, n in PAIR_SUFFIXES if net.endswith(p)), None)


def partner(net: str, names: Container[str]) -> str | None:
    """The other net of the pair, from either side, when it is in `names`."""
    for p, n in PAIR_SUFFIXES:
        for mine, other in ((p, n), (n, p)):
            if net.endswith(mine) and net[: -len(mine)] + other in names:
                return net[: -len(mine)] + other
    return None


def true_suffix(net: str) -> str:
    """The suffix that makes `net` the true side of a pair, or ""."""
    return next((p for p, _ in PAIR_SUFFIXES if net.endswith(p)), "")


def pair_base(net: str) -> str:
    """`net`, the true side of a pair, without its suffix: CK for CK_P, CK_T or CK+."""
    return net.removesuffix(true_suffix(net))


def same_pair(a: str, b: str) -> bool:
    return complement(a) == b or complement(b) == a
