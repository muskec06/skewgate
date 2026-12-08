# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-5/03-ddr4-rule-pack (01 partial: slow validation needs openEMS)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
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
| [03-ddr4-rule-pack](steps/phase-5/03-ddr4-rule-pack.md) | pending | |
| [04-ddr4-board](steps/phase-5/04-ddr4-board.md) | pending | |
| [05-phase5-gate](steps/phase-5/05-phase5-gate.md) | pending | |

Carried over from phase 4 (D-041): when the owner supplies `pkg_delays.csv`, finish
[02b-package-delays](steps/phase-4/02b-package-delays.md) and re-run `scripts/gate_phase4.py`.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 02-net-selection — done (062ad1c)
- What exists: skewgate/sim/select.py (`select_sections`, `Section`, impedance/crosstalk/via_stub candidates), skewgate/checks/t3/field_solve.py (`t3.field_solve`), schema `T3Budget` (`spec.t3`)
- Next step will use: rules/ddr3.yaml as the model for rules/ddr4.yaml, `packs.derive_groups`, tests/test_packs.py patterns
- Run: uv run pytest -q tests/test_t3_select.py
- Decision: D-043 (closed-form ranking, one section per kind and net, budget)
- Open/problem: only outer-layer impedance is solved; on the reference board T3 is skipped (no openEMS here) and lists DDR3_A0, A1, A10, A11, A12

### 01-openems-wrapper — partial (480c827)
- What exists: skewgate/sim/openems.py (`Microstrip` + `.z0`, `microstrip_from_board`, `mesh`, `build_xml`, `run`, `read_probe`, `dft`, `s11`, `find_openems`, `OpenEmsError`), `StackupDelays.outer_dielectric`
- Next step will use: `run(ms, f_max, load_r, work)` → `SimResult(freqs, z_in, seconds)`, `find_openems()` for skipping T3
- Run: uv run pytest -q tests/test_openems.py  (slow: -m slow, needs openEMS)
- Decision: D-042 (XML + probe files, subprocess only)
- Open/problem: openEMS not installable here (not in apt); the XML layout follows openEMS docs but has never run
- Left: run `pytest -m slow tests/test_openems.py` where openEMS is installed; fix XML details if openEMS rejects it
