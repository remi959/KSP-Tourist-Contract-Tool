"""High-level facade the UI talks to.

The UI should not know about readers, extractors, or aggregators — only that
"given a path, I get MissionRows back, or an exception." This class wires
the pipeline together and is the only seam the UI needs.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

from domain.body_catalog import BodyCatalog
from domain.models import MissionRow, TouristObjective
from parsing.sfs_reader import SfsReader
from parsing.tourism_extractor import TourismExtractor
from services.mission_aggregator import MissionAggregator
from services.objective_formatter import ObjectiveFormatter


@dataclass(frozen=True)
class ParseResult:
    """Bundle the rows with a bit of diagnostic info for the status bar."""
    rows: List[MissionRow]
    contract_count: int  # number of tourism contracts found in the file


class MissionService:
    """Orchestrates: file → CONTRACT blocks → objectives → grouped rows.

    Constructor-injected dependencies keep the pipeline configurable for
    tests without monkey-patching.
    """

    def __init__(
        self,
        reader: SfsReader,
        extractor: TourismExtractor,
        aggregator: MissionAggregator,
    ) -> None:
        self._reader = reader
        self._extractor = extractor
        self._aggregator = aggregator

    @classmethod
    def default(cls) -> "MissionService":
        """Convenience factory with the standard stock-KSP wiring. The app
        entry point calls this; tests can still use the explicit constructor
        with mocks."""
        return cls(
            reader=SfsReader(),
            extractor=TourismExtractor(),
            aggregator=MissionAggregator(
                body_catalog=BodyCatalog(),
                formatter=ObjectiveFormatter(),
            ),
        )

    def parse(self, path: str | Path) -> ParseResult:
        blocks = self._reader.read_blocks(path)

        # Flatten extraction across all blocks. Non-tourism contracts return
        # [] from the extractor, so they're silently skipped here.
        all_objectives: List[TouristObjective] = []
        tourism_contract_count = 0
        for block in blocks:
            objectives = self._extractor.extract(block)
            if objectives:
                tourism_contract_count += 1
                all_objectives.extend(objectives)

        rows = self._aggregator.aggregate(all_objectives)
        return ParseResult(rows=rows, contract_count=tourism_contract_count)
