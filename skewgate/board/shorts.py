# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper of two nets that overlaps: tracks, arcs, vias and pads, without fills (skewgate.board.foreign has these).

Everything is cut into short capsules (a line with a radius; a via is one without length), which are compared where they
share a cell of a grid. A rectangular pad counts there with the circle around it and is then taken with its corners."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import combinations, pairwise

import numpy as np
from numpy.typing import NDArray

from skewgate.board.graph import XY, Floats, Item, net_items, pad_corners, path_gap
from skewgate.board.model import Board
from skewgate.board.samples import arc_points

CELL_MM = 1.0
ARC_PARTS = 16
OVERLAP_MM = 0.01  # copper that overlaps by less is a matter of rounding
KNOWN = ("circle", "oval", "rect", "roundrect")  # pad shapes that `size` and `angle` describe

type Ints = NDArray[np.int64]


@dataclass(frozen=True)
class Short:
    """A place where two nets overlap: its deepest overlap, and how many pairs of items overlap there."""

    nets: tuple[str, str]
    layer: str
    what: tuple[str, str]  # e.g. "pad U1.A5", "track"
    depth: float
    at: XY
    count: int
    lone: str | None = None  # the net of the two that has one pad and nothing else to go to


@dataclass(frozen=True)
class _Part:
    net: str
    what: str
    owner: int
    line: tuple[XY, XY]
    radius: float
    corners: Floats | None = None  # rectangular pads


@dataclass(frozen=True)
class _Overlap:
    layer: str
    a: _Part
    b: _Part
    depth: float

    @property
    def rank(self) -> tuple[float, tuple[XY, XY], tuple[XY, XY]]:
        return (-self.depth, self.a.line, self.b.line)


def _cut(a: XY, b: XY) -> Iterator[tuple[XY, XY]]:
    n = max(1, math.ceil(math.dist(a, b) / CELL_MM))
    at = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
    yield from pairwise(at)


def _pad_part(board: Board, item: Item, net: str, owner: int) -> _Part | None:
    pad = board.pads[item.index]
    assert item.center is not None
    (hx, hy), c = item.half, item.center
    what = f"pad {pad.refdes}.{pad.pin}"
    if pad.shape not in KNOWN or min(hx, hy) <= 0:
        return None
    if pad.shape in ("circle", "oval") and abs(hx - hy) < 1e-6:
        return _Part(net, what, owner, (c, c), hx)
    if item.angle is None or pad.shape == "circle":
        return None
    if pad.shape == "oval":
        long, turn = abs(hx - hy), math.radians(item.angle + (0 if hx > hy else 90))
        d = (long * math.cos(turn), -long * math.sin(turn))
        return _Part(net, what, owner, ((c[0] - d[0], c[1] - d[1]), (c[0] + d[0], c[1] + d[1])), min(hx, hy))
    return _Part(net, what, owner, (c, c), math.hypot(hx, hy), pad_corners(item))


def _parts(board: Board) -> tuple[dict[str, list[_Part]], int]:
    """Layer -> its parts, and the number of pads left out because their shape is not known."""
    out: dict[str, list[_Part]] = defaultdict(list)
    left = owner = 0
    pads = Counter(p.net for p in board.pads)
    for net, items in sorted(net_items(board).items()):
        for item in items:
            owner += 1
            if item.kind == "pad" and board.pads[item.index].free and pads[net] == 1:
                continue
            parts: list[_Part] = []
            if item.kind == "track":
                points = list(item.path)
                if len(points) == 3:
                    points = arc_points(board.arcs[item.index - len(board.segments)], ARC_PARTS)
                for a, b in pairwise(points):
                    parts += [_Part(net, "track", owner, line, item.width / 2) for line in _cut(a, b)]
            elif item.kind == "via" and item.center is not None:
                parts = [_Part(net, "via", owner, (item.center, item.center), item.width / 2)]
            elif item.kind == "pad":
                pad = _pad_part(board, item, net, owner)
                left += pad is None
                parts = [pad] if pad else []
            for layer in item.layers if parts else ():
                out[layer] += parts
    return out, left


def _near(lines: Floats, radius: Floats, net: Ints) -> Iterator[tuple[Ints, Ints]]:
    """Index pairs of parts of two nets that share a cell; a pair may come more than once."""
    lo = np.floor((np.minimum(lines[:, :2], lines[:, 2:]) - radius[:, None]) / CELL_MM).astype(np.int64)
    hi = np.floor((np.maximum(lines[:, :2], lines[:, 2:]) + radius[:, None]) / CELL_MM).astype(np.int64)
    wide = hi - lo + 1
    n = wide[:, 0] * wide[:, 1]
    who = np.repeat(np.arange(len(n)), n)
    k = np.arange(len(who)) - np.repeat(np.cumsum(n) - n, n)
    x, y = lo[who, 0] + k % wide[who, 0], lo[who, 1] + k // wide[who, 0]
    cell = (x - x.min()) * (int(y.max() - y.min()) + 1) + y - y.min()
    order = np.argsort(cell, kind="stable")
    cell, who = cell[order], who[order]
    for step in range(1, len(cell)):
        same = cell[step:] == cell[:-step]
        if not same.any():
            return
        i, j = who[:-step][same], who[step:][same]
        other = net[i] != net[j]
        yield i[other], j[other]


def _to_line(p: Floats, a: Floats, b: Floats) -> Floats:
    d = b - a
    length2 = np.maximum((d * d).sum(axis=1), 1e-18)
    t = np.clip(((p - a) * d).sum(axis=1) / length2, 0.0, 1.0)
    return np.hypot(*(p - a - t[:, None] * d).T)


def _apart(p: Floats, q: Floats) -> Floats:
    """Distance between the lines of two tables, row by row."""
    a, b, c, d = p[:, :2], p[:, 2:], q[:, :2], q[:, 2:]
    ends = np.minimum(
        np.minimum(_to_line(a, c, d), _to_line(b, c, d)), np.minimum(_to_line(c, a, b), _to_line(d, a, b))
    )

    def side(u: Floats, v: Floats, w: Floats) -> Floats:
        return (v[:, 0] - u[:, 0]) * (w[:, 1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (w[:, 0] - u[:, 0])

    crossed = (side(a, b, c) * side(a, b, d) < 0) & (side(c, d, a) * side(c, d, b) < 0)
    return np.where(crossed, 0.0, ends)


def _apart_along(p: Floats, q: Floats) -> float:
    """Widest gap between two convex shapes along the normals of their edges; negative: how far they overlap."""
    edges = np.concatenate([np.roll(p, -1, axis=0) - p, np.roll(q, -1, axis=0) - q])
    size = np.hypot(edges[:, 0], edges[:, 1])
    edges = edges[size > 1e-9] / size[size > 1e-9, None]
    normal = np.stack((edges[:, 1], -edges[:, 0]))
    a, b = p @ normal, q @ normal
    return float(np.maximum(b.min(axis=0) - a.max(axis=0), a.min(axis=0) - b.max(axis=0)).max())


def _depth(a: _Part, b: _Part) -> float:
    """How far a rectangular pad and another part overlap; 0 or less: not."""
    if a.corners is None:
        a, b = b, a
    assert a.corners is not None
    other = np.asarray(b.line, dtype=np.float64) if b.corners is None else b.corners
    radius = b.radius if b.corners is None else 0.0
    apart = _apart_along(a.corners, other)
    if apart < 0 or b.corners is not None:
        return radius - apart
    # outside: a corner may be the nearest, which the normals do not tell
    ring: list[XY] = [(float(x), float(y)) for x, y in a.corners]
    return radius - min(path_gap(edge, b.line) for edge in pairwise((*ring, ring[0])))


def _places(rows: list[_Overlap]) -> list[list[_Overlap]]:
    """Overlaps that share an item, on any layer, are one place."""
    parent = {n: n for r in rows for n in (r.a.owner, r.b.owner)}

    def find(n: int) -> int:
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    for r in rows:
        parent[find(r.a.owner)] = find(r.b.owner)
    out: dict[int, list[_Overlap]] = defaultdict(list)
    for r in rows:
        out[find(r.a.owner)].append(r)
    return list(out.values())


def _tied(board: Board) -> set[tuple[str, str]]:
    """Pairs of nets that a net tie joins."""
    out: set[tuple[str, str]] = set()
    for fp in board.footprints:
        for group in fp.net_tie_groups:
            out |= {*combinations(sorted({p.net for p in fp.pads if p.pin in group and p.net}), 2)}
    return out


def _overlaps(parts: list[_Part], layer: str, tied: set[tuple[str, str]]) -> Iterator[_Overlap]:
    lines = np.asarray([(*p.line[0], *p.line[1]) for p in parts], dtype=np.float64)
    radius = np.asarray([p.radius for p in parts], dtype=np.float64)
    number = {n: i for i, n in enumerate(sorted({p.net for p in parts}))}
    found: dict[tuple[int, int], _Overlap] = {}
    for i, j in _near(lines, radius, np.asarray([number[p.net] for p in parts], dtype=np.int64)):
        over = radius[i] + radius[j] - _apart(lines[i], lines[j])
        for k in np.flatnonzero(over >= OVERLAP_MM).tolist():
            a, b = sorted((parts[int(i[k])], parts[int(j[k])]), key=lambda p: p.net)
            if (a.net, b.net) in tied:
                continue
            depth = float(over[k]) if a.corners is None and b.corners is None else _depth(a, b)
            key = (a.owner, b.owner)
            if depth >= OVERLAP_MM and (key not in found or (-depth, a.line, b.line) < found[key].rank):
                found[key] = _Overlap(layer, a, b, depth)
    yield from found.values()


def shorts(board: Board) -> tuple[list[Short], int]:
    """The places where two nets overlap, and the number of pads whose shape is not known. Nets that a net tie joins
    are left out, and pads of pins that are free by the file."""
    tied = _tied(board)
    by_layer, left = _parts(board)
    pairs: dict[tuple[str, str], list[_Overlap]] = defaultdict(list)
    for layer in (la for la in board.copper_layers if la in by_layer):
        for o in _overlaps(by_layer[layer], layer, tied):
            pairs[(o.a.net, o.b.net)].append(o)
    order = {name: i for i, name in enumerate(board.copper_layers)}
    pads = Counter(p.net for p in board.pads)
    out: list[Short] = []
    for nets, rows in sorted(pairs.items()):
        for place in _places(rows):
            worst = min(place, key=lambda o: (round(-o.depth, 6), order[o.layer], o.a.owner, o.b.owner))
            # the smaller part says best where it is
            (x0, y0), (x1, y1) = min((worst.a, worst.b), key=lambda p: math.dist(*p.line) + p.radius).line
            items = len({(o.a.owner, o.b.owner) for o in place})
            at = ((x0 + x1) / 2, (y0 + y1) / 2)
            lone = next((n for n in nets if pads[n] == 1), None)
            out.append(Short(nets, worst.layer, (worst.a.what, worst.b.what), worst.depth, at, items, lone))
    return sorted(out, key=lambda s: (s.nets, s.at)), left
