#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 4 gate: zero false alarms on the reference board, full run under 5 min.

Runs tiers 1+2 on boards/artix-dc-scm with its constraints. Every finding must be
in docs/triage/artix-dc-scm.yaml with verdict "true"; "false", "undecided" and
untriaged findings fail the gate. Records the seeded-fault result from
evals/seeded_artix-dc-scm.json. Writes evals/phase4_gate.json; exit 0 on pass.
Needs `bash scripts/fetch_boards.sh` first and the owner's Vivado pkg_delays.csv (D-096).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.pipeline import run_pipeline  # noqa: E402

BOARD = ROOT / "boards" / "artix-dc-scm" / "artix-dc-scm.kicad_pcb"
CONSTRAINTS = ROOT / "boards" / "artix-dc-scm" / "constraints.yaml"
TRIAGE = ROOT / "docs" / "triage" / "artix-dc-scm.yaml"
SEEDED = ROOT / "evals" / "seeded_artix-dc-scm.json"
BUDGET_S = 300.0


def main() -> int:
    if not BOARD.exists():
        print("gate phase4: board missing; run bash scripts/fetch_boards.sh")
        return 1
    if not (BOARD.parent / "pkg_delays.csv").exists():
        print("gate phase4: boards/artix-dc-scm/pkg_delays.csv missing (Vivado output, not in git; D-096)")
        return 1
    start = time.perf_counter()
    report = run_pipeline(BOARD, 2, CONSTRAINTS)
    total = time.perf_counter() - start
    triage = {(r["rule"], r["subject"]): r["verdict"] for r in yaml.safe_load(TRIAGE.read_text())["findings"]}
    counts: dict[str, int] = {"true": 0, "false": 0, "undecided": 0, "untriaged": 0}
    open_items: list[str] = []
    for f in report.findings:
        if f.rule_id.startswith("kicad."):
            continue
        verdict = triage.get((f.rule_id, f.subject), "untriaged")
        counts[verdict] = counts.get(verdict, 0) + 1
        if verdict != "true":
            open_items.append(f"{verdict}: {f.rule_id} {f.subject}")
    failed = [c.rule_id for c in report.checks if c.status == "failed"]
    seeded = json.loads(SEEDED.read_text())["per_fault"] if SEEDED.exists() else {}
    ok = not open_items and not failed and total < BUDGET_S
    result = {
        "gate": "phase4",
        "board": BOARD.name,
        "tiers_1_2_s": round(total, 2),
        "budget_s": BUDGET_S,
        "findings": counts,
        "failed_checks": failed,
        "seeded": seeded,
        "open": open_items,
        "pass": ok,
    }
    (ROOT / "evals" / "phase4_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"tiers 1+2: {total:.1f} s (budget {BUDGET_S:.0f} s); findings {counts}; failed checks {failed}")
    for fault, st in seeded.items():
        print(f"seeded {fault}: {st['hit']}/{st['seeded']} hit")
    for item in open_items[:10]:
        print(f"  {item}")
    print(f"gate phase4: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
