#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 55 gate: limits of Altera, Efinix and Gowin, and no DDR pack for memories without strobes.

Parts (all must pass):
1. Packs: each limit in the four packs of phase 55 is the number that docs/triage/pack-sources.md records from the
   maker's document, and no other limit is in them.
2. Parts: init gives a built DDR3 or LPDDR4 bus the maker's pack for one part number of each family.
3. No pack: SDR SDRAM and a PSRAM beside the same parts get no memory pack (D-246).
4. Gate 54's release and old report, gate 53's pack and lpddr4 (polarfire-som), gate 49's names, gate 51's memories,
   gate 50's series, gate 47's init.
5. Triage: each board's run compares OK with its file.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-54 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase55_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import gate_phase51
import gate_phase53
import gate_phase54
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.constraints.init import build
from skewgate.constraints.packs import find_pack, load_pack

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tests.fixtures.builder import BoardBuilder  # noqa: E402

# row of the triage table -> (template, field) of its numbers, in their order; a tuple of templates shares a number
DATA, COMMAND = "data to DQS", "address, command to CK"
CK_PAIR, PAIRS = "CK_P/CK_N", "CK and DQS pairs"
ROWS: dict[str, list[tuple[tuple[str, ...], str]]] = {
    DATA: [(("dq_lane",), "max_skew")],
    COMMAND: [(("addr_cmd",), "max_skew")],
    "address, command among themselves": [(("addr_cmd",), "max_skew")],
    CK_PAIR: [(("diff_pair",), "max_pair_skew")],
    PAIRS: [(("diff_pair", "dqs_pair"), "max_pair_skew")],
    "CK minus DQS": [(("dqs_pair",), "min_clock_lag"), (("dqs_pair",), "max_clock_lag")],
    "total length": [(("dq_lane", "addr_cmd"), "max_delay")],
}
PACKS = {"altera-ddr3": 4, "altera-ddr3-balanced": 3, "efinix-lpddr4": 6, "gowin-ddr3": 4}  # rows of the table
FIELDS = ("max_skew", "max_pair_skew", "min_clock_lag", "max_clock_lag", "min_delay", "max_delay")
PARTS = {
    "10CX220YF780I5G": "altera-ddr3",
    "5CSEBA6U23I7": "altera-ddr3-balanced",
    "GW5A-LV25UG324": "gowin-ddr3",
    "Ti180J484I3": "efinix-lpddr4",
}
DDR3 = [
    *(f"DQ{i}" for i in range(16)),
    *("DM0", "DM1", "DQS0_P", "DQS0_N", "DQS1_P", "DQS1_N", "CK_P", "CK_N"),
    *(f"A{i}" for i in range(14)),
    *("BA0", "BA1", "BA2", "RAS_N", "CAS_N", "WE_N", "CS_N", "CKE", "ODT"),
]
LPDDR4 = [
    *(f"DQ{i}_A" for i in range(16)),
    *("DMI0_A", "DMI1_A", "DQS0_T_A", "DQS0_C_A", "DQS1_T_A", "DQS1_C_A", "CK_T_A", "CK_C_A", "CS0_A", "CKE0_A"),
    *(f"CA{i}_A" for i in range(6)),
]
SDR = [n for n in DDR3 if not n.startswith("DQS") and n not in ("CK_P", "CK_N", "ODT")] + ["CLK"]
PSRAM = [*(f"DQ{i}" for i in range(8)), "DQS", "CK", "CE_N"]
TESTS = tuple(
    f"tests/test_{n}.py" for n in ("maker_packs", "polarfire_pack", "lpddr4_init", "series_resistors", "bus_names")
)


def packs() -> dict[str, object]:
    """The limits of the four packs against the triage table, which was read from the documents."""
    table = (ROOT / "docs" / "triage" / "pack-sources.md").read_text(encoding="utf-8").splitlines()
    wrong = list[str]()
    for name, count in PACKS.items():
        rows = {
            c[2].strip(): [float(x) for x in re.findall(r"\d+(?:\.\d+)?", c[3])]
            for x in table
            if len(c := x.split("|")) > 5 and c[1].strip() == name
        }
        ohms = rows.pop("impedance", None)
        if len(rows) + bool(ohms) != count:
            wrong.append(f"{name}: {len(rows) + bool(ohms)} rows in the table")
        data = load_pack(find_pack(name))
        want = {(g, f): v for row, vs in rows.items() for (gs, f), v in zip(ROWS[row], vs, strict=False) for g in gs}
        got = {(g.name, f): v.value for g in data.templates for f in FIELDS if (v := getattr(g, f))}
        if got != want:
            wrong.append(f"{name}: limits {got}, table {want}")
        bands = [(i.target.value, i.tolerance.value) for i in data.impedance if i.target and i.tolerance]
        if bands != ([(ohms[0], ohms[2]), (ohms[1], ohms[2])] if ohms else []):
            wrong.append(f"{name}: impedance {bands}")
        if not all(x.verified for x in (*data.templates, *data.impedance)):
            wrong.append(f"{name}: not verified")
    return {"packs": len(PACKS), "wrong": wrong, "pass": not wrong}


def _packs_of(part: str, nets: list[str]) -> list[str]:
    b = BoardBuilder()
    for i, n in enumerate(nets):
        b.pad("U1", str(i), f"M_{n}", (0, i)).pad("U2", str(i), f"M_{n}", (20, i))
    return build(b.value("U1", part).build(), "b.kicad_pcb").packs


def parts() -> dict[str, object]:
    got = {part: _packs_of(part, LPDDR4 if "lpddr4" in pack else DDR3) for part, pack in PARTS.items()}
    return {"packs": got, "pass": got == {part: [pack] for part, pack in PARTS.items()}}


def no_pack() -> dict[str, object]:
    got = {f"{kind} {part}": _packs_of(part, nets) for part in PARTS for kind, nets in (("SDR", SDR), ("PSRAM", PSRAM))}
    return {"boards": len(got), "packs": sorted({p for ps in got.values() for p in ps}), "pass": not any(got.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase55", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 55))
    result |= {
        "packs": packs(),
        "parts": parts(),
        "no_pack": no_pack(),
        "release": gate_phase54.release(),
        "old_report": gate_phase54.old_report(runs["flyby-fixture"]),
        "lpddr4_pack": gate_phase53.pack(),
        "lpddr4": gate_phase53.lpddr4(),
        "memories": gate_phase51.memories(),
        "names": gate_phase49.names(),
        "series": gate_phase50.series(),
    }
    result |= {"init": gate_phase47.init(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gate_phase46.chain()
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase55_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase55: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
