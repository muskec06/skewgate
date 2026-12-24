# 03 — An UltraScale+ board

**Goal:** the new packs are tried on a real design.

**Read:** boards/README.md; scripts/fetch_boards.sh; docs/triage/

**To do**
- Look for an open KiCad board with an UltraScale or UltraScale+ part and DDR4 whose license allows redistribution. Record the
  search. Add it with constraints from `init`, run tier 2, triage every own finding.
- When there is none: a fixture made by a script (as hdi-fixture) with the pin names of a real package, nothing copied.

**Done when:** board or fixture in place with triage; pushed.

**Out of scope:** boards without a clear license.
