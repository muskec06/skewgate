# Reviewing a board change with skewgate

skewgate is screening, not sign-off: every finding names what was measured, the limit and the
source of the limit. This page walks the review loop on the committed HDI fixture
(boards/hdi-fixture, `kicad-cli` installed). Outputs are excerpts from skewgate 0.3.0.

## 1. Run the checks

```bash
uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 \
  --constraints boards/hdi-fixture/constraints.yaml --out out/a
```

```
findings: 9 error, 10 warning, 0 info
  error t1.skew DQ3 at (0, 2.4, F.Cu): measured 20.098 ps, limit 10 ps [skewgate HDI fixture targets 1, ...]
```

Exit code 1 means error findings, 2 that a check could not run. `--tier 1` is the fast loop
of own checks; tier 2 adds KiCad's DRC (kicad-cli, D-148); `--tier 3` adds the field solves. A rerun
with the same `--out` takes unchanged sections from `out/a/cache/t3` ("N from cache" in the
field-solve line, D-104); `--no-cache` solves them all again.

With `endpoints` in the constraints, summary.txt, report.html and findings.json (`devices`) also
hold one row per receiving device (DRAM): its groups, the worst address/command skew against its
limit, the CK minus DQS lag against its window (or "no limit") and its t1.skew findings. The rows
come from what t1.skew measured; they add no check (D-143). Example (flyby-fixture):

```
  U5 from U1: 4 groups, addr/cmd 11.3 of 25 ps (ADDR_CMD_D3), lag -32.0 ps, window 0 to 1600 ps, 2 findings
```

## 2. Start a triage file

```bash
uv run skewgate triage init out/a/findings.json --out triage.yaml
```

```
triage.yaml: 6 finding(s) as undecided rows
```

Set each `verdict` to `true` (real finding by the rule), `false` (false alarm) or keep
`undecided`, and write the measured value, the limit and what was looked at in `reason`.
KiCad DRC findings (kicad.*) are not triaged (D-086). docs/triage/hdi-fixture.yaml is a filled
example.

## 3. Check against the triage

```bash
uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 \
  --constraints boards/hdi-fixture/constraints.yaml --out out/b --baseline docs/triage/hdi-fixture.yaml
```

```
baseline: true 6
baseline: OK
```

Exit code 1 on a finding triaged `false`, an untriaged (new) finding or a `true` row the run no
longer reports. After a board change, `skewgate triage update out/b/findings.json triage.yaml`
appends new findings as `undecided` and keeps every verdict (D-090).

## 4. See what a change did

Keep the findings.json of the run before the change and compare:

```bash
uv run skewgate diff out/a/findings.json out/b/findings.json --out out/diff.md
```

With DQ0 made 10 mm longer (phase-16 gate, evals/phase16_gate.json) the markdown reads:

```
1 new, 0 gone, 0 changed, 19 same

| Change | Rule | Subject | Layer | Before | After |
| new | t1.skew | DQ0 | F.Cu | | 68.516 ps (limit 10 ps), error |
```

A finding is "changed" when its severity changed or its measured value moved more than 1 %
(D-098). The exit code is always 0; failing is the baseline's job.

While editing, `uv run skewgate watch <board> --tier 1 --constraints <c.yaml>` prints the same
new/gone/changed lines after every save (full summary on the first run, `--full` for every run).

## 5. One page for the reviewer

```bash
uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 \
  --constraints boards/hdi-fixture/constraints.yaml --out out/b \
  --html out/report.html --baseline docs/triage/hdi-fixture.yaml --previous out/a/findings.json
```

report.html is one self-contained file. Each finding row gets a verdict (true, false, undecided,
untriaged; `-` for kicad.*) and a change mark (new, changed); the header lists the baseline
result, missed rows, the diff counts and the gone findings (D-099):

```
baseline: true 6; OK
against hdi-fixture.kicad_pcb (earlier run): 0 new, 0 gone, 0 changed, 19 same
```

The "Not checked" section (and the last block of summary.txt, at most 8 lines there) lists what
the run did not look at: skipped or failed checks with their reason, tiers not run, T3 sections
left out by the budget, groups without a limit for a check that ran, and group net patterns that
match no net. A short findings list next to a long "not checked" list is not a clean board (D-110).

In CI the Action takes the same files as `baseline:` and `previous:` (docs/workflows.md).
