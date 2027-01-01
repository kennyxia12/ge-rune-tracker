from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

import rune_tracker.app as app
from rune_tracker.core.catalog import Catalog
from rune_tracker.storage import Settings, save_settings
from rune_tracker.ui import game_focus


@pytest.fixture
def focus(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Lets a test choose the focused window, and never touches real hotkeys."""
    window = {"title": "Desktop"}
    monkeypatch.setattr(game_focus, "focused_window_title", lambda: window["title"])
    monkeypatch.setattr(app.GlobalHotkey, "register", lambda self, text: setattr(self, "on", text))
    monkeypatch.setattr(app.GlobalHotkey, "unregister", lambda self: setattr(self, "on", None))
    return window


def switch_to(controller: app.Controller, focus: dict[str, str], title: str) -> str | None:
    """Focus a window and return the hotkey that is then active."""
    focus["title"] = title
    controller._game_focus.check()
    return controller._hotkey.on


def test_hotkey_is_active_only_while_the_game_is_focused(
    qapp: QApplication, catalog: Catalog, tmp_path: Path, focus: dict[str, str]
) -> None:
    controller = app.Controller(catalog, tmp_path)
    assert controller._hotkey.on is None
    assert switch_to(controller, focus, "Path of Exile 2") == "Ctrl+R"
    assert switch_to(controller, focus, "Path of Exile 2 - Wiki - Browser") is None


def test_hotkey_can_work_everywhere(
    qapp: QApplication, catalog: Catalog, tmp_path: Path, focus: dict[str, str]
) -> None:
    save_settings(tmp_path / "settings.json", Settings(hotkey_only_in_game=False))
    controller = app.Controller(catalog, tmp_path)
    assert controller._hotkey.on == "Ctrl+R"
    assert switch_to(controller, focus, "Path of Exile 2") == "Ctrl+R"
    assert switch_to(controller, focus, "Browser") == "Ctrl+R"


def test_hotkey_stays_off_while_settings_is_open(
    qapp: QApplication,
    catalog: Catalog,
    tmp_path: Path,
    focus: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    controller = app.Controller(catalog, tmp_path)
    while_open: list[str | None] = []
    monkeypatch.setattr(
        app.SettingsDialog,
        "exec",
        lambda self: while_open.append(switch_to(controller, focus, "Path of Exile 2")),
    )
    controller.open_settings()
    assert while_open == [None]
    assert controller._hotkey.on == "Ctrl+R"
