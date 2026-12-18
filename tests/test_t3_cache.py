# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-18/02: T3 section results reused for unchanged sections (D-104); phase-19/02: watch, prune."""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.board import load_board
from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult
from skewgate.checks.t3.field_solve import field_solve
from skewgate.cli import app
from skewgate.constraints import load_constraints
from skewgate.constraints.model import Constraints
from skewgate.constraints.packs import resolve
from skewgate.eval.seed import via_stub as seed_via_stub
from skewgate.sim import cache
from skewgate.sim.select import select_sections
from skewgate.watch import watch

HDI = Path(__file__).resolve().parent.parent / "boards" / "hdi-fixture"


@pytest.fixture
def hdi() -> tuple[Board, Constraints]:
    board = load_board(HDI / "hdi-fixture.kicad_pcb")
    return board, resolve(load_constraints(HDI / "constraints.yaml"), board)[0]


@pytest.fixture
def cache_dir(tmp_path: Path) -> Iterator[Path]:
    cache.set_cache_dir(tmp_path / "cache")
    yield tmp_path / "cache"
    cache.set_cache_dir(None)


def _run(board: Board, constraints: Constraints) -> CheckResult:
    res = field_solve(board, constraints)
    assert isinstance(res, CheckResult)
    return res


def test_second_run_from_cache(hdi: tuple[Board, Constraints], cache_dir: Path) -> None:
    first = _run(*hdi)
    assert first.note is not None and "from cache" not in first.note
    assert len(list(cache_dir.glob("*.json"))) == 2
    second = _run(*hdi)
    assert second.note is not None and "2 from cache" in second.note
    assert second.findings == first.findings


def test_changed_section_is_solved_again(hdi: tuple[Board, Constraints], cache_dir: Path) -> None:
    board, constraints = hdi
    _run(board, constraints)
    pair = next(s for s in select_sections(board, constraints) if s.kind == "diff_impedance")
    nets = {n for n in pair.net.replace(" pair", "").split(" / ")} | {pair.net}
    segs = tuple(
        s.model_copy(update={"width": s.width + 0.02}) if any((s.net or "").startswith(n) for n in nets) else s
        for s in board.segments
    )
    res = _run(board.model_copy(update={"segments": segs}), constraints)
    assert res.note is not None and "1 from cache" in res.note  # the via-stub section only


def test_new_section_beside_cached(hdi: tuple[Board, Constraints], cache_dir: Path) -> None:
    board, constraints = hdi
    _run(board, constraints)
    (variant,) = seed_via_stub(board, constraints, set(), 1)
    res = _run(variant.board, constraints)
    assert res.note is not None and "3 section(s) solved" in res.note and "2 from cache" in res.note


def test_off_by_default_and_bad_file(hdi: tuple[Board, Constraints], tmp_path: Path) -> None:
    res = _run(*hdi)
    assert res.note is not None and "from cache" not in res.note
    cache.set_cache_dir(tmp_path)
    try:
        (tmp_path / "x.json").write_text("{not json")
        assert cache.load("x") is cache.MISS
        assert cache.load("missing") is cache.MISS
    finally:
        cache.set_cache_dir(None)


def test_cli_cache_and_no_cache(tmp_path: Path) -> None:
    args = ["check", str(HDI / "hdi-fixture.kicad_pcb"), "--tier", "3"]
    args += ["--constraints", str(HDI / "constraints.yaml"), "--out", str(tmp_path / "o")]
    runner = CliRunner()
    assert "from cache" not in runner.invoke(app, args).output
    assert "2 from cache" in runner.invoke(app, args).output
    assert "from cache" not in runner.invoke(app, [*args, "--no-cache"]).output
    assert cache.cache_dir() is None


def test_watch_second_run_from_cache(tmp_path: Path) -> None:
    """phase-19/02: watch reuses T3 sections like check and prints the field-solve note."""
    board = tmp_path / "hdi.kicad_pcb"
    board.write_bytes((HDI / "hdi-fixture.kicad_pcb").read_bytes())
    ticks = {"n": 0}

    def sleep(_: float) -> None:
        ticks["n"] += 1
        if ticks["n"] == 3:  # an unrelated save: same board, one more byte
            board.write_text(board.read_text() + "\n")

    out: list[str] = []
    watch(board, 3, HDI / "constraints.yaml", tmp_path / "o", 0.01, 2, out.append, sleep, use_cache=True)
    second = out[next(i for i, line in enumerate(out) if line.startswith("--- run 2")) :]
    assert any("field solve:" in line and "2 from cache" in line for line in second)
    assert cache.cache_dir() is None
    assert len(list((tmp_path / "o" / "cache" / "t3").glob("*.json"))) == 2


def test_prune_old_files_and_touch_on_hit(tmp_path: Path) -> None:
    cache.set_cache_dir(tmp_path)
    try:
        cache.store("old", None)
        cache.store("used", None)
        cache.store("fresh", None)
        day = 86400.0
        now = time.time()
        for name in ("old", "used"):
            os.utime(tmp_path / f"{name}.json", (now - 40 * day, now - 40 * day))
        assert cache.load("used") is None  # a hit: the file counts as used now
        assert cache.prune(now=now) == 1
        assert sorted(p.stem for p in tmp_path.glob("*.json")) == ["fresh", "used"]
        assert cache.prune(now=now + 31 * day) == 2
    finally:
        cache.set_cache_dir(None)
