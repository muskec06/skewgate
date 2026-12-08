# skewgate progress report — 2026-12-08 — phase 1 interim

## Summary
Four of six phase-1 steps are done: KiCad DRC wrapper, own connectivity check,
length/delay engine and delay-group checks. On the fixtures, `t1.open_net` and
`t1.skew` give exactly the expected findings; spacing and the gate remain.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-kicad-drc | 8fcef96 | kicad-cli DRC as findings; skipped without kicad-cli, failed (exit 2) on a broken run |
| 02-connectivity | 46fa5df | Per-net island count without KiCad; summary "connections: N complete, M open" |
| 03-length-delay | c36bd6e | Pad-to-pad length incl. via height and die length; stripline/microstrip delay from stackup |
| 04-skew-groups | 6d5df3f | Group window skew, relative skew, pair skew and absolute delay range with cited sources |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 70 passed, 2 kicad skipped / green | 37 / green | green |
| T1 run time on reference board | n/a (no reference board until phase 4) | n/a | < 10 s |
| Connectivity, 50k segments | 0.4 s | — | part of T1 |
| Lengths, 50k segments / 100 nets | 1.7 s | — | part of T1 |
| False alarms on fixtures (open_net, skew) | 0 | n/a | 0 |
| Seeded faults detected (fixtures) | open_net 1/1, bus_skewed 1/1 | n/a | all |

## New decisions
- D-020/D-021: kicad-cli runs and DRC JSON parsing in board/; missing tool = skipped, broken run = failed
- D-022: zones count as filled over their outline; checks may add a summary note
- D-023: length/delay conventions (via center-to-center, Hammerstad microstrip, die delay excluded)
- D-024: best-window skew naming the outlier net; _P/_N pairs

## Risks and open points
- Package (pad-to-die) delay is not in delay values → phase 2 artix7 pack (UG/package files)
- Microstrip ignores solder mask (delay slightly low on outer layers) → T3 field solver in phase 5
- kicad-cli still never run here; KiCad 10 version number unverified → owner run of `pytest -m kicad`

## Next
- 05-spacing, 06-phase1-gate, then phase 2 (constraints schema)
- Needed from the user: confirm D-016 (ISC dependency); optionally run kicad-marked tests locally
