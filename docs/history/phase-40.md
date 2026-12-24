# Phase 40 — Solved on every change

## Handoff notes

### 04-phase40-gate — done (5940cf4)
- What exists: scripts/gate_phase40.py -> evals/phase40_gate.json PASS; phase-41 step files; report docs/reports/2026-12-23-phase-40-phase-end.md
- Next step will use: checks/t2/impedance.py `_solve_outer`, `_solve_differential`; sim/select.py `impedance_candidates`; sim/outer_speed.py `SolvedDelays.corners`, `tolerance`; sim/microstrip.py `outer_section`, `line_z0`, `pair_zdiff`
- Run: python3 scripts/run_gates.py 40
- Decision: D-195 (phase 41)
- Open/problem: none

### 03-triage-upkeep — done (69bd9f0)
- What exists: report/baseline.py `retire_triage`, `rename_triage`, `renamed`, `update_triage` -> `TriageUpdate`; CLI `triage retire`, `triage rename`; 40 rows of the DDR4 tester retired
- Next step will use: scripts/gate_phase29.py `tier2_runs`, scripts/compare_triage.py, scripts/gate_phase39.py `every_section`, scripts/gate_phase38.py `solved_crosstalk`
- Run: uv run skewgate triage retire <findings.json> <triage.yaml> --reason "..."
- Decision: D-194

### 02-crosstalk-under-mask — done (389c351)
- What exists: sim/microstrip.py `pair_kb`; `CoupledLine.mask/mask_eps_r` (sim/noise.py `piece_line`, `_kb`); `PartLines(board, mask)`; KB_TABLE bare and masked; impedance and crosstalk read `solder_mask` of the constraints
- Next step will use: report/baseline.py `load_triage`, `compare`; the `triage` commands in cli.py; scripts/compare_triage.py; docs/triage/*.yaml; docs/review.md
- Run: uv run python3 scripts/calibrate_crosstalk.py --check
- Decision: D-193
- Open/problem: outer broadside pieces are solved without mask

### 01-impedance-in-tier-2 — done (280a2d5)
- What exists: checks/t2/impedance.py (`impedance`, `for_openems`, `subject`, `shared`); sim/select.py `impedance_sections`, `via_stub_sections`; checks/t3/field_solve.py without process pool; 42 triage rows renamed; gates 11, 18, 19, 38, 39 follow
- Next step will use: sim/noise.py `cross_section`, `solve_part`, `kb_bound`; sim/microstrip.py `_capacitance(section, odd, air, level)`, `outer_section(..., gap)`; scripts/calibrate_crosstalk.py; scripts/gate_phase38.py `solved_crosstalk`
- Run: uv run skewgate check <board> --tier 2 --constraints <c.yaml>
- Decision: D-192
- Open/problem: gates not run on this code yet (40/04)

## Phase 40 — Solved on every change

| Step | State | Commit |
| --- | --- | --- |
| [01-impedance-in-tier-2](steps/phase-40/01-impedance-in-tier-2.md) | done | 280a2d5 |
| [02-crosstalk-under-mask](steps/phase-40/02-crosstalk-under-mask.md) | done | 389c351 |
| [03-triage-upkeep](steps/phase-40/03-triage-upkeep.md) | done | 69bd9f0 |
| [04-phase40-gate](steps/phase-40/04-phase40-gate.md) | done | 5940cf4 |
