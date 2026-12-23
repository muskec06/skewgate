# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-33/04-phase33-gate](steps/phase-33/04-phase33-gate.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-23-phase-33-interim.md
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
| 33 | Rules in KiCad | 5 | active |

## Phase 33 — Rules in KiCad

| Step | State | Commit |
| --- | --- | --- |
| [01-kicad-10](steps/phase-33/01-kicad-10.md) | done | c5bbef3 |
| [02-tuning-profiles](steps/phase-33/02-tuning-profiles.md) | done | 4dce5ee |
| [03-skew-rules](steps/phase-33/03-skew-rules.md) | done | 5eb8cbd |
| [03b-pad-entry](steps/phase-33/03b-pad-entry.md) | done | d76d580 |
| [04-phase33-gate](steps/phase-33/04-phase33-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 6.4 s, 6.5 s with a mask range in both values (gate 30 rerun in 32/04). The same code varies by about a third between containers.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk is off on all boards (D-158, D-161): no cited DDR noise limit; the screen flags 96 of 172 trial nets that solve under 5 %. Nets with three pads (butterstick DQ) count all pieces as if in one place.
- Board reader: a net matched by several class patterns gets the first one; KiCad goes by class priority (D-165). No net differs on the four public boards.
- Gates 5 and 8-32 are stale since 33/01 (timeout in board/kicad_drc.py; lengths changed in 33/03b); they rerun in 33/04. The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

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

### 02-tuning-profiles — done (4dce5ee)
- What exists: constraints/kicad_pro.py (_kicad_profile, _blocked, _apply_profiles, _prioritize); tests/test_kicad_pro.py with `_measured(board, nets)` = the delays KiCad prints; KiCad and skewgate within 0.21 ps on 20 artix-dc-scm nets
- Next step will use: constraints/kicad_dru.py (group section, comments), `_measured`, build_patch/apply_patch, tests/fixtures/boards.py bus_skewed
- Run: uv run pytest -q tests/test_kicad_pro.py
- Decision: D-165
- Open/problem: a test project needs net_settings.meta.version 5 (or no meta), else KiCad drops the profiles
