# Phase 8 — Field validation (handoff notes moved from STATUS)

### 01-pack-source-check — partial (a1783c4)
- What exists: docs/triage/pack-sources.md (status per pack limit), rules/ddr3.yaml sources for DQ-DQS and addr-CK now UG586 v4.2 "DDR3 SDRAM, Trace Lengths"
- Next step will use: owner's PDF copies of UG586/UG583/UG471 to confirm values
- Run: uv run skewgate constraints validate boards/artix-dc-scm/constraints.yaml
- Decision: D-053 (phase 8 chosen); values only corroborated, `verified` stays false
- Open/problem: docs.amd.com renders by script; DDR3 pair skew 2 ps and impedances not found on the pages read
- Left: verbatim confirmation of every row; UG583 and UG471 not read

### 02-tool-environment — done (2cd59e8)
- What exists: scripts/install_tools.sh (kicad 9.0.9 PPA, openEMS → /opt/openEMS), docs/tooling.md; ipc2581 `_net_renames`
- Next step will use: out/ipc-cache/artix-dc-scm-*.xml (20 min export), tests/test_reader_equivalence.py, scripts/gate_phase5.py/gate_phase6.py
- Run: bash scripts/install_tools.sh && bash scripts/setup.sh
- Decision: D-054 (cloud env tools), D-055 (ButterStick approved), D-056 (KiCad 9 export quirks)
- Open/problem: artix-dc-scm equivalence: IPC reader finds 2404 of 2468 pads; KiCad 9 stack shifted by one

### 03-close-open-gates — partial (c145c24)
- What exists: gate 6 PASS; gate 5 parts 1-2 pass (Z0 0.65 % off, 52 true / 0 false, T1-T3 379 s); sim/openems.py `z0_line`, `solved_z0`, graded `mesh`; graph `_in_zone`; IPC refdes/pin suffix undo
- Next step will use: scripts/fetch_boards.sh pattern, docs/triage/*.yaml format, rules/ddr3.yaml (ButterStick has DDR3L)
- Run: uv run python scripts/gate_phase5.py && uv run python scripts/gate_phase6.py
- Decision: D-057 (T3 Z0 method), D-058 (zone reach; kicad.* filters)
- Open/problem: closed-form Z0 ignores copper thickness (t/h 0.47 on DDR4 board: 64 vs ~56 ohm)
- Left: gate 5 part 3 needs a coupled-line solver (new check, owner to accept or schedule); gate 4 needs pkg_delays.csv; seeded squeeze 0/2 (unchanged)

### 04a-third-board-add — done (684f2c5)
- What exists: boards/butterstick via scripts/fetch_boards.sh (CERN-OHL-1.2), load.py MIN_VERSION 20211014 (KiCad 6), equivalence test covers it
- Next step will use: rules/ddr3.yaml derive regexes, boards/artix-dc-scm/constraints.yaml as model, docs/triage/*.yaml format
- Run: uv run skewgate lengths boards/butterstick/ButterStick.kicad_pcb --net-pattern '/FPGA-DDR3L/DQ*'
- Decision: D-059 (KiCad 6 accepted)
- Open/problem: net names /FPGA-DDR3L/LDQS_P etc. do not match the ddr3 pack derive; Lattice limits not sourced yet

### 04b-third-board-triage — done (a68e796)
- What exists: boards/butterstick/constraints.yaml (Lattice FPGA-TN-02038 limits, mil→ps at 6.5 ps/mm), docs/triage/butterstick.{md,yaml} (40 true / 0 false), graph via-pad overlap (inscribed circle)
- Next step will use: scripts/gate_phase7.py as model, evals/*.json, docs/triage/*.yaml
- Run: uv run skewgate check boards/butterstick/ButterStick.kicad_pcb --tier 3 --constraints boards/butterstick/constraints.yaml
- Decision: D-058 extended (via ring overlapping a pad joins it)
- Open/problem: second rank (U12) not measured; no Lattice impedance target, so T3 skips
