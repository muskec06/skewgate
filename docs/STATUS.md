# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-14/02-multi-aggressor-crosstalk](steps/phase-14/02-multi-aggressor-crosstalk.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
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
| [02-multi-aggressor-crosstalk](steps/phase-14/02-multi-aggressor-crosstalk.md) | pending | |
| [03-baseline-option](steps/phase-14/03-baseline-option.md) | pending | |
| [04-phase14-gate](steps/phase-14/04-phase14-gate.md) | pending | |

## Open items

- Phase 4: 33 artix-dc-scm rows stay "undecided" until Vivado package delays exist (`pkg_delays.csv`, needs an AMD account; D-062). Remind the owner at each phase gate.
- Owner decisions: publishing to a package index (D-080, D-083); whether kicad-cli's DRC counts in the T1 10 s budget (D-079).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 01-inner-impedance-solve — done (4c16ccc)
- What exists: skewgate/sim/coupled.py (single_line, ISOLATED_GAP, Z0_STRIPLINE_SOURCE), select.py (_stripline; inner impedance sections carry `coupled`, no `microstrip`), field_solve.py (_solve_stripline), tests/test_stripline_impedance.py (Cohn 1954 within 0.03 %)
- Next step will use: skewgate/checks/t2/crosstalk.py (Coupling, crosstalk_pairs, estimate_pct), select.crosstalk_candidates, field_solve._solve_crosstalk
- Run: uv run pytest -q tests/test_stripline_impedance.py
- Decision: D-084
- Open/problem: DDR4 T3 now solves A0/A1 on In9.Cu (48.3 vs 36 ohm, triaged true); the budget's impedance slots go to inner sections before the openEMS breakout ones (D-073 score order); gate 5 PASS 11 true / 0 false

### 04-phase13-gate — done (af8cd32)
- What exists: scripts/gate_phase13.py -> evals/phase13_gate.json (docs name all T3 kinds, version 0.1.0 + CHANGELOG + CLI, wheel test, CI comparison on the HDI fixture, gates 5/8-12 reused per D-082), report docs/reports/2026-12-11-phase-13-phase-end.md, docs/steps/phase-14/01-04
- Next step will use: skewgate/sim/coupled.py (CoupledLine, solve_extrapolated), skewgate/sim/select.py (impedance sections, microstrip_from_board), skewgate/checks/t3/field_solve.py (_solvable, _solve)
- Run: uv run python scripts/gate_phase13.py
- Decision: D-082 (reuse earlier gate results only with unchanged code), D-083 (phase 14 = Coverage II)
- Open/problem: owner decisions on publishing and D-079; Vivado pkg_delays.csv (D-062)

### 03-ci-end-to-end — done (602fb23)
- What exists: scripts/compare_triage.py (compare(findings, rows) -> counts, problems; exit 1 on false/untriaged/missed, 2 on unreadable input), .github/workflows/ci.yml tier-3 run on the HDI fixture + comparison (1.6 s locally), tests/test_compare_triage.py, docs/workflows.md CI paragraph
- Next step will use: evals/phase{5,8,9,10,11,12}_gate.json, scripts/runtimes.py, tests/test_package.py (-m package), scripts/compare_triage.py
- Run: uv run python scripts/compare_triage.py out/hdi/findings.json docs/triage/hdi-fixture.yaml
- Open/problem: workflow checked as YAML only (no actionlint here); first GitHub run shows the result
