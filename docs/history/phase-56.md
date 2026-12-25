# Phase 56 — What the report says first

## Handoff notes

### 01-stubs-without-limit — done (d972844)
- What exists: `SkipCheck(reason, note)`; via_stub.py `longest_stubs`, `stub_span`; return_via.py `farthest`, `_changes`; `LISTED` in registry.py
- Next step will use: skewgate/constraints/init.py, the notes that `build` collects and the CLI prints as "check: ..."
- Run: uv run pytest -q tests/test_via_stub.py tests/test_return_via.py
- Decision: D-251 (a skipped check may carry a note of what it measured)
- Checked: own findings of the nine boards unchanged; 673 return-via findings at a trial limit of 0.3 mm equal to the old code's
- Open/problem: a skipped check still shows 0 s run time; on a dense 12-layer board the return-via note costs about 3 s

### 04-phase56-gate — done (ad94443)
- What exists: scripts/gate_phase56.py -> evals/phase56_gate.json PASS; phase-57 step files; report docs/reports/2026-12-25-phase-56-phase-end.md
- Next step will use: docs/steps/phase-57/01-stubs-without-limit.md; checks/t2/crosstalk.py (the note of D-197) as the model
- Run: python3 scripts/run_gates.py 56
- Decision: D-250 (phase 57)
- Open/problem: none

### 03-release-0130 — done (6db8a9f)
- What exists: version 0.13.0 (pyproject, CHANGELOG, goldens, docs/review.md); tests/data/findings-0.12.0.json written by the code of e8ca422.
- Next step will use: gate_phase54.release / old_report as the model (VERSION 0.13.0, OLD 0.12.0); causes.py `headline`, `worst`; gate_phase55's parts.
- Run: `uv run pytest -q -m package tests/test_package.py`
- Decision: none. Own findings of the nine boards here are the same with the code of 0.12.0 and 0.13.0.
- Open/problem: not published (D-093, the owner's decision).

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
