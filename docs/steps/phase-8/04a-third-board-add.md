# 04a — Third board: add

**Goal:** The owner-approved third board (ButterStick r1.0, D-055) loads and measures.

**To do**
- Pin it in scripts/fetch_boards.sh; record source, commit and license in boards/README.md.
- Make the reader accept its file version if needed, validated against kicad-cli's IPC-2581 export.
- `skewgate info` and `skewgate lengths` run; record counts and load time.

**Done when:** board fetched and loading; reader equivalence passes on it; pushed.

**Out of scope:** constraints, tiers and triage (04b).
