# skewgate progress report — 2026-12-08 — phase 4 phase end

## Summary
skewgate ran on its first real board, antmicro/artix-dc-scm (Artix-7 + DDR3, 8 layers, Apache-2.0). Triage found
and fixed several false-alarm causes: copper-overlap connectivity, net-name prefixes, FPGA-to-DRAM endpoints.
Seeded faults are found on four of five fault types. The phase gate is not passed: 33 DDR3 skew findings stay
undecided without FPGA package delays, which only Vivado provides. The owner chose to move on to phase 5.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-choose-reference-board | b9a064b | Owner-approved board fetched at a pinned commit; split-node layer bug fixed. |
| 02-run-and-triage | 128cd61 | 14 false open nets and wrong DDR grouping fixed; every finding triaged. |
| 02b-package-delays (partial) | 50c3e0a | Reads a user-supplied Vivado package-delay CSV; the CSV itself is still missing. |
| 03-seeded-faults | 7a78363 | `skewgate eval`: seeded variants scored against a baseline run. |
| 04-phase4-gate (partial) | aafe9f6 | Gate script plus machine-readable triage; FAIL on 33 undecided findings. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 174 passed, 3 kicad deselected / green | 165 / green | green |
| T1 on reference board (wall, incl. 3.8 s load) | 5.5 s | — | < 10 s |
| T1+T2 on reference board | 10.0 s | — | < 5 min |
| False alarms on reference board | 0 known; 33 undecided | — | 0 |
| Seeded faults detected | 8 / 10 (squeeze 0/2: no spacing rule on this board) | 4/4 fixtures | all |

## New decisions
- D-035–D-041: pinned board fetch; copper-overlap connectivity; `prefixes`/`endpoints`; crosstalk off until K is
  calibrated; user-supplied package-delay CSV; model-level fault seeding; phase 4 closed with its gate open.

## Risks and open points
- 33 undecided skew findings need the owner to run Vivado once (`link_design` + `write_csv`). Then re-run the gate.
- Crosstalk screen calibration: phase 5 adds a field solver (openEMS).
- No spacing rule for this board: the squeeze faults go undetected.

## Next
- phase-5/01-openems-wrapper, then 02 net selection, 03 DDR4 pack, 04 second board, 05 gate.
- Needed from the user: the Vivado package-delay CSV whenever available (optional).
