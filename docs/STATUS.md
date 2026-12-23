# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-33/02-tuning-profiles](steps/phase-33/02-tuning-profiles.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-23-phase-32-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32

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
| 33 | Rules in KiCad | 4 | active |

## Phase 33 — Rules in KiCad

| Step | State | Commit |
| --- | --- | --- |
| [01-kicad-10](steps/phase-33/01-kicad-10.md) | done | c5bbef3 |
| [02-tuning-profiles](steps/phase-33/02-tuning-profiles.md) | pending | |
| [03-skew-rules](steps/phase-33/03-skew-rules.md) | pending | |
| [04-phase33-gate](steps/phase-33/04-phase33-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 6.4 s, 6.5 s with a mask range in both values (gate 30 rerun in 32/04). The same code varies by about a third between containers.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk is off on all boards (D-158, D-161): no cited DDR noise limit; the screen flags 96 of 172 trial nets that solve under 5 %. Nets with three pads (butterstick DQ) count all pieces as if in one place.
- KiCad rules in ps do nothing without a tuning profile (D-162); profiles, pair skew and strobe skew are steps 33/02 and 33/03.
- Gates 5 and 8-32 are stale since 33/01 (timeout in board/kicad_drc.py); they rerun in 33/04. The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 01-kicad-10 — done (c5bbef3)
- What exists: scripts/install_tools.sh (KiCad 10.0.9, replaces 9), scripts/fetch_boards.sh (copies .kicad_dru), scripts/setup.sh (warns below 10), kicad.drc limit 300 s; comparison in docs/triage/kicad-10.md
- Next step will use: skewgate/constraints/kicad_pro.py, tests/kicad_probe.py, boards/zynq7035-som/XC7Z035.kicad_pro + .kicad_dru (profiles and rules in ps that act)
- Run: uv run pytest -q -m "kicad and not slow and not package" (12 pass, no skip; about 4 min, run tests/test_reader_equivalence.py by board in parallel)
- Decision: D-164
- Open/problem: 50 diff_pair_gap warnings on zynq7035-som not reviewed one by one

### 04-phase32-gate — done (88caa3e)
- What exists: scripts/gate_phase32.py (times, model, trial, emitted_rules, verdicts, gates) -> evals/phase32_gate.json PASS; phase-33 step files; report docs/reports/2026-12-23-phase-32-phase-end.md
- Next step will use: scripts/install_tools.sh, skewgate/board/kicad_drc.py, tests/kicad_probe.py, kicad.* rows of the triage files, scripts/gate_phase16.py (time)
- Run: cd scripts && uv run python3 gate_phase32.py
- Decision: D-163 (phase 33 = rules in KiCad)
- Open/problem: t2.crosstalk stays off on the committed boards until a cited or own noise limit exists (D-158, D-161)

### 03-emit-with-board — done (bde0c4c)
- What exists: cli.py `_emit_input`, `--board` for emit-kicad / emit-altium; tests/test_emit_board.py, tests/kicad_probe.py (drc_reads_rules); docs/workflows.md. Altium gets 6-29 rules on the four public boards, KiCad 0 or 1 (the rest is skew against a strobe or pair skew: comments)
- Next step will use: scripts/gate_phase31.py as the model, scripts/run_gates.py 5 8..32, scripts/gate_phase5.py (changed in 32/02), the trial table in docs/triage/pack-sources.md
- Run: uv run pytest -q tests/test_emit_board.py tests/test_kicad_dru.py
- Decision: D-162
- Open/problem: the emitted files were read by kicad-cli 10.0.9 (unpacked by hand outside the repo); with 9.0.9 the files in ps are skipped
