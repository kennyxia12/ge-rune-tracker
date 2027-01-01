"""Entry point: loads the files, builds the windows and connects the parts."""

import logging
import sys
from pathlib import Path

from PySide6.QtCore import QLockFile
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from rune_tracker.core.catalog import Catalog, CatalogError, load_catalog
from rune_tracker.core.tracker import Tracker
from rune_tracker.storage import (
    Settings,
    app_dir,
    load_settings,
    load_state,
    save_settings,
    save_state,
)
from rune_tracker.ui.game_focus import GameFocus
from rune_tracker.ui.hotkey import GlobalHotkey
from rune_tracker.ui.overlay import OverlayWindow
from rune_tracker.ui.settings_dialog import SettingsDialog

RUNES_PATH = Path(__file__).parent / "data" / "runes.json"
ICON_PATH = Path(__file__).parent / "data" / "icon.ico"


def find_runes_file() -> Path:
    """The built .exe has the rune file sealed inside, so a copy next to it wins."""
    if getattr(sys, "frozen", False):  # Set by PyInstaller.
        custom = Path(sys.executable).with_name("runes.json")
        if custom.exists():
            return custom
    return RUNES_PATH


class Controller:
    """Connects the overlay, the hotkey, the settings window and the saved files."""

    def __init__(self, catalog: Catalog, folder: Path) -> None:
        self._state_path = folder / "state.json"
        self._settings_path = folder / "settings.json"

        saved = load_state(self._state_path)
        # Forget saved runes that have since been removed from the rune file.
        tracker = Tracker(catalog.names.intersection(saved.active))
        self.window = OverlayWindow(catalog, tracker, saved)
        self.window.changed.connect(self._save_state)
        self.window.settings_requested.connect(self.open_settings)
        self.window.quit_requested.connect(QApplication.quit)

        self._hotkey = GlobalHotkey()
        self._hotkey.pressed.connect(self.window.toggle_visible)
        self._settings_open = False
        self._game_focus = GameFocus()
        self._game_focus.changed.connect(self._update_hotkey)

        self._settings = Settings()
        self._settings_error = ""
        try:
            self._settings = load_settings(self._settings_path)
        except (OSError, ValueError) as error:
            self._settings_error = f"Using default settings: {error}"
        self.window.apply_settings(self._settings)
        self.window.set_warning(self._settings_error)
        self._update_hotkey()

    def open_settings(self) -> None:
        self._settings_open = True
        self._update_hotkey()
        SettingsDialog(self._settings, self._apply_settings).exec()
        self._settings_open = False
        self._update_hotkey()

    def close(self) -> None:
        self._hotkey.unregister()

    def _apply_settings(self, settings: Settings) -> None:
        """Called by the settings window, which shows any error raised here."""
        # Only a changed hotkey must work. An old one that fails is just a warning, and
        # shouldn't stop the user from changing the other settings.
        if settings.hotkey != self._settings.hotkey:
            self._hotkey.register(settings.hotkey)
        save_settings(self._settings_path, settings)
        self._settings = settings
        self._settings_error = ""
        self.window.apply_settings(settings)

    def _update_hotkey(self) -> None:
        """Hold the hotkey only when it should work, so other programs can use it too."""
        # While settings is open, pressing the current hotkey must not hide the overlay.
        in_use = self._game_focus.is_focused or not self._settings.hotkey_only_in_game
        if self._settings_open or not in_use:
            self._hotkey.unregister()
            return
        try:
            self._hotkey.register(self._settings.hotkey)
            self.window.set_warning(self._settings_error)
        except ValueError as error:  # The tracker is still useful without a hotkey.
            self.window.set_warning(f"Hotkey off: {error}")

    def _save_state(self) -> None:
        save_state(self._state_path, self.window.saved_state())


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    app.setQuitOnLastWindowClosed(False)  # Hiding the overlay must not end the app.
    folder = app_dir()

    # Two copies would overwrite each other's state.
    lock = QLockFile(str(folder / "app.lock"))
    if not lock.tryLock(0):
        QMessageBox.information(
            None,
            "Rune Tracker",
            "Rune Tracker is already running. If it is hidden, press your hotkey in the game.",
        )
        return 1

    try:
        catalog = load_catalog(find_runes_file())
    except CatalogError as error:
        QMessageBox.critical(None, "Rune Tracker", str(error))
        return 1

    controller = Controller(catalog, folder)
    controller.window.show()
    exit_code = app.exec()
    controller.close()
    return exit_code
