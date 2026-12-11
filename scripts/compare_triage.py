#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Compare a run's findings.json with a triage file (phase-13/03, used by CI).

Usage: python3 scripts/compare_triage.py out/findings.json docs/triage/hdi-fixture.yaml

Each finding is keyed by (rule id, subject) and looked up in the triage rows. Exit 1 when a
finding is triaged false, is not triaged, or a row triaged true is missing from the run (a
missed fault); exit 2 when a file cannot be read; else 0. KiCad DRC findings (kicad.*) are
not triaged (D-071) and are skipped, so the result is the same with or without kicad-cli.
"""

import json
import sys
from collections import Counter
from pathlib import Path

import yaml


def compare(findings: list[dict[str, object]], rows: list[dict[str, str]]) -> tuple[Counter[str], list[str]]:
    """Verdict counts and the problems (false, untriaged, missed), in a fixed order."""
    triage = {(r["rule"], r["subject"]): str(r["verdict"]) for r in rows}
    counts: Counter[str] = Counter()
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    for f in findings:
        rule, subject = str(f["rule_id"]), str(f["subject"])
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
    return counts, problems


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    try:
        findings = json.loads(Path(argv[0]).read_text())["findings"]
        rows = yaml.safe_load(Path(argv[1]).read_text())["findings"]
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        print(f"compare_triage: cannot read input: {e}", file=sys.stderr)
        return 2
    counts, problems = compare(findings, rows)
    summary = ", ".join(f"{k} {counts[k]}" for k in sorted(counts)) or "no findings"
    print(f"triage: {summary}")
    for p in problems:
        print(f"  {p}")
    print("triage: FAIL" if problems else "triage: OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
