# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Synthetic fly-by fixture (phase-26/01, D-133): the committed files match their generator, the
board loads with the expected items, and the seeded geometry is where the script says."""

from __future__ import annotations

import collections
import importlib.util
import itertools
import json
import shutil
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

from skewgate.board import load_board
from skewgate.board.length import pad_to_pad
from skewgate.board.model import Board

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "boards" / "flyby-fixture" / "flyby-fixture.kicad_pcb"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("make_flyby_fixture", ROOT / "scripts" / "make_flyby_fixture.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _pin(board: Board, ref: str, net: str) -> str:
    return next(p.pin for p in board.pads if p.refdes == ref and p.net == net)


def _mm(board: Board, net: str, ref: str) -> float:
    r = pad_to_pad(board, net, ("U1", _pin(board, "U1", net)), (ref, _pin(board, ref, net)))
    assert r is not None, (net, ref)
    return r.length_mm


def test_generator_matches_committed_files() -> None:
    mod = _script()
    assert mod.build().text() == BOARD.read_text(encoding="utf-8")
    assert mod.project() == (BOARD.parent / "flyby-fixture.kicad_pro").read_text(encoding="utf-8")


def test_items() -> None:
    board = load_board(BOARD)
    # 21 trunk nets (19 address/command + CK pair), 4 lanes x 11 nets, GND
    assert len(board.nets) == 66
    assert collections.Counter(p.refdes for p in board.pads) == {
        "U1": 65,
        "U2": 32,
        "U3": 32,
        "U4": 32,
        "U5": 32,
        "RN1": 21,
    }
    assert len(board.vias) == 21 * 4 + 44  # a stub via per trunk net and DRAM, one per lane net
    assert {v.via_type for v in board.vias} == {"through"}


def test_seeded_geometry() -> None:
    board = load_board(BOARD)
    drams = ("U2", "U3", "U4", "U5")
    # fly-by: each DRAM 15 mm further down the trunk; fault 1 adds 8 mm to U4's A2 stub
    a2 = [_mm(board, "DDR3_A2", r) for r in drams]
    a3 = [_mm(board, "DDR3_A3", r) for r in drams]
    # A2 vs A3: via 0.6 mm nearer, stub 0.5 mm longer -> -0.1 mm, except U4
    assert [round(b - a, 3) for a, b in zip(a3, a2, strict=True)] == pytest.approx([-0.1, -0.1, 7.9, -0.1])
    ck = [_mm(board, "DDR3_CK_P", r) for r in drams]
    assert [round(b - a, 3) for a, b in itertools.pairwise(ck)] == pytest.approx([15.0, 15.0, 15.0])
    # fault 2: lane 3 is 12 mm longer, so CK minus DQS breaks the +6.4 mm of lanes 0-2
    dqs = [_mm(board, f"DDR3_DQS{d}_P", r) for d, r in enumerate(drams)]
    assert [round(c - q, 2) for c, q in zip(ck, dqs, strict=True)] == pytest.approx([6.4, 6.4, 6.4, -5.6])
    for d, ref in enumerate(drams):  # every lane stays matched: DQ, DM and DQS N as long as DQS P
        nets = [f"DDR3_DQ{8 * d + i}" for i in range(8)] + [f"DDR3_DM{d}", f"DDR3_DQS{d}_N"]
        assert [_mm(board, n, ref) for n in nets] == pytest.approx([dqs[d]] * 10, abs=1e-6)


@pytest.mark.kicad
def test_kicad_drc_clean(tmp_path: Path) -> None:
    cli = shutil.which("kicad-cli")
    if cli is None:
        pytest.skip("kicad-cli missing")
    out = tmp_path / "drc.json"
    subprocess.run([cli, "pcb", "drc", "--format", "json", "-o", str(out), str(BOARD)], check=True, capture_output=True)

    data = json.loads(out.read_text())
    assert data["unconnected_items"] == []
    assert {v["type"] for v in data["violations"]} == {"lib_footprint_issues"}  # no "fixture" footprint library


def test_per_device_findings(monkeypatch: pytest.MonkeyPatch) -> None:
    """phase-26/02 (D-134): T2 flags the seeded long stub at U4; phase-26/03 (D-135): and CK before DQS3 at U5."""
    from skewgate.board import kicad_drc
    from skewgate.pipeline import run_pipeline

    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)  # own checks only
    report = run_pipeline(BOARD, 2, BOARD.parent / "constraints.yaml")
    found = [(f.rule_id, f.subject, f.message.split(":")[0]) for f in report.findings if f.rule_id != "t2.impedance"]
    assert found == [
        ("t1.clock_lag", "DDR3_DQS3_N", "group DQS3_pair"),
        ("t1.clock_lag", "DDR3_DQS3_P", "group DQS3_pair"),
        ("t1.skew", "DDR3_A2", "group ADDR_CMD_D2"),
    ]
    assert len(report.findings) == 8  # and five cross-sections drawn without an impedance target (D-192)


def test_device_rows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """phase-27/03: one row per DRAM from what t1.skew measured; U5 shows the CK-before-DQS3 lag."""
    from skewgate.board import kicad_drc
    from skewgate.pipeline import run_pipeline
    from skewgate.report.html import render_html
    from skewgate.report.write import summary, write_report

    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    report = run_pipeline(BOARD, 1, BOARD.parent / "constraints.yaml")
    rows = {d.refdes: d for d in report.devices}
    assert list(rows) == ["U2", "U3", "U4", "U5"] and {d.driver for d in report.devices} == {"U1"}
    u5 = rows["U5"]
    assert u5.groups == ("ADDR_CMD_D3", "CK_pair_D3", "DQS3_pair", "DQ_lane3")
    assert u5.clock_lag_min is not None and u5.clock_lag_min < 0 and u5.clock_lag_window == "0 to 1600 ps"
    assert u5.findings == 2 and u5.addr_cmd_group == "ADDR_CMD_D3"
    u4 = rows["U4"]
    assert u4.findings == 1 and u4.addr_cmd_skew is not None and u4.addr_cmd_limit == 25.0 and u4.addr_cmd_skew > 25
    text = summary(report)
    assert "  U5 from U1: 4 groups, addr/cmd" in text and "window 0 to 1600 ps, 2 findings" in text
    assert "<h2>Per device</h2>" in render_html(report)
    write_report(report, tmp_path)
    data = json.loads((tmp_path / "findings.json").read_text())
    assert [d["refdes"] for d in data["devices"]] == ["U2", "U3", "U4", "U5"]
    assert all("devices" not in c for c in data["checks"])
