# Phase 26 history

## Phase 26 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-flyby-fixture](../steps/phase-26/01-flyby-fixture.md) | done | 4 DRAMs, 2 seeded faults, DRC clean |
| [02-per-device-endpoints](../steps/phase-26/02-per-device-endpoints.md) | done | fixture: only the seeded U4 stub flagged |
| [03-ck-to-dqs](../steps/phase-26/03-ck-to-dqs.md) | done | fixture DQS3 at U5 flagged (UG586 0-1600 ps) |
| [04-phase26-gate](../steps/phase-26/04-phase26-gate.md) | done | gate PASS |

## Handoff notes

### 01-flyby-fixture — done (a1ad162)
- What exists: scripts/make_flyby_fixture.py (build(), project(), --check; TRUNK, DRAMS, LONG_STUB, DQS_EXTRA) -> boards/flyby-fixture/flyby-fixture.kicad_pcb/.kicad_pro (committed), tests/test_flyby_fixture.py, boards/README.md row
- Next step will use: skewgate/constraints/init.py (_ranks, RANK_SHARE, _group_lines), DDR3_ net names (ddr3 pack: ADDR_CMD rel DDR3_CK, CK_pair), U1 FPGA value "FPGA" (no family: init notes no fpga pack)
- Run: uv run pytest -q tests/test_flyby_fixture.py
- Decision: D-133; lengths: CK to U2-U5 34.1/49.1/64.1/79.1 mm, CK - DQS +8/+8/+8/-4 mm, A2 at U4 +8 mm stub
- Open/problem: x8 DRAMs share no lane nets, so D-130's lane-pad rank test does not see them; 02 must find devices from the address bus
