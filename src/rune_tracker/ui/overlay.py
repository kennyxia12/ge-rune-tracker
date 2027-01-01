"""The overlay window. It draws the tracker and passes clicks to it."""

from collections.abc import Callable
from html import escape

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from rune_tracker.core.catalog import Catalog, Rune, Tier
from rune_tracker.core.recommend import core_progress, recommend
from rune_tracker.core.tracker import Tracker
from rune_tracker.storage import SavedState, Settings
from rune_tracker.ui.placement import DragFilter, kept_on_screen, nearest_corner, resized
from rune_tracker.ui.style import RUNE_COLORS, STYLE_SHEET

PANEL_WIDTH = 330
SCREEN_MARGIN = 20
RUNES_PER_ROW = 3
RECOMMENDATION_COUNT = 3


class OverlayWindow(QWidget):
    changed = Signal()  # Something worth saving changed.
    settings_requested = Signal()
    quit_requested = Signal()

    def __init__(self, catalog: Catalog, tracker: Tracker, saved: SavedState) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool  # No taskbar button.
            | Qt.WindowType.WindowDoesNotAcceptFocus,  # Clicks leave focus on the game.
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        # Qt normally shows tooltips only in the focused window, which this never is.
        self.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips)
        self.setWindowTitle("Rune Tracker")
        self.setStyleSheet(STYLE_SHEET)

        self._catalog = catalog
        self._tracker = tracker
        self._collapsed = saved.collapsed
        self._rune_buttons: dict[str, QPushButton] = {}
        self._drag = DragFilter(self)
        self._drag.dropped.connect(self._on_dropped)

        self._pill = QPushButton(objectName="pill")
        self._pill.setToolTip("Click to expand, drag to move")
        self._pill.clicked.connect(lambda: self.set_collapsed(False))
        self._pill.installEventFilter(self._drag)
        self._panel = self._build_panel()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        # Only _fit_to_content may resize the window, because it holds the corner still.
        layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        layout.addWidget(self._pill)
        layout.addWidget(self._panel)

        for button in self.findChildren(QPushButton):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._show_collapsed_or_expanded()
        self._refresh()
        self._place(saved.position)

    # --- Public ---

    def saved_state(self) -> SavedState:
        return SavedState(
            active=tuple(sorted(self._tracker.active)),
            position=(self.x(), self.y()),
            collapsed=self._collapsed,
        )

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = collapsed
        self._show_collapsed_or_expanded()
        self._fit_to_content()
        self.changed.emit()

    def toggle_visible(self) -> None:
        self.setVisible(not self.isVisible())

    def apply_settings(self, settings: Settings) -> None:
        self._extra_tiers_section.setVisible(settings.show_extra_tiers)
        self._recommendations_section.setVisible(settings.show_recommendations)
        self._tips_section.setVisible(settings.show_tips)

    def set_warning(self, text: str) -> None:
        """Show a message under the top bar. Empty text removes it."""
        self._warning.setText(text)
        self._warning.setVisible(bool(text))

    # --- Building ---

    def _build_panel(self) -> QFrame:
        panel = QFrame(objectName="panel")
        panel.setFixedWidth(PANEL_WIDTH)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 8, 10, 10)
        layout.setSpacing(6)

        layout.addWidget(self._build_header())

        self._warning = QLabel(objectName="warning", wordWrap=True)
        self._warning.hide()
        layout.addWidget(self._warning)

        layout.addLayout(self._build_grid([tier for tier in Tier if tier.is_core]))
        self._extra_tiers_section = self._build_section("B and C tiers", self._build_extra_runes())
        layout.addWidget(self._extra_tiers_section)

        self._active_label = QLabel(wordWrap=True)
        layout.addWidget(self._active_label)
        self._recommendation_label = QLabel(wordWrap=True)
        self._recommendations_section = self._build_section(
            "Look for next", self._recommendation_label, is_open=True
        )
        layout.addWidget(self._recommendations_section)

        tips = QLabel("\n\n".join(self._catalog.tips), objectName="muted", wordWrap=True)
        self._tips_section = self._build_section("Strategy tips", tips)
        layout.addWidget(self._tips_section)

        self._undo_button = QPushButton("Undo")
        self._undo_button.clicked.connect(lambda: self._apply(self._tracker.undo))
        self._reset_button = QPushButton("New map")
        self._reset_button.clicked.connect(lambda: self._apply(self._tracker.reset))
        footer = QHBoxLayout()
        footer.addWidget(self._undo_button)
        footer.addWidget(self._reset_button)
        layout.addLayout(footer)
        return panel

    def _build_header(self) -> QWidget:
        header = QWidget()
        header.setCursor(Qt.CursorShape.SizeAllCursor)
        header.installEventFilter(self._drag)

        self._progress_label = QLabel(objectName="title")
        settings = QPushButton("\u2699", toolTip="Settings")
        settings.clicked.connect(self.settings_requested)
        collapse = QPushButton("\u2013", toolTip="Collapse")
        collapse.clicked.connect(lambda: self.set_collapsed(True))
        close = QPushButton("\u00d7", toolTip="Quit")
        close.clicked.connect(self.quit_requested)

        layout = QHBoxLayout(header)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._progress_label)
        layout.addStretch()
        for button in (settings, collapse, close):
            button.setCursor(Qt.CursorShape.ArrowCursor)
            layout.addWidget(button)
        return header

    def _build_grid(self, tiers: list[Tier]) -> QGridLayout:
        """One row per tier (more if it has many runes), with the tier name on the left."""
        grid = QGridLayout()
        grid.setSpacing(4)
        for column in range(1, RUNES_PER_ROW + 1):
            grid.setColumnStretch(column, 1)
        for tier in tiers:
            first_row = grid.rowCount()
            for index, rune in enumerate(self._catalog.in_tier(tier)):
                if index == 0:
                    grid.addWidget(QLabel(tier.name, objectName="title"), first_row, 0)
                row, column = divmod(index, RUNES_PER_ROW)
                grid.addWidget(self._build_rune_button(rune), first_row + row, column + 1)
        return grid

    def _build_rune_button(self, rune: Rune) -> QPushButton:
        # The asterisk says that the tooltip has a note.
        button = QPushButton(f"{rune.name} *" if rune.notes else rune.name)
        button.setCheckable(True)
        button.setProperty("rune", True)
        button.setStyleSheet(f"QPushButton:!checked {{ color: {RUNE_COLORS[rune.color]}; }}")
        button.setToolTip(_rune_tooltip(rune))
        button.clicked.connect(lambda: self._apply(lambda: self._tracker.toggle(rune.name)))
        self._rune_buttons[rune.name] = button
        return button

    def _build_extra_runes(self) -> QWidget:
        tiers = [tier for tier in Tier if not tier.is_core]
        if not any(self._catalog.in_tier(tier) for tier in tiers):
            return QLabel("B: all other purple runes\nC: all other blue runes", objectName="muted")
        content = QWidget()
        grid = self._build_grid(tiers)
        grid.setContentsMargins(0, 0, 0, 0)
        content.setLayout(grid)
        return content

    def _build_section(self, title: str, content: QWidget, is_open: bool = False) -> QWidget:
        """Put content under a heading that opens and closes it when clicked."""
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        heading = QPushButton(objectName="section")
        layout.addWidget(heading)
        layout.addWidget(content)

        def set_open(is_open: bool) -> None:
            content.setVisible(is_open)
            heading.setText(f"{'\u25be' if is_open else '\u25b8'} {title}")

        heading.clicked.connect(lambda: set_open(content.isHidden()))
        set_open(is_open)
        return section

    # --- Updating ---

    def _apply(self, action: Callable[[], None]) -> None:
        """Run a tracker action, then redraw and save."""
        action()
        self._refresh()
        self.changed.emit()

    def _refresh(self) -> None:
        """Redraw everything from the tracker, which is the only source of truth."""
        active = self._tracker.active
        progress = core_progress(self._catalog, active)
        self._pill.setText(f"Runes {progress}")
        self._progress_label.setText(f"{progress} core runes")

        for name, button in self._rune_buttons.items():
            button.setChecked(name in active)

        names = [rune.name for rune in self._catalog.runes if rune.name in active]
        self._active_label.setText(f"Active: {', '.join(names) or 'none'}")

        picks = recommend(self._catalog, active, RECOMMENDATION_COUNT)
        lines = [f"<b>{escape(pick.rune.name)}</b><br>{escape(pick.reason)}" for pick in picks]
        self._recommendation_label.setText("<br>".join(lines) or "Every listed rune is active.")

        self._undo_button.setEnabled(self._tracker.can_undo)
        self._reset_button.setEnabled(bool(active))

    def _show_collapsed_or_expanded(self) -> None:
        self._pill.setVisible(self._collapsed)
        self._panel.setVisible(not self._collapsed)

    # --- Size and position ---

    def event(self, event: QEvent) -> bool:
        handled = super().event(event)
        # Qt sends this when the content's size changes, such as when a section opens.
        if event.type() == QEvent.Type.LayoutRequest:
            self._fit_to_content()
        return handled

    def _place(self, position: tuple[int, int] | None) -> None:
        """Go to the saved position, or the top-right corner on first run."""
        size = self._content_size()
        if position is None:
            screen = QGuiApplication.primaryScreen().geometry()
            corner = screen.topRight() + QPoint(1 - SCREEN_MARGIN - size.width(), SCREEN_MARGIN)
            rect = QRect(corner, size)
        else:
            rect = QRect(QPoint(*position), size)
        # The saved position may be on a monitor that is no longer connected.
        self.setGeometry(kept_on_screen(rect, self._screen_at(rect)))
        self._corner = nearest_corner(self.geometry(), self._screen_at(self.geometry()))

    def _on_dropped(self) -> None:
        screen = self._screen_at(self.geometry())
        self.setGeometry(kept_on_screen(self.geometry(), screen))
        self._corner = nearest_corner(self.geometry(), screen)
        self.changed.emit()

    def _fit_to_content(self) -> None:
        rect = self.geometry()
        self.setGeometry(resized(rect, self._content_size(), self._corner, self._screen_at(rect)))

    def _content_size(self) -> QSize:
        layout = self.layout()
        layout.activate()
        size = layout.sizeHint()
        if layout.hasHeightForWidth():  # Wrapped text: the height depends on the width.
            size.setHeight(layout.totalHeightForWidth(size.width()))
        return size

    @staticmethod
    def _screen_at(rect: QRect) -> QRect:
        screen = QGuiApplication.screenAt(rect.center()) or QGuiApplication.primaryScreen()
        return screen.geometry()


def _rune_tooltip(rune: Rune) -> str:
    lines = [f"{rune.name} ({rune.tier.name} tier): {rune.effect}"]
    if rune.notes:
        lines.append(rune.notes)
    if not rune.verified:
        lines.append("Effect not verified in game.")
    return "\n".join(lines)
