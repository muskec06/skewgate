#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 10 gate: coverage work is measured.

Parts (all must pass):
1. Differential solve: 2 Zodd of Cohn's coupled stripline (w = s = 0.2, b = 0.4 mm, eps_r 4.3,
   Zdiff 89.96 ohm) within 2 % (D-069).
2. Outer-layer broadside: wide stacked strips with air above give Kb = h / (2 (h + sep)) within
   3 % (D-070).
3. HDI fixture: tiers 1-3 on boards/hdi-fixture give every seeded fault of
   docs/triage/hdi-fixture.yaml and no false or untriaged finding (kicad.* not triaged; D-071).
4. Gates 5, 8 and 9 still pass (evals/phase{5,8,9}_gate.json; run those scripts first).
Writes evals/phase10_gate.json; exit 0 on pass.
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
from skewgate.sim.coupled import CoupledLine, solve_extrapolated  # noqa: E402

HDI = ROOT / "boards" / "hdi-fixture"
COHN_ZDIFF = 89.96


def differential() -> dict[str, object]:
    r = solve_extrapolated(CoupledLine(0.2, 0.2, 0.2, 4.3, copper=0.0, top=0.2))
    zd = 2 * r.z_odd
    err = abs(zd - COHN_ZDIFF) / COHN_ZDIFF
    return {"zdiff": round(zd, 2), "reference": COHN_ZDIFF, "rel_error": round(err, 4), "pass": err <= 0.02}


def outer_broadside() -> dict[str, object]:
    h, sep = 0.1, 0.1
    r = solve_extrapolated(CoupledLine(4.0, -4.0, h, 4.0, 0.0, sep=sep), cells=4)
    ref = h / (2 * (h + sep))
    err = abs(r.kb - ref) / ref
    return {"kb": round(r.kb, 4), "reference": ref, "rel_error": round(err, 4), "pass": err <= 0.03}


def hdi_fixture() -> dict[str, object]:
    start = time.perf_counter()
    report = run_pipeline(HDI / "hdi-fixture.kicad_pcb", 3, HDI / "constraints.yaml")
    seconds = round(time.perf_counter() - start, 1)
    rows = yaml.safe_load((ROOT / "docs" / "triage" / "hdi-fixture.yaml").read_text())["findings"]
    triage = {(r["rule"], r["subject"]): r["verdict"] for r in rows}
    counts: dict[str, int] = {"true": 0, "false": 0, "undecided": 0, "untriaged": 0}
    bad: list[str] = []
    seen: set[tuple[str, str]] = set()
    for f in report.findings:
        if f.rule_id.startswith("kicad."):
            continue
        key = (f.rule_id, f.subject)
        seen.add(key)
        verdict = triage.get(key, "untriaged")
        counts[verdict] = counts.get(verdict, 0) + 1
        if verdict in ("false", "untriaged"):
            bad.append(f"{verdict}: {f.rule_id} {f.subject}")
    missed = [f"{r} {s}" for (r, s), v in triage.items() if v == "true" and (r, s) not in seen]
    return {
        "seconds": seconds,
        "findings": counts,
        "problems": bad,
        "missed_seeded": missed,
        "pass": not bad and not missed,
    }


def gates() -> dict[str, object]:
    from run_gates import wait

    wait((5, 8, 9))  # beside this one (scripts/run_gates.py)
    out: dict[str, bool] = {}
    for g in (5, 8, 9):
        path = ROOT / "evals" / f"phase{g}_gate.json"
        data: dict[str, Any] = json.loads(path.read_text()) if path.is_file() else {}
        out[f"phase{g}"] = bool(data.get("pass"))
    return {"gates": out, "pass": all(out.values())}


def main() -> int:
    result: dict[str, object] = {
        "gate": "phase10",
        "differential": differential(),
        "outer_broadside": outer_broadside(),
        "hdi_fixture": hdi_fixture(),
        "gates": gates(),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase10_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("differential", "outer_broadside", "hdi_fixture", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase10: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
