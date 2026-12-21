# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Format-independent board model (D-015). Units: mm, ps, ohm, Hz."""

from __future__ import annotations

from itertools import pairwise

from pydantic import BaseModel, ConfigDict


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


class Stackup(_Frozen):
    layers: tuple[StackupLayer, ...]

    @property
    def thickness(self) -> float:
        return sum(layer.thickness or 0.0 for layer in self.layers)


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
    """A via; ``layers`` is the (top, bottom) copper span."""

    position: Point
    size: float
    drill: float
    layers: tuple[str, str]
    via_type: str = "through"
    net: str | None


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


class Zone(_Frozen):
    """A copper zone outline (fill polygons are not read)."""

    net: str | None
    layers: tuple[str, ...]
    outline: tuple[Point, ...]
    name: str | None = None


class Board(_Frozen):
    version: int
    source: str | None = None  # path the board was read from; external tools need it
    generator: str | None = None
    thickness: float | None = None
    layers: tuple[Layer, ...]
    layer_aliases: dict[str, str] = {}  # model copper name -> name in the source file (IPC-2581)
    stackup: Stackup | None = None
    nets: tuple[Net, ...]
    net_classes: tuple[NetClass, ...] = ()
    footprints: tuple[Footprint, ...] = ()
    segments: tuple[Segment, ...] = ()
    arcs: tuple[Arc, ...] = ()
    vias: tuple[Via, ...] = ()
    zones: tuple[Zone, ...] = ()

    @property
    def copper_layers(self) -> tuple[str, ...]:
        """Copper layer names ordered top to bottom (F.Cu, In1.Cu.., B.Cu)."""
        return tuple(layer.name for layer in self.layers if layer.is_copper)

    @property
    def pads(self) -> tuple[Pad, ...]:
        return tuple(pad for fp in self.footprints for pad in fp.pads)

    def tie_chains(self) -> dict[str, tuple[str, ...]]:
        """Net -> sorted nets it is joined to through net-tie footprints (only nets in a chain)."""
        parent: dict[str, str] = {}

        def find(n: str) -> str:
            while parent.setdefault(n, n) != n:
                parent[n] = parent[parent[n]]
                n = parent[n]
            return n

        for fp in self.footprints:
            for group in fp.net_tie_groups:
                nets = sorted({p.net for p in fp.pads if p.pin in group and p.net})
                for a, b in pairwise(nets):
                    parent[find(a)] = find(b)
        members: dict[str, list[str]] = {}
        for n in parent:
            members.setdefault(find(n), []).append(n)
        return {n: tuple(sorted(ms)) for ms in members.values() if len(ms) > 1 for n in ms}
