# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-34/03-release-0-5](steps/phase-34/03-release-0-5.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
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
| [01-package-data-in-rules](steps/phase-34/01-package-data-in-rules.md) | done | 1d9d91a |
| [02-three-pad-nets](steps/phase-34/02-three-pad-nets.md) | done | 5a7b2f4 |
| [03-release-0-5](steps/phase-34/03-release-0-5.md) | pending | |
| [04-phase34-gate](steps/phase-34/04-phase34-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 5.3 s, 6.6 s with a mask range in both values (gate 30 rerun in 33/04). The same code varies by about a third between containers.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk is off on all boards (D-158, D-161): no cited DDR noise limit; the screen flags 96 of 172 trial nets that solve under 5 %. Stubs, loops and nets with over 8 pads still count all pieces as if in one place.
- Gates 5 and 8-33 are stale since 34/01 (class choice in the reader, emitted rules, crosstalk times); they rerun in 34/04.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 02-three-pad-nets — done (5a7b2f4)
- What exists: board/length.py route_times (times from every pad, up to MAX_ROUTE_PADS); checks/t2/crosstalk.py Piece.arrival[driver][pad], add_up (largest over drivers and pads); trial of 172 nets in docs/triage/pack-sources.md: butterstick solve median 24.5 -> 17.9 %
- Next step will use: pyproject.toml version, CHANGELOG "Unreleased", goldens and docs/review.md, docs/quickstart.md, docs/workflows.md
- Run: uv run pytest -q tests/test_crosstalk_route.py
- Decision: D-170 (pieces of the other branch stay in the sum, against the step text)
- Open/problem: noise at two ends is still added, so a net with pieces on different branches can come out up to twice too high

### 01-package-data-in-rules — done (1d9d91a)
- What exists: checks/t1/kicad_skew.py skew_sets (SkewSet.package: file absent or delay not on the pads), used by emit_kicad_dru and emit_altium_rul(sets=); board/load.py _class_ranks; kicad_pro.py _prioritize (also ahead of classes without a priority and in old projects); tests/test_net_class.py
- Next step will use: checks/t2/crosstalk.py (Coupling.pieces, _Routes), board/length.py `runs`, sim/select.py crosstalk_candidates, trial table in docs/triage/pack-sources.md
- Run: uv run pytest -q tests/test_net_class.py tests/test_kicad_skew.py
- Decision: D-169
- Open/problem: no finding and no net class changes on the six boards; Altium files of artix-dc-scm (6 rules) and data-center-dram-tester (29) now hold none, as they judged lengths without the package delay

### 04-phase33-gate — done (011d8e0)
- What exists: scripts/gate_phase33.py (agreement, rule_tests, times, verdicts, gates) -> evals/phase33_gate.json PASS; phase-34 step files; report docs/reports/2026-12-23-phase-33-phase-end.md
- Next step will use: cli.py `_emit_input`, constraints/kicad_dru.py SkewSet and _why_not, checks/t1/kicad_skew.py skew_sets, the board reader's class patterns (D-165)
- Run: cd scripts && uv run python3 gate_phase33.py
- Decision: D-168 (phase 34 = release 0.5.0)
- Open/problem: `emit-kicad --board` ignores a missing package_delays file without a word (34/01)
