#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tier run times per board against the CLAUDE.md budgets (phase-12/03).

Runs tiers 1-3 once per board and splits the time by tier from the per-check seconds:
T1 = board load + tier-1 checks, T2 = T1 + tier-2 checks, T3 = T2 + tier-3 checks (the budgets
are for `--tier N`, which runs tiers 1..N). "without kicad-cli" drops kicad.drc,
a tier-2 check (D-148). `t1_wall` is the measured wall time of `--tier 1`.
Budgets (reference board artix-dc-scm): T1 < 10 s wall time (D-094),
T2 < 5 min, T3 hours.
Writes evals/runtimes.json; exit 0 when the reference board's t1_wall and T2 are within budget.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board import load_board  # noqa: E402
from skewgate.board.kicad_drc import find_kicad_cli  # noqa: E402
from skewgate.pipeline import run_board, run_pipeline  # noqa: E402

BOARDS = {
    "artix-dc-scm": "artix-dc-scm.kicad_pcb",
    "data-center-dram-tester": "data-center-rdimm-ddr4-tester.kicad_pcb",
    "butterstick": "ButterStick.kicad_pcb",
    "hdi-fixture": "hdi-fixture.kicad_pcb",
}
REFERENCE = "artix-dc-scm"
BUDGET_S = {1: 10.0, 2: 300.0}


def measure(name: str, file: str) -> dict[str, object]:
    path = ROOT / "boards" / name / file
    if not path.is_file():
        return {"status": "not run", "reason": "run bash scripts/fetch_boards.sh"}
    constraints = ROOT / "boards" / name / "constraints.yaml"
    start = time.perf_counter()
    run_pipeline(path, 1, constraints)
    t1_wall = time.perf_counter() - start
    start = time.perf_counter()
    board = load_board(path)
    load_s = time.perf_counter() - start
    report = run_board(board, path.name, 3, constraints)
    per_tier = {t: sum(r.seconds for r in report.checks if r.tier == t) for t in (1, 2, 3)}
    drc_runs = [r for r in report.checks if r.rule_id == "kicad.drc" and r.status == "ok"]
    drc = sum(r.seconds for r in drc_runs)
    tiers: dict[str, float] = {"t1_wall": round(t1_wall, 1)}
    total = load_s
    for t in (1, 2, 3):
        total += per_tier[t]
        tiers[f"t{t}"] = round(total, 1)
        tiers[f"t{t}_without_kicad"] = round(total - sum(r.seconds for r in drc_runs if r.tier <= t), 1)
    slow = sorted(report.checks, key=lambda r: -r.seconds)[:3]
    return {
        "status": "ran",
        "load_s": round(load_s, 1),
        "kicad_drc_s": round(drc, 1),
        "tiers_s": tiers,
        "slowest": [f"{r.rule_id} {r.seconds:.1f} s ({r.status})" for r in slow],
    }


def main() -> int:
    result: dict[str, object] = {
        "kicad_cli": find_kicad_cli() is not None,
        "budgets_s": {"t1": BUDGET_S[1], "t2": BUDGET_S[2], "reference": REFERENCE},
    }
    boards = {name: measure(name, file) for name, file in BOARDS.items()}
    result["boards"] = boards
    ref = boards[REFERENCE]
    tiers = ref.get("tiers_s", {}) if isinstance(ref, dict) else {}
    assert isinstance(tiers, dict)
    ok = bool(tiers) and tiers["t1_wall"] < BUDGET_S[1] and tiers["t2"] < BUDGET_S[2]
    result["reference_within_budget"] = ok
    (ROOT / "evals" / "runtimes.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, row in boards.items():
        print(f"{name}: {row}")
    print(f"reference board {REFERENCE} T1 wall time and T2 within budget: {ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
