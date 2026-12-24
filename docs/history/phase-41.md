# Phase 41 — Tolerance and ranking

## Handoff notes

### 04-phase41-gate — done (29932a0)
- What exists: scripts/gate_phase41.py -> evals/phase41_gate.json PASS; phase-42 step files; report docs/reports/2026-12-24-phase-41-phase-end.md
- Next step will use: checks/t2/impedance.py `_solve(section, outer)`, `_finding(section, ohm, extra)`; sim/microstrip.py `line_z0`, `pair_zdiff`; sim/coupled.py `solve_extrapolated`, `single_line`
- Run: python3 scripts/run_gates.py 41
- Decision: D-198 (phase 42)
- Open/problem: none

### 03-release-0-8 — done (d246647)
- What exists: version 0.8.0 (pyproject, uv.lock, goldens, docs/review.md), CHANGELOG entry; a 0.7.0 findings.json reads in `diff` and `--previous`; scripts/gate_phase41.py written, not run
- Next step will use: scripts/run_gates.py, scripts/gate_phase41.py; docs/reports/TEMPLATE.md
- Run: uv run pytest -q -m package
- Decision: none
- Open/problem: none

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
