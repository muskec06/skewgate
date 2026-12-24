# Phase 50 — Third round, release 0.11.0

## Handoff notes

### 03a-third-round-fixes — done (6bea04a)
- What exists: constraints/pairs.py (`_low_forms`, `complement(net, names)`), balls.py `aliases` (second prefix), init.py `_controller`, packs.py `own_base`; board/model.py SERIES_OHM 51, split terminations; tests/test_third_round.py
- Next step will use: CHANGELOG "Unreleased", tests/data/findings-0.9.0.json as the model for 0.10.0
- Run: uv run pytest -q tests/test_third_round.py
- Decision: D-230
- Open/problem: none; the boards here keep init text and findings

### 02-third-round — done (fe16869)
- What exists: docs/triage/blind-runs.md "Third round": 23 boards, problems 11 to 16; DDR3 data 448 of 448, strobes 54 of 56, commands 503 of 518
- Next step will use: problems 11-16; constraints/pairs.py, balls.py `aliases`, init.py `_controller`, `_tied_buses`, rules/ddr4.yaml, model.py SERIES_OHM
- Run: none (boards stay outside the repo)
- Decision: none
- Open/problem: no ball table for DDR4; one DDR4 x16 board read by names

## Phase 50 — Third round, release 0.11.0

| Step | State | Commit |
| --- | --- | --- |
| [01-resistor-arrays](steps/phase-50/01-resistor-arrays.md) | done | 9e8a2a9 |
| [02-third-round](steps/phase-50/02-third-round.md) | done | fe16869 |
| [03a-third-round-fixes](steps/phase-50/03a-third-round-fixes.md) | done | 6bea04a |
| [03b-release-0-11](steps/phase-50/03b-release-0-11.md) | done | b7562e4 |
| [04-phase50-gate](steps/phase-50/04-phase50-gate.md) | done | 23c1569 |
