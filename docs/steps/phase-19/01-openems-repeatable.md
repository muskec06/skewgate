# 01 — openEMS results repeat run to run

**Goal:** The same outer-layer section gives the same impedance on every run, also under CPU load (phase 18 saw 81.1 vs 80.86 ohm once).

**To do**
- skewgate/sim/openems.py: run openEMS with a fixed engine and thread count (`--numThreads`, value recorded in the cache key and the finding note); measure five runs of the artix DDR3 sections with and without a concurrent load.
- If a fixed thread count does not make the values identical, round the reported value to the solver's stated accuracy and record the spread instead.
- docs/t3.md: one paragraph on repeatability.

**Done when:** five runs under load give identical values (or the recorded spread is below the rounding step); tests pass; pushed.

**Out of scope:** new section kinds; changing the mesh.
