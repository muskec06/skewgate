# Phase 29 history

## Handoff notes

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
