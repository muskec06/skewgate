# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Does KiCad read a .kicad_dru? kicad-cli ignores a file with a syntax error without a message, so its exit
code proves nothing (D-162). A probe rule that every routed net breaks goes at the end of the file."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PROBE = '\n(rule "skewgate probe"\n  (constraint length (max 0.001mm))\n  (condition "A.NetName == \'*\'"))\n'


def drc_reads_rules(board: Path, rules: Path) -> bool:
    """Appends the probe to `rules` (next to `board`, same stem) and runs KiCad's DRC."""
    exe = shutil.which("kicad-cli")
    assert exe is not None and rules == board.with_suffix(".kicad_dru")
    text = rules.read_text()
    version = subprocess.run([exe, "version"], capture_output=True, text=True, timeout=60, check=True).stdout.strip()
    if int(version.split(".")[0]) < 10 and re.search(r"^\s+\(constraint .*\dps\)", text, re.M):
        pytest.skip(f"KiCad {version} drops a rules file with limits in ps (KiCad 10 units)")
    rules.write_text(text + PROBE)
    out = board.with_name("drc.json")
    proc = subprocess.run(
        [exe, "pcb", "drc", "--format", "json", "--output", str(out), str(board)],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert proc.returncode in (0, 5), proc.stderr[-500:]
    return any("skewgate probe" in v["description"] for v in json.loads(out.read_text())["violations"])
