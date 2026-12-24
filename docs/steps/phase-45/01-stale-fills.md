# 01 — Stale zone fills

**Goal:** a run says when the fills in the file are older than the routing, because the plane checks rest on them (D-203).

**Read:** skewgate/board/planes.py `Planes`; skewgate/checks/t2/reference.py `_tracks`; skewgate/checks/t1/open_net.py

**To do**
- A track, via or pad of one net inside the fill of another net on the same layer cannot come from KiCad's own fill: the
  board was changed after the last fill (or two nets are shorted). Report it per zone net and layer, with one place.
- Trial of phase-44/04: 924,000 points on the five boards with fills, none inside a foreign fill, 2 s at most.
- What the check cannot see: a fill that is too small after copper was removed. Say so.
- Correct the sentence in docs/rules.md and D-203 that a stale fill cannot be seen.

**Done when:** a fixture with a track laid across a fill is found, the five boards give none; T1 under 10 s; pushed.

**Out of scope:** refilling; clearance (KiCad's DRC does that).
