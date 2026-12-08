# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""IPC-2581 (rev B/C) reader: the same board model as the KiCad reader (D-047).

Our own reader on stdlib ``xml.etree``. Conventions of the board model are kept:
- lengths in mm (CadHeader / dictionary ``units``: MILLIMETER, MICRON or INCH);
- y points down as in KiCad (IPC-2581 y points up, so y is negated);
- copper layers are renamed by stack order to F.Cu, In1.Cu, ..., B.Cu (the IPC names are
  kept in ``Board.layer_aliases``), so constraints written for KiCad names apply unchanged.
Copper polygons become zones; their outline is the exported (usually filled) contour.
Not read: net classes, pin functions, die lengths (not in the format), silkscreen, outline.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path

from skewgate.board.model import (
    Arc,
    Board,
    Footprint,
    Layer,
    Net,
    Pad,
    Point,
    Segment,
    Stackup,
    StackupLayer,
    Via,
    Zone,
)

_UNITS = {"MILLIMETER": 1.0, "MICRON": 0.001, "INCH": 25.4, "MILS": 0.0254}
_COPPER = {"CONDUCTOR": "signal", "SIGNAL": "signal", "PLANE": "power", "MIXED": "mixed", "CONDFILM": "signal"}
_DIELECTRIC = {"DIELCORE": "core", "DIELPREG": "prepreg", "DIELBASE": "core", "DIELADHV": "prepreg"}
_SUFFIX = re.compile(r"(.+)_(\d+)")
_NO_NET = {"", "no net", "no_net", "$none$"}
_KEY = 1e-4  # mm; positions are matched on this grid


class Ipc2581Error(ValueError):
    """The file is not an IPC-2581 board we can read."""


def _tag(el: ET.Element) -> str:
    return el.tag.rsplit("}", 1)[-1]


def _kids(el: ET.Element, name: str) -> Iterator[ET.Element]:
    return (c for c in el if _tag(c) == name)


def _kid(el: ET.Element | None, name: str) -> ET.Element | None:
    return next(_kids(el, name), None) if el is not None else None


def _walk(el: ET.Element, name: str) -> Iterator[ET.Element]:
    return (c for c in el.iter() if _tag(c) == name)


def _f(el: ET.Element, attr: str, default: float = 0.0) -> float:
    raw = el.get(attr)
    try:
        return float(raw) if raw is not None else default
    except ValueError as exc:
        raise Ipc2581Error(f"<{_tag(el)}> {attr}={raw!r} is not a number") from exc


def _units(el: ET.Element | None, default: float) -> float:
    raw = el.get("units") if el is not None else None
    if raw is None:
        return default
    if raw.upper() not in _UNITS:
        raise Ipc2581Error(f"unknown units {raw!r}")
    return _UNITS[raw.upper()]


def _key(x: float, y: float) -> tuple[int, int]:
    return round(x / _KEY), round(y / _KEY)


def _net_renames(root: ET.Element) -> dict[str, str]:
    """Undo exporter suffixes: KiCad 9 writes net GND as GND_2 when a layer or spec is named GND.

    IPC-2581 names share one namespace, so a net whose name collides with another element gets
    ``_<n>`` appended. A net ``X_<n>`` maps back to ``X`` only when no net is named ``X`` and
    some non-net element is (D-056).
    """
    nets: set[str] = set()
    for el in root.iter():
        tag = _tag(el)
        if tag == "Set" and el.get("net") is not None:
            nets.add(el.get("net", ""))
        elif tag == "LogicalNet" and el.get("name") is not None:
            nets.add(el.get("name", ""))
    others = {el.get("name", "") for el in root.iter() if _tag(el) != "LogicalNet"} - nets
    out: dict[str, str] = {}
    for n in sorted(nets):
        m = _SUFFIX.fullmatch(n)
        if m and m.group(1) in others and m.group(1) not in nets:
            out[n] = m.group(1)
    if len(set(out.values())) != len(out):  # two candidates for one name: keep exporter names
        return {}
    return out


def is_ipc2581(text: str) -> bool:
    head = text.lstrip()[:2000]
    return head.startswith("<") and "IPC-2581" in head


def load_ipc2581(path: str | Path) -> Board:
    path = Path(path)
    try:
        root = ET.fromstring(path.read_text(encoding="utf-8"))
    except ET.ParseError as exc:
        raise Ipc2581Error(f"{path}: not valid XML: {exc}") from exc
    if _tag(root) != "IPC-2581":
        raise Ipc2581Error(f"{path}: not an IPC-2581 file (root <{_tag(root)}>)")
    board = _Reader(root).board()
    return board.model_copy(update={"source": str(path)})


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
        self.shapes: dict[str, tuple[str, float, float]] = {}
        self.widths: dict[str, float] = {}
        for dic in _kids(content, "DictionaryStandard") if content is not None else ():
            scale = _units(dic, self.mm)
            for entry in _kids(dic, "EntryStandard"):
                shape = next(iter(entry), None)
                if shape is not None:
                    self.shapes[entry.get("id", "")] = self._shape(shape, scale)
        for dic in _kids(content, "DictionaryLineDesc") if content is not None else ():
            scale = _units(dic, self.mm)
            for entry in _kids(dic, "EntryLineDesc"):
                desc = _kid(entry, "LineDesc")
                if desc is not None:
                    self.widths[entry.get("id", "")] = _f(desc, "lineWidth") * scale
        self.copper: dict[str, str] = {}  # IPC layer name -> model name
        self.kinds: dict[str, str] = {}
        self.spans: dict[str, tuple[str, str]] = {}  # drill layer -> (from, to) IPC names
        conductors: list[ET.Element] = []
        for layer in _kids(cad, "Layer"):
            func = (layer.get("layerFunction") or "").upper()
            if func in _COPPER:
                conductors.append(layer)
            elif func == "DRILL":
                span = _kid(layer, "Span")
                if span is not None:
                    self.spans[layer.get("name", "")] = (span.get("fromLayer", ""), span.get("toLayer", ""))
        for i, layer in enumerate(conductors):
            name = "F.Cu" if i == 0 else "B.Cu" if i == len(conductors) - 1 else f"In{i}.Cu"
            self.copper[layer.get("name", "")] = name
            self.kinds[name] = _COPPER[(layer.get("layerFunction") or "").upper()]
        if not self.copper:
            raise Ipc2581Error("no copper layers")
        self.step = _kid(cad, "Step")
        if self.step is None:
            raise Ipc2581Error("no <Step>")
        self.renames = _net_renames(root)

    # -- helpers -------------------------------------------------------------
    def _shape(self, el: ET.Element, scale: float) -> tuple[str, float, float]:
        tag = _tag(el)
        if tag == "Circle":
            d = _f(el, "diameter") * scale
            return "circle", d, d
        if tag in ("RectCenter", "RectRound", "RectCham", "Oval"):
            shape = {"RectCenter": "rect", "RectRound": "roundrect", "RectCham": "chamfered", "Oval": "oval"}[tag]
            return shape, _f(el, "width") * scale, _f(el, "height") * scale
        return "custom", 0.0, 0.0

    def pt(self, el: ET.Element, xa: str = "x", ya: str = "y") -> Point:
        return Point(x=_f(el, xa) * self.mm, y=-_f(el, ya) * self.mm)

    def width(self, el: ET.Element) -> float:
        ref = _kid(el, "LineDescRef")
        if ref is not None:
            return self.widths.get(ref.get("id", ""), 0.0)
        desc = _kid(el, "LineDesc")
        return _f(desc, "lineWidth") * self.mm if desc is not None else 0.0

    def primitive(self, el: ET.Element) -> tuple[str, float, float]:
        ref = _kid(el, "StandardPrimitiveRef")
        if ref is not None:
            return self.shapes.get(ref.get("id", ""), ("custom", 0.0, 0.0))
        for child in el:
            if _tag(child) in ("Circle", "RectCenter", "RectRound", "RectCham", "Oval"):
                return self._shape(child, self.mm)
        return "custom", 0.0, 0.0

    def net(self, name: str | None) -> str | None:
        if name is None or name.strip().lower() in _NO_NET:
            return None
        return self.renames.get(name, name)

    def arc(self, start: Point, end: Point, center: Point, cw_ipc: bool) -> Point:
        """Mid point of an arc in model coordinates; the y flip turns IPC clockwise into
        counter-clockwise by angle in the model frame."""
        a0 = math.atan2(start.y - center.y, start.x - center.x)
        a1 = math.atan2(end.y - center.y, end.x - center.x)
        r = math.dist((start.x, start.y), (center.x, center.y))
        # model frame (y down): IPC clockwise means increasing angle
        sweep = (a1 - a0) % (2 * math.pi) if cw_ipc else -((a0 - a1) % (2 * math.pi))
        if sweep == 0:
            sweep = 2 * math.pi if cw_ipc else -2 * math.pi
        am = a0 + sweep / 2
        return Point(x=center.x + r * math.cos(am), y=center.y + r * math.sin(am))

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
                        er = _f(prop, "value")
                    elif kind == "LOSS_TANGENT":
                        loss = _f(prop, "value")
                specs[s.get("name", "")] = (er, loss)
        funcs = {la.get("name", ""): (la.get("layerFunction") or "").upper() for la in _kids(self.cad, "Layer")}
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
        holes: list[tuple[str, Point, float, str | None, str]] = []  # drill layer, pos, diameter, net, plating
        pad_feats: dict[tuple[str, str], list[tuple[str, Point, tuple[str, float, float], float, str | None]]] = {}
        via_pads: dict[tuple[int, int], float] = {}
        net_order: list[str] = []

        def seen(net: str | None) -> None:
            if net is not None and net not in net_order:
                net_order.append(net)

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
                is_via = (st.get("padUsage") or "").upper() == "VIA"
                for el in st.iter():
                    tag = _tag(el)
                    if drill and tag == "Hole":
                        plating = (el.get("platingStatus") or "PLATED").upper()
                        holes.append((ref, self.pt(el), _f(el, "diameter") * self.mm, net, plating))
                    elif layer is None:
                        continue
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
                            zones.append(Zone(net=net, layers=(layer,), outline=self._outline(poly)))
                    elif tag == "Pad":
                        loc = _kid(el, "Location")
                        pos = self.pt(loc) if loc is not None else Point(x=0, y=0)
                        xf = _kid(el, "Xform")
                        rot = _f(xf, "rotation") if xf is not None else 0.0
                        prim = self.primitive(el)
                        pin = _kid(el, "PinRef")
                        if pin is not None:
                            key = (pin.get("componentRef", ""), pin.get("pin", ""))
                            pad_feats.setdefault(key, []).append((layer, pos, prim, rot, net))
                        elif is_via:
                            k = _key(pos.x, pos.y)
                            via_pads[k] = max(via_pads.get(k, 0.0), prim[1], prim[2])
        stackup, thickness = self.stackup()
        return Board(
            version=0,
            generator=f"IPC-2581 rev {self.root.get('revision', '?')}",
            thickness=thickness,
            layers=self.layers(),
            layer_aliases=self.aliases(),
            stackup=stackup,
            nets=tuple(Net(name=n) for n in net_order),
            footprints=self._footprints(pad_feats, holes),
            segments=tuple(segments),
            arcs=tuple(arcs),
            vias=self._vias(holes, via_pads),
            zones=tuple(zones),
        )

    def _outline(self, poly: ET.Element) -> tuple[Point, ...]:
        pts: list[Point] = []
        for el in poly:
            if _tag(el) in ("PolyBegin", "PolyStepSegment", "PolyStepCurve"):
                pts.append(self.pt(el))
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        return tuple(pts)

    def _polyline(self, el: ET.Element, layer: str, net: str | None, segments: list[Segment], arcs: list[Arc]) -> None:
        width = self.width(el)
        prev: Point | None = None
        for step in el:
            tag = _tag(step)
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

    def _hole_at(
        self, holes: list[tuple[str, Point, float, str | None, str]], pos: Point, vias: bool
    ) -> tuple[str, Point, float, str | None, str] | None:
        k = _key(pos.x, pos.y)
        for h in holes:
            if (h[4] == "VIA") == vias and _key(h[1].x, h[1].y) == k:
                return h
        return None

    def _footprints(
        self,
        pad_feats: dict[tuple[str, str], list[tuple[str, Point, tuple[str, float, float], float, str | None]]],
        holes: list[tuple[str, Point, float, str | None, str]],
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
        out: list[Footprint] = []
        for comp in _kids(self.step, "Component"):
            ref = comp.get("refDes", "")
            loc = _kid(comp, "Location")
            xf = _kid(comp, "Xform")
            pads: list[Pad] = []
            for (cref, pin), feats in sorted(pad_feats.items()):
                if cref != ref:
                    continue
                layers = tuple(sorted({f[0] for f in feats}, key=order.index))
                _, pos, (shape, w, h), rot, net = feats[0]
                if round(rot) % 180 == 90:
                    w, h = h, w
                hole = self._hole_at(holes, pos, vias=False)
                pads.append(
                    Pad(
                        refdes=ref,
                        pin=pin,
                        net=net if net is not None else pin_nets.get((ref, pin)),
                        position=pos,
                        layers=layers,
                        kind="thru_hole" if hole is not None and hole[4] == "PLATED" else "smd",
                        shape=shape,
                        size=(w, h),
                        drill=hole[2] if hole is not None else None,
                    )
                )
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

    def _vias(
        self, holes: list[tuple[str, Point, float, str | None, str]], via_pads: dict[tuple[int, int], float]
    ) -> tuple[Via, ...]:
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
            size = via_pads.get(_key(pos.x, pos.y), dia)
            out.append(Via(position=pos, size=size, drill=dia, layers=(a, b), via_type=kind, net=net))
        return tuple(out)
