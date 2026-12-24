# Phase 47 — UltraScale+

## Handoff notes

### 04-phase47-gate — done (3a4de23)
- What exists: scripts/gate_phase47.py -> evals/phase47_gate.json PASS; phase-48 step files; report docs/reports/2026-12-24-phase-47-phase-end.md
- Next step will use: constraints/init.py `FAMILIES`; rules/artix7.yaml and zynq7.yaml (same table); UG471 v1.10 Table 1-55
- Run: python3 scripts/run_gates.py 47
- Decision: D-219 (phase 48); D-220: gates share test results (`shared_runs.pytest_files`), more of them side by side
- Open/problem: no real UltraScale+ board with a license; the chain passed on its fourth run, 29.4 of 30 min on a slow day

### 03-ultrascale-board — done (a5aad49)
- What exists: scripts/make_mpsoc_fixture.py, boards/mpsoc-fixture/ (board, project, constraints, pl.xdc), docs/triage/mpsoc-fixture.{md,yaml} (with the board search), tests/test_mpsoc_fixture.py; t1.skew counts and names only groups with a delay limit
- Next step will use: `run_pipeline` on the fixture; triage yaml; scripts/gate_phase46.py as model
- Run: uv run pytest -q tests/test_mpsoc_fixture.py
- Decision: D-218
- Open/problem: only a synthetic board; the packs were tried on one real design outside the repo (no license)

### 03b-lanes-by-pin — done (d34135d)
- What exists: constraints/lanes.py `strobe_of(board, data, fpga)`; init.py `_pin_lanes`; tests/test_lanes_by_pin.py (strobes of zynq7020-som and artix-dc-scm renamed: same groups as by name)
- Next step will use: scripts/make_flyby_fixture.py as model for the UltraScale+ fixture; the names of 03a and 03b in it
- Run: uv run pytest -q tests/test_lanes_by_pin.py
- Decision: D-217 (memory pins, not FPGA pins: bytes may be swapped at the FPGA, as on zynq7020-som)
- Open/problem: a strobe behind a series resistor or net tie is not followed by pin

### 03a-pair-signs — done (0f7d577)
- What exists: pairs.py `+`/`-`, `true_suffix`, `pair_base`; `#` in the packs' name patterns; fpga_pins `norm` (CK+ is ck_p, CS# is cs_n); init `PLANE_TRACKS`; tests/test_pair_signs.py
- Next step will use: `derive_groups`, init `_flyby`; `Pad.pin_function` of FPGA and memory
- Run: uv run pytest -q tests/test_pair_signs.py
- Decision: D-216
- Open/problem: the board that showed it (bbenchoff/UltrascaleSBC, XCZU3EG, two x16 DDR4) has no license and stays outside the repository

### 02b-two-buses-one-pack — done (590cd0e)
- What exists: packs.py `bus_labels(buses, nets)`, `derive_groups(..., bus)`; schema `prefixes_of(pack)`; init.py `_has_addresses`, `_dimm_packs`; tests/test_two_buses.py
- Next step will use: `skewgate constraints init` on an UltraScale+ board; boards/README.md for the license record
- Run: uv run pytest -q tests/test_two_buses.py
- Decision: D-215 (names end in the prefix where two buses would share them; before, the later pack's group silently replaced the earlier)
- Open/problem: impedance targets are per pack, not per bus: with ddr4 and ultrascale-ddr3 on one board every net is judged by all targets that match

### 02-ultrascale-init — done (f3c740f)
- What exists: `FAMILIES["ultrascale"]`, `Family.ps_pack`; rules/ultrascale-ddr3.yaml; note in rules/ddr4.yaml; tests/test_ultrascale_init.py
- Next step will use: packs.py `derive_groups(pack, derive, nets, only_prefix)`, `resolve`; init.py `buses`, `_bus_pack`, `_tied_buses`
- Run: uv run pytest -q tests/test_ultrascale_init.py
- Decision: D-214: UG583 has one set of limits for PL and PS, so no PS pack; DDR3 there differs from the 7-series pack, so a pack of its own
- Open/problem: a second bus with the same pack is not written by init (new step 02b); Kintex-7, Virtex-7 and Spartan-7 parts are still unknown to init

### 01-ultrascale-pack — done (e70c09d)
- What exists: rules/ultrascale.yaml (73 standards, `_(?:HD)?GC_` clock pins), tests/test_ultrascale_pack.py; the 69 of Table 1-77 read twice (pdftotext -layout; -bbox by word position), 0 differ; the 4 HD-only ones once
- Next step will use: constraints/init.py `FAMILIES`, `PS_PACK`; UG583 for the PS DDR4 limits (docs.amd.com; D-061)
- Run: uv run pytest -q tests/test_ultrascale_pack.py
- Decision: D-213; HD-only SSTL15_II and SSTL135_II take their voltage from UG571 Table 3-1
- Open/problem: no real board yet (47/03); Spartan UltraScale+ XP5IO banks (UG861) not covered

## Phase 47 — UltraScale+

| Step | State | Commit |
| --- | --- | --- |
| [01-ultrascale-pack](steps/phase-47/01-ultrascale-pack.md) | done | e70c09d |
| [02-ultrascale-init](steps/phase-47/02-ultrascale-init.md) | done | f3c740f |
| [02b-two-buses-one-pack](steps/phase-47/02b-two-buses-one-pack.md) | done | 590cd0e |
| [03a-pair-signs](steps/phase-47/03a-pair-signs.md) | done | 0f7d577 |
| [03b-lanes-by-pin](steps/phase-47/03b-lanes-by-pin.md) | done | d34135d |
| [03-ultrascale-board](steps/phase-47/03-ultrascale-board.md) | done | a5aad49 |
| [04-phase47-gate](steps/phase-47/04-phase47-gate.md) | done | 3a4de23 |
