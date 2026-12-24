#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 44 gate: version 0.9.0 is checked as a whole.

Parts (all must pass):
1. Release (phase-44/03): pyproject and `skewgate --version` agree, are 0.9.0 or later, and CHANGELOG.md has the 0.9.0
   entry; the wheel installs and runs (gate 34's part).
2. Gap text (phase-44/01): on the boards with stored fills the nets in `over` are those of the triage reason of each
   t2.reference_plane finding, which was worked out apart from the check.
3. Map (phase-44/02): on the seven boards report.html has one mark per own finding with a place, each at that place and
   linked to a row that names its net; no script and no address outside the file.
4. Old reports: the findings.json of gate 43's run without the fields of phases 42-44 (as 0.8.0 wrote it) is read back
   and compares as the same run.
5. Triage: each board's run compares OK with its file (gate 40's part).
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-43 pass and are fresh (D-087).
Writes evals/phase44_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import html
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import gate_phase34
import yaml
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase43 import FILLED

from skewgate.report.board_map import MARK
from skewgate.report.diff import diff_reports
from skewgate.report.html import render_html
from skewgate.report.model import Report

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.9.0"
LATER_FIELDS = ("group", "change", "over")  # of a finding, since 0.8.0
TESTS = tuple(f"tests/test_{n}.py" for n in ("reference", "board_map", "causes", "report_html"))


def release() -> dict[str, object]:
    row = gate_phase34.release()
    later = tuple(int(x) for x in str(row["pyproject"]).split(".")) >= tuple(int(x) for x in VERSION.split("."))
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return row | {"entry_0_9_0": entry, "pass": bool(row["pass"]) and later and entry}


def _report(run: dict[str, Any]) -> Report:
    return Report.model_validate({k: v for k, v in run.items() if k in Report.model_fields})


def gap_text(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    rows: dict[str, dict[str, object]] = {}
    for name in FILLED:
        table = yaml.safe_load((ROOT / "docs" / "triage" / f"{name}.yaml").read_text(encoding="utf-8"))["findings"]
        reason = {r["subject"]: str(r["reason"]) for r in table if r["rule"] == "t2.reference_plane"}
        found = [f for f in runs[name]["findings"] if f["rule_id"] == "t2.reference_plane"]
        differ: list[str] = []
        for f in found:
            said = re.search(r"copper of (.*?)(?:, |;|$)", reason[f["subject"]])
            nets = set(re.findall(r"(\S+) on ", said[1])) if said else set[str]()
            if nets != set(f["over"]):
                differ.append(f["subject"])
        rows[name] = {"findings": len(found), "differ": differ, "pass": not differ}
    total = sum(int(str(r["findings"])) for r in rows.values())
    return {"boards": rows, "findings": total, "pass": total > 0 and all(bool(r["pass"]) for r in rows.values())}


def board_map(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    rows: dict[str, dict[str, object]] = {}
    for name, run in runs.items():
        report = _report(run)
        page = render_html(report)
        lines = {m[1]: m[2] for m in re.finditer(r'(?m)^<tr id="(f\d+)">(.*)$', page)}
        placed = [
            f for f in report.findings if not f.rule_id.startswith("kicad.") and f.x is not None and f.y is not None
        ]
        want = Counter((f.subject, round(f.x or 0.0, 1), round(f.y or 0.0, 1)) for f in placed)
        side = max(
            max(f.x or 0.0 for f in placed) - min(f.x or 0.0 for f in placed),
            max(f.y or 0.0 for f in placed) - min(f.y or 0.0 for f in placed),
        )
        got: Counter[tuple[str, float, float]] = Counter()
        linked = True
        for m in re.finditer(r'<a href="#(f\d+)" class="\w+"><title>\w+ (\S+) (.*?)</title><(\w+) (.*?)/></a>', page):
            row, rule, title, shape, attributes = m.groups()
            at = {k: float(v) for k, v in re.findall(r'(\w+)="([-\d.]+)"', attributes)}
            x, y = (
                (at["cx"], at["cy"]) if shape == "circle" else (at["x"] + at["width"] / 2, at["y"] + at["height"] / 2)
            )
            near = [
                k for k in want if html.unescape(title).startswith(k[0]) and abs(k[1] - x) < 0.1 and abs(k[2] - y) < 0.1
            ]
            if near:
                got[max(near, key=lambda k: len(k[0]))] += 1
            linked &= html.escape(html.unescape(title).split(" ")[0]) in lines[row] and rule in page
        inside = "<script" not in page and not re.search(r'(?:src|href)="(?!#)', page)
        ok = got == want and linked and inside
        rows[name] = {
            "marks": sum(got.values()),
            "placed": len(placed),
            "area_mm": round(side, 1),
            "kb": len(page) // 1000,
        }
        rows[name] |= {"mark_mm": round(2 * MARK * side, 2), "linked": linked, "self_contained": inside, "pass": ok}
    return {"boards": rows, "pass": all(bool(r["pass"]) for r in rows.values())}


def old_reports(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    rows: dict[str, dict[str, object]] = {}
    for name, run in runs.items():
        new = _report(run)
        data = {k: v for k, v in new.model_dump(mode="json").items() if k != "extent"}
        data["findings"] = [{k: v for k, v in f.items() if k not in LATER_FIELDS} for f in data["findings"]]
        got = diff_reports(Report.model_validate(data), new).counts()
        rows[name] = {**got, "pass": got["new"] == got["gone"] == got["changed"] == 0}
    return {"boards": rows, "pass": all(bool(r["pass"]) for r in rows.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase44", "times": times()}  # first, alone on the machine
    runs = tier2_runs()
    result |= {
        "release": release(),
        "gap_text": gap_text(runs),
        "map": board_map(runs),
        "old_reports": old_reports(runs),
    }
    result |= {"triage": triage(runs), "phase_tests": phase_tests(), "gates": gates((5, *range(8, 44)))}
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase44_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "release", "gap_text", "map", "old_reports", "triage", "phase_tests", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase44: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
