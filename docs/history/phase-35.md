# Phase 35 — Field validation II

## Handoff notes

### 04-phase35-gate — done (f0b98e3)
- What exists: scripts/gate_phase35.py (times, first_run, lengths, reader, phase_tests, verdicts, gates) -> evals/phase35_gate.json PASS; phase-36 step files; report docs/reports/2026-12-23-phase-35-phase-end.md
- Next step will use: `Board.tie_chains`/`joins`, checks/t2/crosstalk.py, board/length.py `route_times`
- Run: cd scripts && uv run python3 gate_phase35.py
- Decision: D-176 (phase 36)
- Open/problem: skew rules in ps stay silent in KiCad for a project saved before KiCad 10 (36/03)

### 03-shorter-gates — done (f0b98e3)
- What exists: scripts/shared_runs.py (run, stored, tier2, solved); gates 18-20, 29-34 use it; board/graph.py `inside`, `zones_overlap` on arrays; tests/test_zone_arrays.py
- Times: gates 5 and 8-34 in 43 min (110 before, without gate 34); slowest, s: 18 621, 19 522, 34 381, 32 184, 33 124, 28 115
- Run: python3 scripts/run_gates.py 5 $(seq 8 34)
- Decision: D-174, D-175
- Open/problem: none

### 02-first-run-triage — done (98020f4)
- What exists: board/model.py `Board.joins` (net ties, series resistors), `tie_chains` over both; board/length.py `_over_part`; init `_die_hint`; address patterns with `~{X}` and CK_E in the packs; tests/test_series_resistors.py; docs/triage/zynq7020-som.yaml
- Next step will use: scripts/run_gates.py, scripts/shared_runs.py (already merged, not yet timed)
- Run: uv run pytest -q tests/test_series_resistors.py
- Decision: D-172 (series resistors), D-173 (die lengths)
- Open/problem: CK_E and WE of zynq7020-som stay undecided without the maker's package delays; crosstalk still stops at the resistor

### 01-unseen-board — done (98020f4)
- What exists: boards/zynq7020-som (fetched), its constraints.yaml, docs/triage/zynq7020-som.md with the first run of 0.5.0: no crash, 32 findings, all wrong or with a wrong value, three causes
- Next step will use: that list of causes
- Run: uv run skewgate check boards/zynq7020-som/Zynq_SoM.kicad_pcb --tier 2 --constraints boards/zynq7020-som/constraints.yaml
- Decision: none
- Open/problem: none

## Phase 35 — Field validation II

| Step | State | Commit |
| --- | --- | --- |
| [01-unseen-board](steps/phase-35/01-unseen-board.md) | done | 98020f4 |
| [02-first-run-triage](steps/phase-35/02-first-run-triage.md) | done | 98020f4 |
| [03-shorter-gates](steps/phase-35/03-shorter-gates.md) | done | f0b98e3 |
| [04-phase35-gate](steps/phase-35/04-phase35-gate.md) | done | f0b98e3 |
