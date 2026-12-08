# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-2/05-phase2-gate
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-2-interim.md
**Finished phases:** 0, 1

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | active |
| 3 | T2 checks | 6 | pending |
| 4 | Reference board | 4 | pending |
| 5 | T3 + DDR4 | 5 | pending |
| 6 | ECAD interop | 5 | pending |
| 7 | Product | — | pending |

## Phase 2 — Constraint compiler

| Step | State | Commit |
| --- | --- | --- |
| [01-constraints-schema](steps/phase-2/01-constraints-schema.md) | done | 908895a |
| [02-dru-emitter](steps/phase-2/02-dru-emitter.md) | done | 898f9cd |
| [03-netclasses-tuning](steps/phase-2/03-netclasses-tuning.md) | done | 26cbb84 |
| [04-rule-packs](steps/phase-2/04-rule-packs.md) | done | 9b76ba6 |
| [05-phase2-gate](steps/phase-2/05-phase2-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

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

### 02-dru-emitter — done (898f9cd)
- What exists: skewgate/constraints/kicad_dru.py (`emit_kicad_dru(constraints) -> str`, `kicad_patterns(glob)`), `skewgate constraints emit-kicad <yaml> --out x.kicad_dru [--force]`, tests/data/constraints_full.yaml, tests/data/golden/*.kicad_dru
- Next step will use: `kicad_patterns` for net-class patterns, `spec.net_classes`, `StackupDelays` (board/delay.py) for per-layer delay
- Run: uv run skewgate constraints emit-kicad tests/data/constraints_full.yaml --out /tmp/x.kicad_dru
- Decision: D-027 (rule layout, ps units, glob expansion, comments)
- Open/problem: '#' comments, ps units in `length`/`skew` and `hole_size` syntax not yet verified by kicad-cli (kicad-marked test); regenerate goldens with the CLI when output changes on purpose
