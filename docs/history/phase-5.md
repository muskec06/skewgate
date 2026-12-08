# Phase 5 — handoff notes moved from STATUS

### 01-openems-wrapper — partial (480c827)
- What exists: skewgate/sim/openems.py (`Microstrip` + `.z0`, `microstrip_from_board`, `mesh`, `build_xml`, `run`, `read_probe`, `dft`, `s11`, `find_openems`, `OpenEmsError`), `StackupDelays.outer_dielectric`
- Next step will use: `run(ms, f_max, load_r, work)` → `SimResult(freqs, z_in, seconds)`, `find_openems()` for skipping T3
- Run: uv run pytest -q tests/test_openems.py  (slow: -m slow, needs openEMS)
- Decision: D-042 (XML + probe files, subprocess only)
- Open/problem: openEMS not installable here (not in apt); the XML layout follows openEMS docs but has never run
- Left: run `pytest -m slow tests/test_openems.py` where openEMS is installed; fix XML details if openEMS rejects it
