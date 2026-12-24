# 01 — Blind runs, first round

**Goal:** find out where skewgate stumbles on boards nobody here has looked at.

**Read:** docs/triage/mpsoc-fixture.md (the last search); docs/history/phase-35.md

**To do**
- Collect routed open KiCad boards with an FPGA or SoC and DDR2 to DDR4 or LPDDR, at least five, not used here before. They stay
  outside the repo whatever their license; record name, commit, license, part and result in docs/triage/blind-runs.md.
- For each: `constraints init` as it is, then tier 2. Record crashes, wrong packs, lanes or strobes not found, checks that skip
  without need, run time, and findings that look false.
- Order the problems by how many boards show them.

**Done when:** the table is written with a list of problems; pushed.

**Out of scope:** fixes; judging other people's designs (no findings about them in the repo).
