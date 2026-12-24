#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 8 gate: field validation is recorded.

Parts (all must pass):
1. Pack limits sourced: every limit in rules/*.yaml and boards/*/constraints.yaml carries
   `verified: true` (checked against the cited page, or accepted as a screening value by the
   owner's delegated decision D-062; phase-8/01).
2. Gates 4-6: evals/phase{4,5,6}_gate.json report pass (run those scripts first; they take
   about 30 minutes together with kicad-cli and openEMS). Gate 4 is accepted (D-062) when
   its only open rows are "undecided" package-delay rows: no false or untriaged finding and
   no failed check. Those rows need Vivado's package delays, which this project cannot get.
3. Third board: tiers 1-3 on boards/butterstick give no false or untriaged finding against
   docs/triage/butterstick.yaml (KiCad's own DRC results are not triaged).
Writes evals/phase8_gate.json; exit 0 on pass. Needs `bash scripts/fetch_boards.sh`.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.pipeline import run_pipeline  # noqa: E402

THIRD = ROOT / "boards" / "butterstick"


def _entries(node: Any) -> list[dict[str, Any]]:
    """Every mapping that cites a source (a limit entry)."""
    out: list[dict[str, Any]] = []
    if isinstance(node, dict):
        if "source" in node and "verified" in node:
            out.append(node)
        for v in node.values():
            out += _entries(v)
    elif isinstance(node, list):
        for v in node:
            out += _entries(v)
    return out


def packs() -> dict[str, object]:
    files = sorted(ROOT.glob("rules/*.yaml")) + sorted(ROOT.glob("boards/*/constraints.yaml"))
    open_: dict[str, int] = {}
    total = 0
    for f in files:
        entries = _entries(yaml.safe_load(f.read_text()))
        total += len(entries)
        n = sum(1 for e in entries if e.get("verified") is not True)
        if n:
            open_[str(f.relative_to(ROOT))] = n
    return {"limits": total, "unverified": open_, "pass": not open_}


def _gate4_accepted(data: dict[str, Any]) -> bool:
    """D-062: gate 4 passes with only package-delay rows left undecided."""
    counts = data.get("findings", {})
    open_rows = data.get("open", [])
    return (
        not data.get("failed_checks")
        and counts.get("false", 1) == 0
        and counts.get("untriaged", 1) == 0
        and all(str(r).startswith("undecided:") for r in open_rows)
    )


def gates() -> dict[str, object]:
    from run_gates import wait

    wait((5,))  # beside this one (scripts/run_gates.py)
    out: dict[str, object] = {}
    for g in (4, 5, 6):
        path = ROOT / "evals" / f"phase{g}_gate.json"
        data: dict[str, Any] = json.loads(path.read_text()) if path.is_file() else {}
        if data.get("pass"):
            out[f"phase{g}"] = "pass"
        elif g == 4 and data and _gate4_accepted(data):
            out[f"phase{g}"] = "accepted (D-062: package-delay rows undecided)"
        else:
            out[f"phase{g}"] = "fail"
    return {"gates": out, "pass": all(v != "fail" for v in out.values())}


def third_board() -> dict[str, object]:
    board = THIRD / "ButterStick.kicad_pcb"
    if not board.is_file():
        return {"status": "not run", "reason": "run bash scripts/fetch_boards.sh", "pass": False}
    start = time.perf_counter()
    report = run_pipeline(board, 3, THIRD / "constraints.yaml")
    seconds = round(time.perf_counter() - start, 1)
    triage_file = ROOT / "docs" / "triage" / "butterstick.yaml"
    triage = {(r["rule"], r["subject"]): r["verdict"] for r in yaml.safe_load(triage_file.read_text())["findings"]}
    counts: dict[str, int] = {"true": 0, "false": 0, "undecided": 0, "untriaged": 0}
    bad: list[str] = []
    for f in report.findings:
        if f.rule_id.startswith("kicad."):
            continue
        verdict = triage.get((f.rule_id, f.subject), "untriaged")
        counts[verdict] = counts.get(verdict, 0) + 1
        if verdict in ("false", "untriaged"):
            bad.append(f"{verdict}: {f.rule_id} {f.subject}")
    return {"status": "ran", "seconds": seconds, "findings": counts, "problems": bad, "pass": not bad}


def main() -> int:
    result: dict[str, object] = {"gate": "phase8", "packs": packs(), "third_board": third_board(), "gates": gates()}
    ok = all(bool(v["pass"]) for k, v in result.items() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase8_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    p, g, t = result["packs"], result["gates"], result["third_board"]
    assert isinstance(p, dict) and isinstance(g, dict) and isinstance(t, dict)
    print(f"packs: {p['limits']} limits, unverified {p['unverified']}")
    print(f"gates 4-6: {g['gates']}")
    print(f"third board: {t.get('status')} {t.get('seconds', '')} s, findings {t.get('findings')}")
    for line in t.get("problems", []):
        print(f"  {line}")
    print(f"gate phase8: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
