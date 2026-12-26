# skewgate progress report — 2026-12-26 — phase 67 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase67_gate.json, CHANGELOG.md.

## Summary
Phase 67 (Nothing left unread) passed its gate. Copper per layer, back drills and copper without a net are read, for KiCad files and
IPC-2581. Version 0.23.0. The gate chain has no room left, so the next phase is about time.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 67/01 to 67/04 | 8530092, 23ff4d2, cd8aaf7, 341cd78 | see 2026-12-26-phase-67-interim.md |
| 67/05 phase67-gate | b5bfe11 | gate PASS; phase 68 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1127 fast + 43 kicad, green | 1098 fast + 41 kicad | green |
| Copper said again per layer, nine boards: joined pads, shorts, fills | the same for 14855 pads, 9426 vias | - | the same |
| Vias drilled up to the last layer in use | 3776, no net opened, 1968 stubs shorter | - | none opened |
| Vias drilled too deep and found | 5886 of 5886 | - | all |
| Bridges without a net found, nine boards | 101 of 101 | - | all |
| Written into three files: rings, drills, bridges as kicad-cli names them | 32, 36, 36, all the same | - | the same |
| T1 / T2 wall, reference board | 5.1 s / 10.7 s | 4.3 s / 10.9 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 467 true, 31 undecided, 0 false | 463 true, 31 undecided, 0 false | none false |
| Gates 5, 8-66, wall time | 29.6 min | 26.0 min | < 30 min |

## New decisions
- D-283 copper per layer; D-284 back drills; D-285 copper without a net; D-286 phase 68.

## Risks and open points
- The chain passed its limit by half a minute → 68/03 shortens it; the limit stays.
- Still unread: text and curves on copper; trapezoid pads in t1.short. No real file with padstacks or back drills was seen.
- Processors (STM32MP, Rockchip, i.MX, TI) are looked at again at the end of the work.

## Next
- 68/01 what touches; 68/02 slowest checks; 68/03 gate chain; 68/04 version 0.24.0; 68/05 gate. Needed from the user: nothing.
