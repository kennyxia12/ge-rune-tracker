"""Files kept between runs.

- settings.json holds the user's choices. It changes only when they save the settings.
- state.json holds the current map and window position. It changes on every click.
"""

import json
import logging
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

DEFAULT_HOTKEY = "Ctrl+R"

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Settings:
    hotkey: str = DEFAULT_HOTKEY
    hotkey_only_in_game: bool = True
    show_extra_tiers: bool = True
    show_recommendations: bool = True
    show_tips: bool = True


@dataclass(frozen=True)
class SavedState:
    active: tuple[str, ...] = ()
    position: tuple[int, int] | None = None
    collapsed: bool = False


def app_dir() -> Path:
    """The per-user folder for this app, created if needed."""
    path = Path(os.environ.get("APPDATA", Path.home())) / "RuneTracker"
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_state(path: Path) -> SavedState:
    """Read the saved state. A missing or damaged file gives a fresh state."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        position = data["position"]
        return SavedState(
            active=tuple(str(name) for name in data["active"]),
            position=None if position is None else (int(position[0]), int(position[1])),
            collapsed=bool(data["collapsed"]),
        )
    except FileNotFoundError:
        return SavedState()
    except (OSError, ValueError, TypeError, LookupError) as error:
        log.warning("Ignoring unreadable %s: %s", path, error)
        return SavedState()


def save_state(path: Path, state: SavedState) -> None:
    try:
        _write_json(path, asdict(state))
    except OSError as error:  # Losing one save is better than crashing mid-map.
        log.warning("Could not save %s: %s", path, error)


def load_settings(path: Path) -> Settings:
    """Read the settings. Anything missing gets its default.

    Raises OSError or ValueError if the file exists but can't be used.
    """
    if not path.exists():
        return Settings()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")

    defaults = asdict(Settings())
    chosen = {name: data.get(name, default) for name, default in defaults.items()}
    for name, default in defaults.items():
        if type(chosen[name]) is not type(default):
            raise ValueError(f"{name} in {path} must look like {json.dumps(default)}")
    return Settings(**chosen)


def save_settings(path: Path, settings: Settings) -> None:
    """Raises OSError on failure, because the user asked for this save and should know."""
    _write_json(path, asdict(settings))


def _write_json(path: Path, data: dict[str, Any]) -> None:
    """Write to a temporary file, then swap it in, so a crash can't leave half a file."""
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temporary.replace(path)
