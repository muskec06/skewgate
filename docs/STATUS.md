# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-30/04-phase30-gate](steps/phase-30/04-phase30-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-22-phase-29-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate PASS with the owner's pkg_delays.csv, D-096) |
| 5 | T3 + DDR4 | 5 | done (gate PASS) |
| 6 | ECAD interop | 5 | done (gate PASS) |
| 7 | Product | 6 | done |
| 8 | Field validation | 7 | done (gate PASS) |
| 9 | Accuracy | 5 | done (gate PASS; HDI deferred, D-067) |
| 10 | Coverage | 4 | done (gate PASS) |
| 11 | Solver reach | 4 | done (gate PASS) |
| 12 | Hardening | 4 | done (gate PASS) |
| 13 | Release readiness | 4 | done (gate PASS) |
| 14 | Coverage II | 4 | done (gate PASS) |
| 15 | Workflow | 4 | done (gate PASS) |
| 16 | Review speed | 4 | done (gate PASS) |
| 17 | Review in CI | 4 | done (gate PASS) |
| 18 | Speed II | 4 | done (gate PASS) |
| 19 | Repeatability | 4 | done (gate PASS) |
| 20 | Transparency | 4 | done (gate PASS) |
| 21 | Onboarding | 4 | done (gate PASS) |
| 22 | Onboarding II | 4 | done (gate PASS) |
| 23 | Second FPGA vendor | 4 | done (gate PASS) |
| 24 | ECP5 pins | 5 | done (gate PASS) |
| 25 | Two ranks | 4 | done (gate PASS) |
| 26 | Fly-by | 4 | done (gate PASS) |
| 27 | Fly-by II | 7 | done (gate PASS) |
| 28 | DIMM and naming | 4 | done (gate PASS) |
| 29 | Outer-layer delay | 4 | done (gate PASS) |
| 30 | Stackup tolerance | 4 | active |

## Phase 30 — Stackup tolerance

| Step | State | Commit |
| --- | --- | --- |
| [01-mask-from-constraints](steps/phase-30/01-mask-from-constraints.md) | done | `solder_mask` key; artix-dc-scm with the key = the same value in its stackup (34 T1 findings) |
| [02-stackup-tolerance](steps/phase-30/02-stackup-tolerance.md) | done | mask range judged at its ends; zynq7035-som 10 steady, 26 warnings (trial range, not committed) |
| [03-remaining-closed-form](steps/phase-30/03-remaining-closed-form.md) | done | lengths, tuning profiles, crosstalk saturation solved; T2 findings of the six boards unchanged |
| [04-phase30-gate](steps/phase-30/04-phase30-gate.md) | pending | |

## Open items

- T1 budget: met since kicad.drc is a tier-2 check (D-148); the reference board's T1 wall time is 5.9 s, 6.6 s with the outer-layer solver at work (gate 29).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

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
