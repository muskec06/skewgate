# 01 — Constraints schema

**Goal:** One typed, validated `constraints.yaml` format that replaces the phase-1 minimal YAML.

**To do**
- `skewgate/constraints/schema.py` (pydantic v2, frozen, `extra="forbid"`): board info, stackup targets (impedance per layer/net class, ohm), net classes (width, clearance, diff pair width/gap), groups (nets as globs, pairs, `max_skew_ps`, `relative_to`, `min_ps`/`max_ps`), spacing rules, `includes` of rule packs.
- Every limit is a `Limit` value: `{value, unit, source: {document, revision, section}}`; a limit without a source is a validation error (D-007).
- Unit handling: accept mm/mil/ps/ns/ohm in YAML, store internal units (mm, ps, ohm, Hz).
- `load_constraints(path)` returns the typed model with sha256; clear error with YAML path and line on invalid input.
- Migrate phase-1 checks (skew, delay_range, spacing) and their test YAML to the new model; keep the fixtures' expectations unchanged.
- `skewgate constraints validate <c.yaml>` prints counts and the first errors.

**Done when:** phase-1 checks run on the new schema; tests green; check clean; pushed.

**Out of scope:** rule packs, KiCad rule emitting, deriving groups from pin names.
