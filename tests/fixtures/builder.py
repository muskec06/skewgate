# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Build a Board model and a matching minimal .kicad_pcb from a few lines of Python.

Coordinates are rounded to 6 decimals (KiCad's file resolution) so that
`load_board(write(path)) == build()` holds exactly.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

from skewgate.board.model import (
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

VERSION = 20241229
XY = tuple[float, float]


def _r(v: float) -> float:
    return round(v, 6) + 0.0  # + 0.0 turns -0.0 into 0.0


def _f(v: float) -> str:
    text = f"{_r(v):.6f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _p(xy: XY) -> Point:
    return Point(x=_r(xy[0]), y=_r(xy[1]))


def _q(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


@dataclass
class _Pad:
    pin: str
    net: str | None
    at: XY
    layers: tuple[str, ...]
    kind: str
    size: XY
    drill: float | None
    die_length: float | None
    function: str | None = None


@dataclass
class BoardBuilder:
    """Collect board items; `build()` gives the model, `write()` the file."""

    copper: int = 4
    planes: Sequence[str] = ()
    dielectric: float = 0.5
    epsilon_r: float = 4.3
    loss_tangent: float = 0.02
    nets: list[str] = field(default_factory=list[str])
    segments: list[Segment] = field(default_factory=list[Segment])
    vias: list[Via] = field(default_factory=list[Via])
    zones: list[Zone] = field(default_factory=list[Zone])
    footprints: dict[str, list[_Pad]] = field(default_factory=dict[str, list[_Pad]])
    values: dict[str, str] = field(default_factory=dict[str, str])
    ties: dict[str, tuple[tuple[str, ...], ...]] = field(default_factory=dict[str, tuple[tuple[str, ...], ...]])
    edge: tuple[float, float, float, float] | None = None  # Edge.Cuts rectangle x0, y0, x1, y1 (file only)
    priorities: dict[int, int] = field(default_factory=dict[int, int])  # zone index -> priority (file only)

    # -- layers ----------------------------------------------------------------
    @property
    def copper_layers(self) -> tuple[str, ...]:
        inner = tuple(f"In{i}.Cu" for i in range(1, self.copper - 1))
        return ("F.Cu", *inner, "B.Cu")

    def _layer_table(self) -> list[tuple[int, Layer]]:
        rows: list[tuple[int, Layer]] = []
        for name in self.copper_layers:
            ordinal = 0 if name == "F.Cu" else 2 if name == "B.Cu" else 2 * int(name[2:-3]) + 2
            kind = "power" if name in self.planes else "signal"
            rows.append((ordinal, Layer(name=name, kind=kind, is_copper=True)))
        rows.append((25, Layer(name="Edge.Cuts", kind="user", is_copper=False)))
        return rows

    def _stackup(self) -> Stackup:
        layers: list[StackupLayer] = []
        for i, name in enumerate(self.copper_layers):
            if i:
                layers.append(
                    StackupLayer(
                        name=f"dielectric {i}",
                        type="core" if i % 2 == 0 else "prepreg",
                        thickness=self.dielectric,
                        material="FR4",
                        epsilon_r=self.epsilon_r,
                        loss_tangent=self.loss_tangent,
                    )
                )
            layers.append(StackupLayer(name=name, type="copper", thickness=0.035))
        return Stackup(layers=tuple(layers))

    # -- items -----------------------------------------------------------------
    def net(self, *names: str) -> BoardBuilder:
        for name in names:
            if name not in self.nets:
                self.nets.append(name)
        return self

    def track(self, net: str, points: Sequence[XY], layer: str = "F.Cu", width: float = 0.127) -> BoardBuilder:
        """A polyline of straight segments."""
        self.net(net)
        for a, b in pairwise(points):
            self.segments.append(Segment(start=_p(a), end=_p(b), width=_r(width), layer=layer, net=net))
        return self

    def via(
        self,
        net: str,
        at: XY,
        span: tuple[str, str] = ("F.Cu", "B.Cu"),
        size: float = 0.45,
        drill: float = 0.2,
        kind: str | None = None,
    ) -> BoardBuilder:
        """A via; `kind` (through, blind, buried, micro) defaults to through for F.Cu-B.Cu,
        else blind."""
        self.net(net)
        full = span == ("F.Cu", "B.Cu")
        self.vias.append(
            Via(
                position=_p(at),
                size=_r(size),
                drill=_r(drill),
                layers=span,
                via_type=kind or ("through" if full else "blind"),
                net=net,
            )
        )
        return self

    def pad(
        self,
        refdes: str,
        pin: str,
        net: str | None,
        at: XY,
        layer: str = "F.Cu",
        size: XY = (0.4, 0.4),
        drill: float | None = None,
        die_length: float | None = None,
        function: str | None = None,
    ) -> BoardBuilder:
        """An SMD pad on `layer`, or a through-hole pad on all copper when `drill` is set;
        `function` is the KiCad pin function (e.g. "IO_L12P_T1_MRCC_14")."""
        if net:
            self.net(net)
        layers = self.copper_layers if drill else (layer,)
        kind = "thru_hole" if drill else "smd"
        entry = _Pad(pin, net, at, layers, kind, size, drill, die_length, function)
        self.footprints.setdefault(refdes, []).append(entry)
        return self

    def tie(self, refdes: str, *groups: tuple[str, ...]) -> BoardBuilder:
        """Make footprint `refdes` a net tie joining the pins of each group (KiCad net_tie_pad_groups)."""
        self.ties[refdes] = groups
        return self

    def value(self, refdes: str, text: str) -> BoardBuilder:
        """Set the Value property of footprint `refdes`."""
        self.values[refdes] = text
        return self

    def zone(
        self, net: str, layer: str, outline: Sequence[XY], name: str | None = None, priority: int | None = None
    ) -> BoardBuilder:
        """A zone outline; `priority` lets touching zones of one layer pass KiCad's DRC."""
        self.net(net)
        if priority is not None:
            self.priorities[len(self.zones)] = priority
        self.zones.append(Zone(net=net, layers=(layer,), outline=tuple(_p(p) for p in outline), name=name))
        return self

    # -- output ----------------------------------------------------------------
    def _footprints(self) -> list[tuple[Footprint, list[XY]]]:
        result: list[tuple[Footprint, list[XY]]] = []
        for refdes, pads in self.footprints.items():
            origin = _p(pads[0].at)
            ox, oy = origin.x, origin.y
            models: list[Pad] = []
            local: list[XY] = []
            for pad in pads:
                lx, ly = _r(pad.at[0] - ox), _r(pad.at[1] - oy)
                local.append((lx, ly))
                models.append(
                    Pad(
                        refdes=refdes,
                        pin=pad.pin,
                        net=pad.net,
                        # same arithmetic as the reader at rotation 0
                        position=Point(x=ox + lx * 1.0 + ly * 0.0, y=oy - lx * 0.0 + ly * 1.0),
                        layers=pad.layers,
                        kind=pad.kind,
                        shape="rect",
                        size=(_r(pad.size[0]), _r(pad.size[1])),
                        drill=_r(pad.drill) if pad.drill else None,
                        die_length=_r(pad.die_length) if pad.die_length is not None else None,
                        angle=0.0,
                        pin_function=pad.function,
                    )
                )
            fp = Footprint(
                refdes=refdes,
                lib_id=f"fixture:{refdes}",
                position=origin,
                rotation=0.0,
                layer="F.Cu",
                pads=tuple(models),
                value=self.values.get(refdes, ""),
                net_tie_groups=self.ties.get(refdes, ()),
            )
            result.append((fp, local))
        return result

    def build(self) -> Board:
        stackup = self._stackup()
        return Board(
            version=VERSION,
            generator="skewgate-fixture",
            thickness=_r(stackup.thickness),
            layers=tuple(layer for _, layer in self._layer_table()),
            stackup=stackup,
            nets=tuple(Net(name=n) for n in self.nets),
            footprints=tuple(fp for fp, _ in self._footprints()),
            segments=tuple(self.segments),
            vias=tuple(self.vias),
            zones=tuple(self.zones),
        )

    def text(self) -> str:
        code = {name: i for i, name in enumerate(self.nets, start=1)}
        stackup = self._stackup()
        out = [
            "(kicad_pcb",
            f"\t(version {VERSION})",
            '\t(generator "skewgate-fixture")',
            f"\t(general (thickness {_f(stackup.thickness)}))",
            "\t(layers",
        ]
        out += [f"\t\t({o} {_q(la.name)} {la.kind})" for o, la in self._layer_table()]
        out += ["\t)", "\t(setup", "\t\t(stackup"]
        for la in stackup.layers:
            parts = [f"(layer {_q(la.name)} (type {_q(la.type)})"]
            if la.thickness is not None:
                parts.append(f"(thickness {_f(la.thickness)})")
            if la.material:
                parts.append(f"(material {_q(la.material)})")
            if la.epsilon_r is not None:
                parts.append(f"(epsilon_r {_f(la.epsilon_r)}) (loss_tangent {_f(la.loss_tangent or 0)})")
            out.append("\t\t\t" + " ".join(parts) + ")")
        out += ["\t\t)", "\t)", '\t(net 0 "")']
        out += [f"\t(net {i} {_q(n)})" for n, i in code.items()]

        def net(name: str | None, named: bool = False) -> str:
            if not name:
                return "(net 0)"
            return f"(net {code[name]} {_q(name)})" if named else f"(net {code[name]})"

        for fp, local in self._footprints():
            out.append(
                f"\t(footprint {_q(fp.lib_id)} (layer {_q(fp.layer)}) (at {_f(fp.position.x)} {_f(fp.position.y)})"
            )
            out.append(f'\t\t(property "Reference" {_q(fp.refdes)} (at 0 0) (layer "F.SilkS"))')
            if fp.value:
                out.append(f'\t\t(property "Value" {_q(fp.value)} (at 0 0) (layer "F.Fab"))')
            if fp.net_tie_groups:
                out.append(f"\t\t(net_tie_pad_groups {' '.join(_q(','.join(g)) for g in fp.net_tie_groups)})")
            for pad, (lx, ly) in zip(fp.pads, local, strict=True):
                drill = f" (drill {_f(pad.drill)})" if pad.drill else ""
                die = f" (die_length {_f(pad.die_length)})" if pad.die_length is not None else ""
                die += f" (pinfunction {_q(pad.pin_function)})" if pad.pin_function else ""
                layers = " ".join(_q(n) for n in pad.layers)
                out.append(
                    f"\t\t(pad {_q(pad.pin)} {pad.kind} {pad.shape} (at {_f(lx)} {_f(ly)}) "
                    f"(size {_f(pad.size[0])} {_f(pad.size[1])}){drill} (layers {layers}) {net(pad.net, True)}{die})"
                )
            out.append("\t)")
        for s in self.segments:
            out.append(
                f"\t(segment (start {_f(s.start.x)} {_f(s.start.y)}) (end {_f(s.end.x)} {_f(s.end.y)}) "
                f"(width {_f(s.width)}) (layer {_q(s.layer)}) {net(s.net)})"
            )
        for v in self.vias:
            # file version 20241229 (KiCad 9) has one keyword for blind and buried vias;
            # kicad-cli 9 does not load "buried" (phase-11/03)
            kind = "" if v.via_type == "through" else " blind" if v.via_type == "buried" else f" {v.via_type}"
            out.append(
                f"\t(via{kind} (at {_f(v.position.x)} {_f(v.position.y)}) (size {_f(v.size)}) "
                f"(drill {_f(v.drill)}) (layers {_q(v.layers[0])} {_q(v.layers[1])}) {net(v.net)})"
            )
        for zi, z in enumerate(self.zones):
            pts = " ".join(f"(xy {_f(p.x)} {_f(p.y)})" for p in z.outline)
            name = f" (name {_q(z.name)})" if z.name else ""
            if zi in self.priorities:
                name += f" (priority {self.priorities[zi]})"
            out.append(
                f"\t(zone {net(z.net)} (net_name {_q(z.net or '')}) (layer {_q(z.layers[0])}){name} "
                f"(polygon (pts {pts})))"
            )
        if self.edge is not None:
            x0, y0, x1, y1 = self.edge
            out.append(
                f"\t(gr_rect (start {_f(x0)} {_f(y0)}) (end {_f(x1)} {_f(y1)}) "
                '(stroke (width 0.05) (type default)) (fill none) (layer "Edge.Cuts"))'
            )
        out.append(")")
        return "\n".join(out) + "\n"

    def write(self, path: Path) -> Path:
        path.write_text(self.text(), encoding="utf-8")
        return path
