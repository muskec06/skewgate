#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 2 gate: constraints compile end to end on every fixture.

For each fixture: validate its constraints, run tier 1 and compare with the
expectations, emit .kicad_dru and the .kicad_pro patch; check that every
limit in every rule pack cites a source; when kicad-cli is present, load the
emitted rules in KiCad DRC. Writes evals/phase2_gate.json; exit 0 on pass.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board import load_board  # noqa: E402
from skewgate.constraints import load_constraints  # noqa: E402
from skewgate.constraints.kicad_dru import emit_kicad_dru  # noqa: E402
from skewgate.constraints.kicad_pro import build_patch, patch_project  # noqa: E402
from skewgate.constraints.packs import RULES_DIR, load_pack  # noqa: E402
from skewgate.pipeline import run_pipeline  # noqa: E402
from tests.fixtures.boards import FIXTURES  # noqa: E402
from tests.fixtures.expected import CONSTRAINTS, TIER1  # noqa: E402


def _kicad_accepts(exe: str, board: Path) -> str:
    out = board.with_suffix(".drc.json")
    proc = subprocess.run(
        [exe, "pcb", "drc", "--format", "json", "--output", str(out), str(board)],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    ok = proc.returncode in (0, 5) and "rule" not in proc.stderr.lower()
    return "ok" if ok else f"FAIL exit {proc.returncode}: {proc.stderr.strip()[-200:]}"


def main() -> int:
    exe = shutil.which("kicad-cli")
    fixtures: dict[str, dict[str, object]] = {}
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        for name in sorted(FIXTURES):
            row: dict[str, object] = {}
            try:
                path = FIXTURES[name]().write(tmp / f"{name}.kicad_pcb")
                constraints = load_constraints(CONSTRAINTS[name])
                report = run_pipeline(path, 1, CONSTRAINTS[name])
                got = sorted({(f.rule_id, f.subject) for f in report.findings if f.rule_id.startswith("t1.")})
                row["findings_match"] = got == sorted(TIER1[name])
                rules = emit_kicad_dru(constraints)
                path.with_suffix(".kicad_dru").write_text(rules)
                row["kicad_rules"] = sum(1 for line in rules.splitlines() if line.startswith("(rule "))
                _, diff = patch_project({}, build_patch(constraints, load_board(path)))
                row["kicad_pro_changes"] = len(diff)
                row["kicad_drc"] = _kicad_accepts(exe, path) if exe else "skipped (kicad-cli not found)"
                row["ok"] = bool(row["findings_match"]) and not str(row["kicad_drc"]).startswith("FAIL")
            except Exception as exc:
                row["ok"] = False
                row["error"] = f"{type(exc).__name__}: {exc}"
            fixtures[name] = row
    packs: dict[str, dict[str, int]] = {}
    for path in sorted(RULES_DIR.glob("*.yaml")):
        pack = load_pack(path)
        limits = [lim for t in pack.templates for _, lim in t.limits()] + [lim for _, lim in pack.limits()]
        packs[path.stem] = {
            "limits": len(limits),
            "with_source": sum(1 for lim in limits if lim.source.document and lim.source.section),
            "unverified": sum(1 for lim in limits if not lim.verified),
        }
    ok = all(row["ok"] for row in fixtures.values())
    ok = ok and all(p["limits"] == p["with_source"] for p in packs.values())
    result = {"gate": "phase2", "fixtures": fixtures, "packs": packs, "pass": ok}
    (ROOT / "evals" / "phase2_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, row in fixtures.items():
        print(f"{name}: {'ok' if row['ok'] else 'FAIL'} {row}")
    print(f"packs: {packs}")
    print(f"gate phase2: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
