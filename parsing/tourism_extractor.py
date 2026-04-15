"""Extracts TouristObjective records from a single CONTRACT block.

The input is the text of one CONTRACT { ... } block. The extractor:

  1. Rejects it if `type` is not `TourismContract`.
  2. Walks every nested `PARAM { ... }` looking for leaf params whose first
     `name = ...` line is `KerbalDestinationParameter`.
  3. Records destinations marked `enabled = False` as completed
     (``TouristObjective.completed = True``) rather than skipping them, so
     callers can choose whether to display or hide them.
  4. Emits one TouristObjective per destination found.
"""
from __future__ import annotations

import re
from typing import Iterator, List

from domain.models import TouristObjective


class TourismExtractor:
    """Parse one CONTRACT block into TouristObjective rows."""

    # Compiled once at class level — these run against every PARAM body.
    _CONTRACT_TYPE_RE = re.compile(r"type\s*=\s*(\S+)")
    _FIRST_NAME_RE = re.compile(r"name\s*=\s*(\S+)")
    _ENABLED_RE = re.compile(r"enabled\s*=\s*(\S+)")
    _BODY_RE = re.compile(r"targetBody\s*=\s*(\d+)")
    _TYPE_RE = re.compile(r"targetType\s*=\s*(\S+)")
    _KERBAL_RE = re.compile(r"kerbalName\s*=\s*(.+)")

    TOURISM_TYPE = "TourismContract"
    LEAF_PARAM_NAME = "KerbalDestinationParameter"

    def extract(self, contract_block: str) -> List[TouristObjective]:
        """Return all active objectives in this contract.

        Non-tourism contracts return an empty list — this lets the caller
        blindly pass every CONTRACT block without pre-filtering.
        """
        type_match = self._CONTRACT_TYPE_RE.search(contract_block)
        if not type_match or type_match.group(1).strip() != self.TOURISM_TYPE:
            return []

        return list(self._iter_objectives(contract_block.splitlines()))

    def _iter_objectives(self, lines: List[str]) -> Iterator[TouristObjective]:
        """Walk nested PARAM blocks, yielding each leaf destination found.

        PARAMs nest: the outer KerbalTourParameter wraps several inner
        KerbalDestinationParameter blocks. We advance one line at a time when
        we see a non-leaf PARAM (so we descend into its children) and jump
        past the whole block when we've consumed a leaf (so we don't re-scan
        its contents).
        """
        n = len(lines)
        i = 0
        while i < n:
            if lines[i].strip() != "PARAM" or i + 1 >= n \
                    or lines[i + 1].strip() != "{":
                i += 1
                continue

            end = self._find_matching_brace(lines, i + 1)
            inner = "\n".join(lines[i + 1:end + 1])

            # The *first* `name = ...` inside the PARAM body identifies what
            # kind of PARAM this is. If it's the outer KerbalTourParameter,
            # we advance one line so the loop can still find the destination
            # PARAMs nested inside.
            first_name = self._FIRST_NAME_RE.search(inner)
            if not first_name or first_name.group(1) != self.LEAF_PARAM_NAME:
                i += 1
                continue

            # Leaf found. Decide whether to emit.
            objective = self._parse_destination(inner)
            if objective is not None:
                yield objective
            i = end + 1

    def _parse_destination(self, inner: str) -> TouristObjective | None:
        """Turn a KerbalDestinationParameter body into a TouristObjective.

        Returns None only for malformed entries (missing required fields).
        Destinations with ``enabled = False`` are returned with
        ``completed=True`` so callers can filter them as desired.
        """
        enabled = self._ENABLED_RE.search(inner)
        # `enabled = False` means "already satisfied" in KSP.
        # Absence of the field means still active (the KSP default).
        is_completed = (
            enabled is not None
            and enabled.group(1).strip().lower() == "false"
        )

        body = self._BODY_RE.search(inner)
        type_ = self._TYPE_RE.search(inner)
        kerbal = self._KERBAL_RE.search(inner)
        if not (body and type_ and kerbal):
            return None

        return TouristObjective(
            kerbal=kerbal.group(1).strip(),
            body_id=int(body.group(1)),
            target_type=type_.group(1).strip(),
            completed=is_completed,
        )

    @staticmethod
    def _find_matching_brace(lines: List[str], open_idx: int) -> int:
        """Same depth-counted brace walk as SfsReader, duplicated here to
        keep the two parsing layers independent (a refactor could pull this
        into a shared utility, but duplication is cheaper than coupling for
        a function this small).
        """
        depth = 0
        for j in range(open_idx, len(lines)):
            stripped = lines[j].strip()
            if stripped == "{":
                depth += 1
            elif stripped == "}":
                depth -= 1
                if depth == 0:
                    return j
        return len(lines) - 1
