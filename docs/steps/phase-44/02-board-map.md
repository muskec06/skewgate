# 02 — Board map in report.html

**Goal:** a reviewer sees where the findings lie without opening KiCad.

**Read:** skewgate/report/html.py; skewgate/report/model.py `Report`

**To do**
- One inline SVG in report.html: extent of the board from its tracks and pads, one mark per finding with a location, by
  severity and layer; no script, no file from outside. A mark links to its row.
- Coordinates as in KiCad, with a scale. Nothing is drawn for findings without a location; their number is stated.
- Deterministic; size of the page on the largest report measured.

**Done when:** golden files updated; looked at in a browser on the reference board, light and dark; pushed.

**Out of scope:** drawing the copper; editing anything.
