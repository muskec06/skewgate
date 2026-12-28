# 01 — The memory's own controller

**Goal:** `constraints init` takes the limits of the part that the memory is wired to, never those of a part that is only on the board.

**To do**
- A public board with an NXP i.MX943 got PolarFire limits: a power chip MPF5302 was read as a PolarFire FPGA. Narrow the part names.
- A known FPGA or processor without a pad on the memory's nets gives no limits when another controller has them. The note names that
  controller. An FPGA beside it keeps its own entry (I/O standards).
- Several memories: the owner is looked for per bus.
- All public files, old init against new: every difference looked at.

**Done when:** tests; each difference explained; pushed.

**Out of scope:** new packs.
