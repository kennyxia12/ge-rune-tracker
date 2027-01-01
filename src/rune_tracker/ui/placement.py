"""Where the overlay goes: screen corners, resizing and dragging."""

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QAbstractButton, QApplication, QWidget


def nearest_corner(rect: QRect, screen: QRect) -> Qt.Corner:
    """The screen corner that a window sits closest to."""
    right = rect.center().x() > screen.center().x()
    bottom = rect.center().y() > screen.center().y()
    if bottom:
        return Qt.Corner.BottomRightCorner if right else Qt.Corner.BottomLeftCorner
    return Qt.Corner.TopRightCorner if right else Qt.Corner.TopLeftCorner


def resized(rect: QRect, size: QSize, corner: Qt.Corner, screen: QRect) -> QRect:
    """Resize a window while holding one of its corners still, then keep it on screen.

    Without this, a button near the right edge would expand off the screen.
    """
    result = QRect(rect.topLeft(), size)
    if corner in (Qt.Corner.TopRightCorner, Qt.Corner.BottomRightCorner):
        result.moveRight(rect.right())
    if corner in (Qt.Corner.BottomLeftCorner, Qt.Corner.BottomRightCorner):
        result.moveBottom(rect.bottom())
    return kept_on_screen(result, screen)


def kept_on_screen(rect: QRect, screen: QRect) -> QRect:
    x = max(screen.left(), min(rect.left(), screen.right() - rect.width() + 1))
    y = max(screen.top(), min(rect.top(), screen.bottom() - rect.height() + 1))
    return QRect(QPoint(x, y), rect.size())


class DragFilter(QObject):
    """Moves a window when one of its widgets is dragged.

    Clicks still reach the widget, so the collapsed button can be clicked or dragged.
    """

    dropped = Signal()

    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self._window = window
        self._start: QPoint | None = None  # Cursor position when pressed.
        self._offset = QPoint()  # From the window's corner to the cursor.
        self._dragging = False

    def eventFilter(self, widget: QObject, event: QEvent) -> bool:
        if not isinstance(event, QMouseEvent):
            return False
        cursor = event.globalPosition().toPoint()

        if event.type() == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                self._start = cursor
                self._offset = cursor - self._window.pos()
                self._dragging = False
            return False

        if event.type() == QEvent.Type.MouseMove and self._start is not None:
            distance = (cursor - self._start).manhattanLength()
            if self._dragging or distance >= QApplication.startDragDistance():
                self._dragging = True
                self._window.move(cursor - self._offset)
            return self._dragging

        if event.type() == QEvent.Type.MouseButtonRelease:
            self._start = None
            if self._dragging:
                self._dragging = False
                if isinstance(widget, QAbstractButton):
                    widget.setDown(False)  # It never sees the release, so un-press it here.
                self.dropped.emit()
                return True
        return False
