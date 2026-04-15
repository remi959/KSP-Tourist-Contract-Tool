"""A labelled area that accepts either a file drop or a click-to-browse.

Responsibility is exactly: "tell the rest of the app when a file has been
chosen." It emits a single `file_selected` signal carrying the absolute path.
Everything else — parsing, display, error handling — happens elsewhere.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QFileDialog, QLabel, QVBoxLayout, QWidget


class DropZone(QWidget):
    """File picker + drag-and-drop target, styled as a dashed box."""

    # Declaring the signal at class level is Qt's required pattern; the
    # instance signal is auto-created per widget.
    file_selected = Signal(str)

    _IDLE_TEXT = (
        "Drop a KSP .sfs save file here\n"
        "— or click to browse —"
    )
    _BUSY_TEXT = "Parsing…"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        # Enabling drops at the widget level means dragEnter/drop events will
        # actually fire — otherwise Qt rejects drops by default.
        self.setAcceptDrops(True)
        self.setMinimumHeight(140)

        self._label = QLabel(self._IDLE_TEXT, self)
        self._label.setAlignment(Qt.AlignCenter)
        self._label.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(self._label)

        # A dashed border is the universal visual cue for a drop target.
        # We restyle this on drag-enter/leave to give hover feedback.
        self._apply_style(hover=False)

    # --- public API used by MainWindow --------------------------------------

    def show_busy(self, busy: bool) -> None:
        """Called by the host window around a parse so the user sees progress."""
        self._label.setText(self._BUSY_TEXT if busy else self._IDLE_TEXT)

    def set_status(self, text: str) -> None:
        """Replace the zone's label text (e.g. with the loaded filename)."""
        self._label.setText(text)

    # --- click-to-browse -----------------------------------------------------

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            path, _ = QFileDialog.getOpenFileName(
                self,
                "Select a KSP save file",
                "",
                "KSP save files (*.sfs);;All files (*)",
            )
            if path:
                self.file_selected.emit(path)
        super().mousePressEvent(event)

    # --- drag-and-drop -------------------------------------------------------

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        # Only accept drops that carry file URLs (hasUrls), and only if at
        # least one looks like a save file. Without acceptProposedAction()
        # the drop event will never fire.
        if event.mimeData().hasUrls() and self._has_sfs(event.mimeData().urls()):
            self._apply_style(hover=True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event) -> None:
        self._apply_style(hover=False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self._apply_style(hover=False)
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            if path.suffix.lower() == ".sfs":
                self.file_selected.emit(str(path))
                event.acceptProposedAction()
                return
        event.ignore()

    # --- helpers -------------------------------------------------------------

    @staticmethod
    def _has_sfs(urls) -> bool:
        return any(Path(u.toLocalFile()).suffix.lower() == ".sfs" for u in urls)

    def _apply_style(self, *, hover: bool) -> None:
        # Qt Style Sheets: simpler than a custom paintEvent and good enough
        # for a single-purpose widget.
        border_color = "#3A7BD5" if hover else "#888"
        bg_color = "#EAF2FB" if hover else "#F5F5F5"
        self.setStyleSheet(
            f"""
            DropZone {{
                border: 2px dashed {border_color};
                border-radius: 10px;
                background-color: {bg_color};
            }}
            QLabel {{
                color: #333;
                font-size: 14px;
                background: transparent;
                border: none;
            }}
            """
        )
