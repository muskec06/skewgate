# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""What forms a slot in a plane: clearance holes of two vias or pads with no copper left between them (D-210).

Geometry read off the board file, no limit of its own: copper stays between two holes where their distance leaves at
least the zone's minimum width besides both clearances.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from skewgate.board.graph import EPS, XY
from skewgate.board.model import Board
from skewgate.board.planes import Hole, Planes, voids
from skewgate.report.model import Change


def signal_holes(board: Board, nets: set[str]) -> list[Hole]:
    """Vias and through pads of `nets`, one hole for each size of their copper."""
    copper = board.copper_layers
    order = {name: i for i, name in enumerate(copper)}
    out: list[Hole] = []

    def add(net: str, at: XY, sizes: dict[str, float]) -> None:
        for d in dict.fromkeys(sizes.values()):
            out.append(Hole(net, at, d / 2, frozenset(la for la, x in sizes.items() if x == d)))

    for v in board.vias:
        if v.net in nets:
            lo, hi = sorted(order.get(name, 0) for name in v.layers)
            add(v.net or "", (v.position.x, v.position.y), {la: v.diameter(la) for la in copper[lo : hi + 1]})
    for p in board.pads:
        on = [la for la in p.layers if la in order]
        if p.net in nets and len(on) > 1:
            there = {la: p.on(la) for la in on}
            for middle in dict.fromkeys(q.middle for q in there.values()):
                add(p.net or "", middle, {la: min(q.size) for la, q in there.items() if q.middle == middle})
    return out


@dataclass(frozen=True)
class Slot:
    text: str
    change: Change | None  # the clearance at which copper stays between the holes; None: not at any


class Slots:
    """Clearance holes of every other net in the planes of `nets`."""

    def __init__(self, board: Board, planes: Planes, nets: tuple[str, ...]) -> None:
        holes = signal_holes(board, {n.name for n in board.nets} - set(nets))
        radius = voids(planes, holes, nets, board.copper_layers)
        self._holes = {
            layer: [(h, radius[h.at, layer]) for h in holes if layer in h.layers and (h.at, layer) in radius]
            for layer in board.copper_layers
        }
        self._centres = {
            layer: np.asarray([h.at for h, _ in found], dtype=np.float64)
            for layer, found in self._holes.items()
            if found
        }
        self._least: dict[str, float] = {}  # narrowest copper that a zone of these nets keeps, per layer
        for z in board.zones:
            for layer in z.layers if z.net in nets else ():
                self._least[layer] = max(self._least.get(layer, 0.0), z.min_thickness or 0.0)

    def _nearest(self, at: XY, layer: str) -> list[tuple[Hole, float]]:
        centres = self._centres.get(layer)
        if centres is None:
            return []
        far = np.hypot(centres[:, 0] - at[0], centres[:, 1] - at[1])
        return [self._holes[layer][k] for k in np.argsort(far, kind="stable")[:2].tolist()]

    def hole_at(self, at: XY, layers: Iterable[str]) -> float:
        """Diameter of the clearance hole that `at` lies in, 0 when it lies in none."""
        near = [hole for layer in layers for hole in self._nearest(at, layer)]
        return max((2 * r for h, r in near if math.dist(h.at, at) <= r + EPS), default=0.0)

    def at(self, at: XY, layers: Iterable[str]) -> Slot | None:
        """The two holes nearest to `at` when they leave no copper between them; of several layers the one that needs
        the smallest change, as one plane next to the track is enough."""
        found: list[tuple[float, Slot]] = []
        for layer in layers:
            near = self._nearest(at, layer)
            if len(near) < 2:
                continue
            (a, ra), (b, rb) = near
            apart, least = math.dist(a.at, b.at), self._least.get(layer, 0.0)
            if apart - ra - rb >= least - EPS:
                continue
            clearance = math.floor(1000 * (apart - a.radius - b.radius - least) / 2 + 1e-6) / 1000
            needed = math.ceil(1000 * (ra + rb + least) - 1e-6) / 1000
            text = (
                f"on {layer} the clearance holes of {a.net} and {b.net} leave no copper between them ({apart:.2f} mm "
                f"apart, copper {2 * a.radius:.2f} and {2 * b.radius:.2f} mm, clearance {ra - a.radius:.2f} and "
                f"{rb - b.radius:.2f} mm); it stays "
            )
            if least:
                text += f"at a clearance of {clearance:.3f} mm or less, or " if clearance > 0 else ""
                text += f"with the holes {needed:.2f} mm apart (zone width {least:g} mm or more)"
            else:  # IPC-2581 does not hold it
                text += "at a smaller clearance or with the holes farther apart; the file does not say how narrow the "
                text += "plane may get"
            change = Change(action="clearance", mm=clearance) if least and clearance > 0 else None
            found.append((clearance, Slot(text, change)))
        return max(found, key=lambda f: f[0])[1] if found else None
