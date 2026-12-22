# Phase 30 history

## Handoff notes

### 04-phase30-gate — done (3bc870a)
- What exists: scripts/gate_phase30.py (t1_wall, key, tolerance, one_speed, verdicts, gates) -> evals/phase30_gate.json PASS; phase-31 step files; report docs/reports/2026-12-22-phase-30-phase-end.md
- Next step will use: rules/ddr3.yaml, rules/ddr4.yaml (groups[].rise_time, max_crosstalk), docs/triage/pack-sources.md, checks/t2/crosstalk.py
- Run: cd scripts && uv run python3 gate_phase30.py
- Decision: D-157 (phase 31 = release 0.4.0)
- Open/problem: t2.crosstalk is skipped on all six committed boards (no cited rise time)

### 03-remaining-closed-form — done (d3e8340)
- What exists: SolvedDelays.line_ps_per_mm(layer, width, gap=None); used by constraints/kicad_pro.py (_profiles), checks/t2/crosstalk.py (_screen), cli `lengths --constraints`
- Next step will use: scripts/gate_phase29.py as the model; tests/test_mask_tolerance.py (zynq range 0.0127 to 0.0254 mm: 10 errors, 26 warnings); build_patch(constraints, board)["tuning_profiles"]
- Run: uv run pytest -q tests/test_mask_tolerance.py tests/test_kicad_pro.py tests/test_crosstalk.py
- Decision: D-156 (one speed everywhere; pair profiles)
- Open/problem: no committed board sets rise_time/max_crosstalk, so t2.crosstalk is skipped on all six; checked with trial values only (docs/t3.md)

### 02-stackup-tolerance — done (5a76ef8)
- What exists: SolderMask.thickness_range/eps_r_range, SolvedDelays.corners()/tolerance(), at_speeds(row, old, new) in board/length.py (NetLength.runs: copper on the path), _with_tolerance in checks/t1/skew.py; delay_range returns CheckResult now
- Next step will use: SolvedDelays(board) in constraints/kicad_pro.py, checks/t2/crosstalk.py and cli.py `length`; pair_speed / _speed for a class width and gap
- Run: uv run pytest -q tests/test_mask_tolerance.py
- Decision: D-155 (flipping finding = warning)
- Open/problem: added T1 time about 1.2 s for four ends on artix-dc-scm, 0.8 s for two on zynq7035-som. No committed board carries a range: the 0.0254 mm figure of zynq7035-som is inferred, not a fab tolerance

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
