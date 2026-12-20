#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 23 gate: a second FPGA vendor is covered by a pack.

Parts (all must pass):
1. Pack (phase-23/01, D-120): rules/ecp5-ddr3.yaml validates and every template limit is verified
   and cites FPGA-TN-02038.
2. Init (phase-23/02, D-121): `constraints init` on butterstick writes ecp5-ddr3 with the sheet-path
   prefix, and the file validates.
3. Findings (phase-23/03, D-122): butterstick T2 findings (kicad-cli DRC included when installed)
   from the pack-based constraints equal those from the hand-written file
   (tests/data/butterstick-hand-written.yaml) apart from the conversion-note pointer.
4. Compare: `init --compare` on butterstick lists only the two documented group lines.
5. Gates 5 and 8-22 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase23_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from gate_phase13 import gates
from gate_phase21 import _sk  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.constraints.packs import find_pack, load_pack  # noqa: E402

OUT = ROOT / "out" / "gate23"
BOARD = ROOT / "boards" / "butterstick" / "ButterStick.kicad_pcb"
OLD = ROOT / "tests" / "data" / "butterstick-hand-written.yaml"
GROUP_LINES = [
    "group ADDR_CMD: nets only in the skeleton [/FPGA-DDR3L/CKE1, /FPGA-DDR3L/CS1, /FPGA-DDR3L/ODT1], "
    "only in the file []",
    "group DDR3_T2: nets only in the skeleton [], only in the file [/FPGA-DDR3L/RST]",
]


def pack() -> dict[str, object]:
    p = load_pack(find_pack("ecp5-ddr3"))
    limits = 0
    bad: list[str] = []
    for t in p.templates:
        for field in ("max_skew", "max_pair_skew"):
            lim = getattr(t, field)
            if lim is not None:
                limits += 1
                if not (t.verified and "FPGA-TN-02038" in lim.source.document):
                    bad.append(f"{t.name}.{field}")
    return {
        "templates": len(p.templates),
        "derive": len(p.derive),
        "limits": limits,
        "bad": bad,
        "pass": not bad and limits == 5,
    }


def init() -> dict[str, object]:
    out = OUT / "init" / "constraints.yaml"
    made = _sk(["constraints", "init", str(BOARD), "--out", str(out), "--force"]).returncode
    valid = _sk(["constraints", "validate", str(out)]).returncode
    text = out.read_text(encoding="utf-8") if out.is_file() else ""
    picked = "includes: [ecp5-ddr3" in text and 'prefixes: {ecp5-ddr3: "/FPGA-DDR3L/"}' in text
    return {"init_exit": made, "validate_exit": valid, "ecp5_ddr3": picked, "pass": made == 0 and valid == 0 and picked}


def _findings(constraints: Path, out: Path) -> tuple[int, list[dict[str, Any]]]:
    code = _sk(["check", str(BOARD), "--tier", "2", "--constraints", str(constraints), "--out", str(out)]).returncode
    return code, json.loads((out / "findings.json").read_text(encoding="utf-8"))["findings"]


def findings() -> dict[str, object]:
    code_old, old = _findings(OLD, OUT / "old")
    code_new, new = _findings(BOARD.parent / "constraints.yaml", OUT / "new")
    # rank-1 groups (*_R1) were added in phase 25 (D-129); the comparison covers what phase 23 built
    new = [f for f in new if not any(f"group {g}:" in str(f["message"]) for g in ("ADDR_CMD_R1", "CK_pairs_R1"))]
    for f in old:
        f["source"] = str(f["source"]).replace("6.5 ps/mm, file header)", "6.5 ps/mm, pack header)")
    same = old == new
    own = sum(1 for f in new if not str(f["rule_id"]).startswith("kicad."))
    ok = same and code_old == code_new and own > 0
    return {"findings": len(new), "own_checks": own, "kicad_drc": len(new) - own, "identical": same, "pass": ok}


def compare() -> dict[str, object]:
    res = _sk(["constraints", "init", str(BOARD), "--compare", str(BOARD.parent / "constraints.yaml")])
    rank1 = ("group ADDR_CMD_R1:", "group CK_pairs_R1:")  # board groups since phase 25 (D-129)
    groups = [line for line in res.stdout.splitlines() if line.startswith("group ") and not line.startswith(rank1)]
    return {"exit": res.returncode, "group_lines": groups, "pass": groups == GROUP_LINES}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase23",
        "pack": pack(),
        "init": init(),
        "findings": findings(),
        "compare": compare(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase23_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("pack", "init", "findings", "compare", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase23: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
