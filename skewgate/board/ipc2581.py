# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""IPC-2581 (rev B/C) reader: the same board model as the KiCad reader (D-047).

Our own reader on stdlib ``xml.etree``. Conventions of the board model are kept:
- lengths in mm (CadHeader / dictionary ``units``: MILLIMETER, MICRON or INCH);
- y points down as in KiCad (IPC-2581 y points up, so y is negated);
- copper layers are renamed by stack order to F.Cu, In1.Cu, ..., B.Cu (the IPC names are
  kept in ``Board.layer_aliases``), so constraints written for KiCad names apply unchanged.
Copper polygons become zones: the contour with its cutouts (IPC-2581C 3.4.4 and 3.4.6) is a fill, as exporters write the
copper of a plane. A file whose contours run over the holes of other nets holds drawn outlines instead; its zones keep
the outline only, as a KiCad file without fills does (D-211).
Not read: net classes, pin functions, die lengths (not in the format), silkscreen, outline.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from functools import lru_cache
from itertools import chain, pairwise
from pathlib import Path

from skewgate.board.foreign import foreign_copper, items_by_layer
from skewgate.board.graph import XY, in_polygon
from skewgate.board.model import (
    Arc,
    Board,
    Drawing,
    FileAxes,
    Fill,
    Footprint,
    Layer,
    Net,
    Pad,
    PadShape,
    Point,
    Segment,
    Stackup,
    StackupLayer,
    Via,
    Zone,
)
from skewgate.board.rings import bored

_UNITS = {"MILLIMETER": 1.0, "MICRON": 0.001, "INCH": 25.4, "MILS": 0.0254}
_COPPER = {"CONDUCTOR": "signal", "SIGNAL": "signal", "PLANE": "power", "MIXED": "mixed", "CONDFILM": "signal"}
_DIELECTRIC = {"DIELCORE": "core", "DIELPREG": "prepreg", "DIELBASE": "core", "DIELADHV": "prepreg"}
_Prim = tuple[str, float, float, float | None]  # shape, width, height, corner radius over the smaller side
_Feat = tuple[str, Point, _Prim, float, str | None]  # layer, pos, shape, rot, net
_Hole = tuple[str, Point, float, str | None, str]  # drill layer, pos, diameter, net, plating
_SUFFIX = re.compile(r"(.+)_(\d+)")
_NO_NET = {"", "no net", "no_net", "$none$"}
_KEY = 1e-4  # mm; positions are matched on this grid
EDGE_MM = 0.01  # from the edge of a C-shaped pad to the place that stands for it
BORDER_MM = 0.5  # of a negative plane around the outermost pads, vias and tracks
CURVE_MM = 0.02  # steps along the curves of a copper contour
DRAWN_SHARE = 0.05  # share of vias and pads inside foreign contours from which these are drawn outlines, no fills


# inside other shapes, most of a file: they bear no name, number or pin
_NAMELESS = frozenset(
    (
        "PolyBegin",
        "PolyStepSegment",
        "PolyStepCurve",
        "Location",
        "Xform",
        "LineDesc",
        "FillDesc",
        "LineDescRef",
        "FillDescRef",
        "StandardPrimitiveRef",
        "UserPrimitiveRef",
    )
)
_DRAWN = frozenset(("Hole", "Line", "Arc", "Polyline", "Contour", "Features", "Pad"))  # what a layer's set can hold


_NAMESPACE = re.compile(r"""(<IPC-2581\b[^<>]*?)\sxmlns=(?:"[^"<]*"|'[^'<]*')""")


class Ipc2581Error(ValueError):
    """The file is not an IPC-2581 board we can read."""


def _tag(el: ET.Element) -> str:
    return el.tag  # without the namespace, see load_ipc2581


def _kids(el: ET.Element, name: str) -> Iterator[ET.Element]:
    return iter(el.findall(name))


def _kid(el: ET.Element | None, name: str) -> ET.Element | None:
    return el.find(name) if el is not None else None


def _walk(el: ET.Element, name: str) -> Iterator[ET.Element]:
    return el.iter(name)


def _f(el: ET.Element, attr: str, default: float = 0.0) -> float:
    raw = el.get(attr)
    try:
        return float(raw) if raw is not None else default
    except ValueError as exc:
        raise Ipc2581Error(f"<{_tag(el)}> {attr}={raw!r} is not a number") from exc


def _number(el: ET.Element, attr: str) -> float | None:
    """A value of the board's description: None when the file has a word there."""
    try:
        return float(el.get(attr, ""))
    except ValueError:
        return None


def _function(layer: ET.Element) -> str:
    """layerFunction; Altium's revision A calls a dielectric a conductor on no side (phase-59/01)."""
    func = (layer.get("layerFunction") or "").upper()
    return "DIELCORE" if func in _COPPER and (layer.get("side") or "").upper() == "NONE" else func


def _units(el: ET.Element | None, default: float) -> float:
    raw = el.get("units") if el is not None else None
    if raw is None:
        return default
    if raw.upper() not in _UNITS:
        raise Ipc2581Error(f"unknown units {raw!r}")
    return _UNITS[raw.upper()]


def _axes(mm: float) -> FileAxes:
    unit = {25.4: "in", 0.0254: "mil"}.get(mm)
    return FileAxes(unit=unit, mm_per_unit=mm) if unit else FileAxes(unit="mm", mm_per_unit=1.0)


def _key(x: float, y: float) -> tuple[int, int]:
    return round(x / _KEY), round(y / _KEY)


def _undo_suffix(names: set[str], others: set[str]) -> dict[str, str]:
    """Map ``X_<n>`` back to ``X`` when ``X`` is not in `names` but is in `others`.

    IPC-2581 identifiers share one namespace, so KiCad 9 appends ``_<n>`` to a net or refdes
    that collides with a layer, spec or pin name (net GND -> GND_2 beside layer GND, refdes
    C10 -> C10_1 beside BGA pin C10). Ambiguous maps are dropped (D-056).
    """
    out: dict[str, str] = {}
    for n in sorted(names):
        m = _SUFFIX.fullmatch(n)
        if m and m.group(1) in others and m.group(1) not in names:
            out[n] = m.group(1)
    return out if len(set(out.values())) == len(out) else {}


def _renames(root: ET.Element) -> tuple[dict[str, str], dict[str, str], set[str]]:
    """(net renames, refdes renames, all identifiers) for this file."""
    nets: set[str] = set()
    refs: set[str] = set()
    idents: set[str] = set()
    for el in root.iter():
        tag = el.tag
        if tag in _NAMELESS:
            continue
        if tag == "Set" and el.get("net") is not None:
            nets.add(el.get("net", ""))
        elif tag == "LogicalNet":
            nets.add(el.get("name", ""))
        elif tag == "Component":
            refs.add(el.get("refDes", ""))
        else:
            get = el.get
            for named in (get("name"), get("number"), get("pin")):
                if named is not None:
                    idents.add(named)
    return _undo_suffix(nets, idents - nets), _undo_suffix(refs, idents | nets), idents | nets | refs


def is_ipc2581(text: str) -> bool:
    head = text.lstrip()[:2000]
    return head.startswith("<") and "IPC-2581" in head


def load_ipc2581(path: str | Path, text: str | None = None) -> Board:
    """`text`: what the file holds, where the caller has read it."""
    path = Path(path)
    text = path.read_text(encoding="utf-8") if text is None else text
    if text.count("xmlns=") == 1:  # on the root: without it no element's name has the namespace in front
        text = _NAMESPACE.sub(r"\1", text, count=1)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise Ipc2581Error(f"{path}: not valid XML: {exc}") from exc
    for el in root.iter():
        if el.tag[0] == "{":
            el.tag = el.tag.rsplit("}", 1)[-1]
    if _tag(root) != "IPC-2581":
        raise Ipc2581Error(f"{path}: not an IPC-2581 file (root <{_tag(root)}>)")
    board = _Reader(root).board()
    if _drawn_outlines(board):
        board = board.model_copy(update={"zones": tuple(z.model_copy(update={"fills": None}) for z in board.zones)})
    return board.model_copy(update={"source": str(path)})


def _arc_mid(start: XY, end: XY, center: XY, cw_ipc: bool) -> XY:
    """Mid point of an arc in model coordinates; the y flip turns IPC clockwise into
    counter-clockwise by angle in the model frame."""
    a0 = math.atan2(start[1] - center[1], start[0] - center[0])
    a1 = math.atan2(end[1] - center[1], end[0] - center[0])
    r = math.dist(start, center)
    # model frame (y down): IPC clockwise means increasing angle
    sweep = (a1 - a0) % (2 * math.pi) if cw_ipc else -((a0 - a1) % (2 * math.pi))
    if sweep == 0:
        sweep = 2 * math.pi if cw_ipc else -2 * math.pi
    am = a0 + sweep / 2
    return center[0] + r * math.cos(am), center[1] + r * math.sin(am)


def _curve(start: XY, mid: XY, end: XY, centre: XY) -> list[XY]:
    """Points along an arc through `mid`, without its start."""
    cx, cy = centre
    a0, am = (math.atan2(y - cy, x - cx) for x, y in (start, mid))
    half = (am - a0 + math.pi) % (2 * math.pi) - math.pi  # half the sweep, at most half a turn
    r = math.dist(start, centre)
    n = max(2, math.ceil(2 * abs(half) * r / CURVE_MM))
    cos, sin = math.cos, math.sin
    points = [(cx + r * cos(a), cy + r * sin(a)) for a in [a0 + 2 * half * k / n for k in range(1, n)]]
    points.append(end)
    return points


def _one_contour(rings: list[list[XY]]) -> tuple[float, ...]:
    """The first ring with the others cut out of it: each is reached over a cut of no width, as KiCad writes holes."""
    outer, *cuts = [r for r in rings if r] or [[]]
    points = list(outer)
    for cut in cuts:
        points += [outer[0], *cut, cut[0]]
    return tuple(chain.from_iterable([*points, outer[0]] if cuts else points))


def _fillet(el: ET.Element) -> bool:
    """Allegro's mark of a teardrop."""
    marks = [a for a in _kids(el, "NonstandardAttribute") if a.get("name") == "FILLET"]
    return any((a.get("value") or "").lower() == "true" for a in marks)


def _on_copper(at: Point, rings: list[list[XY]]) -> Point:
    """`at`, or beside a C-shaped pad, whose middle has no copper, the nearest place on it (phase-59/02)."""
    if not rings or any(in_polygon((at.x, at.y), tuple(ring)) for ring in rings):
        return at
    best, where = math.inf, at
    for ring in rings:
        for (ax, ay), (bx, by) in zip(ring, [*ring[1:], ring[0]], strict=True):
            dx, dy = bx - ax, by - ay
            long = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((at.x - ax) * dx + (at.y - ay) * dy) / long)) if long else 0.0
            x, y = ax + t * dx, ay + t * dy
            far = math.dist((at.x, at.y), (x, y))
            if 0 < far < best:
                more = 1 + EDGE_MM / far
                best, where = far, Point(x=at.x + (x - at.x) * more, y=at.y + (y - at.y) * more)
    return where


@lru_cache(maxsize=4096)
def _rounded(w: float, h: float, r: float) -> tuple[XY, ...]:
    """Corners of a w x h rectangle around 0/0 with rounded corners, eight steps each."""
    r = min(r, w / 2, h / 2)
    if r <= 0:
        return (-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)
    out: list[tuple[float, float]] = []
    for quarter, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(9):
            t = math.pi / 2 * (quarter + k / 8)
            out.append((sx * (w / 2 - r) + r * math.cos(t), sy * (h / 2 - r) + r * math.sin(t)))
    return tuple(out)


def _corner_radius(el: ET.Element) -> float | None:
    """Of a RectRound, in its own unit; 0 where the file says of all four corners that they are not round, None where it
    gives no radius (phase-70/01). No public file seen has some corners round and others not: all count as round."""
    if all((el.get(k) or "").lower() == "false" for k in ("upperRight", "upperLeft", "lowerRight", "lowerLeft")):
        return 0.0
    return _f(el, "radius") if el.get("radius") else None


def _chamfered(el: ET.Element, scale: float) -> list[tuple[float, float]]:
    """Corners of a RectCham around 0/0, y down."""
    x, y, cut = _f(el, "width") * scale / 2, _f(el, "height") * scale / 2, _f(el, "chamfer") * scale
    out: list[tuple[float, float]] = []
    for name, sx, sy in (("upperLeft", -1, -1), ("upperRight", 1, -1), ("lowerRight", 1, 1), ("lowerLeft", -1, 1)):
        if (el.get(name) or "").lower() != "true":
            out.append((sx * x, sy * y))
        else:
            ends = [(sx * x, sy * (y - cut)), (sx * (x - cut), sy * y)]
            out += ends if sx * sy > 0 else ends[::-1]
    return out


def _loose_shape(layer: str, ring: list[XY], filled: bool, pen: float) -> list[Drawing]:
    out = [Drawing(copper=_area(None, layer, ring))] if filled else []
    for a, b in pairwise([*ring, ring[0]]) if pen > 0 else ():
        s, e = _points([a, b])
        out.append(Drawing(copper=Segment(start=s, end=e, width=pen, layer=layer, net=None)))
    return out


def _turned(w: float, h: float, rot: float) -> tuple[float, tuple[float, float]]:
    """Angle and size of a pad: a turn by 90 degrees is put into the size."""
    if abs(rot / 90 - round(rot / 90)) >= 1e-3:
        return rot % 360, (w, h)
    return 0.0, (h, w) if round(rot / 90) % 2 else (w, h)


def _points(ring: list[XY]) -> tuple[Point, ...]:
    return tuple([Point(x=x, y=y) for x, y in ring])


def _area(net: str | None, layer: str, ring: list[XY], pad: bool = False, part: str | None = None) -> Zone:
    """A drawn area; the shape of a pad does not count as a plane or supply (D-256)."""
    fill = Fill(layer=layer, xy=tuple(chain.from_iterable(ring)))
    return Zone(net=net, layers=(layer,), outline=_points(ring), fills=(fill,), teardrop=pad, drawn=True, part=part)


def _drawn_outlines(board: Board) -> bool:
    """Whether the contours are outlines as drawn: many vias and pads of other nets lie inside them."""
    places = items_by_layer(board, tracks=False)
    holes = {i for there in places.values() for i in there.items}
    inside = {i for f in foreign_copper(board, places) for i in f.items}
    return len(inside) > DRAWN_SHARE * len(holes)


class _Reader:
    def __init__(self, root: ET.Element) -> None:
        self.root = root
        ecad = _kid(root, "Ecad")
        cad = _kid(ecad, "CadData")
        if ecad is None or cad is None:
            raise Ipc2581Error("no <Ecad><CadData> section")
        self.cad = cad
        self.mm = _units(_kid(ecad, "CadHeader"), 1.0)
        content = _kid(root, "Content")
        self.shapes: dict[str, _Prim] = {}
        self.widths: dict[str, float] = {}
        self.drawn: dict[str, tuple[ET.Element, float]] = {}  # shapes drawn by their corners, and their unit
        for dic in _kids(content, "DictionaryStandard") if content is not None else ():
            scale = _units(dic, self.mm)
            for entry in _kids(dic, "EntryStandard"):
                shape = next(iter(entry), None)
                if shape is not None:
                    self.shapes[entry.get("id", "")] = self._shape(shape, scale)
                    if _tag(shape) in ("Contour", "RectCham"):
                        self.drawn[entry.get("id", "")] = (entry, scale)
        for dic in _kids(content, "DictionaryUser") if content is not None else ():
            for entry in _kids(dic, "EntryUser"):
                self.drawn[entry.get("id", "")] = (entry, _units(dic, self.mm))
        for dic in _kids(content, "DictionaryLineDesc") if content is not None else ():
            scale = _units(dic, self.mm)
            for entry in _kids(dic, "EntryLineDesc"):
                desc = _kid(entry, "LineDesc")
                if desc is not None:
                    self.widths[entry.get("id", "")] = _f(desc, "lineWidth") * scale
        self.copper: dict[str, str] = {}  # IPC layer name -> model name
        self.kinds: dict[str, str] = {}
        self.negative: list[str] = []  # model names of planes that are drawn by what is etched away
        self.spans: dict[str, tuple[str, str]] = {}  # drill layer -> (from, to) IPC names
        conductors: list[ET.Element] = []
        for layer in _kids(cad, "Layer"):
            func = _function(layer)
            if func in _COPPER:
                conductors.append(layer)
            elif func == "DRILL":
                span = _kid(layer, "Span")
                if span is not None:
                    self.spans[layer.get("name", "")] = (span.get("fromLayer", ""), span.get("toLayer", ""))
        for i, layer in enumerate(conductors):
            name = "F.Cu" if i == 0 else "B.Cu" if i == len(conductors) - 1 else f"In{i}.Cu"
            self.copper[layer.get("name", "")] = name
            self.kinds[name] = _COPPER[_function(layer)]
            if (layer.get("polarity") or "").upper() == "NEGATIVE":
                self.negative.append(name)
        if not self.copper:
            raise Ipc2581Error("no copper layers")
        self.step = _kid(cad, "Step")
        if self.step is None:
            raise Ipc2581Error("no <Step>")
        self.renames, self.ref_renames, self.idents = _renames(root)

    # -- helpers -------------------------------------------------------------
    def _shape(self, el: ET.Element, scale: float) -> _Prim:
        tag = _tag(el)
        if tag == "Circle":
            d = _f(el, "diameter") * scale
            return "circle", d, d, None
        if tag in ("RectCenter", "RectRound", "RectCham", "Oval"):
            shape = {"RectCenter": "rect", "RectRound": "roundrect", "RectCham": "chamfered", "Oval": "oval"}[tag]
            w, h, ratio = _f(el, "width"), _f(el, "height"), None
            if shape == "roundrect" and (radius := _corner_radius(el)) is not None and min(w, h) > 0:
                ratio = min(round(radius / min(w, h), 6), 0.5)
                if ratio <= 0:  # many exporters write rectangles so
                    shape, ratio = "rect", None
            return shape, w * scale, h * scale, ratio
        return "custom", 0.0, 0.0, None

    def xy(self, el: ET.Element, xa: str = "x", ya: str = "y") -> XY:
        try:
            return float(el.get(xa, 0.0)) * self.mm, -float(el.get(ya, 0.0)) * self.mm
        except ValueError:
            return _f(el, xa), _f(el, ya)  # names what is wrong

    def pt(self, el: ET.Element, xa: str = "x", ya: str = "y") -> Point:
        x, y = self.xy(el, xa, ya)
        return Point(x=x, y=y)

    def width(self, el: ET.Element) -> float:
        ref = _kid(el, "LineDescRef")
        if ref is not None:
            return self.widths.get(ref.get("id", ""), 0.0)
        desc = _kid(el, "LineDesc")
        return _f(desc, "lineWidth") * self.mm if desc is not None else 0.0

    def primitive(self, el: ET.Element) -> _Prim:
        ref = _kid(el, "StandardPrimitiveRef")
        if ref is not None:
            return self.shapes.get(ref.get("id", ""), ("custom", 0.0, 0.0, None))
        for child in el:
            if _tag(child) in ("Circle", "RectCenter", "RectRound", "RectCham", "Oval"):
                return self._shape(child, self.mm)
        return "custom", 0.0, 0.0, None

    def _shapes(self, ref: str, at: Point, xform: ET.Element | None) -> Iterator[tuple[list[XY], bool, float]]:
        """The shapes of a dictionary entry placed on the board: corners, whether filled, width of the pen (D-257).

        Turned first, then mirrored: only so do Allegro's oblong pads at 45 degrees lie on their tracks (D-260).
        """
        entry, scale = self.drawn.get(ref, (None, 1.0))
        turn = math.radians(_f(xform, "rotation")) if xform is not None else 0.0
        flip = -1.0 if xform is not None and (xform.get("mirror") or "").lower() == "true" else 1.0
        cos, sin = math.cos(turn), math.sin(turn)
        for el in entry.iter() if entry is not None else ():
            tag = _tag(el)
            if tag == "Polygon":
                k = scale / self.mm
                ring = [(x * k, y * k) for x, y in self._ring(el)]
            elif tag == "RectCham":
                ring = _chamfered(el, scale)
            elif tag in ("Circle", "RectCenter", "RectRound", "Oval"):
                kind, w, h, _ = self._shape(el, scale)
                r = min(w, h) / 2 if kind in ("circle", "oval") else (_corner_radius(el) or 0.0) * scale
                ring = _rounded(w, h, r)
            else:
                continue
            desc, fill = _kid(el, "LineDesc"), _kid(el, "FillDesc")
            hollow = fill is not None and (fill.get("fillProperty") or "").upper() in ("HOLLOW", "VOID")
            placed = [(at.x + flip * (x * cos + y * sin), at.y - x * sin + y * cos) for x, y in ring]
            yield placed, not hollow, _f(desc, "lineWidth") * scale if desc is not None else 0.0

    def net(self, name: str | None) -> str | None:
        if name is None or name.strip().lower() in _NO_NET:
            return None
        return self.renames.get(name, name)

    def arc(self, start: Point, end: Point, center: Point, cw_ipc: bool) -> Point:
        x, y = _arc_mid((start.x, start.y), (end.x, end.y), (center.x, center.y), cw_ipc)
        return Point(x=x, y=y)

    # -- sections ------------------------------------------------------------
    def layers(self) -> tuple[Layer, ...]:
        return tuple(Layer(name=n, kind=self.kinds[n], is_copper=True) for n in self.copper.values())

    def aliases(self) -> dict[str, str]:
        return {model: ipc for ipc, model in self.copper.items()}

    def stackup(self) -> tuple[Stackup | None, float | None]:
        stack = _kid(self.cad, "Stackup")
        if stack is None:
            return None, None
        specs: dict[str, tuple[float | None, float | None]] = {}
        ecad = _kid(self.root, "Ecad")
        for spec in _kids(ecad if ecad is not None else self.root, "CadHeader"):
            for s in _kids(spec, "Spec"):
                er = loss = None
                for d in _walk(s, "Dielectric"):
                    prop = _kid(d, "Property")
                    if prop is None:
                        continue
                    kind = (d.get("type") or "").upper()
                    if kind == "DIELECTRIC_CONSTANT":
                        er = _number(prop, "value")
                    elif kind == "LOSS_TANGENT":
                        loss = _number(prop, "value")
                specs[s.get("name", "")] = (er, loss)
        funcs = {la.get("name", ""): _function(la) for la in _kids(self.cad, "Layer")}
        rows: list[tuple[int, StackupLayer]] = []
        for n, item in enumerate(_walk(stack, "StackupLayer")):
            ref = item.get("layerOrGroupRef", "")
            func = funcs.get(ref, "")
            if func not in _COPPER and func not in _DIELECTRIC:
                continue
            spec = _kid(item, "SpecRef")
            er, loss = specs.get(spec.get("id", "") if spec is not None else "", (None, None))
            thick = _f(item, "thickness") * self.mm if item.get("thickness") else None
            copper = func in _COPPER
            rows.append(
                (
                    int(_f(item, "sequence", n)),
                    StackupLayer(
                        name=self.copper.get(ref, ref),
                        type="copper" if copper else _DIELECTRIC[func],
                        thickness=thick,
                        epsilon_r=None if copper else er,
                        loss_tangent=None if copper else loss,
                    ),
                )
            )
        rows.sort(key=lambda r: r[0])
        overall = _f(stack, "overallThickness") * self.mm if stack.get("overallThickness") else None
        return (Stackup(layers=tuple(r for _, r in rows)) if rows else None), overall

    def board(self) -> Board:
        assert self.step is not None
        segments: list[Segment] = []
        arcs: list[Arc] = []
        zones: list[Zone] = []
        drawings: list[Drawing] = []
        holes: list[_Hole] = []  # drill layer, pos, diameter, net, plating
        pad_feats: dict[tuple[str, str], list[_Feat]] = {}
        via_pads: dict[tuple[int, int], dict[str, float]] = {}
        net_order: dict[str, None] = {}  # as an ordered set

        def seen(net: str | None) -> None:
            if net is not None:
                net_order[net] = None

        back = self._back_specs()
        cuts: dict[tuple[int, int], dict[str, float]] = {}
        voids: dict[str, list[tuple[str | None, list[XY]]]] = {la: [] for la in self.negative}
        contacts: dict[str, set[str]] = {la: set() for la in self.negative}

        def etched(el: ET.Element, layer: str, net: str | None) -> None:
            """An item of a negative plane: a hole in the copper, or the contact of a pad of its net (phase-59/02)."""
            if _tag(el) == "Pad":
                loc = _kid(el, "Location")
                at = self.pt(loc) if loc is not None else Point(x=0, y=0)
                if _kid(el, "UserPrimitiveRef") is not None:  # thermal relief or full contact
                    contacts[layer].update({net} if net else ())
                    return
                _, w, h, _ = self.primitive(el)
                corners = _rounded(max(w, h), max(w, h), max(w, h) / 2) if w > 0 else ()
                voids[layer].append((net, [(at.x + x, at.y + y) for x, y in corners]))
            elif _tag(el) == "Contour" and _kid(el, "Cutout") is None and (poly := _kid(el, "Polygon")) is not None:
                voids[layer].append((None, self._ring(poly)))

        def pad(el: ET.Element, layer: str, net: str | None, is_via: bool) -> None:
            loc = _kid(el, "Location")
            pos = self.pt(loc) if loc is not None else Point(x=0, y=0)
            xf = _kid(el, "Xform")
            rot = _f(xf, "rotation") if xf is not None else 0.0
            if xf is not None and (xf.get("mirror") or "").lower() == "true":
                rot = -rot
            prim = self.primitive(el)
            std = _kid(el, "StandardPrimitiveRef")
            std = std if std is not None else _kid(el, "UserPrimitiveRef")
            pin = _kid(el, "PinRef")
            if net and prim[0] in ("custom", "chamfered") and std is not None and layer not in voids:
                raw = pin.get("componentRef", "") if pin is not None else None
                part = None if raw is None else self.ref_renames.get(raw, raw)
                rings = [ring for ring, _, _ in self._shapes(std.get("id", ""), pos, xf)]
                zones.extend(_area(net, layer, ring, pad=True, part=part) for ring in rings)
                pos = _on_copper(pos, rings)
            if pin is not None:
                key = (pin.get("componentRef", ""), pin.get("pin", ""))
                pad_feats.setdefault(key, []).append((layer, pos, prim, rot, net))
            elif is_via and layer not in voids:
                k = _key(pos.x, pos.y)
                there = via_pads.setdefault(k, {})
                there[layer] = max(there.get(layer, 0.0), prim[1], prim[2])

        for ln in _walk(self.step, "LogicalNet"):
            seen(self.net(ln.get("name")))
        for feature in _kids(self.step, "LayerFeature"):
            ref = feature.get("layerRef", "")
            layer = self.copper.get(ref)
            drill = ref in self.spans
            if layer is None and not drill:
                continue
            for st in _kids(feature, "Set"):
                net = self.net(st.get("net"))
                seen(net)
                teardrop = (st.get("geometryUsage") or "").upper() == "TEARDROP" or _fillet(st)
                is_via = (st.get("padUsage") or "").upper() == "VIA"
                for el in st.iter():
                    tag = el.tag
                    if tag not in _DRAWN:
                        continue
                    if drill and tag == "Hole":
                        plating = (el.get("platingStatus") or "PLATED").upper()
                        holes.append((ref, self.pt(el), _f(el, "diameter") * self.mm, net, plating))
                        if any(s.get("id") in back for s in _kids(el, "SpecRef")):
                            at = holes[-1][1]
                            named = (back.get(s.get("id", ""), ()) for s in _kids(el, "SpecRef"))
                            cuts[_key(at.x, at.y)] = {la: 0.0 for on in named for la in on}
                    elif layer is None:
                        continue
                    elif layer in voids:
                        etched(el, layer, net)
                        if tag == "Pad":
                            pad(el, layer, net, is_via)
                    elif tag == "Line":
                        s, e = self.pt(el, "startX", "startY"), self.pt(el, "endX", "endY")
                        segments.append(Segment(start=s, end=e, width=self.width(el), layer=layer, net=net))
                    elif tag == "Arc":
                        s, e = self.pt(el, "startX", "startY"), self.pt(el, "endX", "endY")
                        c = self.pt(el, "centerX", "centerY")
                        mid = self.arc(s, e, c, (el.get("clockwise") or "false").lower() == "true")
                        arcs.append(Arc(start=s, mid=mid, end=e, width=self.width(el), layer=layer, net=net))
                    elif tag == "Polyline":
                        self._polyline(el, layer, net, segments, arcs)
                    elif tag == "Contour":
                        poly = _kid(el, "Polygon")
                        if poly is not None:
                            rings = [self._ring(poly), *(self._ring(cut) for cut in _kids(el, "Cutout"))]
                            fill = Fill(layer=layer, xy=_one_contour(rings))
                            zones.append(
                                Zone(
                                    net=net,
                                    layers=(layer,),
                                    outline=self._outline(poly, rings[0]),
                                    fills=(fill,),
                                    teardrop=teardrop,
                                )
                            )
                    elif tag == "Features" and (user := _kid(el, "UserPrimitiveRef")) is not None:
                        loc = _kid(el, "Location")
                        at = self.pt(loc) if loc is not None else Point(x=0, y=0)
                        for ring, filled, pen in self._shapes(user.get("id", ""), at, _kid(el, "Xform")):
                            if not net:  # a logo, an antenna, a closed solder jumper (D-285)
                                drawings += _loose_shape(layer, ring, filled, pen)
                                continue
                            if filled:
                                zones.append(_area(net, layer, ring))
                            for a, b in pairwise([*ring, ring[0]]) if pen > 0 else ():
                                s, e = _points([a, b])
                                segments.append(Segment(start=s, end=e, width=pen, layer=layer, net=net))
                    elif tag == "Pad":
                        pad(el, layer, net, is_via)
        stacked: list[_Hole] = []
        for st in _kids(self.step, "PadStack"):  # Altium: a pad or via with its hole, all layers together
            net = self.net(st.get("net"))
            seen(net)
            hole = _kid(st, "LayerHole")
            plating = (hole.get("platingStatus") or "PLATED").upper() if hole is not None else ""
            if hole is not None:
                span = _kid(hole, "Span")
                ends = (span.get("fromLayer", ""), span.get("toLayer", "")) if span is not None else ("", "")
                ends = ends if {*ends} <= {*self.copper} else (next(iter(self.copper)), next(reversed(self.copper)))
                drill_layer = f"{ends[0]} - {ends[1]}"
                self.spans[drill_layer] = ends
                at = self.pt(hole)
                stacked.append((drill_layer, at, _f(hole, "diameter") * self.mm, net, plating))
            for el in _kids(st, "LayerPad"):
                layer = self.copper.get(el.get("layerRef", ""))
                if layer is not None:
                    pad(el, layer, net, plating == "VIA")
        told = {_key(h[1].x, h[1].y) for h in stacked}  # the drill layer names them again, without a net
        holes = [*stacked, *(h for h in holes if _key(h[1].x, h[1].y) not in told)]
        holes, bores = self._back_drills(holes, cuts)
        stackup, thickness = self.stackup()
        board = Board(
            version=0,
            generator=f"IPC-2581 rev {self.root.get('revision', '?')}",
            thickness=thickness,
            layers=self.layers(),
            layer_aliases=self.aliases(),
            file_axes=_axes(self.mm),
            marks_net_ties=False,
            stackup=stackup,
            nets=tuple(Net(name=n) for n in net_order),
            footprints=self._footprints(pad_feats, holes),
            segments=tuple(segments),
            arcs=tuple(arcs),
            vias=self._vias(holes, via_pads),
            zones=tuple(zones),
            drawings=tuple(drawings),
        )
        known = [la for la in self.negative if len(contacts[la]) == 1]
        frame = board.extent()
        if frame is not None:
            x0, y0, x1, y1 = frame[0] - BORDER_MM, frame[1] - BORDER_MM, frame[2] + BORDER_MM, frame[3] + BORDER_MM
            edge = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            for la in known:
                (net,) = contacts[la]
                fill = Fill(layer=la, xy=_one_contour([edge, *(ring for _, ring in voids[la])]))
                zones.append(Zone(net=net, layers=(la,), outline=_points(edge), fills=(fill,)))
        unknown = tuple(la for la in self.negative if la not in known)
        board = board.model_copy(update={"zones": tuple(zones), "unknown_planes": unknown})
        cut_vias = {i: b for i, v in enumerate(board.vias) if (b := bores.get(_key(v.position.x, v.position.y)))}
        cut_pads = {
            (f, p): b
            for f, part in enumerate(board.footprints if bores else ())
            for p, pad in enumerate(part.pads)
            if pad.drill and (b := bores.get(_key(pad.position.x, pad.position.y)))
        }
        return bored(board, cut_vias, cut_pads)

    def _outline(self, poly: ET.Element, ring: list[XY]) -> tuple[Point, ...]:
        """The corners alone; `ring`: those of `_ring`."""
        if poly.find("PolyStepCurve") is None:
            return _points(ring)
        pts: list[XY] = []
        for el in poly:
            if el.tag in ("PolyBegin", "PolyStepSegment", "PolyStepCurve"):
                pts.append(self.xy(el))
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        return _points(pts)

    def _ring(self, poly: ET.Element) -> list[XY]:
        """Corners of a closed polygon, curves in steps of CURVE_MM."""
        pts: list[XY] = []
        for el in poly:
            tag = el.tag
            if tag == "PolyStepCurve" and pts:
                end, centre = self.xy(el), self.xy(el, "centerX", "centerY")
                clockwise = (el.get("clockwise") or "false").lower() == "true"
                pts += _curve(pts[-1], _arc_mid(pts[-1], end, centre, clockwise), end, centre)
            elif tag in ("PolyBegin", "PolyStepSegment"):
                pts.append(self.xy(el))
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        return pts

    def _polyline(self, el: ET.Element, layer: str, net: str | None, segments: list[Segment], arcs: list[Arc]) -> None:
        width = self.width(el)
        prev: Point | None = None
        for step in el:
            tag = step.tag
            if tag == "PolyBegin":
                prev = self.pt(step)
            elif tag == "PolyStepSegment" and prev is not None:
                cur = self.pt(step)
                segments.append(Segment(start=prev, end=cur, width=width, layer=layer, net=net))
                prev = cur
            elif tag == "PolyStepCurve" and prev is not None:
                cur = self.pt(step)
                c = self.pt(step, "centerX", "centerY")
                mid = self.arc(prev, cur, c, (step.get("clockwise") or "false").lower() == "true")
                arcs.append(Arc(start=prev, mid=mid, end=cur, width=width, layer=layer, net=net))
                prev = cur

    def _pad(
        self,
        pads: list[Pad],
        ref: str,
        pin: str,
        feats: list[_Feat],
        order: list[str],
        holes: dict[tuple[int, int], _Hole],
        net_hint: str | None,
    ) -> None:
        layers = tuple(sorted({f[0] for f in feats}, key=order.index))
        feats = [f for f in feats if f[0] not in self.negative] or feats  # there the shape is that of the hole
        _, pos, own, rot, net = feats[0]
        shape, w, h, corner = own
        hole = holes.get(_key(pos.x, pos.y))
        by_layer: dict[str, list[_Prim]] = {}
        turns: dict[str, set[float]] = {}
        for f in feats:
            by_layer.setdefault(f[0], []).append(f[2])
            turns.setdefault(f[0], set()).add(f[3])
        rings: list[tuple[str, float]] = []
        drill: float = hole[2] if hole is not None else 0.0
        stack: list[tuple[str, PadShape]] = []
        for la in layers:
            prims = by_layer.get(la, [])
            if not prims or own in prims:
                continue
            if all(p[0] == "circle" for p in prims):  # another pad here
                rings.append((la, max(p[1] for p in prims)))
            elif len(set(prims)) == 1 and len(turns[la]) == 1:
                kind, x, y, ratio = prims[0]
                angle, size = _turned(x, y, next(iter(turns[la])))
                stack.append((la, PadShape(shape=kind, size=size, angle=angle, corner_ratio=ratio)))
            elif drill > 0:  # several shapes: taken as its hole
                rings.append((la, drill))
        angle, size = _turned(w, h, rot)
        pads.append(
            Pad(
                refdes=ref,
                pin=pin,
                net=net if net is not None else net_hint,
                position=pos,
                layers=layers,
                kind="thru_hole" if hole is not None and hole[4] == "PLATED" else "smd",
                shape=shape,
                size=size,
                drill=hole[2] if hole is not None else None,
                angle=angle,
                corner_ratio=corner,
                rings=tuple(rings),
                stack=tuple(stack),
            )
        )

    def _footprints(
        self,
        pad_feats: dict[tuple[str, str], list[_Feat]],
        holes: list[_Hole],
    ) -> tuple[Footprint, ...]:
        assert self.step is not None
        values = self._bom_values()
        pin_nets: dict[tuple[str, str], str] = {}
        for ln in _walk(self.step, "LogicalNet"):
            net = self.net(ln.get("name"))
            for pr in _kids(ln, "PinRef"):
                if net is not None:
                    pin_nets[(pr.get("componentRef", ""), pr.get("pin", ""))] = net
        order = list(self.copper.values())
        plain: dict[tuple[int, int], _Hole] = {}
        for h in holes:
            if h[4] != "VIA":
                plain.setdefault(_key(h[1].x, h[1].y), h)
        pads_of: dict[str, list[tuple[str, list[_Feat]]]] = {}
        for (cref, pin), feats in pad_feats.items():
            pads_of.setdefault(cref, []).append((pin, feats))
        out: list[Footprint] = []
        for comp in _kids(self.step, "Component"):
            raw = comp.get("refDes", "")
            ref = self.ref_renames.get(raw, raw)
            loc = _kid(comp, "Location")
            xf = _kid(comp, "Xform")
            pads: list[Pad] = []
            own = sorted(pads_of.get(raw, []), key=lambda p: p[0])
            pins = {pin for pin, _ in own}
            for raw_pin, all_feats in own:
                m = _SUFFIX.fullmatch(raw_pin)  # pin C1 beside refdes C1 is written C1_1 (D-056)
                pin = m.group(1) if m and m.group(1) not in pins and m.group(1) in self.idents else raw_pin
                by_pos: dict[tuple[int, int], list[_Feat]] = {}
                for f in all_feats:  # several pads may share one pin number (shield, thermal)
                    by_pos.setdefault(_key(f[1].x, f[1].y), []).append(f)
                for _, feats in sorted(by_pos.items()):
                    self._pad(pads, ref, pin, feats, order, plain, net_hint=pin_nets.get((raw, raw_pin)))
            out.append(
                Footprint(
                    refdes=ref,
                    lib_id=comp.get("packageRef", ""),
                    position=self.pt(loc) if loc is not None else Point(x=0, y=0),
                    rotation=_f(xf, "rotation") if xf is not None else 0.0,
                    layer=self.copper.get(comp.get("layerRef", ""), "F.Cu"),
                    pads=tuple(pads),
                    value=values.get(ref, ""),
                )
            )
        return tuple(out)

    def _bom_values(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for item in _walk(self.root, "BomItem"):
            value = ""
            for t in _walk(item, "Textual"):
                if (t.get("textualCharacteristicName") or "").upper() == "VALUE":
                    value = t.get("textualCharacteristicValue", "")
            for rd in _kids(item, "RefDes"):
                if value:
                    out[rd.get("name", "")] = value
        return out

    def _back_specs(self) -> dict[str, tuple[str, ...]]:
        """Spec name -> copper layers that its back drill cuts: from its first layer up to the one it must not cut."""
        order = list(self.copper.values())
        out: dict[str, tuple[str, ...]] = {}
        for spec in _walk(self.root, "Spec"):
            named: dict[str, str] = {}
            for b in _kids(spec, "Backdrill"):
                for prop in _kids(b, "Property"):
                    if la := self.copper.get(prop.get("layerOrGroupRef", "")):
                        named[(b.get("type") or "").upper()] = la
            if {"START_LAYER", "MUST_NOT_CUT_LAYER"} <= named.keys():
                a, b = order.index(named["START_LAYER"]), order.index(named["MUST_NOT_CUT_LAYER"])
                out[spec.get("name", "")] = tuple(order[a:b] if a <= b else order[b + 1 : a + 1])
        return out

    def _back_drills(
        self, holes: list[_Hole], cuts: dict[tuple[int, int], dict[str, float]]
    ) -> tuple[list[_Hole], dict[tuple[int, int], dict[str, float]]]:
        """The holes without the back drills, and by place layer -> diameter of what cuts the barrel there: `cuts`,
        from specs, and wider unplated holes over a part of the board at the place of a plated one."""
        order = list(self.copper.values())
        plated = {_key(h[1].x, h[1].y): h[2] for h in holes if h[4] != "NONPLATED"}
        out = {k: dict(v) for k, v in cuts.items() if v and k in plated}
        rest: list[_Hole] = []
        for h in holes:
            at = _key(h[1].x, h[1].y)
            ends = [self.copper.get(n, n) for n in self.spans[h[0]]]
            if h[4] != "NONPLATED" or h[2] <= plated.get(at, math.inf) or not {*ends} <= {*order}:
                rest.append(h)
                continue
            a, b = sorted(order.index(e) for e in ends)
            if b - a + 1 == len(order):
                rest.append(h)
                continue
            there = out.setdefault(at, {})
            for la in order[a : b + 1]:
                there[la] = max(h[2], there.get(la, 0.0))
        return rest, out

    def _vias(self, holes: list[_Hole], via_pads: dict[tuple[int, int], dict[str, float]]) -> tuple[Via, ...]:
        order = list(self.copper.values())
        out: list[Via] = []
        for drill_layer, pos, dia, net, plating in holes:
            if plating != "VIA":
                continue
            a, b = (self.copper.get(n, n) for n in self.spans[drill_layer])
            if a in order and b in order and order.index(a) > order.index(b):
                a, b = b, a
            outer = {a, b} & {order[0], order[-1]}
            kind = "through" if {a, b} == {order[0], order[-1]} else "blind" if outer else "buried"
            there = via_pads.get(_key(pos.x, pos.y), {})
            size = max(there.values(), default=dia)
            span = order[order.index(a) : order.index(b) + 1] if a in order and b in order else []
            on = [la for la in span if la not in self.negative]
            same = not there or all(abs(there.get(la, 0.0) - size) < 1e-6 for la in on)
            rings = () if same else tuple((la, there[la]) for la in on if la in there)
            out.append(Via(position=pos, size=size, drill=dia, layers=(a, b), via_type=kind, net=net, rings=rings))
        return tuple(out)
