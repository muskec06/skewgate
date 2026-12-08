# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""KiCad itself accepts the files our fixture builder writes."""

import json
import subprocess
from pathlib import Path

import pytest

from tests.fixtures.boards import FIXTURES


@pytest.mark.kicad
def test_kicad_cli_drc_opens_fixture(tmp_path: Path) -> None:
    board = FIXTURES["bus_matched"]().write(tmp_path / "bus_matched.kicad_pcb")
    report = tmp_path / "drc.json"
    proc = subprocess.run(
        ["kicad-cli", "pcb", "drc", "--format", "json", "--output", str(report), str(board)],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert proc.returncode in (0, 5), proc.stderr[-500:]  # 5: violations found
    assert "violations" in json.loads(report.read_text())
