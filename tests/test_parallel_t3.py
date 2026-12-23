# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""T3 own-solver sections in parallel processes give the same result in the same order (D-091)."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest
import yaml

from skewgate.board import load_board
from skewgate.checks.registry import CheckResult
from skewgate.checks.t3 import field_solve as fs
from skewgate.constraints import constraints_from_data
from skewgate.sim.openems import Microstrip, SimResult

HDI = Path(__file__).resolve().parent.parent / "boards" / "hdi-fixture"


def _run(workers: int) -> CheckResult:
    data = yaml.safe_load((HDI / "constraints.yaml").read_text())
    data["t3"] = {"max_sections": 5, "workers": workers}
    data["impedance"][0]["target"] = "100 ohm"  # the DQS0 pair (about 81 ohm) becomes a finding
    res = fs.field_solve(load_board(HDI / "hdi-fixture.kicad_pcb"), constraints_from_data(data))
    assert isinstance(res, CheckResult)
    return res


def test_one_and_two_workers_agree() -> None:
    one, two = _run(1), _run(2)
    assert one.findings and one.findings == two.findings
    assert one.note is not None and "worker" not in one.note
    assert two.note is not None and "2 worker processes" in two.note
    assert one.note == two.note.replace("; 2 worker processes", "")


def test_openems_runs_in_threads_when_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    from tests.test_t3_select import _board, _c

    def fake_run(ms: Microstrip, f_max: float, load_r: float, work: Path) -> SimResult:
        freqs = [f_max * k / 20 for k in range(1, 21)]
        return SimResult(freqs, [complex(ms.z0, 0)] * 20, 0.1)

    monkeypatch.setattr(fs, "find_openems", lambda: "openEMS")
    monkeypatch.setattr(fs, "run", fake_run)
    results = []
    for workers in (1, 2):
        data = _c()
        data["t3"] = {"max_sections": 5, "workers": workers, "openems": True}
        res = fs.field_solve(_board().build(), constraints_from_data(data))
        assert isinstance(res, CheckResult)
        results.append(res)
    assert results[0].findings == results[1].findings and [f.subject for f in results[1].findings] == [
        "B F.Cu 0.2 mm (se)"
    ]
    assert results[1].note is not None and "2 openEMS runs at a time" in results[1].note


def test_pool_is_closed_before_the_check_returns(monkeypatch: pytest.MonkeyPatch) -> None:
    """Left closing in the background, it could print "Bad file descriptor" when the program ends."""
    waits: list[bool] = []
    real = fs._pool  # pyright: ignore[reportPrivateUsage]

    def pool(workers: int) -> ProcessPoolExecutor:
        made = real(workers)
        shutdown = made.shutdown

        def spy(wait: bool = True, *, cancel_futures: bool = False) -> None:
            waits.append(wait)
            shutdown(wait=wait, cancel_futures=cancel_futures)

        monkeypatch.setattr(made, "shutdown", spy)
        return made

    monkeypatch.setattr(fs, "_pool", pool)
    _run(2)
    assert waits == [True]
