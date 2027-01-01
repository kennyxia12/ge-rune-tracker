import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # Tests never open a real window.

import pytest
from PySide6.QtWidgets import QApplication

from rune_tracker.app import RUNES_PATH
from rune_tracker.core.catalog import Catalog, load_catalog


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


@pytest.fixture
def catalog() -> Catalog:
    """The real rune file, so the tests also check that it is valid."""
    return load_catalog(RUNES_PATH)
