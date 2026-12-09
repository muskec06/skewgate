# 02 — Via-stub resonance

**Goal:** via_stub sections selected by T3 are solved: quarter-wave resonance of the stub f = c / (4 L sqrt(eps_eff)) against the T3 `f_max` (the stub must resonate well above the signal band).

**To do**
- skewgate/sim: stub resonance from the stub length (D-023) and the dielectric around the barrel; cite the source of the formula and of the margin.
- t3.field_solve: finding when the resonance lies below k x f_max (k from a cited source or a screening value marked as such).
- Tests with a hand-calculated stub; HDI fixture DQ7 and the DDR4 board's selected stubs triaged.

**Done when:** tests green; gates 5 and 10 still pass; pushed.

**Out of scope:** 3D via models; backdrilling.
