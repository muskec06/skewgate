# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""openEMS runs side by side give the same result in the same order (D-091)."""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.checks.registry import CheckResult
from skewgate.checks.t3 import field_solve as fs
from skewgate.constraints import constraints_from_data
from skewgate.sim.openems import Microstrip, SimResult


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
