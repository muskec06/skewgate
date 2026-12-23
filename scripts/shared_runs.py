#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Runs that several gates share, made once per code hash (D-174).

Tier 3 on the reference board, cold (about 8 minutes): gate 18 always makes its own first run (empty
cache), gate 19 always makes one more with --no-cache and compares the two, gate 20 reads the second.
A gate takes another gate's run only when it was made on the current code (run_gates.code_hash), with
the same downloaded files under boards/, the same openEMS and kicad-cli; else it makes the run itself,
so each gate still works alone.

Tier 2 on every board (`tier2`): gates 29 and later judge the same findings; the first makes the runs.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import time
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from run_gates import code_hash

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "boards" / "artix-dc-scm"
OUT = ROOT / "out" / "shared-runs"


def state() -> dict[str, Any]:
    """What a stored run depends on: the code hash, and what the hash leaves out."""
    tools: dict[str, Any] = {}
    for name in ("openEMS", "kicad-cli"):
        path = shutil.which(name)
        tools[name] = [path, Path(path).resolve().stat().st_mtime_ns] if path else None
    files = sorted(p for p in (ROOT / "boards").glob("*/*") if p.is_file() and p.suffix not in (".kicad_prl", ".lck"))
    boards = {str(p.relative_to(ROOT)): [p.stat().st_size, p.stat().st_mtime_ns] for p in files}
    return {"code": code_hash(), "tools": tools, "boards": boards}


def run(name: str, *extra: str) -> dict[str, Any]:
    """Make cold run `name` now: exit code, seconds, stdout, and its folder in "out"."""
    out = OUT / name
    shutil.rmtree(out, ignore_errors=True)  # the T3 cache lives in the output folder
    cmd = ["uv", "run", "skewgate", "check", str(BOARD / "artix-dc-scm.kicad_pcb"), "--tier", "3"]
    cmd += ["--constraints", str(BOARD / "constraints.yaml"), "--out", str(out), *extra]
    OUT.mkdir(parents=True, exist_ok=True)
    before = state()
    start = time.perf_counter()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    row: dict[str, Any] = {"exit": proc.returncode, "seconds": round(time.perf_counter() - start, 1)}
    row |= {"stdout": proc.stdout, "out": str(out), "findings": (out / "findings.json").read_text(encoding="utf-8")}
    if state() == before:
        (OUT / f"{name}.json").write_text(json.dumps(row | {"state": before}) + "\n", encoding="utf-8")
    return row


def stored(name: str) -> dict[str, Any] | None:
    """Run `name` when it was made on the current code and tools."""
    path = OUT / f"{name}.json"
    if not path.is_file():
        return None
    row = json.loads(path.read_text(encoding="utf-8"))
    return row if row["state"] == state() else None


def tier2(make: Callable[[str, Path], dict[str, Any]], names: Iterable[str]) -> dict[str, dict[str, Any]]:
    """findings.json of each board from `make(name, out folder)`, or from an earlier gate on this code."""
    stamp = OUT / "tier2.json"
    now = state() | {"names": sorted(names)}
    if stamp.is_file() and json.loads(stamp.read_text(encoding="utf-8")) == now:
        return {n: json.loads((OUT / f"t2-{n}" / "findings.json").read_text(encoding="utf-8")) for n in now["names"]}
    OUT.mkdir(parents=True, exist_ok=True)
    stamp.unlink(missing_ok=True)
    with ThreadPoolExecutor(3) as pool:
        futures = {n: pool.submit(make, n, OUT / f"t2-{n}") for n in now["names"]}
    runs = {n: f.result() for n, f in futures.items()}
    if all(r.get("checks") for r in runs.values()) and state() | {"names": now["names"]} == now:
        stamp.write_text(json.dumps(now) + "\n", encoding="utf-8")
    return runs


def solved[T](kind: str, items: list[T], solve: Callable[[list[T]], Iterable[Any]]) -> list[Any]:
    """`solve` of the items no earlier gate solved on this code, with the stored results of the others.

    Results are stored as JSON under the hash of the item's repr; `solve` gives one result per item.
    """
    path = OUT / f"{kind}.json"
    now = state()
    kept: dict[str, Any] = {}
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        kept = data["results"] if data["state"] == now else {}
    keys = [hashlib.sha256(repr(x).encode()).hexdigest() for x in items]
    new = {k: x for k, x in zip(keys, items, strict=True) if k not in kept}
    kept |= dict(zip(new, solve(list(new.values())), strict=True)) if new else {}
    if state() == now:
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"state": now, "results": kept}) + "\n", encoding="utf-8")
    return [kept[k] for k in keys]


def normalised(text: str) -> str:
    """findings.json without times and cache counts."""
    text = re.sub(r'"seconds": [0-9.eE+-]+', '"seconds": 0', text)
    return re.sub(r"; \d+ from cache", "", text)
