# 01 — The board's memory first, KiCad's own list after it

**Goal:** the short report starts with what skewgate measured; KiCad's DRC is counted apart.

**To do**
- Measured on 56 public boards of the blind rounds: 42,797 of 49,000 findings are KiCad's own (87 %), and on 49 boards one kind of them
  stops at KiCad's limit for a kind (499 errors, 199 warnings), which the report prints as if it were the count.
- skewgate/report/write.py, html.py: the headline counts skewgate's findings and KiCad's apart; KiCad's causes come after the own ones
  (as now); a count at KiCad's limit reads "499 or more". Find the limit in kicad-cli's output or its behaviour, not in its sources.
- `kicad.lib_footprint_issues` speaks of the machine's libraries, not of the board. It stays in the findings (without it an older report's
  would read as gone), counted with KiCad's.
- findings.json keeps its format; `diff` and `baseline` read the old files.

**Done when:** tests; the headline of the nine boards here in the handoff note; triage OK; pushed.

**Out of scope:** new checks; changing severities.
