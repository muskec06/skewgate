# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper of two nets that overlaps: tracks, arcs, vias and pads, without fills (skewgate.board.foreign has these).

Everything is cut into short capsules (a line with a radius; a via is one without length), which are compared where they
share a cell of a grid. A rectangular pad counts there with the circle around it and is then taken with its corners."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, replace
from itertools import combinations, pairwise

import numpy as np
from numpy.typing import NDArray

from skewgate.board.graph import XY, Floats, Item, net_items, path_gap
from skewgate.board.model import Arc, Board
from skewgate.board.samples import arc_points

CELL_MM = 1.0
ARC_MM = 0.02  # an arc is looked up as chords that leave it by no more, and measured as
FINE = 8  # times as many, which leave it by 1 / 64 of that
TOUCH_MM = 1e-4  # copper this near touches: files round by as much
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
    corners: Floats | None = None  # rectangular pads: the corners' middles, with
    corner: float = 0.0  # this radius around them
    refdes: str = ""  # of a pad
    arc: tuple[Arc, int, int] | None = None  # the line is chord k of n of this arc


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


def _chords(arc: Arc) -> int:
    """How many chords leave the arc by ARC_MM at most: a chord c on radius r leaves it by c * c / 8 r."""
    a, b, c = arc_points(arc, 2)
    ab, bc, ac = math.dist(a, b), math.dist(b, c), math.dist(a, c)
    twice_area = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    if twice_area < 1e-9:
        return 1
    radius = ab * bc * ac / (2 * twice_area)
    length = (ab + bc) * math.pi / 2  # at most: that of two half circles
    return max(2, math.ceil(length / math.sqrt(8 * radius * ARC_MM)))


def _pad_part(board: Board, item: Item, net: str, owner: int) -> _Part | None:
    pad = board.pads[item.index]
    assert item.center is not None
    (hx, hy), c = item.half, (item.center[0] + pad.offset[0], item.center[1] + pad.offset[1])
    what = f"pad {pad.refdes}.{pad.pin}"
    if pad.shape not in KNOWN or min(hx, hy) <= 0:
        return None
    if pad.shape in ("circle", "oval") and abs(hx - hy) < 1e-6:
        return _Part(net, what, owner, (c, c), hx, refdes=pad.refdes)
    if item.angle is None or pad.shape == "circle":
        return None
    turn = math.radians(item.angle)
    cos, sin = math.cos(turn), math.sin(turn)

    def at(x: float, y: float) -> XY:
        return (c[0] + x * cos + y * sin, c[1] - x * sin + y * cos)

    if pad.shape == "oval":
        x, y = max(hx - hy, 0.0), max(hy - hx, 0.0)
        return _Part(net, what, owner, (at(-x, -y), at(x, y)), min(hx, hy), refdes=pad.refdes)
    corner = item.corner if pad.corner_ratio is None or pad.shape == "rect" else pad.corner_ratio * min(pad.size)
    x, y = hx - corner, hy - corner
    corners = np.asarray([at(-x, -y), at(x, -y), at(x, y), at(-x, y)], dtype=np.float64)
    return _Part(net, what, owner, (c, c), math.hypot(hx, hy), corners, corner, pad.refdes)


def _parts(board: Board) -> tuple[dict[str, list[_Part]], int]:
    """Layer -> its parts, and the number of pads left out because their shape is not known."""
    out: dict[str, list[_Part]] = defaultdict(list)
    left = owner = 0
    for net, items in sorted(net_items(board).items()):
        for item in items:
            owner += 1
            parts: list[_Part] = []
            bare: dict[str, float] = {}  # layers with another radius around the hole
            c = item.center
            if item.kind == "track":
                if len(item.path) == 3:
                    arc = board.arcs[item.index - len(board.segments)]
                    n = _chords(arc)
                    chords = enumerate(pairwise(arc_points(arc, n)))
                    parts = [_Part(net, "track", owner, ab, item.width / 2, arc=(arc, k, n)) for k, ab in chords]
                else:
                    parts = [_Part(net, "track", owner, line, item.width / 2) for line in _cut(*item.path)]
            elif item.kind == "via" and c is not None:
                via = board.vias[item.index]
                parts = [_Part(net, "via", owner, (c, c), item.width / 2)]
                if via.rings:
                    bare = dict.fromkeys(item.layers, via.drill / 2) | {la: d / 2 for la, d in via.rings}
            elif item.kind == "pad" and c is not None:
                pad = board.pads[item.index]
                bare = {la: d / 2 for la, d in pad.rings}
                part = _pad_part(board, item, net, owner)
                left += part is None
                parts = [part] if part else []
            for layer in item.layers if parts else ():
                if layer in bare:
                    assert c is not None
                    out[layer].append(_Part(net, parts[0].what, owner, (c, c), bare[layer], refdes=parts[0].refdes))
                else:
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
    edges = np.concatenate([p[1:] - p[:-1], p[:1] - p[-1:], q[1:] - q[:-1], q[:1] - q[-1:]])
    size = np.hypot(edges[:, 0], edges[:, 1])
    if not (size > 1e-9).any():
        return math.dist(p[0], q[0])
    edges = edges[size > 1e-9] / size[size > 1e-9, None]
    # the edges themselves too: a shape can be as thin as a line
    normal = np.stack((np.append(edges[:, 1], edges[:, 0]), np.append(-edges[:, 0], edges[:, 1])))
    a, b = p @ normal, q @ normal
    return float(np.maximum(b.min(axis=0) - a.max(axis=0), a.min(axis=0) - b.max(axis=0)).max())


def _depth(a: _Part, b: _Part) -> float:
    """How far a rectangular pad and another part overlap; negative: the gap between them."""
    if a.corners is None:
        a, b = b, a
    assert a.corners is not None
    other = np.asarray(b.line, dtype=np.float64) if b.corners is None else b.corners
    radius = a.corner + (b.radius if b.corners is None else b.corner)
    apart = _apart_along(a.corners, other)
    if 0 < apart <= radius + TOUCH_MM + ARC_MM:  # a corner may be the nearest, which the edges do not tell
        apart = min(path_gap(e, f) for e in _ring(a.corners) for f in _ring(other))
    return radius - apart


def _fine(part: _Part) -> list[_Part]:
    """The part of an arc in shorter chords; other parts as they are."""
    if part.arc is None:
        return [part]
    arc, k, n = part.arc
    points = arc_points(arc, n * FINE)[k * FINE : (k + 1) * FINE + 1]
    return [replace(part, line=ab, arc=None) for ab in pairwise(points)]


def _overlap(a: _Part, b: _Part) -> float:
    if a.corners is None and b.corners is None:
        p, q = (np.asarray([(*x.line[0], *x.line[1]) for x in _fine(part)], dtype=np.float64) for part in (a, b))
        apart = _apart(np.repeat(p, len(q), axis=0), np.tile(q, (len(p), 1)))
        return a.radius + b.radius - float(apart.min())
    depth = _depth(a, b)
    if (a.arc is None and b.arc is None) or depth < -TOUCH_MM - ARC_MM:
        return depth
    return max(_depth(x, y) for x in _fine(a) for y in _fine(b))


def _ring(corners: Floats) -> list[tuple[XY, XY]]:
    points: list[XY] = [(float(x), float(y)) for x, y in corners]
    return list(pairwise((*points, points[0])))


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
    curved = np.asarray([p.arc is not None for p in parts], dtype=np.bool_)
    reach = radius + TOUCH_MM + np.where(curved, ARC_MM, 0.0)
    found: dict[tuple[int, int], _Overlap] = {}
    for i, j in _near(lines, reach, np.asarray([number[p.net] for p in parts], dtype=np.int64)):
        over = reach[i] + reach[j] - _apart(lines[i], lines[j])
        for k in np.flatnonzero(over >= 0).tolist():
            a, b = sorted((parts[int(i[k])], parts[int(j[k])]), key=lambda p: p.net)
            if (a.net, b.net) in tied:
                continue
            depth = _overlap(a, b)
            key = (a.owner, b.owner)
            if depth >= -TOUCH_MM and (key not in found or (-depth, a.line, b.line) < found[key].rank):
                found[key] = _Overlap(layer, a, b, depth)
    yield from found.values()


def shorts(board: Board) -> tuple[list[Short], int]:
    """The places where two nets overlap, and the number of pads whose shape is not known. Left out: nets that a net tie
    joins, and a pad of a pin that is free by the file, unless two other nets meet on it."""
    tied = _tied(board)
    by_layer, left = _parts(board)
    pairs: dict[tuple[str, str], list[_Overlap]] = defaultdict(list)
    on: dict[str, set[str]] = defaultdict(set)  # net -> nets that it overlaps
    for layer in (la for la in board.copper_layers if la in by_layer):
        for o in _overlaps(by_layer[layer], layer, tied):
            pairs[(o.a.net, o.b.net)].append(o)
    if not board.marks_net_ties:  # pads that a part has on each other are meant to join their nets
        ties = [n for n, rows in pairs.items() if any(o.a.refdes and o.a.refdes == o.b.refdes for o in rows)]
        for nets in ties:
            del pairs[nets]
    for a, b in pairs:
        on[a].add(b)
        on[b].add(a)
    pads = Counter(p.net for p in board.pads if p.net)
    alone = {n for n in on if pads[n] == 1 and len(on[n]) == 1}
    free = {p.net for p in board.pads if p.free} & alone
    order = {name: i for i, name in enumerate(board.copper_layers)}
    out: list[Short] = []
    for nets, rows in sorted(pairs.items()):
        for place in _places(rows) if not free & {*nets} else ():
            worst = min(place, key=lambda o: (round(-o.depth, 6), order[o.layer], o.a.owner, o.b.owner))
            # the smaller part says best where it is
            (x0, y0), (x1, y1) = min((worst.a, worst.b), key=lambda p: math.dist(*p.line) + p.radius).line
            items = len({(o.a.owner, o.b.owner) for o in place})
            at = ((x0 + x1) / 2, (y0 + y1) / 2)
            lone = next((n for n in nets if n in alone), None)
            what = (worst.a.what, worst.b.what)
            out.append(Short(nets, worst.layer, what, max(worst.depth, 0.0), at, items, lone))
    return sorted(out, key=lambda s: (s.nets, s.at)), left
