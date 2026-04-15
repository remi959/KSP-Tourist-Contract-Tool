"""Application entry point.

This file's only job is to construct the dependency graph and start the Qt
event loop. No business logic lives here — if you need to change how
parsing works, change the service; if you need to change how the window
looks, change MainWindow.
"""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from export.excel_exporter import ExcelExporter
from services.mission_service import MissionService
from ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)

    # Construct collaborators here, then hand them to the window. This is
    # classic constructor injection: MainWindow doesn't `import` either of
    # these itself at instantiation time, so tests can pass fakes.
    service = MissionService.default()
    exporter = ExcelExporter()

    window = MainWindow(service=service, exporter=exporter)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
