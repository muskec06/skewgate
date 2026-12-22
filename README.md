# skewgate

Tiered screening checks for FPGA + DDR boards (KiCad 6–10 files or IPC-2581 exports).

skewgate turns vendor layout guidelines into machine-readable constraints, checks the board in
three speed tiers and prints one short report: what was measured, against which limit, from
which document. It is a screening tool, not signal-integrity sign-off, and it never routes or
edits a board.

| Tier | Typical time | Checks |
| --- | --- | --- |
| T1 | seconds | open nets, delay windows, skew groups, pair skew, parallel spacing |
| T2 | minutes | KiCad DRC (optional, needs `kicad-cli`), layer roles, reference planes, via stubs, crosstalk screen, decoupling, FPGA pins/banks/clocks |
| T3 | minutes to hours | section solves of the worst sections: impedance (outer layers: openEMS, skipped when missing; inner layers, differential impedance and crosstalk: own 2D solver), via-stub resonance |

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

## Documentation

- [docs/quickstart.md](docs/quickstart.md): from a board file to a first report in five commands (tested)
- [docs/constraints.md](docs/constraints.md): writing constraints.yaml, rule packs, sources
- [docs/rules.md](docs/rules.md): every rule id, what it measures and its known limits
- [docs/workflows.md](docs/workflows.md): watch mode, IPC-2581 from other ECAD tools, CI and the GitHub Action
- [docs/t3.md](docs/t3.md): tier-3 section kinds and their limits, the calibrated crosstalk screen, run times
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
