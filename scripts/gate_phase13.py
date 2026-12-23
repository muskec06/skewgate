#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 13 gate: release readiness is measured.

Parts (all must pass):
1. Docs: docs/t3.md names every T3 section kind and is linked from README.md and
   docs/workflows.md; no "works"/"signal integrity OK" wording in the user docs.
2. Version: pyproject version 0.1.0, CHANGELOG.md has a 0.1.0 entry, `skewgate --version` agrees.
3. Wheel: tests/test_package.py (-m package) passes: fresh venv, tiers 1-3 on the HDI fixture.
4. CI comparison: tier 3 on the committed HDI fixture, scripts/compare_triage.py exit 0.
5. Gates 5 and 8-12 still pass: each evals/phase{N}_gate.json passes and is fresh, i.e.
   scripts/run_gates.py ran it on the current skewgate/, rules/ and boards/ (D-087).
Writes evals/phase13_gate.json; exit 0 on pass.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
KINDS = ("impedance", "diff_impedance", "via_stub")  # crosstalk is solved in tier 2 (D-185)
BANNED = re.compile(r"ddr works|signal integrity ok", re.IGNORECASE)


def _load(name: str) -> dict[str, Any]:
    path = ROOT / "evals" / name
    return json.loads(path.read_text()) if path.is_file() else {}


def _run(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=3600)
    lines = (proc.stdout + proc.stderr).strip().splitlines()
    return proc.returncode, lines[-1] if lines else ""


def docs() -> dict[str, object]:
    t3 = (ROOT / "docs" / "t3.md").read_text()
    missing = [k for k in KINDS if f"| {k} |" not in t3]
    linked = all("t3.md" in (ROOT / p).read_text() for p in ("README.md", "docs/workflows.md"))
    user_docs = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
    banned = [p.name for p in user_docs if p.name != "PROJECT.md" and BANNED.search(p.read_text())]
    return {"missing_kinds": missing, "linked": linked, "banned_wording": banned,
            "pass": not missing and linked and not banned}  # fmt: skip


def version() -> dict[str, object]:
    ver = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    changelog = (ROOT / "CHANGELOG.md").read_text() if (ROOT / "CHANGELOG.md").is_file() else ""
    proc = subprocess.run(["uv", "run", "skewgate", "--version"], cwd=ROOT, capture_output=True, text=True)
    code, last = proc.returncode, proc.stdout.strip()  # stdout only: uv may warn on stderr
    ok = (
        tuple(int(x) for x in ver.split(".")) >= (0, 1, 0)
        and f"## {ver}" in changelog
        and code == 0
        and last == f"skewgate {ver}"
    )
    return {"pyproject": ver, "cli": last, "changelog": f"## {ver}" in changelog, "pass": ok}


def wheel() -> dict[str, object]:
    code, last = _run([sys.executable, "-m", "pytest", "-q", "-m", "package", "tests/test_package.py"])
    return {"pytest": last, "pass": code == 0 and "1 passed" in last}


def ci_compare() -> dict[str, object]:
    out = ROOT / "out" / "gate13-hdi"
    hdi = ROOT / "boards" / "hdi-fixture"
    code, _ = _run(
        [
            *("uv", "run", "skewgate", "check", str(hdi / "hdi-fixture.kicad_pcb"), "--tier", "3"),
            *("--constraints", str(hdi / "constraints.yaml"), "--out", str(out)),
        ]
    )
    cmp_code, last = _run(
        [sys.executable, "scripts/compare_triage.py", str(out / "findings.json"), "docs/triage/hdi-fixture.yaml"]
    )
    return {"check_exit": code, "compare": last, "pass": code in (0, 1) and cmp_code == 0}


def fresh(name: str) -> bool:
    """A gate result stands for the current code (D-087): scripts/run_gates.py ran that gate on the
    current code hash (skewgate/, rules/, boards/) and it passed."""
    from run_gates import code_hash, load_runs

    run = load_runs().get(name.removesuffix("_gate.json"), {})
    return run.get("exit") == 0 and run.get("code") == code_hash()


def gates(numbers: tuple[int, ...] = (5, 8, 9, 10, 11, 12)) -> dict[str, object]:
    from run_gates import pending

    while pending(numbers):  # run_gates.py has earlier gates running beside this one
        time.sleep(0.5)
    out = {f"phase{g}": bool(_load(f"phase{g}_gate.json").get("pass")) for g in numbers}
    stale = [f"phase{g}" for g in numbers if not fresh(f"phase{g}_gate.json")]
    return {"gates": out, "stale": stale, "pass": all(out.values()) and not stale}


def main() -> int:
    result: dict[str, object] = {
        "gate": "phase13",
        "docs": docs(),
        "version": version(),
        "wheel": wheel(),
        "ci_compare": ci_compare(),
        "gates": gates(),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase13_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("docs", "version", "wheel", "ci_compare", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase13: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
