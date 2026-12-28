# 04a — What did not run, and what rests on nothing

**Goal:** no report looks clean, or finds faults, because of something that the file does not hold.

**To do** (points 1 to 4 of docs/triage/pilot-marble.md, one test for each)
- No stackup, or zones without a fill: init says so with what to do, and the head of the report says that the main check did not run.
- KiCad's default stackup: t2.impedance does not judge; one line instead.
- DRC violations that the project excludes are counted, not reported.
- t2.impedance on short pieces and t2.layer_role on tracks inside a via.
- The 247 public files and the nine boards of the repo: what else changes, and why.

**Done when:** the four points are fixed; pushed.

**Out of scope:** points 5 to 8 (step 04b); new checks.
