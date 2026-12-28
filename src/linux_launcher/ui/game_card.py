"""Game card widget for the library grid."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QVBoxLayout,
)

from ..models import Game


class GameCard(QFrame):
    """Displays a single game with cover art, metadata, and launch controls."""

    play_requested = Signal(str)
    stop_requested = Signal(str)
    edit_requested = Signal(str)
    delete_requested = Signal(str)
    favorite_toggled = Signal(str)
    export_desktop_requested = Signal(str)

    CARD_WIDTH = 230
    COVER_HEIGHT = 140

    def __init__(self, game: Game, is_running: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.game = game
        self.is_running = is_running
        self.setObjectName("GameCard")
        self.setFixedWidth(self.CARD_WIDTH)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Cover image or placeholder
        cover_label = QLabel()
        cover_label.setFixedHeight(self.COVER_HEIGHT)
        cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cover_label.setStyleSheet(
            "background-color: #0d1117; border-radius: 6px; color: #58a6ff; font-size: 28px; font-weight: 700;"
        )

        cover_path = Path(self.game.cover_image) if self.game.cover_image else None
        if cover_path and cover_path.is_file():
            pixmap = QPixmap(str(cover_path))
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    self.CARD_WIDTH - 20,
                    self.COVER_HEIGHT,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
                cover_label.setPixmap(scaled)
            else:
                cover_label.setText(self._initials())
        else:
            cover_label.setText(self._initials())

        layout.addWidget(cover_label)

        # Title + favorite button
        title_row = QHBoxLayout()
        title_row.setSpacing(4)
        title_label = QLabel(self.game.title)
        title_label.setObjectName("CardTitle")
        title_label.setWordWrap(False)
        title_label.setToolTip(self.game.title)
        title_row.addWidget(title_label, 1)

        fav_btn = QPushButton("★" if self.game.favorite else "☆")
        fav_btn.setFixedSize(26, 26)
        fav_btn.setToolTip("Toggle Favorite")
        fav_btn.setStyleSheet("padding: 0; font-size: 14px;")
        fav_btn.clicked.connect(lambda: self.favorite_toggled.emit(self.game.id))
        title_row.addWidget(fav_btn)
        layout.addLayout(title_row)

        # Runner badge + playtime
        meta_row = QHBoxLayout()
        badge = QLabel(self.game.runner_enum().label)
        badge.setObjectName("RunnerBadge")
        meta_row.addWidget(badge)
        meta_row.addStretch(1)

        playtime_label = QLabel(self.game.formatted_playtime())
        playtime_label.setObjectName("MutedLabel")
        meta_row.addWidget(playtime_label)
        layout.addLayout(meta_row)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)

        if self.is_running:
            play_btn = QPushButton("Stop")
            play_btn.setObjectName("StopButton")
            play_btn.clicked.connect(lambda: self.stop_requested.emit(self.game.id))
        else:
            play_btn = QPushButton("Play")
            play_btn.setObjectName("PlayButton")
            play_btn.clicked.connect(lambda: self.play_requested.emit(self.game.id))
        btn_row.addWidget(play_btn, 1)

        more_btn = QPushButton("•••")
        more_btn.setFixedWidth(36)
        menu = QMenu(more_btn)
        menu.addAction("Edit Game...", lambda: self.edit_requested.emit(self.game.id))
        menu.addAction("Export .desktop Shortcut", lambda: self.export_desktop_requested.emit(self.game.id))
        menu.addSeparator()
        menu.addAction("Remove from Library", lambda: self.delete_requested.emit(self.game.id))
        more_btn.setMenu(menu)
        btn_row.addWidget(more_btn)

        layout.addLayout(btn_row)

    def _initials(self) -> str:
        words = [w for w in self.game.title.split() if w]
        if not words:
            return "?"
        if len(words) == 1:
            return words[0][:2].upper()
        return (words[0][0] + words[1][0]).upper()
