# 03 — DDR4 rule pack

**Goal:** `rules/ddr4.yaml` in the same format as ddr3.yaml.

**To do**
- Byte-lane, address/command/control, clock and DQS groups derived from net names (DM/DBI, BG, ACT_n, PAR, ALERT_n included); skew, delay window, pair skew and stub limits.
- Every value cites the vendor document, revision and section; values not checked by the owner carry `verified: false`.
- Fly-by topology note: address/command delay is checked relative to CK per memory device.
- Tests: the pack loads, derivation on a code-built DDR4 net list gives the expected groups, every limit has a source.

**Done when:** tests green; check clean; pushed.

**Out of scope:** write leveling, DDR5.
