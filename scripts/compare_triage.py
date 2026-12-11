#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Compare a run's findings.json with a triage file (phase-13/03, used by CI).

Usage: python3 scripts/compare_triage.py out/findings.json docs/triage/hdi-fixture.yaml

Each finding is keyed by (rule id, subject) and looked up in the triage rows. Exit 1 when a
finding is triaged false, is not triaged, or a row triaged true is missing from the run (a
missed fault); exit 2 when a file cannot be read; else 0. KiCad DRC findings (kicad.*) are
not triaged (D-071) and are skipped, so the result is the same with or without kicad-cli.
The comparison is skewgate.report.baseline (the same as `skewgate check --baseline`, D-086).
"""

import json
import sys
from pathlib import Path

from skewgate.report.baseline import BaselineError, compare, load_triage


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    try:
        findings = json.loads(Path(argv[0]).read_text())["findings"]
        keys = [(str(f["rule_id"]), str(f["subject"])) for f in findings]
        triage = load_triage(Path(argv[1]))
    except (OSError, ValueError, KeyError, TypeError, BaselineError) as e:
        print(f"compare_triage: cannot read input: {e}", file=sys.stderr)
        return 2
    result = compare(keys, triage)
    print(result.text().replace("baseline:", "triage:"))
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
