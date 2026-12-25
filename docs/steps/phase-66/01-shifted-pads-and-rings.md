# 01 — Shifted pads and rings per layer for every check

**Goal:** all checks see the copper where the file has it, as t1.short does since 65/02.

**To do**
- Pad.offset, Pad.corner_ratio, Pad.rings and Via.rings (D-278) are used by t1.short alone. Take them into board/graph.py `net_items`,
  board/foreign.py and the clearance holes of planes, so that t1.open_net, t1.stale_fill, t2.track_stub and t2.reference_plane agree with it.
- A track may end at the hole or on the shifted copper; both join. Length and delay stay measured to the hole or pad centre as now.
- Compare t1.open_net with KiCad's unconnected items on the public boards before and after; look at every finding that comes or goes.
- The "unread" notes in board/graphics.py name what is still taken roughly, and nothing else.

**Done when:** tests; findings of the nine boards unchanged or each change explained in docs/triage; T1 under 10 s; pushed.

**Out of scope:** pads of a drawn shape (02); via stubs and impedance of vias.
