# Phase 56 — What the report says first

## Handoff notes

### 02-cited-before-guessed — done (92cb453)
- What exists: causes.py `worst`, `causes(findings, unverified)`; packs.py `unverified_sources`; `Report.unverified` in findings.json.
- Next step will use: docs/steps/phase-54/03-release-0120.md; tests/data/findings-0.11.0.json as the model for findings-0.12.0.json
  (it has to come from the code of tag-less 0.12.0, commit e8ca422, on flyby-fixture).
- Run: `uv run pytest -q tests/test_report_order.py`
- Decision: D-249 (guesses after cited limits, two per cause among the worst).
- Open/problem: none.

### 01-own-first — done (c316f8a)
- What exists: skewgate/report/causes.py `headline`, `capped`, `by_kicad`; summary and page count KiCad's DRC apart and after the own findings.
- Next step will use: write.py `_worst_first`, causes.py `causes`; the source of a finding (init's end in "guess: check").
- Run: `uv run pytest -q tests/test_report_order.py`
- Decision: D-248 (apart, "499 or more"; findings.json unchanged). Own error/warning here: artix 61/19, butterstick 60/0, tester 24/49,
  flyby 3/5, hdi 4/2, mpsoc 4/0, polarfire-som 0/0, zynq7020 24/1, zynq7035 101/135.
- Open/problem: library warnings stay findings, so that older reports compare.

## Phase 56 — What the report says first

| Step | State | Commit |
| --- | --- | --- |
| [01-own-first](steps/phase-56/01-own-first.md) | done | c316f8a |
| [02-cited-before-guessed](steps/phase-56/02-cited-before-guessed.md) | done | 92cb453 |
| [03-release-0130](steps/phase-56/03-release-0130.md) | done | 6db8a9f |
| [04-phase56-gate](steps/phase-56/04-phase56-gate.md) | done | ad94443 |
