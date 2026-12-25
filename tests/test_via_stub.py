# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Via stub lengths and the t2.via_stub check."""

import pytest

from skewgate.checks.registry import REGISTRY, SkipCheck, run_checks
from skewgate.checks.t2.via_stub import via_stub, via_stubs
from skewgate.constraints import Constraints, constraints_from_data, load_constraints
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


def test_without_a_limit_the_longest_are_named() -> None:
    """phase-57/01: a check without its limit does not run, but its note says what it measured (D-251)."""
    board = FIXTURES["via_stub"]().build()
    source = {"document": "test", "revision": "1", "section": "1"}
    group = {"name": "G", "nets": ["HS", "LS"], "max_skew": "10 ps", "source": source}
    findings, (run,) = run_checks(
        board, constraints_from_data({"version": 1, "groups": [group]}), [REGISTRY["t2.via_stub"]]
    )
    assert not findings and run.status == "skipped" and run.reason == "no group has max_stub"
    # 2.14 mm in eps_r 4.3: 299.79 / (4 x 2.14 x sqrt(4.3)) = 16.9 GHz; LS has no stub
    assert run.note is not None and "not judged: 1 of " in run.note
    assert "2.14 mm (In1.Cu to B.Cu, quarter wave at 17 GHz) on HS at 5.0/0.0" in run.note and "LS" not in run.note


def test_without_groups_there_is_no_note() -> None:
    with pytest.raises(SkipCheck) as got:
        via_stub(FIXTURES["via_stub"]().build(), Constraints())
    assert got.value.note is None
