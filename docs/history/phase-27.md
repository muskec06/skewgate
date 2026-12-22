# Phase 27 history

## Handoff notes

### 01a-public-flyby-board — done (268b7b2)
- What exists: scripts/fetch_boards.sh zynq7035-som (yangbrea/zynq7035-hardware som/ @793bfe36), boards/README.md row, docs/triage/zynq7035-som.md (search record, net-tie layout), tests/test_zynq7035_som.py, step files 01b/01c
- Next step will use: skewgate/board/ KiCad reader (footprint `net_tie_pad_groups`, 108 NT* ties), skewgate/checks/t1/skew.py _members (pad-to-pad delay between endpoints)
- Run: uv run pytest -q tests/test_zynq7035_som.py
- Decision: D-138 (board chosen; step 01 split into 01a/01b/01c)
- Open/problem: kicad-cli 9 cannot load the KiCad 10 file (DRC skipped); PL DQ lanes 0-1 +15..+18 ps vs 5 ps without package delay (untriaged until 01c)

### 01b-net-tie-chains — done (0939c57)
- What exists: model Footprint.net_tie_groups + Board.tie_chains(), load._tie_groups, length._chain_length/_stacked (NetLength.ties), skew Member.note names ties, tests/fixtures/builder.py tie(), tests/test_net_ties.py
- Next step will use: net_lengths(board, nets, (driver, dram)) measures `*_TAP0/_TAP1` through ties; init (_flyby, derive regex) must map `PS_DDR_A0_TAP0` etc. to ADDR_CMD per DRAM, both prefixes PS_/PL_
- Run: uv run pytest -q tests/test_net_ties.py tests/test_zynq7035_som.py
- Decision: D-139; zynq A0: U10 41.6 / U9 56.9 mm (PS), U12 46.0 / U13 61.3 mm (PL)
- Open/problem: data-center-dram-tester has 32 tie-chain nets (supply sense), findings unchanged (231)

### 01c-flyby-board-screen — done (97fec3d)
- What exists: Pad.die_delay (load.py), skew.package_delays uses it, boards/zynq7035-som/constraints.yaml (22 groups, endpoints per DRAM, hand-made), docs/triage/zynq7035-som.md/.yaml (14 findings undecided), tests test_die_delay.py, test_zynq7035_som.py::test_screen_is_triaged, step 01d
- Next step will use: init build/_flyby/derive_groups, Board.tie_chains(), the committed zynq constraints as the compare target
- Run: uv run pytest -q tests/test_zynq7035_som.py tests/test_die_delay.py
- Decision: D-140; model vs designer KiCad segment readings -2.5 ps mean, 4.2 ps s.d.
- Open/problem: no limit or verdict can be firmer than that spread; +1V5_DDR_2 C259.1 open in our model, KiCad 10 DRC not available

### 01d-init-tie-chains — done (e40bf3f)
- What exists: rules/zynq-ps-ddr3.yaml (UG933), init: FAMILIES zynq7, PS_PACK, buses(), _chain_bases(), _tap(), _bus_pack(), _tied_buses(); packs.resolve drops notes of replaced groups; boards/zynq7035-som/constraints.yaml = init output (guesses verified)
- Next step will use: rules/ddr4.yaml dqs pair template + derive (clock field as ddr3), UG583 trace-length section, boards/data-center-dram-tester (DDR4 RDIMM)
- Run: uv run pytest -q tests/test_constraints_init.py tests/test_zynq7035_som.py
- Decision: D-141
- Open/problem: the one-bus path is unchanged (multi-bus only with a PS bus or tie-cut trunk); DDR4 tester has buses '' and HR_ that buses() would see

### 02-ddr4-ck-to-dqs — done (9bcf1fb)
- What exists: rules/ddr4.yaml template dqs_pair (clock CK|CK0|CLK|CLK0, -149..1796 ps, UG583 Table 26 p. 54), derive DQS{lane}_pair uses it; 16 t1.clock_lag findings in docs/triage/data-center-dram-tester.yaml (true)
- Next step will use: skew notes "clock lag (clock minus group, ps)", Member/endpoints per group (checks/t1/skew.py), summary.txt / report.html writers, fixtures flyby-fixture (U5) and butterstick (U11, U12)
- Run: uv run pytest -q tests/test_packs.py -k ddr4
- Decision: D-142 (DIMM window +/-150 ps, Table 43, not in the pack)
- Open/problem: clock pick matches only `_P`/`_N` pairs; `CK_T`/`CK_C` boards get the "clock lag not checked" note

### 03-per-device-summary — done (b5c1e7e)
- What exists: report/model.py DeviceRow + Report.devices, skew.device_rows()/_GroupResult/lag_window(), CheckResult.devices, write.device_lines()/device_parts(), HTML "Per device" table
- Next step will use: scripts/gate_phase26.py as the template for gate_phase27.py; run_gates.py 5 8..27; tests test_flyby_fixture::test_device_rows, test_butterstick_pack::test_device_rows
- Run: uv run pytest -q tests/test_flyby_fixture.py tests/test_butterstick_pack.py -k device_rows
- Decision: D-143 (address/command = group name holds ADDR)
- Open/problem: butterstick summary now reaches the 30-line cap (last not-checked lines go to findings.json)

### 04-phase27-gate — done (7da69a5)
- What exists: scripts/gate_phase27.py (public_board, ddr4, per_device, gates) -> evals/phase27_gate.json PASS; phase-28 step files; report docs/reports/2026-12-21-phase-27-phase-end.md
- Next step will use: packs.resolve pick(), skew _refs/_named_delay/_pair_findings (only `_P`/`_N` today), tests/fixtures/builder.py
- Run: cd scripts && uv run python3 gate_phase27.py
- Decision: D-144 (phase 28 = DIMM and naming)
- Open/problem: run gates with `uv run` (compare_triage imports skewgate); gate 16 passed at 9.4 s only on an idle CPU (kicad-cli DRC alone 9.1 s here); kicad-cli 9 cannot load zynq7035-som (KiCad 10)

## Phase 27 — Fly-by II

| Step | State | Commit |
| --- | --- | --- |
| [01a-public-flyby-board](steps/phase-27/01a-public-flyby-board.md) | done | zynq7035-som: 4 DRAMs, 2 buses, net-tie split |
| [01b-net-tie-chains](steps/phase-27/01b-net-tie-chains.md) | done | zynq7035-som fly-by measured through ties |
| [01c-flyby-board-screen](steps/phase-27/01c-flyby-board-screen.md) | done | hand-made constraints; 14 findings, all undecided (model spread) |
| [01d-init-tie-chains](steps/phase-27/01d-init-tie-chains.md) | done | zynq init: compare 0 differences, same 14 findings |
| [02-ddr4-ck-to-dqs](steps/phase-27/02-ddr4-ck-to-dqs.md) | done | ddr4 DQS vs CK -149..1796 ps; 16 findings true |
| [03-per-device-summary](steps/phase-27/03-per-device-summary.md) | done | Report.devices: rows in summary, HTML, JSON |
| [04-phase27-gate](steps/phase-27/04-phase27-gate.md) | done | gate PASS; gates 5, 8-26 fresh |
