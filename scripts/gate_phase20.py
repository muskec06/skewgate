#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 20 gate: the "not checked" list, method notes and current run times are measured.

Parts (all must pass):
1. Not checked (phase-20/01, D-110): the reference board's tier-3 summary.txt has the
   "not checked" block, findings.json holds the full list, and names no T3 section: since
   phase-39/01 every one is solved (D-188).
2. Methods (phase-20/02, D-111): every finding of a tier-3 run on the four boards has a method
   from skewgate.report.methods.METHODS; the methods used are listed.
3. Run times (phase-20/03): evals/runtimes.json was committed after the last change of
   skewgate/sim/openems.py, the reference board is within the T1/T2 budgets and its T3 is under
   one hour (CLAUDE.md: hours; t3.max_minutes default 60).
4. Gates 5 and 8-19 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase20_gate.json; exit 0 on pass. Needs kicad-cli, openEMS and
bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import shared_runs
from gate_phase13 import gates

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.report.methods import METHODS  # noqa: E402

BOARDS = {
    "artix-dc-scm": "artix-dc-scm.kicad_pcb",
    "butterstick": "ButterStick.kicad_pcb",
    "data-center-dram-tester": "data-center-rdimm-ddr4-tester.kicad_pcb",
    "hdi-fixture": "hdi-fixture.kicad_pcb",
}
REF = "artix-dc-scm"
OUT = ROOT / "out" / "gate20"
T3_LIMIT_S = 3600.0


def _run(name: str) -> dict[str, object]:
    if name == REF:  # gate 19's --no-cache run when it was made on this code (D-174)
        run = shared_runs.stored("no-cache") or shared_runs.run("no-cache", "--no-cache")
        return {"exit": run["exit"], "summary": Path(str(run["out"])) / "summary.txt", **json.loads(run["findings"])}
    d = ROOT / "boards" / name
    cmd = ["uv", "run", "skewgate", "check", str(d / BOARDS[name]), "--tier", "3"]
    cmd += ["--constraints", str(d / "constraints.yaml"), "--out", str(OUT / name), "--no-cache"]
    code = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).returncode
    return {"exit": code, **json.loads((OUT / name / "findings.json").read_text(encoding="utf-8"))}


def not_checked(report: dict[str, object]) -> dict[str, object]:
    text = Path(str(report["summary"])).read_text(encoding="utf-8")
    gaps = [str(g) for g in report.get("not_checked", [])]  # type: ignore[union-attr]
    left_out = [g for g in gaps if g.startswith("t3.field_solve:")]  # none since D-188
    ok = "not checked (screening covers only what is listed above):" in text and bool(gaps) and not left_out
    return {"items": len(gaps), "t3_left_out": left_out, "summary_block": ok, "pass": ok}


def methods(reports: dict[str, dict[str, object]]) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    for name, report in reports.items():
        findings: list[dict[str, object]] = report["findings"]  # type: ignore[assignment]
        bad = [f"{f['rule_id']} {f['subject']}" for f in findings if f.get("method") not in METHODS]
        used = sorted({str(f["method"]) for f in findings if f.get("method") in METHODS})
        rows[name] = {"exit": report["exit"], "findings": len(findings), "without_method": bad[:5], "methods": used}
        ok = ok and not bad and report["exit"] in (0, 1)
    return {"boards": rows, "pass": ok}


def runtimes() -> dict[str, object]:
    def committed(path: str) -> int:
        out = subprocess.run(["git", "log", "-1", "--format=%ct", "--", path], cwd=ROOT, capture_output=True, text=True)
        return int(out.stdout.strip() or 0)

    data = json.loads((ROOT / "evals" / "runtimes.json").read_text())
    t3 = float(data["boards"][REF]["tiers_s"]["t3"])
    fresh = committed("evals/runtimes.json") >= committed("skewgate/sim/openems.py")
    ok = fresh and bool(data["reference_within_budget"]) and t3 < T3_LIMIT_S
    return {"fresh": fresh, "within_t1_t2": data["reference_within_budget"], "reference_t3_s": t3, "pass": ok}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        reports = dict(zip(BOARDS, pool.map(_run, BOARDS), strict=True))
    result: dict[str, object] = {
        "gate": "phase20",
        "not_checked": not_checked(reports[REF]),
        "methods": methods(reports),
        "runtimes": runtimes(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase20_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("not_checked", "methods", "runtimes", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase20: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
