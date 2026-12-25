# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Propagation delay per layer and via height from the stackup.

Approximations (screening, not field-solver values):
- Stripline (inner layer): eps_eff = thickness-weighted eps_r of the dielectrics
  directly above and below the layer.
- Microstrip (outer layer): Hammerstad closed form, solder mask ignored:
  eps_eff = (er + 1)/2 + (er - 1)/2 * ((1 + 12 h/w)^-0.5 + 0.04 (1 - w/h)^2 [w/h < 1 only])
  Source: E. O. Hammerstad, "Equations for Microstrip Circuit Design",
  Proc. 5th European Microwave Conference, 1975, pp. 268-272.
- delay = sqrt(eps_eff) / c.
- Via: vertical length from copper center to copper center (layers in
  between plus half of each end layer), so per-layer hops add up; delay with
  the thickness-weighted eps_r of the dielectrics it passes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from skewgate.board.model import Board, StackupLayer

C_MM_PER_PS = 0.299792458  # speed of light in vacuum
MICROSTRIP_SOURCE = "Hammerstad 1975 microstrip eps_eff (solder mask ignored)"
STRIPLINE_SOURCE = "stripline eps_eff = eps_r of the surrounding dielectrics"


def ps_per_mm(eps_eff: float) -> float:
    return math.sqrt(eps_eff) / C_MM_PER_PS


def microstrip_eps_eff(eps_r: float, h: float, w: float) -> float:
    """Hammerstad 1975 effective permittivity of a microstrip of width w over height h."""
    ratio = w / h
    f = (1 + 12 / ratio) ** -0.5
    if ratio < 1:
        f += 0.04 * (1 - ratio) ** 2
    return (eps_r + 1) / 2 + (eps_r - 1) / 2 * f


def _weighted(layers: list[StackupLayer]) -> tuple[float, float] | None:
    """(total thickness, thickness-weighted eps_r) of dielectric layers; None if unknown, for one of them or for all."""
    diel = [la for la in layers if la.type != "copper" and la.thickness]
    if not diel or not all(la.epsilon_r for la in diel):
        return None
    total = sum(la.thickness or 0.0 for la in diel)
    return total, sum((la.thickness or 0.0) * (la.epsilon_r or 0.0) for la in diel) / total


@dataclass(frozen=True)
class StackupDelays:
    """Delay lookups for one board; values are None where the stackup lacks data."""

    board: Board

    def _stack(self) -> tuple[StackupLayer, ...]:
        return self.board.stackup.layers if self.board.stackup else ()

    def _copper_index(self, layer: str) -> int | None:
        for i, la in enumerate(self._stack()):
            if la.name == layer and la.type == "copper":
                return i
        return None

    def _neighbours(self, layer: str) -> tuple[list[StackupLayer], list[StackupLayer]]:
        """Dielectrics between this copper layer and the next copper above / below."""
        stack = self._stack()
        i = self._copper_index(layer)
        if i is None:
            return [], []
        above: list[StackupLayer] = []
        for la in reversed(stack[:i]):
            if la.type == "copper":
                break
            above.append(la)
        below: list[StackupLayer] = []
        for la in stack[i + 1 :]:
            if la.type == "copper":
                break
            below.append(la)
        has_cu_above = any(la.type == "copper" for la in stack[:i])
        has_cu_below = any(la.type == "copper" for la in stack[i + 1 :])
        return (above if has_cu_above else []), (below if has_cu_below else [])

    def is_outer(self, layer: str) -> bool:
        above, below = self._neighbours(layer)
        return not above or not below

    def outer_dielectric(self, layer: str) -> tuple[float, float] | None:
        """(height mm, eps_r) between an outer layer and its plane; None for inner layers."""
        above, below = self._neighbours(layer)
        if above and below:
            return None
        return _weighted(above or below)

    def copper_thickness(self, layer: str) -> float | None:
        i = self._copper_index(layer)
        return None if i is None else self._stack()[i].thickness

    def solder_mask(self, layer: str) -> StackupLayer | None:
        """The solder mask on an outer copper layer: the mask row with no copper in between."""
        stack = self._stack()
        i = self._copper_index(layer)
        if i is None:
            return None
        for side in (reversed(stack[:i]), stack[i + 1 :]):
            for la in side:
                if la.type == "copper":
                    break
                if "mask" in la.type.lower():
                    return la
        return None

    def dielectric_sides(self, layer: str) -> tuple[tuple[float, float] | None, tuple[float, float] | None]:
        """(height mm, eps_r) of the dielectric toward the next copper on each side (below, above);
        None on a side with no copper (outer layer)."""
        above, below = self._neighbours(layer)
        return (_weighted(below) if below else None), (_weighted(above) if above else None)

    def eps_eff(self, layer: str, width: float) -> float | None:
        above, below = self._neighbours(layer)
        if above and below:
            got = _weighted(above + below)
            return got[1] if got else None
        got = _weighted(above or below)
        if got is None or width <= 0:
            return None
        h, er = got
        return microstrip_eps_eff(er, h, width)

    def track_ps_per_mm(self, layer: str, width: float) -> float | None:
        eps = self.eps_eff(layer, width)
        return None if eps is None else ps_per_mm(eps)

    def segment_ps_per_mm(
        self, net: str, layer: str, width: float, path: tuple[tuple[float, float], ...]
    ) -> float | None:
        """Speed of one routed track. The closed form needs only layer and width; a subclass may use
        the net and the centerline (sim/outer_speed.py: pair coupling along the route)."""
        del net, path
        return self.track_ps_per_mm(layer, width)

    def _between(self, a: str, b: str) -> list[StackupLayer] | None:
        ia, ib = self._copper_index(a), self._copper_index(b)
        if ia is None or ib is None:
            return None
        lo, hi = sorted((ia, ib))
        return list(self._stack()[lo + 1 : hi])

    def dielectric_between(self, a: str, b: str) -> tuple[float, float] | None:
        """(thickness mm, thickness-weighted eps_r) of the dielectric between copper layers a and b."""
        between = self._between(a, b)
        return _weighted(between) if between else None

    def via_length(self, a: str, b: str) -> float | None:
        """Vertical distance between the centers of copper layers a and b (mm)."""
        between = self._between(a, b)
        if between is None or any(la.thickness is None for la in between):
            return None
        if a == b:
            return 0.0
        stack = self._stack()
        ends = [stack[i].thickness or 0.0 for i in (self._copper_index(a), self._copper_index(b)) if i is not None]
        return sum(la.thickness or 0.0 for la in between) + sum(ends) / 2

    def via_ps(self, a: str, b: str) -> float | None:
        between = self._between(a, b)
        length = self.via_length(a, b)
        if between is None or length is None:
            return None
        if length == 0:
            return 0.0
        got = _weighted(between)
        return None if got is None else length * ps_per_mm(got[1])
