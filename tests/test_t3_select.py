# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""T3 section selection and t3.field_solve; openEMS is replaced where it is asked for."""

from pathlib import Path

import pytest

from skewgate.checks.registry import CheckResult
from skewgate.checks.t3 import field_solve as fs
from skewgate.constraints import constraints_from_data, load_constraints
from skewgate.sim.openems import Microstrip, SimResult
from skewgate.sim.select import crosstalk_candidates, select_sections
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import STUB, XTALK

SRC = {"document": "test", "revision": "1", "section": "s"}


def _board() -> BoardBuilder:
    b = BoardBuilder()  # F.Cu over 0.5 mm, eps_r 4.3
    b.track("A", [(0, 0), (10, 0)], width=0.95)  # Z0 close to 50 ohm
    b.track("B", [(0, 5), (12, 5)], width=0.2)  # Z0 far above 50 ohm
    return b


def _c(budget: int = 5, openems: bool = False) -> dict[str, object]:
    return {
        "version": 1,
        "groups": [{"name": "G", "nets": ["A", "B"], "source": SRC}],
        "impedance": [{"name": "se", "layers": ["*.Cu"], "target": "50 ohm", "tolerance": "10 %", "source": SRC}],
        "t3": {"max_sections": budget, "openems": openems},
    }


def test_impedance_ranking() -> None:
    secs = select_sections(_board().build(), constraints_from_data(_c()))
    assert [(s.kind, s.net) for s in secs] == [("impedance", "B"), ("impedance", "A")]
    assert secs[0].score > 0.3 > secs[1].score
    assert secs[0].microstrip is not None and secs[0].microstrip.length == 12.0


def test_other_kinds() -> None:
    board, xtalk = FIXTURES["tight_parallel"]().build(), load_constraints(XTALK)
    xt = crosstalk_candidates(board, xtalk)
    assert {(s.kind, s.net) for s in xt[:2]} == {("crosstalk", "A"), ("crosstalk", "B")}
    assert not [s for s in select_sections(board, xtalk) if s.kind == "crosstalk"]  # tier 2 solves them (D-185)
    stub = select_sections(FIXTURES["via_stub"]().build(), load_constraints(STUB))
    assert [(s.kind, s.net) for s in stub] == [("via_stub", "HS")]


@pytest.mark.parametrize("asked", [False, True])
def test_outer_impedance_needs_no_openems(monkeypatch: pytest.MonkeyPatch, asked: bool) -> None:
    monkeypatch.setattr(fs, "find_openems", lambda: None)
    res = fs.field_solve(_board().build(), constraints_from_data(_c(openems=asked)))
    assert isinstance(res, CheckResult) and res.note is not None
    assert [f.subject for f in res.findings] == ["B"]  # A is within 10 % of 50 ohm
    f = res.findings[0]
    assert f.method == "2d-solver" and f.measured == pytest.approx(98.6, abs=0.5) and "without solder mask" in f.message
    assert ("openEMS not found" in res.note) == asked


def test_finding_from_solve(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(ms: Microstrip, f_max: float, load_r: float, work: Path) -> SimResult:
        freqs = [f_max * k / 20 for k in range(1, 21)]
        return SimResult(freqs, [complex(ms.z0, 0)] * 20, 0.1)  # the solver agrees with the closed form

    monkeypatch.setattr(fs, "find_openems", lambda: "openEMS")
    monkeypatch.setattr(fs, "run", fake_run)
    res = fs.field_solve(_board().build(), constraints_from_data(_c(openems=True)))
    assert isinstance(res, CheckResult)
    assert [f.subject for f in res.findings] == ["B"]  # A is within 10 % of 50 ohm
    f = res.findings[0]
    assert f.method == "openems-fdtd"
    assert f.unit == "ohm" and f.limit == 50.0 and "not sign-off" in f.message
    assert res.note is not None and "2 section(s) solved" in res.note


def test_most_specific_target() -> None:
    """phase-9/02: breakout beats nets beats the general target; file order breaks ties."""
    from skewgate.sim.select import target_for

    data = _c()
    data["impedance"] = [
        {"name": "all", "layers": ["*.Cu"], "target": "39 ohm", "tolerance": "10 %", "source": SRC},
        {"name": "addr", "layers": ["*.Cu"], "nets": ["A*"], "target": "36 ohm", "tolerance": "10 %", "source": SRC},
        {"name": "bo", "layers": ["*.Cu"], "breakout": "1 mm", "target": "50 ohm", "tolerance": "10 %", "source": SRC},
    ]
    c = constraints_from_data(data)
    assert (t := target_for(c, "F.Cu", "B")) is not None and t.name == "all"
    assert (t := target_for(c, "F.Cu", "A")) is not None and t.name == "addr"
    assert (t := target_for(c, "F.Cu", "A", near=0.5)) is not None and t.name == "bo"
    assert (t := target_for(c, "F.Cu", "A", near=2.0)) is not None and t.name == "addr"


def test_budget_per_kind() -> None:
    """phase-11/01: the best section of each solvable kind comes before high scores of one kind."""
    from skewgate.sim.select import Section

    def sec(kind: str, net: str, score: float) -> Section:
        return Section(kind, net, score, 0.0, 0.0, "F.Cu", "")

    secs = [
        sec("crosstalk", "A", 0.9),
        sec("crosstalk", "B", 0.8),
        sec("via_stub", "S", 0.7),
        sec("crosstalk", "C", 0.6),
        sec("diff_impedance", "P", 0.1),
    ]
    picked = fs.choose(secs, 2, lambda s: s.kind != "via_stub")
    assert [s.net for s in picked] == ["A", "P"]
    picked = fs.choose(secs, 3, lambda s: s.kind != "via_stub")
    assert [s.net for s in picked] == ["A", "B", "P"]
    assert fs.choose(secs, 3, lambda s: False) == []
