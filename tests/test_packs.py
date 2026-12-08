# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Rule packs: validation, lane derivation, merge order, findings equal to hand-written groups."""

from pathlib import Path

import pytest

from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, CheckSpec
from skewgate.checks.t1.skew import skew
from skewgate.constraints import Constraints, ConstraintsError, constraints_from_data
from skewgate.constraints.packs import RULES_DIR, find_pack, load_pack, resolve, unverified
from skewgate.pipeline import run_pipeline
from skewgate.report import summary
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder

SRC = {"document": "test doc", "revision": "A", "section": "1"}


def _skew(board: Board, c: Constraints) -> list[tuple[str, str, float | None, float | None]]:
    result = skew(board, c)
    assert isinstance(result, CheckResult)
    return [(f.rule_id, f.subject, f.measured, f.limit) for f in result.findings]


@pytest.mark.parametrize("path", sorted(RULES_DIR.glob("*.yaml")), ids=lambda p: p.stem)
def test_packs_validate(path: Path) -> None:
    pack = load_pack(path)
    assert pack.pack.name == path.stem
    for t in pack.templates:
        assert all(lim.source.document for _, lim in t.limits())


def test_pack_lanes_match_hand_written_group() -> None:
    for name in ("bus_matched", "bus_skewed"):
        board = FIXTURES[name]().build()
        packed, notes = resolve(constraints_from_data({"includes": ["ddr3"]}), board)
        (lane,) = [g for g in packed.spec.groups if g.name.startswith("DQ_lane")]
        assert lane.name == "DQ_lane0" and len(lane.nets) == 8 and lane.relative_to is None
        assert notes == ["ddr3: DQ_lane0 has no DQS0 on the board; window skew used"]
        hand = constraints_from_data({"groups": [{"name": "DQ", "nets": ["DQ*"], "max_skew": "5 ps", "source": SRC}]})
        assert _skew(board, packed) == _skew(board, hand)
    assert [s for _, s, _, _ in _skew(FIXTURES["bus_skewed"]().build(), packed)] == ["DQ7"]


def test_derivation_with_prefix_and_pairs() -> None:
    b = BoardBuilder()
    nets = [f"DDR3_DQ{i}" for i in range(16)] + ["DDR3_DM0", "DDR3_DM1", "DDR3_A0", "DDR3_BA0", "SATA0"]
    nets += [f"DDR3_{p}_{s}" for p in ("DQS0", "DQS1", "CK") for s in "PN"]
    b.net(*nets)
    packed, notes = resolve(constraints_from_data({"includes": ["ddr3", "artix7"]}), b.build())
    groups = {g.name: g for g in packed.spec.groups}
    assert sorted(groups) == ["ADDR_CMD", "CK_pair", "DQS0_pair", "DQS1_pair", "DQ_lane0", "DQ_lane1"]
    assert groups["DQ_lane1"].relative_to == "DDR3_DQS1" and "DDR3_DM1" in groups["DQ_lane1"].nets
    assert groups["ADDR_CMD"].nets == ("DDR3_A0", "DDR3_BA0") and groups["ADDR_CMD"].relative_to == "DDR3_CK"
    assert groups["CK_pair"].pairs and notes == []
    assert len(unverified(packed)) == 6 + 4  # six group limits + two impedance targets with tolerance


def test_board_entries_override_pack() -> None:
    board = FIXTURES["bus_skewed"]().build()
    own = {"name": "DQ_lane0", "nets": ["DQ*"], "max_skew": "20 ps", "source": SRC}
    packed, _ = resolve(constraints_from_data({"includes": ["ddr3"], "groups": [own]}), board)
    lane = next(g for g in packed.spec.groups if g.name == "DQ_lane0")
    assert lane.max_skew is not None and lane.max_skew.value == 20 and lane.max_skew.verified


def test_include_errors(tmp_path: Path) -> None:
    with pytest.raises(ConstraintsError, match="lower-case"):
        find_pack("../etc/passwd")
    with pytest.raises(ConstraintsError, match=r"no nope\.yaml"):
        find_pack("nope")
    (tmp_path / "local.yaml").write_text(
        "version: 1\npack: {name: local, title: Local}\nderive: [{template: x, name: y, members: [{regex: a}]}]\n"
    )
    with pytest.raises(ConstraintsError, match="unknown template"):
        load_pack(find_pack("local", tmp_path))


def test_report_mentions_unverified(tmp_path: Path) -> None:
    path = FIXTURES["bus_skewed"]().write(tmp_path / "bus_skewed.kicad_pcb")
    c = tmp_path / "c.yaml"
    c.write_text("version: 1\nincludes: [ddr3]\n")
    report = run_pipeline(path, 1, c, specs=[CheckSpec("t1.skew", 1, skew)])
    text = summary(report)
    assert "constraints: 5 limit(s) not verified against their source" in text
    assert "window skew used" in text
    assert "limit not verified against its source" in report.findings[0].message
