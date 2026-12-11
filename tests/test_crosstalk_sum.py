# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Crosstalk summed over aggressors (phase-14/02, D-085): each pair passes, the sum does not."""

from __future__ import annotations

import pytest

from skewgate.checks.registry import CheckResult
from skewgate.checks.t2.crosstalk import crosstalk, crosstalk_pairs, sum_parts
from skewgate.checks.t3 import field_solve as fs
from skewgate.constraints import load_constraints
from skewgate.sim.coupled import CoupledLine
from skewgate.sim.select import select_sections
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import XTALK


def _board(gap: float = 0.8) -> BoardBuilder:
    """B between A and C on F.Cu, 10 mm, 0.1 mm wide, centres `gap` apart: about 3.5 % each."""
    b = BoardBuilder()
    for net, y in (("A", -gap), ("B", 0.0), ("C", gap)):
        b.track(net, [(0, y), (10, y)], width=0.1)
    b.track("D", [(0, 1.5), (10, 1.5)], width=0.1, layer="In1.Cu")  # adjacent layer, 1.5 mm aside
    return b


def test_sum_parts_and_t2_finding() -> None:
    board = _board().build()
    c = load_constraints(XTALK)
    pairs = crosstalk_pairs(board, c)
    parts = sum_parts(pairs)["B"]
    assert {p.aggressor for p in parts} == {"A", "C", "D"}  # two same-layer + one adjacent-layer
    assert all(p.estimate_pct < 5 for p in pairs if p.victim == "B" and p.dz == 0)
    res = crosstalk(board, c)
    assert isinstance(res, CheckResult)
    total = [f for f in res.findings if f.subject.startswith("B <- ") and "+" in f.subject]
    assert len(total) == 1
    f = total[0]
    assert f.measured == pytest.approx(round(sum(p.estimate_pct for p in parts), 2))
    assert "sum of the upper-bound screens of 3 aggressors" in f.message and "D-085" in f.message


def test_single_pair_over_limit_has_no_sum_finding() -> None:
    res = crosstalk(_board(gap=0.3).build(), load_constraints(XTALK))
    assert isinstance(res, CheckResult)
    assert not [f for f in res.findings if "+" in f.subject]  # the pairs already fail alone


def test_t3_sums_solved_parts(monkeypatch: pytest.MonkeyPatch) -> None:
    board = _board().build()
    c = load_constraints(XTALK)
    sec = next(s for s in select_sections(board, c) if s.kind == "crosstalk" and s.net == "B")
    assert {name for name, *_ in sec.others} | {sec.detail.split(",")[0][len("aggressor ") :]} == {"A", "C", "D"}

    def fake_kb(cl: CoupledLine) -> float:
        return 0.2  # Kb 0.2 x length factor 0.11: about 2.3 % per part, 6.8 % summed

    monkeypatch.setattr(fs, "_kb", fake_kb)
    f = fs._solve_crosstalk(sec, c)  # pyright: ignore[reportPrivateUsage]
    assert f is not None and f.subject.startswith("B <- ") and f.subject.count("+") == 2
    expected = 20 * sec.factor + sum(20 * factor if cl is not None else screen for _, cl, factor, screen in sec.others)
    assert f.measured == pytest.approx(round(expected, 2))
    assert "sum over aggressors (D-085)" in f.message and "not sign-off" in f.message
    assert all(cl is not None for _, cl, _, _ in sec.others)

    def small_kb(cl: CoupledLine) -> float:
        return 0.005  # 0.5 % per part: the sum stays under 5 %

    monkeypatch.setattr(fs, "_kb", small_kb)
    assert fs._solve_crosstalk(sec, c) is None  # pyright: ignore[reportPrivateUsage]
