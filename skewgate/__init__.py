# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""skewgate: tiered checks for FPGA + DDR boards."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("skewgate")
except PackageNotFoundError:  # pragma: no cover - only when run from a raw checkout
    __version__ = "0.0.0"
