# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Crosstalk summed over aggressors (phase-14/02, D-085), solved in tier 2 (phase-38/02, D-185)."""

from __future__ import annotations

import re
from collections.abc import Callable

import pytest

from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult
from skewgate.checks.t2.crosstalk import crosstalk, crosstalk_pairs, sum_parts
from skewgate.constraints import load_constraints
from skewgate.constraints.model import Constraints
from skewgate.report.model import Finding
from skewgate.sim import noise
from skewgate.sim.coupled import CoupledLine, SolveError
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import XTALK


def _board(gap: float = 0.8) -> BoardBuilder:
    """B between A and C on F.Cu, 10 mm, 0.1 mm wide, centres `gap` apart: about 3.5 % each."""
    b = BoardBuilder()
    for net, y in (("A", -gap), ("B", 0.0), ("C", gap)):
        b.track(net, [(0, y), (10, y)], width=0.1)
    b.track("D", [(0, 1.5), (10, 1.5)], width=0.1, layer="In1.Cu")  # adjacent layer, 1.5 mm aside
    return b


def _fake(monkeypatch: pytest.MonkeyPatch, kb: Callable[[CoupledLine], float]) -> list[CoupledLine]:
    calls: list[CoupledLine] = []

    def fake(cl: CoupledLine) -> float:
        calls.append(cl)
        return kb(cl)

    monkeypatch.setattr(noise, "_kb", fake)
    return calls


def _found(board: Board, constraints: Constraints, victim: str) -> list[Finding]:
    res = crosstalk(board, constraints)
    assert isinstance(res, CheckResult)
    return [f for f in res.findings if f.subject.startswith(f"{victim} <- ")]


def test_sum_of_solved_parts(monkeypatch: pytest.MonkeyPatch) -> None:
    board = _board().build()
    c = load_constraints(XTALK)
    pairs = crosstalk_pairs(board, c)
    parts = sum_parts(pairs)["B"]
    assert {p.aggressor for p in parts} == {"A", "C", "D"}  # two same-layer + one adjacent-layer
    assert all(p.estimate_pct < 5 for p in pairs if p.victim == "B" and p.dz == 0)  # each alone passes
    _fake(monkeypatch, lambda cl: 0.2)  # x length factor 0.11: about 2.3 % per part, 6.8 % summed
    (f,) = _found(board, c, "B")
    assert f.subject.count("+") == 2 and f.method == "2d-solver-coupled"
    assert f.measured == pytest.approx(round(sum(20 * p.pieces[0].length / p.pieces[0].lsat for p in parts), 2))
    assert "upper bound of the screen" in f.message and "not sign-off" in f.message
    _fake(monkeypatch, lambda cl: 0.005)  # 0.5 % per part: the sum stays under 5 %
    assert not _found(board, c, "B")


def test_real_solve_clears_what_the_screen_flags() -> None:
    board, c = _board().build(), load_constraints(XTALK)
    assert sum(p.estimate_pct for p in sum_parts(crosstalk_pairs(board, c))["B"]) > 5
    res = crosstalk(board, c)
    assert isinstance(res, CheckResult) and not res.findings
    assert res.note is not None and "over the limit in the screen and solved, 0 over it solved" in res.note


def test_no_solve_under_the_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _fake(monkeypatch, lambda cl: 0.2)
    res = crosstalk(_board(gap=4.0).build(), load_constraints(XTALK))
    assert isinstance(res, CheckResult) and not res.findings and not calls


def test_aggressors_are_chosen_by_solved_noise(monkeypatch: pytest.MonkeyPatch) -> None:
    """Third by its bound, largest when solved: it is in the sum (D-185)."""
    b = _board(gap=0.3)
    b.track("E", [(0, 0.65), (10, 0.65)], width=0.1)
    far = pytest.approx(0.55, abs=0.006)  # edge gap of E to B
    _fake(monkeypatch, lambda cl: 0.6 if cl.gap == far else 0.05 if cl.gap < 0.3 else 0.01)
    (f,) = _found(b.build(), load_constraints(XTALK), "B")
    assert f.subject.startswith("B <- E + ")


def test_failed_solve_keeps_the_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(cl: CoupledLine) -> float:
        raise SolveError("no")

    board, c = _board(gap=0.3).build(), load_constraints(XTALK)
    _fake(monkeypatch, fail)
    (f,) = _found(board, c, "B")
    bound = sum(p.estimate_pct for p in sum_parts(crosstalk_pairs(board, c))["B"])
    assert f.measured == pytest.approx(bound, abs=0.01) and "bound, no cross-section solved" in f.message
    assert f.method == "crosstalk-screen"


def test_without_a_limit_the_largest_noise_is_listed(monkeypatch: pytest.MonkeyPatch) -> None:
    """D-197: a rise time alone gives no finding; the note names the most coupled victims, solved."""
    b = BoardBuilder()
    for i in range(9):  # neighbours come closer from track to track
        b.track(f"N{i}", [(0, y := 0.9 * i - 0.03 * i * i), (10, y)], width=0.1)
    board, c = b.build(), load_constraints(XTALK)
    groups = tuple(g.model_copy(update={"max_crosstalk": None, "nets": ("N*",)}) for g in c.spec.groups)
    free = c.model_copy(update={"spec": c.spec.model_copy(update={"groups": groups})})
    _fake(monkeypatch, lambda cl: 0.05 / cl.gap)
    res = crosstalk(board, free)
    assert isinstance(res, CheckResult) and res.findings == [] and res.note is not None
    assert "9 victims without max_crosstalk, not judged; largest solved noise: N7 <- N8 + N6 " in res.note
    listed = res.note.partition("largest solved noise: ")[2].split(", ")
    values = [float(x.split(" % at ")[0].rsplit(" ", 1)[1]) for x in listed if " % at " in x]
    assert len(values) == 5 and values == sorted(values, reverse=True)
    assert crosstalk(board, free) == res


def _drawn(*away: float) -> Board:
    """A victim V with a neighbour on each side, 0.25 and 0.3 mm away plus `away`."""
    b = BoardBuilder()
    first, second = away
    for net, y in (("V", 0.0), ("A", -0.25 - first), ("B", 0.3 + second)):
        b.track(net, [(0, y), (30, y)], width=0.1)
    return b.build()


@pytest.mark.parametrize(("limit", "words"), [(9.0, "with A "), (3.0, "with A and B each ")])
def test_the_named_distance_meets_the_limit(limit: float, words: str) -> None:
    """D-200: redrawn with the distance the finding names the victim passes, 0.02 mm less it does not."""
    c = load_constraints(XTALK)
    trial = {"nets": ("V",), "max_crosstalk": c.spec.groups[0].max_crosstalk.model_copy(update={"value": limit})}  # type: ignore[union-attr]
    groups = (c.spec.groups[0].model_copy(update=trial),)
    c = c.model_copy(update={"spec": c.spec.model_copy(update={"groups": groups})})
    (f,) = _found(_drawn(0.0, 0.0), c, "V")
    got = re.search(rf"within the limit {words}([\d.]+) mm farther away", f.message)
    assert got is not None, f.message
    away = float(got[1])
    assert away > 0.02
    both = "each" in words
    assert not _found(_drawn(away, away if both else 0.0), c, "V")
    assert _found(_drawn(away - 0.02, away - 0.02 if both else 0.0), c, "V")


def test_no_distance_is_named_when_other_neighbours_are_enough() -> None:
    b = BoardBuilder()
    for i in range(-3, 4):
        b.track("V" if i == 0 else f"N{i + 3}", [(0, 0.25 * i), (30, 0.25 * i)], width=0.1)
    c = load_constraints(XTALK)
    limit = c.spec.groups[0].max_crosstalk.model_copy(update={"value": 0.5})  # type: ignore[union-attr]
    groups = (c.spec.groups[0].model_copy(update={"nets": ("V",), "max_crosstalk": limit}),)
    (f,) = _found(b.build(), c.model_copy(update={"spec": c.spec.model_copy(update={"groups": groups})}), "V")
    assert "no distance to these aggressors alone brings it within the limit" in f.message
