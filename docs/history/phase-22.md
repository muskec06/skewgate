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

### 02-init-compare — done (2d8cec7)
- What exists: skewgate/constraints/compare.py (compare(ours, theirs, nets) -> lines; GROUP_FIELDS, LAYER_FIELDS), cli `constraints init BOARD --compare FILE` (_init_compare; exit 0/1/2), tests/test_constraints_compare.py, docs/constraints.md section
- Next step will use: skewgate/board/kicad_drc.py find_kicad_cli, skewgate/sim (openEMS lookup), skewgate/sim/cache.py (cache dir), cli app, tests/test_quickstart.py blocks(), docs/quickstart.md
- Run: uv run pytest -q tests/test_constraints_compare.py
- Decision: D-117; step 04 text: artix keeps one deliberate line (DDR3_CS has no FPGA pin), DDR4 none
- Open/problem: DDR4 tester layers In3/In8/In10 list only GND (VPP) in the file; init sees more plane nets (reported, not changed)

### 03-doctor — done (4f182f1)
- What exists: skewgate/doctor.py (diagnose(constraints, out) -> [Item], Item.line, kicad_version), cli `doctor [--constraints] [--out]`, tests/test_doctor.py, docs/quickstart.md doctor block (tests/test_quickstart.py patches the tool lookups)
- Next step will use: scripts/gate_phase21.py (pattern; quickstart() runs the page's blocks), tests/test_constraints_compare.py GROUPS, cli `constraints init --compare`, scripts/run_gates.py
- Run: uv run pytest -q tests/test_doctor.py tests/test_quickstart.py
- Decision: D-118
- Open/problem: the container's kicad-cli is 9.0.9 while CLAUDE.md names KiCad 10; doctor prints the version but does not judge it

### 04-phase22-gate — done (92d7fd0)
- What exists: scripts/gate_phase22.py -> evals/phase22_gate.json (butterstick init ddr3 + /FPGA-DDR3L/, compare DDR4 0 / artix 1 group line, doctor exit 0, quick start 6/6, gates 5/8-21 fresh), report docs/reports/2026-12-19-phase-22-phase-end.md, docs/steps/phase-23/
- Next step will use: rules/ddr3.yaml (templates, derive), skewgate/constraints/schema.py DeriveMember/Derive/PackFile, skewgate/constraints/packs.py derive_groups + match_net, boards/butterstick/constraints.yaml (Lattice values and sources)
- Run: uv run python scripts/run_gates.py 22
- Decision: D-119 (phase 23 = Second FPGA vendor)
- Open/problem: none
