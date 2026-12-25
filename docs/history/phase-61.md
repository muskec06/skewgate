# Phase 61 — Places, sizes, release

## Handoff notes

### 04-phase61-gate — done (f21131f)
- What exists: scripts/gate_phase61.py -> evals/phase61_gate.json PASS; phase-62 step files; report docs/reports/2026-12-25-phase-61-phase-end.md
- Next step will use: docs/steps/phase-62/01-areas-without-fill.md; checks/t1/open_net.py; board/graph.py `build_graph`
- Run: python3 scripts/run_gates.py 61
- Decision: D-267 (phase 62)
- Open/problem: none

### 03-release-0170 — done (4c7d3fd)
- What exists: version 0.17.0, CHANGELOG, tests/data/findings-0.16.0.json (code of 0.16.0, flyby-fixture)
- Next step will use: scripts/gate_phase60.py as the pattern; gate_phase58.py `release`, `old_report`
- Run: uv run pytest -q -m package
- Decision: none; not published (D-093)

### 02-large-boards — done (3399d2c)
- What exists: foreign.py `Places` as arrays, planes.py `_in_box`, graph.py `build_graph` with one box table; table in docs/triage/blind-runs.md
- Next step will use: docs/steps/phase-59 03b as the pattern; CHANGELOG "Unreleased"; tests/data/findings-0.15.0.json
- Run: uv run skewgate check <board> --tier 1
- Decision: none; every large board within 10 s / 5 min

### 01-places-of-the-file — done (dded0ba)
- What exists: board/model.py `FileAxes`, `Board.file_axes`, `Report.file_axes`; report/names.py `place`, `area`, `axes_line`
- Next step will use: checks/registry.py seconds per check; docs/triage/blind-runs.md (times of 60/01); public boards over 5000 pads
- Run: uv run pytest -q tests/test_file_places.py
- Decision: D-266

## Phase 61 — Places, sizes, release

| Step | State | Commit |
| --- | --- | --- |
| [01-places-of-the-file](steps/phase-61/01-places-of-the-file.md) | done | dded0ba |
| [02-large-boards](steps/phase-61/02-large-boards.md) | done | 3399d2c |
| [03-release-0170](steps/phase-61/03-release-0170.md) | done | 4c7d3fd |
| [04-phase61-gate](steps/phase-61/04-phase61-gate.md) | done | f21131f |
