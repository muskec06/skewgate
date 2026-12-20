#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 25 gate: two-rank screening is measured.

Parts (all must pass):
1. Rank 1 (phase-25/01, D-129): butterstick T2 run has rank-1 findings (ADDR_CMD_R1, CK_pairs_R1),
   each with a true verdict in docs/triage/butterstick.yaml.
2. Init (phase-25/02, D-130): `constraints init` on butterstick writes ADDR_CMD_R1, CK_pairs_R1 and
   endpoints `*_R1` to U12, and the file validates.
3. Compare: `init --compare` on butterstick lists no rank-1 line (only the documented RST line).
4. Branches (phase-25/03, D-131): t1.skew's note gives the branch delay on the shared address nets,
   and "not checked" says the branch delay is not judged.
5. Gates 5 and 8-24 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase25_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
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
OUT = ROOT / "out" / "gate25"
BOARD = ROOT / "boards" / "butterstick" / "ButterStick.kicad_pcb"
TRIAGE = ROOT / "docs" / "triage" / "butterstick.yaml"
RANK1 = ("group ADDR_CMD_R1:", "group CK_pairs_R1:")
RST = "group DDR3_T2: nets only in the skeleton [], only in the file [/FPGA-DDR3L/RST]"


def _run() -> tuple[int, dict[str, Any]]:
    out = OUT / "board"
    args = ["check", str(BOARD), "--tier", "2", "--constraints", str(BOARD.parent / "constraints.yaml")]
    code = _sk([*args, "--out", str(out)]).returncode
    return code, json.loads((out / "findings.json").read_text(encoding="utf-8"))


def rank1(data: dict[str, Any]) -> dict[str, object]:
    found = [f for f in data["findings"] if str(f["message"]).startswith(RANK1)]
    rows = yaml.safe_load(TRIAGE.read_text(encoding="utf-8"))["findings"]
    verdicts = {(r["rule"], r["subject"]): r["verdict"] for r in rows}
    bad = sorted(
        {f"{f['rule_id']} {f['subject']}" for f in found if verdicts.get((f["rule_id"], f["subject"])) != "true"}
    )
    return {"findings": len(found), "not_true": bad, "pass": bool(found) and not bad}


def init() -> dict[str, object]:
    out = OUT / "init" / "constraints.yaml"
    made = _sk(["constraints", "init", str(BOARD), "--out", str(out), "--force"]).returncode
    valid = _sk(["constraints", "validate", str(out)]).returncode
    text = out.read_text(encoding="utf-8") if out.is_file() else ""
    named = all(s in text for s in ("name: ADDR_CMD_R1", "name: CK_pairs_R1", '"*_R1": [U4, U12]'))
    return {"init_exit": made, "validate_exit": valid, "rank1_written": named, "pass": not made and not valid and named}


def compare() -> dict[str, object]:
    res = _sk(["constraints", "init", str(BOARD), "--compare", str(BOARD.parent / "constraints.yaml")])
    groups = [line for line in res.stdout.splitlines() if line.startswith("group ")]
    endpoints = [line for line in res.stdout.splitlines() if line.startswith("endpoints ")]
    return {"group_lines": groups, "endpoint_lines": endpoints, "pass": groups == [RST] and not endpoints}


def branches(data: dict[str, Any]) -> dict[str, object]:
    note = next(c["note"] for c in data["checks"] if c["rule_id"] == "t1.skew") or ""
    line = next((p.strip() for p in note.split(";") if p.strip().startswith("branch ADDR_CMD/ADDR_CMD_R1:")), "")
    gap = "branch ADDR_CMD/ADDR_CMD_R1: no limit (branch delay reported, not judged)" in data["not_checked"]
    return {"note": line, "not_checked_line": gap, "pass": "22 shared nets" in line and gap}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    code, data = _run()
    result: dict[str, object] = {
        "gate": "phase25",
        "rank1": rank1(data) if code in (0, 1) else {"exit": code, "pass": False},
        "init": init(),
        "compare": compare(),
        "branches": branches(data) if code in (0, 1) else {"exit": code, "pass": False},
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase25_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("rank1", "init", "compare", "branches", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase25: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
