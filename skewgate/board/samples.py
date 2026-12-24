# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tracks and arcs as points, for questions about the copper around them."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from skewgate.board.graph import XY, Floats
from skewgate.board.length import arc_length
from skewgate.board.model import Arc, Board

STEP_MM = 0.1  # between tested points; a shorter gap cannot be told from the edge of a clearance hole


def arc_points(arc: Arc, n: int) -> list[XY]:
    """n + 1 points evenly along the arc through start, mid and end."""
    (x1, y1), (x2, y2), (x3, y3) = ((p.x - arc.start.x, p.y - arc.start.y) for p in (arc.start, arc.mid, arc.end))
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:  # straight
        return [(arc.start.x + x3 * k / n, arc.start.y + y3 * k / n) for k in range(n + 1)]
    ux = ((x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    turn = arc_length((x1, y1), (x2, y2), (x3, y3)) / math.hypot(ux, uy)
    a1 = math.atan2(y1 - uy, x1 - ux)
    if (math.atan2(y2 - uy, x2 - ux) - a1) % (2 * math.pi) > turn:
        turn = -turn
    r, cx, cy = math.hypot(ux, uy), arc.start.x + ux, arc.start.y + uy
    return [(cx + r * math.cos(a1 + turn * k / n), cy + r * math.sin(a1 + turn * k / n)) for k in range(n + 1)]


@dataclass(frozen=True)
class TrackPoints:
    """A track or arc as points at most STEP_MM apart, both ends included."""

    layer: str
    points: Floats
    step: float


def track_points(board: Board) -> dict[str, list[TrackPoints]]:
    out: dict[str, list[TrackPoints]] = defaultdict(list)
    for s in board.segments:
        a, b = (s.start.x, s.start.y), (s.end.x, s.end.y)
        length = math.dist(a, b)
        if s.net and length > 0:
            n = max(1, math.ceil(length / STEP_MM))
            pts = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
            out[s.net].append(TrackPoints(s.layer, np.asarray(pts, dtype=np.float64), length / n))
    for arc in board.arcs:
        length = arc_length(*((p.x, p.y) for p in (arc.start, arc.mid, arc.end)))
        if arc.net and length > 0:
            n = max(1, math.ceil(length / STEP_MM))
            out[arc.net].append(TrackPoints(arc.layer, np.asarray(arc_points(arc, n), dtype=np.float64), length / n))
    return out
