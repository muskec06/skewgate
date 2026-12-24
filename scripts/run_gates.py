#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Run phase gates in order and record which code each ran on (D-087).

Usage: python3 scripts/run_gates.py 5 8 9 10 11 12 13

For every gate N it runs scripts/gate_phaseN.py and stores in evals/gate_runs.json the gate's
exit code and the code hash: SHA-256 over the paths and bytes of every tracked or untracked,
not ignored file under skewgate/, rules/ and boards/. A later gate counts an earlier one only
when it passed on the current hash (gate_phase13.fresh). Exit 0 when every gate passed.

The gates of one batch in BATCHES run four at once (gate 30 measures the reference board's times for all,
shared_runs.timed); gate_phase13.gates waits for the earlier gates that are still in flight. All others run
alone, in the order given.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "evals" / "gate_runs.json"
CODE = ("skewgate", "rules", "boards")
IN_FLIGHT = ROOT / "out" / "gates-in-flight.json"
# Gates that may run side by side, by batch (D-174, D-220). Gates 37, 38 and 41 time work of their own against a tight
# limit and run alone. Gates 17 and 18 need a small part of their limits, 35 half of it; 40 measures again when over.
# Gates 5 to 15 measure no time but
# gate 5's, against four hours. Gate 20 reads the run that 19 stores, so the two are in different batches.
BATCHES = (range(5, 16), range(17, 20), range(20, 29), range(31, 37), (39, 40), range(42, 200))
TOGETHER = {n: k for k, batch in enumerate(BATCHES) for n in batch}
# The gates with most work of their own start first in their batch; at the end each waits for the earlier ones.
EARLY = (12, 46, 45)
JOBS = 4
VENV = ROOT / ".venv" / "bin" / "python"
PYTHON = VENV if VENV.is_file() else Path(sys.executable)  # gates import skewgate, also when this script does not


def code_hash() -> str:
    files = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "--", *CODE], cwd=ROOT, capture_output=True, text=True
    ).stdout.split()
    h = hashlib.sha256()
    for name in sorted(files):
        path = ROOT / name
        if path.is_file():
            h.update(name.encode() + b"\0" + path.read_bytes() + b"\0")
    return h.hexdigest()


def load_runs() -> dict[str, dict[str, object]]:
    return json.loads(RUNS.read_text()) if RUNS.is_file() else {}


def pending(numbers: tuple[int, ...]) -> list[int]:
    """Gates of `numbers` that a live run_gates.py still has in flight."""
    if not IN_FLIGHT.is_file():
        return []
    data = json.loads(IN_FLIGHT.read_text())
    return sorted(set(numbers) & set(data["gates"])) if Path(f"/proc/{data['pid']}").exists() else []


def wait(numbers: tuple[int, ...]) -> None:
    """Until none of `numbers` is in flight."""
    while pending(numbers):
        time.sleep(0.5)


def _mark(gates: set[int]) -> None:
    IN_FLIGHT.parent.mkdir(parents=True, exist_ok=True)
    part = IN_FLIGHT.with_suffix(".part")
    part.write_text(json.dumps({"pid": os.getpid(), "gates": sorted(gates)}) + "\n")
    part.replace(IN_FLIGHT)  # a waiting gate never sees half a file


def _batches(numbers: list[int]) -> list[list[int]]:
    """Runs of TOGETHER gates in one batch, every other gate alone."""
    out: list[list[int]] = []
    for n in numbers:
        if out and n in TOGETHER and TOGETHER.get(out[-1][-1]) == TOGETHER[n]:
            out[-1].append(n)
        else:
            out.append([n])
    return out


def main(argv: list[str]) -> int:
    runs = load_runs()
    ok = True
    lock = threading.Lock()
    in_flight: set[int] = set()

    def run(n: int) -> bool:
        start = time.time()
        before = code_hash()
        code = subprocess.run([str(PYTHON), f"scripts/gate_phase{n}.py"], cwd=ROOT, capture_output=True).returncode
        end = time.time()
        row = {"code": before, "exit": code, "seconds": round(end - start, 1), "start": round(start, 1)}
        with lock:
            runs[f"phase{n}"] = row
            part = RUNS.with_suffix(".part")
            part.write_text(json.dumps(runs, indent=2, sort_keys=True) + "\n")
            part.replace(RUNS)
            in_flight.discard(n)
            _mark(in_flight)
        print(f"gate {n}: exit {code} in {row['seconds']} s", flush=True)
        return code == 0 and code_hash() == before

    for batch in _batches([int(n) for n in argv]):
        in_flight |= set(batch)
        _mark(in_flight)
        with ThreadPoolExecutor(JOBS) as pool:
            ok = (
                all(list(pool.map(run, sorted(batch, key=lambda n: EARLY.index(n) if n in EARLY else len(EARLY)))))
                and ok
            )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
