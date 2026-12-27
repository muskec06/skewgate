# 02 — Files read faster

**Goal:** reading the largest files takes two thirds of the time, with the same board model.

**To do**
- Reading took 214 of the 463 s of a run over 247 files, up to 6 s for one; no check takes longer. Profile sexpr.py `parse`, load.py and
  ipc2581.py on the five slowest of each kind.
- Compare the whole board model (not only findings) of old and new code on the public files, in separate checkouts.

**Done when:** same models; times before and after noted; tests; pushed.

**Out of scope:** new dependencies; storing parsed files.
