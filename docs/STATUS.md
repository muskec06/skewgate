# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-29/01-mask-in-solver](steps/phase-29/01-mask-in-solver.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-22-phase-28-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate PASS with the owner's pkg_delays.csv, D-096) |
| 5 | T3 + DDR4 | 5 | done (gate PASS) |
| 6 | ECAD interop | 5 | done (gate PASS) |
| 7 | Product | 6 | done |
| 8 | Field validation | 7 | done (gate PASS) |
| 9 | Accuracy | 5 | done (gate PASS; HDI deferred, D-067) |
| 10 | Coverage | 4 | done (gate PASS) |
| 11 | Solver reach | 4 | done (gate PASS) |
| 12 | Hardening | 4 | done (gate PASS) |
| 13 | Release readiness | 4 | done (gate PASS) |
| 14 | Coverage II | 4 | done (gate PASS) |
| 15 | Workflow | 4 | done (gate PASS) |
| 16 | Review speed | 4 | done (gate PASS) |
| 17 | Review in CI | 4 | done (gate PASS) |
| 18 | Speed II | 4 | done (gate PASS) |
| 19 | Repeatability | 4 | done (gate PASS) |
| 20 | Transparency | 4 | done (gate PASS) |
| 21 | Onboarding | 4 | done (gate PASS) |
| 22 | Onboarding II | 4 | done (gate PASS) |
| 23 | Second FPGA vendor | 4 | done (gate PASS) |
| 24 | ECP5 pins | 5 | done (gate PASS) |
| 25 | Two ranks | 4 | done (gate PASS) |
| 26 | Fly-by | 4 | done (gate PASS) |
| 27 | Fly-by II | 7 | done (gate PASS) |
| 28 | DIMM and naming | 4 | done (gate PASS) |
| 29 | Outer-layer delay | 4 | active |

## Phase 29 — Outer-layer delay

| Step | State | Commit |
| --- | --- | --- |
| [01-mask-in-solver](steps/phase-29/01-mask-in-solver.md) | pending | |
| [02-outer-layer-speed](steps/phase-29/02-outer-layer-speed.md) | pending | |
| [03-rescreen](steps/phase-29/03-rescreen.md) | pending | |
| [04-phase29-gate](steps/phase-29/04-phase29-gate.md) | pending | |

## Open items

- T1 budget: met since kicad.drc is a tier-2 check (D-148); the reference board's T1 wall time is 5.0 s.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 04-phase28-gate — done (03a53eb)
- What exists: scripts/gate_phase28.py (naming, dimm, verdicts, gates) -> evals/phase28_gate.json PASS; phase-29 step files; report docs/reports/2026-12-22-phase-28-phase-end.md
- Next step will use: skewgate/sim/coupled.py (CoupledLine, CoupledResult, solve_extrapolated; no mask today), StackupDelays (board/delay.py), the F.Mask/B.Mask rows of Board.stackup
- Run: cd scripts && uv run python3 gate_phase28.py
- Decision: D-148 (kicad.drc is a tier-2 check, owner's choice); D-149 (phase 29 = outer-layer delay)
- Open/problem: step 29/02 must keep the solve out of the T1 hot path (T1 is own checks only now)

### 03-zynq-verdicts — done (5531eaf)
- What exists: length.py build_length_graph `late` joins (no shortcut through overlapping copper), test_overlapping_meander_is_no_shortcut; docs/triage/zynq7035-som.md "Where the spread came from"
- Next step will use: scripts/gate_phase27.py as the model for gate_phase28.py; docs/triage/zynq7035-som.yaml (6 true, 8 undecided); artix-dc-scm now has 63 findings
- Run: uv run pytest -q tests/test_length_delay.py tests/test_zynq7035_som.py
- Decision: D-147
- Open/problem: outer-layer speed ignores solder mask and pair coupling: CK on zynq7035-som is 5.94 ps/mm here, about 5.70 solved, 5.97 in the designer's profile; this alone keeps 7 skew findings undecided (candidate for phase 29). C111.1 needs a look in KiCad 10

### 02-dimm-windows — done (3318c26)
- What exists: ConstraintSet.topology, PackFile.topologies/for_topology (schema.py), rules/ddr3+ddr4.yaml `topologies.dimm`, init _is_dimm, compare "topology" line, data-center-dram-tester on `topology: {ddr4: dimm}`
- Next step will use: docs/triage/zynq7035-som.md/.yaml (14 undecided), board/length.py net_lengths, Pad.die_delay
- Run: uv run pytest -q tests/test_packs.py -k dimm
- Decision: D-146 (ddr3 DIMM: lag reported, no limit)
- Open/problem: DIMM impedance (UG583 Table 38: DQS 66 ohm vs 76 in the pack) not swapped, it would change T3 findings; init on multi-bus boards does not look for a DIMM socket
