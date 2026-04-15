"""Composes widgets and wires signals to the service/exporter.

This class should stay *thin*: it owns the layout and the event-handler
slots, but any real work (parsing, exporting) is delegated. If you find
yourself writing a loop or a regex here, it belongs in a service class.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QSortFilterProxyModel
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStatusBar,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from export.excel_exporter import ExcelExporter
from services.mission_service import MissionService
from ui.drop_zone import DropZone
from ui.mission_table_model import MissionTableModel


class MainWindow(QMainWindow):
    """Top-level window: drop zone, data table, export button, status bar."""

    WINDOW_TITLE = "KSP Tourist Mission Viewer"
    DEFAULT_EXPORT_NAME = "tourist_missions.xlsx"

    def __init__(
        self,
        service: MissionService,
        exporter: ExcelExporter,
    ) -> None:
        super().__init__()
        self._service = service
        self._exporter = exporter
        # All rows from the last parse, including completed ones.
        self._all_rows: list = []

        self.setWindowTitle(self.WINDOW_TITLE)
        self.resize(900, 600)

        self._build_ui()
        self._connect_signals()

    # --- layout --------------------------------------------------------------

    def _build_ui(self) -> None:
        self._drop_zone = DropZone(self)

        self._table_model = MissionTableModel()

        # Wrap the data model in a sort proxy. The proxy handles header-click
        # sorting generically (string-aware, case-insensitive) without the
        # source model needing to implement sort() itself — this keeps the
        # data layer free of presentation concerns.
        self._sort_proxy = QSortFilterProxyModel(self)
        self._sort_proxy.setSourceModel(self._table_model)
        self._sort_proxy.setSortCaseSensitivity(Qt.CaseInsensitive)

        self._table_view = QTableView(self)
        self._table_view.setModel(self._sort_proxy)
        self._table_view.setSortingEnabled(True)
        self._table_view.setAlternatingRowColors(True)
        self._table_view.verticalHeader().setDefaultSectionSize(22)
        # Stretch columns to fill the window; the last column absorbs extra
        # space so long objective phrases stay readable.
        header = self._table_view.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Stretch)

        self._hide_completed_checkbox = QCheckBox("Hide completed objectives", self)
        # Default: hide completed objectives (matches original behaviour).
        self._hide_completed_checkbox.setChecked(True)

        self._export_button = QPushButton("Export to Excel…", self)
        # Disabled until a successful parse has produced rows.
        self._export_button.setEnabled(False)

        button_row = QHBoxLayout()
        button_row.addWidget(self._hide_completed_checkbox)
        button_row.addStretch(1)
        button_row.addWidget(self._export_button)

        root = QVBoxLayout()
        root.addWidget(self._drop_zone)
        root.addWidget(self._table_view, stretch=1)
        root.addLayout(button_row)

        container = QWidget(self)
        container.setLayout(root)
        self.setCentralWidget(container)

        self._status = QStatusBar(self)
        self.setStatusBar(self._status)
        self._status.showMessage("Ready. Drop a .sfs file above to begin.")

    def _connect_signals(self) -> None:
        self._drop_zone.file_selected.connect(self._on_file_selected)
        self._export_button.clicked.connect(self._on_export_clicked)
        self._hide_completed_checkbox.stateChanged.connect(self._on_filter_changed)

    # --- slots ---------------------------------------------------------------

    def _on_file_selected(self, path: str) -> None:
        """Runs when the user drops or picks a file. Parses synchronously —
        save files are small enough (<5 MB) that a background thread would be
        overkill; the UI briefly shows a busy label during the parse."""
        self._drop_zone.show_busy(True)
        # Repaint so the user sees the "Parsing…" text before we block.
        self._drop_zone.repaint()

        try:
            result = self._service.parse(path)
        except Exception as exc:  # broad on purpose — any failure is UI-level
            self._drop_zone.show_busy(False)
            self._show_error(f"Could not parse that file:\n{exc}")
            return

        self._all_rows = result.rows
        self._apply_filter()

        filename = Path(path).name
        self._drop_zone.set_status(
            f"Loaded: {filename}\n(drop another file to replace)"
        )
        self._update_status(filename, result.contract_count)

    def _on_filter_changed(self) -> None:
        """Re-applies the completed/active filter when the checkbox changes."""
        self._apply_filter()
        # Rebuild status from the last filename, if any rows are loaded.
        # We don't cache the filename, so just update the count message.
        visible = self._table_model.rows()
        total = len(self._all_rows)
        hidden = total - len(visible)
        if hidden:
            self._status.showMessage(
                f"Showing {len(visible)} of {total} rows "
                f"({hidden} completed hidden)"
            )
        else:
            self._status.showMessage(f"Showing all {total} rows")

    def _apply_filter(self) -> None:
        """Push either all rows or only active rows into the table model."""
        if self._hide_completed_checkbox.isChecked():
            visible = [r for r in self._all_rows if not r.completed]
        else:
            visible = list(self._all_rows)
        self._table_model.set_rows(visible)
        self._export_button.setEnabled(bool(visible))

    def _update_status(self, filename: str, contract_count: int) -> None:
        visible = self._table_model.rows()
        total = len(self._all_rows)
        hidden = total - len(visible)
        if hidden:
            self._status.showMessage(
                f"{len(visible)} of {total} rows from {contract_count} "
                f"tourism contract(s) in {filename} "
                f"({hidden} completed hidden)"
            )
        else:
            self._status.showMessage(
                f"{total} rows from {contract_count} "
                f"tourism contract(s) in {filename}"
            )

    def _on_export_clicked(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export tourist missions",
            self.DEFAULT_EXPORT_NAME,
            "Excel workbook (*.xlsx)",
        )
        if not path:
            return
        # QFileDialog on some platforms omits the extension — enforce it so
        # the file opens in Excel without a warning.
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        try:
            self._exporter.export(self._table_model.rows(), path)
        except Exception as exc:
            self._show_error(f"Could not write the file:\n{exc}")
            return
        self._status.showMessage(f"Exported {len(self._table_model.rows())} "
                                 f"rows to {path}")

    def _show_error(self, message: str) -> None:
        # A modal is fine here — errors are rare and need the user's attention.
        QMessageBox.warning(self, "Error", message)
