# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-1/02-connectivity
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-0-phase-end.md
**Finished phases:** 0

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | active |
| 2 | Constraint compiler | 5 | pending |
| 3 | T2 checks | 6 | pending |
| 4 | Reference board | 4 | pending |
| 5 | T3 + DDR4 | 5 | pending |
| 6 | ECAD interop | 5 | pending |
| 7 | Product | — | pending |

## Phase 1 — T1 fast checks

| Step | State | Commit |
| --- | --- | --- |
| [01-kicad-drc](steps/phase-1/01-kicad-drc.md) | done | 8fcef96 |
| [02-connectivity](steps/phase-1/02-connectivity.md) | pending | |
| [03-length-delay](steps/phase-1/03-length-delay.md) | pending | |
| [04-skew-groups](steps/phase-1/04-skew-groups.md) | pending | |
| [05-spacing](steps/phase-1/05-spacing.md) | pending | |
| [06-phase1-gate](steps/phase-1/06-phase1-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 01-kicad-drc — done (8fcef96)
- What exists: skewgate/board/kicad_drc.py (`run_drc`, `parse_drc`, `find_kicad_cli`, `DrcViolation` with parsed limit/measured), skewgate/checks/t1/kicad_drc.py (`@check("kicad.drc", 1)`, `to_findings`), `Board.source`, tests/data/drc_sample.json, tests/test_kicad_drc.py (fake kicad-cli scripts)
- Next step will use: register new t1 checks by importing them in skewgate/checks/t1/__init__.py; `Board.pads`, `Board.segments`, `Board.vias`, `Board.zones`
- Run: uv run pytest -q tests/test_kicad_drc.py
- Decision: D-020 (tool + DRC JSON live in board/), D-021 (missing tool = skipped, broken run = failed)
- Open/problem: DRC JSON sample is hand-written from the KiCad schema; real-tool test is `kicad`-marked and has not run here

### 05-phase0-gate — done (db66c85)
- What exists: scripts/gate_phase0.py (all fixtures load + run tier 3, writes evals/phase0_gate.json), tests/fixtures/large.py (`large_board(segments)`), tests/conftest.py (skips `kicad` tests without kicad-cli), tests/test_kicad_accepts.py, docs/steps/phase-2/*
- Next step will use: `SkipCheck` for a missing kicad-cli, `@check("kicad.<type>", 1)` in skewgate/checks/t1/, register by importing in t1/__init__.py
- Run: uv run python scripts/gate_phase0.py
- Decision: none new; 5,000-segment board loads in 0.21 s, 16 MB peak
- Open/problem: kicad-cli absent here, so the acceptance test of written fixtures by KiCad has not run yet

### 04-fixture-boards — done (2fa64d8)
- What exists: tests/fixtures/builder.py (`BoardBuilder`: `pad`, `track`, `via`, `zone`, `build() -> Board`, `write(path)`), tests/fixtures/boards.py (`FIXTURES`: bus_matched, bus_skewed, plane_split, open_net, tight_parallel), tests/fixtures/README.md (expected findings), tests/test_fixtures.py
- Next step will use: `FIXTURES[name]().build()` / `.write(tmp_path / "x.kicad_pcb")` in check tests
- Run: uv run pytest -q tests/test_fixtures.py
- Decision: fixtures are generated in tests, no fixture .kicad_pcb committed; coordinates rounded to 6 decimals for exact round trip
- Open/problem: fixtures use rotation 0 footprints only; rotated pads covered by tests/data/four_layer.kicad_pcb
