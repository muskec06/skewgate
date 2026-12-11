# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Compare a run with a triage file (`--baseline`, phase-14/03, D-086).

A triage file is YAML with a `findings` list; each row has `rule`, `subject`, `verdict`
(true | false | undecided) and a `reason` (docs/triage/*.yaml). A finding is keyed by
(rule id, subject). Problems: a finding triaged false, a finding not in the file (untriaged)
and a row triaged true that the run did not report (missed). KiCad DRC findings (kicad.*) are
skipped (D-071), so the result is the same with or without kicad-cli.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import yaml

VERDICTS = ("true", "false", "undecided")


class BaselineError(ValueError):
    pass


@dataclass(frozen=True)
class BaselineResult:
    counts: Counter[str] = field(default_factory=Counter[str])
    problems: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.problems

    def text(self) -> str:
        summary = ", ".join(f"{k} {self.counts[k]}" for k in sorted(self.counts)) or "no findings"
        lines = [f"baseline: {summary}", *(f"  {p}" for p in self.problems)]
        lines.append("baseline: FAIL" if self.problems else "baseline: OK")
        return "\n".join(lines)


def load_triage(path: Path) -> dict[tuple[str, str], str]:
    """(rule, subject) -> verdict from a triage file."""
    try:
        data: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise BaselineError(f"{path}: {exc}") from exc
    rows = cast(dict[str, Any], data).get("findings") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise BaselineError(f"{path}: no `findings` list")
    out: dict[tuple[str, str], str] = {}
    for row in cast(list[Any], rows):
        keys = cast(dict[str, Any], row) if isinstance(row, dict) else {}
        if not {"rule", "subject", "verdict"} <= keys.keys():
            raise BaselineError(f"{path}: every row needs rule, subject and verdict")
        verdict = str(keys["verdict"])
        if verdict not in VERDICTS:
            raise BaselineError(f"{path}: verdict {verdict!r} is not one of {', '.join(VERDICTS)}")
        out[(str(keys["rule"]), str(keys["subject"]))] = verdict
    return out


def compare(findings: Iterable[tuple[str, str]], triage: dict[tuple[str, str], str]) -> BaselineResult:
    """Verdict counts and problems for (rule id, subject) keys of a run, in a fixed order."""
    counts: Counter[str] = Counter()
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    for rule, subject in findings:
        if rule.startswith("kicad."):
            continue
        seen.add((rule, subject))
        verdict = triage.get((rule, subject), "untriaged")
        counts[verdict] += 1
        if verdict in ("false", "untriaged"):
            problems.append(f"{verdict}: {rule} {subject}")
    for (rule, subject), verdict in sorted(triage.items()):
        if verdict == "true" and (rule, subject) not in seen:
            problems.append(f"missed: {rule} {subject}")
    return BaselineResult(counts, tuple(problems))
