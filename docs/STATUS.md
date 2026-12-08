# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-4/02-run-and-triage
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-3-phase-end.md
**Finished phases:** 0, 1, 2, 3

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 4 | active |
| 5 | T3 + DDR4 | 5 | pending |
| 6 | ECAD interop | 5 | pending |
| 7 | Product | — | pending |

## Phase 4 — Reference board

| Step | State | Commit |
| --- | --- | --- |
| [01-choose-reference-board](steps/phase-4/01-choose-reference-board.md) | done | b9a064b |
| [02-run-and-triage](steps/phase-4/02-run-and-triage.md) | pending | |
| [03-seeded-faults](steps/phase-4/03-seeded-faults.md) | pending | |
| [04-phase4-gate](steps/phase-4/04-phase4-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 01-choose-reference-board — done (b9a064b)
- What exists: scripts/fetch_boards.sh (pinned b9856f7 of antmicro/artix-dc-scm → boards/artix-dc-scm/, git-ignored), boards/README.md record (Apache-2.0, counts, times); fix in board/length.py (split nodes carry the track layer)
- Next step will use: `bash scripts/fetch_boards.sh`, then `uv run skewgate check boards/artix-dc-scm/artix-dc-scm.kicad_pcb --tier 2 --constraints <new constraints.yaml>` (ddr3 + artix7 packs; DDR3_* net names, FPGA U14, DRAM U7)
- Run: bash scripts/fetch_boards.sh && uv run skewgate info boards/artix-dc-scm/artix-dc-scm.kicad_pcb
- Decision: D-035 (pinned fetch, not committed); owner: Kintex-410T board may be the second board (noted in phase-5/04)
- Open/problem: 8 layers, KiCad 9 file; info 3.8 s, DDR3 lengths 4.3 s

### 06-phase3-gate — done (aa6c3ee)
- What exists: scripts/gate_phase3.py (tiers 1+2 on all fixtures vs TIER2, T2 time on 5,000-segment board; evals/phase3_gate.json), docs/steps/phase-5/*, phase-3 report
- Next step will use: `skewgate info` / `skewgate lengths`, boards/README.md for the license record
- Run: uv run python scripts/gate_phase3.py
- Decision: none new (crosstalk grid cell = reach, same results)
- Open/problem: phase-4/01 needs the owner's approval of the board license before any board file is added

### 05-fpga-pins-xdc — done (3bbe160)
- What exists: skewgate/board/xdc.py (`parse_xdc`, `load_xdc`, `XdcPort`), skewgate/checks/t2/fpga_pins.py (`t2.fpga_pins`, `norm`, `net_volts`), schema `IoStandards` + `FpgaSpec` (sections `io_standards`, `fpga`), artix7 pack VCCO table, builder `pad(function=...)`, fixture `fpga_pins` + constraints/fpga.yaml/.xdc
- Next step will use: scripts/gate_phase2.py as the model for gate_phase3.py (tier-2 findings vs TIER2 for all fixtures), docs/PROJECT.md section 6 for phase-5 step files
- Run: uv run pytest -q tests/test_fpga_pins.py
- Decision: D-034 (own XDC reader; pin functions + family regexes)
- Open/problem: artix7 VCCO table unverified (UG471); differential input standards may legally sit in other banks
