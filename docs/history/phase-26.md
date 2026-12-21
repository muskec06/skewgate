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

### 02-per-device-endpoints — done (ad68f7b)
- What exists: skewgate/constraints/init.py (_flyby, _refs_by_net, _natural; runs when _ranks finds none), boards/flyby-fixture/constraints.yaml (init output), docs/triage/flyby-fixture.md/.yaml (1 finding: A2 at U4, true), fixture fixed (lane pads at one x, whole lane 3 +12 mm, In2 GND), tests in test_constraints_init.py / test_flyby_fixture.py
- Next step will use: skewgate/checks/t1/skew.py (rank_branches, members per group), groups ADDR_CMD/_D<n>, CK_pair/_D<n>, DQS<n>_pair and endpoints per lane, rules/ddr3.yaml UG586 source
- Run: uv run pytest -q tests/test_flyby_fixture.py tests/test_constraints_init.py
- Decision: D-134; fixture CK - DQS: +6.4/+6.4/+6.4/-5.6 mm at U2-U5
- Open/problem: t1.skew note lists lane nets "not measured" for DDR3_T2 (no delay limit, endpoints "*")

### 03-ck-to-dqs — done (fa71434)
- What exists: schema Group.clock/min_clock_lag/max_clock_lag, packs.derive_groups pick() for clock, skewgate/checks/t1/skew.py (_clock_lag, _named_delay; note "clock lag (clock minus group, ps)"), ddr3 template dqs_pair, ecp5-ddr3 DQS_pairs clock (note only), init _group_lines(clock, own sources), _rank1
- Next step will use: gate pattern scripts/gate_phase25.py, flyby-fixture triage (3 true findings), tests test_flyby_fixture/test_skew::test_clock_lag
- Run: uv run pytest -q tests/test_skew.py tests/test_flyby_fixture.py tests/test_butterstick_pack.py
- Decision: D-135; lags: fixture +37.2 x3 / -32.0 ps (U5), artix-dc-scm +17.3 / +34.1 ps, butterstick -28.9 to -13.3 ps (not judged)
- Open/problem: butterstick CK0 reaches U11 before its DQS pairs (no Lattice limit cited, reported only)

### 04-phase26-gate — done (a3fd972)
- What exists: scripts/gate_phase26.py -> evals/phase26_gate.json (fixture --check, init per-device groups + compare clean, 3 seeded findings true, butterstick rank 1 unchanged, gates 5/8-25 fresh), report docs/reports/2026-12-20-phase-26-phase-end.md, docs/steps/phase-27/
- Next step will use: scripts/fetch_boards.sh (pinned fetch pattern), boards/README.md, constraints init, docs/triage/<board>.md/.yaml
- Run: uv run python scripts/run_gates.py 26
- Decision: D-136 (phase 27 = fly-by II), D-137 (flyby-fixture guesses verified against the script; gate 8)
- Open/problem: none
