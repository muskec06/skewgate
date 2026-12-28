# Phase 72 — Second processor family: TI AM6x

## Handoff notes

### 01-processor-sources — done (dc2dcfa)
- What exists: docs/triage/pack-sources.md "Processors, second family (phase-72/01)" with TI's numbers and pages; step files of phase 72
- Next step will use: rules/stm32mp1-ddr3.yaml (`clock` and lag window), constraints/init.py `FAMILIES`, `Family.processor`, `ST_PACKS`; `Group.with_package` (lengths only today, checks/t1/skew.py `_undecided`)
- Run: grep -n "Processors, second family" -A 45 docs/triage/pack-sources.md
- Decision: D-300 (TI AM6x)
- Open/problem: boards by `kicad-cli pcb import` from openbeagle.org (beagleplay, pocketbeagle-2, beagley-ai; LFS files); from Allegro no stackup and many shorts
