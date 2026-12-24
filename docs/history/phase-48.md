# Phase 48 — Release 0.10.0

## Handoff notes

### 03-second-round — done (db9f004)
- What exists: docs/triage/blind-runs.md, second round: nine boards, init counted against the DRAM's balls (strobes 10 of 14, before the fixes 10 of 14); docs/reports/2026-12-24-phase-49-interim.md
- Next step will use: constraints/lanes.py `strobe_of`, `_byte`; init.py `_pin_lanes`, `_group_lines`
- Run: the count is a scratch script; 03b brings the ball map into the package
- Decision: none
- Open/problem: on OrangeCrab the lanes of 02b are wrong (strobe names swapped against the balls); 03b must fix it

### 02c-old-files — done (5963d90)
- What exists: note of kicad.drc without a .kicad_pro; init notes on whose limits a memory pack holds and on a plane of the memory's supply (`_supply_plane`), both only without a known FPGA; the refusal of KiCad 5 files names `kicad-cli pcb upgrade`
- Next step will use: docs/triage/blind-runs.md (first-round table), scratch script `cp; kicad-cli pcb upgrade; init; check --tier 2`
- Run: uv run pytest -q tests/test_kicad_drc.py tests/test_bus_names.py
- Decision: none; the ground reference stays the guess (UG583 v1.29 p. 38, item 22: referenced to ground on the PCB)
- Open/problem: findings under default DRC rules are only explained, not left out

### 02b-bus-names — done (5648c96)
- What exists: packs.py `match_net(rx, net, bus, d_is_dq)`, `data_is_d`; init `_dq_prefixes` takes prefixes like `/S0S` and D<n> data when the prefix has addresses; packs know LDQS/UDQS, DQSL/DQSU, DQM<n>, LDM/UDM
- Next step will use: skewgate/board/load.py (version error), checks with kicad-cli DRC, init notes
- Run: uv run pytest -q tests/test_bus_names.py
- Decision: D-225
- Open/problem: H616 DDR3 has data in `/DRAM/` and addresses in `/DRAM/S`: its addresses stay without a group

### 02a-pair-names — done (b17f040)
- What exists: constraints/pairs.py `_side`, `pair_names`, `pair_base` for P/N with or without `_`, number before or after; strobe and clock patterns of five packs
- Next step will use: packs.py `match_net`, `derive_groups`; init.py `_dq_prefixes`, `_has_addresses`
- Run: uv run pytest -q tests/test_pair_signs.py
- Decision: D-224
- Open/problem: init and tier 2 of the eight boards here unchanged; scalingRF 4 of 4, H616 2 of 2 strobes (these through the pins)

### 01-first-round — done (e3031e1)
- What exists: docs/triage/blind-runs.md: seven boards, five problems in order; 0 of 24 DDR3 lanes got their strobe
- Next step will use: constraints/pairs.py `PAIR_SUFFIXES`, constraints/packs.py `derive_groups`, init.py `_dq_prefixes`
- Run: skewgate constraints init <board> --out c.yaml; skewgate check <board> --tier 2 --constraints c.yaml
- Decision: 02 is split into 02a (pair names), 02b (bus names), 02c (KiCad 5, project file, foreign controller)
- Open/problem: five of the seven boards are routed (two of them with open nets); LPDDR4 has no pack

### 03-phase48-gate — done (22d2cac)
- What exists: scripts/gate_phase48.py -> evals/phase48_gate.json PASS; phase-49 step files; report docs/reports/2026-12-24-phase-48-phase-end.md
- Next step will use: `gh api -X GET search/code`, anonymous git clone; `skewgate constraints init`, tier 2
- Run: python3 scripts/run_gates.py 48
- Decision: D-223 (phase 49)
- Open/problem: none

### 02b-open-pins — done (2cbe12b)
- What exists: board/open_pins.py `open_pin_nets`; t2.fpga_pins leaves these nets out (115 I/O pins of the XC7K160T); scripts/gate_phase48.py written, not run in the chain; `shared_runs.within`; tests/data/findings-0.9.0.json (flyby-fixture, code of 0.9.0)
- Next step will use: python3 scripts/run_gates.py 5 and 8-48 after rm -rf out/shared-runs
- Run: uv run pytest -q tests/test_fpga_pins.py
- Decision: D-222
- Open/problem: gate 36 hid this: its XDC named the open pins as ports

### 02-release-0-10 — done (3c222c8)
- What exists: version 0.10.0; CHANGELOG entry; README names the FPGA families; findings.json written by the code of 0.9.0 is read by diff and --previous (artix-dc-scm and zynq7035-som T1: 37 same each; zynq7035-som T2: 43 changed, all plane errors that became warnings, 0 new, 0 gone); package test 1 passed
- Next step will use: scripts/gate_phase44.py `release` and its 0.8.0 reader as model; `shared_runs.timed` for gates 37, 38, 41
- Run: uv run skewgate --version
- Decision: none
- Open/problem: none

### 01-seven-series — done (6613e0c)
- What exists: rules/7series.yaml (kintex7, virtex7, spartan7; UG471 v1.10 Table 1-55 read again, 79 of 79 equal); init.py `FAMILIES` with XC, XA and XQ forms; data-center-dram-tester includes it; check.sh runs the tests in three groups at once
- Next step will use: CHANGELOG.md "Unreleased"; docs/steps/phase-44/03-release-0-9.md
- Run: uv run pytest -q tests/test_zynq7_family_pack.py
- Decision: D-221
- Open/problem: t2.fpga_pins has nothing to judge on data-center-dram-tester without an XDC

## Phase 48 — Release 0.10.0

| Step | State | Commit |
| --- | --- | --- |
| [01-seven-series](steps/phase-48/01-seven-series.md) | done | 6613e0c |
| [02-release-0-10](steps/phase-48/02-release-0-10.md) | done | 3c222c8 |
| [02b-open-pins](steps/phase-48/02b-open-pins.md) | done | 2cbe12b |
| [03-phase48-gate](steps/phase-48/03-phase48-gate.md) | done | 22d2cac |
