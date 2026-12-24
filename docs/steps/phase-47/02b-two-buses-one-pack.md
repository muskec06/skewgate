# 02b — Two buses of one pack

**Goal:** a board with DDR4 on the processor and on the logic (usual for Zynq UltraScale+) has both buses checked. Today
`prefixes` takes one prefix per pack and `init` writes the larger bus only.

**Read:** skewgate/constraints/packs.py `derive_groups`, `resolve`; constraints/schema.py `prefixes`, `endpoints`;
constraints/init.py `buses`, `_bus_pack`, `_tied_buses`

**To do**
- `prefixes: {ddr4: [PL_DDR4_, PS_DDR4_]}`: every group is derived per prefix; names stay unique and say which bus. One prefix as
  a string gives the names of today.
- init writes all buses with at least MIN_DQ data nets, with the endpoints of each; the plain case of one bus is unchanged.
- An address/command group per bus against the clock of that bus.

**Done when:** tests with two DDR4 buses (PS and PL) and two DDR3 buses on one 7-series part; seven boards unchanged; pushed.

**Out of scope:** more than one topology (component and DIMM) of one pack on a board.
