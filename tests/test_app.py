import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from rune_tracker.app import ICON_PATH, RUNES_PATH, find_runes_file

START_AND_QUIT = """
import sys
from PySide6.QtCore import QTimer
import rune_tracker.app as app

class QuitsAtOnce(app.OverlayWindow):
    def showEvent(self, event):
        super().showEvent(event)
        self.set_collapsed(True)  # Triggers a save.
        QTimer.singleShot(0, self.quit_requested.emit)

app.OverlayWindow = QuitsAtOnce
sys.exit(app.main())
"""


def test_app_starts_restores_runes_and_quits(tmp_path: Path) -> None:
    folder = tmp_path / "RuneTracker"
    folder.mkdir()
    # An unlikely hotkey, so the test doesn't clash with a running overlay.
    (folder / "settings.json").write_text('{"hotkey": "Ctrl+Alt+Shift+F24"}', encoding="utf-8")
    state = {"active": ["Power", "Removed rune"], "position": None, "collapsed": False}
    (folder / "state.json").write_text(json.dumps(state), encoding="utf-8")

    env = os.environ | {"APPDATA": str(tmp_path), "QT_QPA_PLATFORM": "offscreen"}
    result = subprocess.run(
        [sys.executable, "-c", START_AND_QUIT],
        env=env,
        timeout=30,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    saved = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    assert saved["active"] == ["Power"]
    assert saved["collapsed"]


def test_exe_prefers_a_rune_file_next_to_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    custom = tmp_path / "runes.json"
    monkeypatch.setattr(sys, "executable", str(tmp_path / "RuneTracker.exe"))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert find_runes_file() == RUNES_PATH
    custom.touch()
    assert find_runes_file() == custom


def test_icon_loads_at_small_and_large_sizes(qapp: QApplication) -> None:
    widths = {size.width() for size in QIcon(str(ICON_PATH)).availableSizes()}
    assert {16, 32, 256} <= widths
