# skewgate progress report — 2026-12-08 — phase 0 interim

## Summary
Four of five phase-0 steps are done: package skeleton, own KiCad board reader,
findings/report pipeline and synthetic fixture boards. No real check exists yet;
the pipeline runs end to end with registered dummy checks in tests.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-skeleton | f45cb1c | uv package, typer CLI, setup/check scripts, CI workflow |
| 02-board-reader | 7782d78 | Own s-expression parser and frozen board model; `skewgate info` |
| 03-findings-report | fd82e94 | Finding/Report model, findings.json + 30-line summary, check registry, exit codes 0/1/2 |
| 04-fixture-boards | 2fa64d8 | Code-built fixture boards with exact file round trip and documented expected findings |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 37 / green | — | green |
| T1 run time on reference board | n/a (no reference board, no checks) | — | < 10 s |
| T2 run time on reference board | n/a | — | < 5 min |
| False alarms on known-good board | n/a | — | 0 |
| Seeded faults detected | n/a (fixtures ready, no checks) | — | |
| Board load, synthetic 18 MB / 150k segments | ~4.5 s (parse 1.6 s) | — | well under T1 budget |

## New decisions
- D-016: ISC transitive deps (shellingham via typer) accepted as MIT-equivalent
- D-017: reader accepts KiCad 8+ file versions; net classes from .kicad_pro
- D-018: model refers to nets by name; copper layers ordered by name
- D-019: `--tier N` runs tiers 1..N; skipped vs failed checks; failed gives exit 2

## Risks and open points
- Board load time is dominated by pydantic validation → switch to `model_construct` in the reader if T1 gets tight
- KiCad 10 file version not verified against a real KiCad 10 file (no kicad-cli in container) → verify in phase 1 step 01 or with the owner's KiCad
- D-016 touches the dependency-license rule → owner may confirm or reject

## Next
- 05-phase0-gate, then phase 1 (T1 fast checks: kicad-cli DRC, connectivity, length/delay)
- Needed from the user: confirm D-016 (ISC license of a typer dependency) or not
