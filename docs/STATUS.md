# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-8/02-tool-environment — waiting for the owner (where to install kicad-cli + openEMS); 01 partial: owner confirms pack values
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-7-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate open, D-041), 5 (gate open, D-046), 6 (gate open, D-049), 7

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate open) |
| 5 | T3 + DDR4 | 5 | done (gate open) |
| 6 | ECAD interop | 5 | done (gate open) |
| 7 | Product | 6 | done |
| 8 | Field validation | 5 | active |

## Phase 8 — Field validation

| Step | State | Commit |
| --- | --- | --- |
| [01-pack-source-check](steps/phase-8/01-pack-source-check.md) | partial | a1783c4 |
| [02-tool-environment](steps/phase-8/02-tool-environment.md) | pending (owner) | |
| [03-close-open-gates](steps/phase-8/03-close-open-gates.md) | pending | |
| [04-third-board](steps/phase-8/04-third-board.md) | pending (owner: pick from docs/triage/third-board-shortlist.md) | |
| [05-phase8-gate](steps/phase-8/05-phase8-gate.md) | pending | |

## Open items

Carried over (gates open): phase 6 (D-049) reader equivalence needs kicad-cli; phase 5 (D-046) T3
needs openEMS (also finish phase-5/01 slow validation); phase 4 (D-041) needs the owner's Vivado
`pkg_delays.csv` for [02b-package-delays](steps/phase-4/02b-package-delays.md).
Owner reminder (asked 2026-12-08): remind the owner about the Vivado `pkg_delays.csv` at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 01-pack-source-check — partial (a1783c4)
- What exists: docs/triage/pack-sources.md (status per pack limit), rules/ddr3.yaml sources for DQ-DQS and addr-CK now UG586 v4.2 "DDR3 SDRAM, Trace Lengths"
- Next step will use: owner's PDF copies of UG586/UG583/UG471 to confirm values
- Run: uv run skewgate constraints validate boards/artix-dc-scm/constraints.yaml
- Decision: D-053 (phase 8 chosen); values only corroborated, `verified` stays false
- Open/problem: docs.amd.com renders by script; DDR3 pair skew 2 ps and impedances not found on the pages read
- Left: verbatim confirmation of every row; UG583 and UG471 not read

### 06-phase7-gate — done (dad0064)
- What exists: scripts/gate_phase7.py (wheel install, HTML, docs, action) → evals/phase7_gate.json: PASS
- Next step will use: owner's choice of the next phase (proposal in docs/reports/2026-12-08-phase-7-phase-end.md)
- Run: uv run python scripts/gate_phase7.py
- Decision: none
- Open/problem: gates of phases 4-6 still open (Vivado CSV, openEMS, kicad-cli)

### 05-licensing-decision — done (5afc4ce)
- What exists: LICENSE-COMMERCIAL.md, README license section, CONTRIBUTING.md (CLA first), docs/licenses.md (ISC approved)
- Next step will use: tests/test_package.py, tests/test_report_html.py, tests/test_docs.py, tests/test_ci.py, scripts/gate_phase6.py as model
- Run: bash scripts/check.sh
- Decision: D-052 (option A: AGPL-3.0-only + commercial; CLA; shellingham ISC approved)
- Open/problem: CLA text and prices are the owner's (outside the repo)
