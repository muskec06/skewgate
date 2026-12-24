# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Findings of one cause in one line: how many, and the range of what would meet the limit (D-201).

One cause is one rule and one group (for t2.impedance the target); rules that judge pairs or single vias of many small
groups, and rules without groups, are one cause each. Nothing is measured again: counts and lengths come from the
findings. Every finding is in exactly one line.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from skewgate.report.model import Finding, Severity

ONE_PER_RULE = ("t1.pair_skew", "t1.clock_lag")  # each group is one pair; the groups are counted instead
ACTIONS = {"lengthen": "to lengthen by", "shorten": "to shorten by", "move away": "to move away by"}


@dataclass(frozen=True)
class Cause:
    severity: Severity  # the highest among the findings
    rule_id: str
    group: str | None
    findings: tuple[Finding, ...]

    def text(self) -> str:
        """E.g. "t1.skew ADDR_CMD: 20 findings, 18 to lengthen by 0.31 to 12.30 mm, 2 to shorten by 0.40 mm"."""
        n = len(self.findings)
        head = f"{self.rule_id}{' ' + self.group if self.group else ''}: {n} finding{'' if n == 1 else 's'}"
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
    lo, hi = f"{min(values):.{digits}f}", f"{max(values):.{digits}f}"
    return f"{lo} mm" if lo == hi else f"{lo} to {hi} mm"


def causes(findings: tuple[Finding, ...]) -> list[Cause]:
    """Causes in order of severity, then number of findings, then rule and group; KiCad's own DRC rules last."""
    found: dict[tuple[str, str | None], list[Finding]] = {}
    for f in findings:
        found.setdefault((f.rule_id, None if f.rule_id in ONE_PER_RULE else f.group), []).append(f)
    out = [
        Cause(min((f.severity for f in fs), key=lambda s: s.rank), rule, group, tuple(fs))
        for (rule, group), fs in found.items()
    ]
    return sorted(
        out, key=lambda c: (c.rule_id.startswith("kicad."), c.severity.rank, -len(c.findings), c.rule_id, c.group or "")
    )
