# 03 — Close the open gates

**Goal:** Gates of phases 4, 5 and 6 run and pass (or their failures are triaged).

**To do**
- Phase 5: `pytest -m slow tests/test_openems.py`, then `scripts/gate_phase5.py`; fix the openEMS XML if needed.
- Phase 6: `pytest -m kicad tests/test_reader_equivalence.py`, then `scripts/gate_phase6.py`; fix the IPC reader where a real export differs.
- Phase 4: with the owner's `pkg_delays.csv`, finish phase-4/02b and rerun `scripts/gate_phase4.py`.

**Done when:** each gate passes or has a recorded, owner-accepted reason; pushed.

**Out of scope:** new checks.
