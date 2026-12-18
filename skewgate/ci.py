# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Entry point of the GitHub Action (action.yml): run the checks, write the job summary.

`python -m skewgate.ci --board B [--constraints C] [--tier N] [--out DIR] [--fail-on errors|never]
[--baseline triage.yaml] [--previous old/findings.json]`
Writes out/findings.json, out/summary.txt, out/report.html and, when GITHUB_STEP_SUMMARY is
set, appends the text summary to it. Exit code: the report's (0/1/2) with fail-on "errors";
with "never" only 2 (could not run) fails the job. With a baseline the job fails (1) on a
finding triaged false, an untriaged finding or a missed true row (D-086), whatever fail-on says.
report.html shows the verdicts and, with --previous, which findings are new or changed (D-099).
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
from skewgate.report.baseline import BaselineError, compare, load_triage
from skewgate.report.html import render_html
from skewgate.report.model import Report


def run_ci(
    board: Path,
    constraints: Path | None,
    tier: int,
    out: Path,
    fail_on: str,
    step_summary: Path | None,
    baseline: Path | None = None,
    previous: Path | None = None,
) -> int:
    try:
        triage = load_triage(baseline) if baseline is not None else None
        earlier = Report.model_validate_json(previous.read_text(encoding="utf-8")) if previous is not None else None
        report = run_pipeline(board, tier, constraints)
    except (BoardFormatError, ConstraintsError, BaselineError, OSError, ValueError) as exc:
        text = f"skewgate could not run: {exc}"
        code = 2
    else:
        write_report(report, out)
        (out / "report.html").write_text(render_html(report, triage, earlier), encoding="utf-8")
        text = summary(report)
        code = report.exit_code()
        if triage is not None:
            result = compare(((f.rule_id, f.subject) for f in report.findings), triage)
            text += "\n" + result.text()
            code = 0 if result.ok else 1
        elif fail_on == "never" and code == 1:
            code = 0
    return _finish(text, board, step_summary, code)


def _finish(text: str, board: Path, step_summary: Path | None, code: int) -> int:
    print(text)
    if step_summary is not None:
        with step_summary.open("a", encoding="utf-8") as fh:
            fh.write(f"## skewgate: {board.name}\n\n```\n{text}\n```\n\nFull report: artifact `skewgate-report`.\n")
    return code


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m skewgate.ci")
    ap.add_argument("--board", type=Path, required=True)
    ap.add_argument("--constraints", default="")  # "" from an empty Action input: none
    ap.add_argument("--tier", type=int, choices=(1, 2, 3), default=1)
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--fail-on", choices=("errors", "never"), default="errors")
    ap.add_argument("--baseline", default="")
    ap.add_argument("--previous", default="")  # findings.json of an earlier run, for report.html
    a = ap.parse_args(argv)
    env = os.environ.get("GITHUB_STEP_SUMMARY")
    constraints = Path(a.constraints) if a.constraints else None
    baseline = Path(a.baseline) if a.baseline else None
    previous = Path(a.previous) if a.previous else None
    return run_ci(a.board, constraints, a.tier, a.out, a.fail_on, Path(env) if env else None, baseline, previous)


if __name__ == "__main__":
    sys.exit(main())
