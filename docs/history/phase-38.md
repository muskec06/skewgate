# Phase 38 — Solve instead of screen

## Handoff notes

### 04-phase38-gate — done (9c47a1d)
- What exists: scripts/gate_phase38.py -> evals/phase38_gate.json PASS; run times renewed; tier 3 waits for its process pool; phase-39 step files; report docs/reports/2026-12-23-phase-38-phase-end.md
- Next step will use: checks/t3/field_solve.py `choose`, `_own_solver`, the note and gaps of `field_solve`; sim/select.py `select_sections`; schema.py `T3Budget`; docs/triage/*.yaml
- Run: python3 scripts/run_gates.py 38
- Decision: D-187 (phase 39)
- Open/problem: none

### 03-crosstalk-on-branched-nets — done (f25209c)
- What exists: a count, no code: at most 6 of 70 trial findings depend on pieces with no known place (docs/triage/pack-sources.md)
- Next step will use: scripts/gate_phase37.py as model; checks/t2/crosstalk.py `solved_sum`, sim/microstrip.py `line_z0`, scripts/gate_phase19.py `openems_twice`
- Run: python3 scripts/run_gates.py 38 (written in 38/04)
- Decision: D-186
- Open/problem: none

### 02-solved-crosstalk-in-tier-2 — done (6a0cc21)
- What exists: sim/noise.py (Piece, `add_up`, `solve_part`, `piece_line`, moved out of t2/crosstalk.py, sim/select.py and t3/field_solve.py); checks/t2/crosstalk.py `solved_sum`, `PartLines`; `strongest_window` with arrays; crosstalk_table.py now in sim/
- Next step will use: board/length.py `route_times`, `signal_times`; checks/t2/crosstalk.py `_Routes`; `Piece.arrival` None = route not known
- Run: uv run pytest -q tests/test_crosstalk_sum.py
- Decision: D-185
- Open/problem: sim/select.py `crosstalk_candidates` is only used by gates and tests now

### 01-own-outer-impedance — done (bad3d3f)
- What exists: sim/microstrip.py `line_z0`, `Section.outer`, field_solve `_solve_outer`; `t3.openems` brings openEMS back; doctor needs openEMS only then; gate 19 solves one openEMS line twice; comparison table in docs/t3.md
- Next step will use: checks/t3/field_solve.py `solve_part`, checks/t2/crosstalk.py `crosstalk`, `sum_parts`; sim/select.py `piece_line`
- Run: uv run pytest -q tests/test_microstrip.py tests/test_t3_select.py
- Decision: D-184
- Open/problem: evals/runtimes.json and its table in docs/t3.md still show openEMS times; renew them in 38/04

## Phase 38 — Solve instead of screen

| Step | State | Commit |
| --- | --- | --- |
| [01-own-outer-impedance](steps/phase-38/01-own-outer-impedance.md) | done | bad3d3f |
| [02-solved-crosstalk-in-tier-2](steps/phase-38/02-solved-crosstalk-in-tier-2.md) | done | 6a0cc21 |
| [03-crosstalk-on-branched-nets](steps/phase-38/03-crosstalk-on-branched-nets.md) | done | f25209c |
| [04-phase38-gate](steps/phase-38/04-phase38-gate.md) | done | 9c47a1d |
