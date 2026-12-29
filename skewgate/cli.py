# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Command line entry point: `skewgate`."""

from __future__ import annotations

import fnmatch
import json
from pathlib import Path
from typing import Annotated, Any

import typer

from skewgate import __version__
from skewgate.board import BoardFormatError, load_board
from skewgate.board.length import net_lengths
from skewgate.board.model import Board
from skewgate.constraints import ConstraintsError, load_constraints
from skewgate.constraints.altium_rul import emit_altium_rul
from skewgate.constraints.kicad_dru import SILENT, emit_kicad_dru
from skewgate.constraints.kicad_pro import apply_patch, build_patch, patch_project, untimed_nets
from skewgate.constraints.model import Constraints
from skewgate.pipeline import run_pipeline
from skewgate.report import summary, write_report
from skewgate.report.model import Report
from skewgate.sim.cache import set_cache_dir
from skewgate.sim.outer_speed import SolvedDelays

app = typer.Typer(no_args_is_help=True, add_completion=False, help="Tiered board checks.")
constraints_app = typer.Typer(no_args_is_help=True, help="Work with constraints.yaml files.")
app.add_typer(constraints_app, name="constraints")
triage_app = typer.Typer(no_args_is_help=True, help="Start or update a triage file for --baseline.")
app.add_typer(triage_app, name="triage")


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"skewgate {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option("--version", callback=_version_callback, is_eager=True, help="Show version."),
    ] = False,
) -> None:
    """skewgate: screening checks for FPGA + DDR boards (not sign-off)."""


@app.command()
def check(
    board: Annotated[Path, typer.Argument(help="Board file: .kicad_pcb or IPC-2581 .xml.")],
    tier: Annotated[int, typer.Option("--tier", min=1, max=3, help="Run tiers 1..N.")] = 1,
    constraints: Annotated[Path | None, typer.Option("--constraints", help="Per-board constraints.yaml.")] = None,
    out: Annotated[Path, typer.Option("--out", help="Output directory.")] = Path("out"),
    html: Annotated[Path | None, typer.Option("--html", help="Also write a self-contained HTML report.")] = None,
    baseline: Annotated[
        Path | None, typer.Option("--baseline", help="Triage file to compare with (rule, subject, verdict).")
    ] = None,
    previous: Annotated[
        Path | None, typer.Option("--previous", help="findings.json of an earlier run: mark new findings in --html.")
    ] = None,
    no_cache: Annotated[
        bool, typer.Option("--no-cache", help="Solve every T3 section again (default: reuse <out>/cache/t3).")
    ] = False,
    fail_on_missing: Annotated[
        bool, typer.Option("--fail-on-missing", help="Exit 3 instead of 0 when the report has a MISSING line.")
    ] = False,
    require: Annotated[
        list[str] | None,
        typer.Option("--require", help="Exit 3 instead of 0 when this check did not run, e.g. t1.skew (repeatable)."),
    ] = None,
) -> None:
    """Run the checks of tiers 1..N; write findings.json and summary.txt.

    Exit code: 0 no errors, 1 errors found, 2 could not run. With --baseline: 0 when every
    finding is triaged true or undecided and no true row is missed, 1 otherwise (D-086).
    With --fail-on-missing or --require: 3 in place of 0 when the run has a gap (D-316).
    """
    from skewgate.report.baseline import BaselineError, compare, load_triage
    from skewgate.report.complete import unknown_checks, verdict

    required = require or []
    if wrong := unknown_checks(required):
        typer.echo(f"error: {wrong}", err=True)
        raise typer.Exit(2)
    try:
        triage = load_triage(baseline) if baseline is not None else None
        earlier = _load_report(previous) if previous is not None else None
        set_cache_dir(None if no_cache else out / "cache" / "t3")  # unchanged T3 sections (D-104)
        try:
            report = run_pipeline(board, tier, constraints)
        finally:
            set_cache_dir(None)
    except (BoardFormatError, ConstraintsError, BaselineError, OSError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    write_report(report, out)
    if html is not None:
        from skewgate.report.html import render_html

        html.parent.mkdir(parents=True, exist_ok=True)
        html.write_text(render_html(report, triage, earlier), encoding="utf-8")
    typer.echo(summary(report))
    code = report.exit_code()
    if triage is not None:
        result = compare(((f.rule_id, f.subject) for f in report.findings), triage)
        typer.echo(result.text())
        code = 0 if result.ok else 1
    code, why = verdict(report, code, fail_on_missing, required)
    for line in why:
        typer.echo(line)
    raise typer.Exit(code)


@app.command("watch")
def watch_cmd(
    board: Annotated[Path, typer.Argument(help="Board file: .kicad_pcb or IPC-2581 .xml.")],
    tier: Annotated[int, typer.Option("--tier", min=1, max=3, help="Run tiers 1..N.")] = 1,
    constraints: Annotated[Path | None, typer.Option("--constraints", help="Per-board constraints.yaml.")] = None,
    out: Annotated[Path, typer.Option("--out", help="Output directory.")] = Path("out"),
    interval: Annotated[float, typer.Option("--interval", min=0.1, help="Poll interval in seconds.")] = 1.0,
    max_runs: Annotated[int | None, typer.Option("--max-runs", min=1, help="Stop after N runs.")] = None,
    full: Annotated[
        bool, typer.Option("--full", help="Print the full summary on every run, not only changes.")
    ] = False,
    no_cache: Annotated[
        bool, typer.Option("--no-cache", help="Solve every T3 section again (default: reuse <out>/cache/t3).")
    ] = False,
) -> None:
    """Rerun the checks whenever the board (or constraints) file changes; Ctrl+C stops."""
    from skewgate.watch import watch

    try:
        watch(board, tier, constraints, out, interval, max_runs, echo=typer.echo, full=full, use_cache=not no_cache)
    except KeyboardInterrupt:
        typer.echo("stopped")


@app.command("eval")
def eval_cmd(
    board: Annotated[Path, typer.Argument(help="Path to a .kicad_pcb file.")],
    constraints: Annotated[Path | None, typer.Option(help="Board constraints.yaml.")] = None,
    seeds: Annotated[int, typer.Option(help="Variants per fault type.")] = 2,
    tier: Annotated[int, typer.Option(help="Highest tier to run.")] = 2,
    out: Annotated[Path, typer.Option(help="JSON result file.")] = Path("evals/seeded.json"),
) -> None:
    """Seeded-fault evaluation: inject known faults and report detection per fault type."""
    import json

    from skewgate.eval.run import evaluate

    result = evaluate(board, constraints, seeds, tier)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for fault, st in result["per_fault"].items():
        typer.echo(f"{fault:<10} seeded {st['seeded']}  hit {st['hit']}  extra findings {st['extra']}")
    for fault, why in result["not_seeded"].items():
        typer.echo(f"{fault:<10} not seeded: {why}")
    typer.echo(f"written: {out}")


@app.command()
def info(board: Annotated[Path, typer.Argument(help="Path to a .kicad_pcb file.")]) -> None:
    """Print object counts of a board."""
    try:
        b = load_board(board)
    except (BoardFormatError, OSError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    typer.echo(f"board: {board.name} (version {b.version})")
    typer.echo(f"layers: {len(b.copper_layers)} copper, {len(b.layers)} total")
    typer.echo(f"nets: {len(b.nets)}")
    typer.echo(f"segments: {len(b.segments)} (+{len(b.arcs)} arcs)")
    typer.echo(f"vias: {len(b.vias)}")
    typer.echo(f"pads: {len(b.pads)} on {len(b.footprints)} footprints")
    fills = sum(len(z.fills or ()) for z in b.zones)
    typer.echo(f"zones: {len(b.zones)}" + (f", {fills} filled areas" if fills else ", no fills in the file"))


@app.command()
def lengths(
    board: Annotated[Path, typer.Argument(help="Path to a .kicad_pcb file.")],
    net_pattern: Annotated[str, typer.Option("--net-pattern", help="Glob on net names.")] = "*",
    constraints: Annotated[
        Path | None, typer.Option("--constraints", help="constraints.yaml; only its solder_mask is used.")
    ] = None,
) -> None:
    """Print routed length and delay per net (pad-to-pad for 2-pad nets), at the speeds of the tier-1 checks."""
    try:
        b = load_board(board)
        delays = SolvedDelays(b, load_constraints(constraints).spec.solder_mask if constraints else None)
        nets = sorted(n.name for n in b.nets if fnmatch.fnmatchcase(n.name, net_pattern))
        rows = net_lengths(b, nets, delays=delays)
    except ConstraintsError as exc:
        for line in exc.errors:
            typer.echo(f"error: {line}", err=True)
        raise typer.Exit(2) from exc
    except (BoardFormatError, OSError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    typer.echo(f"{'net':<20} {'path':<16} {'length mm':>10} {'delay ps':>9} {'vias':>4}  layers")
    for r in rows:
        delay = f"{r.delay_ps:9.1f}" if r.delay_ps is not None else f"{'-':>9}"
        typer.echo(f"{r.net:<20} {r.path:<16} {r.length_mm:10.3f} {delay} {r.vias:>4}  {','.join(r.layers)}")
    if sources := delays.sources():
        typer.echo(sources)
    typer.echo("delay excludes pad-to-die (package) delay; length includes pad-to-die length")


@constraints_app.command("validate")
def constraints_validate(path: Annotated[Path, typer.Argument(help="constraints.yaml")]) -> None:
    """Validate a constraints file; print counts or the first errors."""
    try:
        c = load_constraints(path)
    except ConstraintsError as exc:
        for line in exc.errors:
            typer.echo(f"error: {line}", err=True)
        raise typer.Exit(2) from exc
    spec = c.spec
    limits = list(spec.limits())
    typer.echo(f"{path.name}: valid (version {spec.version})")
    typer.echo(
        f"groups: {len(spec.groups)}, spacing: {len(spec.spacing)}, net classes: {len(spec.net_classes)}, "
        f"impedance: {len(spec.impedance)}, includes: {len(spec.includes)}"
    )
    documents = sorted({lim.source.document for _, lim in limits})
    typer.echo(f"limits: {len(limits)}, all with a source; documents: {', '.join(documents) or '-'}")


@constraints_app.command("init")
def constraints_init(
    board: Annotated[Path, typer.Argument(help="Board file: .kicad_pcb or IPC-2581 .xml.")],
    out: Annotated[Path, typer.Option("--out", help="constraints.yaml to write.")] = Path("constraints.yaml"),
    pack: Annotated[
        list[str] | None,
        typer.Option("--pack", help="Include this rule pack (repeat); ddr3/ddr4 forces the memory pack."),
    ] = None,
    force: Annotated[bool, typer.Option("--force", help="Overwrite an existing file.")] = False,
    compare: Annotated[
        Path | None,
        typer.Option("--compare", help="Write nothing; list how this constraints.yaml differs (exit 1 if it does)."),
    ] = None,
) -> None:
    """Write a constraints.yaml skeleton from the board and the rule packs (check every value)."""
    from skewgate.constraints.init import build
    from skewgate.constraints.packs import resolve

    if compare is not None:
        _init_compare(board, compare, tuple(pack or ()))
        return
    if out.exists() and not force:
        typer.echo(f"error: {out} exists; use --force to overwrite", err=True)
        raise typer.Exit(2)
    try:
        b = load_board(board)
        result = build(b, board.name, tuple(pack or ()))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(result.text, encoding="utf-8")
        constraints, notes = resolve(load_constraints(out), b)
    except (BoardFormatError, ConstraintsError, OSError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    spec = constraints.spec
    typer.echo(f"written: {out} (includes: {', '.join(result.packs) or 'none'})")
    typer.echo(f"groups after packs: {len(spec.groups)}, layers: {len(spec.layers)}, fpga: {len(spec.fpga)}")
    for line in result.lines(notes):
        typer.echo(line)


def _init_compare(board: Path, path: Path, packs: tuple[str, ...]) -> None:
    import yaml

    from skewgate.constraints.compare import compare
    from skewgate.constraints.init import build
    from skewgate.constraints.model import constraints_from_data
    from skewgate.constraints.packs import resolve

    try:
        b = load_board(board)
        skeleton = constraints_from_data(yaml.safe_load(build(b, board.name, packs).text), None)
        ours, _ = resolve(skeleton, b)
        theirs, _ = resolve(load_constraints(path), b)
    except (BoardFormatError, ConstraintsError, OSError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    diff = compare(ours.spec, theirs.spec, [n.name for n in b.nets])
    typer.echo(f"compare: skeleton of {board.name} vs {path.name}: {len(diff)} difference(s)")
    for line in diff:
        typer.echo(line)
    if diff:
        raise typer.Exit(1)


BoardOption = Annotated[
    Path | None, typer.Option("--board", help="Board file; adds the limits the included packs derive from its nets.")
]


def _emit_input(path: Path, board: Path | None, out: Path, force: bool) -> tuple[Constraints, str, Board | None]:
    """The constraints to emit, with the packs resolved when a board is given, and the end of the
    output line (missing packs, unverified limits, package delay files that do not exist), and the board."""
    from skewgate.checks.t1.skew import missing_package_files
    from skewgate.constraints.packs import resolve, unverified

    try:
        c = load_constraints(path)
        loaded = None
        if board is not None:
            loaded = load_board(board)
            c, notes = resolve(c, loaded)
            for note in notes:
                typer.echo(f"check: {note}")
    except ConstraintsError as exc:
        for line in exc.errors:
            typer.echo(f"error: {line}", err=True)
        raise typer.Exit(2) from exc
    except (BoardFormatError, OSError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    if out.exists() and not force:
        typer.echo(f"error: {out} exists; use --force to overwrite", err=True)
        raise typer.Exit(2)
    absent = ", ".join(missing_package_files(c))
    gone = f"; package delay file {absent} does not exist" if absent else ""
    if absent and board is not None:
        gone += ", so limits on nets of that part are not written as rules"
    if board is None:
        packs = ", ".join(c.spec.includes)
        return c, f"; limits of packs {packs} are missing (add --board){gone}" if packs else gone, None
    open_limits = len(unverified(c))
    tail = f"; {open_limits} limits of the merged file are marked verified: false" if open_limits else ""
    return c, tail + gone, loaded


@constraints_app.command("emit-kicad")
def constraints_emit_kicad(
    path: Annotated[Path, typer.Argument(help="constraints.yaml")],
    out: Annotated[Path, typer.Option("--out", help="Target .kicad_dru file.")],
    board: BoardOption = None,
    force: Annotated[bool, typer.Option("--force", help="Overwrite an existing file.")] = False,
) -> None:
    """Write KiCad custom rules (.kicad_dru) derived from constraints."""
    from skewgate.checks.t1.kicad_skew import skew_sets

    c, tail, loaded = _emit_input(path, board, out, force)
    untimed: frozenset[str] = frozenset()
    project = board.with_suffix(".kicad_pro") if board else None
    if loaded and project:
        try:
            data: dict[str, Any] = json.loads(project.read_text(encoding="utf-8")) if project.is_file() else {}
        except (OSError, ValueError) as exc:
            typer.echo(f"error: {project}: {exc}", err=True)
            raise typer.Exit(2) from exc
        untimed = untimed_nets(data, (n.name for n in loaded.nets))
    text = emit_kicad_dru(c, board.name if board else None, skew_sets(loaded, c) if loaded else None, untimed)
    out.write_text(text, encoding="utf-8")
    rules = sum(1 for line in text.splitlines() if line.startswith("(rule "))
    heads = ("# netclass ", "# group ", "# spacing ", "# impedance ")
    comments = sum(1 for line in text.splitlines() if line.startswith(heads))
    kept = f", {comments} limits KiCad rules cannot hold (comments in the file)" if comments else ""
    typer.echo(f"wrote {out}: {rules} rules{kept}{tail}")
    silent = sum(1 for line in text.splitlines() if line.startswith(SILENT))
    if silent and project:
        where = project.name if project.is_file() else f"{project.name} (no such file)"
        typer.echo(
            f"warning: KiCad stays silent on nets of {silent} rules in ps: {where} gives them no tuning profile. "
            "Save the project once in KiCad 10, then run `constraints kicad-pro --apply` (docs/workflows.md)"
        )
    elif board is None and any("ps)" in line for line in text.splitlines() if line.startswith("  (constraint ")):
        typer.echo(
            "note: KiCad applies rules in ps only to nets whose net class has a tuning profile, and reports nothing "
            "for the others; `constraints kicad-pro --apply` writes the profiles (docs/workflows.md)"
        )


@constraints_app.command("emit-altium")
def constraints_emit_altium(
    path: Annotated[Path, typer.Argument(help="constraints.yaml")],
    out: Annotated[Path, typer.Option("--out", help="Target .RUL file.")],
    ps_per_mm: Annotated[
        float | None, typer.Option("--ps-per-mm", help="Convert delay limits to lengths (Altium rules take lengths).")
    ] = None,
    board: BoardOption = None,
    force: Annotated[bool, typer.Option("--force", help="Overwrite an existing file.")] = False,
) -> None:
    """Write Altium Designer rules (.RUL, experimental) derived from constraints."""
    from skewgate.checks.t1.kicad_skew import skew_sets

    c, tail, loaded = _emit_input(path, board, out, force)
    text = emit_altium_rul(c, ps_per_mm, board.name if board else None, skew_sets(loaded, c) if loaded else None)
    out.write_text(text, encoding="utf-8")
    rules = sum(1 for line in text.splitlines() if "RULEKIND=" in line)
    skipped = sum(1 for line in text.splitlines() if line.startswith("; not written:"))
    typer.echo(f"wrote {out}: {rules} rules, {skipped} constraints not expressible (listed in its header){tail}")


@constraints_app.command("kicad-pro")
def constraints_kicad_pro(
    path: Annotated[Path, typer.Argument(help="constraints.yaml")],
    board: Annotated[Path, typer.Option("--board", help="The .kicad_pcb; its .kicad_pro is patched.")],
    out: Annotated[Path | None, typer.Option("--out", help="Write the JSON patch here.")] = None,
    apply: Annotated[bool, typer.Option("--apply", help="Patch the .kicad_pro in place (keeps .bak).")] = False,
) -> None:
    """Net classes and tuning profiles as a .kicad_pro patch; prints the diff."""
    try:
        c = load_constraints(path)
        b = load_board(board)
        patch = build_patch(c, b)
    except ConstraintsError as exc:
        for line in exc.errors:
            typer.echo(f"error: {line}", err=True)
        raise typer.Exit(2) from exc
    except (BoardFormatError, OSError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    if out is not None:
        out.write_text(json.dumps(patch, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        typer.echo(f"wrote {out}")
    project = board.with_suffix(".kicad_pro")
    if not project.is_file():
        typer.echo(f"error: {project} not found", err=True)
        raise typer.Exit(2)
    if apply:
        diff = apply_patch(project, patch)
        typer.echo(f"patched {project} (backup {project.name}.bak)")
    else:
        _, diff = patch_project(json.loads(project.read_text(encoding="utf-8")), patch)
        typer.echo(f"dry run on {project.name}; use --apply to write")
    for line in diff or ["no changes"]:
        typer.echo(line)


def _load_report(findings_json: Path) -> Report:
    try:
        return Report.model_validate_json(findings_json.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        typer.echo(f"error: {findings_json}: {exc}", err=True)
        raise typer.Exit(2) from exc


@app.command("doctor")
def doctor_cmd(
    constraints: Annotated[Path | None, typer.Option("--constraints", help="Also validate this file.")] = None,
    out: Annotated[Path, typer.Option("--out", help="Output folder whose T3 cache is reported.")] = Path("out"),
) -> None:
    """Which tiers can run here: Python, kicad-cli, openEMS, T3 cache, constraints (exit 1 if any is missing)."""
    from skewgate.doctor import diagnose

    items = diagnose(constraints, out)
    for item in items:
        typer.echo(item.line())
    missing = [i.name for i in items if not i.ok]
    typer.echo(f"doctor: {'every tier can run' if not missing else 'not ready: ' + ', '.join(missing)}")
    if missing:
        raise typer.Exit(1)


@app.command("explain")
def explain_cmd(
    rule_id: Annotated[str | None, typer.Argument(help="Rule id, e.g. t2.via_stub; none lists all.")] = None,
) -> None:
    """What a check measures, which constraint fields it reads and when it is skipped."""
    from skewgate.report.explain import EXPLAIN, index, lines

    if rule_id is None:
        for line in index():
            typer.echo(line)
        return
    if rule_id not in EXPLAIN:
        typer.echo(f"error: unknown rule id {rule_id!r}; known: {', '.join(sorted(EXPLAIN))}", err=True)
        raise typer.Exit(2)
    for line in lines(rule_id):
        typer.echo(line)


@app.command("diff")
def diff_cmd(
    old: Annotated[Path, typer.Argument(help="findings.json of the earlier run.")],
    new: Annotated[Path, typer.Argument(help="findings.json of the later run.")],
    out: Annotated[Path | None, typer.Option("--out", help="Also write a markdown summary here.")] = None,
) -> None:
    """Findings that are new, gone or changed (measured value > 1 % or severity) between two runs."""
    from skewgate.report.diff import diff_reports, lines, markdown

    d = diff_reports(_load_report(old), _load_report(new))
    for line in lines(d):
        typer.echo(line)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(markdown(d), encoding="utf-8")


def _run_keys(findings_json: Path) -> tuple[str, list[tuple[str, str]]]:
    report = _load_report(findings_json)
    return Path(report.board).stem, [(f.rule_id, f.subject) for f in report.findings]


@triage_app.command("init")
def triage_init(
    findings: Annotated[Path, typer.Argument(help="findings.json of a run.")],
    out: Annotated[Path, typer.Option("--out", help="Triage file to write.")] = Path("triage.yaml"),
    force: Annotated[bool, typer.Option("--force", help="Overwrite an existing file.")] = False,
) -> None:
    """Write a triage file with every finding as an undecided row (kicad.* left out)."""
    from skewgate.report.baseline import init_triage

    if out.exists() and not force:
        typer.echo(f"error: {out} exists (use --force)", err=True)
        raise typer.Exit(2)
    board, keys = _run_keys(findings)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(init_triage(board, keys), encoding="utf-8")
    typer.echo(f"{out}: {sum(1 for r, _ in keys if not r.startswith('kicad.'))} finding(s) as undecided rows")


@triage_app.command("update")
def triage_update(
    findings: Annotated[Path, typer.Argument(help="findings.json of a run.")],
    triage: Annotated[Path, typer.Argument(help="Triage file to update in place.")],
) -> None:
    """Add new findings as undecided rows; keep verdicts; list rows the run no longer reports."""
    from skewgate.report.baseline import BaselineError, update_triage

    _, keys = _run_keys(findings)
    try:
        got = update_triage(triage, keys)
    except BaselineError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    triage.write_text(got.text, encoding="utf-8")
    count = f"{len(got.added)} new undecided row(s), {len(got.gone)} row(s) not reported by this run"
    typer.echo(f"{triage}: {count}" + (f", {len(got.back)} retired row(s) back as undecided" if got.back else ""))
    if got.moved:
        typer.echo(f"  under the name of another sheet now, verdict kept: {got.moved} row(s)")
    for what, names in (("new", got.added), ("back", got.back), ("not reported", got.gone)):
        for name in names:
            typer.echo(f"  {what}: {name}")
    for rule, old, new in got.renamed:
        typer.echo(f"  perhaps renamed: {rule} {old!r} -> {new!r} (skewgate triage rename)")


@triage_app.command("retire")
def triage_retire(
    findings: Annotated[Path, typer.Argument(help="findings.json of a run.")],
    triage: Annotated[Path, typer.Argument(help="Triage file to change in place.")],
    reason: Annotated[str, typer.Option("--reason", help="Why these rows no longer apply.")],
    rule: Annotated[str | None, typer.Option("--rule", help="Only rows of this rule id.")] = None,
) -> None:
    """Move rows the run no longer reports to the file's `retired` list, with the reason."""
    from skewgate.report.baseline import BaselineError, retire_triage

    _, keys = _run_keys(findings)
    try:
        text, moved = retire_triage(triage, keys, reason, rule)
    except BaselineError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    if moved:
        triage.write_text(text, encoding="utf-8")
    typer.echo(f"{triage}: {len(moved)} row(s) retired")
    for name in moved:
        typer.echo(f"  retired: {name}")


@triage_app.command("rename")
def triage_rename(
    triage: Annotated[Path, typer.Argument(help="Triage file to change in place.")],
    rule: Annotated[str, typer.Argument(help="Rule id of the row.")],
    old: Annotated[str, typer.Argument(help="Subject in the file.")],
    new: Annotated[str, typer.Argument(help="Subject the run reports now.")],
) -> None:
    """Give a row the subject the run reports now; its verdict and reason stay."""
    from skewgate.report.baseline import BaselineError, rename_triage

    try:
        text = rename_triage(triage, rule, old, new)
    except BaselineError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc
    triage.write_text(text, encoding="utf-8")
    typer.echo(f"{triage}: {rule} {old!r} is now {new!r}")
