# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper of one net inside the fill of another."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from skewgate.board.graph import Floats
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


@dataclass(frozen=True)
class Places:
    """Points of one layer; `owner` gives for each the number of its item."""

    points: Floats
    owner: NDArray[np.int64]
    items: list[Item]


def items_by_layer(board: Board, tracks: bool = True) -> dict[str, Places]:
    """Layer -> its points and items; `tracks`: with points along them."""
    copper = board.copper_layers
    order = {name: i for i, name in enumerate(copper)}
    points: dict[str, list[Floats]] = defaultdict(list)
    items: dict[str, list[Item]] = defaultdict(list)

    def add(layer: str, at: Floats, item: Item) -> None:
        points[layer].append(at)
        items[layer].append(item)

    for i, v in enumerate(board.vias):
        lo, hi = sorted(order.get(name, 0) for name in v.layers)
        at = np.array([[v.position.x, v.position.y]])
        for layer in copper[lo : hi + 1]:
            add(layer, at, ("via", i, v.net or ""))
    for i, p in enumerate(board.pads):
        for layer in p.layers:
            if layer in order:
                middle = p.on(layer).middle
                spots = {(p.position.x, p.position.y), middle} if p.drill else {middle}
                add(layer, np.array(sorted(spots)), ("pad", i, p.net or ""))
    n = 0
    for net, lines in track_points(board).items() if tracks else ():
        for t in lines:
            n += 1
            add(t.layer, t.points, ("track", n, net))
    return {
        layer: Places(np.concatenate(at), np.repeat(np.arange(len(at)), [len(a) for a in at]), items[layer])
        for layer, at in points.items()
    }


def foreign_copper(board: Board, places: dict[str, Places] | None = None) -> list[Foreign]:
    """Tracks (points at most 0.1 mm apart), vias and pads (the middle of the hole and of the copper), or `places`,
    inside a fill of another net."""
    poured = tuple(z for z in board.zones if not z.drawn)
    nets = sorted({z.net for z in poured if z.net and z.fills})
    planes = Planes(board.model_copy(update={"zones": poured}), nets)
    out: list[Foreign] = []
    for layer, there in (items_by_layer(board) if places is None else places).items() if nets else ():
        names = np.array([item[2] for item in there.items], dtype=np.object_)
        for net in nets:
            over = np.flatnonzero(planes.over(there.points, [net], [layer]))
            hit = over[(names != net)[there.owner[over]]] if len(over) else over
            if len(hit):
                x, y = there.points[hit[0]].tolist()
                owners: list[int] = there.owner[hit].tolist()
                items = frozenset(there.items[k] for k in owners)
                out.append(Foreign(layer, net, items, there.items[owners[0]], x, y))
    return out
