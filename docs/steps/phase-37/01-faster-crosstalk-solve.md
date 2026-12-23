# 01 — Faster crosstalk solve

**Goal:** the tier-3 crosstalk solve of a memory bus takes minutes. In 36/01 the 48 aggressors of 24 address nets on
zynq7020-som took 13 minutes on four cores.

**To do**
- Find out where the time goes: how many cross-sections are solved per aggressor, how many of them nearly equal, time
  per solve, idle cores. Record the numbers.
- Take the largest cost out without loosening a result: solved Kb stays within the solver's own error (docs/t3.md),
  the sum stays at or above what solving everything gives.
- Repeat the trials of docs/triage/pack-sources.md; the screen is at or above the solve for every aggressor.

**Done when:** zynq7020-som trial under 4 minutes on four cores; trial values within 0.1 % points or explained; pushed.

**Out of scope:** a noise limit for DDR (D-158); the screen.
