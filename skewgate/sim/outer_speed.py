# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Track speeds with the outer layers solved in 2D (phase-29/02, D-151).

SolvedDelays replaces the closed-form microstrip speed of StackupDelays on every outer layer whose
stackup row set is complete (copper thickness, solder mask thickness and eps_r):
- a trace alone, or a net that is not half of a pair: the single-trace speed under the mask;
- a net of a differential pair: the odd-mode speed where the partner runs beside it, the single
  speed elsewhere. The gap is measured along the route, every SAMPLE_MM of the track, to the
  nearest copper of the partner on the same layer; from COUPLED_HEIGHTS plane heights on, the
  trace counts as alone.
Other nets nearby, and a tuning pattern's own legs, are not coupled. The odd mode takes both traces
of the pair as wide as the measured one. Layers with incomplete data keep the closed form, never a
solve without mask: that is further off than the closed form (docs/t3.md). Mask values given in the
constraints (`solder_mask`, D-154) replace the stackup's; corners() gives the ends of their tolerance.
"""

from __future__ import annotations

import math
from collections import defaultdict
from functools import lru_cache
from itertools import pairwise, product

import numpy as np
from numpy.typing import NDArray

from skewgate.board.delay import MICROSTRIP_SOURCE, StackupDelays, ps_per_mm
from skewgate.board.model import Board, StackupLayer
from skewgate.constraints.model import ConstraintsError
from skewgate.constraints.pairs import partner
from skewgate.constraints.schema import SolderMask
from skewgate.sim.microstrip import OuterSection, eps_eff_fast, outer_section

type XY = tuple[float, float]
type Floats = NDArray[np.float64]

SAMPLE_MM = 0.1
COUPLED_HEIGHTS = 20.0  # from this gap on a trace counts as alone (the odd mode is then within 0.2 % of it)
GAP_NODE = 0.05  # mm; pair speeds are solved at gaps GAP_NODE * GAP_RATIO^k and interpolated
GAP_RATIO = 1.25
GAP_MIN = 0.02
ARC_STEP = math.radians(10)


@lru_cache(maxsize=4096)
def _speed(section: OuterSection) -> float:
    """ps/mm: single trace, or the odd mode of a pair. Kept per section for the whole process."""
    return ps_per_mm(eps_eff_fast(section, odd=section.gap is not None))


def pair_speed(section: OuterSection, gap: float) -> float:
    """Odd-mode ps/mm at `gap`, linear in the gap between solved nodes."""
    gap = max(gap, GAP_MIN)
    k = math.floor(math.log(gap / GAP_NODE, GAP_RATIO) + 1e-9)
    g0, g1 = GAP_NODE * GAP_RATIO**k, GAP_NODE * GAP_RATIO ** (k + 1)
    v0 = _speed(_with_gap(section, g0))
    u = (gap - g0) / (g1 - g0)
    return v0 if u <= 1e-6 else v0 + u * (_speed(_with_gap(section, g1)) - v0)


def _with_gap(s: OuterSection, gap: float | None) -> OuterSection:
    gap = None if gap is None else round(gap, 9)
    return OuterSection(s.width, s.height, s.eps_r, s.copper, gap, s.mask, s.mask_eps_r)


def polyline(path: tuple[XY, ...]) -> list[XY]:
    """A track centerline as straight pieces (an arc given by start, mid, end in ARC_STEP steps)."""
    if len(path) != 3:
        return list(path)
    (x1, y1), (x2, y2), (x3, y3) = path
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return [path[0], path[2]]
    s1, s2, s3 = x1**2 + y1**2, x2**2 + y2**2, x3**2 + y3**2
    cx = (s1 * (y2 - y3) + s2 * (y3 - y1) + s3 * (y1 - y2)) / d
    cy = (s1 * (x3 - x2) + s2 * (x1 - x3) + s3 * (x2 - x1)) / d
    r = math.dist((cx, cy), path[0])
    a1, a2, a3 = (math.atan2(y - cy, x - cx) for x, y in path)
    sweep = (a3 - a1) % (2 * math.pi)
    if (a2 - a1) % (2 * math.pi) > sweep:
        sweep -= 2 * math.pi
    n = max(1, math.ceil(abs(sweep) / ARC_STEP - 1e-9))
    inner = [(cx + r * math.cos(a1 + sweep * k / n), cy + r * math.sin(a1 + sweep * k / n)) for k in range(1, n)]
    return [path[0], *inner, path[2]]


def _samples(line: list[XY]) -> tuple[Floats, Floats]:
    """Midpoints of pieces no longer than SAMPLE_MM, and the length each stands for."""
    points: list[XY] = []
    weights: list[float] = []
    for a, b in pairwise(line):
        length = math.dist(a, b)
        n = max(1, math.ceil(length / SAMPLE_MM))
        for k in range(n):
            u = (k + 0.5) / n
            points.append((a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])))
            weights.append(length / n)
    return np.asarray(points, dtype=np.float64), np.asarray(weights, dtype=np.float64)


class SolvedDelays(StackupDelays):
    """StackupDelays with solved outer-layer speeds. Keep one per board and run: it remembers the
    speed of each measured track."""

    def __init__(
        self,
        board: Board,
        mask: SolderMask | None = None,
        at: dict[str, float] | None = None,
        shared: SolvedDelays | None = None,
    ) -> None:
        """`at` fixes mask thickness and/or eps_r (a corner of the tolerance); `shared` lends its
        measured gaps, which do not depend on the mask."""
        super().__init__(board)
        self._mask = mask
        self._at = at or {}
        self._solved = False  # a layer used so far has a solved speed
        self._gaps: dict[tuple[str, str, float, tuple[XY, ...]], tuple[Floats, Floats] | None] = (
            shared._gaps if shared else {}
        )
        self._names = {n.name for n in board.nets}
        self._sections: dict[tuple[str, float], tuple[OuterSection, str | None] | None] = {}
        self._tracks: dict[tuple[str, str], Floats] | None = None  # (net, layer) -> x1 y1 x2 y2 half-width rows
        self._known: dict[tuple[str, str, float, tuple[XY, ...]], float | None] = {}
        self._used: dict[str, str] = {}  # outer layer -> speed source

    def solder_mask(self, layer: str) -> StackupLayer | None:
        """The stackup's mask on an outer layer with the values of the constraints put in; the middle
        of a range where neither gives a value."""
        found, given = super().solder_mask(layer), self._mask
        if given is None or not self.is_outer(layer):
            return found
        found = found or StackupLayer(name="solder_mask", type="Solder Mask")
        thickness = given.thickness.value if given.thickness else None
        thickness = _nominal("thickness", thickness, found.thickness, given.thickness_range)
        eps_r = _nominal("eps_r", given.eps_r, found.epsilon_r, given.eps_r_range)
        return found.model_copy(
            update={"thickness": self._at.get("thickness", thickness), "epsilon_r": self._at.get("eps_r", eps_r)}
        )

    def corners(self, always: bool = False) -> list[SolvedDelays]:
        """The same board at each end of the mask's tolerance, both sides alike; empty without a range
        or, unless `always`, when no layer used so far has a solved speed."""
        if self._mask is None or not (self._solved or always):
            return []
        spans = [("thickness", self._mask.thickness_range), ("eps_r", self._mask.eps_r_range)]
        axes = [[(what, v) for v in dict.fromkeys(span)] for what, span in spans if span is not None]
        if not axes:
            return []
        return [SolvedDelays(self.board, self._mask, dict(at), self) for at in product(*axes)]

    def tolerance(self) -> str:
        """The mask range in words, e.g. "thickness 0.0127 to 0.0254 mm"."""
        given = self._mask
        parts: list[str] = []
        if given and (t := given.thickness_range):
            parts.append(f"thickness {t[0]:g} to {t[1]:g} mm")
        if given and (e := given.eps_r_range):
            parts.append(f"eps_r {e[0]:g} to {e[1]:g}")
        return ", ".join(parts)

    def _mask_origin(self, layer: str) -> str:
        """Which mask values come from the constraints, what they replace, and their source."""
        given, found = self._mask, super().solder_mask(layer)
        if given is None:
            return ""
        parts: list[str] = []
        old_t, old_e = (found.thickness, found.epsilon_r) if found else (None, None)
        if given.thickness is not None:
            parts.append(_origin("thickness", given.thickness.value, old_t, " mm", str(given.thickness.source)))
        elif given.min_thickness is not None and not old_t:
            parts.append(f"thickness from the middle of its range: {given.min_thickness.source}")
        if given.eps_r is not None:
            parts.append(_origin("eps_r", given.eps_r, old_e, "", str(given.source)))
        elif given.min_eps_r is not None and not old_e:
            parts.append(f"eps_r from the middle of its range: {given.source}")
        if not given.verified or any(not lim.verified for _, lim in given.limits()):
            parts.append("not verified")
        return f" ({', '.join(parts)})" if parts else ""

    def _section(self, layer: str, width: float) -> tuple[OuterSection, str | None] | None:
        key = (layer, width)
        if key not in self._sections:
            self._sections[key] = outer_section(self, layer, width)
        return self._sections[key]

    def _copper(self, net: str, layer: str) -> Floats | None:
        if self._tracks is None:
            rows: dict[tuple[str, str], list[tuple[float, ...]]] = defaultdict(list)
            paths = [
                (t.net, t.layer, t.width, ((t.start.x, t.start.y), (t.end.x, t.end.y))) for t in self.board.segments
            ]
            arcs = [
                (t.net, t.layer, t.width, ((t.start.x, t.start.y), (t.mid.x, t.mid.y), (t.end.x, t.end.y)))
                for t in self.board.arcs
            ]
            for name, la, width, path in [*paths, *arcs]:
                if name and partner(name, self._names):
                    rows[(name, la)] += [(*a, *b, width / 2) for a, b in pairwise(polyline(path))]
            self._tracks = {k: np.asarray(v, dtype=np.float64) for k, v in rows.items()}
        return self._tracks.get((net, layer))

    def segment_ps_per_mm(self, net: str, layer: str, width: float, path: tuple[XY, ...]) -> float | None:
        key = (net, layer, width, path)
        if key not in self._known:
            self._known[key] = self._solve(net, layer, width, path)
        return self._known[key]

    def _solvable(self, layer: str, width: float) -> OuterSection | None:
        """The section of a trace whose speed is solved; None: inner layer or incomplete stackup."""
        got = self._section(layer, width) if self.is_outer(layer) else None
        return None if got is None or got[1] is not None else got[0]

    def line_ps_per_mm(self, layer: str, width: float, gap: float | None = None) -> float | None:
        """Speed of a trace of this width alone, or beside its pair partner at `gap` (odd mode); inner
        layers and layers without mask data: the closed form."""
        got = self._section(layer, width) if self.is_outer(layer) else None
        if got is None:
            return self.track_ps_per_mm(layer, width)
        section, missing = got
        if missing is not None:
            self._used[layer] = f"{MICROSTRIP_SOURCE}: {missing.split(': ', 1)[1].split(', solved')[0]}"
            return self.track_ps_per_mm(layer, width)
        if layer not in self._used:
            mask = f"mask {section.mask:g} mm eps_r {section.mask_eps_r:g}{self._mask_origin(layer)}"
            self._used[layer] = f"2D solve, {mask}"
        self._solved = True
        if gap is None or gap >= COUPLED_HEIGHTS * section.height:
            return _speed(section)
        return pair_speed(section, gap)

    def _solve(self, net: str, layer: str, width: float, path: tuple[XY, ...]) -> float | None:
        alone = self.line_ps_per_mm(layer, width)
        section = self._solvable(layer, width)
        if section is None or alone is None:
            return alone
        measured = self._partner_gaps(net, layer, width, path)
        if measured is None:
            return alone
        gaps, weights = measured
        speeds = [pair_speed(section, float(g)) if g < COUPLED_HEIGHTS * section.height else alone for g in gaps]
        total = float(weights.sum())
        return alone if total <= 0 else float(np.dot(speeds, weights)) / total

    def _partner_gaps(self, net: str, layer: str, width: float, path: tuple[XY, ...]) -> tuple[Floats, Floats] | None:
        """Gap to the pair partner along the track and the length each sample stands for."""
        key = (net, layer, width, path)
        if key not in self._gaps:
            other = partner(net, self._names)
            copper = self._copper(other, layer) if other else None
            if copper is None:
                self._gaps[key] = None
            else:
                points, weights = _samples(polyline(path))
                self._gaps[key] = (_distance(points, copper) - width / 2, weights)
        return self._gaps[key]

    def sources(self) -> str | None:
        """Where the speeds of the outer layers used so far come from, for the report."""
        if not self._used:
            return None
        order = self.board.copper_layers
        by_text: dict[str, list[str]] = defaultdict(list)
        for layer in sorted(self._used, key=order.index):
            by_text[self._used[layer]].append(layer)
        return "outer-layer speed: " + "; ".join(f"{', '.join(las)} {text}" for text, las in by_text.items())


def _nominal(what: str, given: float | None, stackup: float | None, span: tuple[float, float] | None) -> float | None:
    value = given or stackup
    if span is None:
        return value
    if not value:
        return (span[0] + span[1]) / 2
    if not span[0] - 1e-9 <= value <= span[1] + 1e-9:
        raise ConstraintsError(
            f"solder_mask: the stackup's {what} {value:g} lies outside the range {span[0]:g} to {span[1]:g}; "
            f"give {what} in solder_mask as well"
        )
    return value


def _origin(what: str, value: float, old: float | None, unit: str, source: str) -> str:
    instead = f" instead of the stackup's {old:g}{unit}" if old and abs(old - value) > 1e-9 else ""
    return f"{what} from constraints{instead}: {source}"


def _distance(points: Floats, rows: Floats) -> Floats:
    """Distance of each point to the nearest copper edge of the pieces (x1 y1 x2 y2 half-width)."""
    a, b, half = rows[:, :2], rows[:, 2:4], rows[:, 4]
    d = b - a
    n2 = np.maximum((d**2).sum(axis=1), 1e-18)
    rel = points[:, None, :] - a[None, :, :]
    t = np.clip((rel * d[None, :, :]).sum(axis=2) / n2, 0.0, 1.0)
    off = rel - t[:, :, None] * d[None, :, :]
    return (np.sqrt((off**2).sum(axis=2)) - half).min(axis=1)
