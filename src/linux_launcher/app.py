"""Application bootstrap for the Linux Game Launcher."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .storage import LibraryStorage
from .ui.main_window import MainWindow
from .ui.theme import DARK_THEME_QSS


def main() -> int:
    """Run the PySide6 Linux Game Launcher application."""
    app = QApplication(sys.argv)
    app.setApplicationName("Linux Game Launcher")
    app.setStyleSheet(DARK_THEME_QSS)

    storage = LibraryStorage()
    window = MainWindow(storage=storage)
    window.show()
    return app.exec()
