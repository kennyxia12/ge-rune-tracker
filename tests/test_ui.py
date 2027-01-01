import pytest
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from rune_tracker.core.catalog import COLORS, Catalog
from rune_tracker.core.tracker import Tracker
from rune_tracker.storage import SavedState, Settings
from rune_tracker.ui.hotkey import format_hotkey, parse_hotkey
from rune_tracker.ui.overlay import OverlayWindow
from rune_tracker.ui.placement import kept_on_screen, nearest_corner, resized
from rune_tracker.ui.style import RUNE_COLORS

SCREEN = QRect(0, 0, 1920, 1080)


def click(window: OverlayWindow, text: str) -> None:
    button = next(b for b in window.findChildren(QPushButton) if b.text() == text)
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    QTest.qWait(20)  # Qt resizes the layout over a few event loop passes.


def make_window(catalog: Catalog, saved: SavedState | None = None) -> OverlayWindow:
    saved = saved or SavedState()
    window = OverlayWindow(catalog, Tracker(saved.active), saved)
    window.show()
    QApplication.processEvents()
    return window


# --- Hotkey text ---


@pytest.mark.parametrize(
    ("text", "expected"),
    [("Ctrl+Alt+R", (0x3, 0x52)), ("f9", (0, 0x78)), ("shift + F1", (0x4, 0x70))],
)
def test_parse_hotkey(text: str, expected: tuple[int, int]) -> None:
    assert parse_hotkey(text) == expected


@pytest.mark.parametrize("text", ["", "R", "Shift+R", "Ctrl+", "Foo+R", "Ctrl+Home", "F25"])
def test_parse_hotkey_rejects(text: str) -> None:
    with pytest.raises(ValueError):
        parse_hotkey(text)


@pytest.mark.parametrize("text", ["Ctrl+R", "Ctrl+Alt+Shift+Win+1", "F24"])
def test_format_hotkey_reverses_parse_hotkey(text: str) -> None:
    held = {name.lower() for name in text.split("+")[:-1]}
    assert format_hotkey(held, parse_hotkey(text)[1]) == text


def test_format_hotkey_ignores_a_modifier_on_its_own() -> None:
    assert format_hotkey({"ctrl"}, 0x11) is None


# --- Placement ---


def test_expanding_near_an_edge_stays_on_screen() -> None:
    button = QRect(1800, 1040, 100, 30)
    corner = nearest_corner(button, SCREEN)
    panel = resized(button, QSize(330, 400), corner, SCREEN)
    assert SCREEN.contains(panel)
    assert panel.bottomRight() == button.bottomRight()
    assert resized(panel, button.size(), corner, SCREEN) == button


def test_offscreen_window_is_brought_back() -> None:
    assert kept_on_screen(QRect(5000, -50, 300, 400), SCREEN) == QRect(1620, 0, 300, 400)


# --- Overlay ---


def test_every_rune_color_has_a_display_color() -> None:
    assert set(RUNE_COLORS) == set(COLORS)


def test_clicking_runes_updates_the_tracker_and_requests_a_save(
    qapp: QApplication, catalog: Catalog
) -> None:
    window = make_window(catalog)
    saves: list[SavedState] = []
    window.changed.connect(lambda: saves.append(window.saved_state()))

    click(window, "Power")
    click(window, "Death")
    assert saves[-1].active == ("Death", "Power")
    click(window, "Undo")
    assert saves[-1].active == ("Power",)
    click(window, "New map")
    assert saves[-1].active == ()


def test_collapse_and_expand_keep_the_same_corner(qapp: QApplication, catalog: Catalog) -> None:
    window = make_window(catalog)
    expanded = window.geometry()
    click(window, "\u2013")
    assert window.width() < expanded.width()
    assert window.geometry().topRight() == expanded.topRight()
    click(window, "Runes 0/7")
    assert window.geometry() == expanded


def test_opening_a_section_grows_the_window(qapp: QApplication, catalog: Catalog) -> None:
    window = make_window(catalog)
    before = window.height()
    click(window, "\u25b8 Strategy tips")
    assert window.height() > before
    click(window, "\u25be Strategy tips")
    assert window.height() == before


def test_look_for_next_starts_open_and_can_be_closed(qapp: QApplication, catalog: Catalog) -> None:
    window = make_window(catalog)
    before = window.height()
    click(window, "\u25be Look for next")
    assert window.height() < before
    click(window, "Power")  # Updating the hidden text must not reopen it.
    assert window.height() < before
    click(window, "Undo")  # Back to the same suggestions, so the heights are comparable.
    click(window, "\u25b8 Look for next")
    assert window.height() == before


def test_settings_hide_and_show_sections(qapp: QApplication, catalog: Catalog) -> None:
    window = make_window(catalog)
    full_height = window.height()

    def visible_sections() -> set[str]:
        buttons = window.findChildren(QPushButton, "section")
        return {button.text()[2:] for button in buttons if button.isVisible()}

    window.apply_settings(Settings(show_extra_tiers=False, show_tips=False))
    QTest.qWait(20)
    assert visible_sections() == {"Look for next"}
    assert window.height() < full_height

    window.apply_settings(Settings())
    QTest.qWait(20)
    assert visible_sections() == {"B and C tiers", "Look for next", "Strategy tips"}
    assert window.height() == full_height


def test_restores_saved_position_and_collapsed_state(qapp: QApplication, catalog: Catalog) -> None:
    saved = SavedState(active=("Bond",), position=(40, 60), collapsed=True)
    assert make_window(catalog, saved).saved_state() == saved


def test_dragging_the_collapsed_button_moves_it_without_expanding(
    qapp: QApplication, catalog: Catalog
) -> None:
    window = make_window(catalog, SavedState(position=(40, 60), collapsed=True))
    button = next(b for b in window.findChildren(QPushButton) if b.objectName() == "pill")
    left = Qt.MouseButton.LeftButton
    QTest.mousePress(button, left, pos=QPoint(5, 5))
    QTest.mouseMove(button, QPoint(55, 35))
    QTest.mouseRelease(button, left, pos=QPoint(5, 5))
    assert window.saved_state().collapsed
    assert window.pos() == QPoint(90, 90)
    assert not button.isDown()
