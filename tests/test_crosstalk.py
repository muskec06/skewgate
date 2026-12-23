# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Crosstalk screen against hand calculations."""

from pathlib import Path

import pytest

from skewgate.board.delay import StackupDelays
from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t2.crosstalk import crosstalk, crosstalk_pairs
from skewgate.constraints import Constraints, load_constraints
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import XTALK


def _hand(d: float, length: float, rise_ps: float, ps_per_mm: float) -> float:
    h = 0.5 + 0.035  # F.Cu to In1.Cu, copper center to copper center
    lsat = rise_ps / ps_per_mm / 2
    return 100 * min(1.0, length / lsat) / (1 + (d / h) ** 2)


def test_ranking_and_values() -> None:
    board = FIXTURES["tight_parallel"]().build()
    per_mm = StackupDelays(board).track_ps_per_mm("F.Cu", 0.1)
    assert per_mm is not None
    pairs = crosstalk_pairs(board, load_constraints(XTALK))
    assert {(pairs[0].victim, pairs[0].aggressor), (pairs[1].victim, pairs[1].aggressor)} == {("A", "B"), ("B", "A")}
    assert pairs[0].estimate_pct == pytest.approx(_hand(0.2, 10.0, 1000, per_mm))
    cd = next(p for p in pairs if (p.victim, p.aggressor) == ("C", "D"))
    assert cd.estimate_pct == pytest.approx(_hand(0.6, 10.0, 1000, per_mm))
    assert cd.estimate_pct < pairs[0].estimate_pct


def test_check_findings(tmp_path: Path) -> None:
    board = FIXTURES["tight_parallel"]().build()
    res = crosstalk(board, load_constraints(XTALK))
    assert isinstance(res, CheckResult) and not res.findings  # over 5 % in the screen, about 2.7 % solved
    strict = tmp_path / "c.yaml"
    strict.write_text(XTALK.read_text().replace("max_crosstalk: 5", "max_crosstalk: 2"))
    res = crosstalk(board, load_constraints(strict))
    assert isinstance(res, CheckResult) and res.note is not None
    assert {f.subject.split(" + ")[0] for f in res.findings} == {"A <- B", "B <- A"}
    values = [f.measured or 0 for f in res.findings]
    assert values == sorted(values, reverse=True) and all(2 < v < 5 for v in values)
    assert all(f.unit == "pct" and "not sign-off" in f.message for f in res.findings)
    assert res.findings[0].subject in res.note
    with pytest.raises(SkipCheck):
        crosstalk(board, Constraints())


def test_broadside_adjacent_layer() -> None:
    b = BoardBuilder()
    b.track("A", [(0, 0), (10, 0)], width=0.1)
    b.track("B", [(0, 0), (10, 0)], width=0.1, layer="In1.Cu")
    board = b.build()
    pairs = crosstalk_pairs(board, load_constraints(XTALK))
    ab = next(p for p in pairs if (p.victim, p.aggressor) == ("A", "B"))
    assert ab.d_min == pytest.approx(0.535) and ab.length == pytest.approx(10.0)


def test_calibrated_table_covers_the_grid() -> None:
    """D-064/D-078: every table cell is at least 1.1 x each solved c on its corners, and the
    generated table equals the one recorded with the grid."""
    import json
    from pathlib import Path

    from skewgate.sim.crosstalk_table import KB_TABLE, S_H, W_H

    data = json.loads((Path(__file__).parent.parent / "evals" / "crosstalk_calibration.json").read_text())
    assert data["points"] >= 600
    assert {k: [list(r) for r in v] for k, v in KB_TABLE.items()} == data["table"]
    for row in data["rows"]:
        i0, j0 = W_H.index(row["w_h"]), S_H.index(row["s_h"])
        for i in (i0 - 1, i0):
            for j in (j0 - 1, j0):
                if 0 <= i < len(W_H) - 1 and 0 <= j < len(S_H) - 1:
                    assert row["c"] * 1.1 <= KB_TABLE[row["kind"]][i][j]


def test_calibrated_pair_estimate() -> None:
    from skewgate.checks.t2.crosstalk import Coupling
    from skewgate.sim.crosstalk_table import KB_TABLE
    from skewgate.sim.noise import kb_bound

    c = Coupling("V", "A", "G", length=50.0, d_min=0.2, h=0.1, lsat=10.0, width=0.1)
    assert c.calibrated
    assert c.estimate_pct == pytest.approx(100 * KB_TABLE["stripline"][1][2] / 2)  # w/H 1 (0.75-1), S/H 1
    assert kb_bound(True, 1.0, 1.0) == KB_TABLE["microstrip"][1][2]
    assert kb_bound(False, 3.0, 4.0) == KB_TABLE["stripline"][-1][-1]
    broadside = Coupling("V", "A", "G", length=50.0, d_min=0.2, h=0.1, lsat=10.0, width=0.1, dz=0.1)
    assert not broadside.calibrated and broadside.estimate_pct == pytest.approx(100 / 5)


def test_outer_pieces_are_solved_under_the_mask(tmp_path: Path) -> None:
    """D-193: the constraints' mask (or the stackup's) enters the solve and raises the noise."""
    board = FIXTURES["tight_parallel"]().build()
    path = tmp_path / "c.yaml"
    text = XTALK.read_text().replace("max_crosstalk: 5", "max_crosstalk: 1")
    noise: list[float] = []
    mask = "solder_mask: {thickness: 0.0254 mm, eps_r: 3.5, source: {document: test, revision: '1', section: '1'}}\n"
    for extra in ("", mask):
        path.write_text(text + extra)
        res = crosstalk(board, load_constraints(path))
        assert isinstance(res, CheckResult) and res.findings
        noise.append(res.findings[0].measured or 0.0)
    assert 1.01 < noise[1] / noise[0] < 1.3
