#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 16 gate: the review-speed additions are measured.

Parts (all must pass):
1. T1 wall time: `skewgate check --tier 1` on the reference board (artix-dc-scm) runs
   under 10 s as a fresh process, and evals/runtimes.json `t1_wall` agrees (D-094). kicad.drc is
   a tier-2 check (D-148): it is not in the tier-1 report.
2. Concurrent DRC: tier 2 on the reference board gives the same findings and check order with
   kicad.drc in a background thread as with every check run one after another (D-097).
3. Diff: on the HDI fixture, one seeded skew fault (skewgate.eval lengthen) shows as a new
   t1.skew finding in `skewgate diff` and nothing is gone (D-098).
4. HTML verdicts: tiers 1-3 on the HDI fixture with --baseline docs/triage/hdi-fixture.yaml and
   --previous of an identical run: every row has a verdict, none untriaged or false, 0 new (D-099).
5. Gates 5 and 8-15 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase16_gate.json; exit 0 on pass. Needs kicad-cli and bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

import shared_runs
from gate_phase13 import gates

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board import load_board  # noqa: E402
from skewgate.board.kicad_drc import find_kicad_cli  # noqa: E402
from skewgate.checks.registry import CheckSpec, load_builtin_checks, select  # noqa: E402
from skewgate.constraints import load_constraints  # noqa: E402
from skewgate.constraints.packs import resolve  # noqa: E402
from skewgate.eval.seed import lengthen  # noqa: E402
from skewgate.pipeline import run_board, run_pipeline  # noqa: E402
from skewgate.report import write_report  # noqa: E402

REF = ROOT / "boards" / "artix-dc-scm"
HDI = ROOT / "boards" / "hdi-fixture"
OUT = ROOT / "out" / "gate16"
BUDGET_S = 10.0


def _skewgate(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["uv", "run", "skewgate", *args], cwd=ROOT, capture_output=True, text=True)


@shared_runs.once("gate16-t1")
def t1_wall() -> dict[str, object]:
    board, cons = str(REF / "artix-dc-scm.kicad_pcb"), str(REF / "constraints.yaml")
    start = time.perf_counter()
    proc = _skewgate("check", board, "--tier", "1", "--constraints", cons, "--out", str(OUT / "t1"))
    wall = time.perf_counter() - start
    rt = json.loads((ROOT / "evals" / "runtimes.json").read_text())
    recorded = rt["boards"]["artix-dc-scm"]["tiers_s"].get("t1_wall")
    drc_in_t1 = '"rule_id":"kicad.drc"' in (OUT / "t1" / "findings.json").read_text().replace(" ", "")
    ok = proc.returncode in (0, 1) and wall < BUDGET_S and recorded is not None and recorded < BUDGET_S
    return {
        "kicad_cli": find_kicad_cli() is not None,
        "kicad_drc_in_t1_report": drc_in_t1,
        "process_wall_s": round(wall, 1),
        "runtimes_t1_wall_s": recorded,
        "budget_s": BUDGET_S,
        "pass": ok and not drc_in_t1,
    }


def concurrent_same() -> dict[str, object]:
    board, cons = REF / "artix-dc-scm.kicad_pcb", REF / "constraints.yaml"
    load_builtin_checks()
    threaded = run_pipeline(board, 2, cons)
    sequential_specs = [CheckSpec(s.rule_id, s.tier, s.fn) for s in select(2)]  # no file_fn: no thread
    sequential = run_pipeline(board, 2, cons, sequential_specs)
    same = threaded.findings == sequential.findings
    order = [(c.rule_id, c.status, c.findings) for c in threaded.checks] == [
        (c.rule_id, c.status, c.findings) for c in sequential.checks
    ]
    drc = next((c.status for c in threaded.checks if c.rule_id == "kicad.drc"), "missing")
    return {
        "findings": len(threaded.findings),
        "kicad_drc": drc,
        "same_findings": same,
        "same_checks": order,
        "pass": same and order and drc == "ok",
    }


def diff_seeded() -> dict[str, object]:
    path, cons = HDI / "hdi-fixture.kicad_pcb", HDI / "constraints.yaml"
    board = load_board(path)
    constraints, _ = resolve(load_constraints(cons), board)
    before = run_board(board, path.name, 2, cons)
    keys = {(f.rule_id, f.subject) for f in before.findings}
    (variant,) = lengthen(board, constraints, keys, 1)
    after = run_board(variant.board, path.name, 2, cons)
    old, _ = write_report(before, OUT / "before")
    new, _ = write_report(after, OUT / "after")
    proc = _skewgate("diff", str(old), str(new), "--out", str(OUT / "diff.md"))
    head = (proc.stdout.splitlines() or [""])[0]
    expected = f"  new: {variant.expected[0][0]} {variant.expected[0][1]}"
    found = any(line.startswith(expected) for line in proc.stdout.splitlines())
    gone = re.search(r"(\d+) gone", head)
    ok = proc.returncode == 0 and found and gone is not None and gone.group(1) == "0"
    return {"fault": variant.description, "summary": head, "expected_new": found, "pass": ok}


def html_verdicts() -> dict[str, object]:
    board, cons = str(HDI / "hdi-fixture.kicad_pcb"), str(HDI / "constraints.yaml")
    base = ["check", board, "--tier", "3", "--constraints", cons]
    first = _skewgate(*base, "--out", str(OUT / "html_a"))
    html = OUT / "report.html"
    triage = str(ROOT / "docs" / "triage" / "hdi-fixture.yaml")
    prev = str(OUT / "html_a" / "findings.json")
    second = _skewgate(
        *base, "--out", str(OUT / "html_b"), "--html", str(html), "--baseline", triage, "--previous", prev
    )
    text = html.read_text(encoding="utf-8") if html.exists() else ""
    rows = text.count('<td><span class="true">true</span></td>')
    bad = text.count('<span class="untriaged">') + text.count('<span class="false">')
    ok = (
        first.returncode in (0, 1)
        and second.returncode == 0
        and "<th>verdict</th><th>change</th>" in text
        and "baseline: true" in text
        and ": 0 new, 0 gone, 0 changed" in text
        and rows > 0
        and bad == 0
    )
    return {"baseline_exit": second.returncode, "true_rows": rows, "untriaged_or_false": bad, "pass": ok}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase16",
        "t1_wall": t1_wall(),
        "concurrent_drc": concurrent_same(),
        "diff": diff_seeded(),
        "html_verdicts": html_verdicts(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase16_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("t1_wall", "concurrent_drc", "diff", "html_verdicts", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase16: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
