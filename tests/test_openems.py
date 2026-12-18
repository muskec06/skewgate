# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""openEMS wrapper: input generation and output reading without openEMS; one slow run with it."""

import math
from itertools import pairwise
from pathlib import Path

import pytest

from skewgate.sim.openems import (
    Microstrip,
    OpenEmsError,
    SimResult,
    build_xml,
    dft,
    find_openems,
    mesh,
    microstrip_from_board,
    read_probe,
    run,
    s11,
    settled_length,
    solved_z0,
    z0_line,
)

MS = Microstrip(width=3.0, length=30.0, height=1.6, eps_r=4.3)


def test_closed_form_z0() -> None:
    # classic 50 ohm FR4 microstrip: 3.0 mm on 1.6 mm, eps_r 4.3 (Pozar example range)
    assert MS.z0 == pytest.approx(50.0, abs=1.5)
    narrow = Microstrip(width=0.1, length=10, height=0.186, eps_r=4.5)
    # w/h 0.54: eps_eff 3.15, Z0 = 60/sqrt(3.15) * ln(8/0.538 + 0.538/4) = 91.6 ohm (zero thickness)
    assert narrow.z0 == pytest.approx(91.6, abs=0.5)


def test_mesh_and_xml() -> None:
    m = mesh(MS, 10e9)
    lam20 = 299_792_458_000.0 / 10e9 / math.sqrt(4.3) / 20
    assert max(b - a for a, b in zip(m.x, m.x[1:], strict=False)) <= lam20 + 1e-6
    assert {-1.5, 1.5} <= set(m.y) and 1.6 in m.z and 0.0 in m.z
    root = build_xml(MS, 10e9, load_r=50.0).getroot()
    assert root.tag == "openEMS" and root.find("FDTD/BoundaryCond") is not None
    names = [e.get("Name") for e in root.iter() if e.get("Name")]
    assert names == ["substrate", "trace", "port_R", "load_R", "port_excite", "port_ut", "port_it"]
    assert root.find("ContinuousStructure/RectilinearGrid").get("DeltaUnit") == "0.001"  # type: ignore[union-attr]


def test_probe_and_dft(tmp_path: Path) -> None:
    f = 1e9
    ts = [k * 1e-12 for k in range(20000)]
    (tmp_path / "p").write_text(
        "% time voltage\n" + "\n".join(f"{t:.6e}\t{math.cos(2 * math.pi * f * t):.9e}" for t in ts)
    )
    t, v = read_probe(tmp_path / "p")
    (u,) = dft(t, v, [f])
    assert abs(u) == pytest.approx(len(ts) * 1e-12 / 2, rel=1e-3)
    assert s11([50 + 0j, 100 + 0j]) == [0j, pytest.approx(1 / 3)]
    (tmp_path / "bad").write_text("% only a header\n")
    with pytest.raises(OpenEmsError):
        read_probe(tmp_path / "bad")


def test_missing_openems(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(OpenEmsError, match="not found"):
        run(MS, 10e9, 50.0, tmp_path / "w")


@pytest.mark.slow
@pytest.mark.skipif(find_openems() is None, reason="openEMS not installed")
def test_microstrip_against_closed_form(tmp_path: Path) -> None:
    """The line impedance read from the solve is within 5 % of the closed form.

    |Z_in| of a line with load Z_L swings between Z_L and Z0**2 / Z_L, so over a band holding a
    full period sqrt(min * max) is the line's Z0; lumped-port parasitics add a ripple of about
    +-10 % that this reading does not depend on (D-057).
    """
    res = run(z0_line(MS, 6e9), 6e9, MS.z0, tmp_path / "w")
    z0 = solved_z0(res)
    assert abs(z0 - MS.z0) / MS.z0 < 0.05, (z0, [abs(z) for z in res.z_in])


def test_from_board() -> None:
    from tests.fixtures.builder import BoardBuilder

    board = BoardBuilder().build()  # 0.5 mm dielectrics, eps_r 4.3
    ms = microstrip_from_board(board, "F.Cu", 0.2, 10.0)
    assert ms is not None and (ms.height, ms.eps_r, ms.copper) == (0.5, 4.3, 0.035)
    assert microstrip_from_board(board, "In1.Cu", 0.2, 10.0) is None


def test_graded_mesh_small_section() -> None:
    """A 0.7 mm breakout section still gets cells along the line, smooth grading and room for
    the PML outside the 10 * h + w margin (D-057)."""
    ms = Microstrip(width=0.1, length=0.7, height=0.074, eps_r=3.9)
    m = mesh(ms, 5e9)
    for axis in (m.x, m.y, m.z):
        cells = [b - a for a, b in pairwise(axis)]
        assert all(c > 0 for c in cells)
        assert all(max(a, b) / min(a, b) <= 1.6 for a, b in pairwise(cells))
    assert sum(1 for v in m.x if 0 < v < 0.7) >= 10
    side = 10 * 0.074 + 0.1
    assert m.y[8] < -0.05 - side + 1e-6 and m.y[-9] > 0.05 + side - 1e-6


def test_z0_line_and_solved_z0() -> None:
    long = z0_line(Microstrip(width=0.1, length=0.7, height=0.074, eps_r=3.9), 5e9)
    v = 299_792_458_000.0 / math.sqrt(long.eps_eff)
    assert long.length == pytest.approx(v / 4e9, abs=1e-3)  # two swings in 1..5 GHz
    res = SimResult([1e9, 2e9, 3e9], [complex(40, 0), complex(90, 5), complex(60, 0)], 0.0)
    assert solved_z0(res) == pytest.approx(math.sqrt(40 * abs(complex(90, 5))))


def test_settled_length_ignores_how_far_the_run_went() -> None:
    """The cut depends on the signal, not on where openEMS stopped (phase-19/01)."""
    u = [0.0, 1.0, -0.5, 0.1, 1e-3, 1e-6, 0.0]
    i = [0.0, 0.02, 0.01, 1e-5, 1e-7, 0.0, 0.0]
    assert settled_length(u, i, 7) == 5
    assert settled_length(u + [1e-7] * 10, i + [0.0] * 10, 17) == 5
    assert settled_length([0.0] * 3, [0.0] * 3, 3) == 3
