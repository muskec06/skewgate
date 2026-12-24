# Phase 47 — UltraScale+

## Handoff notes

### 01-ultrascale-pack — done (e70c09d)
- What exists: rules/ultrascale.yaml (73 standards, `_(?:HD)?GC_` clock pins), tests/test_ultrascale_pack.py; the 69 of Table 1-77 read twice (pdftotext -layout; -bbox by word position), 0 differ; the 4 HD-only ones once
- Next step will use: constraints/init.py `FAMILIES`, `PS_PACK`; UG583 for the PS DDR4 limits (docs.amd.com; D-061)
- Run: uv run pytest -q tests/test_ultrascale_pack.py
- Decision: D-213; HD-only SSTL15_II and SSTL135_II take their voltage from UG571 Table 3-1
- Open/problem: no real board yet (47/03); Spartan UltraScale+ XP5IO banks (UG861) not covered
