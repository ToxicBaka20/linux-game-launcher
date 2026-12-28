"""Tests for Game model and LibraryStorage."""

from pathlib import Path

from linux_launcher.models import Game, RunnerType
from linux_launcher.storage import LibraryStorage


def test_game_roundtrip_and_playtime():
    game = Game(
        title="Hollow Knight",
        executable="/games/hollow_knight/Hollow Knight.exe",
        runner=RunnerType.UMU_PROTON.value,
        env_vars={"DXVK_HUD": "fps"},
        playtime_seconds=3900,
    )
    restored = Game.from_dict(game.to_dict())
    assert restored.title == "Hollow Knight"
    assert restored.env_vars == {"DXVK_HUD": "fps"}
    assert restored.formatted_playtime() == "1h 5m"
    assert restored.effective_working_dir() == str(Path("/games/hollow_knight"))


def test_formatted_playtime_variants():
    assert Game(title="A", executable="a", playtime_seconds=0).formatted_playtime() == "Never played"
    assert Game(title="A", executable="a", playtime_seconds=30).formatted_playtime() == "< 1m"
    assert Game(title="A", executable="a", playtime_seconds=600).formatted_playtime() == "10m"


def test_library_storage_save_and_load(tmp_path: Path):
    storage = LibraryStorage(data_dir=tmp_path)
    games = [
        Game(title="Game One", executable="/tmp/one.exe", favorite=True),
        Game(title="Game Two", executable="/tmp/two.sh", runner=RunnerType.NATIVE.value),
    ]
    storage.save_games(games)

    loaded = storage.load_games()
    assert len(loaded) == 2
    assert loaded[0].title == "Game One"
    assert loaded[0].favorite is True
    assert loaded[1].runner == RunnerType.NATIVE.value
