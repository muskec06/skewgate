# skewgate progress report — 2026-12-24 — phase 49 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase49_gate.json, docs/triage/blind-runs.md.

## Summary
Phase 49 (blind runs) passed its gate. Sixteen public boards that nobody had run through skewgate gave no crash, but init found few
of their groups. Name rules helped the boards they were made for and hardly any other; for DDR3 x16 init now reads the memory's balls.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 49/01 to 49/03 | db9f004 | two rounds, three fixes; see the interim report |
| 49/03b memory-balls | e7ecfa4 | the balls count before net names; constraints field `names` |
| 49/03c series-parts | 898ce3b | nets joined by series parts are one signal |
| 49/03d faster-t1 | 8983571 | a board's length graphs are built once |
| 49/04 phase49-gate | dda0eeb | gate PASS; phase 50 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 774 fast + 40 kicad, green | 731 fast + 40 kicad | green |
| First round, strobes / commands: 0.10.0, name rules, balls | 0, 14, 16 of 16 / 24, 101, 128 of 128 | - | all |
| Second round, strobes / commands: 0.10.0, name rules, balls | 10, 10, 12 of 14 / 73, 96, 100 of 124 | - | all |
| Boards here with meaningless net names, groups found again | 45 of 45 | - | all |
| T1 / T2 wall, reference board | 6.2 s / 11.0 s | 7.4 s / 10.3 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, eight boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-48, wall time | 29.3 min | 28.5 min | < 30 min |

## New decisions
- D-224 pair names; D-225 bus names; D-226 balls before names; D-227 values worked out once; D-228 phase 50.

## Risks and open points
- The numbers for "balls" are not blind: that fix was written with both rounds in view → 50/02 counts on new boards.
- One board gets no groups: resistor arrays between memory and controller → 50/01.
- Only DDR3 x16 has a ball table; x8, DDR4 and LPDDR4 still depend on net names.
- T1 with a mask range on zynq7035-som: 7.0 s of 10 s (9.9 s before 49/03d). An earlier gate run failed on this limit.
- Gate runs: the first three failed, two on the 30 min limit of the chain, one on T1. Limits unchanged; independent parts now run side by side.

## Next
- 50/01 resistor arrays; 50/02 third round; 50/03 fixes and 0.11.0; 50/04 gate. Needed from the user: nothing.
