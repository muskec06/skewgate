# 05 — Phase 2 gate

**Goal:** Constraints compile end to end: YAML → checks, .kicad_dru and .kicad_pro patch.

**To do**
- `scripts/gate_phase2.py`: for each fixture with a constraints file, validate, run tier 1, emit .kicad_dru and the .kicad_pro patch; compare findings with tests/fixtures/README.md; check every limit in the packs has a source; write evals/phase2_gate.json.
- `kicad`-marked part: emitted rules load in `kicad-cli pcb drc` when available.
- Phase report.
- STATUS: archive phase 2 to docs/history/phase-2.md; build the phase 3 table; write phase 4 step files from PROJECT.md section 6.
- Update "Current phase" in CLAUDE.md.

**Done when:** gate passes; report committed; STATUS points to phase-3/01; pushed.

**Out of scope:** new checks or packs.
