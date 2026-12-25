# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""t2.track_stub: branches of group nets that lead nowhere (phase-63/01, D-271)."""

import pytest

from skewgate.board.graph import net_items
from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t2.track_stub import track_stub, track_stubs
from skewgate.constraints import constraints_from_data
from tests.fixtures.builder import BoardBuilder

SOURCE = {"document": "test", "revision": "1", "section": "1"}
GROUPS = constraints_from_data(
    {"version": 1, "groups": [{"name": "G", "nets": ["A"], "max_skew": "5 ps", "source": SOURCE}]}
)


def _line() -> BoardBuilder:
    """A straight connection from (0, 0) to (10, 0)."""
    b = BoardBuilder(copper=4).pad("U1", "1", "A", (0, 0)).pad("U2", "1", "A", (10, 0))
    return b.track("A", [(0, 0), (10, 0)], width=0.1)


def _stubs(b: BoardBuilder) -> list[tuple[float, tuple[float, float], bool]]:
    board = b.build()
    return [(round(s.length, 2), s.at, s.via) for s in track_stubs(board, "A", net_items(board)["A"])]


def test_a_whole_connection_has_none() -> None:
    assert _stubs(_line()) == []


def test_a_branch_counts_from_the_junction() -> None:
    assert _stubs(_line().track("A", [(5, 0), (5, 2), (6, 2)], width=0.1)) == [(3.0, (6, 2), False)]


def test_a_tail_beyond_the_junction() -> None:
    b = BoardBuilder().pad("U1", "1", "A", (0, 0)).pad("U2", "1", "A", (5, 5))
    b.track("A", [(0, 0), (8, 0)], width=0.1).track("A", [(5, 0), (5, 5)], width=0.1)
    assert _stubs(b) == [(3.0, (8, 0), False)]


def test_a_dead_via_and_the_layer_after_it() -> None:
    b = _line().track("A", [(5, 0), (5, 2)], width=0.1).via("A", (5, 2))
    assert _stubs(b) == [(2.0, (5, 2), True)]
    assert _stubs(b.track("A", [(5, 2), (5, 6)], width=0.1, layer="B.Cu")) == [(6.0, (5, 6), False)]


def test_a_branch_that_splits_counts_each_end() -> None:
    b = _line().track("A", [(5, 0), (5, 2)], width=0.1)
    b.track("A", [(5, 2), (4, 2)], width=0.1).track("A", [(5, 2), (7, 2)], width=0.1)
    got = _stubs(b)
    assert sum(length for length, _, _ in got) == pytest.approx(5.0) and {at for _, at, _ in got} == {(4, 2), (7, 2)}


def test_loops_doubled_tracks_and_lone_copper_have_none() -> None:
    loop = _line().track("A", [(3, 0), (3, 2), (6, 2), (6, 0)], width=0.1)
    double = _line().track("A", [(4, 0), (6, 0)], width=0.1)
    lone = _line().track("A", [(0, 5), (4, 5)], width=0.1)
    assert _stubs(loop) == _stubs(double) == _stubs(lone) == []


def test_an_end_on_an_area_leads_somewhere() -> None:
    b = _line().track("A", [(5, 0), (5, 2)], width=0.1).zone("A", "F.Cu", [(4, 1.5), (6, 1.5), (6, 4), (4, 4)])
    assert _stubs(b) == []


def test_an_end_on_the_wrong_pad() -> None:
    b = _line().pad("U3", "7", "B", (5, 3)).track("A", [(5, 0), (5, 3)], width=0.1)
    result = track_stub(b.build(), GROUPS)
    assert isinstance(result, CheckResult)
    assert [f.message for f in result.findings] == [
        "3.00 mm of track after the last junction ends on U3.7 (B), a pad of another net"
    ]


def test_findings_on_group_nets_longer_than_the_width() -> None:
    b = _line().track("A", [(5, 0), (5, 2)], width=0.1).track("A", [(7, 0), (7, 0.1)], width=0.1)
    b.pad("U1", "2", "B", (0, 8)).pad("U2", "2", "B", (10, 8)).track("B", [(0, 8), (10, 8)])
    b.track("B", [(5, 8), (5, 9)])
    result = track_stub(b.build(), GROUPS)
    assert isinstance(result, CheckResult)
    (f,) = result.findings
    assert (f.subject, f.group, f.measured, f.limit, f.x, f.y, f.layer) == ("A", "G", 2.0, 0.1, 5, 2, "F.Cu")
    assert f.message == "2.00 mm of track after the last junction ends free"
    assert result.note == "track stubs: 1 on 1 group nets"
    with pytest.raises(SkipCheck):
        track_stub(b.build(), constraints_from_data({"version": 1}))


def test_an_end_on_a_turned_pad() -> None:
    """The corner of a long pad at 45 degrees lies outside the box of its size either way round."""
    b = _line().pad("U3", "1", "A", (5, 3), size=(2.4, 0.4)).track("A", [(5, 0), (5.7, 2.3)], width=0.1)
    board = b.build()
    feet = tuple(
        fp.model_copy(update={"pads": tuple(p.model_copy(update={"angle": 45.0, "shape": "rect"}) for p in fp.pads)})
        if fp.refdes == "U3"
        else fp
        for fp in board.footprints
    )
    board = board.model_copy(update={"footprints": feet})
    assert track_stubs(board, "A", net_items(board)["A"]) == []


def test_a_via_on_a_plane_without_a_net_may_lead_on() -> None:
    """D-260: the file does not say whose the plane is."""
    board = _line().track("A", [(5, 0), (5, 2)], width=0.1).via("A", (5, 2)).build()
    known = board.model_copy(update={"unknown_planes": ("In1.Cu",)})
    assert track_stubs(known, "A", net_items(known)["A"]) == []
