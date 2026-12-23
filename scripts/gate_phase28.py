#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 28 gate: pair naming, DIMM limits and the fly-by verdicts hold on the committed boards.

Parts (all must pass):
1. `_T`/`_C` names (phase-28/01, D-145): data-center-dram-tester with its CK*/DQS* nets renamed
   from `_P`/`_N` to `_T`/`_C` (a copy in out/) gives the same t1.skew, t1.pair_skew and
   t1.clock_lag findings, name for name and value for value, with at least one clock lag finding.
2. DIMM window (phase-28/02, D-146): data-center-dram-tester declares `topology: {ddr4: dimm}`,
   the pack's DIMM templates name document, revision and section, every t1.clock_lag finding is
   judged against the DIMM window, and every own T2 finding has a true or undecided verdict.
3. Verdicts (phase-28/03, D-147): every own finding on zynq7035-som has a true or undecided
   verdict with a reason, and at least one is decided.
4. Gates 5 and 8-27 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase28_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import shared_runs
import yaml
from gate_phase13 import gates
from gate_phase21 import _sk  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gate28"
BOARDS = ROOT / "boards"
ZYNQ = BOARDS / "zynq7035-som" / "XC7Z035.kicad_pcb"
DCT = BOARDS / "data-center-dram-tester" / "data-center-rdimm-ddr4-tester.kicad_pcb"
PAIR_RULES = ("t1.skew", "t1.pair_skew", "t1.clock_lag")
PAIR_NET = re.compile(r'"((?:CK|DQS)\d*)_([PN])"')


def _check(board: Path, constraints: Path, name: str, tier: int) -> dict[str, Any]:
    out = OUT / name
    path = out / "findings.json"
    path.unlink(missing_ok=True)  # never judge an earlier run
    _sk(["check", str(board), "--tier", str(tier), "--constraints", str(constraints), "--out", str(out)])
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _own(data: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in data.get("findings", []) if not str(f["rule_id"]).startswith("kicad.")]


def _triage(board: Path) -> dict[tuple[str, str], tuple[str, str]]:
    rows = yaml.safe_load((ROOT / "docs" / "triage" / f"{board.parent.name}.yaml").read_text(encoding="utf-8"))
    return {(r["rule"], r["subject"]): (str(r["verdict"]), str(r.get("reason") or "")) for r in rows["findings"]}


def _open_rows(board: Path, findings: list[dict[str, Any]]) -> list[str]:
    """Findings without a true/undecided verdict or without a reason."""
    rows = _triage(board)
    bad: set[str] = set()
    for f in findings:
        verdict, reason = rows.get((f["rule_id"], f["subject"]), ("", ""))
        if verdict not in ("true", "undecided") or not reason:
            bad.add(f"{f['rule_id']} {f['subject']}")
    return sorted(bad)


def _as_pn(name: str) -> str:
    return re.sub(r"^((?:CK|DQS)\d*)_([TC])$", lambda m: f"{m[1]}_{'P' if m[2] == 'T' else 'N'}", name)


def _renamed_run() -> tuple[int, dict[str, Any]]:
    """T1 run on a copy of the DIMM board whose pairs end in _T/_C; (net names changed, findings)."""
    text, renamed = PAIR_NET.subn(lambda m: f'"{m[1]}_{"T" if m[2] == "P" else "C"}"', DCT.read_text(encoding="utf-8"))
    folder = OUT / "tc-board"
    folder.mkdir(parents=True, exist_ok=True)
    board = folder / DCT.name
    board.write_text(text, encoding="utf-8")
    return renamed, _check(board, DCT.parent / "constraints.yaml", "naming-tc", 1)


def naming(base: dict[str, Any], renamed: int, tc: dict[str, Any]) -> dict[str, object]:
    """The same board under both naming styles gives the same pair findings."""

    def rows(data: dict[str, Any]) -> list[tuple[str, str, float, float]]:
        return sorted(
            (f["rule_id"], _as_pn(f["subject"]), f["measured"], f["limit"])
            for f in _own(data)
            if f["rule_id"] in PAIR_RULES
        )

    want, got = rows(base), rows(tc)
    lags = sum(1 for r in got if r[0] == "t1.clock_lag")
    return {
        "renamed": renamed,
        "findings_pn": len(want),
        "findings_tc": len(got),
        "clock_lag_tc": lags,
        "differences": sorted(str(r) for r in set(want) ^ set(got)),
        "pass": renamed > 0 and lags > 0 and want == got,
    }


def dimm(data: dict[str, Any]) -> dict[str, object]:
    cons = yaml.safe_load((DCT.parent / "constraints.yaml").read_text(encoding="utf-8"))
    pack = yaml.safe_load((ROOT / "rules" / "ddr4.yaml").read_text(encoding="utf-8"))
    templates = pack["topologies"]["dimm"]
    cited = all(all((t.get("source") or {}).get(k) for k in ("document", "revision", "section")) for t in templates)
    pair = next(t for t in templates if t["name"] == "dqs_pair")
    window = [float(str(pair[k]).split()[0]) for k in ("min_clock_lag", "max_clock_lag")]
    own = _own(data)
    lags = [f for f in own if f["rule_id"] == "t1.clock_lag"]
    off = sorted({float(f["limit"]) for f in lags} - set(window))
    bad = _open_rows(DCT, own)
    topology = (cons.get("topology") or {}).get("ddr4")
    return {
        "topology": topology,
        "window_ps": window,
        "clock_lag_findings": len(lags),
        "limits_outside_window": off,
        "own_findings": len(own),
        "open_rows": bad,
        "pass": topology == "dimm" and cited and bool(lags) and not off and not bad,
    }


def verdicts(data: dict[str, Any]) -> dict[str, object]:
    own = _own(data)
    rows = _triage(ZYNQ)
    bad = _open_rows(ZYNQ, own)
    count = {
        v: sum(1 for f in own if rows.get((f["rule_id"], f["subject"]), ("",))[0] == v) for v in ("true", "undecided")
    }
    return {"findings": len(own), "verdicts": count, "open_rows": bad, "pass": count["true"] > 0 and not bad}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [str(b.relative_to(ROOT)) for b in (ZYNQ, DCT) if not b.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    with ThreadPoolExecutor(3) as pool:  # three independent runs
        dct = pool.submit(shared_runs.board_tier2, DCT.parent.name)  # one run for several gates (D-174)
        tc = pool.submit(_renamed_run)
        som = pool.submit(shared_runs.board_tier2, ZYNQ.parent.name)
    base = dct.result()[1]
    result: dict[str, object] = {
        "gate": "phase28",
        "naming": naming(base, *tc.result()),
        "dimm": dimm(base),
        "verdicts": verdicts(som.result()[1]),
        "gates": gates((5, *range(8, 28))),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase28_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("naming", "dimm", "verdicts", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase28: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
