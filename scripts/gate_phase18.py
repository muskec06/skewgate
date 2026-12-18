#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 18 gate: shared net items, the T3 cache and diff-in-watch are measured.

Parts (all must pass):
1. Shared net items (phase-18/01): on four boards the tier-3 section candidates
   (select_sections) and the t2.return_via findings are identical with the shared net items and
   with the phase-17 per-net path (via_stubs(board, net) rebuilding net items per net). Equal
   candidates give equal tier-3 solve inputs; solving them again is part 2's run.
2. T3 cache (phase-18/02, D-104): the reference board's tier-3 run, repeated with the same
   --out, takes under 30 s and gives the same findings as the first (timings and the
   "N from cache" note aside); the second run's note names the cached sections.
3. Watch diff (phase-18/03): tests/test_watch.py passes (seeded change: new, gone, changed,
   unchanged; --full).
4. Gates 5 and 8-17 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase18_gate.json; exit 0 on pass. Needs kicad-cli, openEMS and
bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from gate_phase13 import gates

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board import load_board  # noqa: E402
from skewgate.board.model import Board  # noqa: E402
from skewgate.checks.registry import SkipCheck  # noqa: E402
from skewgate.checks.t2 import return_via as return_via_mod  # noqa: E402
from skewgate.checks.t2.via_stub import via_stubs  # noqa: E402
from skewgate.constraints import load_constraints  # noqa: E402
from skewgate.constraints.packs import resolve  # noqa: E402
from skewgate.sim import select as select_mod  # noqa: E402

BOARDS = {
    "artix-dc-scm": "artix-dc-scm.kicad_pcb",
    "butterstick": "ButterStick.kicad_pcb",
    "data-center-dram-tester": "data-center-rdimm-ddr4-tester.kicad_pcb",
    "hdi-fixture": "hdi-fixture.kicad_pcb",
}
REF = "artix-dc-scm"
CACHED_RUN_S = 30.0
OUT = ROOT / "out" / "gate18"


def _per_net(board: Board, net: str, by_net: object = None, delays: object = None):
    """Phase-17 path: net items rebuilt for every net."""
    return via_stubs(board, net)


def _outputs(board: Board, constraints: object) -> tuple[object, object]:
    try:
        sections: object = select_mod.select_sections(board, constraints)  # type: ignore[arg-type]
    except SkipCheck as exc:
        sections = f"skip: {exc}"
    try:
        findings: object = return_via_mod.return_via(board, constraints).findings  # type: ignore[arg-type]
    except SkipCheck as exc:
        findings = f"skip: {exc}"
    return sections, findings


def shared_items() -> dict[str, object]:
    rows: dict[str, object] = {}
    for name, pcb in BOARDS.items():
        d = ROOT / "boards" / name
        board = load_board(d / pcb)
        constraints, _ = resolve(load_constraints(d / "constraints.yaml"), board)
        start = time.perf_counter()
        shared = _outputs(board, constraints)
        shared_s = time.perf_counter() - start
        orig = (select_mod.via_stubs, return_via_mod.via_stubs)
        select_mod.via_stubs = return_via_mod.via_stubs = _per_net  # type: ignore[assignment]
        try:
            start = time.perf_counter()
            per_net = _outputs(board, constraints)
            per_net_s = time.perf_counter() - start
        finally:
            select_mod.via_stubs, return_via_mod.via_stubs = orig
        sections = shared[0]
        rows[name] = {
            "sections": len(sections) if isinstance(sections, list) else sections,
            "return_via_findings": len(shared[1]) if isinstance(shared[1], list) else shared[1],
            "same": shared == per_net,
            "shared_s": round(shared_s, 2),
            "per_net_s": round(per_net_s, 2),
        }
    ok = all(bool(r["same"]) for r in rows.values())  # type: ignore[index]
    return {"boards": rows, "pass": ok}


def _normalised(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r'"seconds": [0-9.eE+-]+', '"seconds": 0', text)
    return re.sub(r"; \d+ from cache", "", text)


def t3_cache() -> dict[str, object]:
    d = ROOT / "boards" / REF
    out = OUT / "ref"
    shutil.rmtree(out, ignore_errors=True)
    cmd = ["uv", "run", "skewgate", "check", str(d / BOARDS[REF]), "--tier", "3"]
    cmd += ["--constraints", str(d / "constraints.yaml"), "--out", str(out)]
    runs: list[dict[str, object]] = []
    texts: list[str] = []
    for _ in range(2):
        start = time.perf_counter()
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        seconds = round(time.perf_counter() - start, 1)
        note = next((line.strip() for line in proc.stdout.splitlines() if "field solve:" in line), "")
        runs.append({"exit": proc.returncode, "seconds": seconds, "note": note})
        texts.append(_normalised(out / "findings.json"))
    second = runs[1]
    ok = (
        float(second["seconds"]) < CACHED_RUN_S  # type: ignore[arg-type]
        and texts[0] == texts[1]
        and "from cache" in str(second["note"])
        and runs[0]["exit"] == second["exit"]
    )
    return {"runs": runs, "same_findings": texts[0] == texts[1], "limit_s": CACHED_RUN_S, "pass": ok}


def watch_diff() -> dict[str, object]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/test_watch.py"], cwd=ROOT, capture_output=True, text=True
    )
    return {"pytest": (proc.stdout.strip().splitlines() or [""])[-1], "pass": proc.returncode == 0}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase18",
        "shared_items": shared_items(),
        "t3_cache": t3_cache(),
        "watch_diff": watch_diff(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase18_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("shared_items", "t3_cache", "watch_diff", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase18: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
