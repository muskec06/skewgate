# 01 — Coupled noise and stubs on joined nets

**Goal:** a net that goes on behind a series resistor or a net tie is one victim, not two short ones.

**To do**
- checks/t2/crosstalk.py: pieces of all nets of a chain (`Board.tie_chains`) count for one victim; arrival times run
  through the join (board/length.py `route_times`). Decide what a series resistor does to the noise (a bound is enough)
  and record it.
- t2.via_stub and t2.return_via: say in the finding which net of the chain is meant; no net judged twice.
- Trial on zynq7020-som (resistors) and zynq7035-som (net ties) as in docs/triage/pack-sources.md.

**Done when:** screen at or above solve on the trial; own findings of the seven boards unchanged or explained; pushed.

**Out of scope:** a noise limit for DDR (D-158).
