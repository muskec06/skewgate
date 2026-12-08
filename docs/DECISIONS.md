# Permanent decisions

Every session reads this. One line: `D-NNN | date | step | decision | reason`.
A changed decision is not deleted; append "→ replaced by D-MMM".

| No | Date | Step | Decision | Reason |
| --- | --- | --- | --- | --- |
| D-001 | 2026-12-08 | planning | skewgate checks only; it never routes or edits copper; no LLM-drawn traces | Public LLM routing tests are slow, costly and fail high-speed rules |
| D-002 | 2026-12-08 | planning | License AGPL-3.0-only, copyright Mustafa Keceli; commercial licenses sold separately | Protects the owner's rights; allows a commercial product |
| D-003 | 2026-12-08 | planning | No GPL code imported or linked (pcbnew, KiCad sources, openEMS bindings); external tools only as subprocesses; own .kicad_pcb parser | Keeps the right to relicense commercially |
| D-004 | 2026-12-08 | planning | No external contributions without a signed CLA | Single copyright holder |
| D-005 | 2026-12-08 | planning | KiCad 10 is the only supported ECAD format for now | Open format, CLI, time-domain tuning |
| D-006 | 2026-12-08 | planning | Three tiers with budgets: T1 under 10 s, T2 under 5 min, T3 hours | Fast feedback on every edit |
| D-007 | 2026-12-08 | planning | Constraints are data (YAML) with a cited source per limit | Auditable, new interfaces without code changes |
| D-008 | 2026-12-08 | planning | Output is screening, never sign-off; reports state measured value, limit and what was not checked | Honest positioning, liability |
| D-009 | 2026-12-08 | planning | Board ladder: 6–8 layer Artix-7 + DDR3, then 10–12 layer DDR4, HDI last | Cost of prototypes, verifiability |
| D-010 | 2026-12-08 | planning | Python 3.12 + uv, single package `skewgate/`, ruff, pytest, pyright strict | Same toolchain as the owner's other repos |
| D-011 | 2026-12-08 | planning | Everything in the repo is English; replies to the user are Turkish | Owner preference; product audience |
| D-012 | 2026-12-08 | planning | Tests needing kicad-cli use the `kicad` marker and skip when it is missing | Dev containers may lack KiCad |
| D-013 | 2026-12-08 | planning | Altium and other ECAD tools are served by file exchange: IPC-2581 reader plus generated rule files, in phase 6 after the reference-board gate; until then via KiCad's Altium import | One reader covers three commercial tools; checks must be proven first |
| D-014 | 2026-12-08 | planning | No ECAD plugin or panel is built; revisit only when paying users ask | Windows-only, per-version upkeep, no sales channel yet |
| D-015 | 2026-12-08 | planning | Only skewgate/board/ knows file formats; checks, constraints and reports use the board model alone | Lets phase 6 add readers without touching checks |
| D-016 | 2026-12-08 | 01-skeleton | ISC-licensed transitive deps (shellingham via typer) are accepted as MIT-equivalent; direct deps stay MIT/BSD/Apache-2.0/PSF | ISC is the simplified MIT text; typer is a mandated tool |
| D-017 | 2026-12-08 | 02-board-reader | Board reader accepts file version >= 20240108 (KiCad 8, 9, 10 layouts); nets resolved by code or by name; net classes read from the sibling .kicad_pro JSON | Same s-expr layout since KiCad 8; net classes live in the project file since KiCad 7 |
| D-018 | 2026-12-08 | 02-board-reader | Board model refers to nets by name, never by file net code; copper layers ordered F.Cu, In1..InN, B.Cu by name | Net codes and layer ordinals are file-format details that changed between KiCad versions |
| D-019 | 2026-12-08 | 03-findings-report | `--tier N` runs all checks of tiers 1..N; a check that raises SkipCheck is 'skipped', any other exception is 'failed' and gives exit code 2 | Higher tiers include the fast ones; one crashing check must not hide the others |
| D-020 | 2026-12-08 | phase-1/01-kicad-drc | kicad-cli runs and its DRC JSON is parsed in skewgate/board/kicad_drc.py; checks see DrcViolation only; Board.source keeps the file path for external tools | Keeps D-015: KiCad formats, including tool output, stay in board/ |
| D-021 | 2026-12-08 | phase-1/01-kicad-drc | Missing kicad-cli = skipped check (exit unaffected); kicad-cli crash, timeout (120 s) or unreadable report = failed check (exit 2) | A missing optional tool is expected; a broken run must not look clean |
| D-022 | 2026-12-08 | phase-1/02-connectivity | Own connectivity: zones count as filled over their outline, pads as size rectangles in either orientation; checks may return CheckResult(findings, note) for a summary line | Zone fills and pad rotation are not in the model; summary needs per-check notes |
| D-023 | 2026-12-08 | phase-1/03-length-delay | Length = track centerline (arcs true length) + via copper-center to copper-center height + pad-to-die length; copper inside pads not counted; delay: stripline sqrt(er), microstrip Hammerstad 1975 without solder mask; pad-to-die delay excluded until package data (phase 2) | Documented, reproducible screening values; package flight time needs vendor data |
| D-024 | 2026-12-08 | phase-1/04-skew-groups | Skew window without a reference = the max_skew_ps window holding the most nets (ties: nearest the median); nets outside it are findings with the ps/mm offset to the window edge; pairs are nets ending _P/_N | Names the outlier net instead of blaming the whole group |
| D-025 | 2026-12-08 | phase-1/05-spacing | Spacing rules cover a net pair when either net matches; the strictest matching rule wins; nets X_P/X_N are one pair and exempt from each other | Victim/aggressor need not both be listed; conservative screen |
| D-026 | 2026-12-08 | phase-2/01-constraints-schema | constraints.yaml v1: every limit is {value, unit, source{document, revision, section}} or a '10 ps' string inheriting the entry's source; units converted on load (mm, ps, ohm, Hz, pct, x); phase-1 group/spacing formats removed | One validated format; D-007 enforced by the loader |
| D-027 | 2026-12-08 | phase-2/02-dru-emitter | .kicad_dru output: one rule per constraint entry, '# value from source' comment above each rule, delay limits in ps (KiCad 10 time domain), [..] globs expanded to * / ? patterns, inexpressible limits written as comments; file name only in the header | KiCad rules match only * and ?; traceable, deterministic output |
| D-028 | 2026-12-08 | phase-2/03-netclasses-tuning | .kicad_pro changes go through a JSON patch: dry run by default, --apply keeps .bak; classes upserted by name (new ones copy Default), skewgate patterns put first, most specific first; tuning profiles (ps/mm per layer) are in the patch and summary only, not written, until the KiCad 10 project key is verified | Never surprise-edit the user's project; no writing of unverified keys |
| D-029 | 2026-12-08 | phase-2/04-rule-packs | Rule packs in rules/*.yaml: pack header, lane templates and regex-based derivation per board; later includes and the board's own entries override by name; values not checked by the owner carry verified: false and are counted in every report | Vendor values must be traceable; nothing presented as verified that was not checked |
