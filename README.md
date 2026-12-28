# Linux Game Launcher

A lightweight desktop game launcher built with **Python** and **PySide6 (Qt6)** for organizing and launching local Linux-native and portable Windows games on Linux.

## Features

- **Local Game Library:** Add games manually or scan directories for executables (`.exe`, `.sh`, `.AppImage`, ELF binaries).
- **Wine / Proton Support:** Launch Windows games using `umu-run` (Proton outside Steam) or `wine` with automatic per-game `WINEPREFIX` isolation.
- **Launch Options:** Toggle `gamemoderun` and `mangohud`, pass custom CLI arguments, and set per-game environment variables.
- **Playtime Tracking:** Automatically tracks total playtime and last-played timestamps.
- **`.desktop` Shortcut Export:** Generate standard Linux `.desktop` entries in `~/.local/share/applications/` (or a custom path) for launching games directly from your app menu.

## Installation (Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python main.py
```

### Recommended Linux Runtime Dependencies

For Windows games:
- `umu-launcher` (`umu-run`) and a Proton build (e.g., GE-Proton)
- or `wine`

Optional performance/overlay wrappers:
- `gamemode` (`gamemoderun`)
- `mangohud`

## Running Tests

```bash
pytest
```
