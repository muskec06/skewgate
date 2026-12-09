# skewgate progress report — 2026-12-09 — phase 9 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase9_gate.json.

## Summary
Phase 9 (accuracy) passed its gate. The T2 crosstalk screen is now calibrated from 200 solved
cross-sections and is 3–9x above the 2D solve instead of about 4x more on narrow gaps. Impedance
targets differ per segment (breakout vs. main route), and broadside pairs between planes are
solved. The HDI board step was deferred (D-067): no open KiCad HDI board with DDR was found.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-crosstalk-screen-calibration | 670b26f | Screen = K·0.40/(1+(S/H)²) from 200 solved sections; numpy SOR |
| 02-segment-impedance-targets | 49d1870 | `nets`/`breakout` targets, most specific wins; UG583 L0/L1/L2 values |
| 03-broadside-coupling | 414c0af | 2D solve of adjacent-layer strips, checked against the plate limit |
| 04-hdi-board | deferred | Antmicro testbeds use through vias only; reader already handles HDI vias |
| 05-phase9-gate | see STATUS | Gate 9 PASS; phase 10 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 239 passed + 11 slow/kicad / green | 235 / green | green |
| Calibration sections / largest Kb(1+(S/H)²) | 200 / 0.340 (KB_MAX 0.40) | n/a | KB_MAX >= 1.1 x max |
| Crosstalk screen / solve (4 DDR4 sections) | ratio 3.1–8.9x, screen >= solve in all | 30–36 % / 6.7–8.7 % | screen >= solve |
| Gate 5 (DDR4, T1–T3) | PASS, 250 s, 11 true / 0 false | 374 s, 13 / 0 | PASS |
| Gate 8 | PASS | PASS | PASS |

## New decisions
- D-064: calibrated same-layer crosstalk screen; numpy accepted (BSD-3-Clause).
- D-065: impedance targets by net and breakout distance; most specific target wins.
- D-066: broadside pairs between two planes solved by the 2D solver.
- D-067: HDI board step deferred; synthetic HDI fixture in phase 10.
- D-068: phase 10 = Coverage.

## Risks and open points
- Differential pairs are still judged single-ended in T3 → phase 10 step 01.
- Outer-layer broadside pairs are not solved → phase 10 step 02.
- No real HDI board is tested; a synthetic fixture only tests the code path, not field data.
- The 33 artix-dc-scm rows need Vivado package delays (`pkg_delays.csv`, AMD account) → owner.

## Next
- phase-10/01 differential impedance solve, 02 outer broadside solve, 03 HDI fixture, 04 gate.
- Needed from the user: Vivado `pkg_delays.csv` export when possible; nothing else.
