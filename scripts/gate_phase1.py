#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 1 gate: tier 1 on every fixture gives exactly the expected findings.

Also times a full tier-1 run (load + all checks) on the generated
5,000-segment board (target under 10 s without kicad-cli) and writes
evals/phase1_gate.json. Exit 0 on pass, 1 on failure.
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.pipeline import run_pipeline  # noqa: E402
from tests.fixtures.boards import FIXTURES  # noqa: E402
from tests.fixtures.expected import BUS, CONSTRAINTS, TIER1  # noqa: E402
from tests.fixtures.large import large_board  # noqa: E402

T1_BUDGET_S = 10.0


def compare(tmp: Path) -> dict[str, dict[str, object]]:
    """Run tier 1 on each fixture; report misses and extras against TIER1."""
    out: dict[str, dict[str, object]] = {}
    for name in sorted(FIXTURES):
        path = FIXTURES[name]().write(tmp / f"{name}.kicad_pcb")
        report = run_pipeline(path, 1, CONSTRAINTS[name])
        got = sorted({(f.rule_id, f.subject) for f in report.findings if f.rule_id.startswith("t1.")})
        want = sorted(set(TIER1[name]))
        failed = [f"{r.rule_id}: {r.reason}" for r in report.checks if r.status == "failed"]
        out[name] = {
            "missed": [list(x) for x in want if x not in got],
            "extra": [list(x) for x in got if x not in want],
            "failed_checks": failed,
            "skipped_checks": sorted(r.rule_id for r in report.checks if r.status == "skipped"),
        }
    return out


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        fixtures = compare(tmp)
        big = large_board(5000).write(tmp / "large.kicad_pcb")
        start = time.perf_counter()
        report = run_pipeline(big, 1, BUS)
        total = time.perf_counter() - start
    timing = {
        "segments": 5000,
        "total_s": round(total, 3),
        "checks": {r.rule_id: {"status": r.status, "s": r.seconds} for r in report.checks},
    }
    ok = all(not v["missed"] and not v["extra"] and not v["failed_checks"] for v in fixtures.values())
    ok = ok and total < T1_BUDGET_S
    result = {"gate": "phase1", "fixtures": fixtures, "t1_large_board": timing, "pass": ok}
    (ROOT / "evals" / "phase1_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, v in fixtures.items():
        state = "ok" if not v["missed"] and not v["extra"] and not v["failed_checks"] else f"FAIL {v}"
        print(f"{name}: {state}")
    print(f"T1 on 5,000-segment board: {total:.2f} s (budget {T1_BUDGET_S:g} s)")
    print(f"gate phase1: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
