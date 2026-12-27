# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper of two nets that overlaps: tracks, arcs, vias, pads and drawn areas, without poured fills
(skewgate.board.foreign has these).

Everything is cut into short capsules (a line with a radius; a via is one without length), which are compared where they
share a cell of a grid. A rectangular pad counts there with the circle around it and is then taken with its corners.
A drawn shape is as good as its edges, and what lies inside it without meeting one is looked up (D-281).

Copper without a net takes part under a name of its own per item. The items that touch each other are one piece, and two
nets on one piece are joined (D-285)."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, replace
from itertools import combinations, pairwise

import numpy as np
from numpy.typing import NDArray

from skewgate.board.graph import XY, Floats, Item, inside, nearest_edge, net_items
from skewgate.board.model import Arc, Board, Pad, Segment, Via, Zone
from skewgate.board.samples import arc_points

CELL_MM = 1.0
ARC_MM = 0.02  # an arc is looked up as chords that leave it by no more, and measured as
FINE = 8  # times as many, which leave it by 1 / 64 of that
LOOSE = "\0"  # starts the names that copper without a net gets here
TOUCH_MM = 1e-4  # copper this near touches: files round by as much
SMALL_MM = 1.5  # a convex shape no farther from its middle is compared as a whole, others edge by edge
FAR_MM = 1e6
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
    through: str | None = None  # the copper without a net that joins them, e.g. "track"; None: they touch themselves
    jumper: str | None = None  # refdes of the part whose own drawing joins two of its pads


@dataclass(frozen=True)
class _Part:
    net: str
    what: str
    owner: int
    line: tuple[XY, XY]
    radius: float
    corners: Floats | None = None  # rectangular pads and small convex shapes: the corners' middles, with
    corner: float = 0.0  # this radius around them
    refdes: str = ""  # of a pad
    arc: tuple[Arc, int, int] | None = None  # the line is chord k of n of this arc
    area: Floats | None = None  # the line is part of an edge of this drawn shape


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


def _capsule(net: str, what: str, owner: int, ends: tuple[XY, XY], radius: float, refdes: str = "") -> _Part:
    return _Part(net, what, owner, ends, radius, refdes=refdes)


def _pad_part(pad: Pad, item: Item, owner: int) -> _Part | None:
    """The copper that `size` describes; of a custom pad its anchor."""
    (hx, hy), c, net = item.half, item.middle, pad.net or ""
    what = f"pad {pad.refdes}.{pad.pin}"
    anchor = pad.shape == "custom" and pad.corner_ratio is not None
    if (pad.shape not in KNOWN and not anchor) or min(hx, hy) <= 0:
        return None
    if (pad.shape in ("circle", "oval") and abs(hx - hy) < 1e-6) or (anchor and pad.corner_ratio == 0.5):
        return _capsule(net, what, owner, (c, c), hx, pad.refdes)
    if pad.angle is None or pad.shape == "circle":
        return None
    turn = math.radians(pad.angle)
    cos, sin = math.cos(turn), math.sin(turn)

    def at(x: float, y: float) -> XY:
        return (c[0] + x * cos + y * sin, c[1] - x * sin + y * cos)

    if pad.shape == "oval":
        x, y = max(hx - hy, 0.0), max(hy - hx, 0.0)
        return _capsule(net, what, owner, (at(-x, -y), at(x, y)), min(hx, hy), pad.refdes)
    if pad.chamfers:
        corners = np.asarray([at(*p) for p in _cut_corners(hx, hy, item.corner, pad.chamfers)], dtype=np.float64)
        return _Part(net, what, owner, (c, c), math.hypot(hx, hy), corners, 0.0, pad.refdes)
    x, y = hx - item.corner, hy - item.corner
    corners = np.asarray([at(-x, -y), at(x, -y), at(x, y), at(-x, y)], dtype=np.float64)
    return _Part(net, what, owner, (c, c), math.hypot(hx, hy), corners, item.corner, pad.refdes)


def _cut_corners(hx: float, hy: float, radius: float, cuts: tuple[float, float, float, float]) -> list[XY]:
    """A rectangle with some corners cut straight, the others round."""
    out: list[XY] = []
    for k, (sx, sy, cut) in enumerate(zip((-1, 1, 1, -1), (-1, -1, 1, 1), cuts, strict=True)):
        if cut > 0:
            ends = [(sx * hx, sy * (hy - cut)), (sx * (hx - cut), sy * hy)]
            out += ends if k % 2 == 0 else ends[::-1]
        else:
            turns = [math.pi * (1 + k / 2 + n / 16) for n in range(9 if radius > 0 else 1)]
            x, y = sx * (hx - radius), sy * (hy - radius)
            out += [(x + radius * math.cos(t), y + radius * math.sin(t)) for t in turns]
    return out


def _convex(ring: Floats) -> bool:
    d = np.roll(ring, -1, axis=0) - ring
    d = d[np.hypot(d[:, 0], d[:, 1]) > 1e-9]
    if len(d) < 3:
        return False
    after = np.roll(d, -1, axis=0)
    turn = np.arctan2(d[:, 0] * after[:, 1] - d[:, 1] * after[:, 0], (d * after).sum(axis=1))
    return bool((turn >= -1e-6).all() or (turn <= 1e-6).all()) and abs(abs(float(turn.sum())) - 2 * math.pi) < 1e-3


def _shape_parts(ring: Floats, net: str, what: str, owner: int, refdes: str) -> list[_Part]:
    """A drawn shape: by its corners when it is small and convex, else its edges, which `_inside` completes."""
    low, high = ring.min(axis=0), ring.max(axis=0)
    c = (float(low[0] + high[0]) / 2, float(low[1] + high[1]) / 2)
    radius = float(np.hypot(ring[:, 0] - c[0], ring[:, 1] - c[1]).max())
    if radius <= SMALL_MM and _convex(ring):
        return [_Part(net, what, owner, (c, c), radius, ring, 0.0, refdes)]
    edges = [e for a, b in _ring(ring) if a != b for e in _cut(a, b)]
    return [_Part(net, what, owner, e, 0.0, refdes=refdes, area=ring) for e in edges]


@dataclass(frozen=True)
class _Drawn:
    zone: Zone
    rings: list[tuple[str, Floats]]  # layer, corners


def _drawn(zone: Zone) -> _Drawn:
    if zone.fills is not None:
        found = [(f.layer, np.asarray(f.xy, dtype=np.float64).reshape(-1, 2)) for f in zone.fills]
    else:
        corners = np.asarray([(p.x, p.y) for p in zone.outline], dtype=np.float64).reshape(-1, 2)
        found = [(la, corners) for la in zone.layers]
    return _Drawn(zone, [(la, ring) for la, ring in found if len(ring) >= 3])


def _pad_shapes(board: Board) -> tuple[dict[int, list[_Drawn]], list[_Drawn]]:
    """Drawn shapes by the number of the pad they belong to (the nearest of that part and net), and the others."""
    pads: dict[tuple[str, str | None], list[int]] = defaultdict(list)
    for i, p in enumerate(board.pads):
        if p.shape not in KNOWN or any(s.shape not in KNOWN for _, s in p.stack):
            pads[(p.refdes, p.net)].append(i)
    of: dict[int, list[_Drawn]] = defaultdict(list)
    rest: list[_Drawn] = []
    for zone in board.zones:
        if not zone.drawn or not zone.net:
            continue
        shape = _drawn(zone)
        among = [i for i in pads.get((zone.part or "", zone.net), []) if set(zone.layers) & set(board.pads[i].layers)]
        if not among or not shape.rings:
            rest.append(shape)
        elif len(among) == 1:
            of[among[0]].append(shape)
        else:
            ring = shape.rings[0][1]
            at = np.asarray([board.pads[i].middle for i in among], dtype=np.float64)
            away = np.where(inside(at, ring), 0.0, nearest_edge(at, ring, FAR_MM))
            off = np.hypot(*(at - (ring.min(axis=0) + ring.max(axis=0)) / 2).T)
            # pads can lie in each other: then the one in the middle of the shape, or one that has none yet
            rank = [
                (round(float(away[k]), 4), round(float(off[k]), 4), len(of.get(i, ())), i) for k, i in enumerate(among)
            ]
            of[min(rank)[-1]].append(shape)
    return of, rest


def _parts(board: Board) -> tuple[dict[str, list[_Part]], int]:
    """Layer -> its parts, and the number of pads left out because their shape is not known."""
    out: dict[str, list[_Part]] = defaultdict(list)
    left = owner = 0
    shapes, rest = _pad_shapes(board)
    for net, items in sorted(net_items(board).items()):
        for item in items:
            owner += 1
            parts: list[_Part] = []
            c = item.center
            if item.kind == "track":
                if len(item.path) == 3:
                    arc = board.arcs[item.index - len(board.segments)]
                    n = _chords(arc)
                    chords = enumerate(pairwise(arc_points(arc, n)))
                    parts = [_Part(net, "track", owner, ab, item.width / 2, arc=(arc, k, n)) for k, ab in chords]
                else:
                    parts = [_Part(net, "track", owner, line, item.width / 2) for line in _cut(*item.path)]
            what, refdes = "via", ""
            if item.kind == "via" and c is not None:
                parts = [_capsule(net, what, owner, (c, c), item.width / 2)]
            elif item.kind == "pad":
                pad = board.pads[item.index]
                what, refdes = f"pad {pad.refdes}.{pad.pin}", pad.refdes
                part = _pad_part(pad, item, owner)
                parts = [part] if part else []
                left += part is None and item.index not in shapes
                for layer, there in item.stack:
                    part = _pad_part(pad.on(layer), there, owner)
                    out[layer] += [part] if part else []
            bare = {la: d / 2 for la, d in item.rings}  # layers with another radius around the hole
            for layer in (item.layers | item.cut) - {la for la, _ in item.stack}:
                if layer in bare and c is not None:
                    if parts or item.index in shapes:
                        out[layer].append(_capsule(net, what, owner, (c, c), bare[layer], refdes))
                else:
                    out[layer] += parts
            for shape in shapes.get(item.index, []) if item.kind == "pad" else ():
                for layer, ring in shape.rings:
                    if layer not in bare:
                        out[layer] += _shape_parts(ring, net, what, owner, refdes)
    for shape in rest:
        owner += 1
        what = "pad" if shape.zone.teardrop else "area"
        for layer, ring in shape.rings:
            out[layer] += _shape_parts(ring, shape.zone.net or "", what, owner, shape.zone.part or "")
    return {la: parts for la, parts in out.items() if parts}, left


def _loose_board(board: Board) -> tuple[Board, dict[str, str]]:
    """The copper without a net alone, each item with a name of its own, and name -> refdes of the part it is of."""
    part_of: dict[str, str] = {}

    def name(part: str = "") -> str:
        net = f"{LOOSE}{len(part_of)}"
        part_of[net] = part
        return net

    def named[T: (Segment, Arc, Via, Zone, Pad)](item: T, part: str = "") -> T:
        return item.model_copy(update={"net": name(part)})

    drawn = [(d.copper, d.part) for d in board.drawings]
    segments = [(s, "") for s in board.segments if not s.net] + [(c, p) for c, p in drawn if isinstance(c, Segment)]
    arcs = [(a, "") for a in board.arcs if not a.net] + [(c, p) for c, p in drawn if isinstance(c, Arc)]
    areas = [(z, "") for z in board.zones if not z.net and z.fills] + [(c, p) for c, p in drawn if isinstance(c, Zone)]
    parts = [
        f.model_copy(update={"pads": tuple(named(p, f.refdes) for p in f.pads if not p.net and _copper_of(p))})
        for f in board.footprints
    ]
    loose = board.model_copy(
        update={
            "segments": tuple(named(*s) for s in segments),
            "arcs": tuple(named(*a) for a in arcs),
            "vias": tuple(named(v) for v in board.vias if not v.net),
            "zones": tuple(named(*z).model_copy(update={"drawn": True}) for z in areas),
            "footprints": tuple(p for p in parts if p.pads),
        }
    )
    return loose, part_of


def _copper_of(pad: Pad) -> bool:
    """Whether a pad has copper: a hole without plating is written as a pad of the hole's size."""
    return pad.drill is None or pad.kind == "thru_hole" or min(pad.size) > pad.drill + TOUCH_MM


def _through(rows: list[_Overlap], board: Board, part_of: dict[str, str], pads: Counter[str]) -> list[Short]:
    """Pieces of copper without a net that touch two nets or more: the net with the most pads against each other one."""
    parent = {n: n for r in rows for n in (r.a.net, r.b.net) if n.startswith(LOOSE)}

    def find(n: str) -> str:
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    for r in rows:
        if r.b.net.startswith(LOOSE):  # sorted by net: then `a` is loose too, or b is not
            parent[find(r.a.net)] = find(r.b.net)
    touching: dict[str, dict[str, list[tuple[_Part, _Overlap]]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if not r.b.net.startswith(LOOSE):
            touching[find(r.a.net)][r.b.net].append((r.b, r))
    of_piece: dict[str, set[str]] = defaultdict(set)
    for n in parent:
        of_piece[find(n)].add(part_of[n])
    order = {la: i for i, la in enumerate(board.copper_layers)}

    def best(found: list[tuple[_Part, _Overlap]]) -> tuple[_Part, _Overlap]:
        return min(found, key=lambda f: (round(-f[1].depth, 6), order[f[1].layer], f[0].owner, f[1].a.owner))

    out: list[Short] = []
    for piece, nets in touching.items():
        if len(nets) < 2:
            continue
        main, *others = sorted(nets, key=lambda n: (-pads[n], n))
        drawn_by = next(iter(of_piece[piece])) if len(of_piece[piece]) == 1 else ""
        for pair in ((min(main, n), max(main, n)) for n in others):
            sides = [best(nets[n]) for n in pair]
            row = min(sides, key=lambda s: (round(s[1].depth, 6), s[0].owner))[1]
            # both nets by a pad of one part, and nothing else in the piece; some files do not say who draws it
            on = [{p.refdes for p, _ in nets[n] if p.refdes} for n in pair]
            of = of_piece[piece] - (set() if board.marks_net_ties else {""})
            jumper = min((p for p in on[0] & on[1] if of <= {p}), default=None)
            (x0, y0), (x1, y1) = min((row.a, row.b), key=lambda p: math.dist(*p.line) + p.radius).line
            lone = next((n for n in pair if pads[n] == 1 and len(nets) == 2), None)
            what = (sides[0][0].what, sides[1][0].what)
            at, count = ((x0 + x1) / 2, (y0 + y1) / 2), sum(len(nets[n]) for n in pair)
            through = row.a.what + (f" of {drawn_by}" if drawn_by and not row.a.refdes else "")
            out.append(Short(pair, row.layer, what, max(row.depth, 0.0), at, count, lone, through, jumper))
    return out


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
        p, q = (np.asarray([(*e[0], *e[1]) for e in _ring(x)], dtype=np.float64) for x in (a.corners, other))
        apart = float(_apart(np.repeat(p, len(q), axis=0), np.tile(q, (len(p), 1))).min())
    return radius - apart


class _Depths:
    """How far two parts overlap, worked out once per pair: a pad is the same part on all its layers, and two parts can
    share several cells of the grid (D-288)."""

    def __init__(self) -> None:
        self._arcs: dict[int, list[XY]] = {}
        self._known: dict[tuple[int, int], tuple[_Part, _Part, float]] = {}  # with the parts, so that ids stay theirs

    def of(self, a: _Part, b: _Part) -> float:
        key = (id(a), id(b))
        if key not in self._known:
            self._known[key] = (a, b, self._overlap(a, b))
        return self._known[key][2]

    def _chords(self, part: _Part) -> list[tuple[XY, XY]]:
        """The line of a part; that of an arc in shorter chords."""
        if part.arc is None:
            return [part.line]
        arc, k, n = part.arc
        if id(arc) not in self._arcs:  # the board holds its arcs
            self._arcs[id(arc)] = arc_points(arc, n * FINE)
        return list(pairwise(self._arcs[id(arc)][k * FINE : (k + 1) * FINE + 1]))

    def _fine(self, part: _Part) -> list[_Part]:
        return [part] if part.arc is None else [replace(part, line=ab, arc=None) for ab in self._chords(part)]

    def _overlap(self, a: _Part, b: _Part) -> float:
        if a.corners is None and b.corners is None:
            p, q = (np.asarray([(*c, *d) for c, d in self._chords(part)], dtype=np.float64) for part in (a, b))
            apart = _apart(np.repeat(p, len(q), axis=0), np.tile(q, (len(p), 1)))
            return a.radius + b.radius - float(apart.min())
        depth = _depth(a, b)
        if (a.arc is None and b.arc is None) or depth < -TOUCH_MM - ARC_MM:
            return depth
        return max(_depth(x, y) for x in self._fine(a) for y in self._fine(b))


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


def _boxes(parts: list[_Part], lines: Floats, reach: Floats) -> tuple[Floats, Floats]:
    """The corners of the box around each part, with the distance at which it still touches another."""
    low = np.minimum(lines[:, :2], lines[:, 2:]) - reach[:, None]
    high = np.maximum(lines[:, :2], lines[:, 2:]) + reach[:, None]
    for k, p in enumerate(parts):
        if p.corners is not None:
            low[k] = p.corners.min(axis=0) - p.corner - TOUCH_MM
            high[k] = p.corners.max(axis=0) + p.corner + TOUCH_MM
    return low, high


def _overlaps(parts: list[_Part], layer: str, tied: set[tuple[str, str]], depths: _Depths) -> Iterator[_Overlap]:
    lines = np.asarray([(*p.line[0], *p.line[1]) for p in parts], dtype=np.float64)
    radius = np.asarray([p.radius for p in parts], dtype=np.float64)
    number = {n: i for i, n in enumerate(sorted({p.net for p in parts}))}
    curved = np.asarray([p.arc is not None for p in parts], dtype=np.bool_)
    reach = radius + TOUCH_MM + np.where(curved, ARC_MM, 0.0)
    low, high = _boxes(parts, lines, reach)
    # of two loose lines only whether they touch counts, which the table below tells
    plain = [p.net.startswith(LOOSE) and p.corners is None and p.arc is None for p in parts]
    found: dict[tuple[int, int], _Overlap] = {}
    for i, j in _near(lines, reach, np.asarray([number[p.net] for p in parts], dtype=np.int64)):
        over = reach[i] + reach[j] - _apart(lines[i], lines[j])
        met = np.flatnonzero(over >= 0)
        p, q = i[met], j[met]
        # parts with corners came with the circle around them: whose boxes are apart do not overlap either
        met = met[((low[p] <= high[q]) & (low[q] <= high[p])).all(axis=1)]
        for k in met.tolist():
            a, b = sorted((parts[int(i[k])], parts[int(j[k])]), key=lambda p: p.net)
            if (a.net, b.net) in tied:
                continue
            depth = float(over[k]) - 2 * TOUCH_MM if plain[i[k]] and plain[j[k]] else depths.of(a, b)
            key = (a.owner, b.owner)
            if depth >= -TOUCH_MM and (key not in found or (-depth, a.line, b.line) < found[key].rank):
                found[key] = _Overlap(layer, a, b, depth)
    for a, b, depth in _inside(parts):
        a, b = sorted((a, b), key=lambda p: p.net)
        key = (a.owner, b.owner)
        if (a.net, b.net) not in tied and (key not in found or found[key].depth < depth):
            found[key] = _Overlap(layer, a, b, depth)
    yield from found.values()


def _width(part: _Part) -> float:
    """The smallest extent of a part."""
    if part.corners is None:
        return 2 * part.radius
    edges = np.roll(part.corners, -1, axis=0) - part.corners
    size = np.hypot(edges[:, 0], edges[:, 1])
    edges = edges[size > 1e-9] / size[size > 1e-9, None]
    if not len(edges):
        return 2 * part.corner
    return float(np.ptp(part.corners @ np.stack((edges[:, 1], -edges[:, 0])), axis=0).min()) + 2 * part.corner


def _inside(parts: list[_Part]) -> Iterator[tuple[_Part, _Part, float]]:
    """(part, edge of a drawn shape, depth) where the middle of a part lies in a shape of another net."""
    areas: dict[int, _Part] = {}
    for p in parts:
        if p.area is not None:
            areas.setdefault(id(p.area), p)
    if not areas:
        return
    middles = np.asarray([[(a + b) / 2 for a, b in zip(*p.line, strict=True)] for p in parts], dtype=np.float64)
    for edge in areas.values():
        ring = edge.area
        assert ring is not None
        near = np.flatnonzero(((middles >= ring.min(axis=0)) & (middles <= ring.max(axis=0))).all(axis=1))
        near = near[[parts[k].net != edge.net for k in near.tolist()]] if len(near) else near
        hit = near[inside(middles[near], ring)] if len(near) else near
        if not len(hit):
            continue
        away = nearest_edge(middles[hit], ring, FAR_MM)
        for k, far in zip(hit.tolist(), away.tolist(), strict=True):
            p = parts[k]
            wide = _width(p)
            yield p, edge, min(wide, wide / 2 + far) if wide else far


def drilled(board: Board) -> int:
    """How many through vias have a track of another net in their hole. No built board has one: the file has lost what
    kind of via it was (phase-72/03)."""
    first, last = board.copper_layers[0], board.copper_layers[-1]
    vias = [v for v in board.vias if v.net and v.drill and {first, last} <= set(v.layers)]
    if not vias:
        return 0
    vias.sort(key=lambda v: v.position.x)
    x = np.array([v.position.x for v in vias], dtype=float)
    y = np.array([v.position.y for v in vias], dtype=float)
    hole = np.array([(v.drill or 0.0) / 2 for v in vias], dtype=float)
    hit: set[int] = set()
    for s in board.segments:
        if not s.net:
            continue
        reach = s.width / 2 + float(hole.max())
        lo, hi = np.searchsorted(x, [min(s.start.x, s.end.x) - reach, max(s.start.x, s.end.x) + reach])
        dx, dy = s.end.x - s.start.x, s.end.y - s.start.y
        px, py = x[lo:hi] - s.start.x, y[lo:hi] - s.start.y
        along = np.clip((px * dx + py * dy) / (dx * dx + dy * dy or 1.0), 0.0, 1.0)
        near = np.hypot(px - along * dx, py - along * dy) < s.width / 2 + hole[lo:hi] - 0.001
        hit |= {k for k in range(int(lo), int(hi)) if near[k - int(lo)] and vias[k].net != s.net}
    return len(hit)


def shorts(board: Board) -> tuple[list[Short], int]:
    """The places where two nets overlap, and the number of pads whose shape is not known. Left out: nets that a net tie
    joins, and a pad of a pin that is free by the file, unless two other nets meet on it."""
    tied = _tied(board)
    by_layer, left = _parts(board)
    loose, part_of = _loose_board(board)
    base = 1 + max((p.owner for parts in by_layer.values() for p in parts), default=0)
    for layer, parts in _parts(loose)[0].items() if part_of else ():
        by_layer.setdefault(layer, []).extend(replace(p, owner=base + p.owner) for p in parts)
    touched: list[_Overlap] = []
    depths = _Depths()
    pairs: dict[tuple[str, str], list[_Overlap]] = defaultdict(list)
    on: dict[str, set[str]] = defaultdict(set)  # net -> nets that it overlaps
    for layer in (la for la in board.copper_layers if la in by_layer):
        for o in _overlaps(by_layer[layer], layer, tied, depths):
            if o.a.net.startswith(LOOSE):
                touched.append(o)
            elif not (o.a.refdes and o.a.what == o.b.what):  # pads of one pin, whatever their nets are called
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
    seen: set[tuple[str, tuple[str, str]]] = set()
    for s in sorted(_through(touched, board, part_of, pads), key=lambda s: (s.nets, -round(s.depth, 6), s.at)):
        if s.nets in pairs or s.nets in tied or (s.jumper and (s.jumper, s.nets) in seen):
            continue
        out.append(s)
        seen |= {(s.jumper, s.nets)} if s.jumper else set()  # a jumper with several bars is one
    return sorted(out, key=lambda s: (s.nets, s.at)), left
