"""Main application window for the Linux Game Launcher."""

from __future__ import annotations

from dataclasses import dataclass
import subprocess
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from ..desktop_entry import export_desktop_entry
from ..models import Game, RunnerType, utc_now_iso
from ..runner import LaunchError, launch_game_process
from ..storage import LibraryStorage
from .game_card import GameCard
from .game_dialog import GameDialog
from .scan_dialog import ScanDialog


@dataclass
class RunningSession:
    """Tracks an active child game process for playtime accounting."""

    game_id: str
    process: subprocess.Popen
    started_monotonic: float


class MainWindow(QMainWindow):
    """Primary launcher window with sidebar filters, search, and game grid."""

    def __init__(self, storage: LibraryStorage | None = None) -> None:
        super().__init__()
        self.storage = storage or LibraryStorage()
        self.games: list[Game] = self.storage.load_games()
        self.active_filter = "all"
        self.running_sessions: dict[str, RunningSession] = {}

        self.setWindowTitle("Linux Game Launcher")
        self.resize(1100, 700)
        self._build_ui()
        self._refresh_grid()

        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(1000)
        self._poll_timer.timeout.connect(self._poll_running_games)
        self._poll_timer.start()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(210)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 16, 14, 16)
        side_layout.setSpacing(6)

        title = QLabel("Linux Launcher")
        title.setObjectName("AppTitle")
        side_layout.addWidget(title)

        sub = QLabel("Local & Proton Library")
        sub.setObjectName("MutedLabel")
        side_layout.addWidget(sub)
        side_layout.addSpacing(14)

        self.nav_buttons: dict[str, QPushButton] = {}
        nav_items = [
            ("all", "All Games"),
            ("favorites", "Favorites"),
            ("windows", "Proton / Wine"),
            ("native", "Native Linux"),
        ]
        for key, label in nav_items:
            btn = QPushButton(label)
            btn.setObjectName("SidebarNav")
            btn.setProperty("active", key == self.active_filter)
            btn.clicked.connect(lambda _checked=False, k=key: self._set_filter(k))
            side_layout.addWidget(btn)
            self.nav_buttons[key] = btn

        side_layout.addStretch(1)
        self.count_label = QLabel()
        self.count_label.setObjectName("MutedLabel")
        side_layout.addWidget(self.count_label)
        root.addWidget(sidebar)

        # Main content area
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(18, 16, 18, 12)
        content_layout.setSpacing(14)

        # Top toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search games...")
        self.search_edit.textChanged.connect(self._refresh_grid)
        toolbar.addWidget(self.search_edit, 1)

        scan_btn = QPushButton("Scan Folder")
        scan_btn.clicked.connect(self._on_scan_folder)
        toolbar.addWidget(scan_btn)

        add_btn = QPushButton("+ Add Game")
        add_btn.setObjectName("PrimaryButton")
        add_btn.clicked.connect(self._on_add_game)
        toolbar.addWidget(add_btn)

        content_layout.addLayout(toolbar)

        # Scrollable grid
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.grid_layout.setSpacing(14)
        self.scroll_area.setWidget(self.grid_container)
        content_layout.addWidget(self.scroll_area, 1)

        root.addWidget(content, 1)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self._update_status()

    def _set_filter(self, filter_key: str) -> None:
        self.active_filter = filter_key
        for key, btn in self.nav_buttons.items():
            btn.setProperty("active", key == filter_key)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self._refresh_grid()

    def _filtered_games(self) -> list[Game]:
        query = self.search_edit.text().strip().lower()
        result: list[Game] = []
        for g in self.games:
            if query and query not in g.title.lower():
                continue
            if self.active_filter == "favorites" and not g.favorite:
                continue
            if self.active_filter == "windows" and g.runner_enum() not in (
                RunnerType.UMU_PROTON,
                RunnerType.WINE,
            ):
                continue
            if self.active_filter == "native" and g.runner_enum() != RunnerType.NATIVE:
                continue
            result.append(g)
        return sorted(result, key=lambda x: (not x.favorite, x.title.lower()))

    def _refresh_grid(self) -> None:
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        filtered = self._filtered_games()
        self.count_label.setText(f"{len(self.games)} game(s) in library")

        if not filtered:
            empty = QLabel("No games match this view.\nClick '+ Add Game' or 'Scan Folder' to get started.")
            empty.setObjectName("MutedLabel")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.grid_layout.addWidget(empty, 0, 0)
            return

        avail_width = max(480, self.scroll_area.viewport().width())
        cols = max(1, avail_width // (GameCard.CARD_WIDTH + 16))

        for idx, game in enumerate(filtered):
            card = GameCard(game, is_running=game.id in self.running_sessions)
            card.play_requested.connect(self._on_play_game)
            card.stop_requested.connect(self._on_stop_game)
            card.edit_requested.connect(self._on_edit_game)
            card.delete_requested.connect(self._on_delete_game)
            card.favorite_toggled.connect(self._on_toggle_favorite)
            card.export_desktop_requested.connect(self._on_export_desktop)
            row, col = divmod(idx, cols)
            self.grid_layout.addWidget(card, row, col)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._refresh_grid()

    def _find_game(self, game_id: str) -> Game | None:
        return next((g for g in self.games if g.id == game_id), None)

    def _save_and_refresh(self) -> None:
        self.storage.save_games(self.games)
        self._refresh_grid()
        self._update_status()

    def _on_add_game(self) -> None:
        dlg = GameDialog(self.storage, parent=self)
        if dlg.exec():
            self.games.append(dlg.build_game())
            self._save_and_refresh()

    def _on_scan_folder(self) -> None:
        existing = {g.executable for g in self.games}
        dlg = ScanDialog(existing_executables=existing, parent=self)
        if dlg.exec():
            imported = dlg.selected_games()
            if imported:
                self.games.extend(imported)
                self._save_and_refresh()
                self.status_bar.showMessage(f"Imported {len(imported)} game(s).", 4000)

    def _on_edit_game(self, game_id: str) -> None:
        game = self._find_game(game_id)
        if game is None:
            return
        dlg = GameDialog(self.storage, game=game, parent=self)
        if dlg.exec():
            updated = dlg.build_game()
            self.games = [updated if g.id == game_id else g for g in self.games]
            self._save_and_refresh()

    def _on_delete_game(self, game_id: str) -> None:
        game = self._find_game(game_id)
        if game is None:
            return
        reply = QMessageBox.question(
            self,
            "Remove Game",
            f"Remove '{game.title}' from your library?\n(Game files on disk will not be deleted.)",
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.games = [g for g in self.games if g.id != game_id]
            self._save_and_refresh()

    def _on_toggle_favorite(self, game_id: str) -> None:
        game = self._find_game(game_id)
        if game is None:
            return
        game.favorite = not game.favorite
        self._save_and_refresh()

    def _on_export_desktop(self, game_id: str) -> None:
        game = self._find_game(game_id)
        if game is None:
            return
        try:
            out_path = export_desktop_entry(game, storage=self.storage)
            QMessageBox.information(
                self,
                "Shortcut Exported",
                f"Created .desktop shortcut:\n{out_path}",
            )
        except OSError as exc:
            QMessageBox.critical(self, "Export Failed", str(exc))

    def _on_play_game(self, game_id: str) -> None:
        if game_id in self.running_sessions:
            return
        game = self._find_game(game_id)
        if game is None:
            return
        try:
            proc, started, _spec = launch_game_process(game, storage=self.storage)
        except LaunchError as exc:
            QMessageBox.warning(self, "Cannot Launch Game", str(exc))
            return
        except OSError as exc:
            QMessageBox.critical(self, "Launch Error", str(exc))
            return

        game.last_played = utc_now_iso()
        self.running_sessions[game_id] = RunningSession(
            game_id=game_id,
            process=proc,
            started_monotonic=started,
        )
        self._save_and_refresh()

    def _on_stop_game(self, game_id: str) -> None:
        session = self.running_sessions.get(game_id)
        if session is None:
            return
        session.process.terminate()

    def _poll_running_games(self) -> None:
        finished_ids: list[str] = []
        for game_id, session in self.running_sessions.items():
            if session.process.poll() is not None:
                elapsed = max(0, int(time.monotonic() - session.started_monotonic))
                game = self._find_game(game_id)
                if game is not None:
                    game.playtime_seconds += elapsed
                finished_ids.append(game_id)

        if finished_ids:
            for gid in finished_ids:
                self.running_sessions.pop(gid, None)
            self._save_and_refresh()

    def _update_status(self) -> None:
        if self.running_sessions:
            names = [
                g.title
                for gid in self.running_sessions
                if (g := self._find_game(gid)) is not None
            ]
            self.status_bar.showMessage("Running: " + ", ".join(names))
        else:
            self.status_bar.showMessage("Ready")
