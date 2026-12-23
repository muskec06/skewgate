# 01 — Solved impedance in tier 2

**Goal:** every section of tier 3 is solved in 0 to 2 s per board, so an impedance miss need not wait for tier 3.

**To do**
- A tier-2 check for impedance sections (traces and pairs) with skewgate's own solve; tier 3 keeps via-stub resonance
  and, with `t3.openems: true`, the openEMS runs. No section gives a finding in both tiers.
- Rule id: choose one, record it, and keep verdicts usable (`triage update`, committed triage files, CHANGELOG).
- `explain`, the "not checked" list, docs/t3.md, docs/constraints.md; T2 time of every committed board before and after.

**Done when:** same impedance findings as before, now from tier 2; T2 within its budget; tests; pushed.

**Out of scope:** new section kinds.
