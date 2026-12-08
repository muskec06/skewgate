# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** waiting for the owner — 01 (confirm 21 pack/board limits, set verified), 03 (Vivado pkg_delays.csv for gate 4; accept or schedule gate 5 part 3, coupled-line solve), then rerun 05
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-7-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate open, D-041), 5 (gate open, D-046), 6 (gate open, D-049), 7

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate open) |
| 5 | T3 + DDR4 | 5 | done (gate open) |
| 6 | ECAD interop | 5 | done (gate open) |
| 7 | Product | 6 | done |
| 8 | Field validation | 5 | active |

## Phase 8 — Field validation

| Step | State | Commit |
| --- | --- | --- |
| [01-pack-source-check](steps/phase-8/01-pack-source-check.md) | partial | a1783c4 |
| [02-tool-environment](steps/phase-8/02-tool-environment.md) | done | 2cd59e8 |
| [03-close-open-gates](steps/phase-8/03-close-open-gates.md) | partial (gate 6 PASS; 5 and 4 wait for the owner) | c145c24 |
| [04a-third-board-add](steps/phase-8/04a-third-board-add.md) | done | 684f2c5 |
| [04b-third-board-triage](steps/phase-8/04b-third-board-triage.md) | done | a68e796 |
| [05-phase8-gate](steps/phase-8/05-phase8-gate.md) | partial (script runs: FAIL, owner items) | ba6970e |

## Open items

Carried over (gates open): phase 6 (D-049) reader equivalence needs kicad-cli; phase 5 (D-046) T3
needs openEMS (also finish phase-5/01 slow validation); phase 4 (D-041) needs the owner's Vivado
`pkg_delays.csv` for [02b-package-delays](steps/phase-4/02b-package-delays.md).
Owner reminder (asked 2026-12-08): remind the owner about the Vivado `pkg_delays.csv` at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 05-phase8-gate — partial (ba6970e)
- What exists: scripts/gate_phase8.py → evals/phase8_gate.json: FAIL (packs 21 limits unverified; gate 4 open; gate 5 part 3 n/a; gate 6 PASS; ButterStick 40 true / 0 false, 6.4 s)
- Next step will use: owner answers; then `uv run python scripts/gate_phase{4,5,6,8}.py`
- Run: uv run python scripts/gate_phase8.py
- Decision: none
- Open/problem: board-level "skewgate triage screen" limits can only be accepted by the owner, not verified from a document
- Left: owner verifies pack limits (01); Vivado CSV → phase-4/02b; gate 5 part 3 needs a coupled-line solver (new check) or owner acceptance; phase report and phase 9 proposal after the gate

### 04b-third-board-triage — done (a68e796)
- What exists: boards/butterstick/constraints.yaml (Lattice FPGA-TN-02038 limits, mil→ps at 6.5 ps/mm), docs/triage/butterstick.{md,yaml} (40 true / 0 false), graph via-pad overlap (inscribed circle)
- Next step will use: scripts/gate_phase7.py as model, evals/*.json, docs/triage/*.yaml
- Run: uv run skewgate check boards/butterstick/ButterStick.kicad_pcb --tier 3 --constraints boards/butterstick/constraints.yaml
- Decision: D-058 extended (via ring overlapping a pad joins it)
- Open/problem: second rank (U12) not measured; no Lattice impedance target, so T3 skips

### 04a-third-board-add — done (684f2c5)
- What exists: boards/butterstick via scripts/fetch_boards.sh (CERN-OHL-1.2), load.py MIN_VERSION 20211014 (KiCad 6), equivalence test covers it
- Next step will use: rules/ddr3.yaml derive regexes, boards/artix-dc-scm/constraints.yaml as model, docs/triage/*.yaml format
- Run: uv run skewgate lengths boards/butterstick/ButterStick.kicad_pcb --net-pattern '/FPGA-DDR3L/DQ*'
- Decision: D-059 (KiCad 6 accepted)
- Open/problem: net names /FPGA-DDR3L/LDQS_P etc. do not match the ddr3 pack derive; Lattice limits not sourced yet
