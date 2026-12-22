# 01 — Solder mask in the cross-section solver

**Goal:** the 2D solver gives the speed (ps/mm) of an outer-layer trace, single and as a pair, with
the board's solder mask.

**To do**
- `sim/coupled.py`: optional conformal mask (thickness, eps_r) on microstrip; delay per mm for the
  single trace and the odd mode from the capacitances with and without dielectric.
- Read mask thickness and eps_r from the stackup (board model); no mask data: solve without it, say so.
- Tests: no mask against a cited closed form (Hammerstad, and one for the odd mode if it can be cited);
  zero mask thickness equals the unmasked solve; grid convergence. Reference points from phase-28/03
  (zynq7035-som, 2D check): 6.04 ps/mm for 0.149 mm single, about 5.70 for the 0.112/0.100 mm pair.

**Done when:** tests pass with a stated accuracy; time per section recorded; no finding changes; pushed.

**Out of scope:** using the speeds in checks (02); T3 impedance changes; frequency dependence.
