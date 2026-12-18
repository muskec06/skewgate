#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 19 gate: repeatable openEMS values, the T3 cache in watch and release 0.3.0 are measured.

Parts (all must pass):
1. Repeatability (phase-19/01, D-106): five tier-3 runs of the reference board with --no-cache
   give identical findings.json (timings aside); the field-solve values are listed.
2. Cache in watch (phase-19/02, D-107): tests/test_t3_cache.py passes (watch second run from
   cache, files unused for 30 days removed, a hit keeps a file).
3. Release (phase-19/03, D-108): pyproject, `skewgate --version` and the goldens say 0.3.0 or
   later, CHANGELOG has the current and the 0.3.0 entry, the wheel installs and runs.
4. Gates 5 and 8-18 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase19_gate.json; exit 0 on pass. Needs kicad-cli, openEMS and
bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import tomllib
from pathlib import Path

from gate_phase13 import gates

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "boards" / "artix-dc-scm"
OUT = ROOT / "out" / "gate19"
RUNS = 5
VERSION = "0.3.0"


def _last(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout.strip().splitlines() or [""])[-1]


def _normalised(path: Path) -> str:
    return re.sub(r'"seconds": [0-9.eE+-]+', '"seconds": 0', path.read_text(encoding="utf-8"))


def repeatability() -> dict[str, object]:
    runs: list[dict[str, object]] = []
    texts: list[str] = []
    for n in range(RUNS):
        out = OUT / f"run{n}"
        cmd = ["uv", "run", "skewgate", "check", str(REF / "artix-dc-scm.kicad_pcb"), "--tier", "3"]
        cmd += ["--constraints", str(REF / "constraints.yaml"), "--out", str(out), "--no-cache"]
        start = time.perf_counter()
        code = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).returncode
        seconds = round(time.perf_counter() - start, 1)
        report = json.loads((out / "findings.json").read_text(encoding="utf-8"))
        values = [(f["subject"], f["measured"]) for f in report["findings"] if f["rule_id"] == "t3.field_solve"]
        runs.append({"exit": code, "seconds": seconds, "field_solve": values})
        texts.append(_normalised(out / "findings.json"))
    same = all(t == texts[0] for t in texts)
    ok = same and all(r["exit"] == runs[0]["exit"] for r in runs) and bool(runs[0]["field_solve"])
    return {"runs": runs, "identical": same, "pass": ok}


def cache_in_watch() -> dict[str, object]:
    code, last = _last([sys.executable, "-m", "pytest", "-q", "tests/test_t3_cache.py"])
    return {"pytest": last, "pass": code == 0}


def release() -> dict[str, object]:
    ver = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    _, cli = _last(["uv", "run", "skewgate", "--version"])
    golden = sorted((ROOT / "tests" / "data" / "golden").iterdir())
    stale = [p.name for p in golden if "skewgate " in p.read_text() and f"skewgate {ver}" not in p.read_text()]
    text = (ROOT / "CHANGELOG.md").read_text()
    changelog = f"## {VERSION}" in text and f"## {ver}" in text
    code, wheel = _last([sys.executable, "-m", "pytest", "-q", "-m", "package", "tests/test_package.py"])
    later = tuple(int(x) for x in ver.split(".")) >= tuple(int(x) for x in VERSION.split("."))
    ok = later and cli == f"skewgate {ver}" and not stale and changelog and code == 0
    return {"pyproject": ver, "cli": cli, "stale_goldens": stale, "changelog": changelog, "wheel": wheel, "pass": ok}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase19",
        "repeatability": repeatability(),
        "cache_in_watch": cache_in_watch(),
        "release": release(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase19_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("repeatability", "cache_in_watch", "release", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase19: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
