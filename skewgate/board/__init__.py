# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Board model and file readers (the only place that knows file formats, D-015)."""

from skewgate.board.load import BoardFormatError, load_board
from skewgate.board.model import Board

__all__ = ["Board", "BoardFormatError", "load_board"]
