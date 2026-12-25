# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper drawn as graphics in a KiCad board file (phase-58, D-255).

A line, arc, rectangle, circle or polygon on a copper layer can carry a net; KiCad then treats it as copper of that net.
Lines and arcs become tracks. A filled shape becomes a zone with one fill, and the pen around it tracks of its width; a
shape without fill is its pen alone. Graphics without a net are no part of a connection and stay out, as do curves."""

from __future__ import annotations

import math
from collections.abc import Callable
from itertools import pairwise

from skewgate.board.model import Arc, Fill, Point, Segment, Zone
from skewgate.board.sexpr import Node, atoms, child, children, number, value

KINDS = ("gr_line", "gr_arc", "gr_rect", "gr_circle", "gr_poly")
CORNERS = 48  # of the polygon that stands for a filled circle


def _pt(node: list[Node], name: str) -> Point:
    x, y = atoms(child(node, name) or [])[:2]
    return Point(x=float(x), y=float(y))


def _outline(node: list[Node]) -> list[Point]:
    """The corners of a rectangle, polygon or circle, not closed."""
    if node[0] == "gr_rect":
        a, b = _pt(node, "start"), _pt(node, "end")
        return [a, Point(x=b.x, y=a.y), b, Point(x=a.x, y=b.y)]
    if node[0] == "gr_circle":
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


def copper_graphics(
    root: list[Node], net_of: Callable[[list[Node]], str | None], copper: tuple[str, ...], filled: bool
) -> tuple[list[Segment], list[Arc], list[Zone]]:
    """`filled`: whether the file holds zone fills; without them the areas are outlines too, as all zones (D-203)."""
    segments: list[Segment] = []
    arcs: list[Arc] = []
    zones: list[Zone] = []
    for kind in KINDS:
        for node in children(root, kind):
            net = net_of(node)
            on = [la for la in atoms(child(node, "layers") or child(node, "layer") or []) if la in copper]
            if not net or not on:
                continue
            layer = on[0]
            stroke = child(node, "stroke")
            width = (number(stroke, "width") if stroke else number(node, "width")) or 0.0
            if kind == "gr_line":
                a, b = _pt(node, "start"), _pt(node, "end")
                segments.append(Segment(start=a, end=b, width=width, layer=layer, net=net))
                continue
            if kind == "gr_arc":
                a, m, b = (_pt(node, k) for k in ("start", "mid", "end"))
                arcs.append(Arc(start=a, mid=m, end=b, width=width, layer=layer, net=net))
                continue
            corners = _outline(node)
            if width > 0:
                for a, b in pairwise([*corners, corners[0]]):
                    segments.append(Segment(start=a, end=b, width=width, layer=layer, net=net))
            if value(node, "fill") in ("yes", "solid"):
                fill = Fill(layer=layer, xy=tuple(v for p in corners for v in (p.x, p.y)))
                zones.append(Zone(net=net, layers=(layer,), outline=tuple(corners), fills=(fill,) if filled else None))
    return segments, arcs, zones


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
        if any(child(via, k) is not None for k in ("backdrill", "tertiary_drill")):
            add("a back-drilled via (read as not drilled)", via)
        if child(via, "padstack") is not None:
            add("a via with its own size per layer (read with one size)", via)
    for foot in children(root, "footprint"):
        for pad in children(foot, "pad"):
            offset = child(child(pad, "drill") or [], "offset")
            if offset and any(float(v) for v in atoms(offset)):
                add("a pad whose copper is off its hole (read at the hole)", pad)
            if "custom" in atoms(pad)[1:3]:
                add("a pad of a drawn shape (read as its anchor)", pad)
            if child(pad, "padstack") is not None:
                add("a pad with its own shape per layer (read with one shape)", pad)
    return {k: sorted(v) for k, v in sorted(found.items())}
