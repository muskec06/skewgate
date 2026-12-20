# 03 — Per-device summary in the report

**Goal:** a reviewer sees fly-by and rank results per DRAM at a glance, not only inside the
t1.skew note.

**To do**
- From the measured members (no new checks): one row per DRAM (endpoint pair) with its groups,
  worst address/command skew vs limit, CK-to-DQS lag vs window (or "no limit"), finding count.
- Shown in summary.txt and report.html (deterministic order: by refdes); `findings.json` gets the
  same rows under a new key (format version noted in CHANGELOG).
- Tests on the fly-by fixture (U5 row shows the lag finding) and butterstick (U11, U12 rows).

**Done when:** tests pass; pushed.

**Out of scope:** new limits; changes to findings.
