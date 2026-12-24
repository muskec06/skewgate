# skewgate progress report — 2026-12-24 — phase 51 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase51_gate.json, docs/triage/blind-runs.md.

## Summary
Phase 51 (DDR4 and x8 by the balls) passed its gate. Init now reads DDR3 and DDR4 memories, x8 and x16, by their balls. On ten unseen
boards every data, strobe, mask, command and clock net was grouped right. Two boards got limits of the wrong kind; both are fixed.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 51/01, 51/02 ball tables | 3870a08 | DDR3 x8, DDR4 x16 and x8, told apart by their supplies |
| 51/03 fourth-round | ce29d1b | ten boards counted, problems 18 to 20 found and fixed |
| 51/04 phase51-gate | 1e19eb9 | gate PASS; phase 52 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 806 fast + 40 kicad, green | 797 fast + 40 kicad | green |
| Fourth round, blind: data / strobes / commands / clocks | 232 of 232 / 29 of 29 / 242 of 242 / 19 of 19 | 0.11.0: 216 / 27 / 214 / 18 | all |
| Boards here with meaningless net names, groups found again (DDR3_CS, below, left out) | 45 of 45 | 45 of 45 | all |
| T1 / T2 wall, reference board | 7.0 s / 10.8 s | 7.5 s / 11.1 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, eight boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-50, wall time | 27.7 min | 28.2 min | < 30 min |

## New decisions
- D-232 ball tables and tied-off balls; D-233 no pack for buses with CA nets, memories are no sockets; D-234 phase 52; D-235 gates
  side by side.

## Risks and open points
- The groups were right on all ten boards, the limits were not on two: DDR3 limits for LPDDR4, socket limits for soldered memories.
  Rounds from now on look at limits and notes too.
- The first gate run failed: a board here lost its chip select in the names part (a net that ends at a termination resistor, left out
  since 51/03, D-232) and the chain took 30.4 min. The gate now names that net; more gates run side by side, repeated parts run once.
- The names on most of these boards are usual ones; 0.11.0 had eight of the ten complete. The gain is on the other two.
- DDR3 x8 was seen on one board with one memory, DDR4 x8 on one module without pin functions.
- LPDDR4 has no pack yet, x4 memories have no ball table. The gate chain has 2.3 min left to its limit.

## Next
- 52/01 LPDDR4 pack; 52/02 init; 52/03 fifth round; 52/04 gate. Needed from the user: nothing.
