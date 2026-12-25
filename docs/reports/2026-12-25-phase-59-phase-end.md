# skewgate progress report — 2026-12-25 — phase 59 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase59_gate.json, CHANGELOG.md.

## Summary
Phase 59 (Files from other tools) passed its gate. IPC-2581 files written by Altium and Cadence Allegro are read with their pads, vias and
negative planes; until now only files from KiCad had been tried. A DDR3 board from Allegro went through `init` and tier 2 without an
edit. Version 0.16.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 59/01, 59/02 altium, cadence | cfe91a7 | pads and vias of Altium files; Allegro's negative planes, turned and C-shaped pads (D-259, D-260) |
| 59/03 ddr-from-ipc | fe827f3 | BeagleBone Black, DDR3, from the .xml to a tier 2 report |
| 59/03b release-0160 | 3ed8e90 | version 0.16.0 with a release note |
| 59/03c pins-without-functions | 23766dd | the processor side of a Zynq-7000 told by its balls (D-261) |
| 59/04 phase59-gate | 7905705 | gate PASS; phase 60 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 982 fast + 40 kicad, green | 963 fast + 40 kicad | green |
| Open nets on nine public Allegro files | 13, each with its cause in the file | 42 | none from the reader |
| Pads read per public Altium file | 17 to 68 | 0 | all in the file |
| Routed length of 52 DDR nets, Allegro file | equal to the file's own lines | - | equal |
| Same packs from the KiCad file and its export, three boards | 3 of 3 | 2 of 3 | 3 of 3 |
| T1 / T2 wall, reference board | 7.3 s / 12.9 s | 8.1 s / 12.1 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-58, wall time | 28.1 min | 28.6 min | < 30 min |

## New decisions
- D-259 Altium's files; D-260 negative planes; D-261 pins without functions; D-262 phase 60.

## Risks and open points
- Tried on public example files, not on a customer's board; none from Xpedition. Loading a large .xml takes 10 to 25 s (60/01).
- Packs for processors (STM32MP, Rockchip, i.MX, TI) would widen the product beyond FPGA boards: the owner's decision.

## Next
- 60/01 faster .xml; 60/02 the file's layer names; 60/03 pin functions from the package file; 60/04 gate. Wanted: processors in scope or not.
