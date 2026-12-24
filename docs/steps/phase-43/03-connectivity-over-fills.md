# 03 — Connectivity and return vias over the fills

**Goal:** t1.open_net and t2.return_via use the filled copper as well.

**Read:** skewgate/board/graph.py (zone nodes); skewgate/checks/t2/return_via.py; docs/rules.md rows of both rules

**To do**
- t1.open_net: a pad or via joins a zone where it touches its fill; separate fill islands are separate copper.
- t2.return_via: a return via counts where it meets the fill of both planes.
- Compare the islands with KiCad's own `unconnected_items` on the seven boards; explain each difference.

**Done when:** no difference without an explanation; triage OK; T1 under 10 s; pushed.

**Out of scope:** thermal spokes' resistance; computing fills.
