#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 64 gate: how close the groups are to their limits.

Parts (all must pass):
1. Margins (D-273) in the tier 2 runs of the nine boards: the groups over a limit are those with findings that have a
   value, check by check; a finding of each has the value of the margin; room and share follow from value and limit;
   page and text have them. At least 150 on all boards, of all seven checks that have limits on one of them.
2. Diff: with every kept margin moved by a fifth of its limit towards it, `diff` names just those still kept; the other
   way round none; a report against itself none.
3. Release 0.20.0 and the report of 0.19.0 (gate 58's release and old_report).
4. Gate 63's track_stubs, gate 62's connections and shown_names, gate 61's places and large, gate 60's loading,
   layer_names and functions, gate 59's altium, allegro and same_packs, gate 58's drawn, named and two_readers, gate
   57's stubs, returns, sheets and to_fill, gate 56's report_first, gate 55's packs, parts and no_pack, gate 53's pack
   and lpddr4, gate 49's names, gate 51's memories, gate 50's series, gate 47's init.
5. Triage: each board's run compares OK with its file.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-63 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase64_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import gate_phase51
import gate_phase53
import gate_phase55
import gate_phase56
import gate_phase57
import gate_phase58
import gate_phase59
import gate_phase60
import gate_phase61
import gate_phase62
import gate_phase63
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.report import summary
from skewgate.report.diff import diff_reports
from skewgate.report.html import render_html
from skewgate.report.model import Margin, Report

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.20.0"
OLD = "0.19.0"
NAMES = ("margins", "findings_diff", "report_html", "report", "via_stub", "return_via")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
MARKS = ("not kicad", "kicad")
CHECKS = ("t1.skew", "t1.pair_skew", "t1.clock_lag", "t1.delay_range", "t2.impedance", "t2.via_stub", "t2.return_via")
SAME = 0.011  # impedance findings have two decimals, margins three


def _reports(runs: dict[str, dict[str, Any]]) -> dict[str, Report]:
    return {name: Report.model_validate(data) for name, data in runs.items()}


def _sound(m: Margin) -> bool:
    room = abs(m.room) - abs(m.limit - m.measured)
    share = m.share is None or abs(m.share - m.measured / m.limit) < 0.001 * max(1.0, m.share)
    return abs(room) < 0.0021 and share


def margins(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok, total, seen = True, 0, set[str]()
    for name, r in _reports(runs).items():
        worst: dict[tuple[str, str], list[float]] = {}
        for f in r.findings:
            if f.rule_id in CHECKS and f.group and f.measured is not None:
                worst.setdefault((f.rule_id, f.group), []).append(f.measured)
        over = {(m.rule_id, m.group): m for m in r.margins if m.room < 0}
        values = all(any(abs(v - over[k].measured) < SAME for v in vs) for k, vs in worst.items() if k in over)
        shown = "limits kept: " in summary(r) and "Limits per group" in render_html(r) if r.margins else True
        row = {
            "same_groups": over.keys() == worst.keys(),
            "values": values,
            "sound": all(_sound(m) for m in r.margins),
            "shown": shown,
        }
        ok = ok and all(row.values())
        rows[name] = {**row, "margins": len(r.margins), "over": len(over)}
        total += len(r.margins)
        seen |= {m.rule_id for m in r.margins}
    return {"boards": rows, "margins": total, "checks": sorted(seen), "pass": ok and total >= 150 and seen >= {*CHECKS}}


def _moved(m: Margin) -> Margin:
    whole = m.limit if m.share is not None else m.room
    room = round(m.room - 0.2 * abs(whole), 3)
    value = m.measured + (m.room - room) * (1 if m.limit >= m.measured else -1)
    return m.model_copy(
        update={
            "measured": round(value, 3),
            "room": room,
            "share": None if m.share is None else round(value / m.limit, 4),
        }
    )


def closer(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    ok, named = True, 0
    for old in _reports(runs).values():
        kept = {(m.rule_id, m.group) for m in old.margins if m.room > 0.01}
        moved = [_moved(m) if (m.rule_id, m.group) in kept else m for m in old.margins]
        new = old.model_copy(update={"margins": tuple(moved)})
        want = {(m.rule_id, m.group) for m in moved if (m.rule_id, m.group) in kept and m.room >= 0}
        got = {(m.rule_id, m.group) for _, m in diff_reports(old, new).closer}
        ok = ok and got == want and not diff_reports(new, old).closer and not diff_reports(old, old).closer
        named += len(got)
    return {"named": named, "pass": ok and named > 50}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase64", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 64))
    boards = gate_phase57._loaded()  # pyright: ignore[reportPrivateUsage]
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "margins": margins(runs),
        "closer": closer(runs),
        "track_stubs": gate_phase63.track_stubs(boards),
        "connections": gate_phase62.connections(boards),
        "shown_names": gate_phase62.shown_names(boards, runs),
        "places": gate_phase61.places(boards),
        "large": gate_phase61.large(boards),
        "loading": gate_phase60.loading(boards),
        "layer_names": gate_phase60.layer_names(boards),
        "functions": gate_phase60.functions(boards),
        "altium": gate_phase59.altium(boards),
        "allegro": gate_phase59.allegro(boards),
        "same_packs": gate_phase59.same_packs(boards),
        "drawn": gate_phase58.drawn(boards),
        "named": gate_phase58.named(boards),
        "two_readers": gate_phase58.two_readers(boards),
        "stubs": gate_phase57.stubs(boards),
        "returns": gate_phase57.returns(boards),
        "sheets": gate_phase57.sheets(boards),
        "to_fill": gate_phase57.to_fill(boards),
        "report_first": gate_phase56.report_first(runs),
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
    (ROOT / "evals" / "phase64_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase64: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
