# Phase 37 — Release 0.6.0

## Handoff notes

### 04-phase37-gate — done (c7e5225)
- What exists: scripts/gate_phase37.py -> evals/phase37_gate.json PASS; phase-38 step files; report docs/reports/2026-12-23-phase-37-phase-end.md
- Next step will use: sim/coupled.py `single_line`, checks/t3/field_solve.py `_solvable`, `_own_solver`, `_solve`; sim/openems.py; scripts/gate_phase5.py
- Run: python3 scripts/run_gates.py 37
- Decision: D-183 (phase 38)
- Open/problem: none

### 03-release-0-6 — done (9d4f124)
- What exists: version 0.6.0 (pyproject, uv.lock, goldens, docs/review.md); CHANGELOG "0.6.0", behaviour changes first; a findings.json of 0.5.0 (hdi-fixture, T1) reads in `diff` and `--previous`; scripts/gate_phase37.py
- Next step will use: python3 scripts/run_gates.py 5 $(seq 8 37)
- Run: uv run pytest -q -m package
- Open/problem: no git tag set and nothing uploaded (D-093)

### 02-reference-resistor-pins — done (c941993)
- What exists: checks/t2/fpga_pins.py `reference_pins` (VREF, VRN, VRP by their connections; ECP5 VREF1 too), used by the XDC of gate 36
- Next step will use: pyproject.toml version, uv.lock, CHANGELOG "Unreleased", tests/data/golden, docs/review.md, docs/quickstart.md, docs/workflows.md
- Run: uv run pytest -q tests/test_zynq7_family_pack.py
- Decision: D-182
- Open/problem: none

### 01-faster-crosstalk-solve — done (754c50f)
- What exists: sim/coupled.py `_green`, `_solve` (direct solve of the same grid), `_Grid.strips`; one OpenBLAS thread per process; gate 36 solves all nets of both Zynq boards
- Numbers: zynq7020-som 48 aggressors 783 -> 1 s; zynq7035-som 113 aggressors 6 s; trials of 172 lane nets as in 34/02, under 2 s per board
- Next step will use: checks/t2/fpga_pins.py `is_vref`, rules/*.yaml io_standards, UG471 in a scratch folder
- Run: uv run pytest -q tests/test_coupled.py
- Decision: D-181
- Open/problem: none; openEMS sections (outer-layer impedance) now take nearly all of tier 3

## Phase 37 — Release 0.6.0

| Step | State | Commit |
| --- | --- | --- |
| [01-faster-crosstalk-solve](steps/phase-37/01-faster-crosstalk-solve.md) | done | 754c50f |
| [02-reference-resistor-pins](steps/phase-37/02-reference-resistor-pins.md) | done | c941993 |
| [03-release-0-6](steps/phase-37/03-release-0-6.md) | done | 9d4f124 |
| [04-phase37-gate](steps/phase-37/04-phase37-gate.md) | done | c7e5225 |
