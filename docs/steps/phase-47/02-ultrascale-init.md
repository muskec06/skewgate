# 02 — `constraints init` for UltraScale and UltraScale+

**Goal:** a board with such a part gets the right family and packs without editing.

**Read:** skewgate/constraints/init.py `FAMILIES`, `PS_PACK`; docs/constraints.md; UG583 for the PS DDR4 values

**To do**
- Part names XCKU, XCVU, XCAU, XCSU, XCZU (also XAZU, XCK26 as on modules) -> family pack ultrascale; ddr4 pack for a DDR4 bus.
- The DDR controller of Zynq UltraScale+ (`PS_DDR_*` pins): are the limits of the ddr4 pack the ones UG583 gives for the PS? Where
  they differ, a pack of its own as for zynq7.

**Done when:** init on a fixture with each kind of name; seven boards unchanged; pushed.

**Out of scope:** LPDDR4.
