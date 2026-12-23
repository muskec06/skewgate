# skewgate progress report — 2026-12-23 — phase 36 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase36_gate.json.

## Summary
Phase 36 (one signal, Zynq pins) passed its gate. The three gaps the unseen board left open are closed: coupled noise
is followed through series resistors, Zynq-7000 has an I/O pack, and KiCad's silence on rules in ps is announced.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 36/01 noise-through-resistors | fe0dc49 | a signal under several net names is one victim |
| 36/02 zynq7-pack | 5869c64 | supply per I/O standard for the PL banks |
| 36/03 rules-for-older-projects | 2b9fcb0 | emit-kicad warns where KiCad reports nothing |
| 36/04 phase36-gate | ff377e4 | gate PASS; phase 37 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 580 fast + 39 kicad | 559 fast + 38 kicad | green |
| T1 wall, reference board | 7.4 s | 7.4 s | < 10 s |
| T2 wall, reference board | 9.7 s | 10.6 s | < 300 s |
| Own T2 findings, seven boards | 217: 187 true, 30 undecided | same | none open |
| Coupled address length seen, zynq7035-som / zynq7020-som | 2647 / 652 mm | 2 / 489 mm | - |
| Screen below solve, zynq7020-som, 24 nets | none; median 4.4 % against 1.1 % | - | none |
| Screen below solve, zynq7035-som | none; 6 of 48 nets solved, median 18.6 % against 8.9 % | - | none |
| Gate reruns (5, 8-34) | 43 min | 49 min | < 45 min |

## New decisions
- D-177 joined victims; D-178 zynq7 pack; D-179 warning on silent rules; D-180 phase 37.

## Risks and open points
- The crosstalk solve of one address bus takes 13 minutes on four cores -> 37/01.
- t2.fpga_pins on Zynq was run only with pin files made from the boards themselves; no public XDC for them.

## Next
- 37/01 faster solve; 37/02 DCI pins; 37/03 version 0.6.0; 37/04 gate. Needed from the user: nothing.
