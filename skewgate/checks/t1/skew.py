# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Checks t1.skew (window / relative skew, pair skew) and t1.delay_range."""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass

from skewgate.board.length import NetLength, net_lengths
from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints, ConstraintsError
from skewgate.constraints.schema import Group, Limit
from skewgate.report.model import Finding, Severity

NOTE = "package (pad-to-die) delay not included"


@dataclass(frozen=True)
class Member:
    net: str
    delay: float
    ps_per_mm: float | None
    info: NetLength


def _members(board: Board, constraints: Constraints) -> tuple[dict[str, list[Member]], dict[str, float]]:
    """Members per group name, and delays of the relative_to reference nets."""
    groups = list(constraints.spec.groups)
    if not groups:
        raise SkipCheck("no delay groups in constraints")
    names = sorted(n.name for n in board.nets)
    matched = {g.name: [n for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets)] for g in groups}
    wanted = sorted({n for nets in matched.values() for n in nets} | _refs(groups, set(names)))
    lengths = {r.net: r for r in net_lengths(board, wanted)}
    out: dict[str, list[Member]] = {}
    for g in groups:
        members: list[Member] = []
        for net in matched[g.name]:
            r = lengths.get(net)
            if r is None:
                continue  # net without copper or pads
            if r.delay_ps is None:
                raise SkipCheck(f"stackup lacks thickness or epsilon_r for {net}")
            routed = r.length_mm - r.die_mm
            members.append(Member(net, r.delay_ps, r.delay_ps / routed if routed > 0 else None, r))
        out[g.name] = members
    refs = {n: r.delay_ps for n, r in lengths.items() if r.delay_ps is not None and n in _refs(groups, set(names))}
    return out, refs


def _refs(groups: list[Group], names: set[str]) -> set[str]:
    refs: set[str] = set()
    for g in groups:
        if g.relative_to:
            refs |= {n for n in (g.relative_to, f"{g.relative_to}_P", f"{g.relative_to}_N") if n in names}
    return refs


def _ref_delay(group: Group, refs: dict[str, float]) -> float:
    assert group.relative_to is not None
    if group.relative_to in refs:
        return refs[group.relative_to]
    p, n = refs.get(f"{group.relative_to}_P"), refs.get(f"{group.relative_to}_N")
    if p is not None and n is not None:
        return (p + n) / 2
    raise ConstraintsError(f"group {group.name}: relative_to {group.relative_to} is not a routed net or pair")


def best_window(delays: list[float], width: float) -> tuple[float, float]:
    """Window [lo, lo + width] holding the most delays; ties go to the one nearest the median."""
    ds = sorted(delays)
    median = ds[len(ds) // 2]
    best: tuple[int, float, float] = (-1, 0.0, 0.0)
    for lo in ds:
        count = sum(1 for d in ds if lo - 1e-9 <= d <= lo + width + 1e-9)
        dist = abs(lo + width / 2 - median)
        if count > best[0] or (count == best[0] and dist < best[2]):
            best = (count, lo, dist)
    return best[1], best[1] + width


def _finding(rule: str, group: Group, m: Member, measured: float, limit: Limit, offset_ps: float, text: str) -> Finding:
    action = "shorten" if offset_ps > 0 else "lengthen"
    mm = f" ({abs(offset_ps) / m.ps_per_mm:.2f} mm)" if m.ps_per_mm else ""
    at = m.info.at
    return Finding(
        rule_id=rule,
        tier=1,
        severity=Severity.ERROR,
        subject=m.net,
        x=at[0] if at else None,
        y=at[1] if at else None,
        layer=m.info.layers[0] if m.info.layers else None,
        measured=round(measured, 3),
        limit=round(limit.value, 3),
        unit="ps",
        source=str(limit.source),
        message=f"group {group.name}: {text}; {action} by {abs(offset_ps):.1f} ps{mm}; {NOTE}{_unverified(limit)}",
    )


def _unverified(limit: Limit) -> str:
    return "" if limit.verified else "; limit not verified against its source"


@check("t1.skew", 1)
def skew(board: Board, constraints: Constraints) -> CheckResult:
    members, refs = _members(board, constraints)
    findings: list[Finding] = []
    for g in constraints.spec.groups:
        ms = members[g.name]
        if not ms:
            findings.append(_empty(g))
            continue
        lim = g.max_skew
        if lim is not None and g.relative_to is not None:
            ref = _ref_delay(g, refs)
            for m in ms:
                diff = m.delay - ref
                if abs(diff) > lim.value + 1e-9:
                    offset = diff - lim.value if diff > 0 else diff + lim.value
                    text = f"{diff:+.1f} ps against {g.relative_to}, limit +/-{lim} ({lim.given})"
                    findings.append(_finding("t1.skew", g, m, abs(diff), lim, offset, text))
        elif lim is not None:
            lo, hi = best_window([m.delay for m in ms], lim.value)
            for m in ms:
                if m.delay > hi + 1e-9 or m.delay < lo - 1e-9:
                    offset = m.delay - hi if m.delay > hi else m.delay - lo
                    text = f"delay {m.delay:.1f} ps outside window [{lo:.1f}, {hi:.1f}] ps (limit {lim.given})"
                    spread = max(m.delay - lo, hi - m.delay)
                    findings.append(_finding("t1.skew", g, m, spread, lim, offset, text))
        if g.pairs:
            findings.extend(_pair_findings(g, ms))
    groups = len(members)
    return CheckResult(findings, note=f"delay groups: {groups} checked ({NOTE})")


def _pair_findings(g: Group, ms: list[Member]) -> list[Finding]:
    by_net = {m.net: m for m in ms}
    out: list[Finding] = []
    for net in sorted(by_net):
        lim = g.max_pair_skew
        if not net.endswith("_P") or f"{net[:-2]}_N" not in by_net or lim is None:
            continue
        p, n = by_net[net], by_net[f"{net[:-2]}_N"]
        diff = p.delay - n.delay
        if abs(diff) > lim.value + 1e-9:
            longer = p if diff > 0 else n
            offset = abs(diff) - lim.value
            text = f"pair {net[:-2]} P-N {diff:+.1f} ps, limit {lim} ({lim.given})"
            out.append(_finding("t1.pair_skew", g, longer, abs(diff), lim, offset, text))
    return out


def _empty(g: Group) -> Finding:
    return Finding(
        rule_id="t1.skew",
        tier=1,
        severity=Severity.WARNING,
        subject=g.name,
        source=next((str(lim.source) for _, lim in g.limits()), "constraints file"),
        message=f"group {g.name} matches no routed net ({', '.join(g.nets)})",
    )


@check("t1.delay_range", 1)
def delay_range(board: Board, constraints: Constraints) -> list[Finding]:
    groups = [g for g in constraints.spec.groups if g.min_delay is not None or g.max_delay is not None]
    if not groups:
        raise SkipCheck("no group has min_delay or max_delay")
    members, _ = _members(board, constraints)
    findings: list[Finding] = []
    for g in groups:
        for m in members[g.name]:
            hi, lo = g.max_delay, g.min_delay
            if hi is not None and m.delay > hi.value + 1e-9:
                text = f"delay {m.delay:.1f} ps above max {hi} ({hi.given})"
                findings.append(_finding("t1.delay_range", g, m, m.delay, hi, m.delay - hi.value, text))
            elif lo is not None and m.delay < lo.value - 1e-9:
                text = f"delay {m.delay:.1f} ps below min {lo} ({lo.given})"
                findings.append(_finding("t1.delay_range", g, m, m.delay, lo, m.delay - lo.value, text))
    return findings
