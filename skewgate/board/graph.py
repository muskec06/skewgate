# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Per-net connectivity from pads, tracks, arcs, vias and zone outlines.

Rules (approximations, stated so reports can say what was assumed):
- A track connects to another item on a shared copper layer when one of its
  ends lies on the other item (inside a pad, a via ring or a track's width).
- A via spans every copper layer between its two layers. Where the file gives it no ring, or one of another size, that
  is what a track or fill on the layer has to reach (D-280); the same for the round copper of a pad.
- The copper of a pad may lie beside its hole: a track or via joins at either (D-280).
- A pad's copper shape is its size rectangle in either orientation; a through-hole pad joins all its layers.
- A via joins a pad when its centre is in the pad, or its ring reaches 0.01 mm into the pad's copper as it is turned on
  the board (D-241); for round pads, and where the angle is not known, the pad's inscribed circle (D-058).
- A zone is its filled areas as the board file holds them (D-203): each area joins the same-net pads, vias and tracks it
  touches on its layer, and two areas of one zone are apart. A file without fills: the outline taken as filled.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from functools import cached_property
from itertools import pairwise

import numpy as np
from numpy.typing import NDArray

from skewgate.board.model import Board, Pad, Point
from skewgate.board.once import once

EPS = 1e-4  # mm
MAX_TABLE = 2_000_000  # cells of one point-by-edge table
BANDED = 200_000  # from this many cells on `inside` sorts points into bands
BAND_POINTS = 64
BLOCK = 128  # edges of an outline that share a box
CORNER = {
    "rect": 0.0,
    "roundrect": 0.25,
    "oval": 0.5,
}  # corner radius over the smaller side; KiCad's default for roundrect
OVERLAP_MM = (
    0.01  # a via ring that reaches less than this into a pad beside it is no joint: fabrication moves holes more
)
ALONG_MM = 0.2  # between tested points of a track over a fill
type XY = tuple[float, float]
type Floats = NDArray[np.float64]
type Bools = NDArray[np.bool_]
type Rows = NDArray[np.intp]


@dataclass(frozen=True)
class Item:
    kind: str  # pad | track | via | zone
    index: int  # position in the board's list for that kind
    layers: frozenset[str]
    bbox: tuple[float, float, float, float]
    ends: tuple[XY, ...] = ()  # track ends
    path: tuple[XY, ...] = ()  # track centerline (arc: start, mid, end)
    width: float = 0.0  # track width or via diameter
    center: XY | None = None  # via, or pad at its hole
    shifted: XY | None = None  # middle of the pad's copper where that is not `center`
    hole: float = 0.0  # radius of the hole of a shifted pad
    rings: tuple[tuple[str, float], ...] = ()  # (layer, diameter) where a via or pad is round with another size
    stack: tuple[tuple[str, Item], ...] = ()  # layers where a pad has another shape
    cut: frozenset[str] = frozenset()  # layers, not in `layers`, where a back drill leaves copper without its barrel
    half: XY = (0.0, 0.0)  # pad half size
    angle: float | None = None  # pad angle, None for a round pad or when it is not known
    corner: float = 0.0  # radius of the pad's corners; half the diameter of a round one
    outline: tuple[XY, ...] = ()  # zone
    fill: bool = False  # the outline is one filled area of a zone, on one layer

    @cached_property
    def edges(self) -> Edges:
        """Of a zone's outline."""
        return Edges.of(np.asarray(self.outline, dtype=np.float64))

    @property
    def middle(self) -> XY:
        """Of a pad's copper."""
        at = self.shifted or self.center
        assert at is not None
        return at

    def on(self, layer: str) -> Item:
        """The item with the copper it has on `layer`."""
        d = dict(self.rings).get(layer) if self.rings else None
        if d is None:
            return next((item for la, item in self.stack if la == layer), self)
        if self.kind == "via":
            return replace(self, width=d, rings=())
        return replace(self, half=(d / 2, d / 2), angle=0.0, corner=d / 2, shifted=None, hole=0.0, rings=(), stack=())


@dataclass
class NetGraph:
    net: str
    items: list[Item]
    islands: list[list[int]] = field(default_factory=list[list[int]])  # item indices per island, pads first

    def pad_islands(self, board: Board) -> list[list[Pad]]:
        """Islands that hold at least one pad, as pad lists, largest first."""
        pads = board.pads
        out = [[pads[self.items[i].index] for i in isl if self.items[i].kind == "pad"] for isl in self.islands]
        out = [isl for isl in out if isl]
        return sorted(out, key=lambda isl: (-len(isl), isl[0].refdes, isl[0].pin))


def _seg_dist(p: XY, a: XY, b: XY) -> float:
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / length2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def path_dist(p: XY, path: tuple[XY, ...]) -> float:
    if len(path) == 2:  # nearly all tracks
        return _seg_dist(p, path[0], path[1])
    return min(_seg_dist(p, a, b) for a, b in pairwise(path))


def _hole_gap(p: XY, pad: Item) -> float:
    """Distance from a point to the hole of a shifted pad."""
    if pad.shifted is None or pad.center is None or not pad.hole:
        return math.inf
    return max(0.0, math.dist(p, pad.center) - pad.hole)


def in_pad(p: XY, pad: Item, grow: float = 0.0) -> bool:
    if pad.shifted is not None and _hole_gap(p, pad) <= grow + EPS:
        return True
    x, y = pad.middle
    dx, dy = abs(p[0] - x), abs(p[1] - y)
    hx, hy = pad.half[0] + grow + EPS, pad.half[1] + grow + EPS
    return (dx <= hx and dy <= hy) or (dx <= hy and dy <= hx)


def pad_gap(p: XY, pad: Item) -> float:
    """Distance from a point to the copper of a pad whose angle is known; 0 inside."""
    assert pad.angle is not None
    (x, y), hole = pad.middle, _hole_gap(p, pad)
    dx, dy = p[0] - x, p[1] - y
    cos, sin = math.cos(math.radians(pad.angle)), math.sin(math.radians(pad.angle))
    hx, hy = pad.half[0] - pad.corner, pad.half[1] - pad.corner
    gap = _rect_dist((dx * cos - dy * sin, dx * sin + dy * cos), 0.0, 0.0, hx, hy) - pad.corner
    return min(hole, max(0.0, gap))


def _cross(a: XY, b: XY, c: XY, d: XY) -> bool:
    """Proper intersection of segments ab and cd."""

    def orient(p: XY, q: XY, r: XY) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    d1, d2 = orient(c, d, a), orient(c, d, b)
    d3, d4 = orient(a, b, c), orient(a, b, d)
    return d1 * d2 < 0 and d3 * d4 < 0


def path_gap(a: tuple[XY, ...], b: tuple[XY, ...]) -> float:
    """Smallest distance between two centerlines (straight parts of each path)."""
    if len(a) == 2 and len(b) == 2:
        (a1, a2), (b1, b2) = a, b
        if _cross(a1, a2, b1, b2):
            return 0.0
        return min(_seg_dist(a1, b1, b2), _seg_dist(a2, b1, b2), _seg_dist(b1, a1, a2), _seg_dist(b2, a1, a2))
    return min(min(path_dist(p, b) for p in a), min(path_dist(p, a) for p in b))


def track_in_pad(path: tuple[XY, ...], width: float, pad: Item) -> bool:
    """Track copper overlaps the pad rectangle (either orientation, as `in_pad`), or a point of it the pad as turned."""
    if pad.shifted is not None and pad.center is not None and path_dist(pad.center, path) <= pad.hole + width / 2 + EPS:
        return True
    cx, cy = pad.middle
    for hx, hy in {pad.half, (pad.half[1], pad.half[0])}:
        if any(_rect_dist(p, cx, cy, hx, hy) <= width / 2 + EPS for p in path):
            return True
        corners = ((cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy))
        if any(path_dist(c, path) <= width / 2 + EPS for c in corners):
            return True
        edges = list(pairwise((*corners, corners[0])))
        if any(_cross(a, b, c, d) for a, b in pairwise(path) for c, d in edges):
            return True
    # a pad turned by another angle reaches beyond both boxes at its ends (63/02)
    return pad.angle is not None and any(pad_gap(p, pad) <= width / 2 for p in path)


def _rect_dist(p: XY, cx: float, cy: float, hx: float, hy: float) -> float:
    dx = max(abs(p[0] - cx) - hx, 0.0)
    dy = max(abs(p[1] - cy) - hy, 0.0)
    return math.hypot(dx, dy)


def in_polygon(p: XY, poly: tuple[XY, ...]) -> bool:
    x, y = p
    inside = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


class Edges:
    """The edges of a closed outline with their boxes, for many questions about the same outline (D-287). Edges that
    follow each other lie together, so a question first leaves out whole blocks of them: a plane has up to 300,000."""

    __slots__ = ("a", "b", "blocks", "high", "low")

    def __init__(self, a: Floats, b: Floats, low: Floats, high: Floats) -> None:
        self.a, self.b, self.low, self.high = a, b, low, high
        self.blocks: tuple[Floats, Floats] | None = None  # boxes of BLOCK edges each

    @classmethod
    def of(cls, poly: Floats) -> Edges:
        nxt = np.concatenate((poly[1:], poly[:1]))
        return cls(poly, nxt, np.minimum(poly, nxt), np.maximum(poly, nxt))

    def _in_blocks(self) -> tuple[Floats, Floats]:
        if self.blocks is None:
            starts = np.arange(0, len(self.a), BLOCK)
            self.blocks = np.minimum.reduceat(self.low, starts), np.maximum.reduceat(self.high, starts)
        return self.blocks

    def meeting(self, x0: float, y0: float, x1: float, y1: float) -> Edges:
        """Those whose box meets the box, in their order."""

        def meet(low: Floats, high: Floats) -> Bools:
            return (low[:, 0] <= x1) & (high[:, 0] >= x0) & (low[:, 1] <= y1) & (high[:, 1] >= y0)

        rows = None
        low, high = self.low, self.high
        if len(self.a) > 4 * BLOCK:
            blocks = np.flatnonzero(meet(*self._in_blocks()))
            rows = (blocks[:, None] * BLOCK + np.arange(BLOCK)).ravel()
            rows = rows[rows < len(self.a)]
            low, high = low[rows], high[rows]
        near = np.flatnonzero(meet(low, high))
        if len(near) == len(self.a):
            return self
        at = near if rows is None else rows[near]
        return Edges(self.a[at], self.b[at], low[near], high[near])

    def near(self, lo: Floats, hi: Floats) -> Edges:
        return self.meeting(lo[0], lo[1], hi[0], hi[1])

    def beside(self, lo: Floats, hi: Floats) -> Edges:
        """Those that decide whether a point of the box lo..hi is inside: in its rows, and not left of it."""
        return self.meeting(lo[0] - EPS, lo[1], math.inf, hi[1])

    def box(self) -> tuple[Floats, Floats]:
        low, high = self._in_blocks()
        return low.min(axis=0), high.max(axis=0)


def inside(points: Floats, poly: Floats | Edges) -> Bools:
    """`in_polygon` for many points (IPC-2581 fills have thousands of vertices, D-175)."""
    return _inside(points, poly if isinstance(poly, Edges) else Edges.of(poly))


def _inside(points: Floats, edges: Edges) -> Bools:
    if not len(points):
        return np.zeros(0, dtype=np.bool_)
    if len(edges.a) > BLOCK:  # for a small fill the whole table is as quick as the choice
        edges = edges.beside(points.min(axis=0), points.max(axis=0))
    if len(points) * len(edges.a) > BANDED:
        return _inside_banded(points, edges)
    a, b = edges.a, edges.b
    out = [np.zeros(0, dtype=np.bool_)]
    for part in _chunks(points, len(a)):
        x, y = part[:, 0:1], part[:, 1:2]
        crossed = (a[:, 1] > y) != (b[:, 1] > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            at = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
        out.append((crossed & (x < at)).sum(axis=1) % 2 == 1)
    return np.concatenate(out)


def _inside_banded(points: Floats, edges: Edges) -> Bools:
    """`inside` for large tables: points in bands of y, each tested against the edges that reach into its band."""
    out = np.zeros(len(points), dtype=np.bool_)
    rows: Rows = np.argsort(points[:, 1], kind="stable")
    for k in range(0, len(rows), BAND_POINTS):
        part = rows[k : k + BAND_POINTS]
        ys = points[part, 1]
        near = edges.meeting(points[part, 0].min() - EPS, ys[0], math.inf, ys[-1])
        a, b = near.a, near.b
        x, y = points[part, 0:1], points[part, 1:2]
        crossed = (a[:, 1] > y) != (b[:, 1] > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            at = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
        out[part] = (crossed & (x < at)).sum(axis=1) % 2 == 1
    return out


def nearest_edge(points: Floats, poly: Floats | Edges, reach: float) -> Floats:
    """Distance of each point to the closed outline, infinite where it is more than `reach` away."""
    return _nearest(points, poly if isinstance(poly, Edges) else Edges.of(poly), reach)


def _nearest(points: Floats, edges: Edges, reach: float) -> Floats:
    if not len(points):
        return np.zeros(0)
    if len(points) > BAND_POINTS:
        edges = edges.near(points.min(axis=0) - reach - EPS, points.max(axis=0) + reach + EPS)
    out = np.full(len(points), np.inf)
    rows: Rows = np.argsort(points[:, 1], kind="stable")
    for k in range(0, len(rows), BAND_POINTS):
        part = rows[k : k + BAND_POINTS]
        p = points[part]
        near = edges
        if len(edges.a) > BLOCK:
            near = edges.near(p.min(axis=0) - reach - EPS, p.max(axis=0) + reach + EPS)
        a = near.a
        if not len(a):
            continue
        ax, ay = a[:, 0], a[:, 1]
        dx, dy = near.b[:, 0] - ax, near.b[:, 1] - ay
        length2 = dx * dx + dy * dy
        x, y = p[:, 0:1] - ax, p[:, 1:2] - ay
        t = (x * dx + y * dy) / np.where(length2 == 0, 1.0, length2)
        np.minimum(np.maximum(t, 0.0, out=t), 1.0, out=t)
        x -= t * dx
        y -= t * dy
        out[part] = np.sqrt((x * x + y * y).min(axis=1))
    out[out > reach] = np.inf
    return out


def _chunks(rows: Floats, width: int) -> Iterator[Floats]:
    """`rows` in parts that keep a rows x width table under MAX_TABLE cells."""
    step = max(1, MAX_TABLE // max(width, 1))
    for k in range(0, len(rows), step):
        yield rows[k : k + step]


def _within(points: Floats, lo: Floats, hi: Floats) -> Floats:
    return points[np.all((points >= lo) & (points <= hi), axis=1)]


def zones_overlap(pa: Floats, pb: Floats) -> bool:
    """Outlines share area or a piece of edge: a vertex inside the other, crossing edges, or a common stretch."""
    return _overlap(Edges.of(pa), Edges.of(pb))


def _overlap(a: Edges, b: Edges) -> bool:
    (low_a, high_a), (low_b, high_b) = a.box(), b.box()
    lo, hi = np.maximum(low_a, low_b), np.minimum(high_a, high_b)
    if bool((lo > hi + EPS).any()):
        return False
    whole_a, whole_b = a, b
    a, b = (e.near(lo - EPS, hi + EPS) for e in (a, b))  # what is left of a and b
    for one, other in ((a, whole_b), (b, whole_a)):
        if bool(_inside(_within(one.a, lo, hi), other).any()):
            return True
    met: list[Floats] = []  # corners of one on the edge of the other
    for one, other in ((a, whole_b), (b, whole_a)):
        near = _within(one.a, lo - EPS, hi + EPS)
        if len(near):
            met.append(near[_nearest(near, other, EPS) <= EPS])
    if met and len(on := np.concatenate(met)) > 1 and float(np.ptp(on, axis=0).max()) >= OVERLAP_MM:
        return True  # edge on edge, without a corner inside or a proper crossing (58/02); one point is no joint
    return _any_cross(a.near(lo, hi), b.near(lo, hi))


def _any_cross(a: Edges, b: Edges) -> bool:
    """`_cross` for any edge of `a` with any of `b`."""
    for k in range(0, len(a.a), BLOCK):
        part = slice(k, k + BLOCK)
        near = b.near(a.low[part].min(axis=0), a.high[part].max(axis=0))
        if len(near.a) and _table_cross(a.a[part], a.b[part], near.a, near.b):
            return True
    return False


def _table_cross(a: Floats, b: Floats, c: Floats, d: Floats) -> bool:
    ax, ay, bx, by = a[:, 0:1], a[:, 1:2], b[:, 0:1], b[:, 1:2]
    cx, cy, dx, dy = c[:, 0], c[:, 1], d[:, 0], d[:, 1]
    d1 = (dx - cx) * (ay - cy) - (dy - cy) * (ax - cx)
    d2 = (dx - cx) * (by - cy) - (dy - cy) * (bx - cx)
    d3 = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    d4 = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
    return bool(((d1 * d2 < 0) & (d3 * d4 < 0)).any())


def _points(item: Item) -> tuple[XY, ...]:
    """Points that must lie in a zone or pad for this item to join it."""
    if item.kind == "track":
        return item.ends
    return () if item.center is None else (item.center,) if item.shifted is None else (item.center, item.shifted)


def _reach(item: Item) -> float:
    """Copper radius around the item's points: half the track width or via diameter, the
    smaller half side of a pad."""
    if item.kind == "pad":
        return min(item.half)
    return item.width / 2


def pad_corners(pad: Item) -> Floats | None:
    """The copper of a pad whose angle is known as a polygon, rounded corners cut straight; None for other pads."""
    if pad.angle is None or pad.center is None or min(pad.half) <= 0:
        return None
    (hx, hy), cut = pad.half, pad.corner * (1 - math.sqrt(0.5))  # the cut goes through the arcs' middle
    rim = 2 * cut
    x = np.asarray([hx - rim, hx, hx, hx - rim, rim - hx, -hx, -hx, rim - hx], dtype=np.float64)
    y = np.asarray([-hy, rim - hy, hy - rim, hy, hy, hy - rim, rim - hy, -hy], dtype=np.float64)
    cos, sin = math.cos(math.radians(pad.angle)), math.sin(math.radians(pad.angle))
    cx, cy = pad.middle
    return np.stack((cx + x * cos + y * sin, cy - x * sin + y * cos), axis=1)


def on_area(zone: Item, points: Floats, reach: float) -> Bools:
    """Points inside the outline of a zone, or copper within `reach` of its edge (a via centred on the boundary overlaps
    the fill)."""
    out = _inside(points, zone.edges)
    if reach > 0 and not out.all():
        out[~out] = _nearest(points[~out], zone.edges, reach + EPS) <= reach + EPS
    return out


def touches(a: Item, b: Item) -> bool:
    shared = a.layers & b.layers
    if not shared:
        return False
    if not (a.rings or b.rings or a.stack or b.stack):
        return _touch(a, b)
    ra, rb = (dict(i.rings) | {la: -k for k, (la, _) in enumerate(i.stack, 1)} for i in (a, b))
    kinds = {(ra.get(la), rb.get(la)): la for la in sorted(shared)}  # one layer of each combination
    return any(_touch(a.on(la), b.on(la)) for la in kinds.values())


def _touch(a: Item, b: Item) -> bool:
    """`touches` for two items on a common layer, as they are there."""
    if a.kind == "zone" or b.kind == "zone":
        zone, other = (a, b) if a.kind == "zone" else (b, a)
        if other.kind == "zone":  # same-net zones that overlap fill as one area
            return _overlap(zone.edges, other.edges)
        if (at := _points(other)) and bool(on_area(zone, np.asarray(at, dtype=np.float64), _reach(other)).any()):
            return True
        shape = pad_corners(other) if other.kind == "pad" and zone.fill else None
        return shape is not None and _overlap(Edges.of(shape), zone.edges)
    if b.kind == "track" and a.kind != "track":
        a, b = b, a
    if a.kind == "track":
        if b.kind == "track":
            return path_gap(a.path, b.path) <= (a.width + b.width) / 2 + EPS
        if b.kind == "via":
            assert b.center is not None
            return path_dist(b.center, a.path) <= a.width / 2 + b.width / 2 + EPS
        return track_in_pad(a.path, a.width, b)  # pad
    if a.kind == "via" and b.kind == "via":
        assert a.center is not None and b.center is not None
        return math.dist(a.center, b.center) <= (a.width + b.width) / 2 + EPS
    if a.kind == "pad" and b.kind == "pad":
        return pads_meet(a, b)
    via, pad = (a, b) if a.kind == "via" else (b, a)
    assert via.center is not None
    if in_pad(via.center, pad) or (pad.angle is not None and pad_gap(via.center, pad) <= via.width / 2 - OVERLAP_MM):
        return True
    # via ring overlapping the pad: tested against the pad's inscribed circle so that a
    # dog-bone via next to a BGA ball does not short-cut its neck (D-058)
    return math.dist(via.center, pad.middle) <= min(pad.half) + via.width / 2 + EPS


def _cores(pad: Item) -> list[tuple[tuple[XY, ...], float]]:
    """A pad as closed outlines, each with the radius of copper around it: a rectangle without its
    round corners, and the hole of a shifted pad. Where the angle is not known the pad lies either way along the board,
    as in `in_pad`."""
    x, y = pad.middle
    hx, hy = (max(0.0, h - pad.corner) for h in pad.half)
    ways = [(hx, hy, pad.angle)] if pad.angle is not None else [(u, v, 0.0) for u, v in sorted({(hx, hy), (hy, hx)})]
    out: list[tuple[tuple[XY, ...], float]] = []
    for u, v, angle in ways:
        cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        rim = [(-u, -v), (u, -v), (u, v), (-u, v), (-u, -v)] if u or v else [(0.0, 0.0), (0.0, 0.0)]
        out.append((tuple((x + p * cos + q * sin, y - p * sin + q * cos) for p, q in rim), pad.corner))
    if pad.shifted is not None and pad.center is not None and pad.hole:
        out.append(((pad.center, pad.center), pad.hole))
    return out


def _core_gap(a: tuple[XY, ...], b: tuple[XY, ...]) -> float:
    """Smallest distance between two closed convex outlines; 0 where they overlap."""
    if any(len(q) > 2 and in_polygon(p[0], q) for p, q in ((a, b), (b, a))):
        return 0.0
    if any(_cross(p, q, r, s) for p, q in pairwise(a) for r, s in pairwise(b)):
        return 0.0
    return min(min(path_dist(p, b) for p in a), min(path_dist(p, a) for p in b))


def pads_meet(a: Item, b: Item) -> bool:
    """The copper of two pads meets, by their shapes, an edge on an edge included; the same answer in both orders
    (D-291)."""
    ra, rb = (max(math.hypot(*i.half), i.hole and i.hole + math.dist(i.middle, i.center or i.middle)) for i in (a, b))
    if math.dist(a.middle, b.middle) > ra + rb + EPS:
        return False
    return any(_core_gap(p, q) <= rp + rq + EPS for p, rp in _cores(a) for q, rq in _cores(b))


def _bbox(points: list[XY], grow: float) -> tuple[float, float, float, float]:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (min(xs) - grow, min(ys) - grow, max(xs) + grow, max(ys) + grow)


def _xy(p: Point) -> XY:
    return (p.x, p.y)


def net_items(board: Board) -> dict[str, list[Item]]:
    """All connectable items grouped by net name (items without a net are dropped); worked out once per board."""
    return once(board, "net_items", lambda: _net_items(board))


def _pad_item(i: int, pad: Pad, copper: frozenset[str]) -> Item:
    cut = copper & frozenset(pad.cut)
    layers = copper - cut
    c = _xy(pad.position)
    half = (pad.size[0] / 2, pad.size[1] / 2)
    corner = CORNER.get(pad.shape)
    angle = None if corner is None else pad.angle
    if pad.shape == "circle":
        corner = 0.5
    if pad.shape == "roundrect" and pad.corner_ratio is not None:
        corner = pad.corner_ratio
    shifted = pad.middle if any(pad.offset) else None
    hole = (pad.drill or 0.0) / 2 if shifted else 0.0
    wide = max(half)
    if angle is not None:  # a turned pad reaches beyond its half sides
        cos, sin = abs(math.cos(math.radians(angle))), abs(math.sin(math.radians(angle)))
        wide = max(wide, half[0] * cos + half[1] * sin, half[0] * sin + half[1] * cos)
    box = _bbox([c, shifted or c], max(wide, hole, *(d / 2 for _, d in pad.rings)) + EPS)
    stack = tuple((la, _pad_item(i, pad.on(la), frozenset({la}))) for la, _ in pad.stack if la in copper)
    if stack:
        low, high = (np.asarray([box, *(s.bbox for _, s in stack)])[:, k : k + 2] for k in (0, 2))
        (x0, y0), (x1, y1) = low.min(axis=0).tolist(), high.max(axis=0).tolist()
        box = (x0, y0, x1, y1)
    return Item(
        kind="pad",
        index=i,
        layers=layers,
        bbox=box,
        center=c,
        shifted=shifted,
        hole=hole,
        half=half,
        angle=angle,
        corner=(corner or 0.0) * min(pad.size),
        rings=pad.rings,
        stack=stack,
        cut=cut,
    )


def _net_items(board: Board) -> dict[str, list[Item]]:
    copper = board.copper_layers
    order = {name: i for i, name in enumerate(copper)}
    out: dict[str, list[Item]] = defaultdict(list)
    for i, pad in enumerate(board.pads):
        if pad.net:
            item = _pad_item(i, pad, frozenset(la for la in pad.layers if la in order))
            out[pad.net].append(item)
    for i, seg in enumerate(board.segments):
        if seg.net:
            ends = (_xy(seg.start), _xy(seg.end))
            out[seg.net].append(
                Item("track", i, frozenset({seg.layer}), _bbox(list(ends), seg.width), ends, ends, seg.width)
            )
    for i, arc in enumerate(board.arcs):
        if arc.net:
            path = (_xy(arc.start), _xy(arc.mid), _xy(arc.end))
            ends = (path[0], path[2])
            index = len(board.segments) + i  # arcs are numbered after the segments
            bbox = _bbox(list(path), arc.width)
            out[arc.net].append(Item("track", index, frozenset({arc.layer}), bbox, ends, path, arc.width))
    for i, via in enumerate(board.vias):
        if via.net:
            lo, hi = sorted(order.get(name, 0) for name in via.layers)
            c = _xy(via.position)
            cut = frozenset(via.cut)
            layers = frozenset(copper[lo : hi + 1]) - cut
            rings = tuple((la, via.diameter(la)) for la in copper[lo : hi + 1]) if via.rings else ()
            box = _bbox([c], max(via.size, *(d for _, d in rings)) if rings else via.size)
            out[via.net].append(Item("via", i, layers, box, center=c, width=via.size, rings=rings, cut=cut))
    for i, zone in enumerate(board.zones):
        if zone.net and zone.fills is not None:
            for f in zone.fills:
                corners = tuple(zip(f.xy[::2], f.xy[1::2], strict=True))
                if len(corners) >= 3:
                    box = _bbox(list(corners), EPS)
                    out[zone.net].append(Item("zone", i, frozenset({f.layer}), box, outline=corners, fill=True))
        elif zone.net and len(zone.outline) >= 3:
            outline = tuple(_xy(p) for p in zone.outline)
            out[zone.net].append(Item("zone", i, frozenset(zone.layers), _bbox(list(outline), EPS), outline=outline))
    return dict(out)


def _on_zone(items: list[Item], zone: int, others: list[int], along: bool) -> list[int]:
    """Those of `others`, whose boxes meet the zone's, that join it (`touches`), in one table: a plane can have 50,000
    corners and 2,000 vias. `along`: a track joins a fill anywhere on its way, else at its ends alone."""
    z = items[zone]
    owner: list[int] = []
    points: list[XY] = []
    reach: list[float] = []
    for i in others:
        item = items[i]
        if not (item.layers & z.layers):
            continue
        own = [item.on(la) for la in sorted(item.layers & z.layers)] if item.rings or item.stack else [item]
        for there in own:
            pts = _along(there.path) if along and z.fill and there.kind == "track" else _points(there)
            owner += [i] * len(pts)
            points += pts
            reach += [_reach(there)] * len(pts)
    if not points:
        return []
    at, near = np.asarray(points, dtype=np.float64), np.asarray(reach, dtype=np.float64)
    joined = _inside(at, z.edges)
    rest = np.flatnonzero(~joined if along else ~joined & (near > 0))
    if len(rest):
        joined[rest] = _nearest(at[rest], z.edges, float(near.max()) + EPS) <= near[rest] + EPS
    out = {owner[k] for k in np.flatnonzero(joined).tolist()}
    if z.fill:  # a long pad can reach the fill with its end alone (58/02)
        (layer,) = z.layers
        left = [(i, items[i].on(layer)) for i in sorted(set(owner) - out) if items[i].kind == "pad"]
        shapes = [(i, pad.middle, shape) for i, pad in left if (shape := pad_corners(pad)) is not None]
        if shapes:
            # no edge of the fill in the circle around a pad whose middle is outside: they are apart
            middles = np.asarray([middle for _, middle, _ in shapes], dtype=np.float64)
            far = [float(np.hypot(*(shape - middle).T).max()) + 2 * EPS for _, middle, shape in shapes]
            gaps = _nearest(middles, z.edges, max(far)).tolist()
            out |= {
                i
                for (i, _, shape), gap, d in zip(shapes, gaps, far, strict=True)
                if gap <= d and _overlap(Edges.of(shape), z.edges)
            }
    return sorted(out)


def _along(path: tuple[XY, ...]) -> tuple[XY, ...]:
    """Points of a track at most ALONG_MM apart: a fill can join it anywhere on its way."""
    out = [path[0]]
    for a, b in pairwise(path):
        n = max(1, math.ceil(math.dist(a, b) / ALONG_MM))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return tuple(out)


def _near_pairs(items: list[Item], among: list[int] | None = None) -> Iterator[tuple[int, int]]:
    """Index pairs whose boxes meet, from a sweep on bbox x."""
    order = sorted(range(len(items)) if among is None else among, key=lambda i: items[i].bbox[0])
    for pos, i in enumerate(order):
        a = items[i]
        for j in order[pos + 1 :]:
            b = items[j]
            if b.bbox[0] > a.bbox[2]:
                break
            if b.bbox[1] > a.bbox[3] or b.bbox[3] < a.bbox[1]:
                continue
            yield i, j


def _zone_joints(items: list[Item], solid: list[int], zones: list[int], along: bool) -> Iterator[tuple[int, int]]:
    """(zone, other item that is no zone) of each joint."""
    boxes = np.array([items[i].bbox for i in solid] if zones else [], dtype=np.float64).reshape(-1, 4)
    for i in zones:
        x0, y0, x1, y1 = items[i].bbox
        meet = (boxes[:, 0] <= x1) & (boxes[:, 2] >= x0) & (boxes[:, 1] <= y1) & (boxes[:, 3] >= y0)
        for j in _on_zone(items, i, [solid[k] for k in np.flatnonzero(meet).tolist()], along):
            yield i, j


def _apart(items: list[Item]) -> tuple[list[int], list[int]]:
    """Positions of the items that are no zones, and of the zones."""
    solid = [i for i, item in enumerate(items) if item.kind != "zone"]
    return solid, [i for i, item in enumerate(items) if item.kind == "zone"]


def touching_pairs(items: list[Item], zones: bool = True) -> Iterator[tuple[int, int]]:
    """Index pairs of touching items, in the order of _near_pairs; without `zones` those of the other items alone."""
    solid, areas = _apart(items)
    if not zones or not areas:
        yield from ((i, j) for i, j in _near_pairs(items, solid) if touches(items[i], items[j]))
        return
    joints = set(_zone_joints(items, solid, areas, along=False))
    for i, j in _near_pairs(items):
        one, other = items[i].kind == "zone", items[j].kind == "zone"
        if ((i, j) in joints or (j, i) in joints) if one != other else touches(items[i], items[j]):
            yield i, j


def build_graph(net: str, items: list[Item]) -> NetGraph:
    """Union-find over touching items."""
    parent = list(range(len(items)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    solid, zones = _apart(items)
    for i, j in _zone_joints(items, solid, zones, along=True):
        parent[find(i)] = find(j)
    for i, j in _near_pairs(items, solid):
        ri, rj = find(i), find(j)
        if ri != rj and touches(items[i], items[j]):  # joined already: the answer changes nothing
            parent[ri] = rj
    for i, j in _near_pairs(items, zones):
        a, b = items[i], items[j]
        ri, rj = find(i), find(j)
        if ri != rj and not (a.fill and a.index == b.index) and touches(a, b):  # the fills of one zone are apart
            parent[ri] = rj
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(items)):
        groups[find(i)].append(i)
    return NetGraph(net=net, items=items, islands=list(groups.values()))


def connectivity(board: Board) -> list[NetGraph]:
    """One graph per net that has items, in net-name order."""
    return [build_graph(net, items) for net, items in sorted(net_items(board).items())]
