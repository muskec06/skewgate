# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Length and delay against hand-calculated values."""

import math
import re
from itertools import pairwise
from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.board import load_board
from skewgate.board.delay import StackupDelays, microstrip_eps_eff, ps_per_mm
from skewgate.board.kicad_drc import run_drc
from skewgate.board.length import arc_length, net_lengths, pad_to_pad
from skewgate.cli import app
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder

DATA = Path(__file__).parent / "data"

# Hand calculations (fixture stackup: 0.5 mm FR4 er 4.3, 0.035 mm copper):
# microstrip w=0.127 h=0.5: (1+12*0.5/0.127)^-0.5 = 0.143972; 0.04*(1-0.254)^2 = 0.022261
#   eps_eff = 2.65 + 1.65*0.166233 = 2.924284 -> sqrt/c = 5.70412 ps/mm
# stripline er 4.3: sqrt(4.3)/0.299792458 = 6.91694 ps/mm
# via F.Cu->In2.Cu, copper center to center: 0.0175 + 0.5 + 0.035 + 0.5 + 0.0175 = 1.07 mm
MICRO_PS = 5.70412
STRIP_PS = 6.91694


def test_formulas() -> None:
    assert microstrip_eps_eff(4.3, 0.5, 0.127) == pytest.approx(2.924284, rel=1e-5)
    # w/h >= 1: (1 + 6)^-0.5 = 0.377964 -> 2.65 + 1.65*0.377964 = 3.273641
    assert microstrip_eps_eff(4.3, 0.1, 0.2) == pytest.approx(3.273641, rel=1e-5)
    assert ps_per_mm(1.0) == pytest.approx(3.335641, rel=1e-6)
    assert arc_length((0, 0), (1, 1), (2, 0)) == pytest.approx(math.pi)
    assert arc_length((2, 0), (1, 1), (0, 0)) == pytest.approx(math.pi)
    assert arc_length((1, 0), (0, -1), (0, 1)) == pytest.approx(1.5 * math.pi)  # 270 deg sweep
    assert arc_length((0, 0), (1, 0), (2, 0)) == pytest.approx(2.0)


def test_stackup_delays() -> None:
    d = StackupDelays(BoardBuilder().build())
    assert d.track_ps_per_mm("F.Cu", 0.127) == pytest.approx(MICRO_PS, rel=1e-5)
    assert d.track_ps_per_mm("In2.Cu", 0.127) == pytest.approx(STRIP_PS, rel=1e-5)
    assert d.is_outer("B.Cu") and not d.is_outer("In1.Cu")
    assert d.via_length("F.Cu", "In2.Cu") == pytest.approx(1.07)
    assert d.via_length("F.Cu", "B.Cu") == pytest.approx(1.605)  # 0.0175 + 3*0.5 + 2*0.035 + 0.0175
    assert d.via_ps("F.Cu", "In2.Cu") == pytest.approx(1.07 * STRIP_PS, rel=1e-5)


def test_via_path_with_die_length() -> None:
    b = BoardBuilder().pad("U1", "1", "N", (0, 0), die_length=1.0).pad("U2", "1", "N", (20, 0))
    b.track("N", [(0, 0), (10, 0)]).via("N", (10, 0)).track("N", [(10, 0), (20, 0)], layer="In2.Cu")
    b.via("N", (20, 0))
    r = pad_to_pad(b.build(), "N", ("U1", "1"), ("U2", "1"))
    assert r is not None
    assert (r.track_mm, r.via_mm, r.die_mm, r.vias) == pytest.approx((20.0, 2.14, 1.0, 2))
    assert r.length_mm == pytest.approx(23.14)
    assert r.delay_ps == pytest.approx(10 * MICRO_PS + 10 * STRIP_PS + 2.14 * STRIP_PS, rel=1e-5)
    assert r.layers == ("F.Cu", "In2.Cu")


def test_t_junction_and_disconnected() -> None:
    b = BoardBuilder().pad("U1", "1", "N", (0, 0)).pad("U2", "1", "N", (5, 5)).pad("U3", "1", "N", (10, 0))
    b.track("N", [(0, 0), (10, 0)]).track("N", [(5, 0), (5, 5)])
    board = b.build()
    r = pad_to_pad(board, "N", ("U1", "1"), ("U2", "1"))
    assert r is not None and r.length_mm == pytest.approx(10.0)
    r = pad_to_pad(board, "N", ("U3", "1"), ("U2", "1"))
    assert r is not None and r.length_mm == pytest.approx(10.0)
    b.pad("U4", "1", "N", (30, 0))
    assert pad_to_pad(b.build(), "N", ("U1", "1"), ("U4", "1")) is None
    with pytest.raises(KeyError):
        pad_to_pad(board, "N", ("U1", "1"), ("U9", "1"))


def test_bus_fixture_lengths() -> None:
    rows = {r.net: r for r in net_lengths(FIXTURES["bus_matched"]().build())}
    for i in range(8):
        r = rows[f"DQ{i}"]
        assert r.path == f"U1.{i + 1}-U2.{i + 1}"
        assert r.length_mm == pytest.approx(30 + 0.1 * i)
    assert rows["DQ0"].delay_ps == pytest.approx(30 * MICRO_PS, rel=1e-5)
    skewed = {r.net: r for r in net_lengths(FIXTURES["bus_skewed"]().build())}
    assert skewed["DQ7"].length_mm == pytest.approx(40.7)


def test_real_file_path() -> None:
    # 10.04988 (F.Cu) + pi (arc) + 8 (In2.Cu) + 10.19804 (B.Cu) = 31.38949 tracks
    # vias: F->In2 0.0175+0.2104+0.0175+1.065+0.00875 = 1.31915; In2->B 0.00875+0.2104+0.0175 = 0.23665
    # die 1.25 -> 34.19529
    board = load_board(DATA / "four_layer.kicad_pcb")
    r = pad_to_pad(board, "DDR_DQ0", ("U1", "A1"), ("J1", "1"))
    assert r is not None
    assert r.track_mm == pytest.approx(31.38949, abs=1e-3)
    assert r.via_mm == pytest.approx(1.5558, abs=1e-4)
    assert r.length_mm == pytest.approx(34.19529, abs=1e-3)


def test_lengths_command() -> None:
    result = CliRunner().invoke(app, ["lengths", str(DATA / "four_layer.kicad_pcb"), "--net-pattern", "DDR_DQ*"])
    assert result.exit_code == 0
    assert "U1.A1-J1.1" in result.output and "34.195" in result.output
    assert "GND" not in result.output


def test_path_through_two_t_junctions() -> None:
    """Stubs from both pads meet a long track mid-span: the path uses only split nodes
    on that track (regression: reference board, D-035)."""
    b = BoardBuilder()
    b.pad("U1", "1", "N", (3, -2)).pad("U2", "1", "N", (7, -2))
    b.track("N", [(0, 0), (10, 0)], layer="F.Cu")
    b.track("N", [(3, -2), (3, 0)]).track("N", [(7, -2), (7, 0)])
    (row,) = net_lengths(b.build(), ["N"])
    assert row.length_mm == pytest.approx(8.0) and row.layers == ("F.Cu",)


def test_overlapping_meander_is_no_shortcut() -> None:
    """Neighbouring legs of a tight meander overlap in copper (0.15 mm pitch, 0.2 mm wide) while the
    centerline is one chain: the path follows the chain (regression: zynq7035-som arcs, D-147)."""
    b = BoardBuilder().pad("U1", "1", "N", (0, 0)).pad("U2", "1", "N", (0.45, 5))
    chain = [(0.0, 0.0), (0.0, 4.0), (0.15, 4.0), (0.15, 1.0), (0.3, 1.0), (0.3, 4.0), (0.45, 4.0), (0.45, 5.0)]
    for p, q in pairwise(chain):
        b.track("N", [p, q], width=0.2)
    (row,) = net_lengths(b.build(), ["N"])
    assert row.length_mm == pytest.approx(sum(math.dist(p, q) for p, q in pairwise(chain)))


# Track vertices and ends in the 0.4 mm pads of a 30 mm net: (points, our length, KiCad's length), D-167
PAD_ENTRY = [
    ([(0, 0), (30, 0)], 30.0, 30.0),
    ([(0, 0), (0.1, 0), (30, 0)], 30.0, 30.0),  # vertex in the pad: the first 0.1 mm still counts
    ([(0.1, 0), (30, 0)], 29.9, 29.9),  # a track that stops short is not extended
    ([(0, 0.1), (30, 0.1)], 30.0, 30.0),  # nor one that passes beside the center
    ([(0, 0), (0.1, 0.1), (30, 0.1)], 29.9 + math.sqrt(0.02), 30.0236),  # KiCad cuts the corner
]


def _pad_entry(points: list[tuple[float, float]]) -> BoardBuilder:
    b = BoardBuilder(planes=("In1.Cu",))
    b.pad("U1", "1", "A", (0, 0)).pad("U2", "1", "A", (30, 0))
    return b.track("A", points)


@pytest.mark.parametrize(("points", "ours", "kicad"), PAD_ENTRY)
def test_vertex_inside_a_pad(points: list[tuple[float, float]], ours: float, kicad: float) -> None:
    (row,) = net_lengths(_pad_entry(points).build(), ["A"])
    assert row.length_mm == pytest.approx(ours, abs=1e-6)
    assert row.delay_ps == pytest.approx(ours * MICRO_PS, rel=1e-4)
    assert abs(ours - kicad) < 0.05


@pytest.mark.kicad
@pytest.mark.parametrize(("points", "ours", "kicad"), PAD_ENTRY)
def test_vertex_inside_a_pad_in_kicad(
    tmp_path: Path, points: list[tuple[float, float]], ours: float, kicad: float
) -> None:
    board = _pad_entry(points).write(tmp_path / "a.kicad_pcb")
    rule = '(rule "l" (constraint length (max 1mm)) (condition "A.NetName == \'A\'"))'
    board.with_suffix(".kicad_dru").write_text(f"(version 1)\n{rule}\n")
    (text,) = [v.description for v in run_drc(board).violations if v.type == "length_out_of_range"]
    m = re.search(r"actual ([\d.]+) mm", text)
    assert m is not None and float(m.group(1)) == pytest.approx(kicad, abs=1e-3)


def test_two_tracks_through_a_pad() -> None:
    """A route through the pad of a third part (a termination resistor): both vertices lie in the pad."""
    b = BoardBuilder(planes=("In1.Cu",))
    b.pad("U1", "1", "A", (0, 0)).pad("R1", "1", "A", (10, 0), size=(1.0, 1.0)).pad("U2", "1", "A", (20, 0))
    b.track("A", [(0, 0), (9.7, 0)]).track("A", [(9.7, 0), (10.3, 0)]).track("A", [(10.3, 0), (20, 0)])
    path = pad_to_pad(b.build(), "A", ("U1", "1"), ("U2", "1"))
    assert path is not None and path.length_mm == pytest.approx(20.0)  # 19.4 mm before D-167
