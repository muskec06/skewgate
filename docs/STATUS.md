# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-30/01-mask-from-constraints](steps/phase-30/01-mask-from-constraints.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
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
| [01-mask-from-constraints](steps/phase-30/01-mask-from-constraints.md) | pending | |
| [02-stackup-tolerance](steps/phase-30/02-stackup-tolerance.md) | pending | |
| [03-remaining-closed-form](steps/phase-30/03-remaining-closed-form.md) | pending | |
| [04-phase30-gate](steps/phase-30/04-phase30-gate.md) | pending | |

## Open items

- T1 budget: met since kicad.drc is a tier-2 check (D-148); the reference board's T1 wall time is 5.9 s, 6.6 s with the outer-layer solver at work (gate 29).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 04-phase29-gate — done (371de44)
- What exists: scripts/gate_phase29.py (t1_wall, solver, sources, verdicts, gates) -> evals/phase29_gate.json PASS; phase-30 step files; report docs/reports/2026-12-22-phase-29-phase-end.md
- Next step will use: StackupDelays.solder_mask (board/delay.py), outer_section (sim/microstrip.py), SolvedDelays(board) in checks/t1/skew.py, ConstraintSet (constraints/schema.py), `topology` key as a model for a new board-level key
- Run: cd scripts && uv run python3 gate_phase29.py
- Decision: D-153 (phase 30 = stackup tolerance)
- Open/problem: three of four real boards have no mask eps_r in the file and still use the closed form

### 03-rescreen — done (968d6fe)
- What exists: docs/triage/zynq7035-som.md/.yaml (verdicts, mask table, before/after table of six boards), test_designer_profile_speeds (five speeds of another calculator within 0.1 %), artix DDR3_DQ15 reason
- Next step will use: scripts/gate_phase28.py as the model; tests/test_microstrip.py closed forms; SolvedDelays.sources() text in the t1.skew note; the T1 wall part of gate_phase16.py
- Run: uv run pytest -q tests/test_microstrip.py tests/test_zynq7035_som.py
- Decision: D-152 (verdict rule: every mask figure of the project, pairs as routed)
- Open/problem: the mask decides (0.0127 mm: 36 t1.skew findings, 0.0254 mm: 10, 0.0254 mm at eps_r 4.3: 0); a check that says "flips within the mask tolerance" is a candidate for phase 30. The mask is modelled equally thick on substrate and copper

### 02-outer-layer-speed — done (4af6ae2)
- What exists: skewgate/sim/outer_speed.py (SolvedDelays.segment_ps_per_mm/sources, pair_speed), eps_eff_fast, pairs.partner, net_lengths(..., delays=), StackupDelays.segment_ps_per_mm; source per layer in the t1.skew note
- Next step will use: docs/triage/zynq7035-som.yaml (6 true, 31 undecided, provisional by the D-147 rule); a StackupDelays subclass with the designer's speeds (6.188 single, 5.971 pair) in place of SolvedDelays in checks/t1/skew.py
- Run: uv run pytest -q tests/test_outer_speed.py tests/test_zynq7035_som.py
- Decision: D-151 (no default mask eps_r, Hammerstad stays without mask data)
- Open/problem: only zynq7035-som moved; the CK pair on B.Cu (5.72-5.74 solved, 5.97 designer) alone decides the 31. With an assumed mask eps_r 3.5 artix-dc-scm goes from 37 to 34 T1 findings, butterstick 62 to 63. t2.crosstalk and the kicad-pro tuning profiles still use the closed form
