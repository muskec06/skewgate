# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""skewgate: tiered checks for FPGA + DDR boards."""

import os
from importlib.metadata import PackageNotFoundError, version

# Tier 3 solves in one process per core; with a thread pool of numpy's OpenBLAS in each of them the cores wait
# for each other (one second of work took 98 s, phase-37/01). Read when numpy loads; a value of the user stays.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

try:
    __version__ = version("skewgate")
except PackageNotFoundError:  # pragma: no cover - only when run from a raw checkout
    __version__ = "0.0.0"
