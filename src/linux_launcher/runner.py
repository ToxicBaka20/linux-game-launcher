"""Command builder and process launcher for native, Wine, and Proton (umu-run) games."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import time

from .models import Game, RunnerType
from .storage import LibraryStorage


@dataclass
class LaunchSpec:
    """Resolved command, environment, and working directory for launching a game."""

    argv: list[str]
    env: dict[str, str]
    cwd: str
    prefix_dir: Path | None = None


class LaunchError(RuntimeError):
    """Raised when a game cannot be launched due to missing binaries or files."""


def build_launch_spec(
    game: Game,
    storage: LibraryStorage | None = None,
    base_env: dict[str, str] | None = None,
) -> LaunchSpec:
    """Construct the argv, environment, and working directory for a Game."""
    if not game.executable.strip():
        raise LaunchError("No executable path configured for this game.")

    env = dict(base_env if base_env is not None else os.environ)
    runner = game.runner_enum()
    extra_args = shlex.split(game.launch_args) if game.launch_args.strip() else []

    prefix_dir: Path | None = None
    if runner in (RunnerType.UMU_PROTON, RunnerType.WINE):
        if game.wine_prefix.strip():
            prefix_dir = Path(game.wine_prefix.strip())
        elif storage is not None:
            prefix_dir = storage.default_prefix_for(game.id)
        else:
            prefix_dir = Path.home() / ".local" / "share" / "linux-game-launcher" / "prefixes" / game.id
        env["WINEPREFIX"] = str(prefix_dir)

    if runner == RunnerType.NATIVE:
        core_cmd = [game.executable, *extra_args]
    elif runner == RunnerType.UMU_PROTON:
        env.setdefault("GAMEID", game.umu_id.strip() or "umu-default")
        if game.proton_path.strip():
            env["PROTONPATH"] = game.proton_path.strip()
        core_cmd = ["umu-run", game.executable, *extra_args]
    elif runner == RunnerType.WINE:
        wine_bin = game.wine_binary.strip() or "wine"
        core_cmd = [wine_bin, game.executable, *extra_args]
    else:
        core_cmd = [game.executable, *extra_args]

    wrappers: list[str] = []
    if game.use_gamemode:
        wrappers.append("gamemoderun")
    if game.use_mangohud:
        wrappers.append("mangohud")

    for key, val in game.env_vars.items():
        clean_key = key.strip()
        if clean_key:
            env[clean_key] = str(val)

    cwd = game.effective_working_dir()
    return LaunchSpec(
        argv=[*wrappers, *core_cmd],
        env=env,
        cwd=cwd,
        prefix_dir=prefix_dir,
    )


def validate_launch_spec(spec: LaunchSpec, executable_path: str) -> list[str]:
    """Return a list of human-readable issues preventing launch (empty if ready)."""
    issues: list[str] = []
    exe = Path(executable_path)
    if not exe.exists():
        issues.append(f"Executable not found: {executable_path}")

    if spec.argv:
        for tool in spec.argv:
            if tool == executable_path:
                break
            if shutil.which(tool) is None:
                issues.append(f"Required tool '{tool}' was not found in PATH.")
    return issues


def launch_game_process(
    game: Game,
    storage: LibraryStorage | None = None,
    validate: bool = True,
) -> tuple[subprocess.Popen, float, LaunchSpec]:
    """Spawn the game process and return (Popen, start_monotonic_time, LaunchSpec)."""
    spec = build_launch_spec(game, storage=storage)
    if validate:
        issues = validate_launch_spec(spec, game.executable)
        if issues:
            raise LaunchError("\n".join(issues))

    if spec.prefix_dir is not None:
        spec.prefix_dir.mkdir(parents=True, exist_ok=True)

    cwd = spec.cwd if spec.cwd and Path(spec.cwd).is_dir() else None
    proc = subprocess.Popen(
        spec.argv,
        cwd=cwd,
        env=spec.env,
    )
    return proc, time.monotonic(), spec
