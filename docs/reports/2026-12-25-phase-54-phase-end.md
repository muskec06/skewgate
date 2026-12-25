# skewgate progress report — 2026-12-25 — phase 54 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase54_gate.json, CHANGELOG.md.

## Summary
Phase 54 (PolarFire DDR and 0.12.0) passed its gate. DDR3 and DDR4 on PolarFire are checked against Microchip's own limits, version 0.12.0
holds what phases 51 to 54 added, and the gates need over a quarter less time with every check kept.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 54/01 polarfire-ddr | 95d8e10 | packs polarfire-ddr3 and polarfire-ddr4 from the memory controller guide, rev. H |
| 54/02 gate-time | 7065b6c | what must be alone runs first, then all gates in one batch |
| 54/03 release-0120 | e8ca422 | version 0.12.0; the wheel is checked for every pack |
| 54/04 phase54-gate | 2cece27 | gate PASS; phase 55 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 879 fast + 40 kicad, green | 870 fast + 40 kicad | green |
| Limits of the two new packs that differ from the source table | 0 | - | 0 |
| Own findings of eight boards, 0.12.0 against 0.11.0 | the same | - | explained |
| T1 / T2 wall, reference board | 6.0 s / 9.9 s | 6.1 s / 11.3 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-53, wall time | 20.2 min | 28.4 min | < 30 min |

## New decisions
- D-242 phase 54; D-243 order of the gates; D-244 phase 55.

## Risks and open points
- No public PolarFire board with DDR3 or DDR4 was run; the two packs are tested on built boards only.
- With too much at once KiCad's DRC ran into its 300 s limit in a trial of 54/02; the shared runs now come before the gates.
- FPGAs of Intel, Efinix and Gowin still get AMD's limits, with a note that says so.

## Next
- 55/01 sources of other FPGA makers; 55/02 packs; 55/03 sixth blind round; 55/04 gate. Needed from the user: nothing.
