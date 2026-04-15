"""Core domain types used throughout the application.

These are plain, immutable dataclasses. They carry data between layers and
have no behaviour of their own — behaviour lives in service classes so the
data can be trivially compared, hashed, and unit-tested.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class TouristObjective:
    """A single thing a tourist wants to do at one celestial body.

    This is the atomic unit extracted from the save file. One tourist can
    generate many TouristObjective rows (e.g. flyby + orbit of Ike), and
    they are later grouped into MissionRows by the MissionAggregator.

    Attributes:
        kerbal:       In-game name, e.g. "Virmon Kerman".
        body_id:      KSP FlightGlobals index of the target body.
        target_type:  Raw KSP verb — "Flyby", "Orbit", "Land", etc.
        completed:    True when the KSP save marks this destination as
                      already satisfied (``enabled = False`` in the PARAM).
    """
    kerbal: str
    body_id: int
    target_type: str
    completed: bool = False


@dataclass(frozen=True)
class MissionRow:
    """One row of the final output table — one tourist at one body, with all
    objectives at that body collapsed into a single human phrase.

    Example: ("Ike", "Virmon Kerman", "Fly by and orbit").

    Attributes:
        completed:  True when every objective for this (tourist, body) pair
                    has already been satisfied in the save file.
    """
    celestial_body: str
    name: str
    objectives: str
    completed: bool = False

    def as_tuple(self) -> Tuple[str, str, str]:
        """Convenience for Qt models and the Excel exporter."""
        return (self.celestial_body, self.name, self.objectives)
