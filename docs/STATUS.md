# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-4/03-seeded-faults (02b partial: waits for the owner's Vivado CSV)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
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
| [02-run-and-triage](steps/phase-4/02-run-and-triage.md) | done | 128cd61 |
| [02b-package-delays](steps/phase-4/02b-package-delays.md) | partial | 50c3e0a |
| [03-seeded-faults](steps/phase-4/03-seeded-faults.md) | pending | |
| [04-phase4-gate](steps/phase-4/04-phase4-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 02b-package-delays — partial (50c3e0a)
- What exists: skewgate/board/package_delay.py (`parse_package_delays`, `load_package_delays`), `FpgaSpec.package_delays` (xdc now optional), t1.skew `package_delays()`, `Member.package_ps`, `NetLength.ends`
- Next step will use: boards/artix-dc-scm/constraints.yaml (commented fpga block with the Vivado command)
- Run: uv run pytest -q tests/test_package_delay.py
- Decision: D-039 (user-supplied Vivado CSV, never committed)
- Open/problem: public xc7a100tfgg484pkg.txt has no delays; AMD gives them only via Vivado
- Left: owner runs `link_design -part xc7a100tfgg484-1; write_csv pkg_delays.csv`; re-triage the 33 undecided rows

### 02-run-and-triage — done (128cd61)
- What exists: boards/artix-dc-scm/constraints.yaml (prefixes, endpoints, layer roles, T2 screen group), docs/triage/artix-dc-scm.md (every finding triaged), graph.py copper-overlap rules (`path_gap`, `track_in_pad`, `zones_overlap`), `net_lengths(..., endpoints)`, `ConstraintSet.prefixes/endpoints`
- Next step will use: `net_lengths` endpoints (FPGA pad = first endpoint), `skew._finding` messages, triage table rows "undecided"
- Run: uv run skewgate check boards/artix-dc-scm/artix-dc-scm.kicad_pcb --tier 2 --constraints boards/artix-dc-scm/constraints.yaml
- Decision: D-036 (copper overlap), D-037 (prefixes/endpoints), D-038 (crosstalk off until calibrated)
- Open/problem: 33 skew findings undecided without package delay; T1 5.5 s, T2 9.5 s on the board

### 01-choose-reference-board — done (b9a064b)
- What exists: scripts/fetch_boards.sh (pinned b9856f7 of antmicro/artix-dc-scm → boards/artix-dc-scm/, git-ignored), boards/README.md record (Apache-2.0, counts, times); fix in board/length.py (split nodes carry the track layer)
- Next step will use: `bash scripts/fetch_boards.sh`, then `uv run skewgate check boards/artix-dc-scm/artix-dc-scm.kicad_pcb --tier 2 --constraints <new constraints.yaml>` (ddr3 + artix7 packs; DDR3_* net names, FPGA U14, DRAM U7)
- Run: bash scripts/fetch_boards.sh && uv run skewgate info boards/artix-dc-scm/artix-dc-scm.kicad_pcb
- Decision: D-035 (pinned fetch, not committed); owner: Kintex-410T board may be the second board (noted in phase-5/04)
- Open/problem: 8 layers, KiCad 9 file; info 3.8 s, DDR3 lengths 4.3 s
