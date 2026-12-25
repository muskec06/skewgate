# Phase 57 — Measured without a limit

## Handoff notes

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
