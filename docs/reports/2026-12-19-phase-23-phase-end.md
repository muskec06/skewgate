# skewgate progress report — 2026-12-19 — phase 23 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase23_gate.json, evals/gate_runs.json.

## Summary
Phase 23 (Second FPGA vendor) passed its gate. The Lattice ECP5 DDR3 limits (FPGA-TN-02038) are
a rule pack with x16 L/U lane names; `constraints init` picks it on ECP5 boards instead of the
Xilinx-valued ddr3 pack; butterstick's constraints are built on it with the same 362 T2 findings.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-ecp5-pack | cd03884 | rules/ecp5-ddr3.yaml, 5 cited limits; lane_names and {lane_name} for x16 parts (D-120) |
| 02-init-ecp5 | 1fd9ced | FAMILIES table; ECP5 footprint swaps ddr3 for ecp5-ddr3; --pack still wins (D-121) |
| 03-butterstick-from-pack | 5b2b759 | board file keeps rank-0 ADDR_CMD and DDR3_T2; findings identical (D-122) |
| 04-phase23-gate | see STATUS | Gate 23 PASS; gates 5, 8-22 rerun fresh; phase 24 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 357 fast + 12 slow/kicad/package green | 348 + 12 | green |
| ecp5-ddr3 limits with a source | 5 of 5 | n/a | all |
| butterstick T2 findings, pack vs hand-written | 362 = 362 (40 own, 322 KiCad DRC) | n/a | identical |
| butterstick `--compare` group lines | 2 (rank-1 ADDR_CMD, RST in T2), documented | 3 names missing | documented only |
| Boards whose limits come from packs | 3 of 4 (hdi-fixture hand-written test board) | 2 of 4 | |

## New decisions
- D-120: ecp5-ddr3 pack and DeriveMember.lane_names.
- D-121: init FAMILIES table and vendor memory pack.
- D-122: butterstick constraints on the pack; old file kept as test data.
- D-123: phase 24 = ECP5 pins.

## Risks and open points
- No ECP5 family pack yet: init writes no `fpga:` entry and t2.fpga_pins covers Xilinx only → phase 24.
- An LPF for butterstick needs a redistribution-friendly upstream license (phase-24/03 checks; else skip named).
- Container kicad-cli is 9.0.9; the project targets KiCad 10. T1 margin on the reference board stays small.

## Next
- phase-24: 01 ecp5 family pack (VCCIO per IO_TYPE), 02 LPF reader, 03 butterstick pins + init, 04 gate.
- Needed from the user: nothing.
