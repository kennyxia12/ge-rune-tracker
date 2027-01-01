"""Which runes are propagating on the current map."""

from collections.abc import Iterable


class Tracker:
    """The set of propagating rune names, with undo.

    Runes do not stack, so this is a set rather than a count. Every change saves the
    previous set, which makes undo work the same way for toggles and resets.
    """

    def __init__(self, active: Iterable[str] = ()) -> None:
        self._active = frozenset(active)
        self._history: list[frozenset[str]] = []

    @property
    def active(self) -> frozenset[str]:
        return self._active

    @property
    def can_undo(self) -> bool:
        return bool(self._history)

    def toggle(self, name: str) -> None:
        """Mark a rune as propagating, or remove it if it already is."""
        self._change_to(self._active ^ {name})

    def reset(self) -> None:
        """Start a new map. Can be undone, in case of a misclick."""
        if self._active:
            self._change_to(frozenset())

    def undo(self) -> None:
        """Revert the last change. Does nothing if there is none."""
        if self._history:
            self._active = self._history.pop()

    def _change_to(self, active: frozenset[str]) -> None:
        self._history.append(self._active)
        self._active = active
