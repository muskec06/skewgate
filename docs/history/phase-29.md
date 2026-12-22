# Phase 29 history

## Handoff notes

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

## Phase 29 — Outer-layer delay

| Step | State | Commit |
| --- | --- | --- |
| [01-mask-in-solver](steps/phase-29/01-mask-in-solver.md) | done | sim/microstrip.py: masked single, odd and even speed; no check uses it yet |
| [02-outer-layer-speed](steps/phase-29/02-outer-layer-speed.md) | done | delay checks use the solved speed where the stackup has mask data; zynq7035-som 14 -> 37 findings |
| [03-rescreen](steps/phase-29/03-rescreen.md) | done | six boards re-screened, only zynq7035-som moved: 10 true, 27 undecided (mask thickness) |
| [04-phase29-gate](steps/phase-29/04-phase29-gate.md) | done | gate PASS; gates 5, 8-28 fresh |
