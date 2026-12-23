# 02 — Outer-layer crosstalk under solder mask

**Goal:** Z0, Zdiff and speed of outer layers include the solder mask; the crosstalk coefficient does not.

**To do**
- Kb of side-by-side outer-layer traces from sim/microstrip.py (odd and even mode) with the stackup's mask; outer
  broadside pieces and inner layers stay with sim/coupled.py.
- Measure how the mask moves Kb, and whether KB_TABLE (solved without mask) is still an upper bound; if not, solve it with
  mask and keep the 3,000-point check.
- Time and finding counts of the five-board trial before and after.

**Done when:** comparison in docs/t3.md; no solved value above its bound; tests; pushed.

**Out of scope:** a DDR noise limit (D-158).
