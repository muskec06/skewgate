# skewgate progress report — 2026-12-24 — phase 48 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase48_gate.json.

## Summary
Phase 48 (release 0.10.0) passed its gate. All 7-series parts are known to `init`. The gate's trial on a real Kintex-7 board
found a fault that was there since phase 3: t2.fpga_pins reported pins that the board leaves open (115 on that board).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 48/01 seven-series | 6613e0c | Kintex-7, Virtex-7 and Spartan-7 in init, one I/O pack |
| 48/02 release-0-10 | 3c222c8 | version 0.10.0 with changelog |
| 48/02b open-pins | 2cbe12b | no finding for FPGA pins left open |
| 48/03 phase48-gate | 22d2cac | gate PASS; phase 49 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 731 fast + 40 kicad | 720 fast + 40 kicad | green |
| T1 / T2 wall, reference board | 7.4 s / 10.3 s | 6.9 s / 10.7 s | < 10 s / < 300 s |
| Kintex-7 board, 282 pins with a fitting standard | 0 findings | 115 | 0 |
| One wrong standard per bank, 8 banks | 8 named alone | - | all |
| Report written by 0.9.0 | read; 8 same, 0 new, gone or changed | - | read |
| Own findings of a tier 2 run, eight boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-47, wall time | 28.5 min | 29.4 min | < 30 min |

## New decisions
- D-221 7-series pack; D-222 open pins; D-223 phase 49.

## Risks and open points
- Boards new to the tool keep showing faults that our fixtures do not → phase 49 looks for them on purpose.
- T1 with a mask range on zynq7035-som took 9.9 s of 10 s on this slow machine (8.1 s before) → its next growth needs a faster solve.
- Not published to a package index (D-093).

## Next
- 49/01 blind runs; 49/02 fixes; 49/03 second round; 49/04 gate. Needed from the user: nothing.
