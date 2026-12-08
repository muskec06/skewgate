# skewgate progress report — 2026-12-08 — phase 6 phase end

## Summary
Phase 6 opened skewgate to boards from other ECAD tools: an own IPC-2581 reader maps any export
onto the same board model, an experimental Altium .RUL emitter turns constraints.yaml into
online-DRC rules, and `skewgate watch` reruns the checks on every save. The gate is open only
on reader equivalence, which needs kicad-cli (not in this container) (D-049).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-ipc2581-reader | 158e862 | stdlib XML reader; KiCad conventions (y down, F.Cu/InN.Cu/B.Cu, aliases kept). |
| 02-reader-equivalence (partial) | e16ce95 | kicad-marked test exports with kicad-cli and compares models and findings; not run here. |
| 03-altium-rules | 8199d60 | .RUL text rules (width, clearance, diff pairs, matched lengths) with sources; experimental. |
| 04-export-watch-docs | b3d35e4 | `skewgate watch` (mtime polling, settle check) and docs/workflows.md. |
| 05-phase6-gate (partial) | 942debf | Gate: IPC reader, Altium golden, watch pass; equivalence not run. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 202 passed, 6 skipped (kicad/slow) / green | 186 / green | green |
| IPC-2581 vs KiCad on four_layer fixture | same pads, vias, segments, routed delay (1e-3 ps) | — | identical |
| Reader equivalence on reference board | not run (no kicad-cli) | — | identical findings |
| T1 / T1+T2 on DDR4 board | 6.5 s / 30 s | same | < 10 s / < 5 min |

## New decisions
- D-047: IPC-2581 maps to KiCad conventions; copper renamed by stack order, aliases kept.
- D-048: Altium .RUL emitter experimental; delay limits converted only with --ps-per-mm.
- D-049: phase 6 closed with its gate open.

## Risks and open points
- IPC reader has only seen a hand-written file; first real KiCad/Altium export may expose details.
- .RUL record layout is not a published spec; one Altium import is needed to confirm it.
- Open gates: phase 4 (Vivado CSV), phase 5 (openEMS), phase 6 (kicad-cli).

## Next
- phase-7/01 HTML report, 02 GitHub Action, 03 user docs, 04 packaging, 05 licensing decision (owner), 06 gate.
- Needed from the user: pricing/licensing decision at phase-7/05; optional: an environment with
  kicad-cli and openEMS; the Vivado `pkg_delays.csv`; one Altium import test of the .RUL file.
