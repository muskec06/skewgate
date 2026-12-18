# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Via stub lengths and the t2.via_stub check."""

import pytest

from skewgate.checks.registry import SkipCheck
from skewgate.checks.t2.via_stub import via_stub, via_stubs
from skewgate.constraints import Constraints, load_constraints
from tests.fixtures.boards import FIXTURES
from tests.fixtures.expected import STUB


def test_stub_lengths() -> None:
    board = FIXTURES["via_stub"]().build()
    hs = via_stubs(board, "HS")
    # through via used on F.Cu and In1.Cu: In1.Cu -> B.Cu = 0.0175 + 4 x 0.5 + 3 x 0.035 + 0.0175 mm
    assert [(span, layers, stub) for _, span, layers, stub in hs] == [
        (("F.Cu", "B.Cu"), ("F.Cu", "In1.Cu"), pytest.approx(2.14)),
        (("F.Cu", "In1.Cu"), ("F.Cu", "In1.Cu"), 0.0),
    ]
    assert all(stub == 0.0 for *_, stub in via_stubs(board, "LS"))


def test_check() -> None:
    board = FIXTURES["via_stub"]().build()
    (f,) = via_stub(board, load_constraints(STUB))
    assert (f.subject, f.x, f.y, f.limit, f.unit) == ("HS", 5.0, 0.0, 0.5, "mm")
    assert f.measured == pytest.approx(2.14) and "backdrill not modelled" in f.message
    with pytest.raises(SkipCheck):
        via_stub(board, Constraints())


def test_shared_items_give_same_stubs() -> None:
    """phase-17/03: net items and stackup delays built once per board give the same stubs."""
    from skewgate.board.delay import StackupDelays
    from skewgate.board.graph import net_items

    board = FIXTURES["via_stub"]().build()
    by_net, delays = net_items(board), StackupDelays(board)
    for net in ("HS", "LS"):
        assert via_stubs(board, net, by_net, delays) == via_stubs(board, net)
