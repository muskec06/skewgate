# Phase 2 — Constraint compiler (history)

## Old handoff notes

### 01-constraints-schema — done (908895a)
- What exists: skewgate/constraints/schema.py (`ConstraintSet`, `Limit`, `Source`, `Group`, `SpacingRule`, `NetClassSpec`, `ImpedanceTarget`, `.limits()`), constraints/model.py (`load_constraints`, `constraints_from_data`, `Constraints.spec`, `ConstraintsError.errors` with file:line), `skewgate constraints validate`
- Next step will use: `constraints.spec.net_classes / groups / spacing`, `Limit.value` (internal units) and `str(Limit.source)` for rule comments
- Run: uv run skewgate constraints validate tests/fixtures/constraints/bus.yaml
- Decision: D-026 (limit format, unit conversion, phase-1 formats removed)
- Open/problem: `includes` is parsed but not resolved yet (step 04)
