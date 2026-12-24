# skewgate progress report — 2026-12-24 — phase 47 interim

## Summary
UltraScale and UltraScale+ parts now have an I/O pack and DDR3/DDR4 defaults from `init`. A trial on one real design outside
the repo showed that init did not understand its net names; two steps were added for that. This report is two steps late
(due at 4 finished steps).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 47/01 | e70c09d | I/O standards of UG571 Table 1-77 as a pack (73 entries) |
| 47/02 | f3c740f | init picks the family and its DDR packs for UltraScale parts |
| 47/02b | 590cd0e | two memory buses may use one pack |
| 47/03a | 0f7d577 | pairs named `+`/`-`, active-low names with `#`, planes with a few short tracks |
| 47/03b | d34135d | strobe and mask of a lane from the memory's pins |
| 47/03 | a5aad49 | synthetic Zynq UltraScale+ board with four seeded faults |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | see the check of this commit; last: 717 passed | 676 (47/01) | green |
| T1 run time on reference board | not measured (gate 47) | 5.1 s | < 10 s |
| T2 run time on reference board | not measured (gate 47) | 8.1 s | < 5 min |
| False alarms on known-good board | none on mpsoc-fixture; others at the gate | 0 | 0 |
| Seeded faults detected | 4 of 4 on mpsoc-fixture | — | all |

## New decisions
- D-213 to D-216: UltraScale pack, DDR3 pack, several prefixes per pack, pair signs
- D-217: strobes by memory pins, not FPGA pins
- D-218: a synthetic board, because the only routed open one has no license

## Risks and open points
- The fixture was drawn by the author of the checks → a real, licensed board would be better evidence (owner)
- Spartan UltraScale+ XP5IO banks are not covered

## Next
- 47/04 phase gate, release 0.10.0
- Needed from the user: nothing
