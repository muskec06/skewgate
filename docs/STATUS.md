# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-34/01-package-data-in-rules](steps/phase-34/01-package-data-in-rules.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-23-phase-33-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33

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
| 29 | Outer-layer delay | 4 | done (gate PASS) |
| 30 | Stackup tolerance | 4 | done (gate PASS) |
| 31 | Release 0.4.0 | 4 | done (gate PASS) |
| 32 | Crosstalk along the route | 4 | done (gate PASS) |
| 33 | Rules in KiCad | 5 | done (gate PASS) |
| 34 | Release 0.5.0 | 4 | active |

## Phase 34 — Release 0.5.0

| Step | State | Commit |
| --- | --- | --- |
| [01-package-data-in-rules](steps/phase-34/01-package-data-in-rules.md) | pending | |
| [02-three-pad-nets](steps/phase-34/02-three-pad-nets.md) | pending | |
| [03-release-0-5](steps/phase-34/03-release-0-5.md) | pending | |
| [04-phase34-gate](steps/phase-34/04-phase34-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 5.3 s, 6.6 s with a mask range in both values (gate 30 rerun in 33/04). The same code varies by about a third between containers.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk is off on all boards (D-158, D-161): no cited DDR noise limit; the screen flags 96 of 172 trial nets that solve under 5 %. Nets with three pads (butterstick DQ) count all pieces as if in one place: step 34/02.
- Board reader: a net matched by several class patterns gets the first one; KiCad goes by class priority (D-165). No net differs on the four public boards. Step 34/01.
- `emit-kicad --board` with a missing package_delays file writes rules as if the package had no delay: step 34/01.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 04-phase33-gate — done (011d8e0)
- What exists: scripts/gate_phase33.py (agreement, rule_tests, times, verdicts, gates) -> evals/phase33_gate.json PASS; phase-34 step files; report docs/reports/2026-12-23-phase-33-phase-end.md
- Next step will use: cli.py `_emit_input`, constraints/kicad_dru.py SkewSet and _why_not, checks/t1/kicad_skew.py skew_sets, the board reader's class patterns (D-165)
- Run: cd scripts && uv run python3 gate_phase33.py
- Decision: D-168 (phase 34 = release 0.5.0)
- Open/problem: `emit-kicad --board` ignores a missing package_delays file without a word (34/01)

### 03b-pad-entry — done (d76d580)
- What exists: board/length.py build_length_graph (`in_pads`); tests/test_length_delay.py PAD_ENTRY, with KiCad's lengths
- Findings: 193 on six boards (195 before): t1.pair_skew CK0 and CK1 on butterstick had verdict true and were false alarms; tester values moved up to 5.6 ps, the same findings remain
- Next step will use: checks/t1/kicad_skew.py skew_sets; gates that pin values (25, 27, 28) may need the new numbers, look at the cause first
- Run: uv run pytest -q tests/test_length_delay.py
- Decision: D-167
- Open/problem: against KiCad, 80 lane nets of zynq7035-som agree to 0.004 ps (median), at most 1.4 ps, all of the largest on DQS pairs (one pair speed in KiCad)

### 03-skew-rules — done (5eb8cbd)
- What exists: checks/t1/kicad_skew.py skew_sets(board, constraints), constraints/kicad_dru.py SkewSet, _why_not; tests/test_kicad_skew.py. Rules from packs: zynq7035-som 8, flyby 4, hdi 1; artix-dc-scm and tester 0 (package delay not on the pads), butterstick 0 (three pads)
- Next step will use: board/length.py build_length_graph, the `inside` branch (track end in a pad); measured numbers are in the step file
- Run: uv run pytest -q tests/test_kicad_skew.py
- Decision: D-166
- Open/problem: on zynq7035-som 80 lane nets agree with KiCad to 0.004 ps (median), but four differ by 2.2 to 2.9 ps: a fault in our length, step 33/03b (added before the gate)
