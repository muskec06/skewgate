# skewgate progress report — 2026-12-11 — phase 14 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase14_gate.json, evals/gate_runs.json.

## Summary
Phase 14 (coverage II) passed its gate. T3 now solves single-ended impedance on inner layers with
the own 2D solver (Cohn 1954 within 0.03 %); on the DDR4 board this found two In9.Cu address
traces at 48.3 ohm against the 36 ohm pack target. Crosstalk is judged on the sum over a victim's
aggressors in T2 and T3. `skewgate check --baseline` gates a run on a triage file; CI uses it.
Gate results now carry the code hash they ran on (scripts/run_gates.py), and all gates 5, 8-14
were rerun on the current code.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-inner-impedance-solve | 4c16ccc | Inner-layer Z0 by the own 2D solve; outer keeps openEMS |
| 02-multi-aggressor-crosstalk | 6d0374f | Sum of two same-layer + one adjacent-layer aggressor per victim |
| 03-baseline-option | d7fc173 | `check --baseline`, Action input `baseline`, CI uses it |
| 04-phase14-gate | see STATUS | Gate 14 PASS; gates rerun with code hashes; phase 15 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 275 fast + 5 slow green | 263 + 5 | green |
| Inner Z0 vs Cohn (3 geometries) | worst 0.03 % | not solved | <= 2 % |
| DDR4 T3 note | impedance 2/144 solved (inner), diff 1/20, via_stub 2/2 | impedance via openEMS only | inner solvable |
| Gate 5 (DDR4) / gate 8 (ButterStick) | 11 true / 0 false; 40 true / 0 false | same | 0 false |
| HDI fixture `--baseline` | 4 true, exit 0; GitHub CI green | script comparison | exit 0 |
| Reference board T1 / T2 / T3 | 5.4 s own (+8.8 s kicad-cli) / 19.7 s / 285.5 s | 6.1 / 25.8 / 275 s | 10 s / 5 min / hours |
| Gates 5, 8-13 | PASS on the current code hash | PASS (reused) | PASS |

## New decisions
- D-084: inner-layer impedance by the own 2D solve.
- D-085: crosstalk summed over aggressors (conservative screening value).
- D-086: `--baseline` triage comparison and its exit codes.
- D-087: gate freshness by code hash (replaces D-082).
- D-088: phase 15 = Workflow.

## Risks and open points
- T3's impedance slots now go to inner sections first; openEMS breakout sections wait (D-073 order).
- The crosstalk sum adds parts from different places along a route: it can over-report.
- Publishing to a package index; D-079 (kicad-cli DRC inside the T1 budget or moved to T2) → owner.
- The 33 artix-dc-scm rows need Vivado package delays (`pkg_delays.csv`, AMD account) → owner.

## Next
- phase-15/01 return-path vias, 02 `triage init/update`, 03 parallel T3, 04 gate.
- Needed from the user: yes/no on publishing, yes/no on D-079, `pkg_delays.csv` when possible.
