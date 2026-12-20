# skewgate progress report — 2026-12-20 — phase 24 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase24_gate.json.

## Summary
Phase 24 (ECP5 pins) passed its gate. t2.fpga_pins screens Lattice ECP5 parts: VCCIO per IO_TYPE
(FPGA-TN-02032), LPF pin files beside XDC, and the bank of each ball from the device pinout CSV.
init writes the ecp5 pack and an fpga entry; on butterstick the check skips (no LPF upstream).

## Finished steps (this period, since the interim report)
| Step | Commit | One sentence |
| --- | --- | --- |
| 24/04 phase24-gate | e310d78 | gate PASS; gates 5 and 8-23 rerun and fresh; phase 25 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 371 fast + 12 slow/kicad/package green | 371 + 12 | green |
| ecp5 IO_TYPEs with a cited VCCIO | 28 | 28 | all in TN-02032 Table 3.1 |
| LPF fixture unknown lines | 0 (5 ports) | n/a | 0 |
| Pinout fixture package pick | CABGA381, 100 % cover | n/a | right column |
| butterstick T2 findings | 362; t2.fpga_pins skipped (named reason) | 362 | unchanged |
| Gate chain 5, 8-23 wall time | about 60 min (gate 19: 34 min) | about 90 min | |

## New decisions
- D-128: phase 25 = two ranks (rank-1 groups on butterstick, init per-rank endpoints, branch delay).

## Risks and open points
- Real Lattice pinout CSV layout not verified (synthetic fixture) → owner tries one file.
- butterstick bank VCCIO unscreened until an LPF exists → owner's gateware LPF, optional.
- Gates 22 and 23 matched `includes: [<pack>]` exactly; now a prefix, since ECP5 boards add ecp5.

## Next
- 25/01 second-rank groups on butterstick; 25/02 init per-rank endpoints; 25/03 branch delay
  per rank; 25/04 gate.
- Needed from the user: nothing.
