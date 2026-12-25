#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 21 gate: onboarding is measured.

Parts (all must pass):
1. Init (phase-21/01, D-113): `skewgate constraints init` on the four boards writes a file that
   `constraints validate` accepts; where init finds a memory pack and the committed constraints.yaml
   also includes packs, the resolved group names are equal (hand-written files are not compared).
2. Explain (phase-21/02, D-114): every registered check has an `explain` entry and
   `skewgate explain <rule>` exits 0 for each.
3. Quickstart (phase-21/03): every `uv run skewgate` block of docs/quickstart.md, run as a real
   subprocess (kicad-cli used when present), exits with the code the page states.
4. Gates 5 and 8-20 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase21_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import shared_runs
from gate_phase13 import gates

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from test_quickstart import blocks  # noqa: E402

from skewgate.board import load_board  # noqa: E402
from skewgate.checks.registry import load_builtin_checks, select  # noqa: E402
from skewgate.constraints import load_constraints  # noqa: E402
from skewgate.constraints.packs import resolve  # noqa: E402
from skewgate.report.explain import EXPLAIN  # noqa: E402

BOARDS = {
    "artix-dc-scm": "artix-dc-scm.kicad_pcb",
    "butterstick": "ButterStick.kicad_pcb",
    "data-center-dram-tester": "data-center-rdimm-ddr4-tester.kicad_pcb",
    "hdi-fixture": "hdi-fixture.kicad_pcb",
}
OUT = ROOT / "out" / "gate21"
SKEWGATE = ["uv", "run", "skewgate"]


def _sk(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(SKEWGATE + args, cwd=ROOT, capture_output=True, text=True)


def init() -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    for name, file in BOARDS.items():
        path = ROOT / "boards" / name / file
        out = OUT / "init" / name / "constraints.yaml"
        made = _sk(["constraints", "init", str(path), "--out", str(out), "--force"]).returncode
        valid = _sk(["constraints", "validate", str(out)]).returncode
        row: dict[str, object] = {"init_exit": made, "validate_exit": valid}
        good = made == 0 and valid == 0
        if good:
            board = load_board(path)
            ours, _ = resolve(load_constraints(out), board)
            groups = sorted({g.name for g in ours.spec.groups})
            row["groups"] = len(groups)
            spec = load_constraints(path.parent / "constraints.yaml")
            row["committed_includes"] = list(spec.spec.includes)
            if groups and spec.spec.includes:  # compare only where the committed file is built from packs too
                committed, _ = resolve(spec, board)
                theirs = sorted({g.name for g in committed.spec.groups})
                row["committed_groups"] = len(theirs)
                row["groups_match"] = groups == theirs
                good = groups == theirs
        rows[name] = row
        ok = ok and good
    matched = sum(1 for r in rows.values() if isinstance(r, dict) and r.get("groups_match"))  # type: ignore[union-attr]
    return {"boards": rows, "boards_with_matching_groups": matched, "pass": ok and matched >= 2}


def explain() -> dict[str, object]:
    load_builtin_checks()
    registered = sorted({s.rule_id for s in select(3)})
    missing = [r for r in registered if r not in EXPLAIN]
    failed = [r for r in sorted(EXPLAIN) if _sk(["explain", r]).returncode != 0]
    ok = not missing and not failed and _sk(["explain"]).returncode == 0
    return {"checks": len(registered), "entries": len(EXPLAIN), "missing": missing, "failed": failed, "pass": ok}


@shared_runs.once("gate21-quickstart")  # later gates run it too, in the same folder
def quickstart() -> dict[str, object]:
    out = OUT / "quickstart"
    shutil.rmtree(out, ignore_errors=True)
    rows: list[dict[str, object]] = []
    for expected, args in blocks():
        args = [a.replace("out/quickstart", str(out)) for a in args]
        code = _sk(args).returncode
        rows.append({"command": " ".join(args[:2]), "expected": expected, "exit": code})
    ok = bool(rows) and all(r["exit"] == r["expected"] for r in rows) and (out / "report.html").is_file()
    return {"commands": rows, "kicad_cli": shutil.which("kicad-cli") is not None, "pass": ok}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase21",
        "init": init(),
        "explain": explain(),
        "quickstart": quickstart(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase21_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("init", "explain", "quickstart", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase21: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
