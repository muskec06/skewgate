# 02 — Back-drilled vias

**Goal:** t2.via_stub measures what is left of the barrel after the back drill.

**To do**
- KiCad 10 writes `backdrill` and `tertiary_drill` with a size and a pair of layers. Read them into Via; IPC-2581 has them as a drill layer
  with a span: see whether the public files hold any.
- via_stub: the unused end counts to the end of the drill, not to the surface; a drill that cuts a layer in use is a finding of its own.
- return_via and slots: a drilled layer has no ring and a wider hole.

**Done when:** tests with a stub before and after; findings of the nine boards unchanged; pushed.

**Out of scope:** the depth tolerance of the drill unless the file gives it.
