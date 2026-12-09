# skewgate progress report — 2026-12-09 — phase 8 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase8_gate.json.

## Summary
Phase 8 (field validation) passed its gate. Every rule-pack limit has now been read word for
word from the vendor PDFs (AMD UG586/UG583/UG471, Lattice FPGA-TN-02038), or accepted as a
screening value by the owner's delegated decision. The ddr4 pack was corrected where it
differed from UG583. Gates 5 and 6 pass; gate 4 is accepted with 33 package-delay rows left
undecided.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 03b-coupled-line-solver | b3031f2 | 2D coupled-line solve, within 0.5 % of Cohn; gate 5 part 3 runs |
| 01-pack-source-check | b06ec1e | Packs verified from vendor PDFs; ddr4 corrected (10 ps, 2 ps, 39/76 ohm) |
| 03-close-open-gates | 97b8e21 | Gates 5 and 6 PASS; gate 4 accepted (D-062) |
| 05-phase8-gate | 97b8e21 | Gate 8 PASS; phase 9 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 235 passed + 11 slow/kicad / green | 235 / green | green |
| Unverified limits | 0 of 21 (13 page-verified, 8 accepted) | 21 | 0 |
| Gate 5 (DDR4, T1–T3) | PASS, 374 s, 13 true / 0 false | 52 true / 0 false | PASS |
| Crosstalk screen / solve (3 DQ sections) | 30–36 % / 6.7–8.7 % | n/a | screen >= solve |
| ButterStick tiers 1–3 | 6.4 s, 40 true / 0 false | same | 0 false |
| Gate 8 | PASS | FAIL | PASS |

## New decisions
- D-060: crosstalk sections are solved by our own 2D electrostatic solver, not openEMS.
- D-061: reading the vendor PDF word for word counts as verification; ddr4 corrected to UG583 v1.29.
- D-062: owner-delegated acceptance of screening values and of gate 4 with package-delay rows undecided.
- D-063: phase 9 = Accuracy.

## Risks and open points
- The DDR4 pack follows UG583 (UltraScale); the DDR4 board's Kintex-7 has no MIG DDR4 support.
  This is the closest vendor guidance, and the pack header says so.
- The 33 artix-dc-scm rows need Vivado package delays → whenever the owner can export `pkg_delays.csv`.
- 8 accepted limits are skewgate screening values, not vendor numbers; reports still cite them as such.

## Next
- Phase 9: crosstalk screen calibration; segment impedance targets; broadside coupling; HDI board; gate.
- Needed from the user: nothing blocking (optional: Vivado `pkg_delays.csv` for the artix board).
