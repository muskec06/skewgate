# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tier 1: fast checks (under 10 s on the reference board)."""

from skewgate.checks.t1 import back_drill as back_drill
from skewgate.checks.t1 import open_net as open_net
from skewgate.checks.t1 import short as short
from skewgate.checks.t1 import skew as skew
from skewgate.checks.t1 import spacing as spacing
from skewgate.checks.t1 import stale_fill as stale_fill

__all__ = ["back_drill", "open_net", "short", "skew", "spacing", "stale_fill"]
