# 03b — A DDR5 pack

**Goal:** a board with DDR5, soldered or in a DIMM slot, is judged by the limits of UG863 v1.12.

**To do**
- rules/ddr5.yaml with the limits for components and for DIMMs; DDR5 RDIMM and SO-DIMM have two sub-channels.
- `constraints init` takes it for CA0 to CA13 or the slot; notes as in 03a.
- The three public boards with DDR5 from `init` to the report; findings stay outside the repo.

**Done when:** tests, with a seeded fault per limit; no false finding left without a known cause; pushed.

**Out of scope:** Altera's limits.
