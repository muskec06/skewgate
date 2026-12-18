# 04 — Phase 19 gate

**Goal:** Repeatable openEMS values, the cache in watch and 0.3.0 are measured.

**To do**
- `scripts/gate_phase19.py` -> evals/phase19_gate.json: five artix T3 runs with `--no-cache` give identical findings (timings aside); watch tier-3 second run from cache; old cache files removed; release 0.3.0 checks as in gate 17; gates 5 and 8-18 pass and are fresh.
- Phase report; archive phase 19; propose the next phase.

**Done when:** gate passes; report committed; pushed.

**Out of scope:** new checks.
