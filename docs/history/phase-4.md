
### 01-choose-reference-board — done (b9a064b)
- What exists: scripts/fetch_boards.sh (pinned b9856f7 of antmicro/artix-dc-scm → boards/artix-dc-scm/, git-ignored), boards/README.md record (Apache-2.0, counts, times); fix in board/length.py (split nodes carry the track layer)
- Next step will use: `bash scripts/fetch_boards.sh`, then `uv run skewgate check boards/artix-dc-scm/artix-dc-scm.kicad_pcb --tier 2 --constraints <new constraints.yaml>` (ddr3 + artix7 packs; DDR3_* net names, FPGA U14, DRAM U7)
- Run: bash scripts/fetch_boards.sh && uv run skewgate info boards/artix-dc-scm/artix-dc-scm.kicad_pcb
- Decision: D-035 (pinned fetch, not committed); owner: Kintex-410T board may be the second board (noted in phase-5/04)
- Open/problem: 8 layers, KiCad 9 file; info 3.8 s, DDR3 lengths 4.3 s
