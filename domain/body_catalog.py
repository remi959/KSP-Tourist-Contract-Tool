"""Maps KSP numeric body indices to display names.

The save file stores `targetBody = 6` rather than `targetBody = Duna`, so we
need a lookup. Stock KSP uses a fixed FlightGlobals order; modded saves may
add bodies beyond that, which is why this is a class rather than a module
constant — you can construct one with an extended mapping for a modded save
without editing the class itself (Open/Closed Principle).
"""
from __future__ import annotations

from typing import Dict, Mapping


# Stock KSP body indices. Empirically verified against this save file:
# contract preposition "around Duna" correlates with targetBody = 6.
STOCK_BODIES: Mapping[int, str] = {
    0: "Kerbol (Sun)",
    1: "Kerbin",
    2: "Mun",
    3: "Minmus",
    4: "Moho",
    5: "Eve",
    6: "Duna",
    7: "Ike",
    8: "Jool",
    9: "Laythe",
    10: "Vall",
    11: "Tylo",
    12: "Bop",
    13: "Pol",
    14: "Gilly",
    15: "Dres",
    16: "Eeloo",
}


class BodyCatalog:
    """Look up a display name for a body ID.

    Unknown IDs (e.g. from mod planet packs) fall back to "Body N" rather than
    raising, so one rogue ID can't crash a whole parse.
    """

    def __init__(self, mapping: Mapping[int, str] = STOCK_BODIES) -> None:
        # Copy into a plain dict so callers can't mutate our data via the
        # original mapping reference.
        self._mapping: Dict[int, str] = dict(mapping)

    def name_for(self, body_id: int) -> str:
        return self._mapping.get(body_id, f"Body {body_id}")

    def sort_key(self, body_id: int) -> int:
        """Used by the aggregator to produce a natural Sun-outward order."""
        return body_id
