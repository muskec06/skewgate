# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Read a KiCad ``.kicad_pcb`` (and its ``.kicad_pro`` net classes) into a Board."""

from __future__ import annotations

import fnmatch
import gc
import json
import math
import re
from pathlib import Path
from typing import Any, cast

from skewgate.board.adopt import with_nets
from skewgate.board.graphics import back_drills, copper_graphics, drawn_pad, pad_zones, part_graphics, unread
from skewgate.board.ipc2581 import Ipc2581Error, is_ipc2581, load_ipc2581
from skewgate.board.model import (
    Arc,
    Board,
    Drawing,
    Fill,
    Footprint,
    Layer,
    Net,
    NetClass,
    Pad,
    PadShape,
    Point,
    Segment,
    Stackup,
    StackupLayer,
    Via,
    Zone,
)
from skewgate.board.rings import bored, with_rings
from skewgate.board.sexpr import Node, SExprError, atoms, child, children, number, parse, value

# KiCad 6 (20211014) is the oldest layout we read; KiCad 7-10 share it (D-017, D-045, D-059).
MIN_VERSION = 20211014
CLASS_PRIORITY_VERSION = 4  # net_settings version from which net classes carry a priority
_COPPER_KINDS = {"signal", "power", "mixed", "jumper"}
# A line, arc, rectangle, circle or polygon on one layer that is no copper: silkscreen, courtyard, outline. Nothing
# reads them, and a board can have 270,000. In a string the quotes are escaped, so no text is taken for one.
_LEAF = r'\((?!layer)[^()"]*+(?:"[^"\\]*+")?+\)'
_PARTS = rf'(?:\s*+(?:\((?:stroke|pts)(?:\s*+\([^()"]*+\))*+\s*+\)|{_LEAF}))*+'
_OFF_COPPER = re.compile(
    rf"\((?:fp|gr)_(?:line|arc|rect|circle|poly)(?:\s++locked)?+{_PARTS}\s*+"
    rf'\(layer\s++"[^"\\]*+(?<!\.Cu)"\){_PARTS}\s*+\)'
)
_INNER = re.compile(r"^In(\d+)\.Cu$")


def _via_kind(keyword: str, span: tuple[str, str]) -> str:
    """Via kind from the file keyword and the span (phase-12/01). No keyword is a through via
    (KiCad drills it through the board); files up to version 20241229 (KiCad 9) write blind and
    buried vias with one keyword, so a "blind" via with no outer end is buried and one from F.Cu to
    B.Cu is through, as the IPC-2581 reader derives them; micro stays micro."""
    if keyword in ("through", "micro", "buried"):
        return keyword
    outer = {"F.Cu", "B.Cu"} & set(span)
    return "through" if len(outer) == 2 else "blind" if outer else "buried"


class BoardFormatError(ValueError):
    """The file is not a supported KiCad board."""


def load_board(path: str | Path) -> Board:
    """Parse ``path`` into a Board: a KiCad .kicad_pcb (net classes from a sibling
    ``.kicad_pro``) or an IPC-2581 XML file, picked by content (D-047).

    A file becomes a million small objects without cycles; Python's cycle search over them took up to half of the time
    (phase-60/01), so it rests meanwhile."""
    resting = gc.isenabled()
    gc.disable()
    try:
        return _load(Path(path))
    finally:
        if resting:
            gc.enable()


def _load(path: Path) -> Board:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise BoardFormatError(f"{path}: cannot read: {exc}") from exc
    if is_ipc2581(text):
        try:
            return load_ipc2581(path, text)
        except Ipc2581Error as exc:
            raise BoardFormatError(str(exc)) from exc
    try:
        root = parse(_OFF_COPPER.sub("", text))
    except SExprError as exc:
        raise BoardFormatError(f"{path}: not a valid s-expression file: {exc}") from exc
    if root[:1] != ["kicad_pcb"]:
        raise BoardFormatError(f"{path}: not a KiCad board (no 'kicad_pcb' header)")
    raw_version = value(root, "version")
    if raw_version is None or not raw_version.isdigit():
        raise BoardFormatError(f"{path}: missing or invalid file version")
    version = int(raw_version)
    if version < MIN_VERSION:
        raise BoardFormatError(
            f"{path}: file version {version} is older than {MIN_VERSION} (KiCad 6); run "
            "`kicad-cli pcb upgrade <copy of the board>` (KiCad 10), or open the project in KiCad 10 and save the "
            "board, which keeps its design rules too"
        )
    board = _Reader(root, version, _read_project(path.with_suffix(".kicad_pro"))).board()
    if not board.copper_layers:
        raise BoardFormatError(f"{path}: no copper layers: an empty board file")
    return board.model_copy(update={"source": str(path)})


def _offset(drill: list[Node] | None, turn: float) -> tuple[float, float]:
    """The shift of a pad's copper from its hole, turned with the pad."""
    x, y = ([float(v) for v in atoms(child(drill or [], "offset") or [])] + [0.0, 0.0])[:2]
    cos, sin = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return (x * cos + y * sin, y * cos - x * sin) if x or y else (0.0, 0.0)


def _per_layer(node: list[Node], copper: tuple[str, ...]) -> dict[str, list[Node]]:
    """Layer -> what the padstack of a via or pad says about its copper there; no word about a layer: as on the front
    (seen in the Gerber files that kicad-cli 10 writes, D-283)."""
    stack = child(node, "padstack")
    if stack is None:
        return {}
    named = {atoms(la)[0]: la for la in children(stack, "layer")}
    if value(stack, "mode") == "custom":
        return {la: named[la] for la in copper if la in named}
    inner = named.get("Inner")
    out = dict.fromkeys(copper[1:-1], inner) | {copper[-1]: named.get("B.Cu", inner)}
    return {la: found for la, found in out.items() if found is not None}


def _pad_shape(node: list[Node], turn: float) -> PadShape:
    size = [float(v) for v in atoms(child(node, "size") or ["size", "0"])]
    shape = value(node, "shape") or "circle"
    return PadShape(
        shape=shape,
        size=(size[0], size[-1]),
        angle=turn,
        offset=_offset(node, turn),
        corner_ratio=_corner_ratio(node, shape),
        chamfers=_chamfers(node, min(size)),
    )


def _sure_layers(node: list[Node], ends: tuple[str, str]) -> frozenset[str] | None:
    """Of a via or pad whose unused layers are removed: the layers where it has copper by the file; None for others."""

    def on(name: str) -> bool:
        return child(node, name) is not None and value(node, name) != "no"

    if not on("remove_unused_layers"):
        return None
    return frozenset(atoms(child(node, "zone_layer_connections") or [])) | frozenset(
        ends if on("keep_end_layers") else ()
    )


def _pt(node: list[Node] | None) -> Point:
    if node is None:
        raise BoardFormatError("missing coordinate")
    args = atoms(node)
    return Point(x=float(args[0]), y=float(args[1]))


def _fill(node: list[Node]) -> Fill:
    pts = child(node, "pts") or []
    xy = tuple([float(v) for p in pts if isinstance(p, list) and p[0] == "xy" for v in p[1:3] if isinstance(v, str)])
    return Fill(layer=value(node, "layer") or "", xy=xy)


def _copper_order(name: str) -> int:
    if name == "F.Cu":
        return 0
    if name == "B.Cu":
        return 10_000
    m = _INNER.match(name)
    return int(m.group(1)) if m else 5_000


def _plies(layer: list[Node]) -> list[list[Node]]:
    """The sheets of one stackup layer: KiCad writes a dielectric of several sheets as one layer, the values of each
    further sheet after the word `addsublayer` (D-253)."""
    out: list[list[Node]] = [["layer"]]
    for item in layer[1:]:
        if item == "addsublayer":
            out.append(["layer"])
        else:
            out[-1].append(item)
    return out


class _Reader:
    def __init__(self, root: list[Node], version: int, project: dict[str, Any]) -> None:
        self.root = root
        self.version = version
        self.project = project
        self.codes: dict[str, str] = {}
        for node in children(root, "net"):
            args = atoms(node)
            if len(args) >= 2:
                self.codes[args[0]] = args[1]
        # one filled zone: the file was saved with fills, a zone without any holds no copper (D-203)
        self.pad_copper: list[Zone] = []  # shapes of custom pads, collected with the footprints
        self.drawings: list[Drawing] = []  # copper without a net
        self.trimmed_vias: dict[int, frozenset[str]] = {}  # copper only where something joins them -> sure layers
        self.trimmed_pads: dict[tuple[int, int], frozenset[str]] = {}
        self.bored_vias: dict[int, dict[str, float]] = {}  # layers that a back drill cuts -> its diameter
        self.bored_pads: dict[tuple[int, int], dict[str, float]] = {}
        self.filled = any(child(z, "filled_polygon") for z in children(root, "zone"))
        self.layers = self._layers()
        self.copper = tuple(layer.name for layer in self.layers if layer.is_copper)

    # -- helpers -------------------------------------------------------------
    def net_of(self, node: list[Node]) -> str | None:
        """Resolve ``(net 3)``, ``(net 3 "name")`` or ``(net "name")`` to a name."""
        found = child(node, "net")
        if found is None:
            return None
        args = atoms(found)
        if not args:
            return None
        name = args[1] if len(args) >= 2 else self.codes.get(args[0], args[0])
        return name or None

    def expand(self, names: list[str]) -> tuple[str, ...]:
        out: list[str] = []
        for name in names:
            if name in ("*.Cu", "F&B.Cu"):
                picked = self.copper if name == "*.Cu" else ("F.Cu", "B.Cu")
                out.extend(n for n in picked if n not in out)
            elif name not in out:
                out.append(name)
        return tuple(out)

    # -- sections ------------------------------------------------------------
    def _layers(self) -> tuple[Layer, ...]:
        table = child(self.root, "layers")
        result: list[Layer] = []
        for item in table[1:] if table else []:
            if not isinstance(item, list):
                continue
            args = [a for a in item if isinstance(a, str)]  # (ordinal "name" kind ["user name"])
            if len(args) < 3:
                continue
            name, kind = args[1], args[2]
            result.append(Layer(name=name, kind=kind, is_copper=kind in _COPPER_KINDS and name.endswith(".Cu")))
        copper = sorted((la for la in result if la.is_copper), key=lambda la: _copper_order(la.name))
        return tuple(copper) + tuple(la for la in result if not la.is_copper)

    def _stackup(self) -> Stackup | None:
        setup = child(self.root, "setup")
        stack = child(setup, "stackup") if setup else None
        if stack is None:
            return None
        layers: list[StackupLayer] = []
        for item in children(stack, "layer"):
            args = atoms(item)
            name, kind = args[0] if args else "", value(item, "type") or ""
            for n, ply in enumerate(_plies(item), 1):
                layers.append(
                    StackupLayer(
                        name=name if n == 1 else f"{name} ({n})",
                        type=kind,
                        thickness=number(ply, "thickness"),
                        material=value(ply, "material"),
                        epsilon_r=number(ply, "epsilon_r"),
                        loss_tangent=number(ply, "loss_tangent"),
                    )
                )
        return Stackup(layers=tuple(layers))

    def _nets(self) -> tuple[Net, ...]:
        names: list[str] = [n for n in self.codes.values() if n]
        if not names:  # newer files may only name nets on items
            seen: set[str] = set()
            for node in self.root[1:]:
                if isinstance(node, list):
                    for item in [node, *children(node, "pad")]:
                        net = self.net_of(item)
                        if net and net not in seen:
                            seen.add(net)
                            names.append(net)
        ranks = _class_ranks(_settings(self.project))
        return tuple(Net(name=n, netclass=_assign_class(n, self.project, ranks)) for n in names)

    def _footprint(self, node: list[Node], number_of_part: int) -> Footprint:
        args = atoms(node)
        at = atoms(child(node, "at") or ["at", "0", "0"])
        ox, oy = float(at[0]), float(at[1])
        rot = float(at[2]) if len(at) > 2 else 0.0
        refdes, fp_value = "", ""
        for prop in children(node, "property"):
            p = atoms(prop)
            if len(p) >= 2 and p[0] == "Reference":
                refdes = p[1]
            elif len(p) >= 2 and p[0] == "Value":
                fp_value = p[1]
        for text in children(node, "fp_text"):
            t = atoms(text)
            if not refdes and len(t) >= 2 and t[0] == "reference":
                refdes = t[1]
            elif not fp_value and len(t) >= 2 and t[0] == "value":
                fp_value = t[1]
        cos, sin = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        pads: list[Pad] = []
        for pad in children(node, "pad"):
            pa = atoms(pad)
            local = atoms(child(pad, "at") or ["at", "0", "0"])
            lx, ly = float(local[0]), float(local[1])
            size = atoms(child(pad, "size") or ["size", "0", "0"])
            drill_node = child(pad, "drill")
            drill_args = [a for a in atoms(drill_node) if a != "oval"] if drill_node else []
            turn = float(local[2]) if len(local) > 2 else 0.0  # the file has it with the footprint's added
            sure = _sure_layers(pad, (self.copper[0], self.copper[-1])) if drill_args else None
            if sure is not None:
                self.trimmed_pads[(number_of_part, len(pads))] = sure
            if bores := back_drills(pad, self.copper)[0]:
                self.bored_pads[(number_of_part, len(pads))] = bores
            layers = self.expand(atoms(child(pad, "layers") or ["layers"]))
            own = {la: n for la, n in _per_layer(pad, self.copper).items() if la in layers}
            shapes = {la: _pad_shape(n, turn) for la, n in own.items()}
            plain = {la for la, s in shapes.items() if s.shape == "circle" and not any(s.offset)}
            pads.append(
                Pad(
                    refdes=refdes,
                    pin=pa[0] if pa else "",
                    net=self.net_of(pad),
                    # KiCad: y points down, rotation is counter-clockwise on screen.
                    position=Point(x=ox + lx * cos + ly * sin, y=oy - lx * sin + ly * cos),
                    layers=layers,
                    kind=pa[1] if len(pa) > 1 else "",
                    shape=pa[2] if len(pa) > 2 else "",
                    size=(float(size[0]), float(size[1] if len(size) > 1 else size[0])),
                    drill=float(drill_args[0]) if drill_args else None,
                    pin_function=value(pad, "pinfunction"),
                    free=value(pad, "pintype") == "free",
                    offset=_offset(drill_node, turn),
                    corner_ratio=_corner_ratio(pad, pa[2] if len(pa) > 2 else ""),
                    chamfers=_chamfers(pad, min(float(v) for v in size[:2])),
                    die_length=number(pad, "die_length"),
                    die_delay=number(pad, "die_delay"),
                    angle=turn,
                    rings=tuple((la, s.size[0]) for la, s in shapes.items() if la in plain),
                    stack=tuple((la, s) for la, s in shapes.items() if la not in plain),
                )
            )
            rest = [la for la in layers if la in self.copper and la not in own]
            for node_there, on in ((pad, rest), *((n, [la]) for la, n in own.items())):
                if pads[-1].on(on[0] if on else "").shape == "custom":
                    drawn = drawn_pad(node_there, (pads[-1].position.x, pads[-1].position.y), turn)
                    areas = pad_zones(pads[-1].net, on, drawn, self.filled, refdes)
                    if pads[-1].net:
                        self.pad_copper += areas
                    else:
                        self.drawings += [Drawing(copper=z, part=refdes) for z in areas]
        self.drawings += part_graphics(node, (ox, oy), rot, refdes, self.copper, self.filled)
        return Footprint(
            refdes=refdes,
            lib_id=args[0] if args else "",
            position=Point(x=ox, y=oy),
            rotation=rot,
            layer=value(node, "layer") or "F.Cu",
            pads=tuple(pads),
            value=fp_value,
            net_tie_groups=_tie_groups(node),
        )

    def _via(self, node: list[Node]) -> Via:
        kinds = [a for a in atoms(node) if a in ("blind", "micro", "buried", "through")]
        span = atoms(child(node, "layers") or ["layers", "F.Cu", "B.Cu"])
        span_t = self.expand(span)
        size = number(node, "size") or 0.0
        own = _per_layer(node, self.copper)
        lo, hi = sorted(self.copper.index(la) if la in self.copper else 0 for la in (span_t[0], span_t[-1]))
        rings = tuple(
            (la, (number(own[la], "size") or 0.0) if la in own else size) for la in self.copper[lo : hi + 1] if own
        )
        return Via(
            position=_pt(child(node, "at")),
            size=size,
            rings=rings if any(d != size for _, d in rings) else (),
            drill=number(node, "drill") or 0.0,
            layers=(span_t[0], span_t[-1]),
            via_type=_via_kind(kinds[0] if kinds else "through", (span_t[0], span_t[-1])),
            net=self.net_of(node),
        )

    def _track_layer(self, node: list[Node]) -> str:
        """The copper layer of a track; one free of solder mask lists the mask too: (layers "B.Cu" "B.Mask")."""
        names = atoms(child(node, "layer") or child(node, "layers") or [])
        return next((n for n in names if n in self.copper), names[0] if names else "")

    def _zone(self, node: list[Node]) -> Zone:
        layer_node = child(node, "layers") or child(node, "layer")
        polygon = child(node, "polygon")
        pts = child(polygon, "pts") if polygon else None
        outline = tuple(_pt(xy) for xy in children(pts, "xy")) if pts else ()
        return Zone(
            net=self.net_of(node) or value(node, "net_name") or None,
            layers=self.expand(atoms(layer_node)) if layer_node else (),
            outline=outline,
            name=value(node, "name"),
            fills=tuple(_fill(f) for f in children(node, "filled_polygon")) if self.filled else None,
            min_thickness=number(node, "min_thickness"),
            teardrop=any(child(a, "teardrop") is not None for a in children(node, "attr")),
        )

    def board(self) -> Board:
        segments: list[Segment] = []
        arcs: list[Arc] = []
        vias: list[Via] = []
        footprints: list[Footprint] = []
        zones: list[Zone] = []
        for node in self.root[1:]:
            if not isinstance(node, list) or not node:
                continue
            key = node[0]
            if key == "segment":
                segments.append(
                    Segment(
                        start=_pt(child(node, "start")),
                        end=_pt(child(node, "end")),
                        width=number(node, "width") or 0.0,
                        layer=self._track_layer(node),
                        net=self.net_of(node),
                    )
                )
            elif key == "arc":
                arcs.append(
                    Arc(
                        start=_pt(child(node, "start")),
                        mid=_pt(child(node, "mid")),
                        end=_pt(child(node, "end")),
                        width=number(node, "width") or 0.0,
                        layer=self._track_layer(node),
                        net=self.net_of(node),
                    )
                )
            elif key == "via":
                vias.append(self._via(node))
                sure = _sure_layers(node, vias[-1].layers)
                if sure is not None:
                    self.trimmed_vias[len(vias) - 1] = sure
                if bores := back_drills(node, self.copper)[0]:
                    self.bored_vias[len(vias) - 1] = bores
            elif key == "footprint":
                footprints.append(self._footprint(node, len(footprints)))
            elif key == "zone":
                zones.append(self._zone(node))
        drawn = copper_graphics(self.root, self.net_of, self.copper, self.filled)
        segments += drawn[0]
        arcs += drawn[1]
        zones += drawn[2] + self.pad_copper
        general = child(self.root, "general")
        board = Board(
            version=self.version,
            generator=value(self.root, "generator"),
            thickness=number(general, "thickness") if general else None,
            layers=self.layers,
            stackup=self._stackup(),
            nets=self._nets(),
            net_classes=_net_classes(self.project),
            footprints=tuple(footprints),
            segments=tuple(segments),
            arcs=tuple(arcs),
            vias=tuple(vias),
            zones=tuple(zones),
            drawings=tuple(drawn[3] + self.drawings),
            unread=unread(self.root, self.net_of, self.copper),
        )
        board = with_nets(board)
        return bored(with_rings(board, self.trimmed_vias, self.trimmed_pads), self.bored_vias, self.bored_pads)


# -- .kicad_pro (JSON) ---------------------------------------------------------
def _corner_ratio(pad: list[Node], shape: str) -> float | None:
    if shape == "custom":
        return 0.0 if value(child(pad, "options") or [], "anchor") == "rect" else 0.5
    return number(pad, "roundrect_rratio")


def _chamfers(pad: list[Node], side: float) -> tuple[float, float, float, float] | None:
    cut = (number(pad, "chamfer_ratio") or 0.0) * side
    names = atoms(child(pad, "chamfer") or [])
    if not cut or not names:
        return None
    a, b, c, d = (cut if n in names else 0.0 for n in ("top_left", "top_right", "bottom_right", "bottom_left"))
    return a, b, c, d


def _tie_groups(node: list[Node]) -> tuple[tuple[str, ...], ...]:
    """KiCad `(net_tie_pad_groups "1,2,3" "4,5")`: one pin group per string."""
    found = child(node, "net_tie_pad_groups")
    groups = [tuple(p.strip() for p in s.split(",") if p.strip()) for s in atoms(found)] if found else []
    return tuple(g for g in groups if len(g) > 1)


def _read_project(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BoardFormatError(f"{path}: unreadable project file: {exc}") from exc
    return cast(dict[str, Any], data) if isinstance(data, dict) else {}


def _settings(project: dict[str, Any]) -> dict[str, Any]:
    settings = project.get("net_settings")
    return cast(dict[str, Any], settings) if isinstance(settings, dict) else {}


def _opt(entry: dict[str, Any], key: str) -> float | None:
    raw = entry.get(key)
    return float(raw) if isinstance(raw, int | float) else None


def _net_classes(project: dict[str, Any]) -> tuple[NetClass, ...]:
    result: list[NetClass] = []
    for raw in cast(list[Any], _settings(project).get("classes") or []):
        if not isinstance(raw, dict):
            continue
        entry = cast(dict[str, Any], raw)
        result.append(
            NetClass(
                name=str(entry.get("name", "")),
                clearance=_opt(entry, "clearance"),
                track_width=_opt(entry, "track_width"),
                via_diameter=_opt(entry, "via_diameter"),
                via_drill=_opt(entry, "via_drill"),
                diff_pair_width=_opt(entry, "diff_pair_width"),
                diff_pair_gap=_opt(entry, "diff_pair_gap"),
            )
        )
    return tuple(result)


def _class_ranks(settings: dict[str, Any]) -> dict[str, tuple[int, str]]:
    """Class name -> rank; of the classes a net matches, KiCad 10 names the one with the lowest (D-169,
    measured with kicad-cli 10.0.9): priority number, a class without one before 0, then the name. In
    projects of net_settings version 3 and older the order of the list counts, whatever they say."""
    version = cast(dict[str, Any], settings.get("meta") or {}).get("version")
    listed = isinstance(version, int) and version < CLASS_PRIORITY_VERSION
    ranks: dict[str, tuple[int, str]] = {}
    for i, raw in enumerate(cast(list[Any], settings.get("classes") or [])):
        if isinstance(raw, dict):
            entry = cast(dict[str, Any], raw)
            name, priority = str(entry.get("name", "")), entry.get("priority")
            ranks[name] = (i if listed else priority if isinstance(priority, int) else -1, name)
    return ranks


def _assign_class(net: str, project: dict[str, Any], ranks: dict[str, tuple[int, str]]) -> str | None:
    """Of the classes assigned to the net or matched by a pattern, the one in front; else Default."""
    settings = _settings(project)
    if not settings:
        return None
    assigned = cast(dict[str, Any], settings.get("netclass_assignments") or {})
    hit = assigned.get(net)
    found = [hit] if isinstance(hit, str) else [str(h) for h in cast(list[Any], hit)] if isinstance(hit, list) else []
    for raw in cast(list[Any], settings.get("netclass_patterns") or []):
        if isinstance(raw, dict):
            entry = cast(dict[str, Any], raw)
            if fnmatch.fnmatchcase(net, str(entry.get("pattern", ""))):
                found.append(str(entry.get("netclass")))
    known = [name for name in found if name in ranks and name != "Default"]  # KiCad skips unknown classes
    return min(known, key=ranks.__getitem__, default="Default")
