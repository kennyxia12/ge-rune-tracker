"""The settings window.

Unlike the overlay, this is a normal window that takes keyboard focus. It has to, or it
couldn't see which keys are pressed for the new hotkey.
"""

from collections.abc import Callable

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from rune_tracker.storage import Settings
from rune_tracker.ui.hotkey import format_hotkey
from rune_tracker.ui.style import STYLE_SHEET

QT_MODIFIERS = {
    Qt.KeyboardModifier.ControlModifier: "ctrl",
    Qt.KeyboardModifier.AltModifier: "alt",
    Qt.KeyboardModifier.ShiftModifier: "shift",
    Qt.KeyboardModifier.MetaModifier: "win",  # Qt calls the Windows key Meta.
}


class HotkeyEdit(QLineEdit):
    """A box that shows the key combination pressed in it, instead of typed text."""

    def __init__(self, hotkey: str) -> None:
        super().__init__(hotkey)
        self.setReadOnly(True)

    def event(self, event: QEvent) -> bool:
        # Claims combinations such as Alt+S before Qt treats them as button shortcuts.
        if event.type() == QEvent.Type.ShortcutOverride:
            event.accept()
            return True
        return super().event(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        held = {name for flag, name in QT_MODIFIERS.items() if event.modifiers() & flag}
        # The virtual key code, unlike event.key(), stays "1" when Shift+1 types "!".
        text = format_hotkey(held, event.nativeVirtualKey())
        if text is not None:
            self.setText(text)
        else:
            super().keyPressEvent(event)  # Lets Escape close the window.


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, apply: Callable[[Settings], None]) -> None:
        """`apply` puts the new settings into effect, or raises ValueError or OSError."""
        # No parent: Windows would focus the overlay, not the game, when this closes.
        super().__init__(None, Qt.WindowType.Dialog | Qt.WindowType.WindowStaysOnTopHint)
        self.setObjectName("settings")
        self.setWindowTitle("Rune Tracker settings")
        self.setStyleSheet(STYLE_SHEET)
        self._apply = apply

        self._hotkey = HotkeyEdit(settings.hotkey)
        self._only_in_game = QCheckBox(
            "Only while Path of Exile 2 is focused", checked=settings.hotkey_only_in_game
        )
        self._extra_tiers = QCheckBox("B and C tiers", checked=settings.show_extra_tiers)
        self._recommendations = QCheckBox("Look for next", checked=settings.show_recommendations)
        self._tips = QCheckBox("Strategy tips", checked=settings.show_tips)
        self._error = QLabel(objectName="warning", wordWrap=True)
        self._error.hide()
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        widgets: list[QWidget] = [
            QLabel("Show/hide hotkey", objectName="title"),
            self._hotkey,
            QLabel("Click the box, then press the keys you want.", objectName="muted"),
            self._only_in_game,
            QLabel("Sections to show", objectName="title"),
            self._extra_tiers,
            self._recommendations,
            self._tips,
            self._error,
            buttons,
        ]
        for widget in widgets:
            layout.addWidget(widget)

    def _save(self) -> None:
        settings = Settings(
            hotkey=self._hotkey.text(),
            hotkey_only_in_game=self._only_in_game.isChecked(),
            show_extra_tiers=self._extra_tiers.isChecked(),
            show_recommendations=self._recommendations.isChecked(),
            show_tips=self._tips.isChecked(),
        )
        try:
            self._apply(settings)
        except (OSError, ValueError) as error:
            self._error.setText(str(error))
            self._error.show()
        else:
            self.accept()
