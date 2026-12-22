# Phase 30 history

## Handoff notes

### 01-mask-from-constraints — done (9b2ea3c)
- What exists: SolderMask in constraints/schema.py (`spec.solder_mask`: thickness limit, eps_r number, source), SolvedDelays(board, mask) with solder_mask() override and the origin text in sources(); init hint (_mask_hint); docs/constraints.md "solder_mask"
- Next step will use: SolderMask for min/max, SolvedDelays(board, constraints.spec.solder_mask) in checks/t1/skew.py (skew and delay_range), _speed's per-process cache
- Run: uv run pytest -q tests/test_outer_speed.py
- Decision: D-154 (board file only, replaces value by value)
- Open/problem: no committed board carries the key (no citable fab source); on artix-dc-scm a trial eps_r of 3.5 takes T1 from 37 to 34 findings. `skewgate length` still uses the closed form (added to 30/03)

## Phase 30 — Stackup tolerance

| Step | State | Commit |
| --- | --- | --- |
| [01-mask-from-constraints](steps/phase-30/01-mask-from-constraints.md) | done | `solder_mask` key; artix-dc-scm with the key = the same value in its stackup (34 T1 findings) |
| [02-stackup-tolerance](steps/phase-30/02-stackup-tolerance.md) | done | mask range judged at its ends; zynq7035-som 10 steady, 26 warnings (trial range, not committed) |
| [03-remaining-closed-form](steps/phase-30/03-remaining-closed-form.md) | done | lengths, tuning profiles, crosstalk saturation solved; T2 findings of the six boards unchanged |
| [04-phase30-gate](steps/phase-30/04-phase30-gate.md) | done | gate PASS; gates 5, 8-29 fresh |
