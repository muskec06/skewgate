# Phase 49 — Blind runs

## Handoff notes

### 03b-memory-balls — done (e7ecfa4)
- What exists: constraints/balls.py (`BALLS`, `drams`, `aliases`, `renamed`); constraints field `names`; init.py `build` compares `_build`'s groups with the balls; `CK`/`~{CK}` is a pair (pairs.py `_overbar`)
- Next step will use: docs/triage/blind-runs.md (both rounds, six rows), tests of 02a-03b for gate 49
- Run: uv run pytest -q tests/test_balls.py
- Decision: D-226
- Open/problem: only DDR3 x16 (96 balls); resistor arrays (RN) between memory and controller are not joined, such a bus gets no groups

## Phase 49 — Blind runs

| Step | State | Commit |
| --- | --- | --- |
| [01-first-round](steps/phase-49/01-first-round.md) | done | e3031e1 |
| [02a-pair-names](steps/phase-49/02a-pair-names.md) | done | b17f040 |
| [02b-bus-names](steps/phase-49/02b-bus-names.md) | done | 5648c96 |
| [02c-old-files](steps/phase-49/02c-old-files.md) | done | 5963d90 |
| [03-second-round](steps/phase-49/03-second-round.md) | done | db9f004 |
| [03b-memory-balls](steps/phase-49/03b-memory-balls.md) | done | e7ecfa4 |
| [03c-series-parts](steps/phase-49/03c-series-parts.md) | done | 898ce3b |
| [03d-faster-t1](steps/phase-49/03d-faster-t1.md) | done | 8983571 |
| [04-phase49-gate](steps/phase-49/04-phase49-gate.md) | done | dda0eeb |
