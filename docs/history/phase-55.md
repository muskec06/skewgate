# Phase 55 — Other FPGA makers

## Handoff notes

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
