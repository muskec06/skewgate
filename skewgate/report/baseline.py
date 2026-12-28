# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Compare a run with a triage file (`--baseline`, phase-14/03, D-086); start and update one
(`skewgate triage init/update`, phase-15/02, D-090).

A triage file is YAML with a `findings` list; each row has `rule`, `subject`, `verdict`
(true | false | undecided) and a `reason` (docs/triage/*.yaml). A finding is keyed by
(rule id, subject). Problems: a finding triaged false, a finding not in the file (untriaged)
and a row triaged true that the run did not report (missed). KiCad DRC findings (kicad.*) are
skipped (D-071), so the result is the same with or without kicad-cli.

Rows that no longer apply (a changed limit, a fixed board) move to the list `retired`, with the reason
in the key `retired` (D-194). They are not compared; a finding that comes back is untriaged until
`triage update` puts its row back as undecided.
"""

from __future__ import annotations

import re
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


_SHEET = re.compile(r"(?<![^\s,])/(?:[^/\s]+/)+")


def other_sheet(gone: Iterable[tuple[str, str]], added: Iterable[tuple[str, str]]) -> dict[tuple[str, str], str]:
    """(rule, new subject) -> old subject of findings that differ in the sheet of their nets alone, as when a
    net gets its name from another sheet of the schematic: /FPGA/DDR3_DQ0, once /SDRAM/DDR3_DQ0. One
    candidate each way (D-311)."""
    tables: list[dict[tuple[str, str], set[str]]] = [{}, {}]
    for keys, table in zip((gone, added), tables, strict=True):
        for rule, subject in keys:
            table.setdefault((rule, _SHEET.sub("/", subject)), set()).add(subject)
    old, new = tables
    return {
        (k[0], next(iter(new[k]))): next(iter(old[k]))
        for k in sorted(old.keys() & new.keys())
        if len(old[k]) == len(new[k]) == 1
    }


def follow(triage: dict[tuple[str, str], str], findings: Iterable[tuple[str, str]]) -> dict[tuple[str, str], str]:
    """The verdicts under the names that the run gives nets whose sheet changed."""
    rows = {*findings}
    moved = {
        (rule, old): (rule, new) for (rule, new), old in other_sheet(triage.keys() - rows, rows - triage.keys()).items()
    }
    return {moved.get(k, k): v for k, v in triage.items()}


def compare(findings: Iterable[tuple[str, str]], triage: dict[tuple[str, str], str]) -> BaselineResult:
    """Verdict counts and problems for (rule id, subject) keys of a run, in a fixed order."""
    counts: Counter[str] = Counter()
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    rows = [k for k in findings if not k[0].startswith("kicad.")]
    triage = follow(triage, rows)
    for rule, subject in rows:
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


def dump_triage(board: str, rows: list[dict[str, Any]], more: dict[str, Any] | None = None, head: str = HEADER) -> str:
    data = {"board": board, "findings": rows, **(more or {})}
    # one line per value, so a diff of the file shows the moved rows only; the stubs type `width` as partly unknown
    body: str = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=10**6)  # pyright: ignore[reportUnknownMemberType]
    return head + body


def init_triage(board: str, findings: Iterable[tuple[str, str]]) -> str:
    """A triage file with every finding of a run as an `undecided` row and an empty reason."""
    rows = [{"rule": r, "subject": s, "verdict": "undecided", "reason": ""} for r, s in run_keys(findings)]
    return dump_triage(board, rows)


@dataclass
class _File:
    """A triage file taken apart; `text` puts it together with its own leading comments and other keys."""

    board: str
    rows: list[dict[str, Any]]
    retired: list[dict[str, Any]]
    more: dict[str, Any]
    head: str

    @classmethod
    def read(cls, path: Path) -> _File:
        load_triage(path)  # validates the rows
        source = path.read_text(encoding="utf-8")
        data = cast(dict[str, Any], yaml.safe_load(source))
        raw: Any = data.get("retired") or []
        if not isinstance(raw, list) or not all(isinstance(r, dict) for r in cast(list[Any], raw)):
            raise BaselineError(f"{path}: `retired` is not a list of rows")
        retired = cast(list[dict[str, Any]], raw)
        if not all({"rule", "subject"} <= r.keys() for r in retired):
            raise BaselineError(f"{path}: every retired row needs rule and subject")
        lines = source.splitlines(keepends=True)
        head = "".join(lines[: next((i for i, x in enumerate(lines) if not x.startswith("#")), 0)])
        more = {k: v for k, v in data.items() if k not in ("board", "findings", "retired")}
        return cls(str(data.get("board", "")), _rows(data), retired, more, head or HEADER)

    def text(self) -> str:
        retired = {"retired": self.retired} if self.retired else {}
        return dump_triage(self.board, self.rows, self.more | retired, self.head)


def _key(row: dict[str, Any]) -> tuple[str, str]:
    return str(row["rule"]), str(row["subject"])


def _name(key: tuple[str, str]) -> str:
    return f"{key[0]} {key[1]}"


def renamed(gone: Iterable[tuple[str, str]], added: Iterable[tuple[str, str]]) -> list[tuple[str, str, str]]:
    """(rule, old subject, new subject) of rows that may be one finding under a new name: same rule, the same
    first name in the subject, and only one candidate each way. An offer for a person, never applied (D-194)."""
    old: dict[tuple[str, str], list[str]] = {}
    new: dict[tuple[str, str], list[str]] = {}
    for keys, table in ((gone, old), (added, new)):
        for rule, subject in keys:
            table.setdefault((rule, (subject.split() or [""])[0].rstrip(",:")), []).append(subject)
    return [(k[0], old[k][0], new[k][0]) for k in sorted(old) if len(old[k]) == 1 and len(new.get(k, [])) == 1]


@dataclass(frozen=True)
class TriageUpdate:
    text: str
    added: list[str]
    gone: list[str]
    back: list[str]  # retired rows the run reports again
    renamed: list[tuple[str, str, str]]  # an offer, not applied
    moved: int = 0  # rows under the name that their net has on another sheet now (D-311)


def update_triage(path: Path, findings: Iterable[tuple[str, str]]) -> TriageUpdate:
    """Existing rows and verdicts are kept in their order, new findings are appended as `undecided`; rows the
    run no longer reports stay (a true row among them is a `missed` problem for --baseline), under the new name
    when nothing but the sheet of its net changed. A retired row that is reported again returns as `undecided`
    with its earlier verdict in the reason."""
    file = _File.read(path)
    keys = run_keys(findings)
    had = {_key(r) for r in file.rows}
    moved = {(rule, old): new for (rule, new), old in other_sheet(had - {*keys}, {*keys} - had).items()}
    for r in file.rows:
        r["subject"] = moved.get(_key(r), r["subject"])
    have = {_key(r) for r in file.rows}
    added = [k for k in keys if k not in have]
    earlier = {_key(r): r for r in file.retired}
    back = [k for k in added if k in earlier]
    for rule, subject in added:
        was = earlier.get((rule, subject))
        reason = f"back after it was retired ({was.get('retired')}); was {was.get('verdict')}: " if was else ""
        reason += str(was.get("reason", "")) if was else ""
        file.rows.append({"rule": rule, "subject": subject, "verdict": "undecided", "reason": reason})
    file.retired = [r for r in file.retired if _key(r) not in back]
    gone = sorted(k for k in have if k not in set(keys) and not k[0].startswith("kicad."))
    new = [k for k in added if k not in back]
    return TriageUpdate(
        file.text(), [*map(_name, new)], [*map(_name, gone)], [*map(_name, back)], renamed(gone, new), len(moved)
    )


def retire_triage(
    path: Path, findings: Iterable[tuple[str, str]], reason: str, rule: str | None = None
) -> tuple[str, list[str]]:
    """(new text, retired keys): rows the run no longer reports (of one rule when given) move to `retired`."""
    if not reason.strip():
        raise BaselineError("retiring rows needs a reason")
    file = _File.read(path)
    keys = set(run_keys(findings))
    moved = [
        r
        for r in file.rows
        if _key(r) not in keys and not _key(r)[0].startswith("kicad.") and rule in (None, _key(r)[0])
    ]
    names = {_key(r) for r in moved}
    file.rows = [r for r in file.rows if _key(r) not in names]
    file.retired += [r | {"retired": reason.strip()} for r in moved]
    return file.text(), [_name(_key(r)) for r in moved]


def rename_triage(path: Path, rule: str, old: str, new: str) -> str:
    """The row (rule, old) under the subject `new` with its verdict; an undecided row `new` that `triage update`
    appended is replaced, one with a verdict of its own is an error."""
    file = _File.read(path)
    rows = {_key(r): r for r in file.rows}
    if (rule, old) not in rows:
        raise BaselineError(f"{path}: no row {rule} {old}")
    there = rows.get((rule, new))
    if there is not None and (old == new or str(there["verdict"]) != "undecided" or there.get("reason")):
        raise BaselineError(f"{path}: {rule} {new} already has a row of its own")
    rows[(rule, old)]["subject"] = new
    file.rows = [r for r in file.rows if r is not there]
    return file.text()
