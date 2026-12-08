# 04 — Skew groups

**Goal:** Findings for delay matching inside groups and against a reference net.

**To do**
- Minimal constraints input for this phase (replaced by the phase 2 schema): YAML with groups `{name, nets (globs), max_skew_ps, relative_to (optional net/pair), min_ps/max_ps (optional)}`.
- Check `t1.skew`: for each group compute delay per net (step 03), report nets outside the window with measured, limit and the offset needed in ps and mm.
- Check `t1.delay_range`: absolute min/max per group.
- Differential pairs: intra-pair skew when a group marks pairs.
- Fixtures: `bus_matched` passes, `bus_skewed` gives one finding naming the long net.

**Done when:** tests green; check clean; pushed.

**Out of scope:** deriving groups from DDR pin names (phase 2).
