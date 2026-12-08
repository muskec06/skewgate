# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-0/05-phase0-gate
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-0-interim.md
**Finished phases:** none

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | active |
| 1 | T1 fast checks | 6 | pending |
| 2 | Constraint compiler | 5 | pending |
| 3 | T2 checks | 6 | pending |
| 4 | Reference board | 4 | pending |
| 5 | T3 + DDR4 | 5 | pending |
| 6 | ECAD interop | 5 | pending |
| 7 | Product | — | pending |

## Phase 0 — Foundation

| Step | State | Commit |
| --- | --- | --- |
| [01-skeleton](steps/phase-0/01-skeleton.md) | done | f45cb1c |
| [02-board-reader](steps/phase-0/02-board-reader.md) | done | 7782d78 |
| [03-findings-report](steps/phase-0/03-findings-report.md) | done | fd82e94 |
| [04-fixture-boards](steps/phase-0/04-fixture-boards.md) | done | 2fa64d8 |
| [05-phase0-gate](steps/phase-0/05-phase0-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 04-fixture-boards — done (2fa64d8)
- What exists: tests/fixtures/builder.py (`BoardBuilder`: `pad`, `track`, `via`, `zone`, `build() -> Board`, `write(path)`), tests/fixtures/boards.py (`FIXTURES`: bus_matched, bus_skewed, plane_split, open_net, tight_parallel), tests/fixtures/README.md (expected findings), tests/test_fixtures.py
- Next step will use: `FIXTURES[name]().build()` / `.write(tmp_path / "x.kicad_pcb")` in check tests
- Run: uv run pytest -q tests/test_fixtures.py
- Decision: fixtures are generated in tests, no fixture .kicad_pcb committed; coordinates rounded to 6 decimals for exact round trip
- Open/problem: fixtures use rotation 0 footprints only; rotated pads covered by tests/data/four_layer.kicad_pcb

### 03-findings-report — done (fd82e94)
- What exists: report/model.py (`Finding`, `Severity`, `CheckRun`, `Report.exit_code`), report/write.py (`write_report`, `summary`, `sort_findings`), checks/registry.py (`@check(rule_id, tier)`, `SkipCheck`, `run_checks`, `select`, `load_builtin_checks`), constraints/model.py (`Constraints` raw-data stub, `load_constraints`), pipeline.py (`run_pipeline`)
- Next step will use: `run_pipeline(board_path, tier, constraints_path, specs=None) -> Report`; checks register by importing modules from checks/t1..t3 `__init__`
- Run: uv run skewgate check tests/data/four_layer.kicad_pcb --tier 1 --out out/
- Decision: D-019 (tier N runs 1..N; skipped vs failed, failed gives exit 2)
- Open/problem: Constraints holds raw YAML only until phase 2; timings make findings.json differ between runs (findings order is stable)

### 02-board-reader — done (7782d78)
- What exists: skewgate/board/sexpr.py (`parse`, `child`, `children`, `atoms`, `value`, `number`), board/model.py (frozen pydantic `Board`, `Pad`, `Via`, `Segment`, `Arc`, `Zone`, `Stackup`, `NetClass`), board/load.py (`load_board`, `BoardFormatError`), `skewgate info`
- Next step will use: `Board.pads/.segments/.vias/.nets`, `Point(x, y)`, layer names as strings
- Run: uv run skewgate info tests/data/four_layer.kicad_pcb
- Decision: D-017 (versions >= KiCad 8, net classes from .kicad_pro), D-018 (nets by name, copper order by name)
- Open/problem: 18 MB / 150k-segment synthetic board loads in ~4.5 s (parse 1.6 s, pydantic 2.5 s); use `model_construct` if T1 budget gets tight; die_delay and zone fills not read
