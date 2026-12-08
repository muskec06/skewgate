# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-0/03-findings-report
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** none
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
| [03-findings-report](steps/phase-0/03-findings-report.md) | pending | |
| [04-fixture-boards](steps/phase-0/04-fixture-boards.md) | pending | |
| [05-phase0-gate](steps/phase-0/05-phase0-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 02-board-reader — done (7782d78)
- What exists: skewgate/board/sexpr.py (`parse`, `child`, `children`, `atoms`, `value`, `number`), board/model.py (frozen pydantic `Board`, `Pad`, `Via`, `Segment`, `Arc`, `Zone`, `Stackup`, `NetClass`), board/load.py (`load_board`, `BoardFormatError`), `skewgate info`
- Next step will use: `Board.pads/.segments/.vias/.nets`, `Point(x, y)`, layer names as strings
- Run: uv run skewgate info tests/data/four_layer.kicad_pcb
- Decision: D-017 (versions >= KiCad 8, net classes from .kicad_pro), D-018 (nets by name, copper order by name)
- Open/problem: 18 MB / 150k-segment synthetic board loads in ~4.5 s (parse 1.6 s, pydantic 2.5 s); use `model_construct` if T1 budget gets tight; die_delay and zone fills not read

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
