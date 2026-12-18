# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t1.parallel_spacing: different nets running parallel too close on one layer."""

from __future__ import annotations

import fnmatch
import math
from collections import defaultdict
from dataclasses import dataclass

from skewgate.board.model import Board, Segment
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.constraints.schema import SpacingRule
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

MAX_ANGLE_DEG = 5.0
CELL_MM = 2.0


@dataclass
class Coupling:
    length: float = 0.0
    worst_gap: float = math.inf
    worst_at: tuple[float, float, str] = (0.0, 0.0, "")
    rule: SpacingRule | None = None
    required: float = 0.0


def _pair_base(net: str) -> str | None:
    return net[:-2] if net.endswith(("_P", "_N")) else None


def same_diff_pair(a: str, b: str) -> bool:
    base = _pair_base(a)
    return base is not None and base == _pair_base(b) and a != b


def parallel_overlap(a: Segment, b: Segment) -> tuple[float, float, tuple[float, float]] | None:
    """(overlap length along a, center distance, overlap midpoint) if a and b are parallel."""
    ax, ay = a.end.x - a.start.x, a.end.y - a.start.y
    bx, by = b.end.x - b.start.x, b.end.y - b.start.y
    la, lb = math.hypot(ax, ay), math.hypot(bx, by)
    if la == 0 or lb == 0:
        return None
    cos = abs(ax * bx + ay * by) / (la * lb)
    if cos < math.cos(math.radians(MAX_ANGLE_DEG)):
        return None
    ux, uy = ax / la, ay / la
    t0 = (b.start.x - a.start.x) * ux + (b.start.y - a.start.y) * uy
    t1 = (b.end.x - a.start.x) * ux + (b.end.y - a.start.y) * uy
    lo, hi = max(0.0, min(t0, t1)), min(la, max(t0, t1))
    if hi - lo <= 1e-9:
        return None
    mid = (lo + hi) / 2
    # center distance: perpendicular offset of b's line from a's line at the overlap middle
    d0 = abs((b.start.x - a.start.x) * uy - (b.start.y - a.start.y) * ux)
    d1 = abs((b.end.x - a.start.x) * uy - (b.end.y - a.start.y) * ux)
    span = t1 - t0
    frac = 0.5 if abs(span) < 1e-12 else (mid - t0) / span
    dist = d0 + (d1 - d0) * frac
    return hi - lo, dist, (a.start.x + ux * mid, a.start.y + uy * mid)


def _rule_for(a: str, b: str, rules: list[SpacingRule], wa: float, wb: float) -> tuple[SpacingRule, float] | None:
    best: tuple[SpacingRule, float] | None = None
    for r in rules:
        if any(fnmatch.fnmatchcase(a, p) or fnmatch.fnmatchcase(b, p) for p in r.nets):
            gap = r.required_gap(wa, wb)
            if best is None or gap > best[1]:
                best = (r, gap)
    return best


def _cells(seg: Segment, grow: float) -> list[tuple[int, int]]:
    x0, x1 = sorted((seg.start.x, seg.end.x))
    y0, y1 = sorted((seg.start.y, seg.end.y))
    cx0, cx1 = math.floor((x0 - grow) / CELL_MM), math.floor((x1 + grow) / CELL_MM)
    cy0, cy1 = math.floor((y0 - grow) / CELL_MM), math.floor((y1 + grow) / CELL_MM)
    return [(cx, cy) for cx in range(cx0, cx1 + 1) for cy in range(cy0, cy1 + 1)]


@check("t1.parallel_spacing", 1)
def parallel_spacing(board: Board, constraints: Constraints) -> CheckResult:
    rules = list(constraints.spec.spacing)
    if not rules:
        raise SkipCheck("no spacing rules in constraints")
    segs = [s for s in board.segments if s.net]
    max_w = max((s.width for s in segs), default=0.0)
    grow = max(r.required_gap(max_w, max_w) for r in rules) + max_w
    grid: dict[tuple[str, int, int], list[int]] = defaultdict(list)
    for i, s in enumerate(segs):
        for cx, cy in _cells(s, grow / 2):
            grid[(s.layer, cx, cy)].append(i)
    seen: set[tuple[int, int]] = set()
    couplings: dict[tuple[str, str], Coupling] = defaultdict(Coupling)
    for bucket in grid.values():
        for x, i in enumerate(bucket):
            for j in bucket[x + 1 :]:
                key = (i, j) if i < j else (j, i)
                if key in seen:
                    continue
                seen.add(key)
                a, b = segs[key[0]], segs[key[1]]
                assert a.net is not None and b.net is not None
                if a.net == b.net or same_diff_pair(a.net, b.net):
                    continue
                hit = _rule_for(a.net, b.net, rules, a.width, b.width)
                if hit is None:
                    continue
                over = parallel_overlap(a, b)
                if over is None:
                    continue
                length, dist, (mx, my) = over
                gap = dist - (a.width + b.width) / 2
                if gap >= hit[1] - 1e-9:
                    continue
                c = couplings[(a.net, b.net) if a.net < b.net else (b.net, a.net)]
                c.length += length
                if gap < c.worst_gap:
                    c.worst_gap, c.worst_at, c.rule, c.required = gap, (mx, my, a.layer), hit[0], hit[1]
    findings: list[Finding] = []
    for (na, nb), c in sorted(couplings.items()):
        assert c.rule is not None
        if c.length + 1e-9 < c.rule.min_run_mm:
            continue
        findings.append(
            Finding(
                rule_id="t1.parallel_spacing",
                method=methods.SEGMENT_GAP,
                tier=1,
                severity=Severity.ERROR,
                subject=f"{na} / {nb}",
                x=round(c.worst_at[0], 4),
                y=round(c.worst_at[1], 4),
                layer=c.worst_at[2],
                measured=round(c.worst_gap, 4),
                limit=round(c.required, 4),
                unit="mm",
                source=str(c.rule.limit.source),
                message=(
                    f"rule {c.rule.name}: {c.length:.2f} mm parallel run with edge gap down to "
                    f"{c.worst_gap:.3f} mm (limit {c.required:.3f} mm, min run {c.rule.min_run_mm:g} mm)"
                    + ("" if c.rule.limit.verified else "; limit not verified against its source")
                ),
            )
        )
    return CheckResult(findings, note=f"parallel spacing: {len(seen)} segment pairs screened")
