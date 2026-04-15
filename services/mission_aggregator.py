"""Groups raw TouristObjective records into user-facing MissionRow rows.

One tourist who wants to flyby AND orbit Ike produces two TouristObjective
records but only one MissionRow — that's the collapse this class performs.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, Iterable, List, Set, Tuple

from domain.body_catalog import BodyCatalog
from domain.models import MissionRow, TouristObjective
from services.objective_formatter import ObjectiveFormatter


class MissionAggregator:
    """Group objectives by (kerbal, body_id) and render them as MissionRows.

    Dependencies are injected so tests can substitute a trivial formatter or
    catalog, and so a modded-body catalog can be swapped in at runtime.
    """

    def __init__(
        self,
        body_catalog: BodyCatalog,
        formatter: ObjectiveFormatter,
    ) -> None:
        self._bodies = body_catalog
        self._formatter = formatter

    def aggregate(
        self, objectives: Iterable[TouristObjective]
    ) -> List[MissionRow]:
        # Materialize the input once — the caller may pass a generator and
        # we need to traverse it twice (group, then sort-key lookup).
        obj_list = list(objectives)

        # Key is (kerbal, body_id); value is the set of target-type verbs
        # collected for that pair. A set naturally deduplicates if the save
        # file ever repeats an objective.
        grouped: Dict[Tuple[str, int], Set[str]] = defaultdict(set)
        # Track completion: a (kerbal, body_id) row is completed only when
        # *every* objective for that pair is completed.
        completed_flags: Dict[Tuple[str, int], bool] = {}
        for obj in obj_list:
            key = (obj.kerbal, obj.body_id)
            grouped[key].add(obj.target_type)
            if key not in completed_flags:
                completed_flags[key] = obj.completed
            else:
                completed_flags[key] = completed_flags[key] and obj.completed

        # Build (row, body_id) pairs so we can sort by numeric body ID
        # (Kerbol, Kerbin, Mun, ...) rather than alphabetically. Kerbal
        # names are shortened to the first token here ("Valentina Kerman"
        # → "Valentina") since the "Kerman" surname is the same on every
        # tourist and just adds visual noise. The full name remains intact
        # in TouristObjective in case another consumer ever needs it.
        rows_with_ids: List[Tuple[MissionRow, int]] = [
            (
                MissionRow(
                    celestial_body=self._bodies.name_for(body_id),
                    name=kerbal.split()[0] if kerbal.split() else kerbal,
                    objectives=self._formatter.format(types),
                    completed=completed_flags.get((kerbal, body_id), False),
                ),
                body_id,
            )
            for (kerbal, body_id), types in grouped.items()
        ]
        rows_with_ids.sort(key=lambda pair: (pair[1], pair[0].name))
        return [row for row, _ in rows_with_ids]
