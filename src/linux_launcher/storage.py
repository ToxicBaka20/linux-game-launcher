"""Persistent JSON storage and XDG directory resolution."""

from __future__ import annotations

import json
import os
from pathlib import Path

from .models import Game

APP_DIR_NAME = "linux-game-launcher"


def get_data_dir() -> Path:
    """Return the application data directory (XDG_DATA_HOME on Linux)."""
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / APP_DIR_NAME


def get_prefixes_dir(data_dir: Path | None = None) -> Path:
    """Return the directory where per-game Wine/Proton prefixes are stored."""
    root = data_dir or get_data_dir()
    return root / "prefixes"


class LibraryStorage:
    """Manages loading and atomically saving the local game library."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir else get_data_dir()
        self.library_path = self.data_dir / "library.json"
        self.prefixes_dir = get_prefixes_dir(self.data_dir)

    def ensure_dirs(self) -> None:
        """Create required data and prefix directories if missing."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.prefixes_dir.mkdir(parents=True, exist_ok=True)

    def default_prefix_for(self, game_id: str) -> Path:
        """Return the default isolated prefix path for a given game ID."""
        return self.prefixes_dir / game_id

    def load_games(self) -> list[Game]:
        """Load all games from library.json. Returns an empty list if missing or invalid."""
        if not self.library_path.exists():
            return []
        try:
            raw = json.loads(self.library_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []

        items = raw.get("games", []) if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            return []
        return [Game.from_dict(item) for item in items if isinstance(item, dict)]

    def save_games(self, games: list[Game]) -> None:
        """Atomically write the game list to library.json."""
        self.ensure_dirs()
        payload = {
            "version": 1,
            "games": [g.to_dict() for g in games],
        }
        tmp_path = self.library_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp_path, self.library_path)
