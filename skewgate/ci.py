# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Entry point of the GitHub Action (action.yml): run the checks, write the job summary.

`python -m skewgate.ci --board B [--constraints C] [--tier N] [--out DIR] [--fail-on errors|never]
[--baseline triage.yaml] [--previous old/findings.json | --base-ref REF] [--fail-on-missing true|false]
[--require "t1.skew t2.impedance"]`
Writes out/findings.json, out/summary.txt, out/report.html and, when GITHUB_STEP_SUMMARY is
set, appends the text summary to it. Exit code: the report's (0/1/2) with fail-on "errors";
with "never" only 2 (could not run) fails the job. With a baseline the job fails (1) on a
finding triaged false, an untriaged finding or a missed true row (D-086), whatever fail-on says.
report.html shows the verdicts and, with --previous, which findings are new or changed (D-099).
--base-ref runs the same board and tier on another commit (a pull request's base) in a temporary
git worktree and uses that run as --previous; the summary then ends with `skewgate diff` lines
(D-102). A base run that cannot be made is a note in the summary, never a failure.
--fail-on-missing and --require fail the job with 3 where it would pass though the run has a gap: a MISSING line, or a
required check that did not run (D-316); fail-on "never" does not hide that.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from skewgate.board import BoardFormatError
from skewgate.constraints import ConstraintsError
from skewgate.pipeline import run_pipeline
from skewgate.report import summary, write_report
from skewgate.report.baseline import BaselineError, compare, load_triage
from skewgate.report.complete import unknown_checks, verdict
from skewgate.report.diff import diff_reports, lines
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
    note: str | None = None,
    fail_on_missing: bool = False,
    required: Sequence[str] = (),
) -> int:
    try:
        if wrong := unknown_checks(required):
            raise ValueError(wrong)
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
        if earlier is not None:
            text += "\n" + "\n".join(["diff against the earlier run:", *lines(diff_reports(earlier, report))])
        code = report.exit_code()
        if triage is not None:
            result = compare(((f.rule_id, f.subject) for f in report.findings), triage)
            text += "\n" + result.text()
            code = 0 if result.ok else 1
        elif fail_on == "never" and code == 1:
            code = 0
        code, why = verdict(report, code, fail_on_missing, required)
        text = "\n".join([text, *why])
    if note is not None:
        text += "\n" + note
    return _finish(text, board, step_summary, code)


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)


def base_run(board: Path, constraints: Path | None, tier: int, ref: str, out: Path) -> tuple[Path | None, str]:
    """Run board and tier as they are on commit `ref` (temporary git worktree); write its
    findings.json under `out`. Returns (findings.json or None, note for the summary)."""
    top = _git(board.resolve().parent, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        return None, "base run skipped: the board is not in a git repository"
    repo = Path(top.stdout.strip())
    commit = f"{ref}^{{commit}}"
    if _git(repo, "rev-parse", "--verify", "--quiet", commit).returncode != 0:
        _git(repo, "fetch", "--quiet", "--depth=1", "origin", ref)
    sha = _git(repo, "rev-parse", "--verify", "--quiet", commit)
    if sha.returncode != 0:
        return None, f"base run skipped: commit {ref} not found"
    try:
        rel_board = board.resolve().relative_to(repo)
        rel_cons = constraints.resolve().relative_to(repo) if constraints is not None else None
    except ValueError:
        return None, "base run skipped: board or constraints outside the repository"
    with tempfile.TemporaryDirectory(prefix="skewgate-base-") as tmp:
        tree = Path(tmp) / "tree"
        if _git(repo, "worktree", "add", "--quiet", "--detach", str(tree), sha.stdout.strip()).returncode != 0:
            return None, f"base run skipped: no worktree for {ref}"
        try:
            base_board = tree / rel_board
            if not base_board.is_file():
                return None, f"base run skipped: {rel_board} does not exist at {ref}"
            base_cons = tree / rel_cons if rel_cons is not None and (tree / rel_cons).is_file() else None
            report = run_pipeline(base_board, tier, base_cons)
            path, _ = write_report(report, out)
        except (BoardFormatError, ConstraintsError, OSError) as exc:
            return None, f"base run skipped: {exc}"
        finally:
            _git(repo, "worktree", "remove", "--force", str(tree))
    return path, f"base run: {ref[:12]} ({len(report.findings)} findings)"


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
    ap.add_argument("--base-ref", default="")  # commit to run first and compare with (D-102)
    ap.add_argument("--fail-on-missing", choices=("true", "false"), default="false")
    ap.add_argument("--require", default="")  # check ids, separated by spaces or commas
    a = ap.parse_args(argv)
    env = os.environ.get("GITHUB_STEP_SUMMARY")
    constraints = Path(a.constraints) if a.constraints else None
    baseline = Path(a.baseline) if a.baseline else None
    previous = Path(a.previous) if a.previous else None
    note = None
    if a.base_ref and previous is None:
        previous, note = base_run(a.board, constraints, a.tier, a.base_ref, a.out / "base")
        print(note)
    step_summary = Path(env) if env else None
    asked = (a.fail_on_missing == "true", a.require.replace(",", " ").split())
    return run_ci(a.board, constraints, a.tier, a.out, a.fail_on, step_summary, baseline, previous, note, *asked)


if __name__ == "__main__":
    sys.exit(main())
