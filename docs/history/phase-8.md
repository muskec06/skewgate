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

## Phase 8 — Field validation

| Step | State | Commit |
| --- | --- | --- |
| [01-pack-source-check](steps/phase-8/01-pack-source-check.md) | done (packs verified; board limits accepted, D-062) | 97b8e21 |
| [02-tool-environment](steps/phase-8/02-tool-environment.md) | done | 2cd59e8 |
| [03-close-open-gates](steps/phase-8/03-close-open-gates.md) | done (gates 5, 6 PASS; 4 accepted, D-062) | 97b8e21 |
| [03b-coupled-line-solver](steps/phase-8/03b-coupled-line-solver.md) | done | b3031f2 |
| [04a-third-board-add](steps/phase-8/04a-third-board-add.md) | done | 684f2c5 |
| [04b-third-board-triage](steps/phase-8/04b-third-board-triage.md) | done | a68e796 |
| [05-phase8-gate](steps/phase-8/05-phase8-gate.md) | done (gate PASS) | 97b8e21 |


## Handoff notes at phase end

### 01-pack-source-check — partial (b06ec1e)
- What exists: docs/triage/pack-sources.md (verbatim reads of UG586 v4.2, UG583 v1.29, UG471 v1.10), rules/{ddr3,ddr4,artix7}.yaml verified/corrected
- Next step will use: owner answers for board limits; `python3 scripts/gate_phase8.py`
- Run: uv run pytest -q tests/test_packs.py
- Decision: D-061 (verbatim PDF read verifies; ddr4 corrected to 10 ps / 2 ps / 39-76 ohm)
- Open/problem: DDR3 2 ps pair limit not in UG586; DDR3 impedance tolerance not on page; 39 DDR4 lane findings (5-10 ps) dropped
- Left: owner: 10 board-level limits, DDR3 pair/tolerance rows

### 03b-coupled-line-solver — done (b3031f2)
- What exists: skewgate/sim/coupled.py (CoupledLine, solve_coupled, solve_extrapolated → CoupledResult.kb/z_even/z_odd), select.coupled_line_from_board, t3.field_solve crosstalk findings, gate 5 part 3
- Next step will use: `solve_extrapolated(CoupledLine(w, gap, h, er, copper, top))`; Section.coupled/factor/group
- Run: uv run pytest -q -m slow tests/test_coupled.py && uv run python scripts/gate_phase5.py
- Decision: D-060 (own 2D solve, not openEMS, for crosstalk)
- Open/problem: T2 screen about 4x above the solve on DDR4 DQ (calibration candidate); gate 5 PASS (T1-T3 381 s, 52 true / 0 false, part 3 3/3); gate 8 FAIL only on owner items (21 limits, gate 4)

### 05-phase8-gate — partial (ba6970e)
- What exists: scripts/gate_phase8.py → evals/phase8_gate.json: FAIL (packs 21 limits unverified; gate 4 open; gate 5 part 3 n/a; gate 6 PASS; ButterStick 40 true / 0 false, 6.4 s)
- Next step will use: owner answers; then `uv run python scripts/gate_phase{4,5,6,8}.py`
- Run: uv run python scripts/gate_phase8.py
- Decision: none
- Open/problem: board-level "skewgate triage screen" limits can only be accepted by the owner, not verified from a document
- Left: owner verifies pack limits (01); Vivado CSV → phase-4/02b; gate 5 part 3 needs a coupled-line solver (new check) or owner acceptance; phase report and phase 9 proposal after the gate

### 03b-coupled-line-solver — done (b3031f2)
- What exists: skewgate/sim/coupled.py (CoupledLine, solve_extrapolated → kb), select.coupled_line_from_board, t3.field_solve crosstalk findings
- Decision: D-060
### 05-phase8-gate — done (f0b7831)
- What exists: scripts/gate_phase8.py (gate 4 acceptance rule) → evals/phase8_gate.json PASS; all 21 limits verified/accepted; phase 9 step files; report docs/reports/2026-12-09-phase-8-phase-end.md
- Next step will use: skewgate/sim/coupled.py `solve_extrapolated`, skewgate/checks/t2/crosstalk.py `Coupling.estimate_pct`, scripts/gate_phase5.py part 3
- Run: uv run python scripts/gate_phase8.py
- Decision: D-062 (owner-delegated acceptance), D-063 (phase 9 = Accuracy)
- Open/problem: 33 package-delay rows undecided on artix-dc-scm

### 01-pack-source-check — done (b06ec1e)
- What exists: docs/triage/pack-sources.md, rules/{ddr3,ddr4,artix7}.yaml verified/corrected from vendor PDFs
- Decision: D-061
