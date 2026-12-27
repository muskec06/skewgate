# skewgate progress report — 2026-12-27 — phase 69 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase69_gate.json, CHANGELOG.md.

## Summary
Phase 69 (Pads that meet, files read faster) passed its gate. Two pads of a net count as joined only where their copper meets, as in KiCad's
DRC; board files are read in two thirds of the time. Version 0.25.0. The gate found an older fault in the IPC-2581 reader (below).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 69/01 pads-that-meet | 70e6c45 | pads are joined by their shapes, in either order |
| 69/02 files-read-faster | c4e8a48 | the same board models in less time |
| 69/03 release-0250 | c12a680 | version 0.25.0, not published (D-093) |
| 69/04 phase69-gate | fde8828 | gate PASS; phase 70 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1167 fast + 43 kicad, green | 1137 fast + 43 kicad | green |
| Pairs of near pads of a net, nine boards / random | 5618 / 20000, 0 wrong | - | 0 wrong |
| 200 pairs moved 0.02 mm in or apart, KiCad file against KiCad's DRC | all the same | - | the same |
| The same as an IPC-2581 file | all but 7 of the 74 pairs with other corners | - | the same |
| Reading 248 board files, CPU time | 147 s | 214 s | less |
| Largest KiCad file (67 MB) / a 42 MB IPC-2581 file | 1.6 s / 2.3 s | - | < 3 s / < 4 s |
| T1 / T2 wall, reference board | 3.5 s / 9.9 s | 4.6 s / 9.9 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 467 true, 31 undecided, 0 false | 467 true, 31 undecided, 0 false | none false |
| Gates 5, 8-68, wall time | 16.3 min (openEMS result kept) | 19.5 min | < 30 min |

## New decisions
- D-291 pads are joined where their shapes meet; D-292 phase 70.

## Risks and open points
- The IPC-2581 reader takes a quarter of the smaller side for every round corner although the file gives the radius; 94 of 115 public files
  have others. Two pads whose corners almost touch can be judged wrongly → 70/01.
- Processors are looked at again at the end of the work (D-274).

## Next
- 70/01 corner radii; 70/02 version 0.26.0; 70/03 gate. Needed from the user: nothing now; after phase 70 pilot or further checks.
