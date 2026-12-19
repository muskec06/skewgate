# Phase 23 history

## Phase 23 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-ecp5-pack](steps/phase-23/01-ecp5-pack.md) | done | butterstick: 5 of 6 pack groups equal the hand-written ones |
| [02-init-ecp5](steps/phase-23/02-init-ecp5.md) | done | butterstick: ecp5-ddr3, all 7 group names as committed |
| [03-butterstick-from-pack](steps/phase-23/03-butterstick-from-pack.md) | done | 362 T2 findings identical; 2 board groups left |
| [04-phase23-gate](steps/phase-23/04-phase23-gate.md) | done | gate PASS |

## Handoff notes

### 01-ecp5-pack — done (cd03884)
- What exists: rules/ecp5-ddr3.yaml (templates dq_lane, dqs_lanes, dqs_pairs, addr_cmd, ck_pairs; FPGA-TN-02038 rev 2.1), DeriveMember.lane_names + {lane_name} in relative_to (skewgate/constraints/schema.py, packs.py derive_groups), tests/test_ecp5_pack.py
- Next step will use: skewgate/constraints/init.py (FPGA_PARTS, MEMORY_PACKS, memory_pack, build), tests/test_constraints_init.py butterstick case, tests/test_constraints_compare.py
- Run: uv run pytest -q tests/test_ecp5_pack.py
- Decision: D-120
- Open/problem: pack ADDR_CMD takes both ranks (CS1/CKE1/ODT1); butterstick's file measures rank 0 only, step 03 keeps that as a board entry

### 02-init-ecp5 — done (1fd9ced)
- What exists: skewgate/constraints/init.py FAMILIES (Family: label, part, pack, memory), vendor memory pack swap (ecp5 ddr3 -> ecp5-ddr3), no fpga entry without a family pack; tests in test_constraints_init.py (butterstick, forced pack), test_constraints_compare.py GROUPS butterstick; docs/constraints.md pack table
- Next step will use: boards/butterstick/constraints.yaml, cli `constraints init --compare`, `skewgate check --tier 2`, docs/triage/butterstick.md
- Run: uv run pytest -q tests/test_constraints_init.py tests/test_constraints_compare.py
- Decision: D-121; scripts/gate_phase22.py accepts ddr3 or ecp5-ddr3 for butterstick (behaviour moved on)
- Open/problem: butterstick --compare: 2 group lines left (ADDR_CMD rank 1 nets; DDR3_T2 lists RST, the pack does not)

### 03-butterstick-from-pack — done (5b2b759)
- What exists: boards/butterstick/constraints.yaml (includes ecp5-ddr3; board groups ADDR_CMD rank 0, DDR3_T2), tests/data/butterstick-hand-written.yaml (old file), tests/test_butterstick_pack.py (equal T2 findings), docs/triage/butterstick.md note
- Next step will use: scripts/gate_phase22.py (pattern), tests/test_butterstick_pack.py, rules/ecp5-ddr3.yaml, cli `constraints init --compare`, scripts/run_gates.py
- Run: uv run pytest -q tests/test_butterstick_pack.py
- Decision: D-122; finding sources differ only in "file header" -> "pack header"
- Open/problem: --compare on butterstick: ADDR_CMD rank-1 nets and DDR3_T2 RST remain (documented)

### 04-phase23-gate — done (591678b)
- What exists: scripts/gate_phase23.py -> evals/phase23_gate.json (ecp5-ddr3 5/5 cited limits, init picks it, butterstick 362 T2 findings identical to the hand-written file, 2 documented compare lines, gates 5/8-22 fresh), report docs/reports/2026-12-19-phase-23-phase-end.md, docs/steps/phase-24/
- Next step will use: rules/artix7.yaml (io_standards pattern), skewgate/constraints/schema.py IoStandards (vcco, pin functions), skewgate/checks/t2/fpga_pins.py, skewgate/board/xdc.py
- Run: uv run python scripts/run_gates.py 23
- Decision: D-123 (phase 24 = ECP5 pins)
- Open/problem: none
