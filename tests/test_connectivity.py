# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Connectivity graph and the t1.open_net check."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from skewgate.board import load_board
from skewgate.board.graph import Item, connectivity, net_items, touches
from skewgate.board.model import Fill, Point, Segment
from skewgate.checks.registry import CheckResult, CheckSpec
from skewgate.checks.t1.open_net import open_net
from skewgate.constraints import Constraints
from skewgate.pipeline import run_pipeline
from skewgate.report import summary
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.large import large_board

DATA = Path(__file__).parent / "data"


def _run(b: BoardBuilder) -> CheckResult:
    result = open_net(b.build(), Constraints())
    assert isinstance(result, CheckResult)
    return result


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_fixtures(name: str) -> None:
    result = _run(FIXTURES[name]())
    if name == "open_net":
        assert len(result.findings) == 1
        f = result.findings[0]
        assert (f.subject, f.x, f.y, f.measured, f.limit) == ("RST", 10.0, 5.0, 2.0, 1.0)
        assert "C1.1" in f.message and "U1.1" in f.message
        assert result.note == "connections: 1 complete, 1 open"
    else:
        assert result.findings == []


def test_bus_matched_counts() -> None:
    assert _run(FIXTURES["bus_matched"]()).note == "connections: 8 complete, 0 open"


def test_layer_change_needs_via() -> None:
    b = BoardBuilder().pad("U1", "1", "N", (0, 0)).pad("U2", "1", "N", (10, 0), layer="B.Cu")
    b.track("N", [(0, 0), (5, 0)]).track("N", [(5, 0), (10, 0)], layer="B.Cu")
    assert len(_run(b).findings) == 1  # F.Cu and B.Cu tracks meet at x=5 without a via
    b.via("N", (5, 0))
    assert _run(b).findings == []


def test_blind_via_span_and_t_junction() -> None:
    b = BoardBuilder(copper=6).pad("U1", "1", "N", (0, 0)).pad("U2", "1", "N", (10, 3))
    b.track("N", [(0, 0), (4, 0)]).via("N", (4, 0), span=("F.Cu", "In2.Cu"))
    b.track("N", [(4, 0), (10, 0)], layer="In3.Cu")  # In3 is outside the via span
    b.track("N", [(10, 0), (10, 3)], layer="In3.Cu")
    assert len(_run(b).findings) == 1
    b.via("N", (10, 3), span=("In3.Cu", "F.Cu"))  # in-pad via
    b.track("N", [(6, 0), (6, -2)], layer="In2.Cu")  # spur ends on the In3 track: wrong layer
    assert len(_run(b).findings) == 1
    b.track("N", [(4, 0), (6, 0.0)], layer="In2.Cu")  # joins via to spur; spur meets In3? no
    b.via("N", (6, -2), span=("In2.Cu", "In3.Cu"))
    b.track("N", [(6, -2), (7, 0)], layer="In3.Cu")  # ends on the body of the In3 track (T-junction)
    assert _run(b).findings == []


def test_zone_joins_pads_and_vias() -> None:
    b = BoardBuilder().pad("U1", "1", "GND", (0, 0)).pad("U2", "1", "GND", (10, 0))
    b.via("GND", (0.5, 0)).track("GND", [(0, 0), (0.5, 0)])
    assert len(_run(b).findings) == 1
    b.via("GND", (10, 0.5)).track("GND", [(10, 0), (10, 0.5)])
    b.zone("GND", "In1.Cu", [(-1, -1), (11, -1), (11, 1), (-1, 1)])
    assert _run(b).findings == []


def test_through_hole_pads_and_arcs_on_real_file() -> None:
    board = load_board(DATA / "four_layer.kicad_pcb")
    graphs = {g.net: g for g in connectivity(board)}
    dq = graphs["DDR_DQ0"].pad_islands(board)
    assert len(dq) == 1 and {p.refdes for p in dq[0]} == {"U1", "J1"}


def test_summary_line(tmp_path: Path) -> None:
    path = FIXTURES["open_net"]().write(tmp_path / "open_net.kicad_pcb")
    report = run_pipeline(path, 1, specs=[CheckSpec("t1.open_net", 1, open_net)])
    text = summary(report)
    assert "connections: 1 complete, 1 open" in text
    assert report.exit_code() == 1


def test_large_board_is_connected() -> None:
    assert _run(large_board(2000)).note == "connections: 100 complete, 0 open"


def test_track_over_pad_and_overlapping_copper() -> None:
    """Reference-board cases (D-036): a track crossing a pad without ending in it, two
    track ends whose copper overlaps, and two overlapping same-net zones."""
    b = BoardBuilder()
    b.pad("U1", "1", "A", (5, 0), size=(0.3, 0.6)).pad("U2", "1", "A", (12, 0))
    b.track("A", [(0, 0), (10, 0)], width=0.15)  # passes through U1.1, ends short of U2.1
    b.track("A", [(10, 0.125), (12, 0.125)], width=0.15)  # ends 0.125 mm apart: copper overlaps
    b.pad("U1", "2", "P", (0, 5)).pad("U2", "2", "P", (20, 5))
    b.zone("P", "In2.Cu", [(-1, 4), (10.5, 4), (10.5, 6), (-1, 6)])
    b.zone("P", "In2.Cu", [(10, 4), (21, 4), (21, 6), (10, 6)])  # overlaps the first
    b.via("P", (0, 5)).via("P", (20, 5))
    graphs = {g.net: g for g in connectivity(b.build())}
    assert len(graphs["A"].islands) == 1
    assert len(graphs["P"].islands) == 1


def test_via_on_zone_edge_joins() -> None:
    """A via centred on the zone outline overlaps the fill (seen on data-center-dram-tester)."""
    zone = Item("zone", 0, frozenset({"In2.Cu"}), (0, 0, 10, 10), outline=((0, 0), (10, 0), (10, 10), (0, 10)))
    on_edge = Item("via", 0, frozenset({"In2.Cu"}), (9.75, 4.75, 10.25, 5.25), width=0.5, center=(10.0, 5.0))
    outside = Item("via", 1, frozenset({"In2.Cu"}), (10.5, 4.75, 11.0, 5.25), width=0.5, center=(10.75, 5.0))
    assert touches(zone, on_edge) and touches(on_edge, zone)
    assert not touches(zone, outside)


def test_via_overlapping_pad_edge_joins() -> None:
    """Via ring overlapping a pad edge joins it (seen on ButterStick C36.1)."""
    pad = Item("pad", 0, frozenset({"B.Cu"}), (0, 0, 0.6, 0.6), center=(0.3, 0.3), half=(0.3, 0.3))
    near = Item("via", 0, frozenset({"B.Cu"}), (0.5, 0.1, 0.9, 0.5), width=0.4, center=(0.75, 0.3))
    far = Item("via", 1, frozenset({"B.Cu"}), (0.7, 0.1, 1.1, 0.5), width=0.4, center=(0.95, 0.3))
    assert touches(pad, near) and not touches(pad, far)


@pytest.mark.parametrize(
    ("angle", "corner", "at", "joined"),
    [
        (0.0, 0.0, (0.0, 0.55), False),  # 0.41 beside the long side
        (90.0, 0.0, (0.0, 0.55), True),  # on the end of the same pad when it is turned (polarfire-som)
        (90.0, 0.0, (0.0, 0.594), False),  # reaches 0.006 mm into it
        (45.0, 0.0, (0.38, -0.38), True),  # KiCad turns counter-clockwise, y points down
        (45.0, 0.0, (0.38, 0.38), False),
        (90.0, 0.14, (0.12, 0.55), True),  # beside an end with round corners
        (90.0, 0.14, (0.26, 0.52), False),  # rings past the corner's copper, but not past a square one
        (90.0, 0.0, (0.26, 0.52), True),
        (None, 0.0, (0.0, 0.55), False),  # angle not known: the inscribed circle (D-058)
    ],
)
def test_via_beside_a_long_pad(angle: float | None, corner: float, at: tuple[float, float], joined: bool) -> None:
    layers, box = frozenset({"F.Cu"}), (-1.0, -1.0, 1.0, 1.0)
    pad = Item("pad", 0, layers, box, center=(0.0, 0.0), half=(0.425, 0.14), angle=angle, corner=corner)
    via = Item("via", 0, layers, box, width=0.35, center=at)
    assert touches(via, pad) is joined and touches(pad, via) is joined


def _pad(
    at: tuple[float, float],
    half: tuple[float, float],
    angle: float | None = 0.0,
    corner: float = 0.0,
    shifted: tuple[float, float] | None = None,
    hole: float = 0.0,
) -> Item:
    layers, box = frozenset({"F.Cu"}), (-9.0, -9.0, 9.0, 9.0)
    return Item("pad", 0, layers, box, center=at, shifted=shifted, hole=hole, half=half, angle=angle, corner=corner)


LONG = _pad((0, 0), (1.0, 0.2))


@pytest.mark.parametrize(
    ("other", "joined"),
    [
        (_pad((0, 0.86), (1.0, 0.2)), False),  # 0.46 beside the long side: joined by the longer half side before
        (_pad((0, 0.39), (1.0, 0.2)), True),
        (_pad((0, 0.4), (1.0, 0.2)), True),  # edge on edge
        (_pad((0, 0.41), (1.0, 0.2)), False),
        (_pad((0, 0), (1.0, 0.2), 90.0), True),  # a cross: no corner of one lies in the other
        (_pad((0, 0), (0.1, 0.1)), True),  # inside
        (_pad((0, 0), (1.0, 0.2)), True),  # the same
        (_pad((0, 1.1), (1.0, 0.2), 90.0), True),  # turned, its end comes near
        (_pad((0, 1.3), (1.0, 0.2), 90.0), False),
        (_pad((0, 0.55), (0.3, 0.3), None, 0.3), False),  # round
        (_pad((0, 0.45), (0.3, 0.3), None, 0.3), True),
        (_pad((1.25, 0.45), (0.3, 0.3), None, 0.3), False),  # its square box would reach the corner, the circle not
        (_pad((1.25, 0.45), (0.3, 0.3)), True),
        (_pad((1.1, 0.3), (0.6, 0.1), 45.0), False),  # turned counter-clockwise on screen, y points down
        (_pad((1.25, 0.45), (0.6, 0.1), 45.0), False),
        (_pad((1.25, 0.45), (0.6, 0.1), -45.0), True),
        (_pad((0, 1.1), (1.0, 0.2), None), True),  # angle not known: either way
        (_pad((0, 0.5), (0.1, 0.1), shifted=(0, 1.0), hole=0.31), True),  # the hole beside the copper
        (_pad((0, 0.5), (0.1, 0.1), shifted=(0, 1.0), hole=0.29), False),
    ],
)
def test_pads_meet_by_their_shapes(other: Item, joined: bool) -> None:
    assert touches(LONG, other) is joined and touches(other, LONG) is joined


def _copper(pad: Item, at: np.ndarray) -> np.ndarray:
    """Which points lie on a pad: a rectangle with round corners, asked in its own frame."""
    assert pad.angle is not None
    turn = np.radians(pad.angle)
    d = at - np.asarray(pad.middle)
    u, v = d[:, 0] * np.cos(turn) - d[:, 1] * np.sin(turn), d[:, 0] * np.sin(turn) + d[:, 1] * np.cos(turn)
    over = np.stack((np.abs(u) - pad.half[0] + pad.corner, np.abs(v) - pad.half[1] + pad.corner))
    return np.hypot(*np.maximum(over, 0)) <= pad.corner + 1e-9


def test_pads_meet_as_seen_on_a_grid() -> None:
    rng = np.random.default_rng(69)
    step = 0.01
    axis = np.arange(-1.6, 1.6, step)
    grid = np.stack(np.meshgrid(axis, axis), axis=-1).reshape(-1, 2)
    met = 0
    for _ in range(300):
        pads: list[Item] = []
        for reach in (0.0, 0.8):
            half = (float(rng.uniform(0.1, 0.7)), float(rng.uniform(0.1, 0.7)))
            x, y = rng.uniform(-reach, reach, 2).tolist()
            corner = min(half) * float(rng.choice([0.0, 0.5, 1.0]))
            pads.append(_pad((x, y), half, float(rng.uniform(0, 360)), corner))
        a, b = pads
        common = bool((_copper(a, grid) & _copper(b, grid)).any())
        assert touches(a, b) is touches(b, a)
        if common:
            assert touches(a, b)
        elif touches(a, b):  # an overlap too thin for the grid: gone when the copper shrinks by one step
            c, d = (replace(p, half=(p.half[0] - step, p.half[1] - step), corner=max(0, p.corner - step)) for p in pads)
            assert not touches(c, d)
        met += common
    assert 100 < met < 290


def test_a_turned_pad_is_found_by_its_corner() -> None:
    """Its box is wider than its half sides, so the pair is asked at all."""
    b = BoardBuilder().pad("U1", "1", "N", (0, 0), size=(1, 1)).pad("U2", "1", "N", (1.15, 0), size=(1, 1))
    board = b.build()
    one, other = board.footprints
    turned = one.model_copy(update={"pads": (one.pads[0].model_copy(update={"angle": 45.0}),)})
    assert [len(n.islands) for n in connectivity(board)] == [2]
    assert [len(n.islands) for n in connectivity(board.model_copy(update={"footprints": (turned, other)}))] == [1]


def test_pad_angles_are_read_as_on_the_board(tmp_path: Path) -> None:
    """The file's pad angle has the footprint's in it already."""
    text = """(kicad_pcb (version 20241229) (generator "x") (net 0 "") (net 1 "N")
      (layers (0 "F.Cu" signal) (2 "B.Cu" signal))
      (footprint "L:P" (layer "F.Cu") (at 10 10 90)
        (pad "1" smd roundrect (at 0 0 90) (size 0.85 0.28) (layers "F.Cu") (net 1 "N"))
        (pad "2" smd circle (at 1 0 90) (size 0.4 0.4) (layers "F.Cu") (net 1 "N"))
        (pad "3" smd rect (at 2 0) (size 0.4 0.4) (layers "F.Cu") (net 1 "N"))))"""
    path = tmp_path / "b.kicad_pcb"
    path.write_text(text)
    board = load_board(path)
    assert [p.angle for p in board.pads] == [90.0, 90.0, 0.0]
    items = net_items(board)["N"]
    assert [(i.angle, round(i.corner, 3)) for i in items] == [(90.0, 0.07), (None, 0.2), (0.0, 0.0)]


def test_fills_of_a_zone_are_apart_unless_something_joins_them() -> None:
    """phase-43/03 (D-203): the outline spans both pads, the filled copper does not."""
    b = BoardBuilder().pad("J1", "1", "GND", (2, 2)).pad("J2", "1", "GND", (18, 2)).pad("U1", "1", "VCC", (10, 8))
    b.zone("GND", "F.Cu", [(0, 0), (20, 0), (20, 10), (0, 10)])
    board = b.build()

    def opened(*fills: tuple[float, ...], track: bool = False) -> int:
        zone = board.zones[0].model_copy(update={"fills": tuple(Fill(layer="F.Cu", xy=xy) for xy in fills)})
        extra = (Segment(start=Point(x=7, y=5), end=Point(x=13, y=5), width=0.2, layer="F.Cu", net="GND"),)
        res = open_net(board.model_copy(update={"zones": (zone,), "segments": extra if track else ()}), Constraints())
        assert isinstance(res, CheckResult)
        return len(res.findings)

    left, right = (0.0, 0.0, 9.0, 0.0, 9.0, 10.0, 0.0, 10.0), (11.0, 0.0, 20.0, 0.0, 20.0, 10.0, 11.0, 10.0)
    assert opened((0.0, 0.0, 20.0, 0.0, 20.0, 10.0, 0.0, 10.0)) == 0
    assert opened(left, right) == 1
    assert opened(left, right, track=True) == 0  # the track crosses both areas, its ends lie in them
    assert opened(left) == 1  # nothing filled at J2


def _poured(fill: tuple[float, ...] | None) -> CheckResult:
    """Two pads 10 mm apart under an area of their net: without fills in the file, or with `fill` stored."""
    b = BoardBuilder().pad("U1", "1", "GND", (0, 0)).pad("U2", "1", "GND", (10, 0))
    b.pad("U1", "2", "A", (0, 5)).pad("U2", "2", "A", (10, 5)).track("A", [(0, 5), (10, 5)])
    board = b.zone("GND", "F.Cu", [(-1, -1), (11, -1), (11, 1), (-1, 1)]).build()
    fills = None if fill is None else (Fill(layer="F.Cu", xy=fill),)
    zones = tuple(z.model_copy(update={"fills": fills}) for z in board.zones)
    result = open_net(board.model_copy(update={"zones": zones}), Constraints())
    assert isinstance(result, CheckResult)
    return result


def test_an_area_without_its_fill_is_an_assumption() -> None:
    """D-268: the outline still counts as copper, and the report says what rests on it."""
    got = _poured(None)
    assert not got.findings
    assert got.note == "connections: 2 complete, 0 open; 1 complete only if areas without a fill in the file are poured"
    assert got.not_checked == (
        "t1.open_net: areas without a fill taken as copper, so GND may be open; fill the areas and save",
    )


def test_a_stored_fill_is_no_assumption() -> None:
    whole = _poured((-1, -1, 11, -1, 11, 1, -1, 1))
    assert (whole.note, whole.not_checked) == ("connections: 2 complete, 0 open", ())
    half = _poured((-1, -1, 5, -1, 5, 1, -1, 1))
    assert [f.subject for f in half.findings] == ["GND"] and half.not_checked == ()
