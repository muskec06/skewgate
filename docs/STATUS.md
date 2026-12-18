# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-19/01-openems-repeatable](steps/phase-19/01-openems-repeatable.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-18-phase-18-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18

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
| 19 | Repeatability | 4 | active |

## Phase 19 — Repeatability

| Step | State | Commit |
| --- | --- | --- |
| [01-openems-repeatable](steps/phase-19/01-openems-repeatable.md) | pending | |
| [02-cache-in-watch](steps/phase-19/02-cache-in-watch.md) | pending | |
| [03-release-0-3](steps/phase-19/03-release-0-3.md) | pending | |
| [04-phase19-gate](steps/phase-19/04-phase19-gate.md) | pending | |

## Open items

- openEMS run-to-run spread: one of four identical artix sections gave 81.1 vs 80.86 ohm (0.3 %) in a run under CPU load; three later runs gave 80.86. The T3 cache (D-104) keeps a solved value between runs; a fresh solve can still differ (phase-19/01).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 04-phase18-gate — done (3140938)
- What exists: scripts/gate_phase18.py -> evals/phase18_gate.json (shared vs per-net items identical on 4 boards, artix T3 rerun 10.3 s vs 239.8 s same findings, watch diff tests, gates 5/8-17 fresh), report docs/reports/2026-12-18-phase-18-phase-end.md, docs/steps/phase-19/01-04
- Next step will use: skewgate/sim/openems.py (subprocess call of openEMS), skewgate/sim/cache.py (section_key), skewgate/checks/t3/field_solve.py, boards/artix-dc-scm
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 17 18 (about 15 min)
- Decision: D-105 (phase 19 = Repeatability)
- Open/problem: none for the owner

### 03-diff-in-watch — done (c66e2ad)
- What exists: skewgate/watch.py (_changes; watch(..., full=False) keeps the previous good Report), cli watch --full, tests/test_watch.py (new/gone/changed, unchanged save, --full), docs/workflows.md
- Next step will use: scripts/gate_phase17.py as template, tests/test_t3_cache.py, tests/test_watch.py, evals/runtimes.json, scripts/run_gates.py
- Run: uv run pytest -q tests/test_watch.py
- Decision: none (a failed run keeps the last good report as the base)
- Open/problem: none

### 02-findings-cache — done (aff1e80)
- What exists: skewgate/sim/cache.py (set_cache_dir, section_key, load, store), field_solve.py reuses cached section findings, cli check --no-cache, tests/test_t3_cache.py, docs/t3.md "Cache of section results"
- Next step will use: skewgate/cli.py watch, skewgate/report/diff.py (diff_reports, FindingsDiff.lines)
- Run: uv run pytest -q tests/test_t3_cache.py
- Decision: D-104 (cache under <out>/cache/t3, CLI only)
- Open/problem: artix T3 rerun 10.2 s (was 254 s), findings identical except timings
