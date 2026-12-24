# skewgate progress report — 2026-12-24 — phase 47 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase47_gate.json.

## Summary
Phase 47 (UltraScale+) passed its gate. `init` now knows UltraScale and UltraScale+ parts, takes their DDR limits from UG583 and
their I/O standards from UG571, and understands names as real designs have them (`+`/`-`, `#`, strobes named after the chip).
The evidence is a synthetic board plus one trial outside the repo: no licensed real board was found.

## Finished steps (this period, after the interim report)
| Step | Commit | One sentence |
| --- | --- | --- |
| 47/03 ultrascale-board | a5aad49 | synthetic Zynq UltraScale+ board, two DDR4 buses, four seeded faults |
| 47/04 phase47-gate | 3a4de23 | gate PASS; phase 48 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 720 fast + 40 kicad | 717 fast | green |
| T1 / T2 wall, reference board | 6.9 s / 10.7 s | 5.1 s / 8.1 s | < 10 s / < 300 s |
| Seeded faults, mpsoc-fixture | 4 of 4, nothing else | - | 4 |
| Each net longer in turn | 86 of 86 named alone | - | all |
| Each port with a wrong standard in turn | 52 of 52 named alone | - | all |
| Own findings of a tier 2 run, eight boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-46, wall time | 29.4 min | 27.0 min | < 30 min |

## New decisions
- D-219 phase 48; D-220 gates share test results; D-213 to D-218 are in the interim report.

## Risks and open points
- bbenchoff/UltrascaleSBC would be the real board, but has no license → asking its author is the owner's choice.
- The gate chain missed its 30 min limit three times (36.8, 38.6, 30.7 min; nothing else failed) and passed the fourth time.
  The machine was slower than the day before; the code of phase 46 was as slow. The margin is small.
- The trials run on a board drawn by the author of the checks; they show recall, not how well the packs suit a real design.

## Next
- 48/01 all 7-series parts; 48/02 release 0.10.0; 48/03 gate. Needed from the user: nothing.
