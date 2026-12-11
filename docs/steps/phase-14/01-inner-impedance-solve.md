# 01 — Single-ended impedance on inner layers (own 2D solver)

**Goal:** T3 impedance sections on inner (stripline) layers get a measured Z0 without openEMS; today only outer-layer microstrip sections are solved, and only with openEMS (docs/t3.md).

**To do**
- skewgate/sim/coupled.py: single-strip Z0 from the same finite-difference solve (one strip, or the coupled solve with strip 2 removed); Richardson step as for the pair.
- skewgate/sim/select.py: impedance sections on inner layers carry a cross-section for this solve; field_solve uses it when the layer is inner (outer layers keep openEMS).
- Tests: Z0 within 2 % of a stripline closed form (cite it) for three w/b ratios; a finding test with a monkeypatched solve.
- docs/t3.md impedance row updated; decision line.

**Done when:** tests pass; the DDR4 board's T3 note counts inner impedance sections as solvable; pushed.

**Out of scope:** replacing openEMS on outer layers; new limits.
