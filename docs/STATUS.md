# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-5/05-phase5-gate (01 partial: slow validation needs openEMS)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-4-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate open, D-041)

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate open) |
| 5 | T3 + DDR4 | 5 | active |
| 6 | ECAD interop | 5 | pending |
| 7 | Product | — | pending |

## Phase 5 — T3 + DDR4

| Step | State | Commit |
| --- | --- | --- |
| [01-openems-wrapper](steps/phase-5/01-openems-wrapper.md) | partial | 480c827 |
| [02-net-selection](steps/phase-5/02-net-selection.md) | done | 062ad1c |
| [03-ddr4-rule-pack](steps/phase-5/03-ddr4-rule-pack.md) | done | 3644f7f |
| [04-ddr4-board](steps/phase-5/04-ddr4-board.md) | done | 835046e |
| [05-phase5-gate](steps/phase-5/05-phase5-gate.md) | pending | |

Owner reminder (asked 2026-12-08): remind the owner about the Vivado `pkg_delays.csv` at the phase-5 gate.
Carried over from phase 4 (D-041): when the owner supplies `pkg_delays.csv`, finish
[02b-package-delays](steps/phase-4/02b-package-delays.md) and re-run `scripts/gate_phase4.py`.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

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

### 02-net-selection — done (062ad1c)
- What exists: skewgate/sim/select.py (`select_sections`, `Section`, impedance/crosstalk/via_stub candidates), skewgate/checks/t3/field_solve.py (`t3.field_solve`), schema `T3Budget` (`spec.t3`)
- Next step will use: rules/ddr3.yaml as the model for rules/ddr4.yaml, `packs.derive_groups`, tests/test_packs.py patterns
- Run: uv run pytest -q tests/test_t3_select.py
- Decision: D-043 (closed-form ranking, one section per kind and net, budget)
- Open/problem: only outer-layer impedance is solved; on the reference board T3 is skipped (no openEMS here) and lists DDR3_A0, A1, A10, A11, A12
