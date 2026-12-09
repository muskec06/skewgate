# 03 — KiCad-loadable fixture output

**Goal:** kicad-cli loads boards written by tests/fixtures/builder.py, so kicad.drc runs on the HDI fixture (D-071 left it open).

**To do**
- Find the missing or wrong parts of BoardBuilder.text() with kicad-cli (no KiCad sources read or copied; compare against our own reader's expectations and kicad-cli error output).
- Regenerate boards/hdi-fixture; triage the kicad.drc results in docs/triage/hdi-fixture.md.
- A `kicad`-marked test that kicad-cli loads a fixture.

**Done when:** kicad.drc runs on the HDI fixture; tests green; pushed.

**Out of scope:** changing the board model or the reader.
