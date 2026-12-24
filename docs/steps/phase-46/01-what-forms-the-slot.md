# 01 — What forms the slot

**Goal:** a t2.reference_plane finding over no copper names the vias and pads whose clearance holes run into each other there,
because moving them or their clearance is the fix.

**Read:** skewgate/checks/t2/reference.py `_gaps`, `_holes`; skewgate/board/planes.py `Hole`, `voids`; report/causes.py

**To do**
- For a gap over no copper: vias and through pads inside the same void, next to the piece of track that is off the plane.
  Per neighbouring pair: pitch, copper size, clearance measured from the file.
- Pure geometry, no new limit: copper stays between two holes only when the clearance is below (pitch - size) / 2. Say both
  numbers; where moving helps, say the pitch that leaves copper at the present clearance. `Finding.change` takes it.
- Per cause in summary.txt: the clearance that most of the slots of a board need.

**Done when:** the numbers are checked on zynq7035-som against the raw file for every such finding; a fixture with two holes that
just meet and one where they do not; triage OK; pushed.

**Out of scope:** changing copper; a rule for the least web between holes.
