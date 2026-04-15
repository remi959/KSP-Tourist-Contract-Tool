"""Reads a KSP .sfs save file and yields raw CONTRACT blocks as strings.

This layer knows nothing about tourism — it just understands the *shape* of
the SFS format (brace-delimited blocks with tab indentation) well enough to
extract top-level CONTRACT { ... } regions. That makes it reusable if we
ever want to parse other contract types, and lets us unit-test brace
matching without dragging tourism logic in.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterator, List


class SfsReader:
    """Extract CONTRACT blocks from an SFS file.

    The SFS format is not quite JSON: it uses `key = value` on their own lines
    and block names that sit on the line above their opening `{`. Walking
    line-by-line and tracking brace depth is the most robust approach — a
    regex can't reliably match nested braces.
    """

    # Block name we're hunting for. Note: CONTRACT_FINISHED is deliberately
    # excluded — the app only cares about active/offered contracts.
    TARGET_BLOCK_NAME = "CONTRACT"

    def read_blocks(self, path: str | Path) -> List[str]:
        """Return each CONTRACT block in the file as a complete string."""
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        return list(self._iter_blocks(text))

    def _iter_blocks(self, text: str) -> Iterator[str]:
        """Walk the file once, yielding full block text for each CONTRACT."""
        lines = text.splitlines()
        i = 0
        n = len(lines)
        while i < n:
            # Block headers sit on their own line (modulo whitespace), with
            # the opening brace on the next line. Matching both guards us
            # against finding "CONTRACT" inside a value.
            if lines[i].strip() == self.TARGET_BLOCK_NAME and \
               i + 1 < n and lines[i + 1].strip() == "{":
                end = self._find_matching_brace(lines, i + 1)
                yield "\n".join(lines[i:end + 1])
                i = end + 1
            else:
                i += 1

    @staticmethod
    def _find_matching_brace(lines: List[str], open_idx: int) -> int:
        """Given the line index of an opening `{`, return the index of the
        matching `}`. Depth-counted so nested PARAM { ... } blocks don't
        confuse us.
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
        # Malformed file — no matching brace. Return last line so we don't
        # loop forever; the extractor will simply find nothing useful.
        return len(lines) - 1
