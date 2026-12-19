# Phase 22 history

## Phase 22 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-hierarchical-nets](steps/phase-22/01-hierarchical-nets.md) | done | butterstick: ddr3 pack, 4 of 7 committed group names |
| [02-init-compare](steps/phase-22/02-init-compare.md) | done | DDR4 0 group lines, artix 1 (DDR3_CS, deliberate) |
| [03-doctor](steps/phase-22/03-doctor.md) | done | container: every tier can run (kicad-cli 9.0.9) |
| [04-phase22-gate](steps/phase-22/04-phase22-gate.md) | done | gate PASS |

## Handoff notes

### 01-hierarchical-nets — done (92f5c09)
- What exists: skewgate/constraints/packs.py match_net(rx, net) -> (match, prefix) (sheet path before the prefix), used by derive_groups and init._dq_prefixes; init note "N nets under prefix ... fit no <pack> pattern"
- Next step will use: skewgate/constraints/init.py build(), packs.resolve(), tests/test_constraints_init.py (PACKED, butterstick case), cli constraints_app
- Run: uv run pytest -q tests/test_constraints_init.py
- Decision: D-116
- Open/problem: butterstick init vs committed groups: same DQ_lane0, DQ_lane1, ADDR_CMD, DDR3_T2, endpoints [U4, U11]; committed only DQS_lanes, DQS_pairs, CK_pairs (LDQS/UDQS, LDM/UDM fit no ddr3 pattern); init only CK_pair. Pack limits are Xilinx MIG; the committed file keeps Lattice limits
