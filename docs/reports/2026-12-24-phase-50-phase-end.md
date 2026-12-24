# skewgate progress report — 2026-12-24 — phase 50 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase50_gate.json, docs/triage/blind-runs.md.

## Summary
Phase 50 (third round, release 0.11.0) passed its gate. On 23 public boards that the code had not seen, init found every data net of the
twenty DDR3 x16 boards, against 128 of 448 with 0.10.0. Seven smaller problems were fixed and 0.11.0 was made from it.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 50/01 resistor-arrays | 9e8a2a9 | arrays join their nets; teardrops are no supply |
| 50/02 third-round | fe16869 | 23 unseen boards, no crash, problems 11 to 17 |
| 50/03a third-round-fixes | 6bea04a | pair names, second controller, 51 Ohm, split terminations |
| 50/03b release-0-11 | b7562e4 | version 0.11.0; a report of 0.10.0 is still read |
| 50/04 phase50-gate | 23c1569 | gate PASS; check.sh also tests without fetched boards; phase 51 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 797 fast + 40 kicad, green | 774 fast + 40 kicad | green |
| Third round, blind: data / strobes / commands / clocks | 448 of 448 / 54 of 56 / 503 of 518 / 25 of 28 | 0.10.0: 128 / 12 / 115 / 5 | all |
| The same after the fixes, not blind | all of them | - | all |
| Boards here with meaningless net names, groups found again | 45 of 45 | 45 of 45 | all |
| T1 / T2 wall, reference board | 7.5 s / 11.1 s | 6.2 s / 11.0 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, eight boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-49, wall time | 28.2 min | 29.3 min | < 30 min |

## New decisions
- D-229 arrays and teardrops; D-230 pair names, 51 Ohm, controllers; D-231 phase 51.

## Risks and open points
- CI on main was red from 49/03b to 50/03a and nobody noticed: a test needed a board that only a fetch brings. Fixed; check.sh now
  runs such tests in a copy without the fetched boards as well.
- The count uses the same ball table as init. The table itself agrees with the pin functions of 26 of the 28 memories; two have none.
- Only DDR3 x16 has a ball table. The one DDR4 x16 board was read by its net names → 51/01, 51/02.
- The gate chain has 1.8 min left to its limit.

## Next
- 51/01 DDR3 x8; 51/02 DDR4; 51/03 fourth round; 51/04 gate. Needed from the user: nothing.
