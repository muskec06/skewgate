# skewgate progress report — 2026-12-25 — phase 61 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase61_gate.json, CHANGELOG.md.

## Summary
Phase 61 (Places, sizes, release) passed its gate. Reports on IPC-2581 files give places in the coordinates and unit of the file, the largest
public boards at hand stay within the time budgets, and the changes since 0.16.0 are version 0.17.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 61/01 places-of-the-file | dded0ba | y pointing up, mm, inch or mil as the file is written (D-266) |
| 61/02 large-boards | 3399d2c | six files of 3400 to 8100 pads timed; t1.open_net and t1.stale_fill faster with the same findings |
| 61/03 release-0170 | 4c7d3fd | version 0.17.0 with a release note |
| 61/04 phase61-gate | f21131f | gate PASS; phase 62 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1007 fast + 40 kicad, green | 998 fast + 40 kicad | green |
| Tier 1 on the largest file (8111 pads) | 6.9 s | 9.0 s | < 10 s |
| Tier 2 on the slowest public board | 74 s, 73 s of it KiCad's DRC | - | < 300 s |
| Two checks on 9560 pads | 2.2 s | - | < 10 s |
| T1 / T2 wall, reference board | 5.1 s / 10.8 s | 4.4 s / 12.1 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-60, wall time | 24.6 min | 25.9 min | < 30 min |

## New decisions
- D-266 places of the file; D-267 phase 62.

## Risks and open points
- On KiCad boards without stored fills "0 open" assumes that the areas are poured, and the report does not say so (62/01).
- Packs for processors (STM32MP, Rockchip, i.MX, TI) would widen the product beyond FPGA boards: the owner's decision.

## Next
- 62/01 areas without a fill; 62/02 names as shown; 62/03 version 0.18.0; 62/04 gate. Wanted: processors in scope or not.
