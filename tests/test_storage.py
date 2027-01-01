from pathlib import Path

import pytest

from rune_tracker.storage import (
    SavedState,
    Settings,
    load_settings,
    load_state,
    save_settings,
    save_state,
)


def test_state_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "state.json"
    state = SavedState(active=("Death", "Power"), position=(-100, 20), collapsed=True)
    save_state(path, state)
    assert load_state(path) == state


@pytest.mark.parametrize("content", [None, "", "[]", "{}", '{"active": 1, "position": null}'])
def test_missing_or_damaged_state_gives_defaults(tmp_path: Path, content: str | None) -> None:
    path = tmp_path / "state.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    assert load_state(path) == SavedState()


def test_settings_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    assert load_settings(path) == Settings()
    settings = Settings(hotkey="F9", show_tips=False)
    save_settings(path, settings)
    assert load_settings(path) == settings


def test_settings_from_an_older_version_get_defaults(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('{"hotkey": "F9"}', encoding="utf-8")
    assert load_settings(path) == Settings(hotkey="F9")


@pytest.mark.parametrize("content", ["{", "[]", '{"hotkey": 5}', '{"show_tips": "no"}'])
def test_bad_settings_raise(tmp_path: Path, content: str) -> None:
    path = tmp_path / "settings.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        load_settings(path)
