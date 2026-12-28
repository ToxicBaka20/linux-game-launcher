"""Tests for Linux command builder and runner validation."""

from pathlib import Path

from linux_launcher.models import Game, RunnerType
from linux_launcher.runner import build_launch_spec, validate_launch_spec
from linux_launcher.storage import LibraryStorage


def test_build_launch_spec_umu_proton_defaults(tmp_path: Path):
    storage = LibraryStorage(data_dir=tmp_path)
    game = Game(
        id="abc123",
        title="Test Game",
        executable="/games/test/game.exe",
        runner=RunnerType.UMU_PROTON.value,
        use_gamemode=True,
        use_mangohud=True,
        launch_args="-windowed -novid",
        env_vars={"DXVK_ASYNC": "1"},
        proton_path="/opt/GE-Proton",
        umu_id="umu-999",
    )

    spec = build_launch_spec(game, storage=storage, base_env={})
    assert spec.argv == [
        "gamemoderun",
        "mangohud",
        "umu-run",
        "/games/test/game.exe",
        "-windowed",
        "-novid",
    ]
    assert spec.env["WINEPREFIX"] == str(storage.default_prefix_for("abc123"))
    assert spec.env["PROTONPATH"] == "/opt/GE-Proton"
    assert spec.env["GAMEID"] == "umu-999"
    assert spec.env["DXVK_ASYNC"] == "1"


def test_build_launch_spec_wine_custom_prefix(tmp_path: Path):
    custom_prefix = tmp_path / "my-prefix"
    game = Game(
        title="Wine Game",
        executable="/games/wine/app.exe",
        runner=RunnerType.WINE.value,
        wine_prefix=str(custom_prefix),
        wine_binary="wine64",
    )
    spec = build_launch_spec(game, base_env={})
    assert spec.argv == ["wine64", "/games/wine/app.exe"]
    assert spec.env["WINEPREFIX"] == str(custom_prefix)


def test_build_launch_spec_native():
    game = Game(
        title="Native Game",
        executable="/games/native/start.sh",
        runner=RunnerType.NATIVE.value,
    )
    spec = build_launch_spec(game, base_env={})
    assert spec.argv == ["/games/native/start.sh"]
    assert "WINEPREFIX" not in spec.env


def test_validate_launch_spec_missing_executable(tmp_path: Path):
    missing = str(tmp_path / "missing.sh")
    game = Game(title="Missing", executable=missing, runner=RunnerType.NATIVE.value)
    spec = build_launch_spec(game, base_env={})
    issues = validate_launch_spec(spec, missing)
    assert any("Executable not found" in msg for msg in issues)
