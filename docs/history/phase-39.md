# Phase 39 — Every section solved

## Handoff notes

### 01-solve-every-section — done (c0be29f)
- What exists: sim/select.py `_merge`, `Section.nets/width/length`; checks/t3/field_solve.py `_subject`, `_shared`, `_for_openems`; sim/coupled.py `_grid(refine)`, `_column_width`, `_rows`; new KB_TABLE; verdicts for 43 T3 findings on four boards
- Next step will use: `_solve_differential`, `Section.coupled`/`outer`; sim/microstrip.py `_capacitance(section, odd, air, level)`, `outer_section(..., gap)`
- Run: uv run pytest -q tests/test_coupled.py tests/test_t3_select.py
- Decision: D-188 (every section, one finding per cross-section), D-189 (grid of the 2D solve)
- Open/problem: found on the way: the old grid moved pair impedance by up to 5.9 % and read outer-layer crosstalk too low; fixed here

## Phase 39 — Every section solved

| Step | State | Commit |
| --- | --- | --- |
| [01-solve-every-section](steps/phase-39/01-solve-every-section.md) | done | c0be29f |
| [02-pair-impedance-under-mask](steps/phase-39/02-pair-impedance-under-mask.md) | done | f210274 |
| [03-release-0-7](steps/phase-39/03-release-0-7.md) | done | a19b13d |
| [04-phase39-gate](steps/phase-39/04-phase39-gate.md) | done | 3d192aa |
