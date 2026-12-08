# Phase 2 — Constraint compiler (archived)

## Step table

| Step | State | Commit |
| --- | --- | --- |
| [01-constraints-schema](steps/phase-2/01-constraints-schema.md) | done | 908895a |
| [02-dru-emitter](steps/phase-2/02-dru-emitter.md) | done | 898f9cd |
| [03-netclasses-tuning](steps/phase-2/03-netclasses-tuning.md) | done | 26cbb84 |
| [04-rule-packs](steps/phase-2/04-rule-packs.md) | done | 9b76ba6 |
| [05-phase2-gate](steps/phase-2/05-phase2-gate.md) | done | 1bf03e4 |


## Old handoff notes

### 01-constraints-schema — done (908895a)
- What exists: skewgate/constraints/schema.py (`ConstraintSet`, `Limit`, `Source`, `Group`, `SpacingRule`, `NetClassSpec`, `ImpedanceTarget`, `.limits()`), constraints/model.py (`load_constraints`, `constraints_from_data`, `Constraints.spec`, `ConstraintsError.errors` with file:line), `skewgate constraints validate`
- Next step will use: `constraints.spec.net_classes / groups / spacing`, `Limit.value` (internal units) and `str(Limit.source)` for rule comments
- Run: uv run skewgate constraints validate tests/fixtures/constraints/bus.yaml
- Decision: D-026 (limit format, unit conversion, phase-1 formats removed)
- Open/problem: `includes` is parsed but not resolved yet (step 04)

### 02-dru-emitter — done (898f9cd)
- What exists: skewgate/constraints/kicad_dru.py (`emit_kicad_dru(constraints) -> str`, `kicad_patterns(glob)`), `skewgate constraints emit-kicad <yaml> --out x.kicad_dru [--force]`, tests/data/constraints_full.yaml, tests/data/golden/*.kicad_dru
- Next step will use: `kicad_patterns` for net-class patterns, `spec.net_classes`, `StackupDelays` (board/delay.py) for per-layer delay
- Run: uv run skewgate constraints emit-kicad tests/data/constraints_full.yaml --out /tmp/x.kicad_dru
- Decision: D-027 (rule layout, ps units, glob expansion, comments)
- Open/problem: '#' comments, ps units in `length`/`skew` and `hole_size` syntax not yet verified by kicad-cli (kicad-marked test); regenerate goldens with the CLI when output changes on purpose

### 03-netclasses-tuning — done (26cbb84)
- What exists: skewgate/constraints/kicad_pro.py (`build_patch(constraints, board)`, `patch_project(project, patch) -> (project, diff)`, `apply_patch(path, patch)`), `skewgate constraints kicad-pro <yaml> --board b.kicad_pcb [--out p.json] [--apply]`
- Next step will use: `constraints_from_data`, `ConstraintSet` entries; `includes` field still unresolved
- Run: uv run skewgate constraints kicad-pro tests/data/constraints_full.yaml --board tests/data/four_layer.kicad_pcb
- Decision: D-028 (patch workflow, pattern order, tuning profiles not written)
- Open/problem: KiCad 10 tuning-profile project key unknown → verify on a KiCad 10 install, then write profiles in apply_patch

### 04-rule-packs — done (9b76ba6)
- What exists: rules/ddr3.yaml, rules/artix7.yaml, skewgate/constraints/packs.py (`find_pack`, `load_pack`, `derive_groups`, `resolve(constraints, board) -> (constraints, notes)`, `unverified`), schema `PackFile`/`Derive`/`DeriveMember`, `Limit.verified`, `Report.notes`; pipeline resolves includes after loading the board
- Next step will use: `resolve`, `unverified`, `emit_kicad_dru`, `build_patch`, tests/fixtures/expected.py for the gate
- Run: uv run pytest -q tests/test_packs.py
- Decision: D-029 (pack format, override order, verified flag)
- Open/problem: every ddr3 value is verified: false (from memory of UG586, revision unconfirmed) → owner must check each value; package delay still not applied

### 05-phase2-gate — done (1bf03e4)
- What exists: scripts/gate_phase2.py (validate, tier 1 vs expectations, .kicad_dru, .kicad_pro patch per fixture; pack source check; evals/phase2_gate.json), docs/steps/phase-4/*
- Next step will use: `constraints.spec` (add `layers` roles and group `reference` to schema.py), `Board.zones` outlines, `StackupDelays` neighbours for the reference layer, tests/fixtures/expected.py (add TIER2)
- Run: uv run python scripts/gate_phase2.py
- Decision: none new
- Open/problem: KiCad acceptance of emitted rules skipped (no kicad-cli); phase-4/01 needs the owner's license approval of a reference board
