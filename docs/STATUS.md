# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-35/01-unseen-board](steps/phase-35/01-unseen-board.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-23-phase-34-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34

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
| 34 | Release 0.5.0 | 4 | done (gate PASS) |
| 35 | Field validation II | 4 | active |

## Phase 35 — Field validation II

| Step | State | Commit |
| --- | --- | --- |
| [01-unseen-board](steps/phase-35/01-unseen-board.md) | pending | |
| [02-first-run-triage](steps/phase-35/02-first-run-triage.md) | pending | |
| [03-shorter-gates](steps/phase-35/03-shorter-gates.md) | pending | |
| [04-phase35-gate](steps/phase-35/04-phase35-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 5.5 s, 6.8 s with a mask range in both values (gate 30 rerun in 34/04). The same code varies by about a third between containers.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk is off on all boards (D-158, D-161): no cited DDR noise limit; the screen flags 96 of 172 trial nets that solve under 5 %. Stubs, loops and nets with over 8 pads still count all pieces as if in one place.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 04-phase34-gate — done (7d66ec6)
- What exists: scripts/gate_phase34.py (release, documents, rule_tests, trial, times, verdicts, gates) -> evals/phase34_gate.json PASS; phase-35 step files; report docs/reports/2026-12-23-phase-34-phase-end.md
- Next step will use: scripts/fetch_boards.sh, boards/README.md, `skewgate constraints init`, docs/triage/zynq7035-som.md as the model (same FPGA family)
- Run: cd scripts && uv run python3 gate_phase34.py
- Decision: D-171 (phase 35 = field validation II)
- Open/problem: none new

### 03-release-0-5 — done (cf8ad7c)
- What exists: version 0.5.0 (pyproject, uv.lock, goldens, docs/review.md); CHANGELOG "0.5.0", behaviour changes first; a findings.json of the 0.4.0 code (butterstick, T1) reads in `diff` and `--previous`; the commands of docs/workflows.md ran on hdi-fixture (KiCad and IPC-2581)
- Next step will use: scripts/gate_phase31.py (release, documents) and gate_phase32.py (trial) as models, scripts/run_gates.py 5 8..33 (about 95 min, gate 19 alone 42)
- Run: uv run pytest -q -m package
- Open/problem: no git tag set and nothing uploaded (D-093)

### 02-three-pad-nets — done (5a7b2f4)
- What exists: board/length.py route_times (times from every pad, up to MAX_ROUTE_PADS); checks/t2/crosstalk.py Piece.arrival[driver][pad], add_up (largest over drivers and pads); trial of 172 nets in docs/triage/pack-sources.md: butterstick solve median 24.5 -> 17.9 %
- Next step will use: pyproject.toml version, CHANGELOG "Unreleased", goldens and docs/review.md, docs/quickstart.md, docs/workflows.md
- Run: uv run pytest -q tests/test_crosstalk_route.py
- Decision: D-170 (pieces of the other branch stay in the sum, against the step text)
- Open/problem: noise at two ends is still added, so a net with pieces on different branches can come out up to twice too high
