# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-16/01-concurrent-kicad-drc](steps/phase-16/01-concurrent-kicad-drc.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-11-phase-15-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate PASS with the owner's pkg_delays.csv, D-096) |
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
| 15 | Workflow | 4 | done (gate PASS) |
| 16 | Review speed | 4 | active |

## Phase 16 — Review speed

| Step | State | Commit |
| --- | --- | --- |
| [01-concurrent-kicad-drc](steps/phase-16/01-concurrent-kicad-drc.md) | pending | |
| [02-findings-diff](steps/phase-16/02-findings-diff.md) | pending | |
| [03-html-verdicts](steps/phase-16/03-html-verdicts.md) | pending | |
| [04-phase16-gate](steps/phase-16/04-phase16-gate.md) | pending | |

## Open items

- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### phase-4/02b-package-delays (owner file) — done (1769861)
- What exists: boards/artix-dc-scm/constraints.yaml fpga block (pkg_delays.csv, not in git), skew.py missing_package_files (absent file -> note, no failure), gate_phase4.py requires the file, triage 33 undecided -> 36 true
- Next step will use: skewgate/checks/registry.py (run_checks) for phase-16/01
- Run: uv run python scripts/gate_phase4.py
- Decision: D-096 (replaces D-095)
- Open/problem: package delay does not offset board lengths: DQ skew 6.7-45 ps vs 5 ps, ADDR 27-84 ps vs 25 ps; DRAM-side package delay still unknown

### 04-phase15-gate — done (d6f4fb6)
- What exists: scripts/gate_phase15.py -> evals/phase15_gate.json (return vias DQ5 only, triage round trip, parallel T3, gates 5/8-14 fresh), report docs/reports/2026-12-11-phase-15-phase-end.md, docs/steps/phase-16/01-04
- Next step will use: skewgate/checks/registry.py (run_checks), skewgate/checks/t1/ kicad drc check (kicad-cli subprocess), skewgate/report/model.py (Report, CheckRun), scripts/runtimes.py
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 (about 12 min)
- Decision: D-092 (phase 16 = Review speed)
- Open/problem: none for the owner (D-093, D-094, D-095)

### 03-parallel-t3 — done (8a479b9)
- What exists: field_solve.py (_own_solver, _solve_own, _pool fork ProcessPool; ThreadPool for openEMS when t3.workers set), T3Budget.workers, tests/test_parallel_t3.py (1 vs 2 workers equal, openEMS threads), docs/t3.md budget paragraph, evals/runtimes.json rerun
- Next step will use: scripts/gate_phase14.py as template, scripts/run_gates.py, tests/test_return_via.py, tests/test_triage_init.py, tests/test_parallel_t3.py
- Run: uv run pytest -q tests/test_parallel_t3.py
- Decision: D-091
- Open/problem: default runtimes.json T3 unchanged on the reference board (its T3 is 4 openEMS runs, sequential by default); workers 4: 245 -> 163 s, same findings; gates 5 and 11 pass

