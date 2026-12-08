# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-3/01-layer-role-reference
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-2-phase-end.md
**Finished phases:** 0, 1, 2

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | active |
| 4 | Reference board | 4 | pending |
| 5 | T3 + DDR4 | 5 | pending |
| 6 | ECAD interop | 5 | pending |
| 7 | Product | — | pending |

## Phase 3 — T2 checks

| Step | State | Commit |
| --- | --- | --- |
| [01-layer-role-reference](steps/phase-3/01-layer-role-reference.md) | pending | |
| [02-via-stub](steps/phase-3/02-via-stub.md) | pending | |
| [03-crosstalk-screen](steps/phase-3/03-crosstalk-screen.md) | pending | |
| [04-decoupling-count](steps/phase-3/04-decoupling-count.md) | pending | |
| [05-fpga-pins-xdc](steps/phase-3/05-fpga-pins-xdc.md) | pending | |
| [06-phase3-gate](steps/phase-3/06-phase3-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 05-phase2-gate — done (1bf03e4)
- What exists: scripts/gate_phase2.py (validate, tier 1 vs expectations, .kicad_dru, .kicad_pro patch per fixture; pack source check; evals/phase2_gate.json), docs/steps/phase-4/*
- Next step will use: `constraints.spec` (add `layers` roles and group `reference` to schema.py), `Board.zones` outlines, `StackupDelays` neighbours for the reference layer, tests/fixtures/expected.py (add TIER2)
- Run: uv run python scripts/gate_phase2.py
- Decision: none new
- Open/problem: KiCad acceptance of emitted rules skipped (no kicad-cli); phase-4/01 needs the owner's license approval of a reference board

### 04-rule-packs — done (9b76ba6)
- What exists: rules/ddr3.yaml, rules/artix7.yaml, skewgate/constraints/packs.py (`find_pack`, `load_pack`, `derive_groups`, `resolve(constraints, board) -> (constraints, notes)`, `unverified`), schema `PackFile`/`Derive`/`DeriveMember`, `Limit.verified`, `Report.notes`; pipeline resolves includes after loading the board
- Next step will use: `resolve`, `unverified`, `emit_kicad_dru`, `build_patch`, tests/fixtures/expected.py for the gate
- Run: uv run pytest -q tests/test_packs.py
- Decision: D-029 (pack format, override order, verified flag)
- Open/problem: every ddr3 value is verified: false (from memory of UG586, revision unconfirmed) → owner must check each value; package delay still not applied

### 03-netclasses-tuning — done (26cbb84)
- What exists: skewgate/constraints/kicad_pro.py (`build_patch(constraints, board)`, `patch_project(project, patch) -> (project, diff)`, `apply_patch(path, patch)`), `skewgate constraints kicad-pro <yaml> --board b.kicad_pcb [--out p.json] [--apply]`
- Next step will use: `constraints_from_data`, `ConstraintSet` entries; `includes` field still unresolved
- Run: uv run skewgate constraints kicad-pro tests/data/constraints_full.yaml --board tests/data/four_layer.kicad_pcb
- Decision: D-028 (patch workflow, pattern order, tuning profiles not written)
- Open/problem: KiCad 10 tuning-profile project key unknown → verify on a KiCad 10 install, then write profiles in apply_patch
