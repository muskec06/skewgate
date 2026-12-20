#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 26 gate: fly-by screening is measured.

Parts (all must pass):
1. Fixture (phase-26/01, D-133): boards/flyby-fixture matches scripts/make_flyby_fixture.py.
2. Init (phase-26/02, D-134): `constraints init` on the fixture writes ADDR_CMD_D1-3, CK_pair_D1-3
   and endpoints `*_D1`-`*_D3` to U3-U5, validates, and `--compare` with the committed file lists
   no group or endpoint line.
3. Findings (phase-26/02-03, D-134/D-135): the fixture's T2 run reports exactly the two seeded
   faults (A2 stub at U4 in ADDR_CMD_D2; DQS3 CK lag below 0 ps at U5), each true in
   docs/triage/flyby-fixture.yaml, and the t1.skew note gives the clock lag per DQS pair.
4. Butterstick: the two-rank results of the phase-25 gate hold (rank-1 findings all true,
   branch note on 22 shared nets).
5. Gates 5 and 8-25 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase26_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import gate_phase25
import yaml
from gate_phase13 import gates
from gate_phase21 import _sk  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gate26"
FIXTURE = ROOT / "boards" / "flyby-fixture" / "flyby-fixture.kicad_pcb"
TRIAGE = ROOT / "docs" / "triage" / "flyby-fixture.yaml"
SEEDED = [
    ("t1.clock_lag", "DDR3_DQS3_N", "group DQS3_pair"),
    ("t1.clock_lag", "DDR3_DQS3_P", "group DQS3_pair"),
    ("t1.skew", "DDR3_A2", "group ADDR_CMD_D2"),
]
PER_DEVICE = [f"name: {g}_D{k}" for g in ("ADDR_CMD", "CK_pair") for k in (1, 2, 3)]
ENDS = ['"*_D1": [U1, U3]', '"*_D2": [U1, U4]', '"*_D3": [U1, U5]']


def fixture() -> dict[str, object]:
    script = ROOT / "scripts" / "make_flyby_fixture.py"
    res = subprocess.run([sys.executable, str(script), "--check"], capture_output=True, text=True, check=False)
    return {"check_exit": res.returncode, "pass": res.returncode == 0}


def init() -> dict[str, object]:
    out = OUT / "init" / "constraints.yaml"
    made = _sk(["constraints", "init", str(FIXTURE), "--out", str(out), "--force"]).returncode
    valid = _sk(["constraints", "validate", str(out)]).returncode
    text = out.read_text(encoding="utf-8") if out.is_file() else ""
    missing = [s for s in (*PER_DEVICE, *ENDS) if s not in text]
    res = _sk(["constraints", "init", str(FIXTURE), "--compare", str(FIXTURE.parent / "constraints.yaml")])
    diff = [line for line in res.stdout.splitlines() if line.startswith(("group ", "endpoints "))]
    ok = not made and not valid and not missing and not diff
    return {"init_exit": made, "validate_exit": valid, "missing": missing, "compare_lines": diff, "pass": ok}


def findings() -> dict[str, object]:
    out = OUT / "fixture"
    args = ["check", str(FIXTURE), "--tier", "2", "--constraints", str(FIXTURE.parent / "constraints.yaml")]
    code = _sk([*args, "--out", str(out)]).returncode
    if code not in (0, 1):
        return {"exit": code, "pass": False}
    data: dict[str, Any] = json.loads((out / "findings.json").read_text(encoding="utf-8"))
    own = [f for f in data["findings"] if not str(f["rule_id"]).startswith("kicad.")]
    found = [(f["rule_id"], f["subject"], str(f["message"]).split(":")[0]) for f in own]
    rows = yaml.safe_load(TRIAGE.read_text(encoding="utf-8"))["findings"]
    verdicts = {(r["rule"], r["subject"]): r["verdict"] for r in rows}
    bad = sorted(f"{r} {s}" for r, s, _ in found if verdicts.get((r, s)) != "true")
    note = next(c["note"] for c in data["checks"] if c["rule_id"] == "t1.skew") or ""
    lag = next((p.strip() for p in note.split(";") if p.strip().startswith("clock lag")), "")
    ok = found == SEEDED and not bad and "DQS3_pair -32.0" in lag
    return {"findings": [" ".join(f) for f in found], "not_true": bad, "clock_lag_note": lag, "pass": ok}


def butterstick() -> dict[str, object]:
    code, data = gate_phase25._run()  # pyright: ignore[reportPrivateUsage]
    if code not in (0, 1):
        return {"exit": code, "pass": False}
    r1, br = gate_phase25.rank1(data), gate_phase25.branches(data)
    return {"rank1": r1, "branches": br, "pass": bool(r1["pass"]) and bool(br["pass"])}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase26",
        "fixture": fixture(),
        "init": init(),
        "findings": findings(),
        "butterstick": butterstick(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase26_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("fixture", "init", "findings", "butterstick", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase26: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
