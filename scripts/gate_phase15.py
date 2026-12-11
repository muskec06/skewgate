#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 15 gate: the workflow additions are measured.

Parts (all must pass):
1. Return vias: tiers 1-3 on the HDI fixture report t2.return_via for DQ5 (seeded fault 4) and
   for no other net; the committed boards' triage stays 0 false (gates 5 and 8; D-089).
2. Triage round trip: `skewgate triage init` on the HDI fixture's findings gives the keys of
   docs/triage/hdi-fixture.yaml; with every verdict set to true, `--baseline` exits 0 (D-090).
3. Parallel T3: tests/test_parallel_t3.py passes (1 vs 2 workers equal; openEMS threads) and
   evals/runtimes.json holds a T3 time for the reference board (D-091).
4. Gates 5 and 8-14 pass and are fresh: run by scripts/run_gates.py on the current code (D-087).
Writes evals/phase15_gate.json; exit 0 on pass.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml
from gate_phase13 import gates

ROOT = Path(__file__).resolve().parent.parent
HDI = ROOT / "boards" / "hdi-fixture"
TRIAGE = ROOT / "docs" / "triage" / "hdi-fixture.yaml"
OUT = ROOT / "out" / "gate15"


def _skewgate(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["uv", "run", "skewgate", *args], cwd=ROOT, capture_output=True, text=True)


def _check(*extra: str) -> subprocess.CompletedProcess[str]:
    board, cons = str(HDI / "hdi-fixture.kicad_pcb"), str(HDI / "constraints.yaml")
    return _skewgate("check", board, "--tier", "3", "--constraints", cons, "--out", str(OUT / "run"), *extra)


def return_vias() -> dict[str, object]:
    _check()
    findings = json.loads((OUT / "run" / "findings.json").read_text())["findings"]
    nets = sorted({f["subject"] for f in findings if f["rule_id"] == "t2.return_via"})
    return {"nets": nets, "pass": nets == ["DQ5"]}


def triage_round_trip() -> dict[str, object]:
    made = OUT / "triage.yaml"
    init = _skewgate("triage", "init", str(OUT / "run" / "findings.json"), "--out", str(made), "--force")
    data = yaml.safe_load(made.read_text())
    keys = sorted((r["rule"], r["subject"]) for r in data["findings"])
    want = sorted((r["rule"], r["subject"]) for r in yaml.safe_load(TRIAGE.read_text())["findings"])
    for row in data["findings"]:
        row["verdict"] = "true"
    made.write_text(yaml.safe_dump(data))
    base = _check("--baseline", str(made))
    ok = init.returncode == 0 and keys == want and base.returncode == 0
    return {"rows": len(keys), "same_keys": keys == want, "baseline_exit": base.returncode, "pass": ok}


def parallel_t3() -> dict[str, object]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/test_parallel_t3.py"], cwd=ROOT, capture_output=True, text=True
    )
    last = (proc.stdout.strip().splitlines() or [""])[-1]
    rt = json.loads((ROOT / "evals" / "runtimes.json").read_text())
    t3 = rt["boards"]["artix-dc-scm"]["tiers_s"].get("t3")
    return {"pytest": last, "reference_t3_s": t3, "pass": proc.returncode == 0 and t3 is not None}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase15",
        "return_vias": return_vias(),
        "triage_round_trip": triage_round_trip(),
        "parallel_t3": parallel_t3(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase15_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("return_vias", "triage_round_trip", "parallel_t3", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase15: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
