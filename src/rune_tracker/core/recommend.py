"""Which runes to look for next, and how complete the core set is."""

from collections.abc import Set
from dataclasses import dataclass

from rune_tracker.core.catalog import Catalog, Rune


@dataclass(frozen=True)
class Recommendation:
    rune: Rune
    reason: str


@dataclass(frozen=True)
class Progress:
    active: int
    total: int

    def __str__(self) -> str:
        return f"{self.active}/{self.total}"


def recommend(catalog: Catalog, active: Set[str], limit: int = 3) -> list[Recommendation]:
    """The best missing runes. The catalog is already sorted by tier, then priority."""
    missing = [rune for rune in catalog.runes if rune.name not in active]
    return [
        Recommendation(rune, f"{rune.tier.name} tier: {rune.effect}") for rune in missing[:limit]
    ]


def core_progress(catalog: Catalog, active: Set[str]) -> Progress:
    """How many of the core (SS, S and A tier) runes are active."""
    core = [rune for rune in catalog.runes if rune.tier.is_core]
    return Progress(sum(rune.name in active for rune in core), len(core))
