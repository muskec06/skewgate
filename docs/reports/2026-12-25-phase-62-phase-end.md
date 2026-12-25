# skewgate progress report — 2026-12-25 — phase 62 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase62_gate.json, CHANGELOG.md.

## Summary
Phase 62 (Honest connections) passed its gate. Where a board file holds areas without their fill, the report names the nets whose connection
rests on them; until now it said "0 open" there. Net names read as KiCad shows them. Version 0.18.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 62/01 areas-without-fill | 3d65a67 | nets that are complete only over unfilled areas are named (D-268) |
| 62/02 names-as-shown | 66b3446 | EN/PWRON instead of the stored form in reports; "under 0.01 mm" instead of "0.00 mm" (D-269) |
| 62/03 release-0180 | 8fb89b9 | version 0.18.0 with a release note |
| 62/04 phase62-gate | 8c84378 | gate PASS; phase 63 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1016 fast + 41 kicad, green | 1007 fast + 40 kicad | green |
| zynq7020-som without fills: nets KiCad misses / named here | 16 / 16 | 16 / 0 | equal |
| Net names that read as in kicad-cli | 63 of 63 | - | all |
| T1 / T2 wall, reference board | 3.7 s / 12.0 s | 5.1 s / 10.8 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-61, wall time | 24.1 min | 24.6 min | < 30 min |

## New decisions
- D-268 areas without a fill; D-269 names as shown; D-270 phase 63.

## Risks and open points
- Whether a pour would join the named nets is not known; the areas have to be filled in KiCad.
- Packs for processors (STM32MP, Rockchip, i.MX, TI) would widen the product beyond FPGA boards: the owner's decision.

## Next
- 63/01 track stubs; 63/02 public boards; 63/03 version 0.19.0; 63/04 gate. Wanted: processors in scope or not.
