# skewgate progress report — 2026-12-20 — phase 24 interim

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last eval result.

## Summary
t2.fpga_pins now screens Lattice ECP5 parts: VCCIO per IO_TYPE from FPGA-TN-02032, LPF pin files,
and the bank of each ball from the device pinout CSV. init writes the ecp5 pack and an fpga entry on
ECP5 boards. butterstick names U4 as ecp5, but no LPF is published upstream, so the check skips there.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 24/01 ecp5-family-pack | b7196b3 | rules/ecp5.yaml: 28 IO_TYPEs with VCCIO, cited to TN-02032 rev 1.4 |
| 24/02a lpf-reader | 6384a37 | LPF reader; the LPF fixture gives the XDC fixture's 4 findings |
| 24/02b ecp5-pinout-banks | e6c7f5b | ball-to-bank map from the pinout CSV, package column by >= 90 % cover |
| 24/03 butterstick-pins | 7a0d197 | init writes ecp5 + fpga entry; butterstick fpga U4, 0 new T2 rows |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 371 fast + 12 slow/kicad/package green | 357 + 12 | green |
| ecp5 IO_TYPEs with a cited VCCIO | 28 | n/a | all in TN-02032 Table 3.1 |
| butterstick T2 findings | 362 (unchanged; t2.fpga_pins skipped) | 362 | identical |
| Boards whose fpga entry names a family pack | 2 of 4 (artix-dc-scm, butterstick) | 1 of 4 | |

## New decisions
- D-124: ECP5 family pack from FPGA-TN-02032; step 02 split into 02a/02b.
- D-125: LPF reader; FpgaSpec.lpf (xdc or lpf, not both).
- D-126: pinout CSV read by column name; IoStandards.io_pin; 90 % package cover.
- D-127: init writes ecp5 + fpga entry; butterstick fpga entry without lpf.

## Risks and open points
- Real Lattice pinout CSV layout not verified here (synthetic fixture) → owner tries one file.
- butterstick has no LPF upstream → bank VCCIO not screened there until the owner adds gateware LPF.
- Gates 5, 8-23 are stale after code changes → rerun at the phase-24 gate (about 1.5 h).

## Next
- 24/04 phase-24 gate: rerun gates, phase-end report, phase-25 proposal.
- Needed from the user: nothing (optional: an ECP5 pinout CSV and the board's LPF to try the check).
