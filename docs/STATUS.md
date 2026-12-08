# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-6/01-ipc2581-reader
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-5-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate open, D-041), 5 (gate open, D-046)

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate open) |
| 5 | T3 + DDR4 | 5 | done (gate open) |
| 6 | ECAD interop | 5 | active |
| 7 | Product | — | pending |

## Phase 6 — ECAD interop

| Step | State | Commit |
| --- | --- | --- |
| [01-ipc2581-reader](steps/phase-6/01-ipc2581-reader.md) | pending | |
| [02-reader-equivalence](steps/phase-6/02-reader-equivalence.md) | pending | |
| [03-altium-rules](steps/phase-6/03-altium-rules.md) | pending | |
| [04-export-watch-docs](steps/phase-6/04-export-watch-docs.md) | pending | |
| [05-phase6-gate](steps/phase-6/05-phase6-gate.md) | pending | |

Carried over from phase 5 (D-046): where openEMS is installed, finish 01 (`pytest -m slow tests/test_openems.py`)
and re-run `scripts/gate_phase5.py`.
Carried over from phase 4 (D-041): when the owner supplies `pkg_delays.csv`, finish
[02b-package-delays](steps/phase-4/02b-package-delays.md) and re-run `scripts/gate_phase4.py`.
Owner reminder (asked 2026-12-08): remind the owner about the Vivado `pkg_delays.csv` (done at the phase-5 gate; repeat at the phase-6 gate).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 05-phase5-gate — partial (96038a2)
- What exists: scripts/gate_phase5.py (openEMS validation, T1-T3 on the DDR4 board, triage, crosstalk vs solved) → evals/phase5_gate.json
- Next step will use: phase-6/01: the board model in skewgate/board/model.py and the loader pattern of skewgate/board/load.py
- Run: uv run python scripts/gate_phase5.py  (needs bash scripts/fetch_boards.sh)
- Decision: D-046 (phase 5 closed with its gate open: no openEMS here)
- Open/problem: FAIL here: openEMS validation not run, t3.field_solve skipped; T3 solves no coupled pairs yet; source build of openEMS was not allowed in this session
- Left: run the gate where openEMS is installed; add coupled-pair solving for the crosstalk comparison

### 04-ddr4-board — done (835046e)
- What exists: boards/data-center-dram-tester/constraints.yaml, docs/triage/data-center-dram-tester.{md,yaml} (47 true, 1 undecided), KiCad 7 reading, `FpgaSpec.die_length_ps_per_mm`
- Next step will use: `scripts/gate_phase4.py` as the model for gate_phase5; triage yaml; `select_sections`, `openems.run`
- Run: uv run skewgate check boards/data-center-dram-tester/data-center-rdimm-ddr4-tester.kicad_pcb --tier 3 --constraints boards/data-center-dram-tester/constraints.yaml
- Decision: D-045 (KiCad 7 files; die length x ps/mm as package delay)
- Open/problem: times T1 6.5 s, T1+T2 30 s, T3 skipped (no openEMS); 1V0_SYS open net needs kicad-cli DRC

### 03-ddr4-rule-pack — done (3644f7f)
- What exists: rules/ddr4.yaml (UG583 DDR4, unverified: dq_lane 5 ps, addr_cmd 8 ps, pairs 1 ps, 40/80 ohm), tests/test_packs.py `test_ddr4_derivation`
- Next step will use: `includes: [ddr4]`, `prefixes: {ddr4: <prefix>}`, `endpoints` as on artix-dc-scm
- Run: uv run pytest -q tests/test_packs.py
- Decision: D-044 (one endpoint pair for fly-by; _T/_C not pair-checked; ALERT_N/RESET_N untimed)
- Open/problem: board candidates checked for 04: data-center-dram-tester (12 Cu, DDR4 RDIMM, Apache-2.0, KiCad 7 file) and kintex-410t-devboard (10 Cu, DDR3L, Apache-2.0, KiCad 9)

