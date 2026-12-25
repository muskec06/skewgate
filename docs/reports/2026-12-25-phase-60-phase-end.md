# skewgate progress report — 2026-12-25 — phase 60 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase60_gate.json, CHANGELOG.md.

## Summary
Phase 60 (Everyday use with other tools) passed its gate. Files load in half the time or less, reports on IPC-2581 files name copper layers
as the file does, and t2.fpga_pins takes missing pin functions from the maker's package file.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 60/01 ipc-speed | 4061cad | boards load two to five times faster, the models are the same |
| 60/02 names-of-the-file | b13d91b | text, page and `diff` in the layer names of the file; constraints.yaml takes either (D-263) |
| 60/03 functions-from-the-package-file | 7333cfc | t2.fpga_pins on boards that name balls alone; no false clock errors there (D-264) |
| 60/04 phase60-gate | 598ea0a | gate PASS; phase 61 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 998 fast + 40 kicad, green | 982 fast + 40 kicad | green |
| Loading BeagleBone Black (.xml, 43 MB) | 2.8 s | 8.3 s | tier 1 under 10 s |
| Loading an .xml of 8111 pads | 5.0 s | 22.7 s | - |
| Loading artix-dc-scm (.kicad_pcb) | 2.2 s | 4.5 s | - |
| Findings with renamed layers, two boards | same 73 and 34 | - | same |
| T1 / T2 wall, reference board | 4.4 s / 12.1 s | 7.3 s / 12.9 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-59, wall time | 25.9 min | 28.1 min | < 30 min |

## New decisions
- D-263 layer names; D-264 pin functions from a file; D-265 phase 61.

## Risks and open points
- The Lattice function table was tried on a made-up file only. A finding's y still has the opposite sign of the file's (61/01).
- Packs for processors (STM32MP, Rockchip, i.MX, TI) would widen the product beyond FPGA boards: the owner's decision.

## Next
- 61/01 coordinates of the file; 61/02 large boards; 61/03 version 0.17.0; 61/04 gate. Wanted: processors in scope or not.
