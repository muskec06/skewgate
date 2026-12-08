# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Skip `kicad`-marked tests when kicad-cli is missing (D-012)."""

import shutil

import pytest


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    del config
    if shutil.which("kicad-cli"):
        return
    skip = pytest.mark.skip(reason="kicad-cli not found")
    for item in items:
        if "kicad" in item.keywords:
            item.add_marker(skip)
