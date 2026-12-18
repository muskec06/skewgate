# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Compare a run with a triage file (`--baseline`, phase-14/03, D-086); start and update one
(`skewgate triage init/update`, phase-15/02, D-090).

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
        raw = keys["verdict"]
        verdict = str(raw).lower() if isinstance(raw, bool) else str(raw)  # unquoted YAML true/false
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


HEADER = (
    "# Triage file for `skewgate check --baseline` (D-086).\n"
    "# Set each verdict: true (real finding by the rule) | false (false alarm) | undecided,\n"
    "# and say why in reason (measured value, limit, what was looked at).\n"
)


def _rows(data: Any) -> list[dict[str, Any]]:
    rows = cast(dict[str, Any], data).get("findings") if isinstance(data, dict) else None
    return [cast(dict[str, Any], r) for r in cast(list[Any], rows)] if isinstance(rows, list) else []


def run_keys(findings: Iterable[tuple[str, str]]) -> list[tuple[str, str]]:
    """(rule, subject) keys of a run in report order, once each, kicad.* left out (D-071)."""
    seen: dict[tuple[str, str], None] = {}
    for rule, subject in findings:
        if not rule.startswith("kicad."):
            seen.setdefault((rule, subject), None)
    return list(seen)


def dump_triage(board: str, rows: list[dict[str, Any]]) -> str:
    data = {"board": board, "findings": rows}
    # the stubs type `width` as partly unknown
    body: str = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100)  # pyright: ignore[reportUnknownMemberType]
    return HEADER + body


def init_triage(board: str, findings: Iterable[tuple[str, str]]) -> str:
    """A triage file with every finding of a run as an `undecided` row and an empty reason."""
    rows = [{"rule": r, "subject": s, "verdict": "undecided", "reason": ""} for r, s in run_keys(findings)]
    return dump_triage(board, rows)


def update_triage(path: Path, findings: Iterable[tuple[str, str]]) -> tuple[str, list[str], list[str]]:
    """(new text, added keys, keys no longer reported): existing rows and verdicts are kept in their
    order, new findings are appended as `undecided`; rows the run no longer reports stay (a true
    row among them is a `missed` problem for --baseline)."""
    load_triage(path)  # validates the file
    data: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    rows = _rows(data)
    board = str(cast(dict[str, Any], data).get("board", ""))
    have = {(str(r["rule"]), str(r["subject"])) for r in rows}
    keys = run_keys(findings)
    added = [k for k in keys if k not in have]
    rows += [{"rule": r, "subject": s, "verdict": "undecided", "reason": ""} for r, s in added]
    gone = sorted(k for k in have if k not in set(keys) and not k[0].startswith("kicad."))
    return dump_triage(board, rows), [f"{r} {s}" for r, s in added], [f"{r} {s}" for r, s in gone]
