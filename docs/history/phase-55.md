# Phase 55 — Other FPGA makers

## Handoff notes

### 04-phase55-gate — done (b533d8f)
- What exists: scripts/gate_phase55.py -> evals/phase55_gate.json PASS; phase-56 step files; report docs/reports/2026-12-25-phase-55-phase-end.md
- Next step will use: docs/steps/phase-56/01-own-first.md; skewgate/report/write.py `summary`
- Run: python3 scripts/run_gates.py 55
- Decision: D-247 (phase 56)
- Open/problem: none

### 03-maker-boards — done (ba19080)
- What exists: docs/triage/blind-runs.md, sixth round; init.py `_strobed`, `_is_dram`, `_die_hint`; no DDR pack for SDR SDRAM, HyperRAM, PSRAM.
- Next step will use: gate parts packs (limits of the four packs), parts, no pack without strobes; findings of the own boards.
- Run: `uv run pytest -q tests/test_lpddr4_init.py tests/test_maker_packs.py`
- Decision: D-246 (a DDR pack needs a strobe name on the board).
- Open/problem: no public KiCad board with DDR3 beside an Altera or Gowin part was found; those packs are tested on built boards only.

### 02-maker-packs — done (2b811df)
- What exists: rules/altera-ddr3, altera-ddr3-balanced, efinix-lpddr4, gowin-ddr3.yaml; init.py `MAKER_PACKS` and four families; `within` in PackFile.
- Next step will use: `skewgate constraints init` on public boards with 5C, 5A, 10CX, GW2A, GW5A, Ti parts.
- Run: `uv run pytest -q tests/test_maker_packs.py`
- Decision: D-245 (recommendations are named as such; lengths only at the document's speed; `within`).
- Open/problem: Gowin's clock length and its +/-50 mil between groups are notes, not checks; DDR4 on Arria 10 still gets AMD's limits with a note.

### 01-maker-sources — done (876c713)
- What exists: docs/triage/pack-sources.md, section "Other FPGA makers": six rows with document, section and number.
- Next step will use: that section; rules/polarfire-ddr3.yaml and init.py `FAMILIES`, `POLARFIRE` as the model.
- Run: `grep -n "Other FPGA makers" -A 30 docs/triage/pack-sources.md`
- Decision: four packs of three makers: Altera DDR3 with and without write leveling, Efinix LPDDR4, Gowin DDR3.
- Open/problem: Lattice Nexus and Efinix Trion have no usable numbers; Altera and Efinix call theirs recommendations, the packs must say so.

## Phase 55 — Other FPGA makers

| Step | State | Commit |
| --- | --- | --- |
| [01-maker-sources](steps/phase-55/01-maker-sources.md) | done | 876c713 |
| [02-maker-packs](steps/phase-55/02-maker-packs.md) | done | 2b811df |
| [03-maker-boards](steps/phase-55/03-maker-boards.md) | done | ba19080 |
| [04-phase55-gate](steps/phase-55/04-phase55-gate.md) | done | b533d8f |
