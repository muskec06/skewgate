# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Poured copper whose net the file does not name, taken as the net of the vias that stand in it (D-303).

Converters lose the net of whole planes. A via joins the copper around it, so a fill in which the vias of one net stand,
and of no other, is of that net. With vias of two nets the zone stays as it is: t1.short tells what it joins.

An area over most of an inner layer that has no net and hardly any fill was poured again after its net was lost, clear
of every via: what the board has there is not in the file, and the layer is one of `Board.unknown_planes`.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from skewgate.board.graph import Floats, inside
from skewgate.board.model import Board, Zone

PLANE = 0.5  # share of the board's box from which an area is a plane, and below which its fill is not
MIN_VIAS = 3  # fewer may be a mark or a part of a drawing that a via happens to touch


def with_nets(board: Board) -> Board:
    board = _named(board)
    planes = _poured_again(board)
    if not planes:
        return board
    return board.model_copy(update={"unknown_planes": tuple(la for la in board.copper_layers if la in planes)})


def _area(xy: Floats) -> float:
    x, y = xy[:, 0], xy[:, 1]
    return abs(float((x * np.roll(y, 1) - np.roll(x, 1) * y).sum())) / 2


def _poured_again(board: Board) -> set[str]:
    lost = [z for z in board.zones if not z.net and z.fills and not z.drawn and z.part is None]
    if not lost or not board.pads:
        return set()
    at = np.array([(p.position.x, p.position.y) for p in board.pads], dtype=float)
    box = float(np.prod(at.max(axis=0) - at.min(axis=0)))
    filled: dict[str, float] = {}
    for z in board.zones:
        for f in z.fills or ():
            filled[f.layer] = filled.get(f.layer, 0.0) + _area(np.array(f.xy, dtype=float).reshape(-1, 2))
    inner = board.copper_layers[1:-1]
    return {
        la
        for z in lost
        if _area(np.array([(p.x, p.y) for p in z.outline], dtype=float)) >= PLANE * box > 0
        for la in z.layers
        if la in inner and filled.get(la, 0.0) < PLANE * box
    }


def _named(board: Board) -> Board:
    lost = [i for i, z in enumerate(board.zones) if not z.net and z.fills and not z.drawn and z.part is None]
    vias = [v for v in board.vias if v.net]
    if not lost or not vias:
        return board
    order = {name: i for i, name in enumerate(board.copper_layers)}
    at = np.array([(v.position.x, v.position.y) for v in vias], dtype=float)
    span = np.array([sorted(order[la] for la in (v.layers[0], v.layers[-1])) for v in vias])
    zones = list(board.zones)
    named: dict[str, int] = {}
    for i in lost:
        nets, count = _standing(zones[i], [v.net or "" for v in vias], at, span, order)
        if len(nets) == 1 and count >= MIN_VIAS:
            (net,) = nets
            zones[i] = zones[i].model_copy(update={"net": net})
            for f in zones[i].fills or ():
                key = f"{f.layer}: {net}"
                named[key] = max(named.get(key, 0), count)
    if not named:
        return board
    return board.model_copy(
        update={"zones": tuple(zones), "adopted": tuple(f"{k}, {n} vias" for k, n in named.items())}
    )


def _standing(
    zone: Zone, nets: list[str], at: Floats, span: NDArray[np.int64], order: dict[str, int]
) -> tuple[set[str], int]:
    """The nets of the vias inside the fills of a zone, and how many vias."""
    found: set[int] = set()
    for f in zone.fills or ():
        if f.layer not in order:  # solder mask, silkscreen
            continue
        poly = np.array(f.xy, dtype=float).reshape(-1, 2)
        k = order[f.layer]
        lo, hi = poly.min(axis=0), poly.max(axis=0)
        near = np.flatnonzero(((at >= lo) & (at <= hi)).all(axis=1) & (span[:, 0] <= k) & (k <= span[:, 1]))
        if near.size:
            found |= {int(n) for n in near[inside(at[near], poly)]}
    return {nets[n] for n in found}, len(found)
