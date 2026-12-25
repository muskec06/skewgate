# 01 — Limits of other FPGA makers: sources

**Goal:** it is known which other FPGA makers publish DDR layout limits that can be cited.

**To do**
- Intel/Altera (Cyclone V, Cyclone 10, Arria V/10, MAX 10), Efinix (Trion, Titanium), Gowin (Arora), Lattice beyond ECP5 (CrossLink-NX,
  CertusPro-NX): find the maker's own document, read the pages, write down document, revision, section and number.
- Each goes into docs/triage/pack-sources.md: usable, or why not (no numbers, login needed, relative to a tool's report).
- Vendor files stay outside the repo (D-096).
- Choose at most three packs for the next step, by what public boards use.

**Done when:** a row per family with a verdict; packs chosen; pushed.

**Out of scope:** writing packs; processors without FPGA (i.MX, STM32MP, Rockchip).
