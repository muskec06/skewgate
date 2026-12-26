# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper drawn as graphics in a KiCad board file (phase-58, D-255).

A line, arc, rectangle, circle or polygon on a copper layer can carry a net; KiCad then treats it as copper of that net.
Lines and arcs become tracks. A filled shape becomes a zone with one fill, and the pen around it tracks of its width; a
shape without fill is its pen alone. The shapes of a custom pad become areas beside the pad's anchor. Graphics
without a net, those of footprints too, are no part of a connection: `Board.drawings` (D-285). Curves and text stay
out."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Iterator
from itertools import pairwise

from skewgate.board.model import Arc, Drawing, Fill, Point, Segment, Zone
from skewgate.board.sexpr import Node, atoms, child, children, number, value

type XY = tuple[float, float]

KINDS = ("gr_line", "gr_arc", "gr_rect", "gr_circle", "gr_poly")
PART_KINDS = tuple(k.replace("gr_", "fp_") for k in KINDS)
CORNERS = 48  # of the polygon that stands for a filled circle
NO_CUT = "a back drill no wider than the hole or without its layers (read as not drilled)"


def _pt(node: list[Node], name: str) -> Point:
    x, y = atoms(child(node, name) or [])[:2]
    return Point(x=float(x), y=float(y))


def _outline(node: list[Node]) -> list[Point]:
    """The corners of a rectangle, polygon or circle, not closed."""
    if str(node[0]).endswith("_rect"):
        a, b = _pt(node, "start"), _pt(node, "end")
        return [a, Point(x=b.x, y=a.y), b, Point(x=a.x, y=b.y)]
    if str(node[0]).endswith("_circle"):
        c, rim = _pt(node, "center"), _pt(node, "end")
        r = math.hypot(rim.x - c.x, rim.y - c.y)
        turns = [2 * math.pi * k / CORNERS for k in range(CORNERS)]
        return [Point(x=c.x + r * math.cos(t), y=c.y + r * math.sin(t)) for t in turns]
    out: list[Point] = []
    for item in child(node, "pts") or []:
        if isinstance(item, list) and item[0] == "xy":
            x, y = atoms(item)[:2]
            out.append(Point(x=float(x), y=float(y)))
        elif isinstance(item, list) and item[0] == "arc":  # a rounded corner: its three points
            out += [_pt(item, k) for k in ("start", "mid", "end")]
    return out


def _graphics(
    root: list[Node],
    kinds: Iterable[str],
    net_of: Callable[[list[Node]], str | None],
    copper: tuple[str, ...],
    filled: bool,
) -> Iterator[Segment | Arc | Zone]:
    for kind in kinds:
        for node in children(root, kind):
            net = net_of(node)
            on = [la for la in atoms(child(node, "layers") or child(node, "layer") or []) if la in copper]
            if not on:
                continue
            layer = on[0]
            stroke = child(node, "stroke")
            width = (number(stroke, "width") if stroke else number(node, "width")) or 0.0
            if kind.endswith("_line"):
                yield Segment(start=_pt(node, "start"), end=_pt(node, "end"), width=width, layer=layer, net=net)
                continue
            if kind.endswith("_arc"):
                a, m, b = (_pt(node, k) for k in ("start", "mid", "end"))
                yield Arc(start=a, mid=m, end=b, width=width, layer=layer, net=net)
                continue
            corners = _outline(node)
            if width > 0:
                for a, b in pairwise([*corners, corners[0]]):
                    yield Segment(start=a, end=b, width=width, layer=layer, net=net)
            if value(node, "fill") in ("yes", "solid"):
                fill = Fill(layer=layer, xy=tuple(v for p in corners for v in (p.x, p.y)))
                fills = (fill,) if filled else None
                yield Zone(net=net, layers=(layer,), outline=tuple(corners), fills=fills, drawn=True)


def copper_graphics(
    root: list[Node], net_of: Callable[[list[Node]], str | None], copper: tuple[str, ...], filled: bool
) -> tuple[list[Segment], list[Arc], list[Zone], list[Drawing]]:
    """`filled`: whether the file holds zone fills; without them the areas are outlines too, as all zones (D-203).
    The drawings are what has no net."""
    segments: list[Segment] = []
    arcs: list[Arc] = []
    zones: list[Zone] = []
    drawings: list[Drawing] = []
    for item in _graphics(root, KINDS, net_of, copper, filled):
        if not item.net:
            drawings.append(Drawing(copper=item))
        elif isinstance(item, Segment):
            segments.append(item)
        elif isinstance(item, Arc):
            arcs.append(item)
        else:
            zones.append(item)
    return segments, arcs, zones, drawings


def part_graphics(
    foot: list[Node], at: XY, angle: float, part: str, copper: tuple[str, ...], filled: bool
) -> list[Drawing]:
    """Lines and shapes that a footprint draws on copper; they have no net in the file."""
    cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))

    def put(p: Point) -> Point:
        return Point(x=at[0] + p.x * cos + p.y * sin, y=at[1] - p.x * sin + p.y * cos)

    out: list[Drawing] = []
    for item in _graphics(foot, PART_KINDS, lambda _: None, copper, filled):
        if isinstance(item, Zone):
            outline = tuple(put(p) for p in item.outline)
            fill = Fill(layer=item.layers[0], xy=tuple(v for p in outline for v in (p.x, p.y)))
            new = item.model_copy(update={"outline": outline, "fills": (fill,) if filled else None})
        else:
            ends = {k: put(p) for k in ("start", "mid", "end") if (p := getattr(item, k, None)) is not None}
            new = item.model_copy(update=ends)
        out.append(Drawing(copper=new, part=part))
    return out


def _strip(a: XY, b: XY, width: float) -> list[XY]:
    """The rectangle a pen of `width` covers from a to b, its ends cut square half a width beyond."""
    length = math.dist(a, b)
    ux, uy = ((b[0] - a[0]) / length, (b[1] - a[1]) / length) if length else (1.0, 0.0)
    h = width / 2
    ends = ((a[0] - ux * h, a[1] - uy * h), (b[0] + ux * h, b[1] + uy * h))
    (px, py), (qx, qy) = ends
    return [
        (px - uy * h, py + ux * h),
        (qx - uy * h, qy + ux * h),
        (qx + uy * h, qy - ux * h),
        (px + uy * h, py - ux * h),
    ]


def drawn_pad(pad: list[Node], at: XY, angle: float) -> list[tuple[XY, ...]]:
    """The shapes of a custom pad as polygons on the board; `angle`: the pad's, the footprint's added."""
    cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    shapes: list[list[XY]] = []
    for node in child(pad, "primitives") or []:
        if not isinstance(node, list) or node[0] not in KINDS:
            continue
        width = number(node, "width") or 0.0
        if node[0] in ("gr_line", "gr_arc"):
            path = [_pt(node, k) for k in (("start", "mid", "end") if node[0] == "gr_arc" else ("start", "end"))]
        else:
            path = _outline(node)
            if value(node, "fill") not in ("no", "none"):  # older files say nothing: a filled shape
                shapes.append([(p.x, p.y) for p in path])
            path = [*path, path[0]]
        if width > 0:
            shapes += [_strip((a.x, a.y), (b.x, b.y), width) for a, b in pairwise(path)]
    return [tuple((at[0] + x * cos + y * sin, at[1] - x * sin + y * cos) for x, y in s) for s in shapes if len(s) >= 3]


def pad_zones(
    net: str | None, layers: Iterable[str], shapes: list[tuple[XY, ...]], filled: bool, part: str
) -> list[Zone]:
    """Shapes of a custom pad as copper areas; `teardrop` keeps them from counting as a plane or supply."""
    out: list[Zone] = []
    for layer in layers:
        for shape in shapes:
            fill = Fill(layer=layer, xy=tuple(v for p in shape for v in p))
            corners = tuple(Point(x=x, y=y) for x, y in shape)
            fills = (fill,) if filled else None
            out.append(
                Zone(net=net, layers=(layer,), outline=corners, fills=fills, teardrop=True, drawn=True, part=part)
            )
    return out


def back_drills(node: list[Node], copper: tuple[str, ...]) -> tuple[dict[str, float], bool]:
    """Of a via or pad: copper layer -> diameter of the back drill that cuts the barrel there, and whether one is left
    out because it is no wider than the hole or its layers are not known.

    The two layers of a drill are where it starts and the last one it cuts: kicad-cli 10 writes the next one as
    MUST_NOT_CUT_LAYER to IPC-2581, and its DRC objects to tracks on the layer itself (D-284)."""
    bores: dict[str, float] = {}
    left = False
    hole = max((float(v) for v in atoms(child(node, "drill") or []) if v[:1].isdigit()), default=0.0)
    for drill in (d for d in (child(node, "backdrill"), child(node, "tertiary_drill")) if d is not None):
        ends = [copper.index(la) for la in atoms(child(drill, "layers") or []) if la in copper]
        size = number(drill, "size") or 0.0
        if len(ends) != 2 or size <= hole:
            left = True
            continue
        for la in copper[min(ends) : max(ends) + 1]:
            bores[la] = max(size, bores.get(la, 0.0))
    return bores, left


def unread(
    root: list[Node], net_of: Callable[[list[Node]], str | None], copper: tuple[str, ...]
) -> dict[str, list[str]]:
    """What the reader leaves out of the copper of a net -> the nets, sorted: named in the report's "not checked"."""
    found: dict[str, set[str]] = {}

    def add(what: str, node: list[Node]) -> None:
        if net := net_of(node):
            found.setdefault(what, set()).add(net)

    for node in children(root, "gr_curve"):
        if any(la in copper for la in atoms(child(node, "layers") or child(node, "layer") or [])):
            add("a curve drawn on copper", node)
    for via in children(root, "via"):
        if back_drills(via, copper)[1]:
            add(NO_CUT, via)
    for foot in children(root, "footprint"):
        for pad in children(foot, "pad"):
            if back_drills(pad, copper)[1]:
                add(NO_CUT, pad)
            stack = children(child(pad, "padstack") or [], "layer")
            if "custom" in (*atoms(pad)[1:3], *(value(la, "shape") for la in stack)):
                add("a pad of a drawn shape (measured from its anchor)", pad)
    return {k: sorted(v) for k, v in sorted(found.items())}
