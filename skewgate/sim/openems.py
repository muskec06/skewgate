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
"""

from __future__ import annotations

import cmath
import math
import shutil
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

from skewgate.board.delay import StackupDelays, microstrip_eps_eff
from skewgate.board.model import Board

C0_MM_PER_S = 299_792_458_000.0
Z0_SOURCE = "Hammerstad 1975; Pozar, Microwave Engineering 4th ed., eq. 3.196"
PORT_R = 50.0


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


def _lines(lo: float, hi: float, step: float, fixed: list[float]) -> list[float]:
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


def mesh(ms: Microstrip, f_max: float) -> Mesh:
    """Rectilinear mesh: lambda/20 at f_max in the dielectric, finer across the strip."""
    lam = C0_MM_PER_S / f_max / math.sqrt(ms.eps_r)
    coarse = lam / 20
    fine = min(ms.width / 4, ms.height / 4)
    side = 10 * ms.height + ms.width
    w2 = ms.width / 2
    x = _lines(-side, ms.length + side, coarse, [0.0, ms.length])
    y_inner = _lines(-w2 - ms.height, w2 + ms.height, fine, [-w2, w2])
    y = sorted({*_lines(-side, side, coarse, [y_inner[0], y_inner[-1]]), *y_inner})
    z = sorted(
        {
            *_lines(0.0, ms.height, ms.height / 4, []),
            *_lines(ms.height, ms.height + side, coarse, [ms.height + ms.copper]),
        }
    )
    return Mesh(x, y, z)


def _box(parent: ET.Element, p1: tuple[float, float, float], p2: tuple[float, float, float], prio: int) -> None:
    prims = ET.SubElement(parent, "Primitives")
    box = ET.SubElement(prims, "Box", Priority=str(prio))
    ET.SubElement(box, "P1", X=f"{p1[0]:g}", Y=f"{p1[1]:g}", Z=f"{p1[2]:g}")
    ET.SubElement(box, "P2", X=f"{p2[0]:g}", Y=f"{p2[1]:g}", Z=f"{p2[2]:g}")


def build_xml(ms: Microstrip, f_max: float, load_r: float, timesteps: int = 60000) -> ET.ElementTree[ET.Element]:
    """openEMS input for the microstrip section (units: mm, DeltaUnit 1e-3 m)."""
    m = mesh(ms, f_max)
    root = ET.Element("openEMS")
    fdtd = ET.SubElement(root, "FDTD", NumberOfTimesteps=str(timesteps), endCriteria="1e-5", f_max=f"{f_max:g}")
    ET.SubElement(fdtd, "Excitation", Type="0", f0=f"{f_max / 2:g}", fc=f"{f_max / 2:g}")
    ET.SubElement(
        fdtd, "BoundaryCond", xmin="PML_8", xmax="PML_8", ymin="PML_8", ymax="PML_8", zmin="PEC", zmax="PML_8"
    )
    csx = ET.SubElement(root, "ContinuousStructure", CoordSystem="0")
    props = ET.SubElement(csx, "Properties")
    h, w2, t = ms.height, ms.width / 2, ms.copper
    x0, x1 = m.x[0], m.x[-1]
    sub = ET.SubElement(props, "Material", Name="substrate")
    ET.SubElement(sub, "Property", Epsilon=f"{ms.eps_r:g}")
    _box(sub, (x0, m.y[0], 0.0), (x1, m.y[-1], h), 0)
    metal = ET.SubElement(props, "Metal", Name="trace")
    _box(metal, (0.0, -w2, h), (ms.length, w2, h + t), 10)
    port = ET.SubElement(props, "LumpedElement", Name="port_R", Direction="2", Caps="1", R=f"{PORT_R:g}")
    _box(port, (0.0, -w2, 0.0), (0.0, w2, h), 5)
    load = ET.SubElement(props, "LumpedElement", Name="load_R", Direction="2", Caps="1", R=f"{load_r:g}")
    _box(load, (ms.length, -w2, 0.0), (ms.length, w2, h), 5)
    exc = ET.SubElement(props, "Excitation", Name="port_excite", Type="0", Excite="0,0,-1")
    _box(exc, (0.0, -w2, 0.0), (0.0, w2, h), 5)
    ut = ET.SubElement(props, "ProbeBox", Name="port_ut", Type="0", Weight="-1")
    _box(ut, (0.0, 0.0, 0.0), (0.0, 0.0, h), 0)
    xi = next(v for v in m.x if v > 0)  # first grid line into the line: current next to the port
    it = ET.SubElement(props, "ProbeBox", Name="port_it", Type="1", Weight="1", NormDir="0")
    _box(it, (xi, -w2 - h / 2, h / 2), (xi, w2 + h / 2, h + t + h / 2), 0)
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
    n = min(len(tu), len(ti))
    freqs = [f_max * k / 20 for k in range(1, 21)]
    z = input_impedance(dft(tu[:n], u[:n], freqs), dft(ti[:n], i[:n], freqs))
    return SimResult(freqs, z, time.perf_counter() - start)
