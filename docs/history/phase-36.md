# Phase 36 — One signal, Zynq pins

## Handoff notes

### 04-phase36-gate — done (ff377e4)
- What exists: scripts/gate_phase36.py (times, joined, pins, phase_tests, verdicts, gates) -> evals/phase36_gate.json PASS; `is_vref` in checks/t2/fpga_pins.py (the gate's XDC showed a false alarm on VREF pins); phase-37 step files; report docs/reports/2026-12-23-phase-36-phase-end.md
- Next step will use: checks/t3/field_solve.py `solve_part`, sim/coupled.py `solve_extrapolated`, scripts/gate_phase32.py `compare_all`
- Run: python3 scripts/run_gates.py 36
- Decision: D-180 (phase 37)
- Open/problem: the crosstalk solve of a whole address bus takes many minutes (solved in 37/01)

### 03-rules-for-older-projects — done (2b9fcb0)
- What exists: constraints/kicad_pro.py `untimed_nets` (class, pattern, assignment, Default as fallback: measured), kicad_dru.py `SILENT` comments, warning of `emit-kicad --board`; docs/workflows.md
- Run: uv run pytest -q tests/test_kicad_skew.py
- Decision: D-179
- Open/problem: none; skew limits stay in ps (D-162), a limit in mm works without a profile but constraints hold delays only

### 02-zynq7-pack — done (5869c64)
- What exists: rules/zynq7.yaml (79 standards, UG471 Table 1-55), FAMILIES["zynq7"].pack, `fpga` entry on both Zynq boards; tests/test_zynq7_family_pack.py
- Run: uv run pytest -q tests/test_zynq7_family_pack.py
- Decision: D-178
- Open/problem: neither Zynq project holds an XDC, so t2.fpga_pins skips there; gate 36 uses one made from the board

### 01-noise-through-resistors — done (fe0dc49)
- What exists: board/length.py `signal_times`; t2.crosstalk judges a chain (`Board.tie_chains`) as one victim; init lists every part of a cut net; trial in docs/triage/pack-sources.md
- Run: uv run pytest -q tests/test_crosstalk_joined.py
- Decision: D-177; t2.via_stub and t2.return_via unchanged: a via is on one net, which the finding names
- Open/problem: none

## Phase 36 — One signal, Zynq pins

| Step | State | Commit |
| --- | --- | --- |
| [01-noise-through-resistors](steps/phase-36/01-noise-through-resistors.md) | done | fe0dc49 |
| [02-zynq7-pack](steps/phase-36/02-zynq7-pack.md) | done | 5869c64 |
| [03-rules-for-older-projects](steps/phase-36/03-rules-for-older-projects.md) | done | 2b9fcb0 |
| [04-phase36-gate](steps/phase-36/04-phase36-gate.md) | done | ff377e4 |
