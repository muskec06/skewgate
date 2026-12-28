# skewgate

Tiered screening checks for FPGA + DDR boards (KiCad 6–10 files or IPC-2581 exports).

skewgate turns vendor layout guidelines into machine-readable constraints, checks the board in
three speed tiers and prints one short report: what was measured, against which limit, from
which document. It is a screening tool, not signal-integrity sign-off, and it never routes or
edits a board.

| Tier | Typical time | Checks |
| --- | --- | --- |
| T1 | seconds | open nets, delay windows, skew groups, pair skew, clock-to-strobe lag, parallel spacing |
| T2 | minutes | KiCad DRC (optional, needs `kicad-cli`), layer roles, reference planes, return vias, via stubs, crosstalk (own 2D solver), decoupling, FPGA pins/banks/clocks |
| T3 | seconds to minutes | section solves of the worst sections: impedance and differential impedance (own 2D solver; openEMS on request for outer layers), via-stub resonance |

Delays on outer layers depend on the solder mask. When the mask's thickness and eps_r are known (board
stackup or `solder_mask` in constraints.yaml), tier 1 solves the speed of each outer-layer section in 2D, pairs
at their routed gap; otherwise it uses a closed form without mask, and the report says which. With a mask
tolerance in constraints.yaml, a delay finding that holds for only part of the range is a warning, not an
error: the board may or may not meet the limit, and the fab's measured mask decides.

## Install

Python 3.12 and [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/muskec06/skewgate && cd skewgate && uv sync
```

## First run

```bash
uv run skewgate check tests/data/four_layer.kicad_pcb --tier 2 --html out/report.html
```

`out/summary.txt`, `out/findings.json` and `out/report.html` hold the result. Exit code 0: no
errors, 1: errors found, 2: could not run. With constraints:

```bash
uv run skewgate constraints validate boards/artix-dc-scm/constraints.yaml
```

For your own board, `uv run skewgate constraints init board.kicad_pcb` writes a starting
constraints.yaml (docs/constraints.md), and `uv run skewgate explain t2.via_stub` says what a
check measures, which constraint fields it reads and when it is skipped (`skewgate explain`
lists all rule ids).

`constraints init` knows these FPGAs by part name: AMD 7 series and Zynq-7000, UltraScale and UltraScale+ with Zynq
UltraScale+, Lattice ECP5, and with memory limits only: AMD Versal (LPDDR5, DDR5), Microchip PolarFire, Altera Cyclone V, Arria V, Stratix V, Arria 10 and
Cyclone 10 GX (DDR3), Efinix Titanium and Topaz (LPDDR4), Gowin GW2A, GW3A and GW5A (DDR3). Two processor
families get their makers' limits too, as a trial: ST STM32MP13x and STM32MP15x (DDR3), STM32MP21x, STM32MP23x and STM32MP25x
(DDR3L, DDR4, LPDDR4), and TI AM62x, AM62Lx, AM64x and AM243x (DDR4, LPDDR4), AM62Ax, AM62Px, AM62Dx and J722S, the AM67x (LPDDR4).
For other parts, other processors among them, AMD's memory limits are taken and a note says so;
the FPGA entry is written by hand.

A DDR3 or DDR4 bus with x8 or x16 memories on the board is found from the balls of the memory, whatever its nets are called;
one with a DIMM socket or x4 memories by its net names (docs/constraints.md). The same goes for LPDDR4 in the 200-ball
package; its limits are AMD's for the Zynq UltraScale+ PS, or the maker's own on PolarFire, Titanium, Topaz, STM32MP2 and TI's parts.
LPDDR5 in the 315-ball package, and DDR5 by its net names, soldered or in a DIMM slot, get AMD's limits for Versal; on any other part a note says whose they are.

## Documentation

- [docs/quickstart.md](docs/quickstart.md): from a board file to a first report in five commands (tested)
- [docs/constraints.md](docs/constraints.md): writing constraints.yaml, rule packs, sources
- [docs/rules.md](docs/rules.md): every rule id, what it measures and its known limits
- [docs/workflows.md](docs/workflows.md): watch mode, IPC-2581 from other ECAD tools, CI and the GitHub Action
- [docs/t3.md](docs/t3.md): tier-3 section kinds and their limits, the crosstalk bound and solve, run times
- [docs/review.md](docs/review.md): the review loop: triage file, `--baseline`, `skewgate diff`, HTML report with verdicts

## Development

Development runs in step-sized sessions; see CLAUDE.md and docs/STATUS.md.
`bash scripts/setup.sh` then `bash scripts/check.sh` (ruff, pyright, fast tests).

## License

Copyright (C) 2026 Mustafa Keceli.

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU Affero General Public License, version 3, as published
by the Free Software Foundation. It is distributed WITHOUT ANY WARRANTY. See
[LICENSE](LICENSE).

Using skewgate inside a product or service whose source you do not want to
publish under the AGPL requires a commercial license from the copyright
holder; see [LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md). Contact: github.com/muskec06.
Contributions need a contributor license agreement first ([CONTRIBUTING.md](CONTRIBUTING.md)).
