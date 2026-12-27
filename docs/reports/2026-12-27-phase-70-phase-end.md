# skewgate progress report — 2026-12-27 — phase 70 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase70_gate.json, CHANGELOG.md.

## Summary
Phase 70 (Corners of IPC-2581 pads) passed its gate: a pad has the same corners from an IPC-2581 file and from the KiCad file of the same board.
Version 0.26.0. No finding changes on 115 public IPC-2581 files. No next phase is written: the owner chooses a pilot or further checks.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 70/01 corner-radii-of-ipc-2581 | 917c751 | the radius of a round corner is read from the file |
| 70/02 release-0260 | 1b1f0a5 | version 0.26.0, not published (D-093) |
| 70/03 phase70-gate | 008a8a4 | gate PASS |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1175 fast + 43 kicad, green | 1167 fast + 43 kicad | green |
| Pads per layer against the words of the file, 7 exports | 9654, 0 differ | - | 0 differ |
| Of these against the KiCad file | 9283, 0 differ | - | 0 differ |
| 200 pairs of pads moved 0.02 mm, wrong on the IPC-2581 file | 0 | 7 | 0 |
| Public IPC-2581 files with another corner now / with another finding | 78 / 0 of 115 | - | explained |
| Largest KiCad file (67 MB) / a 42 MB IPC-2581 file | 1.8 s / 2.4 s | 1.6 s / 2.3 s | < 3 s / < 4 s |
| T1 / T2 wall, reference board | 3.1 s / 9.2 s | 3.5 s / 9.9 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 467 true, 31 undecided, 0 false | 467 true, 31 undecided, 0 false | none false |
| Gates 5, 8-69, wall time | 20.1 min (openEMS result kept) | 16.3 min | < 30 min |

## New decisions
- none

## Risks and open points
- The last phases found faults that change few findings on public boards; none of them was asked for by a user. A real board of a customer
  would show what is missing in practice → the owner decides.
- Processors are looked at again at the end of the work (D-274).

## Next
- Needed from the user: a pilot on a real board (which one, and who reviews the findings), or further checks.
