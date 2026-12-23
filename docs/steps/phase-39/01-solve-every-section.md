# 01 — Solve every section

**Goal:** tier 3 stops at 5 sections (`t3.max_sections`), a limit made for solves of minutes. On the reference board it
solves 5 of 51 and lists the rest as not checked, though all of them would take a second or two.

**To do**
- Sections solved by skewgate's own code are all solved; `max_sections` keeps limiting openEMS runs only.
- Nets that share a cross-section, layer and target give one finding that names them, not one per net: measure on the
  committed boards how many findings a run then has. Triage files stay usable (`triage update`), old subjects explained.
- "Not checked" no longer lists own sections as over the budget. Update docs/t3.md, docs/constraints.md, `explain`.
- Give every new finding on the committed boards a verdict with a reason.

**Done when:** no own section is left out on any committed board; time and finding counts recorded; pushed.

**Out of scope:** new section kinds.
