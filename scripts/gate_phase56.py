#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 56 gate: what the report says first, and version 0.13.0.

Parts (all must pass):
1. Release (phase-56/03): pyproject and `skewgate --version` agree, are 0.13.0 or later, CHANGELOG.md has the 0.13.0
   entry, and the wheel installs, runs and loads every pack.
2. Old report: tests/data/findings-0.12.0.json, written by the code of 0.12.0 on flyby-fixture, is read and compared
   with today's run: nothing new, gone or changed.
3. Report first, on every board: skewgate's findings and KiCad's are counted apart and add up; the worst start with
   skewgate's, those of the highest severity against a verified limit first; a count reads "or more" only at KiCad's
   limit; at most 40 lines (D-248, D-249).
4. Gate 55's packs, parts and no_pack, gate 53's pack and lpddr4 (polarfire-som), gate 49's names, gate 51's memories,
   gate 50's series, gate 47's init.
5. Triage: each board's run compares OK with its file.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-55 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase56_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import gate_phase34
import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import gate_phase51
import gate_phase53
import gate_phase55
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.report.causes import by_kicad, headline, worst
from skewgate.report.diff import diff_reports
from skewgate.report.model import Report
from skewgate.report.write import MAX_LINES, summary

ROOT = Path(__file__).resolve().parent.parent

VERSION = "0.13.0"
OLD = "0.12.0"
LONG = ("kicad.clearance", "kicad.unconnected_items")
TESTS = tuple(f"tests/test_{n}.py" for n in ("report_order", "report", "causes", "findings_diff", "review_page"))


def release() -> dict[str, object]:
    row = gate_phase34.release()
    later = tuple(int(x) for x in str(row["pyproject"]).split(".")) >= tuple(int(x) for x in VERSION.split("."))
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return row | {"entry_0_13_0": entry, "pass": bool(row["pass"]) and later and entry}


def old_report(run: dict[str, Any]) -> dict[str, object]:
    text = (ROOT / "tests" / "data" / f"findings-{OLD}.json").read_text(encoding="utf-8")
    old = Report.model_validate_json(text)
    got = diff_reports(old, Report.model_validate(run)).counts()
    ok = got["new"] == got["gone"] == got["changed"] == 0 and got["same"] > 0 and old.tool_version == OLD
    return {**got, "written_by": old.tool_version, "pass": ok}


def _wrong(report: Report) -> list[str]:
    out = list[str]()
    lines = summary(report).splitlines()
    if len(lines) > MAX_LINES:
        out.append(f"{len(lines)} lines")
    rows = headline(report.findings)
    for who, row in rows:
        if not any(x.startswith(f"{who}: ") for x in lines):
            out.append(f"no line {who}")
        for severity, text in row.items():
            mine = [f for f in report.findings if by_kicad(f.rule_id) == (who != "findings") and f.severity == severity]
            kinds = Counter(f.rule_id for f in mine)
            full = any(by_kicad(k) and n >= (499 if k in LONG else 199) for k, n in kinds.items())
            if text != f"{len(mine)}{' or more' if full else ''}":
                out.append(f"{who} {severity.value}: {text}, counted {len(mine)}")
    own = [f for f in report.findings if not by_kicad(f.rule_id)]
    first = worst(report.findings, report.unverified)
    if own:
        rank = min(f.severity.rank for f in own)
        cited = any(f.severity.rank == rank and f.source not in report.unverified for f in own)
        lead = first[0]
        if by_kicad(lead.rule_id) or lead.severity.rank != rank or (cited and lead.source in report.unverified):
            out.append(f"the worst start with {lead.rule_id} {lead.subject}")
    origin = [by_kicad(f.rule_id) for f in first]
    if origin != sorted(origin):
        out.append("a finding of KiCad's before an own one")
    return out


def report_first(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    wrong = {n: w for n, run in runs.items() if (w := _wrong(Report.model_validate(run)))}
    return {"boards": len(runs), "wrong": wrong, "pass": not wrong and len(runs) >= 9}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase56", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 56))
    result |= {
        "release": release(),
        "old_report": old_report(runs["flyby-fixture"]),
        "report_first": report_first(runs),
        "packs": gate_phase55.packs(),
        "parts": gate_phase55.parts(),
        "no_pack": gate_phase55.no_pack(),
        "lpddr4_pack": gate_phase53.pack(),
        "lpddr4": gate_phase53.lpddr4(),
        "memories": gate_phase51.memories(),
        "names": gate_phase49.names(),
        "series": gate_phase50.series(),
    }
    result |= {"init": gate_phase47.init(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gate_phase46.chain()
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase56_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase56: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
