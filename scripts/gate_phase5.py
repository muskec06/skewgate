#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 5 gate: T3 runs within its budget on the DDR4 board and agrees with T2.

Parts (all must pass):
1. openEMS validation: the line Z0 read from a loaded microstrip solve, sqrt(min * max) of
   |Z_in| from 1 to 5 GHz, is within 5 % of the closed form (the slow test in
   tests/test_openems.py; D-057).
2. T1-T3 on boards/data-center-dram-tester: t3.field_solve ran (not skipped or failed)
   and the whole run fits the T3 budget; no false or untriaged finding against
   docs/triage/data-center-dram-tester.yaml (KiCad's own DRC results, kicad.*, are the
   board's and are not triaged here).
3. T2 crosstalk screen >= solved coupling on every section solved by both (the screen
   is an upper bound). T3 solves impedance sections only so far, so this part reports
   "not available" until it solves coupled pairs.
Writes evals/phase5_gate.json; exit 0 on pass. Needs `bash scripts/fetch_boards.sh`.
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.pipeline import run_pipeline  # noqa: E402
from skewgate.sim.openems import Microstrip, OpenEmsError, find_openems, run  # noqa: E402

NAME = "data-center-dram-tester"
BOARD = ROOT / "boards" / NAME / "data-center-rdimm-ddr4-tester.kicad_pcb"
CONSTRAINTS = ROOT / "boards" / NAME / "constraints.yaml"
TRIAGE = ROOT / "docs" / "triage" / f"{NAME}.yaml"
BUDGET_S = 4 * 3600.0  # "T3 hours" (CLAUDE.md); four hours on the DDR4 board
MS = Microstrip(width=3.0, length=30.0, height=1.6, eps_r=4.3)


def validate() -> dict[str, object]:
    if find_openems() is None:
        return {"status": "not run", "reason": "openEMS not found", "pass": False}
    with tempfile.TemporaryDirectory() as tmp:
        try:
            res = run(MS, 6e9, MS.z0, Path(tmp) / "w")
        except OpenEmsError as exc:
            return {"status": "failed", "reason": str(exc), "pass": False}
    band = [abs(z) for f, z in zip(res.freqs, res.z_in, strict=True) if 1e9 <= f <= 5e9]
    z0 = math.sqrt(min(band) * max(band)) if band else 0.0
    err = abs(z0 - MS.z0) / MS.z0
    return {
        "status": "ran",
        "z0": round(MS.z0, 2),
        "z0_solved": round(z0, 2),
        "rel_error": round(err, 4),
        "pass": err < 0.05,
    }


def main() -> int:
    if not BOARD.exists():
        print("gate phase5: board missing; run bash scripts/fetch_boards.sh")
        return 1
    check = validate()
    start = time.perf_counter()
    report = run_pipeline(BOARD, 3, CONSTRAINTS)
    total = time.perf_counter() - start
    tiers = {t: round(sum(c.seconds for c in report.checks if c.tier == t), 2) for t in (1, 2, 3)}
    t3 = next((c for c in report.checks if c.rule_id == "t3.field_solve"), None)
    t3_state = {"status": t3.status if t3 else "missing", "reason": t3.reason if t3 else None}
    triage = {(r["rule"], r["subject"]): r["verdict"] for r in yaml.safe_load(TRIAGE.read_text())["findings"]}
    counts: dict[str, int] = {"true": 0, "false": 0, "undecided": 0, "untriaged": 0}
    bad: list[str] = []
    for f in report.findings:
        if f.rule_id.startswith("kicad."):
            continue
        verdict = triage.get((f.rule_id, f.subject), "untriaged")
        counts[verdict] = counts.get(verdict, 0) + 1
        if verdict in ("false", "untriaged"):
            bad.append(f"{verdict}: {f.rule_id} {f.subject}")
    crosstalk = {"status": "not available", "reason": "t3.field_solve solves impedance sections only", "pass": False}
    t3_ok = t3 is not None and t3.status == "ok" and total < BUDGET_S and not bad
    ok = bool(check["pass"]) and t3_ok and bool(crosstalk["pass"])
    result = {
        "gate": "phase5",
        "board": BOARD.name,
        "openems_validation": check,
        "t3": t3_state,
        "tier_seconds": tiers,
        "total_s": round(total, 2),
        "budget_s": BUDGET_S,
        "findings": counts,
        "triage_problems": bad,
        "crosstalk_vs_solved": crosstalk,
        "pass": ok,
    }
    (ROOT / "evals" / "phase5_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"openEMS validation: {check['status']} ({check.get('reason') or check.get('rel_error')})")
    print(f"T1-T3: {total:.1f} s (budget {BUDGET_S:.0f} s), per tier {tiers}; t3.field_solve {t3_state['status']}")
    print(f"findings {counts}; crosstalk vs solved: {crosstalk['status']}")
    for item in bad[:10]:
        print(f"  {item}")
    print(f"gate phase5: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
