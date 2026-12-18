# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-19/03-release-0-3](steps/phase-19/03-release-0-3.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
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
| [01-openems-repeatable](steps/phase-19/01-openems-repeatable.md) | done | 6/6 runs 80.9781 ohm (3 under load) |
| [02-cache-in-watch](steps/phase-19/02-cache-in-watch.md) | done | watch tier 3 from cache; 30-day cleanup |
| [03-release-0-3](steps/phase-19/03-release-0-3.md) | pending | |
| [04-phase19-gate](steps/phase-19/04-phase19-gate.md) | pending | |

## Open items

- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 02-cache-in-watch — done (4f4d083)
- What exists: skewgate/watch.py (watch(..., use_cache) wraps _loop; prints the t3.field_solve note after the changes), cli watch --no-cache, skewgate/sim/cache.py (prune, MAX_AGE_DAYS 30, utime on hit), field_solve calls cache.prune(), tests/test_t3_cache.py (watch, prune)
- Next step will use: pyproject.toml version, CHANGELOG.md Unreleased, tests/data/golden/* (version string), docs/review.md, docs/workflows.md
- Run: uv run pytest -q tests/test_t3_cache.py
- Decision: D-107
- Open/problem: none

### 01-openems-repeatable — done (8edbc16)
- What exists: skewgate/sim/openems.py (END_CRITERIA 1e-6, SETTLED 3e-5, settled_length; run cuts probes there), sim/cache.py REVISION 2 in the key, tests/test_openems.py test_settled_length_ignores_how_far_the_run_went, docs/t3.md "Repeatability of openEMS values"
- Next step will use: skewgate/watch.py (watch), skewgate/sim/cache.py (set_cache_dir, load, store), skewgate/cli.py (check --no-cache pattern)
- Run: uv run pytest -q -m slow tests/test_openems.py
- Decision: D-106 (cause was the wall-clock end check, not threads; no --numThreads)
- Open/problem: openEMS sections take about 1.8x longer (artix DDR3 line 60 -> 100 s); artix value 80.86 -> 80.98 ohm

### 04-phase18-gate — done (3140938)
- What exists: scripts/gate_phase18.py -> evals/phase18_gate.json (shared vs per-net items identical on 4 boards, artix T3 rerun 10.3 s vs 239.8 s same findings, watch diff tests, gates 5/8-17 fresh), report docs/reports/2026-12-18-phase-18-phase-end.md, docs/steps/phase-19/01-04
- Next step will use: skewgate/sim/openems.py (subprocess call of openEMS), skewgate/sim/cache.py (section_key), skewgate/checks/t3/field_solve.py, boards/artix-dc-scm
- Run: uv run python scripts/run_gates.py 5 8 9 10 11 12 13 14 15 16 17 18 (about 15 min)
- Decision: D-105 (phase 19 = Repeatability)
- Open/problem: none for the owner
