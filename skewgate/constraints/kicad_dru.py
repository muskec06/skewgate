# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Emit KiCad custom design rules (.kicad_dru) from constraints (own writer, D-003).

Each rule carries a comment with the source of its limit. Limits that KiCad
rules cannot express (gap as a factor of width, impedance) are written as
comments and stay checked by skewgate. Skew against a reference and pair skew
become rules only with a board, for the groups KiCad measures as t1.skew does
(checks/t1/kicad_skew.py, D-166). KiCad applies one skew rule per net, the last
one that matches; so no net gets two: the reference rule comes first, then the
group's own skew, then the pair. Delay limits use KiCad 10 time-domain units (ps). Output is
deterministic: sections and entries in a fixed order, no timestamps.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

from skewgate import __version__
from skewgate.constraints.model import Constraints
from skewgate.constraints.schema import Group, Limit, NetClassSpec, SpacingRule


@dataclass(frozen=True)
class SkewSet:
    """The nets of a group on a board, and why KiCad would measure another quantity (None: it does not)."""

    nets: tuple[str, ...]  # members and reference nets
    refs: tuple[str, ...] = ()
    obstacle: str | None = None
    kicad_pairs: bool = True  # KiCad recognizes the pairs by name
    package: str | None = None  # why the package delay is missing from the length a layout tool measures
    trace: str | None = None  # why KiCad would measure another length than a trace_only limit is for (D-307)


def _q(text: str) -> str:
    return text.replace('"', "'")


def _num(limit: Limit) -> str:
    value = f"{limit.value:.6f}".rstrip("0").rstrip(".")
    return f"{value}{limit.unit}"


_BRACKET = re.compile(r"\[([^\]]+)\]")
MAX_EXPANSION = 64


def _chars(spec: str) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(spec):
        if i + 2 < len(spec) and spec[i + 1] == "-":
            out += [chr(c) for c in range(ord(spec[i]), ord(spec[i + 2]) + 1)]
            i += 3
        else:
            out.append(spec[i])
            i += 1
    return out


def kicad_patterns(glob: str) -> list[str]:
    """KiCad matches only * and ?: expand [..] sets into alternatives (or '?' when too many)."""
    m = _BRACKET.search(glob)
    if m is None:
        return [glob]
    head, tail = glob[: m.start()], glob[m.end() :]
    choices = _chars(m.group(1))
    if m.group(1).startswith(("!", "^")) or len(choices) > MAX_EXPANSION:
        return kicad_patterns(head + "?" + tail)
    out = [p for c in choices for p in kicad_patterns(head + c + tail)]
    return out if len(out) <= MAX_EXPANSION else kicad_patterns(_BRACKET.sub("?", glob))


def _condition(nets: tuple[str, ...]) -> str:
    patterns = [p for n in nets for p in kicad_patterns(n)]
    return " || ".join(f"A.NetName == '{_q(p)}'" for p in dict.fromkeys(patterns))


def _rule(name: str, nets: tuple[str, ...], constraints: list[tuple[str, str, Limit]]) -> list[str]:
    lines: list[str] = []
    for _, _, limit in constraints:
        lines.append(f"# {limit.given} from {limit.source}")
    lines.append(f'(rule "{_q(name)}"')
    for kind, bound, limit in constraints:
        lines.append(f"  (constraint {kind} ({bound} {_num(limit)}))")
    lines.append(f'  (condition "{_condition(nets)}"))')
    return lines


def _net_class(nc: NetClassSpec) -> list[str]:
    out: list[str] = []
    basic = [
        (kind, "min", lim)
        for kind, lim in (
            ("track_width", nc.track_width),
            ("clearance", nc.clearance),
            ("via_diameter", nc.via_diameter),
            ("hole_size", nc.via_drill),
        )
        if lim is not None
    ]
    if basic:
        out += _rule(f"netclass {nc.name}", nc.nets, basic)
    if nc.diff_pair_gap is not None:
        out += _rule(f"netclass {nc.name} pair gap", nc.nets, [("diff_pair_gap", "min", nc.diff_pair_gap)])
    if nc.diff_pair_width is not None:
        out.append(
            f"# netclass {nc.name}: diff pair width {nc.diff_pair_width.given} is set as net class width (.kicad_pro)"
        )
    return out


type _Skew = tuple[str, str]  # group name, "skew" or "pair"


def _skew_kinds(g: Group) -> list[tuple[int, str]]:
    """(rank, kind) of the group's skew limits; the lower rank gets the net."""
    kinds: list[tuple[int, str]] = []
    if g.max_skew is not None:
        kinds.append((1 if g.relative_to is None else 0, "skew"))
    if g.max_pair_skew is not None:
        kinds.append((2, "pair"))
    return kinds


def _why_not(groups: tuple[Group, ...], sets: Mapping[str, SkewSet] | None) -> dict[_Skew, str]:
    """Reason per skew limit that does not become a rule."""
    out: dict[_Skew, str] = {}
    owner: dict[str, str] = {}  # net -> group whose rule holds it
    ranked = sorted((rank, g.name, kind) for g in groups for rank, kind in _skew_kinds(g))
    for rank, name, kind in ranked:
        if sets is None:
            if rank != 1:
                out[name, kind] = "needs the board (emit-kicad --board)"
            continue
        have = sets[name]
        nets = [n for n in have.nets if kind == "skew" or n not in have.refs]
        taken = next((n for n in nets if n in owner), None)
        if have.obstacle:
            out[name, kind] = have.obstacle
        elif kind == "pair" and not have.kicad_pairs:
            out[name, kind] = "KiCad knows pairs by P/N or +/- at the end of the name"
        elif taken is not None:
            out[name, kind] = f"{taken} is in the skew rule of group {owner[taken]}, KiCad applies one per net"
        else:
            owner |= dict.fromkeys(nets, name)
    return out


SILENT = "# KiCad does not apply"  # start of the comment on a rule that needs a tuning profile


def _silent(nets: Collection[str], untimed: Collection[str]) -> list[str]:
    """Comment for a rule in ps on nets that have no tuning profile: KiCad reports nothing for them (D-162)."""
    without = [n for n in nets if n in untimed]
    if not without:
        return []
    some = ", ".join(without[:3]) + (", ..." if len(without) > 3 else "")
    count = f"{len(without)} of {len(nets)} nets"
    return [f"{SILENT} the next rule to {count}, and does not say so: no tuning profile ({some})"]


def _group(
    g: Group, sets: Mapping[str, SkewSet] | None, why_not: dict[_Skew, str], untimed: Collection[str]
) -> list[str]:
    out: list[str] = []
    on_board = sets[g.name].nets if sets and g.name in sets else ()
    members = tuple(n for n in on_board if sets and n not in sets[g.name].refs)
    against = f" relative to {g.relative_to}" if g.relative_to else ""
    if g.max_skew is not None and (reason := why_not.get((g.name, "skew"))):
        out.append(f"# group {g.name}: skew {g.max_skew.given}{against}: {reason}; checked by skewgate t1.skew")
    elif g.max_skew is not None and g.relative_to is not None:
        assert sets is not None
        out.append(
            f"# KiCad compares with the longest net of the set, not with {g.relative_to}: it may flag the reference "
            f"instead of the net, and two nets within {g.max_skew.given} of it that are further apart"
        )
        out += _silent(on_board, untimed) if g.max_skew.unit == "ps" else []
        nets = (*g.nets, *sets[g.name].refs)
        if g.min_skew is not None:
            out.append(
                f"# the lower side of the window, {g.min_skew.given}, has no KiCad rule; checked by skewgate t1.skew"
            )
        out += _rule(f"group {g.name} skew to {g.relative_to}", nets, [("skew", "max", g.max_skew)])
    elif g.max_skew is not None:
        out += _silent(on_board, untimed) if g.max_skew.unit == "ps" else []
        out += _rule(f"group {g.name} skew", g.nets, [("skew", "max", g.max_skew)])
    if g.max_skew is None and not g.pairs and (lag := [x for x in (g.min_clock_lag, g.max_clock_lag) if x is not None]):
        given = " to ".join(x.given for x in lag)
        out.append(
            f"# group {g.name}: {given} shorter than {g.clock}: no such KiCad rule; checked by skewgate t1.clock_lag"
        )
    window = [(kind, lim) for kind, lim in (("min", g.min_delay), ("max", g.max_delay)) if lim is not None]
    own = sets.get(g.name) if sets else None
    package = (own.package or own.trace) if own else None
    if window and package:
        given = ", ".join(f"{kind} {lim.given}" for kind, lim in window)
        out.append(f"# group {g.name}: delay {given}: {package}; checked by skewgate t1.delay_range")
    elif window:
        out += _silent(members, untimed) if window[0][1].unit == "ps" else []
        for _, lim in window:
            out.append(f"# {lim.given} from {lim.source}")
        bounds = " ".join(f"({kind} {_num(lim)})" for kind, lim in window)
        out += [
            f'(rule "group {_q(g.name)} delay"',
            f"  (constraint length {bounds})",
            f'  (condition "{_condition(g.nets)}"))',
        ]
    if g.max_pair_skew is not None:
        reason = why_not.get((g.name, "pair"))
        if reason:
            out.append(
                f"# group {g.name}: pair skew {g.max_pair_skew.given}: {reason}; checked by skewgate t1.pair_skew"
            )
        else:
            out += _silent(members, untimed)
            pair = [("skew (within_diff_pairs)", "max", g.max_pair_skew)]
            out += _rule(f"group {g.name} pair skew", g.nets, pair)
    return out


def _spacing(r: SpacingRule) -> list[str]:
    if r.min_gap is not None:
        return _rule(f"spacing {r.name}", r.nets, [("clearance", "min", r.min_gap)])
    assert r.gap_factor is not None
    factor = f"{r.gap_factor.value:g}"
    return [f"# spacing {r.name}: gap {factor} x trace width is checked by skewgate t1.parallel_spacing"]


def emit_kicad_dru(
    constraints: Constraints,
    board: str | None = None,
    skew: Mapping[str, SkewSet] | None = None,
    untimed: Collection[str] = (),
) -> str:
    """Rule text; `board` names the board file the packs were resolved against, `skew` holds the nets of
    the skew groups on it (checks/t1/kicad_skew.py skew_sets), `untimed` the nets its KiCad project gives
    no tuning profile (kicad_pro.py untimed_nets)."""
    spec = constraints.spec
    out = [
        "(version 1)",
        f"# Generated by skewgate {__version__} from {Path(constraints.source).name if constraints.source else 'data'}"
        + (f" (sha256 {constraints.sha256[:12]})" if constraints.sha256 else ""),
        "# Screening rules derived from constraints.yaml; edit the YAML, not this file.",
    ]
    if board and spec.includes:
        out.append(f"# Packs {', '.join(spec.includes)} resolved against the nets of {board}.")
    sections: list[list[str]] = []
    sections += [_net_class(nc) for nc in sorted(spec.net_classes, key=lambda e: e.name)]
    why_not = _why_not(spec.groups, skew)
    sections += [_group(g, skew, why_not, untimed) for g in sorted(spec.groups, key=lambda e: e.name)]
    sections += [_spacing(r) for r in sorted(spec.spacing, key=lambda e: e.name)]
    for imp in sorted(spec.impedance, key=lambda e: e.name):
        sections.append(
            [
                f"# impedance {imp.name}: {imp.target.given} +/- {imp.tolerance.given} on {', '.join(imp.layers)}; "
                "not a KiCad rule (stackup / T3)"
            ]
        )
    for block in sections:
        if block:
            out += ["", *block]
    return "\n".join(out) + "\n"
