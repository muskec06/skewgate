# Quick start: from a board file to a first report

skewgate is screening, not sign-off: it reports what it measured, against which limit, from which
source, and what it did not check. This page runs on the committed HDI fixture
(boards/hdi-fixture); put your own `.kicad_pcb` (or IPC-2581 `.xml`) in its place. Every
`uv run skewgate` block below is run by tests/test_quickstart.py, which checks the exit code
written in the block's comment.

## 0. Install

```bash
uv sync
```

Python 3.12 and uv; `kicad-cli` (KiCad's DRC) and openEMS (tier 3, on request) are optional. Without
kicad-cli the report lists `kicad.drc` as not checked. Ask what this machine can run:

```bash
# exit 0: every tier can run (1 names what is missing and what the run leaves out)
uv run skewgate doctor
```

## 1. A constraints file from the board

```bash
# exit 0
uv run skewgate constraints init boards/hdi-fixture/hdi-fixture.kicad_pcb \
  --out out/quickstart/constraints.yaml --force
```

It picks the rule packs from the net names (here ddr3), the plane layers from the zones and the
two footprints the lane nets run between, and prints two kinds of lines: `fill:` for
what it may not invent and a check waits for (the field, the check, where the value is found), `check:` for what it chose itself.
Limits come only from the packs, which cite their documents; guesses carry `verified: false`
(docs/constraints.md, "Start from the board").

## 2. Validate it

```bash
# exit 0
uv run skewgate constraints validate out/quickstart/constraints.yaml
```

## 3. Tier 1: seconds, on every save

```bash
# exit 1: error findings
uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 1 \
  --constraints out/quickstart/constraints.yaml --out out/quickstart/t1
```

out/quickstart/t1/summary.txt starts with the counts; each finding line reads like

```
error t1.skew DQ3 at (0, 2.4, F.Cu): measured 20.098 ps, limit 5 ps (routed-delay) [Xilinx UG586 ...]
```

rule, net, location, measured value, limit, how it was measured and the limit's source. The last
block, "not checked", lists what this run did not look at. Exit code 0: no errors, 1: error
findings, 2: a check could not run.

## 4. Tier 2 and one page for a reviewer

```bash
# exit 1: error findings
uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 2 \
  --constraints out/quickstart/constraints.yaml --out out/quickstart/t2 \
  --html out/quickstart/report.html
```

report.html is one self-contained file: findings by cause and by rule, the checks that ran or were skipped,
"Not checked", the sources of the limits and the measurement methods.

## 5. Ask what a check does

```bash
# exit 0
uv run skewgate explain t2.via_stub
```

It names the method, the constraint fields the check reads (here `groups[].max_stub`, which init
does not write: it needs a cited value) and when the check is skipped. `skewgate explain` alone
lists every rule id.

## Next

- docs/constraints.md: add limits with their sources (`max_stub`, `package_delays`, `xdc`, ...).
- docs/workflows.md: `skewgate watch` next to KiCad, IPC-2581 from other tools, CI.
- docs/review.md: triage, `--baseline`, `skewgate diff`, verdicts in the HTML report.
