# 02 — Net names as KiCad shows them

**Goal:** a net is written as the person sees it in KiCad.

**To do**
- KiCad writes some characters in names as `{slash}`, `{lt}`, `{dblquote}` and so on; reports, constraints and triage show the raw form. Read
  the names as shown; raw names in existing constraints and triage files still match.
- "to shorten by 0.00 mm" says nothing: write "under 0.01 mm".

**Done when:** net names equal those of kicad-cli's DRC on the public boards that have such names; tests; pushed.

**Out of scope:** names in files of other tools.
