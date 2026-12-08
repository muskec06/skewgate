# Phase 0 — Foundation (archived)

## Step table

| Step | State | Commit |
| --- | --- | --- |
| [01-skeleton](steps/phase-0/01-skeleton.md) | done | f45cb1c |
| [02-board-reader](steps/phase-0/02-board-reader.md) | done | 7782d78 |
| [03-findings-report](steps/phase-0/03-findings-report.md) | done | fd82e94 |
| [04-fixture-boards](steps/phase-0/04-fixture-boards.md) | done | 2fa64d8 |
| [05-phase0-gate](steps/phase-0/05-phase0-gate.md) | done | db66c85 |


## Old handoff notes

### 01-skeleton — done (f45cb1c)
- What exists: pyproject.toml (uv/hatchling, ruff line 120, pyright strict on skewgate/), skewgate/cli.py (typer `app`: `check`, `--version`), empty sub-packages board/report/checks/t1-3/constraints/eval, scripts/setup.sh, scripts/check.sh, .github/workflows/ci.yml, tests/test_cli.py
- Next step will use: `skewgate.board` package (empty), `skewgate.cli.check(board, tier, constraints)`
- Run: bash scripts/setup.sh && bash scripts/check.sh
- Decision: D-016 (ISC transitive deps accepted); ruff line-length 120 to fit existing scripts/progress.py
- Open/problem: kicad-cli and openEMS absent in the container; scripts map deprecated UV_NATIVE_TLS to UV_SYSTEM_CERTS

### planning — done
- What exists: CLAUDE.md, docs/ (PROJECT, DECISIONS, STATUS, CONTINUE, steps for phases 0–1), scripts/progress.py, LICENSE (AGPL-3.0)
- Next step will use: docs/steps/phase-0/01-skeleton.md
- Run: python3 scripts/progress.py
- Open/problem: no code, pyproject or CI yet; step 01 creates them

### 02-board-reader — done (7782d78)
- What exists: skewgate/board/sexpr.py (`parse`, `child`, `children`, `atoms`, `value`, `number`), board/model.py (frozen pydantic `Board`, `Pad`, `Via`, `Segment`, `Arc`, `Zone`, `Stackup`, `NetClass`), board/load.py (`load_board`, `BoardFormatError`), `skewgate info`
- Next step will use: `Board.pads/.segments/.vias/.nets`, `Point(x, y)`, layer names as strings
- Run: uv run skewgate info tests/data/four_layer.kicad_pcb
- Decision: D-017 (versions >= KiCad 8, net classes from .kicad_pro), D-018 (nets by name, copper order by name)
- Open/problem: 18 MB / 150k-segment synthetic board loads in ~4.5 s (parse 1.6 s, pydantic 2.5 s); use `model_construct` if T1 budget gets tight; die_delay and zone fills not read

### 03-findings-report — done (fd82e94)
- What exists: report/model.py (`Finding`, `Severity`, `CheckRun`, `Report.exit_code`), report/write.py (`write_report`, `summary`, `sort_findings`), checks/registry.py (`@check(rule_id, tier)`, `SkipCheck`, `run_checks`, `select`, `load_builtin_checks`), constraints/model.py (`Constraints` raw-data stub, `load_constraints`), pipeline.py (`run_pipeline`)
- Next step will use: `run_pipeline(board_path, tier, constraints_path, specs=None) -> Report`; checks register by importing modules from checks/t1..t3 `__init__`
- Run: uv run skewgate check tests/data/four_layer.kicad_pcb --tier 1 --out out/
- Decision: D-019 (tier N runs 1..N; skipped vs failed, failed gives exit 2)
- Open/problem: Constraints holds raw YAML only until phase 2; timings make findings.json differ between runs (findings order is stable)

### 04-fixture-boards — done (2fa64d8)
- What exists: tests/fixtures/builder.py (`BoardBuilder`: `pad`, `track`, `via`, `zone`, `build() -> Board`, `write(path)`), tests/fixtures/boards.py (`FIXTURES`: bus_matched, bus_skewed, plane_split, open_net, tight_parallel), tests/fixtures/README.md (expected findings), tests/test_fixtures.py
- Next step will use: `FIXTURES[name]().build()` / `.write(tmp_path / "x.kicad_pcb")` in check tests
- Run: uv run pytest -q tests/test_fixtures.py
- Decision: fixtures are generated in tests, no fixture .kicad_pcb committed; coordinates rounded to 6 decimals for exact round trip
- Open/problem: fixtures use rotation 0 footprints only; rotated pads covered by tests/data/four_layer.kicad_pcb

### 05-phase0-gate — done (db66c85)
- What exists: scripts/gate_phase0.py (all fixtures load + run tier 3, writes evals/phase0_gate.json), tests/fixtures/large.py (`large_board(segments)`), tests/conftest.py (skips `kicad` tests without kicad-cli), tests/test_kicad_accepts.py, docs/steps/phase-2/*
- Next step will use: `SkipCheck` for a missing kicad-cli, `@check("kicad.<type>", 1)` in skewgate/checks/t1/, register by importing in t1/__init__.py
- Run: uv run python scripts/gate_phase0.py
- Decision: none new; 5,000-segment board loads in 0.21 s, 16 MB peak
- Open/problem: kicad-cli absent here, so the acceptance test of written fixtures by KiCad has not run yet
