# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Did a run judge what its user counts on (phase-76/01, D-316)? A clean exit code says "no error found", which is also
true of a check that did not run. On request (`--fail-on-missing`, `--require`) such a run ends with exit code 3."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from skewgate.checks.registry import REGISTRY, load_builtin_checks
from skewgate.report.model import Report

INCOMPLETE = 3  # exit code: no error among what was judged, but not all was judged


def unknown_checks(required: Iterable[str]) -> str | None:
    """What is wrong with the names given to --require, or None."""
    load_builtin_checks()
    wrong = sorted(set(required) - set(REGISTRY))
    return f"--require: no check is called {', '.join(wrong)}; known: {', '.join(sorted(REGISTRY))}" if wrong else None


def gaps(report: Report, fail_on_missing: bool, required: Sequence[str]) -> list[str]:
    """One line per reason why the run does not count as complete, in a fixed order."""
    out = [f"missing input: {m.split(': ')[0]}" for m in report.missing_input] if fail_on_missing else []
    runs = {r.rule_id: r for r in report.checks}
    for rule in sorted(set(required)):
        run = runs.get(rule)
        if run is None:
            out.append(f"{rule} did not run: tier {REGISTRY[rule].tier} was not asked for")
        elif run.status != "ok":
            out.append(f"{rule} did not run: {run.status}, {run.reason}")
        elif rule == "t1.skew":  # it runs, and warns, when a group of the constraints meets no net of the board
            empty = sorted({f.subject for f in report.findings if f.rule_id == rule and f.measured is None})
            out += [f"{rule} measured nothing for group {name}" for name in empty]
    return out


def verdict(report: Report, code: int, fail_on_missing: bool, required: Sequence[str]) -> tuple[int, list[str]]:
    """The exit code, INCOMPLETE in place of 0 when there is a gap, and the lines that say why."""
    found = gaps(report, fail_on_missing, required)
    return code or (INCOMPLETE if found else 0), [f"INCOMPLETE: {g}" for g in found]
