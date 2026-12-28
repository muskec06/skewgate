# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Compare two runs: findings that are new, gone, changed or the same (D-098).

Findings are matched by (rule id, subject, layer); when a key occurs more than once in a run
(e.g. several kicad.* items on one net), the n-th occurrence in report order pairs with the n-th.
A matched pair is "changed" when its severity differs or its measured value moved more than
CHANGE_FRACTION of the old value. The output order is deterministic.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial

from skewgate.report.baseline import other_sheet
from skewgate.report.model import Finding, Margin, Report
from skewgate.report.names import in_file_words
from skewgate.report.write import used

CHANGE_FRACTION = 0.01
CLOSER = 0.1

type Key = tuple[str, str, str]


def key(f: Finding) -> Key:
    return f.rule_id, f.subject, f.layer or ""


@dataclass
class FindingsDiff:
    old_board: str
    new_board: str
    old_names: Callable[[str], str] = str  # to the layer names of each file
    new_names: Callable[[str], str] = str
    new: list[Finding] = field(default_factory=lambda: list[Finding]())
    gone: list[Finding] = field(default_factory=lambda: list[Finding]())
    changed: list[tuple[Finding, Finding]] = field(default_factory=lambda: list[tuple[Finding, Finding]]())
    same: int = 0
    renamed: int = 0  # findings among `changed` and `same` whose net is on another sheet now (D-311)
    closer: list[tuple[Margin, Margin]] = field(default_factory=lambda: list[tuple[Margin, Margin]]())  # still kept

    def counts(self) -> dict[str, int]:
        return {"new": len(self.new), "gone": len(self.gone), "changed": len(self.changed), "same": self.same}


def _moved(old: Finding, new: Finding) -> bool:
    if old.severity != new.severity:
        return True
    a, b = old.measured, new.measured
    if a is None or b is None:
        return (a is None) != (b is None)
    return abs(b - a) > CHANGE_FRACTION * max(abs(a), 1e-12)


def _grouped(findings: tuple[Finding, ...]) -> dict[Key, list[Finding]]:
    out: dict[Key, list[Finding]] = defaultdict(list)
    for f in findings:
        out[key(f)].append(f)
    return out


def diff_reports(old: Report, new: Report) -> FindingsDiff:
    result = FindingsDiff(old.board, new.board, partial(in_file_words, old), partial(in_file_words, new))
    before, after = _grouped(old.findings), _grouped(new.findings)
    # one key text per finding: rule and layer, then the subject
    moved = other_sheet(
        [(f"{r}\0{la}", s) for r, s, la in before.keys() - after.keys()],
        [(f"{r}\0{la}", s) for r, s, la in after.keys() - before.keys()],
    )
    for (where, now), was in moved.items():
        rule, layer = where.split("\0")
        before[rule, now, layer] = before.pop((rule, was, layer))
        result.renamed += len(after[rule, now, layer])
    for k in sorted(before.keys() | after.keys()):
        olds, news = before.get(k, []), after.get(k, [])
        for o, n in zip(olds, news, strict=False):
            if _moved(o, n):
                result.changed.append((o, n))
            else:
                result.same += 1
        result.gone.extend(olds[len(news) :])
        result.new.extend(news[len(olds) :])
    had = {(m.rule_id, m.group): m for m in old.margins}
    pairs = [(o, m) for m in new.margins if (o := had.get((m.rule_id, m.group))) is not None]
    result.closer = [(o, m) for o, m in pairs if m.room >= 0 and _closer(o, m)]
    return result


def _closer(old: Margin, new: Margin) -> bool:
    """Lost more than CLOSER of the limit, or of the room it had in a window."""
    whole = old.limit if old.share is not None else old.room
    return old.limit == new.limit and old.room - new.room > CLOSER * abs(whole)


def _value(f: Finding) -> str:
    if f.measured is None:
        return f.severity.value
    unit = f" {f.unit}" if f.unit else ""
    limit = f" (limit {f.limit:g}{unit})" if f.limit is not None else ""
    return f"{f.measured:g}{unit}{limit}, {f.severity.value}"


def _name(f: Finding) -> str:
    layer = f" [{f.layer}]" if f.layer else ""
    return f"{f.rule_id} {f.subject}{layer}"


def lines(d: FindingsDiff) -> list[str]:
    """Plain text: one count line, then one line per new, gone and changed finding."""
    c = d.counts()
    out = [
        f"{d.old_board} -> {d.new_board}: {c['new']} new, {c['gone']} gone, {c['changed']} changed, {c['same']} same"
    ]
    if d.renamed:
        out.append(f"  matched though their nets have the name of another sheet: {d.renamed}")
    out += [f"  new: {d.new_names(_name(f))}: {_value(f)}" for f in d.new]
    out += [f"  gone: {d.old_names(_name(f))}: {_value(f)}" for f in d.gone]
    out += [f"  changed: {d.new_names(_name(n))}: {_value(o)} -> {_value(n)}" for o, n in d.changed]
    out += [f"  closer to its limit: {n.rule_id} {n.group}: {used(o)} -> {used(n)}" for o, n in d.closer]
    return out


def markdown(d: FindingsDiff) -> str:
    """A markdown section for a review comment."""
    c = d.counts()
    out = [
        f"### skewgate findings: {d.old_board} -> {d.new_board}",
        "",
        f"{c['new']} new, {c['gone']} gone, {c['changed']} changed, {c['same']} same",
    ]
    if d.renamed:
        out[-1] += f"; {d.renamed} of them matched though their nets have the name of another sheet"
    if d.new or d.gone or d.changed:
        out += ["", "| Change | Rule | Subject | Layer | Before | After |", "| --- | --- | --- | --- | --- | --- |"]
        out += [
            f"| new | {f.rule_id} | {d.new_names(f'{f.subject} | {f.layer or ""}')} | | {_value(f)} |" for f in d.new
        ]
        out += [
            f"| gone | {f.rule_id} | {d.old_names(f'{f.subject} | {f.layer or ""}')} | {_value(f)} | |" for f in d.gone
        ]
        out += [
            f"| changed | {n.rule_id} | {d.new_names(f'{n.subject} | {n.layer or ""}')} | {_value(o)} | {_value(n)} |"
            for o, n in d.changed
        ]
    if d.closer:
        out += ["", "| Closer to its limit | Group | Before | After |", "| --- | --- | --- | --- |"]
        out += [f"| {n.rule_id} | {n.group} | {used(o)} | {used(n)} |" for o, n in d.closer]
    return "\n".join(out) + "\n"
