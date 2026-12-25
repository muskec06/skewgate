# skewgate progress report — 2026-12-25 — phase 58 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase58_gate.json, CHANGELOG.md.

## Summary
Phase 58 (What the reader leaves out) passed its gate. Copper drawn as graphics, pads of a drawn shape and fills that meet along an edge now
count as connected, and what stays unread is named. Reading 88 public boards a second time, from KiCad's IPC-2581 export, found five more
reader errors, all fixed. Version 0.15.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 58/01 what-is-not-read | 0af9ba5 | drawn copper with a net is read, the rest named (D-255) |
| 58/02 read-them | 7e7019d | custom pads by their shape, pads and fills by their edges (D-256) |
| 58/03 two-readers | 6441b2a | 88 public boards read twice; IPC-2581 shapes, angles, teardrops (D-257) |
| 58/03b release-0150 | e1770d0 | version 0.15.0 with a release note |
| 58/04 phase58-gate | b7d8690 | gate PASS; phase 59 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 963 fast + 40 kicad, green | 938 fast + 40 kicad | green |
| `t1.open_net` errors on 104 public boards that were false | 75 gone | - | none false |
| Public boards with the same tier 1 and 2 findings from both readers | 70 of 88 | 67 | the rest explained |
| Findings of the nine boards here, 0.15.0 against 0.14.0 | the same | the same | the same |
| T1 / T2 wall, reference board | 8.1 s / 12.1 s | 6.4 s / 12.4 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-57, wall time | 28.6 min, full run; 32-58 taken again after a file race in gate 32 | 24.9 min | < 30 min |

## New decisions
- D-255 drawn copper; D-256 custom pads and joints; D-257 IPC-2581 reader, made-up stackups; D-258 phase 59.

## Risks and open points
- artix-dc-scm, the reference board, carries KiCad's own stackup (seven equal dielectrics): its impedance and delay findings rest on it.
- IPC-2581 files from Altium give no pads and vias yet (59/01), negative planes from Allegro name no net (59/02).
- Packs for processors (STM32MP, Rockchip, i.MX) would widen the product beyond FPGA boards: the owner's decision.

## Next
- 59/01 Altium; 59/02 Cadence; 59/03 a DDR3 board from such a file; 59/04 gate. Wanted from the user: processors in scope or not (no hurry).
