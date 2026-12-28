# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Findings of one cause in one line: how many, and the range of what would meet the limit (D-201).

One cause is one rule and one group (for t2.impedance the target); rules that judge pairs or single vias of many small
groups, and rules without groups, are one cause each. Nothing is measured again: counts and lengths come from the
findings. Every finding is in exactly one line.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Container, Iterable
from dataclasses import dataclass

from skewgate.report.model import Finding, Severity

KICAD = "kicad."
# KiCad's DRC stops listing a kind of violation here: the largest counts in 70 reports of public boards, reached
# often and passed by none (kicad-cli 10.0.9, phase-56/01)
KICAD_CAPS = {"kicad.clearance": 499, "kicad.unconnected_items": 499}
KICAD_CAP = 199
UNVERIFIED = "limit not verified"
WORST = 5
NEAR_MM = 0.1  # a finding this close to its limit; two ways to measure a route differ by up to 0.05 mm (phase-74/02)
PER_CAUSE = 2  # findings of one cause among the worst, while others have some
ONE_PER_RULE = ("t1.pair_skew", "t1.clock_lag")  # each group is one pair; the groups are counted instead
ACTIONS = {"lengthen": "to lengthen by", "shorten": "to shorten by", "move away": "to move away by"}


def by_kicad(rule_id: str) -> bool:
    """The rule is one of KiCad's own DRC, not of skewgate."""
    return rule_id.startswith(KICAD)


def capped(rule_id: str, count: int) -> bool:
    """KiCad listed as many of this kind as it ever does: there may be more on the board."""
    return by_kicad(rule_id) and count >= KICAD_CAPS.get(rule_id, KICAD_CAP)


def headline(findings: Iterable[Finding]) -> list[tuple[str, dict[Severity, str]]]:
    """Counts per severity as text: skewgate's findings, then KiCad's own when there are any (D-248)."""
    own, kicad = dict.fromkeys(Severity, 0), dict.fromkeys(Severity, 0)
    rules = Counter[tuple[str, Severity]]()
    for f in findings:
        (kicad if by_kicad(f.rule_id) else own)[f.severity] += 1
        rules[f.rule_id, f.severity] += 1
    more = {s for (rule, s), n in rules.items() if capped(rule, n)}
    out = [("findings", {s: str(n) for s, n in own.items()})]
    if any(kicad.values()):
        out.append(("KiCad's own DRC", {s: f"{n}{' or more' if s in more else ''}" for s, n in kicad.items()}))
    return out


COSMETIC = re.compile(r"kicad\.(lib_|silk_|text_|nonmirrored_text)")


def cosmetic(findings: Iterable[Finding]) -> list[str]:
    """How many of KiCad's findings are about libraries, silkscreen and text: no copper, often most of the list."""
    n = sum(bool(COSMETIC.match(f.rule_id)) for f in findings)
    return [f"KiCad's own DRC: {n} of these on libraries, silkscreen and text"] if n else []


@dataclass(frozen=True)
class Cause:
    severity: Severity  # the highest among the findings
    rule_id: str
    group: str | None
    findings: tuple[Finding, ...]
    verified: bool = True  # False: every finding is against a value nobody checked, e.g. one that init guessed

    def text(self) -> str:
        return self._text() + ("" if self.verified else f"; {UNVERIFIED}")

    def _text(self) -> str:
        """E.g. "t1.skew ADDR_CMD: 20 findings, 18 to lengthen by 0.31 to 12.30 mm, 2 to shorten by 0.40 mm"."""
        n = len(self.findings)
        count = f"{n} or more" if capped(self.rule_id, n) else str(n)
        head = f"{self.rule_id}{' ' + self.group if self.group else ''}: {count} finding{'' if n == 1 else 's'}"
        groups = {f.group for f in self.findings if f.group}
        if self.group is None and len(groups) > 1:
            head += f" in {len(groups)} groups"
        parts = [head]
        if self.rule_id == "t2.impedance":
            by_layer: dict[str, list[Finding]] = {}
            for f in self.findings:
                by_layer.setdefault(f.layer or "-", []).append(f)
            layers = [f"{_span(fs, 'width')} on {la}" for la, fs in sorted(by_layer.items()) if _span(fs, "width")]
            return head + (f", target met at width {', '.join(layers)}" if layers else "")
        counts = Counter(f.change.action for f in self.findings if f.change)
        slots = counts.pop("clearance", 0)
        for action in sorted(counts, key=lambda a: (-counts[a], a)):
            some = f"{counts[action]} " if counts[action] < n else ""
            parts.append(f"{some}{ACTIONS[action]} {_span(self.findings, action)}")
        near = sum(
            f.change.mm < NEAR_MM for f in self.findings if f.change and f.change.action in ("lengthen", "shorten")
        )
        if 0 < near < n:  # the range says it when all are
            parts.append(f"{near} less than {NEAR_MM} mm over")
        units = {f.unit for f in self.findings}
        values = [f.measured for f in self.findings if f.measured is not None]
        if not counts and values and len(units) == 1:
            lo, hi = f"{min(values):.4g}", f"{max(values):.4g}"
            parts.append(f"measured {lo if lo == hi else f'{lo} to {hi}'} {self.findings[0].unit or ''}".rstrip())
        for over, k in sorted(Counter(f.over for f in self.findings if f.over is not None).items()):
            parts.append(f"{k} over {'/'.join(over) or 'no copper'}")
        if slots:
            text = f"{slots} slot{'' if slots == 1 else 's'} between clearance holes"
            parts.append(f"{text}, copper stays at a clearance of {_span(self.findings, 'clearance')} or less")
        return ", ".join(parts)


def _span(findings: tuple[Finding, ...] | list[Finding], action: str) -> str:
    values = [f.change.mm for f in findings if f.change and f.change.action == action]
    if not values:
        return ""
    digits = 3 if action in ("width", "clearance") else 2
    least = 10**-digits
    if max(values) < least:
        return f"under {least} mm"
    lo, hi = f"{max(min(values), least):.{digits}f}", f"{max(values):.{digits}f}"
    return f"{lo} mm" if lo == hi else f"{lo} to {hi} mm"


def _key(f: Finding) -> tuple[str, str | None]:
    return f.rule_id, None if f.rule_id in ONE_PER_RULE else f.group


def causes(findings: tuple[Finding, ...], unverified: Container[str] = ()) -> list[Cause]:
    """Causes in order of severity, verified limits before those whose source is in `unverified`, then number of
    findings, then rule and group; KiCad's own DRC rules last."""
    found: dict[tuple[str, str | None], list[Finding]] = {}
    for f in findings:
        found.setdefault(_key(f), []).append(f)
    out = [
        Cause(
            min((f.severity for f in fs), key=lambda s: s.rank),
            rule,
            group,
            tuple(fs),
            any(f.source not in unverified for f in fs),
        )
        for (rule, group), fs in found.items()
    ]
    return sorted(
        out,
        key=lambda c: (
            by_kicad(c.rule_id),
            c.severity.rank,
            not c.verified,
            -len(c.findings),
            c.rule_id,
            c.group or "",
        ),
    )


def worst(findings: Iterable[Finding], unverified: Container[str] = ()) -> list[Finding]:
    """The WORST findings to look at first: in the order of `causes`, then by how far past the limit; at most
    PER_CAUSE of one cause unless no other own cause is left (D-249)."""
    order = sorted(findings, key=lambda f: (f.severity.rank, f.source in unverified, -f.excess(), f.sort_key()))
    taken = Counter[tuple[str, str | None]]()
    parts: dict[tuple[bool, bool], list[Finding]] = {(k, more): [] for k in (False, True) for more in (False, True)}
    for f in order:
        taken[_key(f)] += 1
        parts[by_kicad(f.rule_id), taken[_key(f)] > PER_CAUSE].append(f)
    return [f for part in parts.values() for f in part][:WORST]
