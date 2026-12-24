# skewgate progress report — 2026-12-24 — phase 52 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase52_gate.json, docs/triage/blind-runs.md.

## Summary
Phase 52 (LPDDR4) passed its gate. There is a pack with AMD's limits for LPDDR4, and init finds the buses by names or by the balls of
the 200-ball package. On 14 unseen boards 11 were complete in the blind run and 13 are after three fixes.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 52/01 lpddr4-pack | fb055c3 | limits from UG583, groups per channel |
| 52/02 lpddr4-init | 028ea2b | ball map of the 200-ball package, buses with CA nets |
| 52/03 fifth-round | 611f349 | 14 boards counted, problems 21 to 24 found, three fixed |
| 52/04 phase52-gate | a728da4 | gate PASS; phase 53 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 847 fast + 40 kicad, green | 806 fast + 40 kicad | green |
| Fifth round, blind: data / strobes / commands / clocks | 464 of 480 / 50 of 58 / 203 of 238 / 26 of 30 | no LPDDR4 | all |
| Same boards now | 480 of 480 / 56 of 58 / 238 of 238 / 30 of 30 | - | all |
| Pack limits compared with the source table | 9, 0 wrong | - | none wrong |
| T1 / T2 wall, reference board | 7.3 s / 11.5 s | 7.0 s / 10.8 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, eight boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-51, wall time | 27.8 min | 27.7 min | < 30 min |

## New decisions
- D-236 lpddr4 pack; D-237 LPDDR4 in init; D-238 fewer than 16 DQ nets need a strobe or addresses beside them; D-239 phase 53.

## Risks and open points
- The limits are AMD's, and none of the 14 boards has an AMD controller. Init says so on each, but the numbers may be too tight or
  too loose there. Phase 53 adds a second maker.
- Only built boards test LPDDR4 in the gate; no board here has it.
- One board's strobes are named so that no rule reads them as a pair (`DQ_S0_TA`); init says so and uses one net.
- LPDDR4 in other packages, LPDDR5, DDR5 and x4 memories have no table. The gate chain has 2.2 min left to its limit.

## Next
- 53/01 PolarFire pack; 53/02 board; 53/03 triage; 53/04 gate. Needed from the user: nothing.
