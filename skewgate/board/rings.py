# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Vias and pads that keep their copper only on the layers where something joins them (KiCad "remove unused layers",
D-278). The file names the layers joined by zones; tracks are looked up here."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping

import numpy as np

from skewgate.board.graph import Floats
from skewgate.board.model import Arc, Board, Point, Segment


class _Tracks:
    """Tracks by net and layer; an arc counts as its two chords."""

    def __init__(self, segments: tuple[Segment, ...], arcs: tuple[Arc, ...], nets: set[str | None]) -> None:
        rows: dict[tuple[str | None, str], list[tuple[float, float, float, float]]] = defaultdict(list)
        for s in segments:
            if s.net in nets:
                rows[(s.net, s.layer)].append((s.start.x, s.start.y, s.end.x, s.end.y))
        for a in arcs:
            if a.net in nets:
                rows[(a.net, a.layer)].append((a.start.x, a.start.y, a.mid.x, a.mid.y))
                rows[(a.net, a.layer)].append((a.mid.x, a.mid.y, a.end.x, a.end.y))
        self.rows: dict[tuple[str | None, str], Floats] = {k: np.asarray(v, dtype=np.float64) for k, v in rows.items()}

    def reach(self, net: str | None, layer: str, at: Point, radius: float) -> bool:
        lines = self.rows.get((net, layer))
        if lines is None:
            return False
        a, d = lines[:, :2], lines[:, 2:] - lines[:, :2]
        p = np.asarray([at.x, at.y]) - a
        t = np.clip((p * d).sum(axis=1) / np.maximum((d * d).sum(axis=1), 1e-18), 0.0, 1.0)
        return bool((np.hypot(*(p - t[:, None] * d).T) <= radius).any())


def with_rings(
    board: Board, vias: Mapping[int, frozenset[str]], pads: Mapping[tuple[int, int], frozenset[str]]
) -> Board:
    """The board with `rings` of these vias and of these pads (footprint, pad), each given with the layers
    where it has copper by the file."""
    if not vias and not pads:
        return board
    copper = board.copper_layers
    nets = {board.vias[i].net for i in vias} | {board.footprints[f].pads[p].net for f, p in pads}
    tracks = _Tracks(board.segments, board.arcs, nets)
    new_vias = list(board.vias)
    for i, sure in vias.items():
        v = new_vias[i]
        lo, hi = sorted(copper.index(la) if la in copper else 0 for la in v.layers)
        keep = [
            la for la in copper[lo : hi + 1] if la in sure or tracks.reach(v.net, la, v.position, v.diameter(la) / 2)
        ]
        if len(keep) <= hi - lo:
            # a via without any ring still has to say so
            rings = tuple((la, v.diameter(la)) for la in keep) or ((copper[lo], v.drill),)
            new_vias[i] = v.model_copy(update={"rings": rings})
    by_part: dict[int, dict[int, frozenset[str]]] = defaultdict(dict)
    for (f, p), sure in pads.items():
        by_part[f][p] = sure
    parts = list(board.footprints)
    for f, sures in by_part.items():
        new_pads = list(parts[f].pads)
        for p, sure in sures.items():
            pad = new_pads[p]
            bare = tuple(
                (la, pad.drill or 0.0)
                for la in pad.layers
                if la in copper
                and la not in sure
                and not tracks.reach(pad.net, la, pad.position, max(pad.on(la).size) / 2)
            )
            kept = tuple(r for r in pad.rings if r[0] not in dict(bare))
            new_pads[p] = pad.model_copy(update={"rings": (*kept, *bare)})
        parts[f] = parts[f].model_copy(update={"pads": tuple(new_pads)})
    return board.model_copy(update={"vias": tuple(new_vias), "footprints": tuple(parts)})
