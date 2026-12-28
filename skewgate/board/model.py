# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Format-independent board model (D-015). Units: mm, ps, ohm, Hz."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise

from pydantic import BaseModel, ConfigDict

from skewgate.board.once import once


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Point(_Frozen):
    x: float
    y: float


class Layer(_Frozen):
    """A board layer from the layer table. ``kind`` is signal/power/mixed/jumper/user."""

    name: str
    kind: str
    is_copper: bool


class StackupLayer(_Frozen):
    """One physical layer of the stackup, top to bottom."""

    name: str
    type: str
    thickness: float | None = None
    material: str | None = None
    epsilon_r: float | None = None
    loss_tangent: float | None = None


KICAD_ER = 4.5  # of KiCad's FR4 in a stackup it makes up itself


class Stackup(_Frozen):
    layers: tuple[StackupLayer, ...]

    @property
    def thickness(self) -> float:
        return sum(layer.thickness or 0.0 for layer in self.layers)

    @property
    def made_up(self) -> StackupLayer | None:
        """A dielectric of the stackup that KiCad fills in when nobody entered one: every sheet the same, er 4.5
        (D-257); None for a stackup that somebody entered."""
        sheets = [s for s in self.layers if s.type in ("core", "prepreg")]
        if len(sheets) < 3 or {(s.thickness, s.epsilon_r) for s in sheets} != {(sheets[0].thickness, KICAD_ER)}:
            return None
        return sheets[0]


class NetClass(_Frozen):
    name: str
    clearance: float | None = None
    track_width: float | None = None
    via_diameter: float | None = None
    via_drill: float | None = None
    diff_pair_width: float | None = None
    diff_pair_gap: float | None = None


class Net(_Frozen):
    name: str
    netclass: str | None = None


class Segment(_Frozen):
    start: Point
    end: Point
    width: float
    layer: str
    net: str | None


class Arc(_Frozen):
    start: Point
    mid: Point
    end: Point
    width: float
    layer: str
    net: str | None


class Via(_Frozen):
    """A via; ``layers`` is the (top, bottom) copper span. `rings`: (layer, diameter) where the copper around the hole
    is not the same on every layer; a layer of the span that is not named has the hole alone (D-278)."""

    position: Point
    size: float
    drill: float
    layers: tuple[str, str]
    via_type: str = "through"
    net: str | None
    rings: tuple[tuple[str, float], ...] = ()
    cut: tuple[
        str, ...
    ] = ()  # layers where a back drill takes the barrel away (D-284); its bore is in `rings` if wider

    def diameter(self, layer: str) -> float:
        """Of the copper around the hole on a layer of the span."""
        return dict(self.rings).get(layer, self.drill) if self.rings else self.size


class PadShape(_Frozen):
    """The copper of a pad on one layer; the fields as those of Pad."""

    shape: str
    size: tuple[float, float]
    angle: float | None = None
    offset: tuple[float, float] = (0.0, 0.0)
    corner_ratio: float | None = None
    chamfers: tuple[float, float, float, float] | None = None


class Pad(_Frozen):
    """A footprint pad at its absolute board position."""

    refdes: str
    pin: str
    net: str | None
    position: Point
    layers: tuple[str, ...]
    kind: str
    shape: str
    size: tuple[float, float]
    drill: float | None = None
    pin_function: str | None = None
    die_length: float | None = None
    die_delay: float | None = None  # ps, KiCad 10 pad-to-die delay (package delay given in the board, D-140)
    angle: float | None = None  # degrees, counter-clockwise on screen, of `size` on the board; None: not known (D-241)
    free: bool = False  # KiCad pin type free: joined to nothing inside the part, so any net may run over it (D-277)
    offset: tuple[float, float] = (0.0, 0.0)  # from `position` to the middle of the copper, on the board (D-278)
    # corner radius over the smaller side, where the file gives it; of a custom pad: that of its anchor of `size`
    corner_ratio: float | None = None
    # mm cut off the corners at (-x, -y), (x, -y), (x, y), (-x, y) of the pad before it is turned
    chamfers: tuple[float, float, float, float] | None = None
    rings: tuple[tuple[str, float], ...] = ()  # (layer, diameter) where the copper is not `shape` and `size` but round
    stack: tuple[tuple[str, PadShape], ...] = ()  # layers with another shape, which `rings` does not name (D-283)

    cut: tuple[str, ...] = ()  # layers where a back drill takes the barrel away, as in Via

    def on(self, layer: str) -> Pad:
        """The pad with the copper it has on `layer`."""
        for la, d in self.rings:
            if la == layer:
                there = PadShape(shape="circle", size=(d, d), angle=0.0)
                break
        else:
            found = next((s for la, s in self.stack if la == layer), None)
            if found is None:
                return self
            there = found
        return self.model_copy(update={**dict(there), "rings": (), "stack": ()})

    @property
    def middle(self) -> tuple[float, float]:
        """Of the copper; `position` is the hole's where there is one."""
        return (self.position.x + self.offset[0], self.position.y + self.offset[1])


class Footprint(_Frozen):
    refdes: str
    lib_id: str
    position: Point
    rotation: float
    layer: str
    pads: tuple[Pad, ...]
    value: str = ""  # the footprint's Value property, e.g. "100nF"
    # KiCad net_tie_pad_groups: pins whose nets the footprint joins (zero-length copper; D-139)
    net_tie_groups: tuple[tuple[str, ...], ...] = ()


class Fill(_Frozen):
    """One contour of filled copper as the board file stores it; a hole is joined to the contour by a slit. `xy` is
    flat (x0, y0, x1, y1, ...): a board can hold several 100,000 points."""

    layer: str
    xy: tuple[float, ...]


class Zone(_Frozen):
    """A copper zone. `fills` is the copper of the last fill in the file: empty when nothing was filled there, None when
    the file holds no fills at all, so that only the outline is known (D-203). A fill has no part narrower than
    `min_thickness`. `teardrop`: KiCad's widening of a track at a pad or via, no plane or supply. `drawn`: a
    graphic or the shape of a custom pad, which KiCad does not refill (D-255)."""

    net: str | None
    layers: tuple[str, ...]
    outline: tuple[Point, ...]
    name: str | None = None
    fills: tuple[Fill, ...] | None = None
    min_thickness: float | None = None
    teardrop: bool = False
    drawn: bool = False
    part: str | None = None  # refdes of the pad whose shape it is


class Drawing(_Frozen):
    """Copper that the file draws without a net (`copper.net` is None); only t1.short looks at it (D-285)."""

    copper: Segment | Arc | Zone
    part: str = ""  # refdes of the footprint that draws it


# Larger values between signals are terminations, straps and dividers; 50 Ohm lines are matched in series too (D-230).
SERIES_OHM = 51.0
SIGNAL_PADS = 8  # a net with more pads is no point-to-point signal


@dataclass(frozen=True)
class Join:
    """A part that joins the nets of its `pins`; `mm` between the pads the signal passes (0: net tie)."""

    refdes: str
    pins: tuple[str, ...]
    mm: float


def _ohm(value: str) -> float | None:
    """Resistance in a Value text: "22R", "R_22R_0402", "33", "2R2", "0"; None when there is none under 1 kOhm."""
    parts = [p for p in re.split(r"[\s_,/;]+", value) if p]
    for p in parts:
        if m := re.fullmatch(r"(\d+(?:\.\d+)?)(?:R|E|\u03a9|\u2126|OHMS?)(\d*)", p, re.IGNORECASE):
            return float(f"{m[1]}.{m[2]}" if m[2] and "." not in m[1] else m[1])
    return next((float(p) for p in parts if re.fullmatch(r"0|[1-9]\d*(?:\.\d+)?", p)), None)


def _elements(fp: Footprint) -> list[tuple[Pad, ...]]:
    """The resistors of a part: all pads of a part with two nets; of an array the pads whose pin functions are R<k>.1
    and R<k>.2, or, without functions, pads that both lie opposite each other and add up to the pad count + 1.
    Otherwise none."""
    if len({p.net for p in fp.pads}) == 2:
        return [fp.pads]
    by: dict[str, list[Pad]] = {}
    for p in fp.pads:
        m = re.match(r"(R\d+)\.[12](?:_|$)", p.pin_function or "")
        by.setdefault(m[1] if m else "", []).append(p)
    if "" not in by:
        return [tuple(ps) for ps in by.values()] if all(len(ps) == 2 for ps in by.values()) else []
    pins = {int(p.pin): p for p in fp.pads if p.pin.isdecimal()}
    n = len(fp.pads)
    if len(by) > 1 or n % 2 or n < 4 or pins.keys() != set(range(1, n + 1)):
        return []
    pairs = [(pins[k], pins[n + 1 - k]) for k in range(1, n // 2 + 1)]
    across = [(b.position.x - a.position.x, b.position.y - a.position.y) for a, b in pairs]
    x, y = across[0]
    parallel = all(math.dist(v, (x, y)) < 0.01 for v in across)
    first, last = pairs[0][0].position, pairs[-1][0].position
    square = abs((last.x - first.x) * x + (last.y - first.y) * y) < 0.01 * math.hypot(x, y)
    return [*pairs] if parallel and square and math.hypot(x, y) > 0 else []


def _is_pair(a: str, b: str) -> bool:
    """Names that differ in one P/N, +/- or T/C letter."""
    diff = [(x, y) for x, y in zip(a, b, strict=False) if x != y]
    return len(a) == len(b) and len(diff) == 1 and {*diff[0]} in ({"P", "N"}, {"+", "-"}, {"T", "C"}, {"p", "n"})


class FileAxes(_Frozen):
    """Coordinates of a source file that differ from the model's, which has mm and y pointing down (D-266)."""

    unit: str  # as written behind a number: mm, in
    mm_per_unit: float
    y_up: bool = True

    def place(self, x: float, y: float) -> tuple[float, float]:
        """A place of the model as the file has it; adding zero turns -0.0 into 0.0."""
        return x / self.mm_per_unit + 0.0, (-y if self.y_up else y) / self.mm_per_unit + 0.0


class Board(_Frozen):
    version: int
    source: str | None = None  # path the board was read from; external tools need it
    generator: str | None = None
    thickness: float | None = None
    layers: tuple[Layer, ...]
    layer_aliases: dict[str, str] = {}  # model copper name -> name in the source file (IPC-2581)
    file_axes: FileAxes | None = None  # None: the file has the model's own (KiCad)
    marks_net_ties: bool = True  # False: the file has no word for them, pads on each other in a part count as one
    stackup: Stackup | None = None
    nets: tuple[Net, ...]
    net_classes: tuple[NetClass, ...] = ()
    footprints: tuple[Footprint, ...] = ()
    segments: tuple[Segment, ...] = ()
    arcs: tuple[Arc, ...] = ()
    vias: tuple[Via, ...] = ()
    zones: tuple[Zone, ...] = ()
    drawings: tuple[Drawing, ...] = ()
    unread: dict[str, list[str]] = {}  # copper the reader knows of but does not take as drawn -> its nets (D-255)
    unknown_planes: tuple[str, ...] = ()  # the file does not say of which net their copper is (D-260, D-303)
    adopted: tuple[str, ...] = ()  # "In1.Cu: GND, 40 vias": fills without a net, taken as that of their vias (D-303)

    @property
    def copper_layers(self) -> tuple[str, ...]:
        """Copper layer names ordered top to bottom (F.Cu, In1.Cu.., B.Cu)."""
        return tuple(layer.name for layer in self.layers if layer.is_copper)

    @property
    def pads(self) -> tuple[Pad, ...]:
        return once(self, "pads", lambda: tuple(pad for fp in self.footprints for pad in fp.pads))

    def extent(self) -> tuple[float, float, float, float] | None:
        """x0, y0, x1, y1 around the pads, vias and tracks; None for a board without any."""
        points = [p.position for p in (*self.pads, *self.vias)]
        points += [p for t in (*self.segments, *self.arcs) for p in (t.start, t.end)]
        if not points:
            return None
        xs, ys = [p.x for p in points], [p.y for p in points]
        return round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)

    def joins(self) -> tuple[Join, ...]:
        """Where one signal goes on under another net name: net-tie footprints (D-139) and series
        resistors (D-172), each element of an array for itself (D-229): R<n>, RN<n> of at most SERIES_OHM between two
        signal nets. A net with a zone or more than SIGNAL_PADS pads is a supply; P and N of a pair are joined by a
        termination."""
        return once(self, "joins", self._joins)

    def _joins(self) -> tuple[Join, ...]:
        out = [Join(fp.refdes, group, 0.0) for fp in self.footprints for group in fp.net_tie_groups]
        count = Counter(p.net for p in self.pads if p.net)
        supply = {z.net for z in self.zones if not z.teardrop}
        parts: dict[str, list[str]] = {}
        for p in self.pads:
            if p.net:
                parts.setdefault(p.net, []).append(re.sub(r"\d.*", "", p.refdes))
        # two resistors and a capacitor alone: the middle of a split termination, where no signal goes on (D-230)
        supply |= {
            n
            for n, on in parts.items()
            if "C" in on and len(on) - on.count("C") > 1 and {*on} <= {"R", "RN", "RA", "RP", "C"}
        }
        for fp in self.footprints:
            if not re.fullmatch(r"R[A-Z]?\d+\w*", fp.refdes) or fp.net_tie_groups:
                continue
            ohm = _ohm(fp.value)
            if ohm is None or ohm > SERIES_OHM:
                continue
            for pads in _elements(fp):
                nets = sorted({p.net for p in pads if p.net})
                if len(nets) != 2 or any(p.net is None for p in pads) or supply & {*nets}:
                    continue
                if any(count[n] > SIGNAL_PADS for n in nets) or _is_pair(*nets):
                    continue
                a, b = (next(p for p in pads if p.net == n).position for n in nets)
                out.append(Join(fp.refdes, tuple(p.pin for p in pads), math.dist((a.x, a.y), (b.x, b.y))))
        return tuple(out)

    def tie_chains(self) -> dict[str, tuple[str, ...]]:
        """Net -> sorted nets it is joined to through `joins` (only nets in a chain)."""
        parent: dict[str, str] = {}

        def find(n: str) -> str:
            while parent.setdefault(n, n) != n:
                parent[n] = parent[parent[n]]
                n = parent[n]
            return n

        parts = {fp.refdes: fp for fp in self.footprints}
        for join in self.joins():
            nets = sorted({p.net for p in parts[join.refdes].pads if p.pin in join.pins and p.net})
            for a, b in pairwise(nets):
                parent[find(a)] = find(b)
        members: dict[str, list[str]] = {}
        for n in parent:
            members.setdefault(find(n), []).append(n)
        return {n: tuple(sorted(ms)) for ms in members.values() if len(ms) > 1 for n in ms}
