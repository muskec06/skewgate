# Phase 41 — Tolerance and ranking

## Handoff notes

### 02-crosstalk-ranking — done (51c6f8b)
- What exists: checks/t2/crosstalk.py `_largest`, `LISTED`; schema.py: rise_time may stand alone; `constraints init` says so in its note (no commented line: the lane groups come from packs)
- Next step will use: pyproject.toml, uv.lock, CHANGELOG.md, tests/data/golden/*, docs/review.md; tests/test_package.py (-m package)
- Run: uv run pytest -q tests/test_crosstalk_sum.py
- Decision: D-197
- Open/problem: none

### 01-impedance-over-tolerance — done (4c04d55)
- What exists: checks/t2/impedance.py `_solve(section, outer)`, `_at_ends`, `_outside`, `_finding`; `SolvedDelays.corners(always=True)`
- Next step will use: checks/t2/crosstalk.py `solved_sum`, `sum_parts`, `crosstalk`; schema.py `Group._check` (rise_time and max_crosstalk go together); init.py notes
- Run: uv run pytest -q tests/test_t3_select.py
- Decision: D-196
- Open/problem: none

## Phase 41 — Tolerance and ranking

| Step | State | Commit |
| --- | --- | --- |
| [01-impedance-over-tolerance](steps/phase-41/01-impedance-over-tolerance.md) | done | 4c04d55 |
| [02-crosstalk-ranking](steps/phase-41/02-crosstalk-ranking.md) | done | 51c6f8b |
| [03-release-0-8](steps/phase-41/03-release-0-8.md) | done | d246647 |
| [04-phase41-gate](steps/phase-41/04-phase41-gate.md) | done | 29932a0 |
