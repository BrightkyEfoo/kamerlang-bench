"""Fixtures partagées des tests."""

from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
ITEMS_DEMO = RACINE / "data" / "items" / "exemple-format.jsonl"


@pytest.fixture
def items_demo_path() -> Path:
    assert ITEMS_DEMO.is_file(), f"Items de démo introuvables : {ITEMS_DEMO}"
    return ITEMS_DEMO
