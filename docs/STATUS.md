# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-18/03-diff-in-watch](steps/phase-18/03-diff-in-watch.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-18-phase-17-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17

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
| 18 | Speed II | 4 | active |

## Phase 18 — Speed II

| Step | State | Commit |
| --- | --- | --- |
| [01-shared-net-items](steps/phase-18/01-shared-net-items.md) | done | DDR4 T3 field_solve 23.5 -> 3.0 s |
| [02-findings-cache](steps/phase-18/02-findings-cache.md) | done | artix T3 rerun 254 -> 10 s from cache |
| [03-diff-in-watch](steps/phase-18/03-diff-in-watch.md) | pending | |
| [04-phase18-gate](steps/phase-18/04-phase18-gate.md) | pending | |

## Open items

- openEMS run-to-run spread: one of four identical artix sections gave 81.1 vs 80.86 ohm (0.3 %) in a run under CPU load; three later runs (old and new code) gave 80.86. The T3 cache (D-104) keeps a solved value between runs; a fresh solve can still differ by this much.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 02-findings-cache — done (aff1e80)
- What exists: skewgate/sim/cache.py (set_cache_dir, section_key, load, store), field_solve.py reuses cached section findings, cli check --no-cache, tests/test_t3_cache.py, docs/t3.md "Cache of section results"
- Next step will use: skewgate/cli.py watch, skewgate/report/diff.py (diff_reports, FindingsDiff.lines)
- Run: uv run pytest -q tests/test_t3_cache.py
- Decision: D-104 (cache under <out>/cache/t3, CLI only)
- Open/problem: artix T3 rerun 10.2 s (was 254 s), findings identical except timings

### 01-shared-net-items — done (5b0a14e)
- What exists: checks/t2/return_via.py and sim/select.py via_stub_candidates pass shared net_items + StackupDelays to via_stubs; no other per-net net_items/StackupDelays in skewgate/ loops (grep); evals/runtimes.json rerun
- Next step will use: skewgate/checks/t3/field_solve.py (_solve_own, _pool, section results), skewgate/sim/select.py (Section), skewgate/cli.py check
- Run: uv run skewgate check boards/data-center-dram-tester/data-center-rdimm-ddr4-tester.kicad_pcb --tier 3 --constraints boards/data-center-dram-tester/constraints.yaml
- Decision: none; tier-3 findings identical on butterstick, DDR4, HDI; artix identical except one openEMS value (see open items)
- Open/problem: openEMS 0.3 % spread under load

### 04-phase17-gate — done (8a7ff44)
- What exists: scripts/gate_phase17.py -> evals/phase17_gate.json (release 0.2.0, review guide commands, CI base diff tests, DDR4 via_stub 0.19 s with same stubs, gates 5/8-16 fresh), report docs/reports/2026-12-18-phase-17-phase-end.md, docs/steps/phase-18/01-04
- Next step will use: skewgate/checks/t2/return_via.py, skewgate/sim/select.py (via_stubs per net), skewgate/board/graph.py (net_items), skewgate/board/delay.py (StackupDelays)
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 17 (about 11 min)
- Decision: D-103 (phase 18 = Speed II)
- Open/problem: none for the owner
