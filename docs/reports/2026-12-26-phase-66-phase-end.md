# skewgate progress report — 2026-12-26 — phase 66 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase66_gate.json, CHANGELOG.md.

## Summary
Phase 66 (Copper where the file has it) passed its gate. All checks take shifted pads, corner radii and rings per layer as the file has
them, and t1.short looks at pads of a drawn shape. Version 0.22.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 66/01 shifted-pads-and-rings | 1e7810d | one picture of the copper for all checks (D-280) |
| 66/02 drawn-pads-in-shorts | 5d342dd | drawn pads and areas by their outline (D-281) |
| 66/03 release-0220 | 5fa863f | version 0.22.0 with a release note |
| 66/04 phase66-gate | b9d8648 | gate PASS; phase 67 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1098 fast + 41 kicad, green | 1065 fast + 41 kicad | green |
| Pads left out by t1.short on 218 public files and exports | 56 | 8134 | 0 where the file draws them |
| Specks of another net in drawn pads found, nine boards | 106 of 106 | - | all |
| Pad positions moved off their copper, nine boards: joined pads, shorts, fills | the same for 15055 pads | - | the same |
| T1 / T2 wall, reference board | 4.3 s / 10.9 s | 6.2 s / 9.6 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 463 true, 31 undecided, 0 false | 463 true, 31 undecided, 0 false | none false |
| Gates 5, 8-65, wall time | 26.0 min | 19.6 min | < 30 min |

## New decisions
- D-280 one picture of the copper; D-281 drawn pads; D-282 phase 67.

## Risks and open points
- Still read roughly and named in the report: KiCad padstacks, back-drilled vias, curves. Copper without a net is not looked at.
- Processors (STM32MP, Rockchip, i.MX, TI) are looked at again at the end of the work.

## Next
- 67/01 padstacks; 67/02 back drills; 67/03 copper without a net; 67/04 version 0.23.0; 67/05 gate.
