# 02 — Room in the gate chain

**Goal:** the chain has at least 5 min to its 30 min limit, with every check kept.

**To do**
- Measure where the time goes (evals/gate_runs.json, the parts inside the longest gates); look for work done twice on the same code and
  for processes that wait.
- Share results only through `shared_runs` (keyed by code, tests and scripts; only passes kept). The limit stays 30 min.

**Done when:** a full chain with its time in the handoff note; no gate lost a part; pushed.

**Out of scope:** the checks' own speed; dropping or loosening gates.
