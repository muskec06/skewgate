# Phase 47 — UltraScale+

## Handoff notes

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
