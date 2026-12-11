# Phase 14 history

## Phase 14 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| 01-inner-impedance-solve | done | 4c16ccc |
| 02-multi-aggressor-crosstalk | done | 6d0374f |
| 03-baseline-option | done | d7fc173 |
| 04-phase14-gate | done (gate PASS) | 9962b2d |

## Handoff notes

### 01-inner-impedance-solve — done (4c16ccc)
- What exists: skewgate/sim/coupled.py (single_line, ISOLATED_GAP, Z0_STRIPLINE_SOURCE), select.py (_stripline; inner impedance sections carry `coupled`, no `microstrip`), field_solve.py (_solve_stripline), tests/test_stripline_impedance.py (Cohn 1954 within 0.03 %)
- Next step will use: skewgate/checks/t2/crosstalk.py (Coupling, crosstalk_pairs, estimate_pct), select.crosstalk_candidates, field_solve._solve_crosstalk
- Run: uv run pytest -q tests/test_stripline_impedance.py
- Decision: D-084
- Open/problem: DDR4 T3 now solves A0/A1 on In9.Cu (48.3 vs 36 ohm, triaged true); the budget's impedance slots go to inner sections before the openEMS breakout ones (D-073 score order); gate 5 PASS 11 true / 0 false

### 02-multi-aggressor-crosstalk — done (6d0374f)
- What exists: skewgate/checks/t2/crosstalk.py (sum_parts, SUM_SAME_LAYER 2, SUM_BROADSIDE 1; sum finding `victim <- a + b (+ c)`), select.Section.others, field_solve (_kb lru_cache, _solve_crosstalk sums parts), tests/test_crosstalk_sum.py
- Next step will use: scripts/compare_triage.py (compare), skewgate/cli.py check command, skewgate/report/, action.yml, .github/workflows/ci.yml
- Run: uv run pytest -q tests/test_crosstalk_sum.py
- Decision: D-085
- Open/problem: gates 5 (11 true / 0 false) and 8 (40 true / 0 false) pass; no committed board sets a crosstalk limit, so sum findings show only on the fixtures

### 03-baseline-option — done (d7fc173)
- What exists: skewgate/report/baseline.py (load_triage, compare, BaselineResult, BaselineError), `skewgate check --baseline`, skewgate/ci.py `--baseline` (empty Action inputs now mean none), action.yml input `baseline`, CI uses `--baseline`, scripts/compare_triage.py delegates, tests/test_baseline.py
- Next step will use: scripts/gate_phase13.py as template, tests/test_stripline_impedance.py, tests/test_crosstalk_sum.py, gates 5 and 8-13 scripts (rerun: package code changed)
- Run: uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 --constraints boards/hdi-fixture/constraints.yaml --baseline docs/triage/hdi-fixture.yaml
- Decision: D-086

### 04-phase14-gate — done (9962b2d)
- What exists: scripts/gate_phase14.py -> evals/phase14_gate.json, scripts/run_gates.py (code_hash, evals/gate_runs.json), gate_phase13.fresh by code hash (D-087), report docs/reports/2026-12-11-phase-14-phase-end.md, docs/steps/phase-15/01-04
- Next step will use: skewgate/checks/t2/reference.py (reference nets per layer), skewgate/board/model.py (Via), constraints schema Group, tests/fixtures/builder.py
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 (about 10 min)
- Decision: D-087 (replaces D-082), D-088 (phase 15 = Workflow)
- Open/problem: owner decisions on publishing and D-079; Vivado pkg_delays.csv (D-062)
