# 03 — Broadside pairs under solder mask

**Goal:** the last crosstalk section solved without its solder mask gets it.

**Read:** skewgate/sim/coupled.py `CoupledLine.sep`; skewgate/sim/microstrip.py; docs/t3.md "Crosstalk under solder mask"

**To do**
- An outer strip over a strip of the next layer: the grid solver with the mask on the outer one. Check against the solve
  without mask at mask thickness 0 and against a finer grid.
- How often it occurs on the seven boards and how much the noise changes; when it occurs nowhere, solve it only if it is
  cheap, else state the bound and stop.

**Done when:** the risk line of phase 41 is closed with a number; triage OK; pushed.

**Out of scope:** new limits.
