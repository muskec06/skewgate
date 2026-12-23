# Phase 38 — Solve instead of screen

## Handoff notes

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
