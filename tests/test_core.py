import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from rune_tracker.core.catalog import Catalog, CatalogError, Tier, load_catalog, parse_catalog
from rune_tracker.core.recommend import core_progress, recommend
from rune_tracker.core.tracker import Tracker


def rune(name: str, tier: str, **changes: object) -> dict[str, Any]:
    return {"name": name, "tier": tier, "color": "purple", "effect": "x", **changes}


# --- Catalog ---


def test_rune_file_has_the_seven_core_runes(catalog: Catalog) -> None:
    core = [(r.name, r.tier.name) for r in catalog.runes if r.tier.is_core]
    assert core == [
        ("Opulent", "SS"),
        ("Power", "S"),
        ("Death", "S"),
        ("Bond", "S"),
        ("Time", "A"),
        ("Oath", "A"),
        ("Rebirth", "A"),
    ]


def test_priority_orders_runes_and_unlisted_ones_go_last() -> None:
    data = {
        "priority": {"S": ["Third", "First"]},
        "runes": [rune("First", "S"), rune("Unlisted", "S"), rune("Third", "S"), rune("Top", "SS")],
    }
    assert [r.name for r in parse_catalog(data).runes] == ["Top", "Third", "First", "Unlisted"]


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ([], "runes"),
        ({"runes": [{"tier": "S"}]}, "name"),
        ({"runes": [rune("X", "D")]}, "X: tier"),
        ({"runes": [rune("X", "S", color="red")]}, "X: color"),
        ({"runes": [rune("X", "S", verified="yes")]}, "X: verified"),
        ({"runes": [rune("X", "S"), rune("X", "A")]}, "same name"),
        ({"runes": [rune("X", "S")], "priority": {"S": ["Typo"]}}, "Typo"),
        ({"runes": [rune("X", "A")], "priority": {"S": ["X"]}}, "not a S-tier"),
        ({"runes": [], "tips": "text"}, "tips"),
    ],
)
def test_bad_data_gives_a_clear_error(data: object, message: str) -> None:
    with pytest.raises(CatalogError, match=message):
        parse_catalog(data)


def test_invalid_json_gives_catalog_error(tmp_path: Path) -> None:
    path = tmp_path / "runes.json"
    path.write_text("{", encoding="utf-8")
    with pytest.raises(CatalogError):
        load_catalog(path)


# --- Tracker ---


def test_toggle_adds_then_removes() -> None:
    tracker = Tracker()
    tracker.toggle("Power")
    assert tracker.active == {"Power"}
    tracker.toggle("Power")
    assert tracker.active == set()


def test_undo_reverts_toggles_and_reset() -> None:
    tracker = Tracker(["Power"])
    tracker.toggle("Death")
    tracker.reset()
    assert tracker.active == set()
    tracker.undo()
    assert tracker.active == {"Power", "Death"}
    tracker.undo()
    assert tracker.active == {"Power"}
    assert not tracker.can_undo
    tracker.undo()
    assert tracker.active == {"Power"}


def test_resetting_an_empty_map_adds_no_undo_step() -> None:
    tracker = Tracker()
    tracker.reset()
    assert not tracker.can_undo


# --- Recommendations ---


def test_recommends_highest_tier_then_priority(catalog: Catalog) -> None:
    picks = recommend(catalog, set())
    assert [pick.rune.name for pick in picks] == ["Opulent", "Power", "Death"]
    assert picks[0].reason == "SS tier: Increases monster rarity"


def test_never_recommends_active_runes(catalog: Catalog) -> None:
    picks = recommend(catalog, {"Opulent", "Death"})
    assert [pick.rune.name for pick in picks] == ["Power", "Bond", "Time"]
    assert recommend(catalog, catalog.names) == []


def test_recommends_b_before_c_once_core_is_done() -> None:
    catalog = parse_catalog({"runes": [rune("Low", "C"), rune("Mid", "B"), rune("Core", "A")]})
    assert [pick.rune.name for pick in recommend(catalog, {"Core"})] == ["Mid", "Low"]


def test_progress_counts_only_core_runes() -> None:
    catalog = parse_catalog({"runes": [rune("One", "SS"), rune("Two", "A"), rune("Extra", "B")]})
    assert str(core_progress(catalog, {"One", "Extra"})) == "1/2"
    assert not Tier.B.is_core


def test_core_does_not_import_a_ui_library() -> None:
    code = (
        "import sys, rune_tracker.core.recommend, rune_tracker.core.tracker;"
        "sys.exit(any(name.startswith('PySide6') for name in sys.modules))"
    )
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
