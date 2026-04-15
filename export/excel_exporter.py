"""Writes MissionRows to a styled .xlsx file.

Deliberately isolated from everything else — if we ever want CSV or JSON
export too, it's a new class implementing the same shape, not a fork of
this one.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from domain.models import MissionRow


class ExcelExporter:
    """Render a list of MissionRow into a polished .xlsx workbook."""

    HEADERS = ("Celestial Body", "Name", "Objectives")
    COLUMN_WIDTHS = (20, 25, 50)
    SHEET_TITLE = "Tourist Missions"

    # Bank-style dark-blue header row for readability.
    _HEADER_FILL_HEX = "305496"
    _HEADER_FONT = Font(name="Arial", bold=True, color="FFFFFF")
    _BODY_FONT = Font(name="Arial")

    def export(self, rows: Iterable[MissionRow], path: str | Path) -> None:
        """Write `rows` to an .xlsx file at `path`. Overwrites existing files."""
        rows = list(rows)  # allow a generator to be passed in
        wb = Workbook()
        ws = wb.active
        ws.title = self.SHEET_TITLE

        self._write_header(ws)
        self._write_body(ws, rows)
        self._apply_layout(ws, len(rows))

        wb.save(str(path))

    def _write_header(self, ws) -> None:
        fill = PatternFill("solid", start_color=self._HEADER_FILL_HEX)
        for col_idx, header in enumerate(self.HEADERS, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = self._HEADER_FONT
            cell.fill = fill
            cell.alignment = Alignment(horizontal="left", vertical="center")

    def _write_body(self, ws, rows) -> None:
        for row_idx, mission in enumerate(rows, start=2):
            for col_idx, value in enumerate(mission.as_tuple(), start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.font = self._BODY_FONT

    def _apply_layout(self, ws, row_count: int) -> None:
        for col_idx, width in enumerate(self.COLUMN_WIDTHS, start=1):
            ws.column_dimensions[get_column_letter(col_idx)].width = width

        # Freeze the header row and enable auto-filter so the user can
        # sort/filter directly in Excel without extra setup.
        ws.freeze_panes = "A2"
        if row_count > 0:
            ws.auto_filter.ref = f"A1:C{row_count + 1}"
