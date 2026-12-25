# 01 — Connections over areas that hold no fill

**Goal:** "0 open" never rests on an assumption that the report does not name.

**To do**
- Where a KiCad file holds an area without its fill, t1.open_net takes the outline as copper. KiCad's DRC says there are 243 missing
  connections on such a public board; the report says "111 complete, 0 open". Count the nets that are joined only that way and name them in
  the note and under "not checked", with what to do (fill the areas, save).
- No new findings: whether the pour would join them is not known.

**Done when:** test on a board with an unfilled area; the note names the nets; boards with fills give the same reports; pushed.

**Out of scope:** computing a pour.
