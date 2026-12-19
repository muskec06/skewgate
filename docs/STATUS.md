# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-24/02a-lpf-reader](steps/phase-24/02a-lpf-reader.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-19-phase-23-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23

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
| 24 | ECP5 pins | 4 | active |

## Phase 24 — ECP5 pins

| Step | State | Commit |
| --- | --- | --- |
| [01-ecp5-family-pack](steps/phase-24/01-ecp5-family-pack.md) | done | 28 IO_TYPEs; bank map moved to 02b |
| [02a-lpf-reader](steps/phase-24/02a-lpf-reader.md) | pending | |
| [02b-ecp5-pinout-banks](steps/phase-24/02b-ecp5-pinout-banks.md) | pending | |
| [03-butterstick-pins](steps/phase-24/03-butterstick-pins.md) | pending | |
| [04-phase24-gate](steps/phase-24/04-phase24-gate.md) | pending | |

## Open items

- T1 margin on the reference board is small (kicad-cli DRC about 8.5 s of 9.1-9.3 s); a gate-16 run under CPU load measured 10.4 s. Run gates 16+ on a quiet CPU.
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- Decided (owner delegated): no package-index release for now (D-093); T1 budget counts wall time with kicad-cli DRC (D-094, met: D-097).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 01-ecp5-family-pack — done (b7196b3)
- What exists: rules/ecp5.yaml (io_standards ecp5: 28 IO_TYPEs, vcco_pin ^VCCIO(n), clock_pin PCLK[TC]n_n, io_bank never matches), tests/test_ecp5_family_pack.py; step 02 split into 02a (LPF) and 02b (pinout bank map)
- Next step will use: skewgate/board/xdc.py (port model), skewgate/constraints/schema.py FpgaSpec (xdc), skewgate/checks/t2/fpga_pins.py (ports, _banks), docs/constraints.md io_standards and fpga
- Run: uv run pytest -q tests/test_ecp5_family_pack.py
- Decision: D-124 (source FPGA-TN-02032 rev 1.4, Tables 3.1 and 5.1; PDF read locally, not committed)
- Open/problem: ECP5 pin functions carry no bank -> 02b; clock_pin is from pin names, not from TN-02032

### 04-phase23-gate — done (591678b)
- What exists: scripts/gate_phase23.py -> evals/phase23_gate.json (ecp5-ddr3 5/5 cited limits, init picks it, butterstick 362 T2 findings identical to the hand-written file, 2 documented compare lines, gates 5/8-22 fresh), report docs/reports/2026-12-19-phase-23-phase-end.md, docs/steps/phase-24/
- Next step will use: rules/artix7.yaml (io_standards pattern), skewgate/constraints/schema.py IoStandards (vcco, pin functions), skewgate/checks/t2/fpga_pins.py, skewgate/board/xdc.py
- Run: uv run python scripts/run_gates.py 23
- Decision: D-123 (phase 24 = ECP5 pins)
- Open/problem: none

### 03-butterstick-from-pack — done (5b2b759)
- What exists: boards/butterstick/constraints.yaml (includes ecp5-ddr3; board groups ADDR_CMD rank 0, DDR3_T2), tests/data/butterstick-hand-written.yaml (old file), tests/test_butterstick_pack.py (equal T2 findings), docs/triage/butterstick.md note
- Next step will use: scripts/gate_phase22.py (pattern), tests/test_butterstick_pack.py, rules/ecp5-ddr3.yaml, cli `constraints init --compare`, scripts/run_gates.py
- Run: uv run pytest -q tests/test_butterstick_pack.py
- Decision: D-122; finding sources differ only in "file header" -> "pack header"
- Open/problem: --compare on butterstick: ADDR_CMD rank-1 nets and DDR3_T2 RST remain (documented)
