"""Adapts a List[MissionRow] to Qt's model/view protocol.

QTableView doesn't read lists directly — it asks a model how many rows and
columns there are and for the value of each cell. This class implements
that interface while keeping MissionRow itself free of Qt dependencies.
"""
from __future__ import annotations

from typing import List

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from domain.models import MissionRow


class MissionTableModel(QAbstractTableModel):
    """Read-only table model over a list of MissionRow."""

    HEADERS = ("Celestial Body", "Name", "Objectives")

    def __init__(self, rows: List[MissionRow] | None = None) -> None:
        super().__init__()
        self._rows: List[MissionRow] = list(rows) if rows else []

    # --- public mutation API -------------------------------------------------

    def set_rows(self, rows: List[MissionRow]) -> None:
        """Replace the entire dataset. `beginResetModel`/`endResetModel` tells
        the attached view to refresh all cells without us tracking diffs."""
        self.beginResetModel()
        self._rows = list(rows)
        self.endResetModel()

    def rows(self) -> List[MissionRow]:
        """Accessor used by the export handler."""
        return list(self._rows)

    # --- Qt model protocol ---------------------------------------------------

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        # Qt's convention: a valid parent means "this is a tree child count",
        # which we don't support — always return 0 there.
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.HEADERS)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid() or role != Qt.DisplayRole:
            return None
        row = self._rows[index.row()]
        return row.as_tuple()[index.column()]

    def headerData(self, section: int, orientation: Qt.Orientation,
                   role: int = Qt.DisplayRole):
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return self.HEADERS[section]
        # Vertical header: show 1-based row numbers.
        return section + 1
