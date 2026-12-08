#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 3 gate: tier 2 is correct on every fixture and within budget.

Runs tiers 1+2 on every fixture with its constraints and compares the
skewgate findings (KiCad DRC excluded) with TIER2 in tests/fixtures/expected.py:
no misses, no extras, no failed check. Times tier 2 on the generated
5,000-segment board with constraints that turn on every geometric tier-2 check.
Writes evals/phase3_gate.json; exit 0 on pass.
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
from tests.fixtures.expected import CONSTRAINTS, TIER2  # noqa: E402
from tests.fixtures.large import large_board  # noqa: E402

T2_BUDGET_S = 300.0
SEGMENTS = 5000
LARGE_CONSTRAINTS = """\
# Gate load only: turns on every geometric tier-2 check for all nets. Not vendor limits.
version: 1
groups:
  - name: ALL
    nets: ["N*"]
    reference: [GND]
    max_stub: 0.5 mm
    rise_time: 100 ps
    max_crosstalk: 5 pct
    source: {document: skewgate gate load, revision: "1", section: "phase-3 gate"}
"""


def main() -> int:
    fixtures: dict[str, dict[str, object]] = {}
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        for name in sorted(FIXTURES):
            row: dict[str, object] = {}
            try:
                path = FIXTURES[name]().write(tmp / f"{name}.kicad_pcb")
                report = run_pipeline(path, 2, CONSTRAINTS[name])
                got = sorted({(f.rule_id, f.subject) for f in report.findings if not f.rule_id.startswith("kicad.")})
                want = sorted(TIER2[name])
                row["missing"] = [list(x) for x in want if x not in got]
                row["extra"] = [list(x) for x in got if x not in want]
                row["failed_checks"] = [c.rule_id for c in report.checks if c.status == "failed"]
                row["ok"] = not row["missing"] and not row["extra"] and not row["failed_checks"]
            except Exception as exc:
                row["ok"] = False
                row["error"] = f"{type(exc).__name__}: {exc}"
            fixtures[name] = row
        board = large_board(SEGMENTS).write(tmp / "large.kicad_pcb")
        cpath = tmp / "large.yaml"
        cpath.write_text(LARGE_CONSTRAINTS)
        start = time.perf_counter()
        report = run_pipeline(board, 2, cpath)
        total = time.perf_counter() - start
    large = {
        "segments": SEGMENTS,
        "total_s": round(total, 3),
        "checks": {c.rule_id: {"status": c.status, "s": round(c.seconds, 3)} for c in report.checks},
        "findings": len(report.findings),
    }
    ran = [c for c in report.checks if c.tier == 2 and c.status == "ok"]
    ok = all(row["ok"] for row in fixtures.values()) and total < T2_BUDGET_S and len(ran) >= 3
    ok = ok and not any(c.status == "failed" for c in report.checks)
    result = {"gate": "phase3", "fixtures": fixtures, "t2_large_board": large, "budget_s": T2_BUDGET_S, "pass": ok}
    (ROOT / "evals" / "phase3_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, row in fixtures.items():
        print(f"{name}: {'ok' if row['ok'] else 'FAIL'} {row}")
    print(f"large board T2: {large['total_s']} s, {large['findings']} findings, {large['checks']}")
    print(f"gate phase3: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
