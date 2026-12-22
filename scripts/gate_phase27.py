#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 27 gate: fly-by screening holds beyond the fixture.

Parts (all must pass):
1. Public fly-by board (phase-27/01, D-138..D-141): boards/zynq7035-som is screened (T1) with the
   constraints `constraints init` writes (compare: no group or endpoint line), and every own
   finding has a row in docs/triage/zynq7035-som.yaml that is not `false`. kicad-cli 9 cannot load
   this KiCad 10 board: a failed kicad.drc is recorded, not counted (D-140); since D-148 it is
   a tier-2 check and does not run here.
2. ddr4 CK to DQS (phase-27/02, D-142): the ddr4 pack's dqs_pair template has a clock lag window
   whose source names document, revision and section (or no limit, note only); every t1.clock_lag
   finding on data-center-dram-tester is triaged true.
3. Per device (phase-27/03, D-143): findings.json `devices` lists every DRAM (second endpoint) of
   flyby-fixture (U2-U5) and butterstick (U11, U12), and U5 shows the seeded lag finding.
4. Gates 5 and 8-26 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase27_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml
from gate_phase13 import gates
from gate_phase21 import _sk  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gate27"
BOARDS = ROOT / "boards"
ZYNQ = BOARDS / "zynq7035-som" / "XC7Z035.kicad_pcb"
DCT = BOARDS / "data-center-dram-tester" / "data-center-rdimm-ddr4-tester.kicad_pcb"
FLYBY = BOARDS / "flyby-fixture" / "flyby-fixture.kicad_pcb"
BUTTER = BOARDS / "butterstick" / "ButterStick.kicad_pcb"
DEVICES = {"flyby-fixture": ["U2", "U3", "U4", "U5"], "butterstick": ["U11", "U12"]}


def _check(board: Path, name: str) -> tuple[int, dict[str, Any]]:
    out = OUT / name
    args = ["check", str(board), "--tier", "1", "--constraints", str(board.parent / "constraints.yaml")]
    code = _sk([*args, "--out", str(out)]).returncode
    path = out / "findings.json"
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    failed = [c["rule_id"] for c in data.get("checks", []) if c["status"] == "failed"]
    if code not in (0, 1) and failed != ["kicad.drc"]:  # kicad-cli 9 cannot load a KiCad 10 board (D-140)
        return code, {}
    return code, data


def _verdicts(board: Path) -> dict[tuple[str, str], str]:
    rows = yaml.safe_load((ROOT / "docs" / "triage" / f"{board.parent.name}.yaml").read_text(encoding="utf-8"))
    return {(r["rule"], r["subject"]): str(r["verdict"]) for r in rows["findings"]}


def public_board() -> dict[str, object]:
    if not ZYNQ.is_file():
        return {"missing": str(ZYNQ.relative_to(ROOT)), "pass": False}
    res = _sk(["constraints", "init", str(ZYNQ), "--compare", str(ZYNQ.parent / "constraints.yaml")])
    diff = [line for line in res.stdout.splitlines() if line.startswith(("group ", "endpoints "))]
    code, data = _check(ZYNQ, "zynq7035-som")
    if not data:
        return {"exit": code, "pass": False}
    verdicts = _verdicts(ZYNQ)
    own = [(f["rule_id"], f["subject"]) for f in data["findings"] if not str(f["rule_id"]).startswith("kicad.")]
    open_rows = sorted(f"{r} {s}" for r, s in own if verdicts.get((r, s)) in (None, "false"))
    count = {v: sum(1 for k in own if verdicts.get(k) == v) for v in ("true", "undecided")}
    drc = next((c["reason"] for c in data["checks"] if c["rule_id"] == "kicad.drc" and c["status"] != "ok"), None)
    ok = res.returncode == 0 and not diff and bool(own) and not open_rows
    return {
        "compare_lines": diff,
        "findings": len(own),
        "verdicts": count,
        "untriaged": open_rows,
        "kicad_drc": drc,
        "pass": ok,
    }


def ddr4() -> dict[str, object]:
    pack = yaml.safe_load((ROOT / "rules" / "ddr4.yaml").read_text(encoding="utf-8"))
    tpl = next((t for t in pack["templates"] if t["name"] == "dqs_pair"), None)
    if tpl is None:
        return {"template": None, "pass": False}
    src = tpl.get("source") or {}
    cited = all(src.get(k) for k in ("document", "revision", "section"))
    window = [tpl.get("min_clock_lag"), tpl.get("max_clock_lag")]
    limited = any(window)
    derived = any(d.get("template") == "dqs_pair" and d.get("clock") for d in pack["derive"])
    code, data = _check(DCT, "data-center-dram-tester")
    verdicts = _verdicts(DCT)
    lags = [f["subject"] for f in data.get("findings", []) if f["rule_id"] == "t1.clock_lag"]
    not_true = sorted(s for s in lags if verdicts.get(("t1.clock_lag", s)) != "true")
    ok = derived and (cited or not limited) and bool(data) and not not_true
    return {
        "window": window,
        "source": src.get("section"),
        "clock_lag_findings": len(lags),
        "not_true": not_true,
        "exit": code,
        "pass": ok,
    }


def per_device() -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    for board in (FLYBY, BUTTER):
        name = board.parent.name
        code, data = _check(board, f"devices-{name}")
        devs = data.get("devices", [])
        got = [d["refdes"] for d in devs]
        fine = got == DEVICES[name]
        if name == "flyby-fixture":
            u5 = next((d for d in devs if d["refdes"] == "U5"), {})
            fine = fine and u5.get("findings") == 2 and (u5.get("clock_lag_min") or 0) < 0
        rows[name] = {"exit": code, "devices": got, "pass": fine}
        ok = ok and fine
    return {**rows, "pass": ok}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase27",
        "public_board": public_board(),
        "ddr4": ddr4(),
        "per_device": per_device(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase27_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("public_board", "ddr4", "per_device", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase27: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
