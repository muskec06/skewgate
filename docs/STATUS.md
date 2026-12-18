# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-20/04-phase20-gate](steps/phase-20/04-phase20-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-18-phase-19-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19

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
| 16 | Review speed | 4 | done (gate PASS) |
| 17 | Review in CI | 4 | done (gate PASS) |
| 18 | Speed II | 4 | done (gate PASS) |
| 19 | Repeatability | 4 | done (gate PASS) |
| 20 | Transparency | 4 | active |

## Phase 20 — Transparency

| Step | State | Commit |
| --- | --- | --- |
| [01-not-checked-list](steps/phase-20/01-not-checked-list.md) | done | summary, HTML, findings.json |
| [02-method-notes](steps/phase-20/02-method-notes.md) | done | 16 methods, all checks |
| [03-runtimes-after-repeatability](steps/phase-20/03-runtimes-after-repeatability.md) | done | artix T3 252.9 -> 440.5 s |
| [04-phase20-gate](steps/phase-20/04-phase20-gate.md) | pending | |

## Open items

- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-runtimes-after-repeatability — done (9860557)
- What exists: evals/runtimes.json rerun (artix t1_wall 8.9, t2 14.2, t3 440.5 s; DDR4 t3 38.2; butterstick 7.9; HDI 1.1), docs/t3.md run-time table and openEMS cost note
- Next step will use: scripts/gate_phase19.py as template, evals/runtimes.json (git log date vs skewgate/sim/openems.py), skewgate/report/coverage.py, skewgate/report/methods.py, scripts/run_gates.py
- Run: uv run python scripts/runtimes.py (about 9 min)
- Decision: none (openEMS section about 85 s; 5 sections far inside max_minutes 60; no default changed)
- Open/problem: none

### 02-method-notes — done (841231d)
- What exists: skewgate/report/methods.py (METHODS, 16 ids), Finding.method set in every check (field_solve per solver), write.describe "(method)", html method column + "Measurement methods" legend, docs/rules.md table, tests/test_methods.py (AST, docs, HDI run, diff)
- Next step will use: scripts/runtimes.py, evals/runtimes.json, docs/t3.md "Run times" and budget note, skewgate/constraints/schema.py T3Budget
- Run: uv run pytest -q tests/test_methods.py
- Decision: D-111
- Open/problem: none

### 01-not-checked-list — done (daeaef1)
- What exists: skewgate/report/coverage.py (not_checked, GROUP_LIMITS), Report.not_checked + CheckRun.not_checked, CheckResult.not_checked (field_solve fills it), summary block (NOT_CHECKED_LINES 8), html "Not checked" section, tests/test_not_checked.py, goldens
- Next step will use: skewgate/report/model.py (Finding), each check under skewgate/checks/ (Finding(...) calls), skewgate/report/write.py (describe), skewgate/report/html.py, skewgate/report/diff.py (_grouped key)
- Run: uv run pytest -q tests/test_not_checked.py
- Decision: D-110
- Open/problem: none
