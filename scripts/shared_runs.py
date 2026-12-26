#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Runs that several gates share, made once per code hash (D-174).

Tier 3 on the reference board, cold (about 8 minutes): gate 18 always makes its own first run (empty
cache), gate 19 always makes one more with --no-cache and compares the two, gate 20 reads the second.
A gate takes another gate's run only when it was made on the current code (run_gates.code_hash), with
the same downloaded files under boards/, the same openEMS and kicad-cli; else it makes the run itself,
so each gate still works alone.

Tier 2 on a board with its own constraints.yaml (`board_tier2`): gates 23 to 26, 28, 29 and later judge the
same findings; the first that needs a board makes its run.

Times against a limit (`timed`): one measurement for all gates.
"""

from __future__ import annotations

import ast
import fcntl
import functools
import hashlib
import json
import multiprocessing
import re
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from importlib.metadata import version
from pathlib import Path
from typing import Any

from run_gates import code_hash, waiting

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "boards" / "artix-dc-scm"
OUT = ROOT / "out" / "shared-runs"


@contextmanager
def _alone(path: Path) -> Iterator[None]:
    """Holds the lock `path`. While another gate has it, this one gives its place to the next
    (run_gates.waiting), unless it asks from another thread or is a worker process of a gate."""
    with path.open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            own = threading.current_thread() is threading.main_thread() and multiprocessing.parent_process() is None
            with waiting() if own else nullcontext():
                fcntl.flock(lock, fcntl.LOCK_EX)
        yield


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


def cold(name: str, *extra: str) -> dict[str, Any]:
    """Run `name` from an earlier gate on this code, or made now; gates that run side by side wait for one another."""
    OUT.mkdir(parents=True, exist_ok=True)
    with _alone(OUT / f"{name}.lock"):
        return stored(name) or run(name, *extra)


def board_tier2(name: str) -> tuple[int, dict[str, Any]]:
    """(exit code, findings.json) of `skewgate check --tier 2` on boards/<name> with its constraints.yaml,
    from an earlier gate on this code or made now. Gates that run side by side wait for one another here."""
    OUT.mkdir(parents=True, exist_ok=True)
    folder, stamp = ROOT / "boards" / name, OUT / f"t2-{name}.json"
    out = OUT / f"t2-{name}"
    path = out / "findings.json"
    with _alone(OUT / f"t2-{name}.lock"):
        now = state()
        row: dict[str, Any] = json.loads(stamp.read_text(encoding="utf-8")) if stamp.is_file() else {}
        if row.get("state") != now or not path.is_file():
            stamp.unlink(missing_ok=True)
            path.unlink(missing_ok=True)  # never judge an earlier run
            (board,) = folder.glob("*.kicad_pcb")
            cmd = ["uv", "run", "skewgate", "check", str(board), "--tier", "2", "--out", str(out)]
            cmd += ["--constraints", str(folder / "constraints.yaml")]
            row = {"exit": subprocess.run(cmd, cwd=ROOT, capture_output=True).returncode, "state": now}
            if path.is_file() and state() == now:
                stamp.write_text(json.dumps(row) + "\n", encoding="utf-8")
        return row["exit"], json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def tier2(names: Iterable[str]) -> dict[str, dict[str, Any]]:
    """findings.json of `board_tier2` for each board."""
    # the largest board first, so that its long DRC does not run by itself at the end
    wanted = sorted(names, key=lambda n: (-sum(p.stat().st_size for p in (ROOT / "boards" / n).glob("*.kicad_pcb")), n))
    with ThreadPoolExecutor(3) as pool:
        runs = {n: data for n, (_, data) in zip(wanted, pool.map(board_tier2, wanted), strict=True)}
    return {n: runs[n] for n in sorted(runs)}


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


def timed(name: str, limit_s: float, measure: Callable[[], float]) -> list[float]:
    """Seconds of `measure`, taken once per code by the first gate that asks, which must run alone. A value over the
    limit is measured again, at most twice, as other work on the machine can cause it; all values are kept."""
    path = OUT / f"timed-{name}.json"
    now = state()
    if path.is_file() and (row := json.loads(path.read_text(encoding="utf-8")))["state"] == now:
        return row["seconds"]
    values: list[float] = []
    while not values or (values[-1] >= limit_s and len(values) < 3):
        values.append(round(measure(), 1))
    if state() == now:
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"state": now, "seconds": values}) + "\n", encoding="utf-8")
    return values


def normalised(text: str) -> str:
    """findings.json without times, cache counts and the number of worker processes (none when all is cached)."""
    text = re.sub(r'"seconds": [0-9.eE+-]+', '"seconds": 0', text)
    return re.sub(r"; \d+ (from cache|worker processes)", "", text)


def within[T](limit_s: float, work: Callable[[], T]) -> tuple[T, list[float]]:
    """Result of `work` and its seconds; over the limit it is done again, at most twice, as other work on the machine
    can cause it (phase-48/03). The last value counts, all are kept."""
    values: list[float] = []
    while True:
        start = time.perf_counter()
        result = work()
        values.append(round(time.perf_counter() - start, 1))
        if values[-1] < limit_s or len(values) == 3:
            return result, values


def _tests_hash() -> str:
    """Hash of every file under tests/ and scripts/: what a test result depends on besides `state`."""
    h = hashlib.sha256()
    for path in sorted(p for d in ("tests", "scripts") for p in (ROOT / d).rglob("*") if p.is_file()):
        if "__pycache__" not in path.parts and not path.name.startswith("~"):  # KiCad's lock files come and go
            h.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes() + b"\0")
    return h.hexdigest()


def _test_file(name: str, options: tuple[str, ...]) -> dict[str, Any]:
    """Exit code, counts and seconds of pytest on one file, from an earlier gate on this code and these tests or made
    now. Only passes are kept; gates that run side by side wait for one another here."""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"pytest-{Path(name).stem}{'-'.join(('', *options)).replace('--', '-')}.json"
    with _alone(path.with_suffix(".lock")):
        now = state() | {"tests": _tests_hash()}
        if path.is_file() and (row := json.loads(path.read_text(encoding="utf-8")))["state"] == now:
            return row
        cmd = [sys.executable, "-m", "pytest", "-q", *options, name]
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
        last = (proc.stdout.strip().splitlines() or [""])[-1]
        counts = {word: int(n) for n, word in re.findall(r"(\d+) (passed|failed|skipped|errors?|deselected)", last)}
        row = {"exit": proc.returncode, "counts": counts, "last": last, "state": now}
        if proc.returncode in (0, 5) and state() | {"tests": _tests_hash()} == now:
            path.write_text(json.dumps(row) + "\n", encoding="utf-8")
        return row


def _imported(path: Path) -> set[str]:
    """Modules of skewgate that a file names in its imports. Names taken from a package count as the package."""
    out: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            out |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module, f"{path}: relative import"
            subs = {f"{node.module}.{a.name}" for a in node.names}
            found = {s for s in subs if s.startswith("skewgate.") and _file(s)}
            out |= found | ({node.module} if found != subs else set())
    return {m for m in out if m.split(".")[0] == "skewgate"}


def _file(module: str) -> Path | None:
    base = ROOT.joinpath(*module.split("."))
    return next((p for p in (base.with_suffix(".py"), base / "__init__.py") if p.is_file()), None)


def sources(modules: Iterable[str]) -> list[Path]:
    """Files of skewgate that the modules use: theirs, those that they import, also indirectly, and the __init__.py of
    each package above them. What such an __init__.py imports only for others does not count (D-289)."""
    files: set[Path] = set()
    todo, seen = list(modules), set[str]()
    while todo:
        if (name := todo.pop()) in seen:
            continue
        seen.add(name)
        path = _file(name)
        assert path, name
        above = name.split(".")[:-1]
        files |= {path, *(ROOT.joinpath(*above[: k + 1], "__init__.py") for k in range(len(above)))}
        todo += _imported(path)
    return sorted(files)


def source_state(modules: tuple[str, ...], *more: Path) -> dict[str, Any]:
    """What a result depends on that needs nothing but these modules: their `sources`, the files `more`, the versions of
    Python and numpy, and openEMS (D-275)."""
    h = hashlib.sha256()
    for path in [*sources(modules), *more]:
        h.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes() + b"\0")
    # numpy itself is not imported here: skewgate has to set its number of threads first (skewgate/__init__.py)
    versions = f"{sys.version}|{version('numpy')}"
    return {"source": h.hexdigest(), "versions": versions, "openEMS": state()["tools"]["openEMS"]}


def project_state() -> dict[str, Any]:
    """`state` and every file of the project but the gates' own results: for parts that read documents, the changelog or
    pyproject.toml too."""
    cmd = ["git", "ls-files", "-co", "--exclude-standard", "-z", "--", ".", ":!evals"]
    names = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\0")
    h = hashlib.sha256()
    for path in (ROOT / n for n in sorted(names) if n and not Path(n).name.startswith("~")):
        if path.is_file():
            h.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes() + b"\0")
    return state() | {"project": h.hexdigest()}


def once[**P](
    name: str, key: Callable[[], dict[str, Any]] | None = None
) -> Callable[[Callable[P, dict[str, object]]], Callable[P, dict[str, object]]]:
    """A gate part that later gates repeat runs once per code, tests and scripts, as a test file does. Only passes are
    kept; gates that run side by side wait for one another here. Arguments (the boards, already loaded) must be the same
    in every gate: they are not part of the key. `key` replaces the state of all code by what the part depends on."""

    def current() -> dict[str, Any]:
        return key() if key else state() | {"tests": _tests_hash()}

    def wrap(work: Callable[P, dict[str, object]]) -> Callable[P, dict[str, object]]:
        @functools.wraps(work)
        def part(*args: P.args, **kwargs: P.kwargs) -> dict[str, object]:
            OUT.mkdir(parents=True, exist_ok=True)
            path = OUT / f"part-{name}.json"
            with _alone(path.with_suffix(".lock")):
                now = current()
                if path.is_file() and (row := json.loads(path.read_text(encoding="utf-8")))["state"] == now:
                    return row["result"]
                result = work(*args, **kwargs)
                if result["pass"] and current() == now:
                    path.write_text(json.dumps({"state": now, "result": result}) + "\n", encoding="utf-8")
                return result

        return part

    return wrap


@once("reader-equivalence")
def reader_equivalence() -> dict[str, object]:
    """tests/test_reader_equivalence.py: seconds and outcome by board, for gates 35 and 12."""
    start = time.perf_counter()
    cmd = [sys.executable, "-m", "pytest", "-v", "--color=no", "tests/test_reader_equivalence.py"]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
    seconds = round(time.perf_counter() - start, 1)
    boards = dict(re.findall(r"::test_readers_agree\[(\S+?)\] (\w+)", proc.stdout))
    last = (proc.stdout.strip().splitlines() or [""])[-1].strip("= ")
    ok = proc.returncode == 0 and bool(boards) and set(boards.values()) == {"PASSED"}
    return {"pytest": last, "seconds": seconds, "boards": boards, "pass": ok}


def side_by_side(**parts: Callable[[], dict[str, object]]) -> dict[str, object]:
    """Results by name of gate parts that measure no time, each in a thread."""
    with ThreadPoolExecutor(max(len(parts), 1)) as pool:
        futures = {name: pool.submit(work) for name, work in parts.items()}
        return {name: f.result() for name, f in futures.items()}


def pytest_files(*args: str) -> tuple[int, str]:
    """(exit code, summary line) of pytest on test files (with `-m marker` before them), each file once per code: phase
    gates name the same files again (phase-47/04). Exit 5 (nothing collected) only counts when all files gave it."""
    files = [a for a in args if a.startswith("tests/")]
    options = tuple(a for a in args if not a.startswith("tests/"))
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(lambda f: _test_file(f, options), files))
    total: dict[str, int] = {}
    for row in rows:
        for word, n in row["counts"].items():
            total[word] = total.get(word, 0) + n
    codes = [r["exit"] for r in rows]
    bad = next((c for c in codes if c not in (0, 5)), 0)
    code = bad or (0 if rows and total.get("passed") else 5)
    return code, ", ".join(f"{n} {word}" for word, n in total.items()) + f" in {len(files)} files"
