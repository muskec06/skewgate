# 03b — Coupled-line solver (gate 5 part 3)

**Goal:** T3 solves same-layer crosstalk sections, so gate 5 part 3 (T2 screen >= solved coupling) can run.

**To do**
- skewgate/sim/coupled.py: 2D electrostatic finite-difference solve of the coupled cross-section (microstrip or stripline), Kb = (Cm/C + Lm/L)/4, Richardson step over two grids. Own code, no new dependency.
- Validate against Cohn's coupled-stripline closed form (slow test, within 1 %).
- skewgate/sim/select.py: crosstalk sections carry the cross-section from the stackup (width, gap = D - w, dielectric sides).
- t3.field_solve: crosstalk sections → finding when 100 * Kb * min(1, L/Lsat) exceeds the group's max_crosstalk.
- scripts/gate_phase5.py part 3: calibration DQ group on the DDR4 board, top 3 sections, screen >= solved.

**Done when:** slow validation passes, gate 5 part 3 passes; pushed.

**Out of scope:** broadside (different-layer) coupling; FEXT findings; via-stub solves.
