# 03b — Lanes from the memory's balls

**Goal:** init groups a DDR3 bus by what the DRAM's balls are, whatever the nets are called (docs/triage/blind-runs.md, 6 to 10).

**Read:** the second-round part of docs/triage/blind-runs.md; skewgate/constraints/lanes.py; skewgate/constraints/init.py `_pin_lanes`

**To do**
- The ball functions of the DDR3 x16 (96 balls) and x8 (78 balls) packages as data, with their source.
- When names and balls disagree, or names give no bus, init writes the groups from the balls and says so.
- Measure all boards of both rounds again with the same count.

**Done when:** the table has a third row pair; init output of the boards here unchanged; tests; pushed.

**Out of scope:** DDR4 and LPDDR balls; bits swapped inside a byte.
