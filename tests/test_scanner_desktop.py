"""Tests for directory scanner and .desktop shortcut exporter."""

from pathlib import Path

from linux_launcher.desktop_entry import build_desktop_entry_content, export_desktop_entry
from linux_launcher.models import Game, RunnerType
from linux_launcher.scanner import scan_directory
from linux_launcher.storage import LibraryStorage


def test_scan_directory_filters_installers_and_finds_covers(tmp_path: Path):
    game_dir = tmp_path / "Celeste_Portable"
    game_dir.mkdir()
    (game_dir / "unins000.exe").write_bytes(b"")
    (game_dir / "UnityCrashHandler64.exe").write_bytes(b"")
    (game_dir / "Celeste.exe").write_bytes(b"")
    (game_dir / "cover.png").write_bytes(b"png")

    native_dir = tmp_path / "NativeApp"
    native_dir.mkdir()
    (native_dir / "launch.sh").write_text("#!/bin/sh\n", encoding="utf-8")

    found = scan_directory(tmp_path, max_depth=2)
    titles = {g.title: g for g in found}

    assert "Celeste Portable" in titles
    assert titles["Celeste Portable"].executable.endswith("Celeste.exe")
    assert titles["Celeste Portable"].runner == RunnerType.UMU_PROTON.value
    assert titles["Celeste Portable"].cover_image.endswith("cover.png")

    assert "NativeApp" in titles
    assert titles["NativeApp"].runner == RunnerType.NATIVE.value


def test_export_desktop_entry(tmp_path: Path):
    storage = LibraryStorage(data_dir=tmp_path / "data")
    apps_dir = tmp_path / "applications"
    game = Game(
        id="deadbeef1234",
        title="My Game",
        executable="/opt/games/mygame/game.exe",
        runner=RunnerType.UMU_PROTON.value,
        use_gamemode=True,
        cover_image="/opt/games/mygame/cover.png",
    )

    content = build_desktop_entry_content(game, storage=storage)
    assert "[Desktop Entry]" in content
    assert "Name=My Game" in content
    assert "gamemoderun umu-run /opt/games/mygame/game.exe" in content
    assert "Icon=/opt/games/mygame/cover.png" in content

    out_file = export_desktop_entry(game, target_dir=apps_dir, storage=storage)
    assert out_file.exists()
    assert out_file.name == "lgl-my-game-deadbe.desktop"
