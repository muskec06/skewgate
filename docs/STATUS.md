# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-15/04-phase15-gate](steps/phase-15/04-phase15-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-11-phase-14-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate accepted, D-062), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14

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
| 14 | Coverage II | 4 | done (gate PASS) |
| 15 | Workflow | 4 | active |

## Phase 15 — Workflow

| Step | State | Commit |
| --- | --- | --- |
| [01-return-path-vias](steps/phase-15/01-return-path-vias.md) | done | f75adc1 |
| [02-triage-init](steps/phase-15/02-triage-init.md) | done | cb690e6 |
| [03-parallel-t3](steps/phase-15/03-parallel-t3.md) | done | 8a479b9 |
| [04-phase15-gate](steps/phase-15/04-phase15-gate.md) | pending | |

## Open items

- Phase 4: 33 artix-dc-scm rows stay "undecided" until Vivado package delays exist (`pkg_delays.csv`, needs an AMD account; D-062). Remind the owner at each phase gate.
- Owner decisions: publishing to a package index (D-080, D-083, D-088); whether kicad-cli's DRC counts in the T1 10 s budget (D-079).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-parallel-t3 — done (8a479b9)
- What exists: field_solve.py (_own_solver, _solve_own, _pool fork ProcessPool; ThreadPool for openEMS when t3.workers set), T3Budget.workers, tests/test_parallel_t3.py (1 vs 2 workers equal, openEMS threads), docs/t3.md budget paragraph, evals/runtimes.json rerun
- Next step will use: scripts/gate_phase14.py as template, scripts/run_gates.py, tests/test_return_via.py, tests/test_triage_init.py, tests/test_parallel_t3.py
- Run: uv run pytest -q tests/test_parallel_t3.py
- Decision: D-091
- Open/problem: default runtimes.json T3 unchanged on the reference board (its T3 is 4 openEMS runs, sequential by default); workers 4: 245 -> 163 s, same findings; gates 5 and 11 pass

### 02-triage-init — done (cb690e6)
- What exists: skewgate/report/baseline.py (run_keys, init_triage, update_triage, dump_triage, HEADER), CLI sub-app `skewgate triage init|update` (skewgate/cli.py _run_keys reads findings.json via Report), tests/test_triage_init.py, docs/workflows.md
- Next step will use: skewgate/checks/t3/field_solve.py (field_solve loop, _solve_* functions, _kb lru_cache), constraints schema T3Budget, scripts/runtimes.py
- Run: uv run pytest -q tests/test_triage_init.py
- Decision: D-090

### 01-return-path-vias — done (f75adc1)
- What exists: skewgate/checks/t2/return_via.py (return_via, _refs, _spans), Group.max_return_via (needs reference), docs/rules.md + constraints.md rows, tests/test_return_via.py; HDI fixture: 4 buried GND return vias, limit 1 mm, seeded fault 4 (DQ5, 1.24 mm)
- Next step will use: skewgate/report/baseline.py (load_triage, compare), skewgate/cli.py (typer app; add a `triage` sub-app), docs/triage/hdi-fixture.yaml format
- Run: uv run pytest -q tests/test_return_via.py tests/test_hdi_fixture.py
- Decision: D-089
- Open/problem: no rule pack sets max_return_via (no vendor distance recorded); gates 5 and 8 unchanged (11 / 40 true, 0 false)
