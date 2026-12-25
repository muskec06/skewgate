# Phase 57 — Measured without a limit

## Handoff notes

### 01-what-is-not-read — done (0af9ba5)
- What exists: board/graphics.py `copper_graphics`, `unread`; `Board.unread`; the line in report/coverage.py; tests/test_board_graphics.py
- Next step will use: `unread` (kinds to read next: custom pads, drill offset, backdrill); docs/triage/blind-runs.md problem 30
- Run: uv run pytest -q tests/test_board_graphics.py
- Decision: D-255 (drawn copper with a net is copper)
- Checked: findings of the nine boards here unchanged; open nets on 104 public boards against KiCad's unconnected items: 2757 the same
- Open/problem: about 24 nets open for skewgate alone, about 30 for KiCad alone (some on DDR nets): step 02

### 04-phase57-gate — done (4101d20)
- What exists: scripts/gate_phase57.py -> evals/phase57_gate.json PASS; phase-58 step files; report docs/reports/2026-12-25-phase-57-phase-end.md
- Next step will use: docs/steps/phase-58/01-what-is-not-read.md; skewgate/board/load.py `_Reader`; report/coverage.py for the not-checked line
- Run: python3 scripts/run_gates.py 57
- Decision: D-254 (phase 58)
- Open/problem: none

### 03b-release-0140 — done (e947af7)
- What exists: version 0.14.0, CHANGELOG entry, tests/data/findings-0.13.0.json (written by the code of ad94443 on flyby-fixture)
- Next step will use: scripts/gate_phase56.py (`release`, `old_report`, `report_first`) as the model of scripts/gate_phase57.py
- Run: uv run pytest -q -m package
- Decision: none

### 03-second-look — done (8d0c543)
- What exists: board/load.py `_plies` (addsublayer), delay.py `_weighted` (unknown if one sheet is), via_stub.py `unmeasured`, `NO_THICKNESS`
- Next step will use: docs/triage/blind-runs.md problems 27-29; scripts/gate_phase56.py as the model of the gate
- Run: uv run pytest -q tests/test_board_load.py tests/test_via_stub.py
- Decision: D-253 (sheets of a dielectric; no thickness is no result)
- Checked: longest stub of 2701 nets on 46 public boards equal to an own count; findings of the nine boards here unchanged
- Open/problem: findings change on boards with dielectrics of several sheets: needs a release note (0.14.0)

### 02-init-to-do — done (a3938a2)
- What exists: constraints/init.py `ToFill(str)`, `InitResult.lines(more)`; the CLI prints `fill:` lines before `check:` lines
- Next step will use: `longest_stubs` (via_stub.py) and `farthest` (return_via.py); docs/triage/blind-runs.md for the numbers
- Run: uv run pytest -q tests/test_constraints_init.py
- Decision: D-252 (two kinds of notes, not the three planned)
- Checked: 105 public boards: written files the same, every line kept (docs/triage/blind-runs.md)

## Phase 57 — Measured without a limit

| Step | State | Commit |
| --- | --- | --- |
| [01-stubs-without-limit](steps/phase-57/01-stubs-without-limit.md) | done | d972844 |
| [02-init-to-do](steps/phase-57/02-init-to-do.md) | done | a3938a2 |
| [03-second-look](steps/phase-57/03-second-look.md) | done | 8d0c543 |
| [03b-release-0140](steps/phase-57/03b-release-0140.md) | done | e947af7 |
| [04-phase57-gate](steps/phase-57/04-phase57-gate.md) | done | 4101d20 |
