# 01 — Via kind from the span

**Goal:** Both readers give the same via kind: a "blind" via of a KiCad file whose two ends are inner layers is buried (KiCad 9 files have one blind/buried keyword, D-075; the IPC-2581 reader already derives the kind from the span).

**To do**
- skewgate/board/load.py `_via`: kind from the keyword and the span (through: outer to outer; blind: one outer end; buried: no outer end; micro stays micro).
- Equivalence test KiCad vs IPC-2581 on via kinds; tests/test_hdi_fixture.py counts back to 18 blind / 6 buried.

**Done when:** tests green; gates 6 and 10 still pass; pushed.

**Out of scope:** checks that use the via kind.
