# skewgate progress report — 2026-12-08 — phase 7 phase end

## Summary
Phase 7 made skewgate usable outside the project: HTML report, GitHub Action, user docs,
an installable wheel with the rule packs, and the owner's licensing decision (AGPL-3.0-only
plus commercial licenses, D-052). The phase 7 gate passes. All seven planned phases are
done; phases 4, 5 and 6 still have open gates that need external tools or data.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 05-licensing-decision | 5afc4ce | Dual license recorded; LICENSE-COMMERCIAL.md; CLA first; ISC exception approved. |
| 06-phase7-gate | dad0064 | Wheel install, HTML report, doc tests and action entry point all pass. |
(01–04: see docs/reports/2026-12-08-phase-7-interim.md.)

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 226 passed, 6 skipped (kicad/slow) / green | 226 / green | green |
| Phase 7 gate | PASS | — | PASS |
| T1 / T1+T2 on DDR4 board | 6.5 s / 30 s | same | < 10 s / < 5 min |
| Open gates | phase 4 (Vivado CSV), 5 (openEMS), 6 (kicad-cli) | same | none |

## New decisions
- D-052: AGPL-3.0-only + commercial license; CLA before outside contributions; shellingham (ISC) approved.

## Risks and open points
- Nothing has run yet with kicad-cli or openEMS; a session or machine with both would close
  gates 5 and 6 and validate T3.
- First real-world inputs still missing: a KiCad/Altium IPC-2581 export, one Altium .RUL
  import, one GitHub Action run in a board repository.
- Rule-pack limits are all `verified: false` until checked against the cited documents.

## Next (proposal for the owner; not planned yet)
- Phase 8 "Field validation": environment with kicad-cli + openEMS; close gates 4–6; run on
  a third board; verify pack limits against UG583/UG586.
- Phase 9 "Release": PyPI and Marketplace publishing, CLA text, pricing page (owner decisions).
- Needed from the user: choose the next phase; optional: Vivado `pkg_delays.csv`.
