"""A system-wide hotkey, using the Win32 RegisterHotKey function.

Windows sends a WM_HOTKEY message when the keys are pressed, even while the game has
focus. This needs no keyboard hook, so the app never sees any other key press.
"""

import ctypes
from collections.abc import Set
from ctypes import wintypes
from string import ascii_uppercase, digits

from PySide6.QtCore import QAbstractNativeEventFilter, QByteArray, QCoreApplication, QObject, Signal

WM_HOTKEY = 0x0312
MOD_NOREPEAT = 0x4000  # Holding the keys down triggers the hotkey only once.
MODIFIERS = {"alt": 0x0001, "ctrl": 0x0002, "shift": 0x0004, "win": 0x0008}
FUNCTION_KEYS = {f"f{number}": 0x6F + number for number in range(1, 25)}
HOTKEY_ID = 1


def parse_hotkey(text: str) -> tuple[int, int]:
    """Turn "Ctrl+Alt+R" into Win32 (modifier flags, virtual key code)."""
    *modifier_names, key = [part.strip().lower() for part in text.split("+")]
    modifiers = 0
    for name in modifier_names:
        if name not in MODIFIERS:
            raise ValueError(f'Unknown modifier "{name}" in hotkey "{text}"')
        modifiers |= MODIFIERS[name]

    if key in FUNCTION_KEYS:
        return modifiers, FUNCTION_KEYS[key]
    if len(key) == 1 and key.isascii() and key.isalnum():
        # A bare letter would be swallowed everywhere, including in game chat.
        if not modifiers & ~MODIFIERS["shift"]:
            raise ValueError(f'Hotkey "{text}" needs Ctrl, Alt or Win')
        return modifiers, ord(key.upper())
    raise ValueError(f'Hotkey "{text}" must end in a letter, a digit or F1-F24')


def format_hotkey(modifiers: Set[str], key: int) -> str | None:
    """The reverse of parse_hotkey. None if the key can't be used, such as Ctrl alone."""
    names = {code: name.upper() for name, code in FUNCTION_KEYS.items()}
    names |= {ord(character): character for character in ascii_uppercase + digits}
    if key not in names:
        return None
    held = [name.capitalize() for name in ("ctrl", "alt", "shift", "win") if name in modifiers]
    return "+".join([*held, names[key]])


class _HotkeyFilter(QAbstractNativeEventFilter):
    """Picks our WM_HOTKEY out of the Windows messages Qt receives."""

    def __init__(self, hotkey: "GlobalHotkey") -> None:
        super().__init__()
        self._hotkey = hotkey

    def nativeEventFilter(self, event_type: QByteArray, message: int) -> tuple[bool, int]:
        if event_type == b"windows_generic_MSG":
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                self._hotkey.pressed.emit()
                return True, 0
        return False, 0


class GlobalHotkey(QObject):
    """One hotkey, which can be replaced while the app runs."""

    pressed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._filter = _HotkeyFilter(self)
        QCoreApplication.instance().installNativeEventFilter(self._filter)

    def register(self, text: str) -> None:
        """Replace the current hotkey. Raises ValueError if it is invalid or taken."""
        modifiers, key = parse_hotkey(text)
        self.unregister()
        if not ctypes.windll.user32.RegisterHotKey(None, HOTKEY_ID, modifiers | MOD_NOREPEAT, key):
            raise ValueError(f'Hotkey "{text}" is already used by another program')

    def unregister(self) -> None:
        """Release the hotkey. Does nothing if there is none."""
        ctypes.windll.user32.UnregisterHotKey(None, HOTKEY_ID)
