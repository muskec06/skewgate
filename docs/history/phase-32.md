# Phase 32 history

## Handoff notes

### 01-piecewise-screen — done (2c1196c)
- What exists: checks/t2/crosstalk.py (Piece, strongest_window, Coupling.settle, _Routes), board/length.py route_times; tests/test_crosstalk_route.py; trial table in docs/triage/pack-sources.md. T2 on the reference board 10.9 s (screen off there)
- Next step will use: Coupling.pieces (width, d, dz, agg_layer, lsat, arrival, same_way), sim/select.py crosstalk_candidates (factor_of still takes the whole coupled length), checks/t3/field_solve.py _solve_crosstalk; settle() must also hand over the weights of the deciding window
- Run: uv run pytest -q tests/test_crosstalk_route.py
- Decision: D-160 (arrival time decides what adds up; aggressors keep their own window, against the step text)
- Open/problem: tracks crossed only in part and nets with other than two pads fall back to "all in one place"

## Phase 32 — Crosstalk along the route

| Step | State | Commit |
| --- | --- | --- |
| [01-piecewise-screen](steps/phase-32/01-piecewise-screen.md) | done | 2c1196c |
| [02-piecewise-solve](steps/phase-32/02-piecewise-solve.md) | done | 5715562 |
| [03-emit-with-board](steps/phase-32/03-emit-with-board.md) | done | bde0c4c |
| [04-phase32-gate](steps/phase-32/04-phase32-gate.md) | done | 88caa3e; gate PASS; gates 5, 8-31 fresh |
