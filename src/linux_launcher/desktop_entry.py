"""Freedesktop .desktop shortcut generator for Linux application menus."""

from __future__ import annotations

from pathlib import Path
import re
import shlex

from .models import Game
from .runner import build_launch_spec
from .storage import LibraryStorage


def default_applications_dir() -> Path:
    """Return ~/.local/share/applications for user .desktop entries."""
    return Path.home() / ".local" / "share" / "applications"


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip().lower()).strip("-")
    return slug or "game"


def build_desktop_entry_content(game: Game, storage: LibraryStorage | None = None) -> str:
    """Generate the contents of a freedesktop .desktop file for a Game."""
    spec = build_launch_spec(game, storage=storage, base_env={})

    # Include only non-default overrides in `env ...` prefix for clean Exec= lines
    env_overrides: list[str] = []
    for key, val in spec.env.items():
        env_overrides.append(f"{key}={val}")

    if env_overrides:
        exec_parts = ["env", *env_overrides, *spec.argv]
    else:
        exec_parts = list(spec.argv)

    exec_line = shlex.join(exec_parts)
    cwd = spec.cwd or str(Path(game.executable).parent)

    lines = [
        "[Desktop Entry]",
        "Type=Application",
        "Version=1.0",
        f"Name={game.title}",
        f"Exec={exec_line}",
        f"Path={cwd}",
        "Categories=Game;",
        "Terminal=false",
    ]
    if game.cover_image.strip():
        lines.append(f"Icon={game.cover_image.strip()}")

    return "\n".join(lines) + "\n"


def export_desktop_entry(
    game: Game,
    target_dir: Path | None = None,
    storage: LibraryStorage | None = None,
) -> Path:
    """Write a .desktop file for the game and return the created file path."""
    out_dir = Path(target_dir) if target_dir else default_applications_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    filename = f"lgl-{_slugify(game.title)}-{game.id[:6]}.desktop"
    out_path = out_dir / filename
    content = build_desktop_entry_content(game, storage=storage)
    out_path.write_text(content, encoding="utf-8")
    try:
        out_path.chmod(0o755)
    except OSError:
        pass
    return out_path
