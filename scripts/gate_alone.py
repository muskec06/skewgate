#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""The parts of gates that are judged against a tight time limit, taken before the gates with nothing beside them.

scripts/run_gates.py runs this first. Each part is the gate's own function and is stored per code, tests and scripts
when it passes (shared_runs.once, timed); the gate that owns it reads the stored result. A part that fails here is not
stored, so its gate takes it again, beside others, and answers for it. Exit 0 when all pass.
"""

from __future__ import annotations

import sys
from collections.abc import Callable

import gate_phase16
import gate_phase29
import gate_phase30
import gate_phase32
import gate_phase35
import gate_phase37
import gate_phase38
import gate_phase41

PARTS: tuple[Callable[[], dict[str, object]], ...] = (
    gate_phase16.t1_wall,
    gate_phase29.t1_wall,
    gate_phase30.t1_stored,
    gate_phase32.times,
    gate_phase35.reader,
    gate_phase37.fast_solves,
    gate_phase38.solved_crosstalk,
    gate_phase41.ranking,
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
