# 03c — Pins without functions

**Goal:** `constraints init` chooses the same packs from an IPC-2581 file as from the KiCad file of the same board, or says what it lacks.

**To do**
- Compare `init` on the KiCad files of this repository with `init` on their IPC-2581 exports; explain each difference.
- Zynq-7000: processor or logic side without pin functions. Lanes whose strobe only the pin functions name.

**Done when:** packs agree or a note asks; tests; public boards tried; pushed. Part of 0.16.0, which nobody has yet (D-093).

**Out of scope:** pin functions of other FPGA families.
