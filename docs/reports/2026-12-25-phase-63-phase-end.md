# skewgate progress report — 2026-12-25 — phase 63 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase63_gate.json, CHANGELOG.md.

## Summary
Phase 63 (Copper that leads nowhere) passed its gate. t2.track_stub finds branches of group nets that end free, in a via that nothing else
uses or on the pad of another net, with their length, on files of every tool. Version 0.19.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 63/01 track-stubs | 1f514bf | the check; a warning for branches longer than the track is wide (D-271) |
| 63/02 stubs-on-public-boards | ff536a5 | compared with KiCad's own rule on 104 boards; turned pads, planes without a net and wrong pads |
| 63/03 release-0190 | 2ef256b | version 0.19.0 with a release note |
| 63/04 phase63-gate | 3554603 | gate PASS; phase 64 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1027 fast + 41 kicad, green | 1016 fast + 41 kicad | green |
| Seeded branches found / wrong findings, nine boards | 90 of 90 / 0 | - | all / 0 |
| Public boards without a stub | 64 of 104 | - | - |
| T1 / T2 wall, reference board | 4.2 s / 11.6 s | 3.7 s / 12.0 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-62, wall time | 27.4 min | 24.1 min | < 30 min |

## New decisions
- D-271 no electrical limit for track stubs; D-272 phase 64.

## Risks and open points
- On files with negative planes that have no net, a dead via cannot be told from one on the plane; it is left out.
- Packs for processors (STM32MP, Rockchip, i.MX, TI) would widen the product beyond FPGA boards: the owner's decision.

## Next
- 64/01 margins of skew; 64/02 tier 2 and the page; 64/03 version 0.20.0; 64/04 gate. Wanted: processors in scope or not.
