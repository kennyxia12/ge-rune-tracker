"""Rune definitions, loaded from JSON and validated."""

import json
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import Any

COLORS = ("gold", "purple", "blue")


class Tier(IntEnum):
    """Rune tiers, best first, so sorting ascending puts the best tier first."""

    SS = 0
    S = 1
    A = 2
    B = 3
    C = 4

    @property
    def is_core(self) -> bool:
        return self <= Tier.A


class CatalogError(ValueError):
    """The rune file is missing, malformed or inconsistent."""


@dataclass(frozen=True)
class Rune:
    name: str
    tier: Tier
    color: str
    effect: str
    notes: str
    verified: bool


@dataclass(frozen=True)
class Catalog:
    """All known runes, sorted best pick first, plus the strategy tips."""

    runes: tuple[Rune, ...]
    tips: tuple[str, ...]

    def in_tier(self, tier: Tier) -> tuple[Rune, ...]:
        return tuple(rune for rune in self.runes if rune.tier is tier)

    @property
    def names(self) -> frozenset[str]:
        return frozenset(rune.name for rune in self.runes)


def load_catalog(path: Path) -> Catalog:
    """Read the rune file. Raises CatalogError with a readable message if it is invalid."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CatalogError(f"Could not read {path}: {error}") from error
    return parse_catalog(data)


def parse_catalog(data: Any) -> Catalog:  # noqa: ANN401 - unvalidated JSON
    if not isinstance(data, dict) or not isinstance(data.get("runes"), list):
        raise CatalogError('The rune file needs a "runes" list')

    runes = [_parse_rune(entry) for entry in data["runes"]]
    by_name = {rune.name: rune for rune in runes}
    if len(by_name) != len(runes):
        raise CatalogError("Two runes have the same name")

    position = _parse_priority(data.get("priority", {}), by_name)
    # Runes missing from the priority list go last in their tier and tie with each
    # other. Python's sort is stable, so ties keep the order they have in the file.
    last = len(runes)
    runes.sort(key=lambda rune: (rune.tier, position.get(rune.name, last)))

    tips = data.get("tips", [])
    if not _is_string_list(tips):
        raise CatalogError('"tips" must be a list of strings')
    return Catalog(tuple(runes), tuple(tips))


def _parse_rune(entry: Any) -> Rune:  # noqa: ANN401 - unvalidated JSON
    if not isinstance(entry, dict) or not isinstance(entry.get("name"), str) or not entry["name"]:
        raise CatalogError(f"Every rune needs a name: {entry!r}")
    name = entry["name"]

    if entry.get("tier") not in Tier.__members__:
        raise CatalogError(f"{name}: tier must be one of {', '.join(Tier.__members__)}")
    if entry.get("color") not in COLORS:
        raise CatalogError(f"{name}: color must be one of {', '.join(COLORS)}")
    if not isinstance(entry.get("effect"), str):
        raise CatalogError(f"{name}: effect must be text")
    if not isinstance(entry.get("notes", ""), str):
        raise CatalogError(f"{name}: notes must be text")
    if not isinstance(entry.get("verified", False), bool):
        raise CatalogError(f"{name}: verified must be true or false")

    return Rune(
        name=name,
        tier=Tier[entry["tier"]],
        color=entry["color"],
        effect=entry["effect"],
        notes=entry.get("notes", ""),
        verified=entry.get("verified", False),
    )


def _parse_priority(priority: Any, by_name: dict[str, Rune]) -> dict[str, int]:  # noqa: ANN401
    """Map each listed rune to its position within its tier's priority list."""
    if not isinstance(priority, dict):
        raise CatalogError('"priority" must map tiers to lists of rune names')

    position: dict[str, int] = {}
    for tier_name, names in priority.items():
        if tier_name not in Tier.__members__ or not _is_string_list(names):
            raise CatalogError(f"priority {tier_name}: expected a tier and a list of rune names")
        for index, name in enumerate(names):
            # Catches typos and priority lists left stale after a rune changes tier.
            if name not in by_name or by_name[name].tier is not Tier[tier_name]:
                raise CatalogError(f"priority {tier_name}: {name} is not a {tier_name}-tier rune")
            position[name] = index
    return position


def _is_string_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)
