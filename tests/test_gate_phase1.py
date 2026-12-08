# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""The phase-1 fixture expectations hold (same comparison as scripts/gate_phase1.py)."""

from pathlib import Path

import pytest

from skewgate.pipeline import run_pipeline
from tests.fixtures.boards import FIXTURES
from tests.fixtures.expected import CONSTRAINTS, TIER1


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_tier1_expectations(name: str, tmp_path: Path) -> None:
    path = FIXTURES[name]().write(tmp_path / f"{name}.kicad_pcb")
    report = run_pipeline(path, 1, CONSTRAINTS[name])
    assert not [r for r in report.checks if r.status == "failed"]
    got = sorted({(f.rule_id, f.subject) for f in report.findings if f.rule_id.startswith("t1.")})
    assert got == sorted(TIER1[name])
