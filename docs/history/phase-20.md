# Phase 20 history

## Phase 20 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-not-checked-list](../steps/phase-20/01-not-checked-list.md) | done | summary, HTML, findings.json |
| [02-method-notes](../steps/phase-20/02-method-notes.md) | done | 16 methods, all checks |
| [03-runtimes-after-repeatability](../steps/phase-20/03-runtimes-after-repeatability.md) | done | artix T3 252.9 -> 440.5 s |
| [04-phase20-gate](../steps/phase-20/04-phase20-gate.md) | done | bd9a099 |

## Handoff notes

### 01-not-checked-list — done (daeaef1)
- What exists: skewgate/report/coverage.py (not_checked, GROUP_LIMITS), Report.not_checked + CheckRun.not_checked, CheckResult.not_checked (field_solve fills it), summary block (NOT_CHECKED_LINES 8), html "Not checked" section, tests/test_not_checked.py, goldens
- Next step will use: skewgate/report/model.py (Finding), each check under skewgate/checks/ (Finding(...) calls), skewgate/report/write.py (describe), skewgate/report/html.py, skewgate/report/diff.py (_grouped key)
- Run: uv run pytest -q tests/test_not_checked.py
- Decision: D-110
- Open/problem: none

### 02-method-notes — done (841231d)
- What exists: skewgate/report/methods.py (METHODS, 16 ids), Finding.method set in every check (field_solve per solver), write.describe "(method)", html method column + "Measurement methods" legend, docs/rules.md table, tests/test_methods.py (AST, docs, HDI run, diff)
- Next step will use: scripts/runtimes.py, evals/runtimes.json, docs/t3.md "Run times" and budget note, skewgate/constraints/schema.py T3Budget
- Run: uv run pytest -q tests/test_methods.py
- Decision: D-111
- Open/problem: none

### 03-runtimes-after-repeatability — done (9860557)
- What exists: evals/runtimes.json rerun (artix t1_wall 8.9, t2 14.2, t3 440.5 s; DDR4 t3 38.2; butterstick 7.9; HDI 1.1), docs/t3.md run-time table and openEMS cost note
- Next step will use: scripts/gate_phase19.py as template, evals/runtimes.json (git log date vs skewgate/sim/openems.py), skewgate/report/coverage.py, skewgate/report/methods.py, scripts/run_gates.py
- Run: uv run python scripts/runtimes.py (about 9 min)
- Decision: none (openEMS section about 85 s; 5 sections far inside max_minutes 60; no default changed)
- Open/problem: none

### 04-phase20-gate — done (bd9a099)
- What exists: scripts/gate_phase20.py -> evals/phase20_gate.json (reference "not checked" 15 items, 893/893 findings with a method on 4 boards, runtimes fresh, gates 5/8-19 fresh), report docs/reports/2026-12-18-phase-20-phase-end.md, docs/steps/phase-21/01-04
- Next step will use: skewgate/cli.py constraints_app, rules/*.yaml + skewgate/constraints/packs.py (resolve, lane templates), skewgate/constraints/schema.py (ConstraintSet, Layer, Group), boards/*/constraints.yaml for comparison
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 17 18 19 20 (about 75 min)
- Decision: D-112 (phase 21 = Onboarding)
- Open/problem: gate 16 failed once under load (T1 10.4 s); passed on rerun
