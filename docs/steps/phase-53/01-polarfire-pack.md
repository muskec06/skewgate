# 01 — PolarFire LPDDR4 pack

**Goal:** an LPDDR4 bus on a PolarFire SoC gets its own maker's limits instead of AMD's.

**To do**
- Microchip "PolarFire Family Memory Controller User Guide", rev. H, sections 7.4.2.3 and 7.4.2.4. Read each value from the PDF, not from
  this file; the web page says: DATA to DQS within 50 ps; address and control within 25 to 50 ps; CLK/CA/control to DQ/DQS within
  100 ps; impedance 40/80 or 50/100 ohm; trace length below two inches. Where the guide gives a range or a choice, take the wider
  value for the limit and say so in the pack.
- A pack for it with the groups of rules/lpddr4.yaml, without a second copy of the derive rules if the loader allows it.
- init takes it for a known part (`MPFS...`, `MPF...`) and leaves out the note about foreign limits. DDR3 and DDR4 sections (7.1, 7.3): only
  look whether they have numbers, and list them for later.
- docs/constraints.md, docs/triage/pack-sources.md, tests on built boards.

**Done when:** pack and init tests; the boards here unchanged; pushed.

**Out of scope:** bank and pin rules of PolarFire; the vendor's file in the repo (D-096).
