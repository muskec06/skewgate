# 02 — Limits given as a length

**Goal:** a limit that its document gives as a length is judged on lengths, not on a delay made from it.

**To do**
- ST gives mils and mm and no speed. constraints/schema.py takes `max_skew`, `min_clock_lag` and `max_clock_lag` as delays only (Gowin and
  PolarFire state the speed to convert with, ST does not). Let these limits be a length too; one group holds one of the two.
- t1.skew and t1.clock_lag then compare trace lengths: board track plus via, pairs as the mean of P and N, as ST defines it; plus the pads'
  die length where the board stores it. Without it the finding's note says that the package is left out.
- Reports, margins, `explain`, the DRU and RUL exports: the unit of the limit, everywhere. Boards with limits in ps: no change at all.

**Done when:** tests for both units; the reports of the nine boards are the same as before; pushed.

**Out of scope:** the packs; package lengths from ST's files.
