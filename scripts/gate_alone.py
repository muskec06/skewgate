#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""The parts of gates that have to be alone on the machine, taken before the gates.

First what is judged against a tight time limit; then two things that fill all cores by themselves and that would starve
the gates beside them: gate 19's openEMS solves, and the tier-2 runs that many gates share (KiCad's DRC gave up after
its 300 s beside openEMS and three gates, phase-54/02). The reader's tests, which take less than half of their limit
alone, go beside the tier-2 runs (phase-68/03).

scripts/run_gates.py runs this first. Each part is the gate's own function and is stored per code, tests and scripts
when it passes (shared_runs.once, timed); the gate that owns it reads the stored result. A part that fails here is not
stored, so its gate takes it again, beside others, and answers for it. Exit 0 when all pass.
"""

from __future__ import annotations

import sys
from collections.abc import Callable

import gate_phase16
import gate_phase19
import gate_phase29
import gate_phase30
import gate_phase32
import gate_phase35
import gate_phase37
import gate_phase38
import gate_phase41
import gate_phase47
import gate_phase53
import gate_phase68
import gate_phase69
import shared_runs


def tier2() -> dict[str, object]:
    """Gates judge the findings; here it only counts that every check ran."""
    runs = shared_runs.tier2([*gate_phase29.BOARDS, gate_phase47.FIXTURE, gate_phase53.BOARD])
    failed = [f"{n} {c['rule_id']}" for n, d in runs.items() for c in d.get("checks", []) if c["status"] == "failed"]
    empty = [n for n, d in runs.items() if not d.get("checks")]
    return {"failed": failed + empty, "pass": not failed and not empty}


def reader_and_tier2() -> dict[str, object]:
    parts = shared_runs.side_by_side(reader=gate_phase35.reader, tier2=tier2)
    return parts | {"pass": all(p["pass"] for p in parts.values() if isinstance(p, dict))}


PARTS: tuple[Callable[[], dict[str, object]], ...] = (
    gate_phase16.t1_wall,
    gate_phase29.t1_wall,
    gate_phase30.t1_stored,
    gate_phase32.times,
    gate_phase37.fast_solves,
    gate_phase38.solved_crosstalk,
    gate_phase41.ranking,
    gate_phase68.speed,
    gate_phase69.reading,
    gate_phase19.openems_twice,
    reader_and_tier2,
)


def main() -> int:
    ok = True
    for part in PARTS:
        passed = bool(part()["pass"])
        print(f"{part.__module__}.{part.__name__}: {'pass' if passed else 'FAIL'}", flush=True)
        ok = ok and passed
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
