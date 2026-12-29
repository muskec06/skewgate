# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Rule packs: validation, lane derivation, merge order, findings equal to hand-written groups."""

from pathlib import Path

import pytest

from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, CheckSpec
from skewgate.checks.t1.skew import skew
from skewgate.constraints import Constraints, ConstraintsError, constraints_from_data
from skewgate.constraints.init import build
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
        assert "for the highest rate" in notes[0]  # no data_rate (D-313)
        assert notes[1:] == ["ddr3: DQ_lane0 has no DQS0 or LDQS or DQSL on the board; window skew used"]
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
    assert groups["CK_pair"].pairs and len(notes) == 1 and "for the highest rate" in notes[0]  # no data_rate (D-313)
    assert unverified(packed) == []  # every pack limit verified or accepted (D-061, D-062)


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
    src = "{document: t, revision: '1', section: s}"
    lane = f"{{name: DQ_lane0, nets: ['DQ*'], max_skew: 5 ps, verified: false, source: {src}}}"
    c.write_text(f"version: 1\nincludes: [ddr3]\ngroups: [{lane}]\n")
    report = run_pipeline(path, 1, c, specs=[CheckSpec("t1.skew", 1, skew)])
    text = summary(report)
    assert "constraints: 1 limit(s) not verified against their source" in text  # the own lane only
    assert "window skew used" in text
    assert "limit not verified against its source" in report.findings[0].message


def test_prefix_filter_and_endpoints() -> None:
    """D-037: `prefixes` keeps other buses (QSPI DQ) out of DDR lanes; `endpoints`
    measures FPGA to DRAM and leaves out nets that miss one."""
    from skewgate.checks.t1.skew import skew
    from skewgate.constraints import constraints_from_data
    from skewgate.constraints.packs import resolve
    from tests.fixtures.builder import BoardBuilder

    b = BoardBuilder()
    for i, net in enumerate(["DDR3_DQ0", "DDR3_DQS0_P", "DDR3_DQS0_N", "ROT_QSPI_DQ0", "DDR3_CS"]):
        y = i * 1.0
        if net != "DDR3_CS":
            b.pad("U14", str(i), net, (0, y))
        b.pad("U7", str(i), net, (20, y)).pad("R1", str(i), net, (30, y))
        b.track(net, [(0, y), (30, y)] if net != "DDR3_CS" else [(20, y), (30, y)])
    board = b.build()
    data = {"version": 1, "includes": ["ddr3"], "prefixes": {"ddr3": "DDR3_"}, "endpoints": {"*": ["U14", "U7"]}}
    spec = resolve(constraints_from_data(data, None), board)[0]
    lane = next(g for g in spec.spec.groups if g.name == "DQ_lane0")
    assert lane.nets == ("DDR3_DQ0",) and lane.relative_to == "DDR3_DQS0"
    res = skew(board, spec)
    assert not isinstance(res, list)
    # all lanes 20 mm FPGA-DRAM (the 10 mm tails ignored); ADDR_CMD only held DDR3_CS
    assert [(f.subject, "matches no routed net" in f.message) for f in res.findings] == [("ADDR_CMD", True)]
    assert res.note is not None and "DDR3_CS (no pad on U14 or U7)" in res.note


def test_ddr4_derivation() -> None:
    """DDR4 pack: DBI lanes, BG/ACT_N/PAR in ADDR_CMD, ALERT_N/RESET_N left out."""
    b = BoardBuilder()
    nets = [f"DDR4_DQ{i}" for i in range(16)] + ["DDR4_DM_DBI0", "DDR4_DM_DBI1"]
    nets += ["DDR4_A0", "DDR4_A16_RAS_N", "DDR4_BA0", "DDR4_BG0", "DDR4_ACT_N", "DDR4_PAR", "DDR4_CS_N"]
    nets += ["DDR4_CKE", "DDR4_ODT", "DDR4_ALERT_N", "DDR4_RESET_N", "QSPI_DQ0"]
    nets += [f"DDR4_{p}_{s}" for p in ("DQS0", "DQS1", "CK0") for s in "PN"]
    b.net(*nets)
    data = {"includes": ["ddr4"], "prefixes": {"ddr4": "DDR4_"}}
    packed, notes = resolve(constraints_from_data(data), b.build())
    groups = {g.name: g for g in packed.spec.groups}
    assert sorted(groups) == ["ADDR_CMD", "CK_pair", "DQS0_pair", "DQS1_pair", "DQ_lane0", "DQ_lane1"]
    assert groups["DQ_lane1"].relative_to == "DDR4_DQS1" and "DDR4_DM_DBI1" in groups["DQ_lane1"].nets
    assert len(groups["DQ_lane0"].nets) == 9
    dqs = groups["DQS0_pair"]  # phase-27/02 (D-142): CK to DQS window from UG583 Table 26
    assert dqs.clock == "DDR4_CK0" and dqs.min_clock_lag is not None and dqs.max_clock_lag is not None
    assert (dqs.min_clock_lag.value, dqs.max_clock_lag.value) == (-149.0, 1796.0)
    assert "Table 26" in dqs.max_clock_lag.source.section and dqs.max_pair_skew is not None
    addr = groups["ADDR_CMD"]
    assert addr.relative_to == "DDR4_CK0" and "DDR4_ALERT_N" not in addr.nets and "DDR4_RESET_N" not in addr.nets
    assert set(addr.nets) == {
        "DDR4_A0",
        "DDR4_A16_RAS_N",
        "DDR4_BA0",
        "DDR4_BG0",
        "DDR4_ACT_N",
        "DDR4_PAR",
        "DDR4_CS_N",
        "DDR4_CKE",
        "DDR4_ODT",
    }
    assert groups["CK_pair"].pairs and len(notes) == 1 and "for the highest rate" in notes[0]  # no data_rate (D-313)


def _dimm_board(library: str, footprint: str) -> Board:
    b = BoardBuilder()
    nets = [f"DQ{i}" for i in range(8)] + ["DQS0_P", "DQS0_N", "CK0_P", "CK0_N", "A0"]
    for k, net in enumerate(nets):
        length = 50.0 if net.startswith("CK") else 10.0  # CK - DQS about +228 ps
        b.pad("U1", net, net, (0, k)).pad("J1", net, net, (length, k)).track(net, [(0, k), (length, k)])
    board = b.build()
    fps = tuple(
        fp.model_copy(update={"lib_id": f"{library}:{footprint if fp.refdes == 'J1' else 'FPGA'}"})
        for fp in board.footprints
    )
    return board.model_copy(update={"footprints": fps})


def _lag_limits(pack: str, topology: str | None) -> tuple[list[float | None], str, list[str]]:
    data: dict[str, object] = {"includes": [pack], "endpoints": {"*": ["U1", "J1"]}}
    if topology:
        data["topology"] = {pack: topology}
    board = _dimm_board("lib", "Socket_DIMM")
    packed, notes = resolve(constraints_from_data(data), board)
    result = skew(board, packed)
    assert isinstance(result, CheckResult)
    return [f.limit for f in result.findings if f.rule_id == "t1.clock_lag"], result.note or "", notes


def test_dimm_topology() -> None:
    """phase-28/02 (D-146): ddr4 swaps to UG583 Table 43; ddr3 reports the lag at the socket without a limit."""
    assert _lag_limits("ddr4", None)[0] == [] and _lag_limits("ddr4", "component")[0] == []
    limits, _, notes = _lag_limits("ddr4", "dimm")
    assert limits == [150.0, 150.0] and any("topology dimm" in n for n in notes)
    limits, note, _ = _lag_limits("ddr3", "dimm")
    assert limits == [] and "DQS0_pair" in note and "(no limit)" in note
    for name in ("ddr3", "ddr4"):
        pack = load_pack(find_pack(name))
        for t in pack.topologies["dimm"]:
            assert all(lim.verified and lim.source.section for _, lim in t.limits())
        assert [t.name for t in pack.for_topology("dimm").templates] == [t.name for t in pack.templates]


def test_dimm_topology_errors() -> None:
    with pytest.raises(ConstraintsError, match="not in includes"):
        constraints_from_data({"includes": ["ddr3"], "topology": {"ddr4": "dimm"}})
    with pytest.raises(ConstraintsError, match="topology"):
        constraints_from_data({"includes": ["ddr4"], "topology": {"ddr4": "sodimm"}})
    c = constraints_from_data({"includes": ["ecp5-ddr3"], "topology": {"ecp5-ddr3": "dimm"}})
    with pytest.raises(ConstraintsError, match="ecp5-ddr3 has no limits for topology dimm"):
        resolve(c, _dimm_board("lib", "x"))


def test_init_finds_the_socket_by_its_own_name() -> None:
    assert "topology: {ddr3: dimm}" in build(_dimm_board("lib", "Socket_DIMM"), "b.kicad_pcb").text
    assert "topology" not in build(_dimm_board("my-rdimm-lib", "FBGA-78"), "b.kicad_pcb").text
