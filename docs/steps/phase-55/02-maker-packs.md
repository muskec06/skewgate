# 02 — Packs for the chosen makers

**Goal:** the chosen families get their maker's limits from `constraints init`.

**To do**
- Chosen in 01 (docs/triage/pack-sources.md, "Other FPGA makers"): altera-ddr3 (write leveling), altera-ddr3-balanced (Cyclone V, Arria V),
  efinix-lpddr4, gowin-ddr3.
- A pack each from the pages of step 01, lane rules by `derive_from`; what the maker gives no number for gets no limit and a note.
- Families in init.py by part name; docs/constraints.md table; a triage table row per limit.
- Limits in lengths are turned into delays only where the document gives the speed; else they stay lengths or are left out.

**Done when:** pack and init tests; findings of the boards here unchanged; pushed.

**Out of scope:** bank and pin rules of these families.
