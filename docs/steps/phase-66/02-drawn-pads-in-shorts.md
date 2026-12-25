# 02 — Pads of a drawn shape in t1.short

**Goal:** the note of t1.short no longer counts most pads of a file as left out.

**To do**
- On the public testcase 1 (IPC-2581) 6517 of 8111 pads have a drawn shape and are not looked at; the readers already keep their copper as
  zones marked `drawn` (D-256). Compare these outlines with tracks, vias, pads and each other.
- An outline is not convex: distance from its edges, and a point inside. Chamfered pads belong here too.
- Public boards against kicad-cli again; the IPC-2581 files; time on the largest.

**Done when:** tests; table in docs/triage/blind-runs.md renewed; no false finding left with a cause in the check; pushed.

**Out of scope:** poured fills (t1.stale_fill); clearances.
