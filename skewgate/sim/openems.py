# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""openEMS wrapper: write the solver input, run `openEMS` as a subprocess, read probes.

openEMS is GPL; skewgate never links it. It writes the solver XML itself
(CSXCAD/openEMS input layout as documented by the openEMS project), runs the
executable, and reads the plain-text probe files it writes. Geometry here is a
single microstrip section over a ground plane: a lumped 50 ohm source port at
x = 0, a lumped load at x = length, voltage and current probes at the port.

Closed-form reference: Hammerstad 1975 / Pozar, Microwave Engineering 4th ed.,
eq. 3.196 (microstrip Z0 from eps_eff and w/h); eps_eff as skewgate.board.delay.

Repeatability (phase-19/01): openEMS tests its energy end criterion on a wall-clock interval, so
the last time step, and with it the probe length, varies from run to run (77 or 85 samples on the
same section; Z0 80.86 vs 81.10 ohm). The run goes to a tighter END_CRITERIA and the probes are cut
after the last sample above SETTLED of their peak, a point that depends on the signal alone.
"""

from __future__ import annotations

import cmath
import math
import shutil
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from itertools import pairwise
from pathlib import Path

from skewgate.board.delay import StackupDelays, microstrip_eps_eff
from skewgate.board.model import Board

C0_MM_PER_S = 299_792_458_000.0
Z0_SOURCE = "Hammerstad 1975; Pozar, Microwave Engineering 4th ed., eq. 3.196"
PORT_R = 50.0
PML_CELLS = 8
PML = f"PML_{PML_CELLS}"
END_CRITERIA = 1e-6  # field energy relative to its peak; the run always passes SETTLED
SETTLED = 3e-5  # probe amplitude relative to its peak after which samples are dropped


class OpenEmsError(RuntimeError):
    """openEMS failed or its output could not be read."""


def find_openems() -> str | None:
    return shutil.which("openEMS")


@dataclass(frozen=True)
class Microstrip:
    """A straight microstrip section; lengths in mm."""

    width: float
    length: float
    height: float  # dielectric between trace and ground
    eps_r: float
    copper: float = 0.035

    @property
    def eps_eff(self) -> float:
        return microstrip_eps_eff(self.eps_r, self.height, self.width)

    @property
    def z0(self) -> float:
        """Closed-form characteristic impedance (ohm), zero-thickness strip."""
        u = self.width / self.height
        e = self.eps_eff
        if u <= 1:
            return 60 / math.sqrt(e) * math.log(8 / u + u / 4)
        return 120 * math.pi / (math.sqrt(e) * (u + 1.393 + 0.667 * math.log(u + 1.444)))


def microstrip_from_board(board: Board, layer: str, width: float, length: float) -> Microstrip | None:
    """Section on an outer layer of the board, height and eps_r from its stackup; None if not outer
    or the stackup lacks data (stripline sections come with net selection, phase-5/02)."""
    got = StackupDelays(board).outer_dielectric(layer)
    if got is None:
        return None
    h, er = got
    cu = next((la.thickness for la in (board.stackup.layers if board.stackup else ()) if la.name == layer), None)
    return Microstrip(width=width, length=length, height=h, eps_r=er, copper=cu or 0.035)


def grid_lines(lo: float, hi: float, step: float, fixed: list[float]) -> list[float]:
    """Grid lines from lo to hi at most `step` apart, through every fixed coordinate."""
    pts = sorted({round(v, 6) for v in [lo, hi, *fixed] if lo <= v <= hi})
    out: list[float] = []
    for a, b in pairwise(pts):
        n = max(1, math.ceil((b - a) / step - 1e-9))
        out += [round(a + (b - a) * k / n, 6) for k in range(n)]
    return [*out, pts[-1]]


@dataclass(frozen=True)
class Mesh:
    x: list[float]
    y: list[float]
    z: list[float]


def graded_lines(start: float, end: float, d0: float, dmax: float, ratio: float = 1.4) -> list[float]:
    """Lines from `start` toward `end` (either direction), `start` excluded, `end` included: cells
    grow from d0 by `ratio` up to dmax, then all are scaled down to end exactly on `end`."""
    span = abs(end - start)
    cells: list[float] = []
    d = d0
    while sum(cells) < span - 1e-9:
        d = min(d * ratio, dmax)
        cells.append(d)
    k = span / sum(cells) if cells else 1.0
    sign = 1.0 if end >= start else -1.0
    out: list[float] = []
    pos = start
    for c in cells:
        pos += sign * c * k
        out.append(round(pos, 6))
    if out:
        out[-1] = round(end, 6)
    return out


def _axis(inner: list[float], d_lo: float, d_hi: float, side: float, dmax: float) -> list[float]:
    """Inner lines, graded margins of `side` on both ends, then PML_CELLS cells of the outer size."""
    lo = graded_lines(inner[0], inner[0] - side, d_lo, dmax)
    hi = graded_lines(inner[-1], inner[-1] + side, d_hi, dmax)
    d_out_lo = abs(lo[-1] - lo[-2]) if len(lo) > 1 else dmax
    d_out_hi = abs(hi[-1] - hi[-2]) if len(hi) > 1 else dmax
    pml_lo = [round(lo[-1] - d_out_lo * k, 6) for k in range(1, PML_CELLS + 1)]
    pml_hi = [round(hi[-1] + d_out_hi * k, 6) for k in range(1, PML_CELLS + 1)]
    return sorted({*pml_lo, *lo, *inner, *hi, *pml_hi})


def mesh(ms: Microstrip, f_max: float) -> Mesh:
    """Graded rectilinear mesh (D-057): width/10 across the strip, height/8 through the substrate,
    length/20 (at most lambda/20) along the line; cells grow by 1.4 up to lambda/20 over a margin
    of 10 * height + width, then PML_CELLS absorbing cells on every open side."""
    lam = C0_MM_PER_S / f_max / math.sqrt(ms.eps_r)
    coarse = lam / 20
    side = 10 * ms.height + ms.width
    w2 = ms.width / 2
    dx = min(coarse, ms.length / 20)
    x = _axis(grid_lines(0.0, ms.length, dx, []), dx, dx, side, coarse)
    fy = ms.width / 10
    y = _axis(grid_lines(-w2 - ms.height, w2 + ms.height, fy, [-w2, w2]), fy, fy, side, coarse)
    fz = ms.height / 8
    z_in = grid_lines(0.0, ms.height + ms.copper, fz, [ms.height])
    z_up = graded_lines(z_in[-1], z_in[-1] + side, fz, coarse)
    d_top = abs(z_up[-1] - z_up[-2]) if len(z_up) > 1 else coarse
    z = sorted({*z_in, *z_up, *(round(z_up[-1] + d_top * k, 6) for k in range(1, PML_CELLS + 1))})
    return Mesh(x, y, z)


def z0_line(ms: Microstrip, f_max: float) -> Microstrip:
    """The same cross-section with a length that puts two full |Z_in| swings between 1 GHz and
    f_max: Z0 is a property of the cross-section, so a short board section is solved long."""
    v = C0_MM_PER_S / math.sqrt(ms.eps_eff)
    span = max(f_max - 1e9, 1e9)
    return replace(ms, length=round(v / span, 3))  # swing period v / (2 L) = span / 2


def solved_z0(res: SimResult, f_lo: float = 1e9) -> float:
    """Line Z0 from |Z_in| of a loaded line: it swings between Z_L and Z0**2 / Z_L, so over a band
    holding a full period sqrt(min * max) is Z0 (D-057)."""
    band = [abs(z) for f, z in zip(res.freqs, res.z_in, strict=True) if f >= f_lo]
    if not band:
        raise OpenEmsError("no frequencies above the band start")
    return math.sqrt(min(band) * max(band))


def add_box(parent: ET.Element, p1: tuple[float, float, float], p2: tuple[float, float, float], prio: int) -> None:
    prims = ET.SubElement(parent, "Primitives")
    box = ET.SubElement(prims, "Box", Priority=str(prio))
    ET.SubElement(box, "P1", X=f"{p1[0]:g}", Y=f"{p1[1]:g}", Z=f"{p1[2]:g}")
    ET.SubElement(box, "P2", X=f"{p2[0]:g}", Y=f"{p2[1]:g}", Z=f"{p2[2]:g}")


def build_xml(ms: Microstrip, f_max: float, load_r: float, timesteps: int = 1_000_000) -> ET.ElementTree[ET.Element]:
    """openEMS input for the microstrip section (units: mm, DeltaUnit 1e-3 m)."""
    m = mesh(ms, f_max)
    root = ET.Element("openEMS")
    fdtd = ET.SubElement(
        root, "FDTD", NumberOfTimesteps=str(timesteps), endCriteria=f"{END_CRITERIA:g}", f_max=f"{f_max:g}"
    )
    ET.SubElement(fdtd, "Excitation", Type="0", f0=f"{f_max / 2:g}", fc=f"{f_max / 2:g}")
    ET.SubElement(fdtd, "BoundaryCond", xmin=PML, xmax=PML, ymin=PML, ymax=PML, zmin="PEC", zmax=PML)
    csx = ET.SubElement(root, "ContinuousStructure", CoordSystem="0")
    props = ET.SubElement(csx, "Properties")
    h, w2, t = ms.height, ms.width / 2, ms.copper
    x0, x1 = m.x[0], m.x[-1]
    sub = ET.SubElement(props, "Material", Name="substrate")
    ET.SubElement(sub, "Property", Epsilon=f"{ms.eps_r:g}")
    add_box(sub, (x0, m.y[0], 0.0), (x1, m.y[-1], h), 0)
    metal = ET.SubElement(props, "Metal", Name="trace")
    add_box(metal, (0.0, -w2, h), (ms.length, w2, h + t), 10)
    port = ET.SubElement(props, "LumpedElement", Name="port_R", Direction="2", Caps="1", R=f"{PORT_R:g}")
    add_box(port, (0.0, -w2, 0.0), (0.0, w2, h), 5)
    load = ET.SubElement(props, "LumpedElement", Name="load_R", Direction="2", Caps="1", R=f"{load_r:g}")
    add_box(load, (ms.length, -w2, 0.0), (ms.length, w2, h), 5)
    exc = ET.SubElement(props, "Excitation", Name="port_excite", Type="0", Excite="0,0,-1")
    add_box(exc, (0.0, -w2, 0.0), (0.0, w2, h), 5)
    ut = ET.SubElement(props, "ProbeBox", Name="port_ut", Type="0", Weight="-1")
    add_box(ut, (0.0, 0.0, 0.0), (0.0, 0.0, h), 0)
    xi = next(v for v in m.x if v > 0)  # first grid line into the line: current next to the port
    it = ET.SubElement(props, "ProbeBox", Name="port_it", Type="1", Weight="1", NormDir="0")
    add_box(it, (xi, -w2 - h / 2, h / 2), (xi, w2 + h / 2, h + t + h / 2), 0)
    grid = ET.SubElement(csx, "RectilinearGrid", DeltaUnit="0.001", CoordSystem="0")
    for tag, vals in (("XLines", m.x), ("YLines", m.y), ("ZLines", m.z)):
        ET.SubElement(grid, tag).text = ",".join(f"{v:g}" for v in vals)
    return ET.ElementTree(root)


def read_probe(path: Path) -> tuple[list[float], list[float]]:
    """(time s, value) from an openEMS text probe; lines starting with % are comments."""
    ts: list[float] = []
    vs: list[float] = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("%"):
            continue
        parts = line.replace(",", " ").split()
        try:
            ts.append(float(parts[0]))
            vs.append(float(parts[1]))
        except (IndexError, ValueError) as exc:
            raise OpenEmsError(f"{path.name}: cannot read line {line!r}") from exc
    if len(ts) < 2:
        raise OpenEmsError(f"{path.name}: no samples")
    return ts, vs


def dft(ts: list[float], vs: list[float], freqs: list[float]) -> list[complex]:
    """Discrete Fourier transform of a sampled signal at the given frequencies (Hz)."""
    dt = ts[1] - ts[0]
    return [sum(v * cmath.exp(-2j * math.pi * f * t) for t, v in zip(ts, vs, strict=True)) * dt for f in freqs]


def input_impedance(u: list[complex], i: list[complex]) -> list[complex]:
    return [uu / ii if ii != 0 else complex("inf") for uu, ii in zip(u, i, strict=True)]


def s11(z_in: list[complex], z_ref: float = PORT_R) -> list[complex]:
    return [(z - z_ref) / (z + z_ref) for z in z_in]


def settled_length(u: list[float], i: list[float], n: int, rel: float = SETTLED) -> int:
    """Samples up to and including the last one where |u| or |i| exceeds `rel` of its peak."""
    peak_u = max((abs(x) for x in u[:n]), default=0.0)
    peak_i = max((abs(x) for x in i[:n]), default=0.0)
    for k in range(n - 1, -1, -1):
        if abs(u[k]) > rel * peak_u or abs(i[k]) > rel * peak_i:
            return k + 1
    return n


@dataclass(frozen=True)
class SimResult:
    freqs: list[float]
    z_in: list[complex]
    seconds: float


def run(ms: Microstrip, f_max: float, load_r: float, work: Path, timeout_s: float = 3600) -> SimResult:
    """Write, run and read one simulation in `work`. Raises OpenEmsError."""
    import time

    exe = find_openems()
    if exe is None:
        raise OpenEmsError("openEMS not found on PATH")
    work.mkdir(parents=True, exist_ok=True)
    xml = work / "microstrip.xml"
    build_xml(ms, f_max, load_r).write(xml, encoding="utf-8", xml_declaration=True)
    start = time.perf_counter()
    try:
        proc = subprocess.run([exe, xml.name], cwd=work, capture_output=True, text=True, timeout=timeout_s, check=False)
    except subprocess.TimeoutExpired as exc:
        raise OpenEmsError(f"openEMS timed out after {timeout_s:g} s") from exc
    if proc.returncode != 0:
        raise OpenEmsError(f"openEMS exit {proc.returncode}: {proc.stderr.strip()[-300:]}")
    tu, u = read_probe(work / "port_ut")
    ti, i = read_probe(work / "port_it")
    n = settled_length(u, i, min(len(tu), len(ti)))
    freqs = [f_max * k / 20 for k in range(1, 21)]
    z = input_impedance(dft(tu[:n], u[:n], freqs), dft(ti[:n], i[:n], freqs))
    return SimResult(freqs, z, time.perf_counter() - start)
