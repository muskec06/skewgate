# Phase 35 — Field validation II

## Handoff notes

### 01-unseen-board — done (98020f4)
- What exists: boards/zynq7020-som (fetched), its constraints.yaml, docs/triage/zynq7020-som.md with the first run of 0.5.0: no crash, 32 findings, all wrong or with a wrong value, three causes
- Next step will use: that list of causes
- Run: uv run skewgate check boards/zynq7020-som/Zynq_SoM.kicad_pcb --tier 2 --constraints boards/zynq7020-som/constraints.yaml
- Decision: none
- Open/problem: none

## Phase 35 — Field validation II

| Step | State | Commit |
| --- | --- | --- |
| [01-unseen-board](steps/phase-35/01-unseen-board.md) | done | 98020f4 |
| [02-first-run-triage](steps/phase-35/02-first-run-triage.md) | done | 98020f4 |
| [03-shorter-gates](steps/phase-35/03-shorter-gates.md) | done | f0b98e3 |
| [04-phase35-gate](steps/phase-35/04-phase35-gate.md) | done | f0b98e3 |
