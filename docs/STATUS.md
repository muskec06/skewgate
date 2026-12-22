# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-29/04-phase29-gate](steps/phase-29/04-phase29-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-22-phase-28-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28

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
| 29 | Outer-layer delay | 4 | active |

## Phase 29 — Outer-layer delay

| Step | State | Commit |
| --- | --- | --- |
| [01-mask-in-solver](steps/phase-29/01-mask-in-solver.md) | done | sim/microstrip.py: masked single, odd and even speed; no check uses it yet |
| [02-outer-layer-speed](steps/phase-29/02-outer-layer-speed.md) | done | delay checks use the solved speed where the stackup has mask data; zynq7035-som 14 -> 37 findings |
| [03-rescreen](steps/phase-29/03-rescreen.md) | done | six boards re-screened, only zynq7035-som moved: 10 true, 27 undecided (mask thickness) |
| [04-phase29-gate](steps/phase-29/04-phase29-gate.md) | pending | |

## Open items

- T1 budget: met since kicad.drc is a tier-2 check (D-148); the reference board's T1 wall time is 5.0 s.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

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

### 01-mask-in-solver — done (b9a0c3a)
- What exists: skewgate/sim/microstrip.py (OuterSection, solve_speed -> OuterSpeed single/odd/even, outer_section(delays, layer, width, gap) -> section + note), StackupDelays.solder_mask/copper_thickness
- Next step will use: outer_section + solve_speed (0.03 s single, 0.1 s pair), StackupDelays.track_ps_per_mm (the place Hammerstad is used today), sim/cache.py; zynq7035-som: 6.057 single, 5.699 odd
- Run: uv run pytest -q tests/test_microstrip.py
- Decision: D-150 (own module, coupled.py untouched)
- Open/problem: only zynq7035-som gives a mask eps_r; artix-dc-scm, butterstick and the DDR4 tester have mask thickness only. Solving those without mask is worse than today: artix 0.149 mm is 5.77 bare, 5.96 Hammerstad, 5.93 with a 0.01 mm mask at eps_r 3.3. So 02 must fall back to Hammerstad or use a cited default eps_r, never the bare solve
