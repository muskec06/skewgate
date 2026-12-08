#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 0 gate: every fixture loads and flows through the (empty) runner.

Also measures load time and peak memory of a generated 5,000-segment board
and writes evals/phase0_gate.json. Exit 0 on pass, 1 on any failure.
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board import load_board  # noqa: E402
from skewgate.pipeline import run_pipeline  # noqa: E402
from skewgate.report import write_report  # noqa: E402
from tests.fixtures.boards import FIXTURES  # noqa: E402
from tests.fixtures.large import large_board  # noqa: E402


def main() -> int:
    result: dict[str, object] = {"gate": "phase0", "fixtures": {}}
    fixtures: dict[str, str] = {}
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for name in sorted(FIXTURES):
            try:
                builder = FIXTURES[name]()
                path = builder.write(tmp_path / f"{name}.kicad_pcb")
                if load_board(path).model_copy(update={"source": None}) != builder.build():
                    raise AssertionError("round trip differs")
                report = run_pipeline(path, 3)
                write_report(report, tmp_path / name)
                fixtures[name] = f"ok, exit {report.exit_code()}, {len(report.findings)} findings"
            except Exception as exc:
                fixtures[name] = f"FAIL {type(exc).__name__}: {exc}"
                ok = False
        result["fixtures"] = fixtures
        big = large_board(5000).write(tmp_path / "large.kicad_pcb")
        tracemalloc.start()
        start = time.perf_counter()
        board = load_board(big)
        seconds = time.perf_counter() - start
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        result["large_board"] = {
            "segments": len(board.segments),
            "file_kb": round(big.stat().st_size / 1024),
            "load_s": round(seconds, 3),
            "peak_mb": round(peak / 2**20, 1),
        }
    result["pass"] = ok
    out = ROOT / "evals" / "phase0_gate.json"
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for name, state in fixtures.items():
        print(f"{name}: {state}")
    print(f"large board: {result['large_board']}")
    print(f"gate phase0: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
