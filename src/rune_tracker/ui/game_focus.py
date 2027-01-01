"""Notices when the game gains or loses focus."""

import ctypes

from PySide6.QtCore import QObject, QTimer, Signal

GAME_TITLE = "Path of Exile 2"
CHECK_INTERVAL_MS = 200


def focused_window_title() -> str:
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = ctypes.c_void_p  # The default would cut off handles.
    title = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(ctypes.c_void_p(user32.GetForegroundWindow()), title, len(title))
    return title.value


class GameFocus(QObject):
    """Checks the focused window's title a few times a second.

    The title must match exactly, so a browser tab about the game doesn't count.
    """

    changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.is_focused = False
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.check)
        self._timer.start(CHECK_INTERVAL_MS)

    def check(self) -> None:
        is_focused = focused_window_title() == GAME_TITLE
        if is_focused != self.is_focused:
            self.is_focused = is_focused
            self.changed.emit()
