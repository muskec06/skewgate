# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-1/01-kicad-drc
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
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
| [01-kicad-drc](steps/phase-1/01-kicad-drc.md) | pending | |
| [02-connectivity](steps/phase-1/02-connectivity.md) | pending | |
| [03-length-delay](steps/phase-1/03-length-delay.md) | pending | |
| [04-skew-groups](steps/phase-1/04-skew-groups.md) | pending | |
| [05-spacing](steps/phase-1/05-spacing.md) | pending | |
| [06-phase1-gate](steps/phase-1/06-phase1-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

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

### 03-findings-report — done (fd82e94)
- What exists: report/model.py (`Finding`, `Severity`, `CheckRun`, `Report.exit_code`), report/write.py (`write_report`, `summary`, `sort_findings`), checks/registry.py (`@check(rule_id, tier)`, `SkipCheck`, `run_checks`, `select`, `load_builtin_checks`), constraints/model.py (`Constraints` raw-data stub, `load_constraints`), pipeline.py (`run_pipeline`)
- Next step will use: `run_pipeline(board_path, tier, constraints_path, specs=None) -> Report`; checks register by importing modules from checks/t1..t3 `__init__`
- Run: uv run skewgate check tests/data/four_layer.kicad_pcb --tier 1 --out out/
- Decision: D-019 (tier N runs 1..N; skipped vs failed, failed gives exit 2)
- Open/problem: Constraints holds raw YAML only until phase 2; timings make findings.json differ between runs (findings order is stable)
