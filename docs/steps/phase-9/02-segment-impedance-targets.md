# 02 — Segment impedance targets

**Goal:** Impedance targets can differ by signal class and region (breakout vs main PCB), as UG583 Tables 20 and 24 give them.

**To do**
- Constraint schema: optional `nets` and `region` (keepout around a refdes, mm) on impedance targets; default stays all layers.
- ddr4 pack: data L1 39 ohm, address L1 36 ohm, breakouts 50 / 86 ohm, citing the tables and pages.
- Checks and T3 selection pick the most specific target.

**Done when:** tests for target selection; DDR4 board re-triaged; pushed.

**Out of scope:** new impedance solvers.
