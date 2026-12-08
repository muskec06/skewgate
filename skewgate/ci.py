# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Entry point of the GitHub Action (action.yml): run the checks, write the job summary.

`python -m skewgate.ci --board B [--constraints C] [--tier N] [--out DIR] [--fail-on errors|never]`
Writes out/findings.json, out/summary.txt, out/report.html and, when GITHUB_STEP_SUMMARY is
set, appends the text summary to it. Exit code: the report's (0/1/2) with fail-on "errors";
with "never" only 2 (could not run) fails the job.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from skewgate.board import BoardFormatError
from skewgate.constraints import ConstraintsError
from skewgate.pipeline import run_pipeline
from skewgate.report import summary, write_report
from skewgate.report.html import render_html


def run_ci(board: Path, constraints: Path | None, tier: int, out: Path, fail_on: str, step_summary: Path | None) -> int:
    try:
        report = run_pipeline(board, tier, constraints)
    except (BoardFormatError, ConstraintsError, OSError) as exc:
        text = f"skewgate could not run: {exc}"
        code = 2
    else:
        write_report(report, out)
        (out / "report.html").write_text(render_html(report), encoding="utf-8")
        text = summary(report)
        code = report.exit_code()
    print(text)
    if step_summary is not None:
        with step_summary.open("a", encoding="utf-8") as fh:
            fh.write(f"## skewgate: {board.name}\n\n```\n{text}\n```\n\nFull report: artifact `skewgate-report`.\n")
    if fail_on == "never" and code == 1:
        return 0
    return code


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m skewgate.ci")
    ap.add_argument("--board", type=Path, required=True)
    ap.add_argument("--constraints", type=Path, default=None)
    ap.add_argument("--tier", type=int, choices=(1, 2, 3), default=1)
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--fail-on", choices=("errors", "never"), default="errors")
    a = ap.parse_args(argv)
    env = os.environ.get("GITHUB_STEP_SUMMARY")
    constraints = a.constraints if a.constraints and str(a.constraints) else None
    return run_ci(a.board, constraints, a.tier, a.out, a.fail_on, Path(env) if env else None)


if __name__ == "__main__":
    sys.exit(main())
