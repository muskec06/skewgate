# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Solved outer-layer speeds along a route (sim/outer_speed.py, D-151)."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from skewgate.board.delay import StackupDelays, ps_per_mm
from skewgate.board.length import net_lengths
from skewgate.board.model import Board, Stackup, StackupLayer
from skewgate.checks.registry import CheckResult
from skewgate.checks.t1.skew import skew
from skewgate.constraints import constraints_from_data, load_constraints
from skewgate.constraints.init import build
from skewgate.constraints.model import Constraints, ConstraintsError
from skewgate.constraints.packs import resolve, unverified
from skewgate.constraints.pairs import partner
from skewgate.constraints.schema import ConstraintSet
from skewgate.report.model import Finding
from skewgate.sim.microstrip import OuterSection, eps_eff, eps_eff_fast
from skewgate.sim.outer_speed import COUPLED_HEIGHTS, SolvedDelays, pair_speed, polyline
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import BUS

SECTION = OuterSection(0.1, 0.1, 4.2, 0.035, mask=0.0127, mask_eps_r=3.5)


def _masked(board: Board, eps_r: float | None = 3.5) -> Board:
    """The board with a 0.0127 mm mask on both sides and 0.1 mm, eps_r 4.2 dielectrics."""
    assert board.stackup is not None
    rows = [
        la.model_copy(update={"thickness": 0.1, "epsilon_r": 4.2}) if la.type != "copper" else la
        for la in board.stackup.layers
    ]
    top, bottom = (
        StackupLayer(name=f"{side}.Mask", type="Solder Mask", thickness=0.0127, epsilon_r=eps_r) for side in "FB"
    )
    return board.model_copy(update={"stackup": Stackup(layers=(top, *rows, bottom))})


def _speed(section: OuterSection) -> float:
    return ps_per_mm(eps_eff(section, odd=section.gap is not None))


def _pair_board(eps_r: float | None = 3.5) -> Board:
    """CK_P 20 mm straight; CK_N beside it at a 0.1 mm gap for the first 10 mm, then 5 mm away."""
    b = BoardBuilder().net("CK_P", "CK_N", "DQ0")
    b.track("CK_P", [(0, 0), (10, 0)], width=0.1).track("CK_P", [(10, 0), (20, 0)], width=0.1)
    b.track("CK_N", [(0, 0.2), (10, 0.2), (10, 5), (20, 5)], width=0.1)
    b.track("DQ0", [(0, -0.2), (20, -0.2)], width=0.1)
    return _masked(b.build(), eps_r)


def test_partner_from_either_side() -> None:
    names = {"CK_P", "CK_N", "DQS_T", "DQS_C", "RESET_N"}
    assert [partner(n, names) for n in ("CK_P", "CK_N", "DQS_C", "RESET_N", "DQ0")] == [
        "CK_N", "CK_P", "DQS_T", None, None,
    ]  # fmt: skip


def test_speed_follows_the_gap_along_the_route() -> None:
    delays = SolvedDelays(_pair_board())
    single, odd = _speed(SECTION), _speed(replace(SECTION, gap=0.1))
    beside = delays.segment_ps_per_mm("CK_P", "F.Cu", 0.1, ((0.0, 0.0), (9.0, 0.0)))
    apart = delays.segment_ps_per_mm("CK_P", "F.Cu", 0.1, ((13.0, 0.0), (20.0, 0.0)))
    both = delays.segment_ps_per_mm("CK_P", "F.Cu", 0.1, ((0.0, 0.0), (20.0, 0.0)))
    assert beside == pytest.approx(odd, rel=0.003)
    assert apart == pytest.approx(single, rel=0.003)
    assert both is not None and odd < both < single
    # a single-ended net 0.1 mm beside the pair is not coupled to it
    assert delays.segment_ps_per_mm("DQ0", "F.Cu", 0.1, ((0.0, -0.2), (20.0, -0.2))) == pytest.approx(single, rel=0.003)


def test_inner_layer_keeps_closed_form() -> None:
    board = _pair_board()
    inner = board.copper_layers[1]
    path = ((0.0, 0.0), (1.0, 0.0))
    assert SolvedDelays(board).segment_ps_per_mm("CK_P", inner, 0.1, path) == StackupDelays(board).track_ps_per_mm(
        inner, 0.1
    )


def test_missing_mask_data_falls_back() -> None:
    path = ((0.0, 0.0), (1.0, 0.0))
    for board, why in (
        (_masked(FIXTURES["bus_skewed"]().build(), None), "solder mask has no eps_r"),
        (FIXTURES["bus_skewed"]().build(), "no solder mask thickness"),
    ):
        delays = SolvedDelays(board)
        assert delays.sources() is None
        assert delays.segment_ps_per_mm("DQ0", "F.Cu", 0.1, path) == StackupDelays(board).track_ps_per_mm("F.Cu", 0.1)
        text = delays.sources()
        assert text is not None and why in text and "Hammerstad" in text


def test_pair_speed_interpolation_and_far_gap() -> None:
    for gap in (0.06, 0.1, 0.17, 0.5):
        assert pair_speed(SECTION, gap) == pytest.approx(_speed(replace(SECTION, gap=gap)), rel=0.002)
    far = pair_speed(SECTION, COUPLED_HEIGHTS * SECTION.height)
    assert far == pytest.approx(_speed(SECTION), rel=0.003)  # no step where the pair counts as apart


@pytest.mark.parametrize("gap", [None, 0.05, 0.2])
@pytest.mark.parametrize(("width", "height"), [(0.08, 0.1857), (0.1121, 0.0643), (0.25, 0.075)])
def test_coarse_grid_is_close(width: float, height: float, gap: float | None) -> None:
    s = OuterSection(width, height, 4.4, 0.035, gap, mask=0.01, mask_eps_r=3.5)
    odd = gap is not None
    assert math.sqrt(eps_eff_fast(s, odd) / eps_eff(s, odd)) == pytest.approx(1.0, abs=0.002)


def test_arc_polyline() -> None:
    r2 = math.sqrt(0.5)
    line = polyline(((1.0, 0.0), (r2, r2), (0.0, 1.0)))
    assert len(line) == 10 and all(math.hypot(*p) == pytest.approx(1.0) for p in line)
    back = polyline(((0.0, 1.0), (r2, r2), (1.0, 0.0)))
    assert back[1] == pytest.approx(line[-2])


def test_skew_uses_solved_speed_and_says_so() -> None:
    board = _masked(FIXTURES["bus_skewed"]().build())
    constraints = load_constraints(BUS)
    result = skew(board, constraints)
    assert isinstance(result, CheckResult) and result.note is not None
    assert "outer-layer speed: F.Cu 2D solve, mask 0.0127 mm eps_r 3.5" in result.note
    nets = sorted(n.name for n in board.nets)
    closed = {r.net: r.delay_ps for r in net_lengths(board, nets)}
    solved = {r.net: r.delay_ps for r in net_lengths(board, nets, delays=SolvedDelays(board))}
    assert closed.keys() == solved.keys() and closed != solved


SOURCE = {"document": "fab sheet", "revision": "2", "section": "mask"}


def _with_mask(**mask: object) -> Constraints:
    base = load_constraints(BUS)
    spec = base.spec.model_dump() | {"solder_mask": {"source": SOURCE, **mask}}
    return base.model_copy(update={"spec": ConstraintSet.model_validate(spec)})


def _skew(board: Board, constraints: Constraints) -> tuple[list[Finding], str]:
    result = skew(board, constraints)
    assert isinstance(result, CheckResult) and result.note is not None
    return result.findings, result.note


def test_mask_from_constraints_equals_stackup() -> None:
    plain = FIXTURES["bus_skewed"]().build()
    full = _masked(plain)
    want, _ = _skew(full, load_constraints(BUS))
    got, note = _skew(_masked(plain, None), _with_mask(eps_r=3.5))
    assert got == want
    assert "mask 0.0127 mm eps_r 3.5 (eps_r from constraints: fab sheet 2, mask)" in note
    # no mask rows in the stackup at all: both values from the constraints
    stack = full.stackup
    assert stack is not None
    bare = full.model_copy(update={"stackup": Stackup(layers=stack.layers[1:-1])})
    assert _skew(bare, _with_mask(thickness="12.7 um", eps_r=3.5))[0] == want


def test_mask_override_is_named() -> None:
    board = _masked(FIXTURES["bus_skewed"]().build())
    want, _ = _skew(_masked(FIXTURES["bus_skewed"]().build(), 4.0), load_constraints(BUS))
    got, note = _skew(board, _with_mask(eps_r=4.0, verified=False))
    assert got == want
    assert "eps_r from constraints instead of the stackup's 3.5: fab sheet 2, mask, not verified" in note


def test_mask_leaves_inner_layers_and_partial_data_alone() -> None:
    board = _pair_board(None)
    mask = _with_mask(thickness="0.02 mm").spec.solder_mask
    delays = SolvedDelays(board, mask)
    assert delays.solder_mask(board.copper_layers[1]) == StackupDelays(board).solder_mask(board.copper_layers[1])
    path = ((0.0, 0.0), (1.0, 0.0))
    assert delays.segment_ps_per_mm("DQ0", "F.Cu", 0.1, path) == StackupDelays(board).track_ps_per_mm("F.Cu", 0.1)
    assert "solder mask has no eps_r" in (delays.sources() or "")


@pytest.mark.parametrize(
    "mask",
    [{}, {"source": SOURCE}, {"eps_r": 3.5}, {"thickness": "0.02 mm"}, {"eps_r": 0.5, "source": SOURCE},
     {"thickness": "0 mm", "source": SOURCE}, {"thickness": "3 ps", "source": SOURCE}],
)  # fmt: skip
def test_bad_mask_is_refused(mask: dict[str, object]) -> None:
    with pytest.raises(ConstraintsError):
        constraints_from_data({"version": 1, "solder_mask": mask})


def test_mask_survives_packs_and_unverified_is_listed() -> None:
    raw = {"version": 1, "includes": ["ddr3"], "solder_mask": {"eps_r": 3.5, "source": SOURCE, "verified": False}}
    merged, _ = resolve(constraints_from_data(raw), FIXTURES["bus_skewed"]().build())
    assert merged.spec.solder_mask is not None and merged.spec.solder_mask.eps_r == 3.5
    assert "solder_mask.eps_r" in unverified(merged)


def test_init_hints_at_missing_mask_values() -> None:
    plain = FIXTURES["bus_skewed"]().build()
    assert "# solder_mask: {eps_r: ...," in build(_masked(plain, None), "b.kicad_pcb").text
    assert "# solder_mask: {thickness: ... mm, eps_r: ...," in build(plain, "b.kicad_pcb").text
    assert "solder_mask" not in build(_masked(plain), "b.kicad_pcb").text
