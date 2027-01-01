from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QCheckBox, QDialog, QDialogButtonBox, QLabel

from rune_tracker.storage import Settings
from rune_tracker.ui.settings_dialog import HotkeyEdit, SettingsDialog


def press(box: HotkeyEdit, key: Qt.Key, virtual_key: int, held: Qt.KeyboardModifier) -> None:
    event = QKeyEvent(QEvent.Type.KeyPress, key, held, 0, virtual_key, 0)
    QApplication.sendEvent(box, event)


def click_save(dialog: SettingsDialog) -> None:
    buttons = dialog.findChild(QDialogButtonBox)
    buttons.button(QDialogButtonBox.StandardButton.Save).click()


def test_hotkey_box_shows_the_pressed_keys(qapp: QApplication) -> None:
    box = HotkeyEdit("Ctrl+R")
    held = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier
    press(box, Qt.Key.Key_Control, 0x11, Qt.KeyboardModifier.ControlModifier)
    assert box.text() == "Ctrl+R"  # Ctrl alone is not a hotkey yet.
    press(box, Qt.Key.Key_Exclam, 0x31, held)  # Shift+1 types "!".
    assert box.text() == "Ctrl+Shift+1"


def test_save_applies_the_choices(qapp: QApplication) -> None:
    applied: list[Settings] = []
    dialog = SettingsDialog(Settings(), applied.append)
    press(dialog.findChild(HotkeyEdit), Qt.Key.Key_F9, 0x78, Qt.KeyboardModifier.NoModifier)
    next(box for box in dialog.findChildren(QCheckBox) if box.text() == "Strategy tips").click()
    click_save(dialog)
    assert applied == [Settings(hotkey="F9", show_tips=False)]
    assert dialog.result() == QDialog.DialogCode.Accepted


def test_rejected_settings_keep_the_dialog_open_with_the_reason(qapp: QApplication) -> None:
    def refuse(settings: Settings) -> None:
        raise ValueError("already used")

    dialog = SettingsDialog(Settings(), refuse)
    dialog.show()
    click_save(dialog)
    assert dialog.isVisible()
    assert "already used" in [label.text() for label in dialog.findChildren(QLabel)]
