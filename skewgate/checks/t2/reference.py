# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Checks t2.layer_role (tracks on plane layers) and t2.reference_plane (gaps under group nets).

Zones are read as outlines and treated as filled (D-022): fills, antipads and
thermal reliefs are not modelled, so a gap is only found where no outline of
a reference net covers the track.
"""

from __future__ import annotations

import fnmatch
import math
from collections import defaultdict

import numpy as np

from skewgate.board.graph import inside
from skewgate.board.model import Board, Segment
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

STEP_MM = 0.1
NOTE = "zone outlines treated as filled; fills and antipads not modelled"
type XY = tuple[float, float]


@check("t2.layer_role", 2)
def layer_role(board: Board, constraints: Constraints) -> list[Finding]:
    planes = [r for r in constraints.spec.layers if r.role == "plane"]
    if not planes:
        raise SkipCheck("no plane layers in constraints")
    findings: list[Finding] = []
    for role in planes:
        per_net: dict[str, list[Segment]] = defaultdict(list)
        for seg in board.segments:
            if seg.layer == role.name and seg.net and seg.net not in role.nets:
                per_net[seg.net].append(seg)
        allowed = role.max_escape.value if role.max_escape else 0.0
        source = (
            str(role.max_escape.source) if role.max_escape else (str(role.source) if role.source else "layer roles")
        )
        for net in sorted(per_net):
            segs = per_net[net]
            total = sum(math.dist((s.start.x, s.start.y), (s.end.x, s.end.y)) for s in segs)
            if total <= allowed + 1e-9:
                continue
            first = segs[0]
            findings.append(
                Finding(
                    rule_id="t2.layer_role",
                    method=methods.LAYER_ROLE,
                    tier=2,
                    severity=Severity.ERROR,
                    subject=net,
                    x=first.start.x,
                    y=first.start.y,
                    layer=role.name,
                    measured=round(total, 3),
                    limit=round(allowed, 3),
                    unit="mm",
                    source=source,
                    message=f"{total:.2f} mm of {net} on plane layer {role.name} ({', '.join(role.nets) or 'no net'})",
                )
            )
    return findings


def _neighbours(board: Board, layer: str) -> list[str]:
    copper = list(board.copper_layers)
    if layer not in copper:
        return []
    i = copper.index(layer)
    return [copper[j] for j in (i - 1, i + 1) if 0 <= j < len(copper)]


def _samples(seg: Segment) -> list[XY]:
    length = math.dist((seg.start.x, seg.start.y), (seg.end.x, seg.end.y))
    n = max(1, math.ceil(length / STEP_MM))
    return [
        (seg.start.x + (seg.end.x - seg.start.x) * k / n, seg.start.y + (seg.end.y - seg.start.y) * k / n)
        for k in range(n + 1)
    ]


@check("t2.reference_plane", 2)
def reference_plane(board: Board, constraints: Constraints) -> CheckResult:
    groups = [g for g in constraints.spec.groups if g.reference]
    if not groups:
        raise SkipCheck("no group names a reference")
    findings: list[Finding] = []
    for g in groups:
        nets = sorted({n.name for n in board.nets if any(fnmatch.fnmatchcase(n.name, p) for p in g.nets)})
        zones = [
            (set(z.layers), np.asarray([(p.x, p.y) for p in z.outline], dtype=np.float64))
            for z in board.zones
            if z.net in g.reference and len(z.outline) >= 3
        ]
        source = next((str(lim.source) for _, lim in g.limits()), str(g.source) if g.source else "constraints")
        for net in nets:
            gap_len = 0.0
            first: tuple[float, float, str] | None = None
            for seg in (s for s in board.segments if s.net == net):
                layers = set(_neighbours(board, seg.layer))
                pts = _samples(seg)
                step = math.dist((seg.start.x, seg.start.y), (seg.end.x, seg.end.y)) / max(1, len(pts) - 1)
                tested = np.asarray(pts[1:], dtype=np.float64)
                over = np.zeros(len(tested), dtype=np.bool_)
                for on, corners in zones:
                    if layers & on:
                        over |= inside(tested, corners)
                for p, covered in zip(pts[1:], over, strict=True):
                    if not covered:
                        gap_len += step
                        if first is None:
                            first = (p[0], p[1], seg.layer)
            if first is None:
                continue
            findings.append(
                Finding(
                    rule_id="t2.reference_plane",
                    group=g.name,
                    method=methods.ZONE_UNDER_TRACK,
                    tier=2,
                    severity=Severity.ERROR,
                    subject=net,
                    x=round(first[0], 3),
                    y=round(first[1], 3),
                    layer=first[2],
                    measured=round(gap_len, 3),
                    limit=0.0,
                    unit="mm",
                    source=source,
                    message=(
                        f"group {g.name}: {gap_len:.2f} mm of {net} not over {'/'.join(g.reference)} "
                        f"on an adjacent layer; first at ({first[0]:.2f}, {first[1]:.2f})"
                    ),
                )
            )
    return CheckResult(findings, note=f"reference planes: {NOTE}")
