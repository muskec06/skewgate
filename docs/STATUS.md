# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-14/04-phase14-gate](steps/phase-14/04-phase14-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-11-phase-13-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate accepted, D-062), 5, 6, 7, 8, 9, 10, 11, 12, 13

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate accepted, D-062) |
| 5 | T3 + DDR4 | 5 | done (gate PASS) |
| 6 | ECAD interop | 5 | done (gate PASS) |
| 7 | Product | 6 | done |
| 8 | Field validation | 7 | done (gate PASS) |
| 9 | Accuracy | 5 | done (gate PASS; HDI deferred, D-067) |
| 10 | Coverage | 4 | done (gate PASS) |
| 11 | Solver reach | 4 | done (gate PASS) |
| 12 | Hardening | 4 | done (gate PASS) |
| 13 | Release readiness | 4 | done (gate PASS) |
| 14 | Coverage II | 4 | active |

## Phase 14 — Coverage II

| Step | State | Commit |
| --- | --- | --- |
| [01-inner-impedance-solve](steps/phase-14/01-inner-impedance-solve.md) | done | 4c16ccc |
| [02-multi-aggressor-crosstalk](steps/phase-14/02-multi-aggressor-crosstalk.md) | done | 6d0374f |
| [03-baseline-option](steps/phase-14/03-baseline-option.md) | done | d7fc173 |
| [04-phase14-gate](steps/phase-14/04-phase14-gate.md) | pending | |

## Open items

- Phase 4: 33 artix-dc-scm rows stay "undecided" until Vivado package delays exist (`pkg_delays.csv`, needs an AMD account; D-062). Remind the owner at each phase gate.
- Owner decisions: publishing to a package index (D-080, D-083); whether kicad-cli's DRC counts in the T1 10 s budget (D-079).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-baseline-option — done (d7fc173)
- What exists: skewgate/report/baseline.py (load_triage, compare, BaselineResult, BaselineError), `skewgate check --baseline`, skewgate/ci.py `--baseline` (empty Action inputs now mean none), action.yml input `baseline`, CI uses `--baseline`, scripts/compare_triage.py delegates, tests/test_baseline.py
- Next step will use: scripts/gate_phase13.py as template, tests/test_stripline_impedance.py, tests/test_crosstalk_sum.py, gates 5 and 8-13 scripts (rerun: package code changed)
- Run: uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 --constraints boards/hdi-fixture/constraints.yaml --baseline docs/triage/hdi-fixture.yaml
- Decision: D-086

### 02-multi-aggressor-crosstalk — done (6d0374f)
- What exists: skewgate/checks/t2/crosstalk.py (sum_parts, SUM_SAME_LAYER 2, SUM_BROADSIDE 1; sum finding `victim <- a + b (+ c)`), select.Section.others, field_solve (_kb lru_cache, _solve_crosstalk sums parts), tests/test_crosstalk_sum.py
- Next step will use: scripts/compare_triage.py (compare), skewgate/cli.py check command, skewgate/report/, action.yml, .github/workflows/ci.yml
- Run: uv run pytest -q tests/test_crosstalk_sum.py
- Decision: D-085
- Open/problem: gates 5 (11 true / 0 false) and 8 (40 true / 0 false) pass; no committed board sets a crosstalk limit, so sum findings show only on the fixtures

### 01-inner-impedance-solve — done (4c16ccc)
- What exists: skewgate/sim/coupled.py (single_line, ISOLATED_GAP, Z0_STRIPLINE_SOURCE), select.py (_stripline; inner impedance sections carry `coupled`, no `microstrip`), field_solve.py (_solve_stripline), tests/test_stripline_impedance.py (Cohn 1954 within 0.03 %)
- Next step will use: skewgate/checks/t2/crosstalk.py (Coupling, crosstalk_pairs, estimate_pct), select.crosstalk_candidates, field_solve._solve_crosstalk
- Run: uv run pytest -q tests/test_stripline_impedance.py
- Decision: D-084
- Open/problem: DDR4 T3 now solves A0/A1 on In9.Cu (48.3 vs 36 ohm, triaged true); the budget's impedance slots go to inner sections before the openEMS breakout ones (D-073 score order); gate 5 PASS 11 true / 0 false
