# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""T3 section selection and t3.field_solve; openEMS is replaced where it is asked for."""

import re
from dataclasses import replace
from pathlib import Path

import pytest

from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t2 import impedance as t2
from skewgate.checks.t3 import field_solve as fs
from skewgate.constraints import constraints_from_data, load_constraints
from skewgate.report.model import Finding
from skewgate.sim.coupled import SolveError, solve_extrapolated
from skewgate.sim.microstrip import line_z0
from skewgate.sim.openems import Microstrip, SimResult
from skewgate.sim.select import crosstalk_candidates, impedance_sections, select_sections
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
    monkeypatch.setattr(t2, "find_openems", lambda: None)
    constraints = constraints_from_data(_c(openems=asked))
    res = t2.impedance(_board().build(), constraints)
    assert isinstance(res, CheckResult) and res.note is not None and res.not_checked == ()
    assert [f.subject for f in res.findings] == ["B F.Cu 0.2 mm (se)"]  # A is within 10 % of 50 ohm
    f = res.findings[0]
    assert (f.rule_id, f.tier, f.method) == ("t2.impedance", 2, "2d-solver")
    assert f.measured == pytest.approx(98.6, abs=0.5) and "without solder mask" in f.message
    with pytest.raises(SkipCheck) as skipped:
        fs.field_solve(_board().build(), constraints)
    assert ("openEMS not found" in skipped.value.reason) == asked


def test_finding_from_solve(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(ms: Microstrip, f_max: float, load_r: float, work: Path) -> SimResult:
        freqs = [f_max * k / 20 for k in range(1, 21)]
        return SimResult(freqs, [complex(ms.z0, 0)] * 20, 0.1)  # the solver agrees with the closed form

    monkeypatch.setattr(fs, "find_openems", lambda: "openEMS")
    monkeypatch.setattr(fs, "run", fake_run)
    res = fs.field_solve(_board().build(), constraints_from_data(_c(openems=True)))
    assert isinstance(res, CheckResult)
    assert [f.subject for f in res.findings] == ["B F.Cu 0.2 mm (se)"]  # A is within 10 % of 50 ohm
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


def test_openems_takes_only_the_worst_sections(monkeypatch: pytest.MonkeyPatch) -> None:
    """`max_sections` limits openEMS runs; the other outer sections stay with the own solve (D-188)."""

    def fake_run(ms: Microstrip, f_max: float, load_r: float, work: Path) -> SimResult:
        return SimResult([f_max * k / 20 for k in range(1, 21)], [complex(ms.z0, 0)] * 20, 0.1)

    monkeypatch.setattr(fs, "find_openems", lambda: "openEMS")
    monkeypatch.setattr(fs, "run", fake_run)
    b = _board()
    b.track("A", [(0, 9), (10, 9)], width=0.3)
    monkeypatch.setattr(t2, "find_openems", lambda: "openEMS")
    constraints = constraints_from_data(_c(budget=1, openems=True))
    own, ems = t2.impedance(b.build(), constraints), fs.field_solve(b.build(), constraints)
    assert isinstance(own, CheckResult) and isinstance(ems, CheckResult)
    assert [(f.subject, f.method) for f in own.findings] == [("A F.Cu 0.3 mm (se)", "2d-solver")]
    assert [(f.subject, f.method) for f in ems.findings] == [("B F.Cu 0.2 mm (se)", "openems-fdtd")]
    assert own.not_checked == ("t2.impedance: 1 outer-layer section(s) left to openEMS in tier 3",)


def test_nets_with_one_cross_section_share_a_finding() -> None:
    data = _c()
    data["groups"] = [{"name": "G", "nets": ["DQ*"], "source": SRC}]
    b = BoardBuilder()
    for k, (net, end) in enumerate((("DQ10", 20), ("DQ2", 8), ("DQ1", 9))):
        b.track(net, [(0, 5 * k), (end, 5 * k)], width=0.2)
    res = t2.impedance(b.build(), constraints_from_data(data))
    assert isinstance(res, CheckResult) and len(res.findings) == 1
    f = res.findings[0]
    assert f.subject == "DQ1 F.Cu 0.2 mm (se)" and (f.x, f.y) == (4.5, 10.0)
    assert "longest straight piece 20.00 mm; the same on 2 other net(s): DQ2, DQ10;" in f.message


def test_every_section_is_solved() -> None:
    b = BoardBuilder()
    for k in range(8):
        b.track("A", [(0, 5 * k), (10, 5 * k)], width=0.2 + 0.05 * k)
    res = t2.impedance(b.build(), constraints_from_data(_c(budget=1)))
    assert isinstance(res, CheckResult) and res.note is not None
    assert "8 trace and 0 pair" in res.note and res.not_checked == ()


def test_pair_nets_are_not_judged_alone_where_the_pair_is_solved() -> None:
    data = _c()
    target = {"layers": ["*.Cu"], "tolerance": "10 %", "source": SRC}
    data["groups"] = [{"name": "G", "nets": ["CK_*"], "pairs": True, "source": SRC}]
    data["impedance"] = [
        {"name": "se", "target": "50 ohm", **target},
        {"name": "diff", "target": "100 ohm", "differential": True, **target},
    ]
    b = BoardBuilder()
    for net, y in (("CK_P", 0.0), ("CK_N", 0.4)):
        b.track(net, [(0, y), (12, y)], width=0.2)
        b.track(net, [(0, 20 + 20 * y), (12, 20 + 20 * y)], width=0.3)  # far apart: no pair run at this width
    secs = select_sections(b.build(), constraints_from_data(data))
    assert sorted((s.kind, s.width, s.nets) for s in secs) == [
        ("diff_impedance", 0.2, ("CK_P",)),
        ("impedance", 0.3, ("CK_N", "CK_P")),
    ]


def test_a_finding_says_whether_it_holds_over_the_mask_range() -> None:
    """phase-41/01 (D-196): the nominal mask decides, the ends of its range are named."""
    b = BoardBuilder(dielectric=0.2)
    b.track("A", [(0, 0), (12, 0)], layer="F.Cu", width=0.3)
    board = b.build()
    ranged: dict[str, object] = {"thickness": "0.02 mm", "eps_r": 3.5, "source": SRC}
    ranged |= {"min_thickness": "0.006 mm", "max_thickness": "0.04 mm"}

    def run(target: float, **mask: object) -> CheckResult:
        limit = {"name": "se", "layers": ["*.Cu"], "target": f"{target} ohm", "tolerance": "10 %", "source": SRC}
        res = t2.impedance(board, constraints_from_data(_c() | {"impedance": [limit]} | mask))
        assert isinstance(res, CheckResult)
        return res

    def z0(thickness: float) -> float:
        fixed = {"thickness": f"{thickness} mm", "eps_r": 3.5, "source": SRC}
        return run(500, solder_mask=fixed).findings[0].measured or 0.0

    thin, nominal, thick = z0(0.006), z0(0.02), z0(0.04)
    assert thin > nominal + 0.5 > thick + 1.0  # more mask, less impedance
    span = f"{thick:.1f} to {thin:.1f} ohm"

    far = run(500, solder_mask=ranged)
    assert f"; {span} over the mask's range;" in far.findings[0].message
    assert far.findings[0].measured == pytest.approx(nominal, abs=0.01)
    part = run((nominal + thin) / 2 / 0.9, solder_mask=ranged)  # the lower limit lies between nominal and thin mask
    assert f"{span} over the mask's range, within the tolerance for part of it" in part.findings[0].message
    assert "1 finding(s) do not hold over all of it" in (part.note or "")
    inside = run((nominal + thick) / 2 / 0.9, solder_mask=ranged)
    assert not inside.findings and "1 more outside only at an end: A F.Cu 0.3 mm" in (inside.note or "")
    assert "mask" not in (run(500).note or "")  # no range given: as before


def _width_board(layer: str) -> Board:
    b = BoardBuilder(dielectric=0.1)
    b.track("A", [(0, 0), (12, 0)], layer=layer, width=0.5)
    for net, y in (("B_P", 10.0), ("B_N", 10.4)):
        b.track(net, [(0, y), (12, y)], layer=layer, width=0.25)
    return b.build()


@pytest.mark.parametrize("layer", ["F.Cu", "In1.Cu"])
def test_a_finding_names_the_width_that_gives_the_target(layer: str) -> None:
    """phase-42/01 (D-199): the width, put back into the forward solve, meets the target."""

    def run(ohm: float, zdiff: float) -> list[Finding]:
        limit = {"name": "se", "layers": ["*.Cu"], "target": f"{ohm} ohm", "tolerance": "10 %", "source": SRC}
        pair = limit | {"name": "diff", "target": f"{zdiff} ohm", "differential": True}
        groups = [
            {"name": "G", "nets": ["A"], "source": SRC},
            {"name": "P", "nets": ["B_?"], "pairs": True, "source": SRC},
        ]
        data = _c() | {"groups": groups, "impedance": [limit, pair]}
        res = t2.impedance(_width_board(layer), constraints_from_data(data))
        assert isinstance(res, CheckResult)
        return sorted(res.findings, key=lambda f: f.subject)

    single, pair = run(40, 85)
    for f, ohm, words in ((single, 40, ";"), (pair, 85, " with this gap;")):
        got = re.search(rf"; {ohm} ohm at w (\d\.\d+) mm{words}", f.message)
        assert got is not None and 0.05 < float(got[1]) < 0.3
    groups = [{"name": "G", "nets": ["A"], "source": SRC}]
    target = {"name": "se", "layers": ["*.Cu"], "target": "40 ohm", "tolerance": "10 %", "source": SRC}
    one = _c() | {"groups": groups, "impedance": [target]}
    (s,) = select_sections(_width_board(layer), constraints_from_data(one))
    width = t2.width_for(s, single.measured or 0.0)
    assert width is not None
    if s.outer is not None:
        assert line_z0(replace(s.outer, width=width)) == pytest.approx(40, abs=0.05)
    else:
        assert s.coupled is not None
        assert solve_extrapolated(replace(s.coupled, width=width)).z0 == pytest.approx(40, abs=0.05)
    assert all("; no width from 0.05 to 3 mm gives" in f.message for f in run(500, 900))


def test_the_width_search_accepts_a_jump_of_the_mesh(monkeypatch: pytest.MonkeyPatch) -> None:
    """DIMM tester, In9.Cu pair: Z steps over the target by 0.13 % where the mesh changes (phase-42/04)."""
    data = _c()
    (section,) = impedance_sections(_width_board("In1.Cu"), constraints_from_data(data))
    assert section.coupled is not None
    middle = section.width

    def stepped(jump: float) -> None:
        def solve(s: object, outer: object, coarse: bool = False) -> float:
            width = s.coupled.width  # type: ignore[attr-defined]
            return 50.0 * (middle / width) ** 0.4 * (1 + jump if width < middle else 1 - jump)

        monkeypatch.setattr(t2, "_solve", solve)

    stepped(0.0007)
    width = t2.width_for(replace(section, width=1.5 * middle), 50.0 * 1.5**-0.4)
    assert width is not None
    assert width == pytest.approx(middle, rel=0.005)
    stepped(0.02)
    with pytest.raises(SolveError):
        t2.width_for(replace(section, width=1.5 * middle), 50.0 * 1.5**-0.4)
