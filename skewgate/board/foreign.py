# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper of one net inside the fill of another."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from skewgate.board.model import Board
from skewgate.board.planes import Planes
from skewgate.board.samples import track_points

type Item = tuple[str, int, str]  # kind, number, net


@dataclass(frozen=True)
class Foreign:
    """Items of other nets inside the fills of `net` on `layer`; `first` is one of them at (x, y)."""

    layer: str
    net: str
    items: frozenset[Item]
    first: Item
    x: float
    y: float


type Places = dict[str, tuple[list[tuple[float, float]], list[Item]]]  # layer -> points, the item of each


def items_by_layer(board: Board, tracks: bool = True) -> Places:
    """Layer -> points and the item that each belongs to; `tracks`: with points along them."""
    copper = board.copper_layers
    order = {name: i for i, name in enumerate(copper)}
    out: dict[str, tuple[list[tuple[float, float]], list[Item]]] = defaultdict(lambda: ([], []))

    def add(layer: str, x: float, y: float, item: Item) -> None:
        out[layer][0].append((x, y))
        out[layer][1].append(item)

    for i, v in enumerate(board.vias):
        lo, hi = sorted(order.get(name, 0) for name in v.layers)
        for layer in copper[lo : hi + 1]:
            add(layer, v.position.x, v.position.y, ("via", i, v.net or ""))
    for i, p in enumerate(board.pads):
        for layer in p.layers:
            if layer in order:
                add(layer, p.position.x, p.position.y, ("pad", i, p.net or ""))
    n = 0
    for net, lines in track_points(board).items() if tracks else ():
        for t in lines:
            n += 1
            for x, y in t.points.tolist():
                add(t.layer, x, y, ("track", n, net))
    return out


def foreign_copper(board: Board, places: Places | None = None) -> list[Foreign]:
    """Tracks (points at most 0.1 mm apart), via and pad centres, or `places`, inside a fill of another net."""
    poured = tuple(z for z in board.zones if not z.drawn)
    nets = sorted({z.net for z in poured if z.net and z.fills})
    planes = Planes(board.model_copy(update={"zones": poured}), nets)
    out: list[Foreign] = []
    for layer, (points, items) in (items_by_layer(board) if places is None else places).items() if nets else ():
        at = np.asarray(points, dtype=np.float64)
        for net in nets:
            hit = [k for k in np.flatnonzero(planes.over(at, [net], [layer])).tolist() if items[k][2] != net]
            if hit:
                x, y = points[hit[0]]
                out.append(Foreign(layer, net, frozenset(items[k] for k in hit), items[hit[0]], x, y))
    return out
