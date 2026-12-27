# Phase 70 — Corners of IPC-2581 pads

## Handoff notes

### 02-limits-in-length — done (3eb4c8b)
- What exists: constraints/schema.py `Match` (max_skew, min/max_clock_lag in ps or mm), `Group.match_unit`; checks/t1/skew.py `Member.value(unit)`, `unit_of`; method `routed-length`; `DeviceRow.unit` (written only when mm)
- Next step will use: `max_skew: 40 mil`, `max_clock_lag: 590 mil` in rules/stm32mp*.yaml; one group holds one unit
- Run: uv run pytest -q tests/test_length_limits.py (45 kicad tests now: KiCad holds a rule in mm without a tuning profile and counts the die length)
- Decision: pydantic >= 2.12 (`exclude_if`), so that reports in ps are the same byte for byte (nine boards: findings, DRU and RUL equal)
- Open/problem: ST's "CLK at most 12 cm" and "second memory against the first" have no field: max_delay is a delay; notes in the packs, or a max_length, is for 71/03 to choose

### 01-processor-sources — done (1a315fe)
- What exists: docs/triage/pack-sources.md "Processors (phase-71/01)" with ST's numbers; step files of phase 71
- Next step will use: constraints/schema.py `max_skew`, `min_clock_lag`, `max_clock_lag` (`Delay` only today); checks/t1/skew.py `skew`, `_skew_margin`, `Member.ps_per_mm`; `Pad.die_length`
- Run: grep -n "Processors (phase-71" -A 30 docs/triage/pack-sources.md
- Decision: D-293 (STM32MP, one family), D-294 (limits given as a length are judged as lengths)
- Open/problem: lengths inside ST's packages are in Excel files of ST's example zips; terms of use not looked at (71/04). One of the four routed boards stores die lengths (32 pads)

### 03-phase70-gate — done (008a8a4)
- What exists: scripts/gate_phase70.py (`corners`, `moved`) -> evals/phase70_gate.json PASS; phase report
- Next step will use: the owner's choice; scripts/gate_phase70.py as the pattern of a gate
- Run: python3 scripts/run_gates.py 70
- Open/problem: no phase 71 is written; `corners` leaves out the three boards whose export takes kicad-cli minutes, and shapes other than circle, rectangle and oval

### 02-release-0260 — done (1b1f0a5)
- What exists: version 0.26.0 in pyproject.toml, CHANGELOG, review.md, golden files; tests/data/findings-0.25.0.json (run with the code of c12a680)
- Next step will use: scripts/gate_phase69.py as the pattern (`moved` counts other corners apart: nothing may be left there now), scripts/gate_alone.py PARTS, scripts/run_gates.py `EARLY` (9 entries at most: add 70, drop 66)
- Run: uv run pytest -q tests/test_findings_diff.py
- Open/problem: none; the owner is to be asked at the gate: a pilot on a customer's board, or further checks

### 01-corner-radii-of-ipc-2581 — done (917c751)
- What exists: board/ipc2581.py `_Prim` (shape, width, height, corner ratio), `_corner_radius`; `Pad.corner_ratio` and `PadShape.corner_ratio` from `RectRound`; radius 0 or four corners said not round make a `rect`
- Next step will use: pyproject version, CHANGELOG "Unreleased", tests/data/findings-0.25.0.json by the code of 0.25.0 (c12a680), docs/steps/phase-69/03 as the pattern
- Run: uv run pytest -q tests/test_ipc2581.py
- Open/problem: 115 public files old/new: 4,040 pads in 78 files have another corner, no finding changes, the 2,193 joints of two pads stay. (The 94 files of D-292 count shapes that no pad uses.) Gate 69 `moved`: 0 of 200 wrong on the IPC-2581 file (7 before). On three boards with a KiCad file every pad has the same corners from both files. Left as they are: `RectCham` pads (27 shapes, few files) have their cut corners in the area drawn for them, `Pad.chamfers` stays empty; a RectRound with some corners round and others not (none seen) counts as round at all four

## Phase 70 — Corners of IPC-2581 pads

| Step | State | Commit |
| --- | --- | --- |
| [01-corner-radii-of-ipc-2581](steps/phase-70/01-corner-radii-of-ipc-2581.md) | done | 917c751 |
| [02-release-0260](steps/phase-70/02-release-0260.md) | done | 1b1f0a5 |
| [03-phase70-gate](steps/phase-70/03-phase70-gate.md) | done | 008a8a4 |
