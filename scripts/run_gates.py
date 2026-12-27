#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Run phase gates in order and record which code each ran on (D-087).

Usage: python3 scripts/run_gates.py 5 8 9 10 11 12 13

For every gate N it runs scripts/gate_phaseN.py and stores in evals/gate_runs.json the gate's
exit code and the code hash: SHA-256 over the paths and bytes of every tracked or untracked,
not ignored file under skewgate/, rules/ and boards/. A later gate counts an earlier one only
when it passed on the current hash (gate_phase13.fresh). Exit 0 when every gate passed.

With more than one gate, scripts/gate_alone.py first takes every time that is judged against a tight limit, with nothing
beside it; the gates read what it stored (shared_runs). Then JOBS gates work side by side. A gate that waits for earlier
ones (`wait`) gives its place to the next; at most MOST gates are open, as each keeps its boards in memory.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "evals" / "gate_runs.json"
CODE = ("skewgate", "rules", "boards")
IN_FLIGHT = ROOT / "out" / "gates-in-flight.json"
WAITING = "SKEWGATE_GATE_WAITING"  # names the file that exists while a gate waits for earlier ones
JOBS = 4
MOST = 12
# The gates with most work of their own start first; at the end each waits for the earlier ones. The newest takes the
# parts of those before it too. Fewer than MOST: when only waiting gates are open, none of the earlier ones can start.
EARLY = (19, 5, 12, 46, 45, 65, 66, 67, 68)
assert len(EARLY) <= MOST - JOBS + 1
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


@contextmanager
def waiting() -> Iterator[None]:
    """Meanwhile another gate may work in this one's place."""
    sign = Path(os.environ[WAITING]) if WAITING in os.environ else None
    try:
        if sign is not None:
            sign.touch()
        yield
    finally:
        if sign is not None:
            sign.unlink(missing_ok=True)


def wait(numbers: tuple[int, ...]) -> None:
    """Until none of `numbers` is in flight."""
    if pending(numbers):
        with waiting():
            while pending(numbers):
                time.sleep(0.5)


def wall(numbers: tuple[int, ...]) -> float:
    """Seconds that the last runs of `numbers` and of gate_alone.py took, without the pauses between them."""
    runs = load_runs()
    rows = [runs.get(f"phase{n}", {}) for n in numbers] + [r for r in [runs.get("alone")] if r]
    spans = sorted((float(str(r.get("start", 0))), float(str(r.get("seconds", "inf")))) for r in rows)
    total, until = 0.0, 0.0
    for start, took in spans:
        total += max(0.0, start + took - max(start, until))
        until = max(until, start + took)
    return round(total, 1)


def _mark(gates: set[int]) -> None:
    IN_FLIGHT.parent.mkdir(parents=True, exist_ok=True)
    part = IN_FLIGHT.with_suffix(".part")
    part.write_text(json.dumps({"pid": os.getpid(), "gates": sorted(gates)}) + "\n")
    part.replace(IN_FLIGHT)  # a waiting gate never sees half a file


def main(argv: list[str]) -> int:
    numbers = [int(n) for n in argv]
    runs = load_runs()
    runs.pop("alone", None)
    lock = threading.Lock()
    slots = threading.Semaphore(JOBS)
    in_flight = set(numbers)
    _mark(in_flight)

    def work(script: str, sign: Path) -> int:
        """Exit code; the slot, taken by the caller, is free while the gate waits."""
        env = os.environ | {WAITING: str(sign)}
        with (sign.with_suffix(".log")).open("w") as log:
            proc = subprocess.Popen([str(PYTHON), script], cwd=ROOT, stdout=log, stderr=log, env=env)
            held = True
            while proc.poll() is None:
                if held and sign.exists():
                    slots.release()
                    held = False
                elif not held and not sign.exists():
                    held = slots.acquire(blocking=False)
                time.sleep(0.1)
        if held:
            slots.release()
        return proc.returncode

    def run(name: str, script: str) -> bool:
        sign = IN_FLIGHT.with_name(f"gate-{name}.waiting")
        sign.unlink(missing_ok=True)
        slots.acquire()
        start, before = time.time(), code_hash()
        code = work(script, sign)
        end = time.time()
        row = {"code": before, "exit": code, "seconds": round(end - start, 1), "start": round(start, 1)}
        with lock:
            runs[name] = row
            part = RUNS.with_suffix(".part")
            part.write_text(json.dumps(runs, indent=2, sort_keys=True) + "\n")
            part.replace(RUNS)
            in_flight.discard(int(name.removeprefix("phase")) if name != "alone" else -1)
            _mark(in_flight)
        print(f"{name}: exit {code} in {row['seconds']} s", flush=True)
        return code == 0 and code_hash() == before

    ok = len(numbers) < 2 or run("alone", "scripts/gate_alone.py")
    order = sorted(numbers, key=lambda n: (EARLY.index(n) if n in EARLY else len(EARLY), n))
    with ThreadPoolExecutor(MOST) as pool:
        done = list(pool.map(lambda n: run(f"phase{n}", f"scripts/gate_phase{n}.py"), order))
    return 0 if ok and all(done) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
