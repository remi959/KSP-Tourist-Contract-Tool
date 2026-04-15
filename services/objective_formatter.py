"""Turns a set of raw KSP target-type verbs into a readable phrase.

Split into its own class so we can tweak wording (or translate it) without
touching any parsing or aggregation code.
"""
from __future__ import annotations

from typing import Iterable, List


class ObjectiveFormatter:
    """Render objectives like {'Flyby', 'Orbit'} as 'Fly by and orbit'."""

    # Natural mission-planning progression. Items outside this list get
    # appended alphabetically so an unknown verb still renders deterministically.
    _ORDER: List[str] = ["Flyby", "Suborbit", "Orbit", "Flight", "Land", "Return"]

    _LABELS = {
        "Flyby": "fly by",
        "Suborbit": "suborbit",
        "Orbit": "orbit",
        "Flight": "flight",
        "Land": "land on",
        "Return": "return from",
    }

    def format(self, target_types: Iterable[str]) -> str:
        types = set(target_types)
        ordered = [t for t in self._ORDER if t in types]
        extras = sorted(t for t in types if t not in self._ORDER)
        ordered.extend(extras)

        labels = [self._LABELS.get(t, t.lower()) for t in ordered]

        if not labels:
            return ""
        if len(labels) == 1:
            return labels[0].capitalize()
        if len(labels) == 2:
            return f"{labels[0]} and {labels[1]}".capitalize()
        # Oxford-comma join for 3+ items.
        return f"{', '.join(labels[:-1])}, and {labels[-1]}".capitalize()
