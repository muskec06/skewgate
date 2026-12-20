# 01 — A public fly-by board

**Goal:** per-device screening runs on a real board, not only the synthetic fixture (D-133).

**To do**
- Search for a KiCad board with two or more on-board DRAMs in fly-by (CK and address/command
  daisy-chained) under a license that allows redistribution (CLAUDE.md, boards/README.md).
- If found: fetch it in `scripts/fetch_boards.sh` (pinned commit, like butterstick), README row,
  `constraints init` -> constraints.yaml, T2 run, triage every finding (docs/triage/<board>.md/.yaml).
- If none is found: record the search (sources, why each was rejected) in docs/triage/ and mark
  the step skipped; no board is committed without a license.

**Done when:** a board is screened and triaged, or the search is recorded; pushed.

**Out of scope:** new checks; boards without a redistribution license.
