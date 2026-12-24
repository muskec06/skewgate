# Phase 42 — What would meet the limit

## Handoff notes

### 02-gap-for-the-limit — done (763b998)
- What exists: checks/t2/crosstalk.py `distance_for(pairs, parts, limit, lines)`, `_moved`, `_advice`, `DISTANCE_STEP_MM`
- Next step will use: report/write.py `summary`, `MAX_LINES`; report/html.py `render_html`; report/model.py `Finding`; messages of t1.skew (`shorten|lengthen by X ps (Y mm)`), t2.impedance (`at w X mm`)
- Run: uv run pytest -q tests/test_crosstalk_sum.py
- Decision: D-200
- Open/problem: none

### 01-width-for-the-target — done (e52b45b)
- What exists: checks/t2/impedance.py `width_for(section, ohm)`, `_shape`, `_advice`, `WIDTHS`; the width stands in every impedance finding; t1 skew findings already give the length in mm
- Next step will use: checks/t2/crosstalk.py `solved_sum`, `PartLines`, `Coupling.pieces`; sim/noise.py `solve_part`, `piece_line`, `_kb`, `add_up`
- Run: uv run pytest -q tests/test_t3_select.py
- Decision: D-199
- Open/problem: none

## Phase 42 — What would meet the limit

| Step | State | Commit |
| --- | --- | --- |
| [01-width-for-the-target](steps/phase-42/01-width-for-the-target.md) | done | e52b45b |
| [02-gap-for-the-limit](steps/phase-42/02-gap-for-the-limit.md) | done | 763b998 |
| [03-summary-by-group](steps/phase-42/03-summary-by-group.md) | done | 6cc6d4a |
| [04-phase42-gate](steps/phase-42/04-phase42-gate.md) | done | 2df405b |
