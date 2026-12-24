# 03 — Phase 48 gate

**Goal:** version 0.10.0 is checked as a whole.

**To do**
- `scripts/gate_phase48.py` -> evals/phase48_gate.json: version and changelog; findings.json of 0.9.0 read by diff; the 7-series
  pack against the table; init on every board; triage OK; T1 and T2 times; gates 5 and 8-47 fresh.
- Gates 37, 38 and 41 time work in their own process against 60 s without a second try: use `shared_runs.timed`.
- Phase report; archive phase 48; propose the next phase.

**Done when:** gate passes; report committed; pushed.

**Out of scope:** new checks.
