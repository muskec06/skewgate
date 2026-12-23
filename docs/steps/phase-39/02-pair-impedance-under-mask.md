# 02 — Pair impedance under solder mask

**Goal:** Zdiff of an outer-layer pair is solved without solder mask, while the single trace (D-184) and the pair's speed
(D-150) include it.

**To do**
- Zdiff of outer-layer pairs from sim/microstrip.py (odd mode), with the mask the stackup describes; say in the message
  whether a mask was in the solve. Inner layers stay as they are.
- Compare without mask against sim/coupled.py and a published closed form; explain a difference above 1 %.
- Record what the mask changes on zynq7035-som, the one board whose stackup describes it.

**Done when:** comparison in docs/t3.md; tests; verdicts still hold or are renewed; pushed.

**Out of scope:** mask in the crosstalk solve.
