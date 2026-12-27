# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Routed length and delay per net and per pad-to-pad path.

Conventions:
- Track length is centerline length; arcs use their true arc length.
- Of the track ends inside a pad, the one nearest to its center joins the pad at 0 mm and any other
  (a vertex of the route inside the pad) at its distance from that one, so a vertex does not cut off
  the piece behind it (D-167). A track that stops short of the center is not extended.
- Where items meet off-center (track end on another track or via), the offset
  counts as track length (small by construction). Such a join is made only
  between items no centerline contact connects: copper that merely overlaps
  (tight tuning arcs) is no shortcut (D-147).
- A via adds the vertical distance between the layers the path enters and
  leaves (skewgate.board.delay); via stubs are not counted here.
- Pad-to-die length is added to the path length. Its delay is not known from
  the board (package flight time) and is left out of delay_ps; die_mm says
  how much length that is.
"""

from __future__ import annotations

import fnmatch
import heapq
import math
from collections import defaultdict
from dataclasses import dataclass, field, replace
from itertools import pairwise

from skewgate.board.delay import StackupDelays
from skewgate.board.graph import EPS, Item, in_pad, net_items, path_dist, touching_pairs
from skewgate.board.model import Board, Pad
from skewgate.board.once import once

type XY = tuple[float, float]
type Key = tuple[str, int, str]  # (kind, id, layer)
MAX_ROUTE_PADS = 8  # route_times: the pad-to-pad routes of a net grow with the square of its pads
type Run = tuple[str, Item, float]  # (net, track, mm of its copper on the measured path)


def arc_length(start: XY, mid: XY, end: XY) -> float:
    """Length of the circular arc through three points (chord if collinear)."""
    (x1, y1), (x2, y2), (x3, y3) = start, mid, end
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return math.dist(start, end)
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    r = math.dist((ux, uy), start)
    a1 = math.atan2(y1 - uy, x1 - ux)
    a2 = math.atan2(y2 - uy, x2 - ux)
    a3 = math.atan2(y3 - uy, x3 - ux)
    sweep = (a3 - a1) % (2 * math.pi)
    if (a2 - a1) % (2 * math.pi) > sweep:  # mid not on the ccw sweep: go the other way
        sweep = 2 * math.pi - sweep
    return r * sweep


@dataclass(frozen=True)
class Edge:
    to: Key
    length: float
    delay: float | None
    kind: str  # track | via | join
    on: Item | None = None  # the track whose copper (and speed) it is


@dataclass(frozen=True)
class PathResult:
    net: str
    start: str  # "U1.A1"
    end: str
    length_mm: float  # track + via + die
    delay_ps: float | None  # tracks + vias; None if the stackup lacks data
    track_mm: float
    via_mm: float
    die_mm: float
    vias: int
    layers: tuple[str, ...]
    runs: tuple[Run, ...] = field(default=(), compare=False, repr=False)


@dataclass
class NetLengthGraph:
    """Weighted graph of one net: nodes are (kind, id, layer)."""

    net: str
    board: Board
    items: list[Item]
    edges: dict[Key, list[Edge]] = field(default_factory=lambda: defaultdict(list))
    pads: dict[int, Pad] = field(default_factory=dict[int, Pad])

    def link(self, a: Key, b: Key, length: float, delay: float | None, kind: str, on: Item | None = None) -> None:
        self.edges[a].append(Edge(b, length, delay, kind, on))
        self.edges[b].append(Edge(a, length, delay, kind, on))

    def shortest(self, a: Key, b: Key) -> list[tuple[Key, Edge]] | None:
        """Dijkstra on length; returns the edges along the path."""
        best: dict[Key, float] = {a: 0.0}
        prev: dict[Key, tuple[Key, Edge]] = {}
        heap: list[tuple[float, Key]] = [(0.0, a)]
        while heap:
            dist, node = heapq.heappop(heap)
            if node == b:
                break
            if dist > best.get(node, math.inf):
                continue
            for e in self.edges.get(node, []):
                nd = dist + e.length
                if nd < best.get(e.to, math.inf) - 1e-12:
                    best[e.to] = nd
                    prev[e.to] = (node, e)
                    heapq.heappush(heap, (nd, e.to))
        if b not in best:
            return None
        path: list[tuple[Key, Edge]] = []
        node = b
        while node != a:
            p, e = prev[node]
            path.append((p, e))
            node = p
        path.reverse()
        return path


def _project(p: XY, a: XY, b: XY) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    return 0.0 if n == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n))


def build_length_graph(
    board: Board, net: str, delays: StackupDelays | None = None, items: list[Item] | None = None
) -> NetLengthGraph:
    """Graph of one net; `items` other than those of the board (net_items) can be given."""
    delays = delays or StackupDelays(board)
    own = net_items(board).get(net, [])
    if (items is None or items is own) and delays.board is board:  # one graph per net and set of speeds
        return once(delays, ("graph", net), lambda: _length_graph(board, net, delays, own))
    return _length_graph(board, net, delays, own if items is None else items)


def _length_graph(board: Board, net: str, delays: StackupDelays, items: list[Item]) -> NetLengthGraph:
    g = NetLengthGraph(net=net, board=board, items=items)
    copper = board.copper_layers
    pads = board.pads
    splits: dict[int, list[tuple[float, Key]]] = defaultdict(list)  # track item -> (t, split node)
    split_nodes: list[tuple[Key, float, float | None]] = []  # split id -> (joined node, length, delay)

    def end_key(i: int, end: int) -> Key:
        return ("end", i * 2 + end, next(iter(items[i].layers)))

    def via_key(i: int, layer: str) -> Key:
        return ("via", i, layer)

    def track_end_join(i: int, p: XY, node: Key) -> None:
        """Join point p (an end of another item lying on track i) to node.

        The join edge carries the distance from p to where it meets track i's
        centerline, so overlapping copper cannot shorten a path.
        """
        t = items[i]
        per_mm = delays.segment_ps_per_mm(net, next(iter(t.layers)), t.width, t.path)

        def ps(length: float) -> float | None:  # a join is copper of track i
            return None if per_mm is None else length * per_mm

        k = min(range(len(t.ends)), key=lambda n: math.dist(p, t.ends[n]))  # nearest: both can be in reach
        if math.dist(p, t.ends[k]) <= t.width / 2 + EPS:
            off = math.dist(p, t.ends[k])
            g.link(end_key(i, k), node, off, ps(off), "join", t)
            return
        if len(t.path) == 2:  # T-junction on a straight segment: split it there
            a, b = t.path
            u = _project(p, a, b)
            foot = (a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]))
            splits[i].append((u, ("split", len(split_nodes), next(iter(t.layers)))))
            split_nodes.append((node, math.dist(p, foot), ps(math.dist(p, foot))))
        else:  # arcs are not split: join the nearer end
            g.link(end_key(i, k), node, math.dist(p, t.ends[k]), ps(math.dist(p, t.ends[k])), "join", t)

    for idx, it in enumerate(items):
        if it.kind == "pad":
            g.pads[idx] = pads[it.index]
        elif it.kind == "via":
            span = [la for la in copper if la in it.layers]
            for a, b in pairwise(span):
                g.link(via_key(idx, a), via_key(idx, b), delays.via_length(a, b) or 0.0, delays.via_ps(a, b), "via")

    # item-level union-find; joins off the centerline wait in `late` until every exact contact is made
    parent = list(range(len(items)))
    late: list[tuple[float, int, int, XY, Key]] = []  # (offset, track item, other item, point, node)

    in_pads: dict[int, list[tuple[int, int]]] = defaultdict(list)  # pad item -> (track item, end) inside it

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join_track(t: int, other: int, p: XY, node: Key) -> None:
        off = path_dist(p, items[t].path)
        if off <= EPS:
            track_end_join(t, p, node)
            parent[root(t)] = root(other)
        else:
            late.append((off, t, other, p, node))

    for i, j in touching_pairs(items, zones=False):
        a, b = items[i], items[j]
        if b.kind == "track" and a.kind != "track":
            i, j, a, b = j, i, b, a
        shared = sorted(a.layers & b.layers, key=copper.index)
        if a.kind == "track" and b.kind == "track":
            # An end on the other track's centerline copper joins there. Only when no end
            # does (copper merely overlaps, as graph.touches allows) is the nearest end joined.
            joins = [
                (j, i, e, end_key(i, k)) for k, e in enumerate(a.ends) if path_dist(e, b.path) <= b.width / 2 + EPS
            ]
            joins += [
                (i, j, e, end_key(j, k)) for k, e in enumerate(b.ends) if path_dist(e, a.path) <= a.width / 2 + EPS
            ]
            if not joins:
                cand = [(path_dist(e, b.path), j, i, e, end_key(i, k)) for k, e in enumerate(a.ends)]
                cand += [(path_dist(e, a.path), i, j, e, end_key(j, k)) for k, e in enumerate(b.ends)]
                joins = [min(cand, key=lambda c: c[0])[1:]]
            for t, other, e, key in joins:
                join_track(t, other, e, key)
        elif a.kind == "track":
            layer = shared[0]
            node: Key = via_key(j, layer) if b.kind == "via" else ("pad", j, "")
            if b.kind == "via":
                assert b.center is not None
                join_track(i, j, b.center, node)
            else:
                inside = [k for k, e in enumerate(a.ends) if in_pad(e, b)]
                if inside:
                    in_pads[j] += [(i, k) for k in inside]
                    parent[root(i)] = root(j)
                if not inside:  # the track only passes over or beside the pad
                    assert b.center is not None
                    join_track(i, j, b.center, node)
        elif a.kind == "via" and b.kind == "via":
            assert a.center is not None and b.center is not None
            for layer in shared:
                g.link(via_key(i, layer), via_key(j, layer), math.dist(a.center, b.center), 0.0, "join")
                parent[root(i)] = root(j)
        elif "via" in (a.kind, b.kind):
            vi = i if a.kind == "via" else j
            pi = j if a.kind == "via" else i
            for layer in shared:
                g.link(via_key(vi, layer), ("pad", pi, ""), 0.0, 0.0, "join")
                parent[root(vi)] = root(pi)

    for j, found in in_pads.items():
        center = items[j].center
        assert center is not None
        _, first = min((math.dist(items[i].ends[k], center), items[i].ends[k]) for i, k in found)
        for i, k in found:
            t = items[i]
            off = math.dist(t.ends[k], first)
            per_mm = delays.segment_ps_per_mm(net, next(iter(t.layers)), t.width, t.path) if off else 0.0
            g.link(
                end_key(i, k), ("pad", j, ""), off, None if per_mm is None else off * per_mm, "join", t if off else None
            )

    for _, t, other, p, node in sorted(late, key=lambda x: x[0]):  # nearest first; ties keep pair order
        if root(t) != root(other):
            track_end_join(t, p, node)
            parent[root(t)] = root(other)

    for i, it in enumerate(items):
        if it.kind != "track":
            continue
        layer = next(iter(it.layers))
        per_mm = delays.segment_ps_per_mm(net, layer, it.width, it.path)
        if len(it.path) == 3:
            length = arc_length(*it.path)
            g.link(end_key(i, 0), end_key(i, 1), length, None if per_mm is None else length * per_mm, "track", it)
            continue
        chain: list[tuple[float, Key]] = [(0.0, end_key(i, 0)), *sorted(splits[i]), (1.0, end_key(i, 1))]
        for _, key in splits[i]:
            joined, join_len, join_ps = split_nodes[key[1]]
            g.link(key, joined, join_len, join_ps, "join", it)
        full = math.dist(*it.path)
        for (t0, k0), (t1, k1) in pairwise(chain):
            length = (t1 - t0) * full
            g.link(k0, k1, length, None if per_mm is None else length * per_mm, "track", it)
    return g


def _pad_name(pad: Pad) -> str:
    return f"{pad.refdes}.{pad.pin}"


def path_between(g: NetLengthGraph, a: int, b: int) -> PathResult | None:
    """Shortest routed path between two pad items of the graph (by item index)."""
    edges = g.shortest(("pad", a, ""), ("pad", b, ""))
    if edges is None:
        return None
    pa, pb = g.pads[a], g.pads[b]
    track = sum(e.length for _, e in edges if e.kind == "track")
    via = sum(e.length for _, e in edges if e.kind == "via")
    join = sum(e.length for _, e in edges if e.kind == "join")
    die = (pa.die_length or 0.0) + (pb.die_length or 0.0)
    delays = [e.delay for _, e in edges]
    delay = None if any(d is None for d in delays) else sum(d or 0.0 for d in delays)
    vias = {node[1] for node, e in edges if e.kind == "via"}
    layers = sorted({node[2] for node, e in edges if e.kind == "track"}, key=g.board.copper_layers.index)
    return PathResult(
        net=g.net,
        start=_pad_name(pa),
        end=_pad_name(pb),
        length_mm=track + via + join + die,
        delay_ps=delay,
        track_mm=track + join,
        via_mm=via,
        die_mm=die,
        vias=len(vias),
        layers=tuple(layers),
        runs=tuple((g.net, e.on, e.length) for _, e in edges if e.on is not None),
    )


def route_times(g: NetLengthGraph) -> dict[int, tuple[tuple[float, float], ...]]:
    """Signal time (ps) from every pad of the net, in the order of `sorted(g.pads)`, at both ends of every
    straight track, by index in board.segments.

    Any pad can be the driver, or the place where noise is looked at. Tracks that are not on a route
    between two pads (stubs) or crossed in part only are left out, and so are those a loop hides from a
    pad. Empty when the net has under 2 or over MAX_ROUTE_PADS pads, or a delay or a route is unknown.
    """
    pads = sorted(g.pads)
    if not 2 <= len(pads) <= MAX_ROUTE_PADS:
        return {}
    tracks = [
        (it, next(iter(it.layers)), i) for i, it in enumerate(g.items) if it.kind == "track" and len(it.path) == 2
    ]
    seen: list[dict[int, tuple[float, float]]] = []  # per pad: track -> times at its ends
    for a in pads:
        times: dict[int, tuple[float, float]] = {}
        for b in pads:
            if a == b:
                continue
            edges = g.shortest(("pad", a, ""), ("pad", b, ""))
            if edges is None or any(e.delay is None for _, e in edges):
                return {}
            at: dict[Key, float] = {}
            run: dict[int, float] = defaultdict(float)  # mm of each track on this route
            now = 0.0
            for node, e in edges:
                at[node] = now
                now += e.delay or 0.0
                at[e.to] = now
                if e.on is not None and e.kind == "track":
                    run[e.on.index] += e.length
            for it, layer, i in tracks:
                t0, t1 = at.get(("end", i * 2, layer)), at.get(("end", i * 2 + 1, layer))
                if t0 is not None and t1 is not None and abs(run[it.index] - math.dist(*it.path)) <= 1e-6:
                    times[it.index] = (t0, t1)
        seen.append(times)
    return {k: tuple(t[k] for t in seen) for k in seen[0] if all(k in t for t in seen)}


def signal_times(
    board: Board, chain: tuple[str, ...], delays: StackupDelays, items: dict[str, list[Item]]
) -> dict[int, tuple[tuple[float, float], ...]]:
    """`route_times` of a signal that goes on under other net names (`Board.joins`, D-177).

    The pads are those of all nets of the chain that do not sit on a joining part, by reference and pin;
    the signal passes the part in the time of its length. Tracks of a net with no known route are left
    out. Empty when a pad is not reached from another one, or there are under 2 or over MAX_ROUTE_PADS.
    """
    if len(chain) == 1:
        return route_times(build_length_graph(board, chain[0], delays, items.get(chain[0], [])))
    graphs = {n: build_length_graph(board, n, delays, items.get(n, [])) for n in chain}
    inside = {n: route_times(g) for n, g in graphs.items()}
    order = {n: sorted(g.pads) for n, g in graphs.items()}
    pads = {(n, i): graphs[n].pads[i] for n in chain for i in order[n]}
    hops: dict[tuple[str, int], list[tuple[tuple[str, int], float]]] = defaultdict(list)

    def link(a: tuple[str, int], b: tuple[str, int], ps: float) -> None:
        hops[a].append((b, ps))
        hops[b].append((a, ps))

    for n, g in graphs.items():
        for k, i in enumerate(order[n]):
            for j in order[n][k + 1 :]:
                r = path_between(g, i, j)
                if r is not None and r.delay_ps is not None:
                    link((n, i), (n, j), r.delay_ps)
                elif r is None and _stacked(g.pads[i], g.pads[j]):
                    link((n, i), (n, j), 0.0)
    joining: set[str] = set()
    for join in board.joins():
        on = [k for k, p in pads.items() if p.refdes == join.refdes and p.pin in join.pins]
        joining |= {join.refdes} if on else set()
        for x, a in enumerate(on):
            for b in on[x + 1 :]:
                if a[0] != b[0]:
                    over = _over_part(a[0], pads[a], pads[b], join.mm, delays).delay_ps
                    if join.mm == 0 or over is not None:
                        link(a, b, over or 0.0)
    ends = sorted((k for k, p in pads.items() if p.refdes not in joining), key=lambda k: (pads[k].refdes, pads[k].pin))
    if not 2 <= len(ends) <= MAX_ROUTE_PADS:
        return {}
    seen: list[dict[int, tuple[float, float]]] = []
    for start in ends:
        best = {start: 0.0}
        heap = [(0.0, start)]
        while heap:
            at, node = heapq.heappop(heap)
            if at > best[node]:
                continue
            for to, ps in hops[node]:
                if at + ps < best.get(to, math.inf):
                    best[to] = at + ps
                    heapq.heappush(heap, (at + ps, to))
        if any(e not in best for e in ends):
            return {}
        times: dict[int, tuple[float, float]] = {}
        for n in chain:
            entry = min(((best[(n, i)], k) for k, i in enumerate(order[n]) if (n, i) in best), default=None)
            if entry is not None:
                now, k = entry
                times |= {t: (now + ts[k][0], now + ts[k][1]) for t, ts in inside[n].items()}
        seen.append(times)
    return {k: tuple(t[k] for t in seen) for k in seen[0] if all(k in t for t in seen)}


def pad_to_pad(board: Board, net: str, a: tuple[str, str], b: tuple[str, str]) -> PathResult | None:
    """Path between pads a and b, given as (refdes, pin); None if not connected."""
    g = build_length_graph(board, net)
    index = {(p.refdes, p.pin): i for i, p in g.pads.items()}
    if a not in index or b not in index:
        raise KeyError(f"pad {a if a not in index else b} is not on net {net}")
    return path_between(g, index[a], index[b])


@dataclass(frozen=True)
class NetLength:
    """Per-net figures: the pad-to-pad path for 2-pad nets, else routed totals."""

    net: str
    path: str  # "U1.1-U2.1", or "total" for nets without exactly two connected pads
    length_mm: float
    delay_ps: float | None
    layers: tuple[str, ...]
    vias: int
    die_mm: float = 0.0
    at: tuple[float, float] | None = None  # first pad of the net (for finding locations)
    ends: tuple[str, str] = ("", "")  # "REF.PIN" of both path ends; empty for totals
    ties: tuple[str, ...] = ()  # net ties and series resistors crossed (chain measurement, D-139, D-172)
    runs: tuple[Run, ...] = field(default=(), compare=False, repr=False)

    @property
    def through(self) -> bool:
        """Measured from pad to pad, not the sum of what is there."""
        return self.path != "total"


def at_speeds(row: NetLength, old: StackupDelays, new: StackupDelays) -> NetLength:
    """`row`, measured with `old`, at the outer-layer speeds of `new` (same board and stackup): the
    path is the shortest one by length, so only the delay of its tracks moves."""
    if row.delay_ps is None:
        return row
    delay = row.delay_ps
    for net, it, length in row.runs:
        layer = next(iter(it.layers))
        if new.is_outer(layer):
            a = old.segment_ps_per_mm(net, layer, it.width, it.path)
            b = new.segment_ps_per_mm(net, layer, it.width, it.path)
            if a is None or b is None:
                return replace(row, delay_ps=None)
            delay += length * (b - a)
    return replace(row, delay_ps=delay)


def _endpoint_pads(g: NetLengthGraph, ends: tuple[str, str]) -> tuple[int, int] | None:
    """First pad (by refdes, pin) on each endpoint refdes glob, or None if one is missing."""
    found: list[int] = []
    for pattern in ends:
        ids = sorted(
            (i for i, p in g.pads.items() if fnmatch.fnmatchcase(p.refdes, pattern)),
            key=lambda i: (g.pads[i].refdes, g.pads[i].pin),
        )
        if not ids:
            return None
        found.append(ids[0])
    return found[0], found[1]


def net_lengths(
    board: Board,
    nets: list[str] | None = None,
    endpoints: tuple[str, str] | None = None,
    delays: StackupDelays | None = None,
) -> list[NetLength]:
    """Per-net lengths. With `endpoints` (refdes globs), each net is measured between a pad on
    each endpoint; nets lacking one are left out. `delays` gives the speeds (default: closed form)."""
    delays = delays or StackupDelays(board)
    names = nets if nets is not None else sorted({n.name for n in board.nets})
    all_items = net_items(board)
    chains = board.tie_chains() if endpoints is not None else {}
    out: list[NetLength] = []
    for net in names:
        g = build_length_graph(board, net, delays, all_items.get(net, []))
        pad_ids = sorted(g.pads)
        if endpoints is not None:
            pair = _endpoint_pads(g, endpoints)
            if pair is None:
                chain = chains.get(net)
                # only the net that reaches the receiver is measured through its chain (no duplicates)
                reaches = any(fnmatch.fnmatchcase(p.refdes, endpoints[1]) for p in g.pads.values())
                found = _chain_length(board, net, chain, endpoints, delays, all_items) if chain and reaches else None
                if found is not None:
                    out.append(found)
                continue
            pad_ids = list(pair)
        result = path_between(g, pad_ids[0], pad_ids[1]) if len(pad_ids) == 2 else None
        at = (g.pads[pad_ids[0]].position.x, g.pads[pad_ids[0]].position.y) if pad_ids else None
        if result is not None:
            path = f"{result.start}-{result.end}"
            out.append(
                NetLength(
                    net,
                    path,
                    result.length_mm,
                    result.delay_ps,
                    result.layers,
                    result.vias,
                    result.die_mm,
                    at,
                    (result.start, result.end),
                    runs=result.runs,
                )
            )
            continue
        tracks = [it for it in g.items if it.kind == "track"]
        if not tracks and not pad_ids:
            continue
        length = 0.0
        delay: float | None = 0.0
        runs: list[Run] = []
        for it in tracks:
            layer = next(iter(it.layers))
            seg = arc_length(*it.path) if len(it.path) == 3 else math.dist(*it.path)
            per_mm = delays.segment_ps_per_mm(net, layer, it.width, it.path)
            length += seg
            runs.append((net, it, seg))
            delay = None if delay is None or per_mm is None else delay + seg * per_mm
        layers = tuple(la for la in board.copper_layers if any(la in it.layers for it in tracks))
        vias = sum(1 for it in g.items if it.kind == "via")
        out.append(NetLength(net, "total", length, delay, layers, vias, 0.0, at, runs=tuple(runs)))
    return out


_Node = tuple[str, str, str]  # (net, refdes, pin)


def _stacked(a: Pad, b: Pad) -> bool:
    """Two pads on a common layer whose middles lie within the smaller pad (zero-length join)."""
    reach = min(min(a.size), min(b.size)) / 2
    shared = set(a.layers) & set(b.layers)
    return bool(shared) and math.dist(a.middle, b.middle) <= reach + EPS


JOIN_WIDTH_MM = 0.127


def _over_part(net: str, a: Pad, b: Pad, mm: float, delays: StackupDelays) -> PathResult:
    """The way over a series part, from its pad `a` on `net` to its pad `b`."""
    layer = next((la for la in a.layers if la in delays.board.copper_layers), "")
    per_mm = delays.track_ps_per_mm(layer, JOIN_WIDTH_MM) if layer else None
    delay = None if per_mm is None else mm * per_mm
    return PathResult(
        net, f"{a.refdes}.{a.pin}", f"{b.refdes}.{b.pin}", mm, delay, mm, 0.0, 0.0, 0, (layer,) if layer else ()
    )


def _chain_length(
    board: Board,
    net: str,
    chain: tuple[str, ...],
    ends: tuple[str, str],
    delays: StackupDelays,
    all_items: dict[str, list[Item]],
) -> NetLength | None:
    """`net` measured from a pad on ends[0] to a pad on ends[1] through the nets of its tie chain.

    Pads joined by a net-tie footprint group count as one point (zero length); a series resistor counts
    with the distance of its pads, at the speed of a JOIN_WIDTH_MM track on its layer (D-172). The path must
    reach `net` itself; None when the chain has no pad on an endpoint or the path misses `net`.
    """
    graphs = {n: build_length_graph(board, n, delays, all_items.get(n, [])) for n in chain}
    hops: dict[_Node, list[tuple[_Node, PathResult | None, str]]] = defaultdict(list)
    pads: dict[_Node, Pad] = {}
    for n, g in graphs.items():
        ids = sorted(g.pads, key=lambda i: (g.pads[i].refdes, g.pads[i].pin))
        for i in ids:
            pads[(n, g.pads[i].refdes, g.pads[i].pin)] = g.pads[i]
        for k, i in enumerate(ids):
            for j in ids[k + 1 :]:
                a, b = (n, g.pads[i].refdes, g.pads[i].pin), (n, g.pads[j].refdes, g.pads[j].pin)
                r = path_between(g, i, j)
                if r is not None:
                    hops[a].append((b, r, ""))
                    hops[b].append((a, r, ""))
                elif _stacked(g.pads[i], g.pads[j]):  # pad on pad, no copper between (tie at a ball)
                    hops[a].append((b, None, ""))
                    hops[b].append((a, None, ""))
    for join in board.joins():
        joined = sorted(k for k in pads if k[1] == join.refdes and k[2] in join.pins)
        for k, a in enumerate(joined):
            for b in joined[k + 1 :]:
                over = _over_part(a[0], pads[a], pads[b], join.mm, delays) if join.mm and a[0] != b[0] else None
                hops[a].append((b, over, join.refdes))
                hops[b].append((a, over, join.refdes))

    def first(pattern: str) -> _Node | None:
        hits = sorted((k for k in pads if fnmatch.fnmatchcase(k[1], pattern)), key=lambda k: (k[1], k[2], k[0]))
        return hits[0] if hits else None

    start, goal = first(ends[0]), first(ends[1])
    if start is None or goal is None:
        return None
    best: dict[_Node, float] = {start: 0.0}
    prev: dict[_Node, tuple[_Node, PathResult | None, str]] = {}
    heap: list[tuple[float, _Node]] = [(0.0, start)]
    while heap:
        dist, node = heapq.heappop(heap)
        if node == goal:
            break
        if dist > best.get(node, math.inf):
            continue
        for to, r, tie in hops.get(node, []):
            nd = dist + (r.length_mm if r is not None else 0.0)
            if nd < best.get(to, math.inf) - 1e-12:
                best[to] = nd
                prev[to] = (node, r, tie)
                heapq.heappush(heap, (nd, to))
    if goal not in best:
        return None
    parts: list[PathResult] = []
    crossed: list[str] = []
    visited = {goal[0], start[0]}
    node = goal
    while node != start:
        p, r, tie = prev[node]
        if tie:
            crossed.append(tie)
        if r is not None:
            parts.append(r)
        visited.add(p[0])
        node = p
    parts.reverse()
    if net not in visited:
        return None
    delay: float | None = 0.0
    for r in parts:
        delay = None if delay is None or r.delay_ps is None else delay + r.delay_ps
    layers = tuple(la for la in board.copper_layers if any(la in r.layers for r in parts))
    sp, gp = pads[start], pads[goal]
    die = (sp.die_length or 0.0) + (gp.die_length or 0.0)
    a, b = f"{start[1]}.{start[2]}", f"{goal[1]}.{goal[2]}"
    return NetLength(
        net,
        f"{a}-{b}",
        sum(r.track_mm + r.via_mm for r in parts) + die,
        delay,
        layers,
        sum(r.vias for r in parts),
        die,
        (sp.position.x, sp.position.y),
        (a, b),
        tuple(sorted(set(crossed))),
        tuple(run for r in parts for run in r.runs),
    )
