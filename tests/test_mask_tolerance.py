# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-30/02: delay findings judged at the ends of the solder mask's tolerance (D-155)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.board import load_board
from skewgate.board.length import at_speeds, net_lengths
from skewgate.board.model import Board, Point, Stackup, StackupLayer
from skewgate.checks.registry import CheckResult
from skewgate.checks.t1.skew import delay_range, skew
from skewgate.checks.t2.crosstalk import crosstalk, crosstalk_pairs
from skewgate.cli import app
from skewgate.constraints import constraints_from_data, load_constraints
from skewgate.constraints.model import Constraints, ConstraintsError
from skewgate.constraints.packs import resolve
from skewgate.constraints.schema import ConstraintSet
from skewgate.report.model import Severity
from skewgate.sim.outer_speed import SolvedDelays
from tests.fixtures.builder import BoardBuilder

ROOT = Path(__file__).resolve().parent.parent
SOURCE = {"document": "fab sheet", "revision": "2", "section": "mask"}
RANGE = {"min_thickness": "0.01 mm", "max_thickness": "0.03 mm", "source": SOURCE}


def _board(eps_r: float | None = 3.5) -> Board:
    """CLK_P/_N 40 mm side by side at 0.1 mm; A0 alone 40 mm, A1 40.6 mm, A2 45 mm on F.Cu."""
    b = BoardBuilder().net("CLK_P", "CLK_N", "A0", "A1", "A2")
    for net, y, end in (
        ("CLK_P", 0.0, 40.0),
        ("CLK_N", 0.2, 40.0),
        ("A0", 5.0, 40.0),
        ("A1", 8.0, 40.6),
        ("A2", 11.0, 45.0),
    ):
        b.track(net, [(0, y), (end, y)], width=0.1)
    board = b.build()
    assert board.stackup is not None
    rows = [
        la.model_copy(update={"thickness": 0.1, "epsilon_r": 4.2}) if la.type != "copper" else la
        for la in board.stackup.layers
    ]
    top, bottom = (
        StackupLayer(name=f"{side}.Mask", type="Solder Mask", thickness=0.02, epsilon_r=eps_r) for side in "FB"
    )
    return board.model_copy(update={"stackup": Stackup(layers=(top, *rows, bottom))})


def _constraints(limit: float, mask: dict[str, object] | None = None, **group: object) -> Constraints:
    addr = {"name": "ADDR", "nets": ["A*"], "source": SOURCE} | (
        group or {"relative_to": "CLK", "max_skew": f"{limit} ps"}
    )
    return constraints_from_data({"version": 1, "groups": [addr], **({"solder_mask": mask} if mask else {})})


def _skew(board: Board, constraints: Constraints) -> CheckResult:
    result = skew(board, constraints)
    assert isinstance(result, CheckResult)
    return result


def _a0(board: Board, mask: dict[str, object] | None = None) -> float:
    """|A0 - CLK| in ps, read from a finding against a tiny limit."""
    found = {f.subject: f.measured for f in _skew(board, _constraints(0.001, mask)).findings}
    assert found["A0"] is not None
    return found["A0"]


def _thick(value: str) -> dict[str, object]:
    return {"thickness": value, "source": SOURCE}


def test_flip_steady_and_hidden() -> None:
    board = _board()
    ends = sorted(_a0(board, _thick(t)) for t in ("0.01 mm", "0.03 mm"))
    nominal = _a0(board)
    assert ends[0] < nominal < ends[1]
    # limit between the nominal and the lower end: over it now, not at every end
    over = _skew(board, _constraints((ends[0] + nominal) / 2, RANGE))
    by_net = {f.subject: f for f in over.findings}
    assert by_net["A0"].severity is Severity.WARNING
    assert (
        f"within the limit for part of the mask tolerance ({ends[0]:.1f} to {ends[1]:.1f} ps)" in by_net["A0"].message
    )
    assert by_net["A2"].severity is Severity.ERROR and "mask tolerance" not in by_net["A2"].message
    # limit between the nominal and the upper end: no finding, but named in the note
    under = _skew(board, _constraints((ends[1] + nominal) / 2, RANGE))
    assert "A0" not in {f.subject for f in under.findings}
    assert under.note is not None and "mask tolerance thickness 0.01 to 0.03 mm" in under.note
    assert f"over the limit only at an end: A0 {ends[0]:.1f} to {ends[1]:.1f} ps" in under.note


def test_no_range_or_no_solve_changes_nothing() -> None:
    plain = _skew(_board(), _constraints(5))
    assert plain.note is not None and "tolerance" not in plain.note
    # without a mask eps_r the closed form stays, and there is nothing to vary
    bare = _skew(_board(None), _constraints(5, RANGE))
    assert bare.note is not None and "tolerance" not in bare.note
    assert bare.findings == _skew(_board(None), _constraints(5)).findings


def test_corners_and_shortcut_equal_a_full_measurement() -> None:
    board = _board()
    mask = _constraints(5, {**RANGE, "min_eps_r": 3.3, "max_eps_r": 4.3}).spec.solder_mask
    delays = SolvedDelays(board, mask)
    rows = net_lengths(board, ["A0", "CLK_P"], delays=delays)
    corners = delays.corners()
    assert len(corners) == 4 and len({c.sources() for c in corners}) == 1  # nothing used yet
    for corner in corners:
        full = net_lengths(board, ["A0", "CLK_P"], delays=corner)
        for row, want in zip(rows, full, strict=True):
            assert at_speeds(row, delays, corner).delay_ps == pytest.approx(want.delay_ps, abs=1e-9)
            assert row.delay_ps != want.delay_ps


def test_delay_range_uses_the_tolerance() -> None:
    board = _board()
    rows = {r.net: r.delay_ps for r in net_lengths(board, ["A0"], delays=SolvedDelays(board))}
    assert rows["A0"] is not None
    result = delay_range(board, _constraints(0, RANGE, max_delay=f"{rows['A0'] - 0.1} ps"))
    got = {f.subject: f.severity for f in result.findings}
    assert got["A0"] is Severity.WARNING and got["A2"] is Severity.ERROR
    assert result.note is not None and "mask tolerance" in result.note


def test_middle_of_the_range_when_no_value_is_given() -> None:
    mask = {"min_eps_r": 3.0, "max_eps_r": 4.0, "source": SOURCE}
    note = _skew(_board(None), _constraints(5, mask)).note
    assert note is not None and "eps_r 3.5 (eps_r from the middle of its range: fab sheet 2, mask)" in note


def test_stackup_value_outside_the_range_is_refused() -> None:
    mask = {"min_thickness": "0.03 mm", "max_thickness": "0.04 mm", "source": SOURCE}
    with pytest.raises(ConstraintsError, match="outside the range"):
        skew(_board(), _constraints(5, mask))
    skew(_board(), _constraints(5, {**mask, "thickness": "0.035 mm"}))


@pytest.mark.parametrize(
    "mask",
    [
        {"min_thickness": "0.01 mm"},
        {"max_eps_r": 4.0},
        {"min_thickness": "0.03 mm", "max_thickness": "0.01 mm"},
        {"min_eps_r": 4.0, "max_eps_r": 3.0},
        {"eps_r": 5.0, "min_eps_r": 3.0, "max_eps_r": 4.0},
        {"min_thickness": "0 mm", "max_thickness": "0.01 mm"},
    ],
)
def test_bad_ranges_are_refused(mask: dict[str, object]) -> None:
    with pytest.raises(ConstraintsError):
        _constraints(5, {**mask, "source": SOURCE})


def test_zynq_flips_between_the_two_mask_figures() -> None:
    """0.0127 mm (stackup) to 0.0254 mm (tuning profiles): the 10 and 26 of D-152."""
    path = ROOT / "boards" / "zynq7035-som" / "XC7Z035.kicad_pcb"
    if not path.is_file():
        pytest.skip("XC7Z035.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    board = load_board(path)
    base, _ = resolve(load_constraints(path.parent / "constraints.yaml"), board)
    mask = {"min_thickness": "0.0127 mm", "max_thickness": "0.0254 mm", "source": SOURCE}
    spec = ConstraintSet.model_validate(base.spec.model_dump() | {"solder_mask": mask})
    result = _skew(board, base.model_copy(update={"spec": spec}))
    assert Counter(f.severity for f in result.findings) == {Severity.ERROR: 10, Severity.WARNING: 26}


def test_crosstalk_saturation_uses_the_solved_speed() -> None:
    board = _board()
    raw = {"name": "A", "nets": ["A*"], "rise_time": "100 ps", "max_crosstalk": "5 %", "source": SOURCE}
    c = constraints_from_data({"version": 1, "groups": [raw]})
    speed = SolvedDelays(board).line_ps_per_mm("F.Cu", 0.1)
    assert speed is not None
    pairs = crosstalk_pairs(_near(board), c)
    assert pairs and all(p.lsat == pytest.approx(100 / speed / 2) for p in pairs)
    result = crosstalk(_near(board), c)
    assert result.note is not None and "outer-layer speed: F.Cu 2D solve, mask 0.02 mm" in result.note


def _near(board: Board) -> Board:
    """A1 moved to 0.2 mm beside A0."""
    segs = tuple(
        s.model_copy(update={"start": Point(x=s.start.x, y=5.2), "end": Point(x=s.end.x, y=5.2)})
        if s.net == "A1"
        else s
        for s in board.segments
    )
    return board.model_copy(update={"segments": segs})


def test_line_speed_matches_the_routed_one() -> None:
    delays = SolvedDelays(_board())
    path = ((0.0, 0.0), (40.0, 0.0))
    assert delays.line_ps_per_mm("F.Cu", 0.1, 0.1) == pytest.approx(
        delays.segment_ps_per_mm("CLK_P", "F.Cu", 0.1, path), rel=1e-6
    )
    assert delays.line_ps_per_mm("F.Cu", 0.1, 50.0) == delays.line_ps_per_mm("F.Cu", 0.1)
    inner = delays.board.copper_layers[1]
    assert delays.line_ps_per_mm(inner, 0.1, 0.1) == delays.track_ps_per_mm(inner, 0.1)


def test_lengths_command_uses_the_mask(tmp_path: Path) -> None:
    board = ROOT / "tests" / "data" / "four_layer.kicad_pcb"
    cons = tmp_path / "c.yaml"
    source = '{document: fab sheet, revision: "2", section: mask}'
    cons.write_text(f"version: 1\nsolder_mask: {{thickness: 0.02 mm, eps_r: 3.5, source: {source}}}\n")
    plain = CliRunner().invoke(app, ["lengths", str(board)])
    solved = CliRunner().invoke(app, ["lengths", str(board), "--constraints", str(cons)])
    assert plain.exit_code == solved.exit_code == 0, solved.output
    assert "Hammerstad" in plain.output and "2D solve, mask 0.02 mm eps_r 3.5" in solved.output
    assert CliRunner().invoke(app, ["lengths", str(board), "--constraints", str(tmp_path / "no.yaml")]).exit_code == 2
