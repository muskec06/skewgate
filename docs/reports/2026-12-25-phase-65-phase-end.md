# skewgate progress report — 2026-12-25 — phase 65 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase65_gate.json, CHANGELOG.md.

## Summary
Phase 65 (Files without a DRC) passed its gate. The new tier 1 check t1.short names tracks, vias and pads of two nets that touch, on KiCad
files and on IPC-2581 files, which no DRC here can read. Version 0.21.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 65/01 shorts | 632b860 | t1.short; the nine boards give what KiCad's shorting_items gives (D-277) |
| 65/02 shorts-on-public-boards | 9cba863 | 102 public boards against KiCad; pad offsets and rings per layer are read (D-278) |
| 65/03 release-0210 | a940873 | version 0.21.0 with a release note |
| 65/04 phase65-gate | 7332eac | gate PASS; phase 66 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1065 fast + 41 kicad, green | 1039 fast + 41 kicad | green |
| Seeded shorts found, nine boards | 105 of 105 | - | all |
| Public boards: pairs of nets named by KiCad and skewgate / by one alone, with a cause outside the check | 86 / 26 | - | none without |
| T1 / T2 wall, reference board | 6.2 s / 9.6 s | 4.5 s / 9.3 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 463 true, 31 undecided, 0 false | 461 true, 31 undecided, 0 false | none false |
| Gates 5, 8-64, wall time | 19.6 min, openEMS result kept (D-275) | 18.9 min | < 30 min |

## New decisions
- D-277 the check; D-278 what counts as touching, copper as the file has it; D-279 phase 66.

## Risks and open points
- Not looked at: pads of a drawn shape (the note counts them), copper without a net, clearances on files of other tools.
- KiCad 9 and 10 write turned pads with an offset to a wrong place in IPC-2581; use the .kicad_pcb for KiCad boards.
- Processors (STM32MP, Rockchip, i.MX, TI) are looked at again at the end of the work.

## Next
- 66/01 shifted pads and rings for every check; 66/02 drawn pads; 66/03 version 0.22.0; 66/04 gate.
