# skewgate progress report — 2026-12-09 — phase 10 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase10_gate.json.

## Summary
Phase 10 (coverage) passed its gate. T3 now solves differential pairs (Zdiff = 2 Zodd) and
broadside pairs with one strip on an outer layer. A synthetic 8-layer HDI board with blind,
buried and micro vias runs through all tiers and gives exactly its three seeded faults. On the
DDR4 board the new pair sections rank below the 5-section T3 budget, so none is solved there yet.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-differential-impedance-solve | fb59ca9 | Pair runs solved by the 2D solver against differential targets |
| 02-outer-broadside-solve | ca42b59 | Outer-layer broadside pairs solved (air above, B.Cu mirrored) |
| 03-hdi-fixture-board | 94f8109 | Generated HDI board; 3 seeded faults found, 0 false |
| 04-phase10-gate | see STATUS | Gate 10 PASS; phase 11 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 260 passed (incl. slow/kicad) / green | 250 / green | green |
| Zdiff vs Cohn (w = s = 0.2, b = 0.4) | 89.97 vs 89.96 ohm (0.01 %) | n/a | <= 2 % |
| Outer broadside Kb vs plate limit | 0.2469 vs 0.25 (1.2 %) | n/a | <= 3 % |
| HDI fixture tiers 1-3 | 0.7 s, 4 true (3 seeded faults) / 0 false | n/a | 0 false, all seeded |
| Gate 5 (DDR4, T1–T3) | PASS, 267 s, 11 true / 0 false | 250 s, 11 / 0 | PASS |
| ButterStick tiers 1-3 (gate 8) | 7.1 s, 40 true / 0 false | same | 0 false |
| Gates 8, 9 | PASS, PASS | PASS, PASS | PASS |

## New decisions
- D-069: differential pairs solved, dominant gap per pair run, runs under 1 mm ignored.
- D-070: outer-layer broadside pairs solved (replaces the outer-layer part of D-066).
- D-071: synthetic HDI fixture generated and committed, three seeded faults.
- D-072: phase 11 = Solver reach.

## Risks and open points
- The T3 budget (5 sections) goes to the highest scores of one kind; pairs and stubs are not
  reached on the DDR4 board → phase 11 step 01.
- via_stub sections have no T3 solver → phase 11 step 02.
- kicad-cli cannot load fixture boards, so KiCad DRC does not run on them → phase 11 step 03.
- The HDI fixture tests the code path only, not field data from a real HDI design.
- The 33 artix-dc-scm rows need Vivado package delays (`pkg_delays.csv`, AMD account) → owner.

## Next
- phase-11/01 T3 budget per kind, 02 via-stub resonance, 03 KiCad-loadable fixtures, 04 gate.
- Needed from the user: Vivado `pkg_delays.csv` export when possible; nothing else.
