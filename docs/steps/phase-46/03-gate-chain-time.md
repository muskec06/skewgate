# 03 — Shorter gate chain

**Goal:** all gates together take less than 30 minutes and a busy machine cannot fail them.

**Read:** scripts/run_gates.py; scripts/shared_runs.py; evals/gate_runs.json (seconds per gate)

**To do**
- List what the ten longest gates spend their time on; parts that a later gate repeats run once per chain (as the shared runs do).
- Times against a limit are measured alone and again when they miss, at most twice; both values go into the gate's JSON. Phase
  44 failed on a time taken while other work ran, and a rerun read the same stored run.
- No part of a gate is dropped or made looser; a table in the handoff note says where each moved part went.

**Done when:** the chain passes in under 30 minutes on this machine; pushed.

**Out of scope:** changes in skewgate/ made for the gates only.
