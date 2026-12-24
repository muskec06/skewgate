# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""The copper of zones as one question: is this point over copper of these nets on this layer? (D-203)

The fills stored in the board file answer it; where the file holds none, the zone outline taken as filled. A fill is as
old as the last fill in KiCad: whether it still matches the tracks cannot be seen from the file.
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np

from skewgate.board.graph import Bools, Floats, inside
from skewgate.board.model import Board, Zone

FILLED = "copper as filled in the board file"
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


class Planes:
    """Zone copper of a board by net and layer."""

    def __init__(self, board: Board, nets: Iterable[str]) -> None:
        wanted = set(nets)
        zones = [z for z in board.zones if z.net in wanted]
        self.filled = bool(zones) and all(z.fills is not None for z in zones)
        self._by_place: dict[tuple[str, str], list[tuple[Floats, Floats, Floats]]] = {}
        for zone in zones:
            for layer, corners in contours(zone):
                box = (corners.min(axis=0), corners.max(axis=0), corners)
                self._by_place.setdefault((zone.net or "", layer), []).append(box)

    @property
    def note(self) -> str:
        return FILLED if self.filled else OUTLINES

    def over(self, points: Floats, nets: Iterable[str], layers: Iterable[str]) -> Bools:
        """For each point whether any of `nets` has copper there on any of `layers`."""
        out = np.zeros(len(points), dtype=np.bool_)
        on = tuple(layers)
        for net in nets:
            for layer in on:
                for low, high, corners in self._by_place.get((net, layer), []):
                    open_ = np.flatnonzero(~out & (points >= low).all(axis=1) & (points <= high).all(axis=1))
                    if len(open_):
                        out[open_] = inside(points[open_], corners)
        return out
