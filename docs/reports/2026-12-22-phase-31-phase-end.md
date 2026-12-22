# skewgate progress report — 2026-12-22 — phase 31 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase31_gate.json.

## Summary
Phase 31 (release 0.4.0) passed its gate. Version 0.4.0 holds phases 20-31, and the user documents show its
output, kept in step by tests. Main finding: the crosstalk screen stays off on every board, because no DDR noise
ratio could be cited and because the model takes a pair's smallest gap for its whole coupled length.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 31/01 crosstalk-in-use | 8276a18 | edge rate found, noise ratio not found; trial on the real boards recorded |
| 31/02 docs-pass | b82efba | five documents corrected; review page run and compared by a test |
| 31/03 release-0-4 | 31827ef | version 0.4.0, changelog with behaviour changes first |
| 31/04 phase31-gate | 6454def | gate PASS; run times renewed; phase 32 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 491 fast + 14 slow/kicad/package green | 474 fast + 13 | green |
| T1 wall, reference board / with a mask range (4 ends) | 6.0 s / 7.1 s | 6.4 s / 8.0 s | < 10 s |
| T2 / T3 run time, reference board | 18.2 s / 622.6 s | 13.9 s / 426.7 s (phase 28) | < 5 min / hours |
| Own T2 findings on six boards | 195: 167 true, 28 undecided | 195: 167 / 28 | none open |
| Nets over a 5 % trial limit, screen / 2D solve | artix 18 / 15 of 18, tester 63 / 13 of 64 | - | recorded |

## New decisions
- D-158 crosstalk screen stays off, reason recorded; D-159 phase 32.

## Risks and open points
- Run times differ by about a third between containers (kicad-cli and openEMS too) → compare within a run only.
- `emit-kicad` / `emit-altium` leave out pack-derived limits → 32/03.
- 27 findings of zynq7035-som wait for the mask thickness of a made board.

## Next
- 32/01 screen per piece; 32/02 the same in tier 3; 32/03 emit with the board; 32/04 gate.
- Needed from the user: nothing.
