# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-32/04-phase32-gate](steps/phase-32/04-phase32-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-22-phase-31-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31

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
| 32 | Crosstalk along the route | 4 | active |

## Phase 32 — Crosstalk along the route

| Step | State | Commit |
| --- | --- | --- |
| [01-piecewise-screen](steps/phase-32/01-piecewise-screen.md) | done | 2c1196c |
| [02-piecewise-solve](steps/phase-32/02-piecewise-solve.md) | done | 5715562 |
| [03-emit-with-board](steps/phase-32/03-emit-with-board.md) | done | bde0c4c |
| [04-phase32-gate](steps/phase-32/04-phase32-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 6.0 s, 7.1 s with a mask range in both values (gate 30 rerun in 31/04). The same code varies by about a third between containers.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk is off on all boards (D-158, D-161): no cited DDR noise limit; the screen flags 96 of 172 trial nets that solve under 5 %. Nets with three pads (butterstick DQ) count all pieces as if in one place.
- KiCad rules in ps do nothing without a tuning profile (D-162). Candidates for phase 33: `kicad-pro` writes the profiles (project key now known from XC7Z035.kicad_pro: tuning_profiles.tuning_profiles_impedance_geometric, delay in as/mm, and net_settings.classes[].tuning_profile; D-028 left it open); pair skew as `(constraint skew (within_diff_pairs) (max ..))`, tried and accepted by 10.0.9; skew against a strobe.
- The container has kicad-cli 9.0.9: it cannot load zynq7035-som and drops rules files with ps, so two kicad tests skip. scripts/install_tools.sh could install KiCad 10 (the DRC baselines must then be rerun).
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 03-emit-with-board — done (bde0c4c)
- What exists: cli.py `_emit_input`, `--board` for emit-kicad / emit-altium; tests/test_emit_board.py, tests/kicad_probe.py (drc_reads_rules); docs/workflows.md. Altium gets 6-29 rules on the four public boards, KiCad 0 or 1 (the rest is skew against a strobe or pair skew: comments)
- Next step will use: scripts/gate_phase31.py as the model, scripts/run_gates.py 5 8..32, scripts/gate_phase5.py (changed in 32/02), the trial table in docs/triage/pack-sources.md
- Run: uv run pytest -q tests/test_emit_board.py tests/test_kicad_dru.py
- Decision: D-162
- Open/problem: the emitted files were read by kicad-cli 10.0.9 (unpacked by hand outside the repo); with 9.0.9 the files in ps are skipped

### 02-piecewise-solve — done (5715562)
- What exists: checks/t2/crosstalk.py add_up; sim/select.py CrosstalkPart, piece_line, _gap; checks/t3/field_solve.py solve_part, SolvedPart; tests/test_crosstalk_route.py; trial of 172 nets on four boards in docs/triage/pack-sources.md; docs/t3.md
- Next step will use: `constraints emit-kicad` / `emit-altium` in the CLI, constraints/packs.py resolve(constraints, board), docs/workflows.md
- Run: uv run pytest -q tests/test_crosstalk_route.py tests/test_coupled.py
- Decision: D-161
- Open/problem: scripts/gate_phase5.py changed with the solve; the gate itself reruns in 32/04

### 01-piecewise-screen — done (2c1196c)
- What exists: checks/t2/crosstalk.py (Piece, strongest_window, Coupling.settle, _Routes), board/length.py route_times; tests/test_crosstalk_route.py; trial table in docs/triage/pack-sources.md. T2 on the reference board 10.9 s (screen off there)
- Next step will use: Coupling.pieces (width, d, dz, agg_layer, lsat, arrival, same_way), sim/select.py crosstalk_candidates (factor_of still takes the whole coupled length), checks/t3/field_solve.py _solve_crosstalk; settle() must also hand over the weights of the deciding window
- Run: uv run pytest -q tests/test_crosstalk_route.py
- Decision: D-160 (arrival time decides what adds up; aggressors keep their own window, against the step text)
- Open/problem: tracks crossed only in part and nets with other than two pads fall back to "all in one place"
