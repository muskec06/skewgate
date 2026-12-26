# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""The copper of zones as one question: is this point over copper of these nets on this layer? (D-203)

The fills stored in the board file answer it; where the file holds none, the zone outline taken as filled. A fill is as
old as the last fill in KiCad: whether it still matches the tracks cannot be seen from the file.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from statistics import median

import numpy as np

from skewgate.board.graph import EPS, XY, Bools, Edges, Floats, inside, nearest_edge
from skewgate.board.model import Board, Zone

FILLED = "copper as filled in the board file"
AROUND = 8  # points of the ring that says whether a hole has copper around it
VOID_MM = 2.0  # a hole whose centre is farther from the copper lies outside the plane, not in a void of it
MANY = 8  # from this many areas on `over` sorts the points once
RING_MM = 0.1  # how far outside the void that ring lies
OUTLINES = "no fill in the board file: zone outlines treated as filled, antipads and slots not seen"


def contours(zone: Zone) -> list[tuple[str, Floats]]:
    """(layer, corners) of the zone's copper: its fills, or its outline on every layer when the file holds no fills."""
    if zone.fills is None:
        if len(zone.outline) < 3:
            return []
        corners = np.asarray([(p.x, p.y) for p in zone.outline], dtype=np.float64)
        return [(layer, corners) for layer in zone.layers]
    fills = [(f.layer, np.asarray(f.xy, dtype=np.float64).reshape(-1, 2)) for f in zone.fills]
    return [(layer, corners) for layer, corners in fills if len(corners) >= 3]


def _in_box(points: Floats, low: Floats, high: Floats) -> Bools:
    x, y = points[:, 0], points[:, 1]
    return (x >= low[0]) & (x <= high[0]) & (y >= low[1]) & (y <= high[1])


class Planes:
    """Zone copper of a board by net and layer."""

    def __init__(self, board: Board, nets: Iterable[str]) -> None:
        wanted = set(nets)
        zones = [z for z in board.zones if z.net in wanted]
        self.filled = bool(zones) and all(z.fills is not None for z in zones)
        self._by_place: dict[tuple[str, str], list[Edges]] = {}
        for zone in zones:
            for layer, corners in contours(zone):
                self._by_place.setdefault((zone.net or "", layer), []).append(Edges.of(corners))

    @property
    def note(self) -> str:
        return FILLED if self.filled else OUTLINES

    def over(self, points: Floats, nets: Iterable[str], layers: Iterable[str]) -> Bools:
        """For each point whether any of `nets` has copper there on any of `layers`."""
        out = np.zeros(len(points), dtype=np.bool_)
        on = tuple(layers)
        for net in nets:
            for layer in on:
                areas = self._by_place.get((net, layer), [])
                rows = np.argsort(points[:, 0], kind="stable") if len(areas) >= MANY else None
                at = points if rows is None else points[rows]
                for area in areas:
                    low, high = area.box()
                    if rows is None:
                        open_ = np.flatnonzero(~out & _in_box(points, low, high))
                    else:  # those in the area's columns, then in its box
                        first = int(np.searchsorted(at[:, 0], float(low[0])))
                        last = int(np.searchsorted(at[:, 0], float(high[0]), "right"))
                        open_ = rows[first:last][_in_box(at[first:last], low, high)]
                        open_ = open_[~out[open_]]
                    if len(open_):
                        out[open_] = inside(points[open_], area)
        return out

    def distances(self, points: Floats, nets: Iterable[str], layer: str) -> Floats:
        """From points off the copper to its nearest edge, mm; infinite beyond VOID_MM."""
        out = np.full(len(points), np.inf)
        for net in nets:
            for area in self._by_place.get((net, layer), []):
                low, high = area.box()
                near = np.flatnonzero(_in_box(points, low - VOID_MM, high + VOID_MM))
                if len(near):
                    out[near] = np.minimum(out[near], nearest_edge(points[near], area, VOID_MM))
        return out

    def around(self, points: Floats, net: str, layer: str) -> Bools:
        """Whether the plane is there at each point or around the void at it: copper on at least half of a ring."""
        out = self.over(points, [net], [layer])
        edge = self.distances(points, [net], layer)
        rows = np.flatnonzero(~out & np.isfinite(edge))
        if len(rows) and self.filled:
            ring = self.over(_ring(points[rows], edge[rows] + RING_MM), [net], [layer]).reshape(-1, AROUND)
            out[rows] = ring.sum(axis=1) * 2 >= AROUND
        return out

    def joins(self, points: Floats, radius: Floats, net: str, layer: str) -> Bools:
        """Whether copper of `radius` around each point meets the plane (a via, with or without thermal spokes)."""
        return self.over(points, [net], [layer]) | (self.distances(points, [net], layer) <= radius + EPS)


def _ring(points: Floats, radius: Floats) -> Floats:
    """AROUND points on a circle around each point, row by row."""
    turn = 2 * math.pi * np.arange(AROUND) / AROUND
    offsets = np.stack((np.cos(turn), np.sin(turn)), axis=1)[None, :, :] * radius[:, None, None]
    return (points[:, None, :] + offsets).reshape(-1, 2)


@dataclass(frozen=True)
class Hole:
    """A via or through pad of a signal: the planes keep clear of it."""

    net: str
    at: XY
    radius: float
    layers: frozenset[str]


def voids(
    planes: Planes, holes: list[Hole], nets: tuple[str, ...], layers: Iterable[str]
) -> dict[tuple[XY, str], float]:
    """(position, layer) -> radius of the void that the plane of `nets` leaves around each hole.

    The radius is read off the copper: from the centre to its nearest edge. Next to a slot that can be too much, so it
    is at most the hole's own radius and the layer's usual clearance, the median of the holes with copper around."""
    out: dict[tuple[XY, str], float] = {}
    if not planes.filled:
        return out
    for layer in layers:
        here = [h for h in holes if layer in h.layers]
        if not here:
            continue
        centres = np.asarray([h.at for h in here], dtype=np.float64)
        free = ~planes.over(centres, nets, [layer])
        edge = np.where(free, planes.distances(centres, nets, layer), np.inf)
        near = [(h, d) for h, d in zip(here, edge.tolist(), strict=True) if math.isfinite(d)]
        if not near:
            continue
        where = np.asarray([h.at for h, _ in near], dtype=np.float64)
        ring = _ring(where, np.asarray([d for _, d in near], dtype=np.float64) + RING_MM)
        covered = planes.over(ring, nets, [layer]).reshape(-1, AROUND).sum(axis=1) >= AROUND - 1
        clear = [d - h.radius for (h, d), closed in zip(near, covered, strict=True) if closed]
        if clear:
            # one point may lie on the slit that joins the hole to the contour
            usual = max(0.0, median(clear))
            out |= {(h.at, layer): min(d, h.radius + usual) for h, d in near}
    return out
