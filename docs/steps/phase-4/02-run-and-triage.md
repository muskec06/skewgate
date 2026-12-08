# 02 — Run and triage

**Goal:** All tiers on the reference board, every finding triaged as true, false alarm or rule gap.

**To do**
- Write boards/<name>/constraints.yaml: `includes: [ddr3, artix7]` plus board-specific entries (stackup targets, net-name prefixes); every limit cited.
- Run tiers 1 and 2; time each check; store out/ summaries (not committed) and a triage table in docs/triage/<name>.md: finding, verdict, reason.
- Fix false alarms in the checks (with a regression test each); rule gaps become notes for the owner.
- Record run times against the budgets (T1 < 10 s, T2 < 5 min).

**Done when:** every finding triaged; false alarms fixed or explained; tests green; pushed.

**Out of scope:** seeded faults (next step), T3.
