# skewgate progress report — 2026-12-27 — phase 68 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase68_gate.json, CHANGELOG.md.

## Summary
Phase 68 (Faster on large boards) passed its gate: the slowest checks take less time and find the same, the gate chain has room again.
Version 0.24.0. The gate's plain comparison found an older fault: two pads that are apart can count as joined. It comes first in phase 69.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 68/01 to 68/04 | 799785d, 6ee5ea8, a0270ba, 6b6dc39 | see 2026-12-26-phase-68-interim.md |
| 68/05 phase68-gate | cda3779 | gate PASS; phase 69 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1137 fast + 43 kicad, green | 1127 fast + 43 kicad | green |
| Joints on nine boards against all pairs, plainly | 202700, 27154 with an area, all the same | - | the same |
| Overlaps of nets with 105 seeded shorts, against all pairs | 154, all the same | - | the same |
| t1.open_net on a plane of 200,000 corners | 0.6 s | 8 to 9 s | < 3 s |
| Slowest of five checks on the largest boards | 1.5 s | 3.4 s | < 4 s |
| Reports of 247 board files against 0.23.0 (68/04) | all the same | - | the same |
| T1 / T2 wall, reference board | 4.6 s / 9.9 s | 5.1 s / 10.7 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 467 true, 31 undecided, 0 false | 467 true, 31 undecided, 0 false | none false |
| Gates 5, 8-67, wall time | 19.5 min (openEMS result kept) | 29.6 min | < 30 min |

## New decisions
- D-287 joins in blocks; D-288 pairs of parts once; D-289 what a stored gate result depends on; D-290 phase 69.

## Risks and open points
- Two pads: the answer depends on which is asked first, and pads 0.46 mm apart can count as joined, so t1.open_net can miss an open net. No
  net of the nine boards depends on it; nets of 15 of 227 public files do → 69/01.
- The reference board did not get faster. Processors are looked at again at the end of the work (D-274).

## Next
- 69/01 pads that meet; 69/02 files read faster; 69/03 version 0.25.0; 69/04 gate. Needed from the user: nothing.
