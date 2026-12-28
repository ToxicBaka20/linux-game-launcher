"""Dialog for scanning a directory and importing discovered local games."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from ..models import Game, RunnerType
from ..scanner import DiscoveredGame, scan_directory


class ScanDialog(QDialog):
    """Allows the user to scan a folder and batch-import games."""

    def __init__(self, existing_executables: set[str], parent=None) -> None:
        super().__init__(parent)
        self.existing_executables = {str(Path(p)) for p in existing_executables}
        self._discovered: list[DiscoveredGame] = []
        self.setWindowTitle("Scan Folder for Games")
        self.setMinimumSize(560, 400)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        dir_row = QHBoxLayout()
        self.dir_edit = QLineEdit()
        self.dir_edit.setPlaceholderText("Select a folder containing game subfolders...")
        dir_row.addWidget(self.dir_edit, 1)

        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse)
        dir_row.addWidget(browse_btn)

        scan_btn = QPushButton("Scan")
        scan_btn.setObjectName("PrimaryButton")
        scan_btn.clicked.connect(self._run_scan)
        dir_row.addWidget(scan_btn)
        layout.addLayout(dir_row)

        self.status_label = QLabel("Pick a directory and click Scan.")
        self.status_label.setObjectName("MutedLabel")
        layout.addWidget(self.status_label)

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Import Selected")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Games Directory")
        if folder:
            self.dir_edit.setText(folder)
            self._run_scan()

    def _run_scan(self) -> None:
        folder = self.dir_edit.text().strip()
        if not folder or not Path(folder).is_dir():
            self.status_label.setText("Please select a valid directory.")
            return

        results = scan_directory(Path(folder), max_depth=2)
        self._discovered = [
            g for g in results if str(Path(g.executable)) not in self.existing_executables
        ]
        self.list_widget.clear()

        for idx, item_data in enumerate(self._discovered):
            runner_label = RunnerType(item_data.runner).label
            text = f"{item_data.title}  [{runner_label}]\n  {item_data.executable}"
            list_item = QListWidgetItem(text)
            list_item.setFlags(list_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            list_item.setCheckState(Qt.CheckState.Checked)
            list_item.setData(Qt.ItemDataRole.UserRole, idx)
            self.list_widget.addItem(list_item)

        skipped = len(results) - len(self._discovered)
        msg = f"Found {len(self._discovered)} new game(s)"
        if skipped:
            msg += f" ({skipped} already in library)"
        self.status_label.setText(msg + ".")

    def selected_games(self) -> list[Game]:
        """Return Game objects for all checked items."""
        games: list[Game] = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                idx = item.data(Qt.ItemDataRole.UserRole)
                d = self._discovered[idx]
                games.append(
                    Game(
                        title=d.title,
                        executable=d.executable,
                        working_dir=d.working_dir,
                        runner=d.runner,
                        cover_image=d.cover_image,
                    )
                )
        return games
