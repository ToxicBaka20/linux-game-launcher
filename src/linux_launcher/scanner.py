"""Directory scanner for discovering local games."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re

from .models import RunnerType

IGNORED_EXE_PATTERNS = (
    r"^unins\d*\.exe$",
    r"^uninstall.*\.exe$",
    r"^setup.*\.exe$",
    r"^vc_redist.*\.exe$",
    r"^vcredist.*\.exe$",
    r"^dxsetup\.exe$",
    r"^dotnet.*\.exe$",
    r"^unitycrashhandler.*\.exe$",
    r"^crashreport.*\.exe$",
    r"^ueprereqsetup.*\.exe$",
    r"^easyanticheat.*\.exe$",
)
_IGNORED_REGEXES = [re.compile(p, re.IGNORECASE) for p in IGNORED_EXE_PATTERNS]

COVER_CANDIDATES = (
    "cover.png",
    "cover.jpg",
    "cover.jpeg",
    "cover.webp",
    "poster.png",
    "poster.jpg",
    "capsule.png",
    "capsule.jpg",
    "icon.png",
)

NATIVE_EXTENSIONS = {".appimage", ".sh", ".x86_64", ".x86"}


@dataclass
class DiscoveredGame:
    """Candidate game found by scanning a local directory."""

    title: str
    executable: str
    working_dir: str
    runner: str
    cover_image: str = ""


def _is_ignored_exe(filename: str) -> bool:
    return any(rx.match(filename) for rx in _IGNORED_REGEXES)


def _is_executable_candidate(path: Path) -> RunnerType | None:
    if not path.is_file():
        return None
    suffix = path.suffix.lower()
    if suffix == ".exe":
        if _is_ignored_exe(path.name):
            return None
        return RunnerType.UMU_PROTON
    if suffix in NATIVE_EXTENSIONS:
        return RunnerType.NATIVE
    if suffix == "" and os.name != "nt" and os.access(path, os.X_OK):
        return RunnerType.NATIVE
    return None


def _find_cover_image(folder: Path) -> str:
    for name in COVER_CANDIDATES:
        candidate = folder / name
        if candidate.is_file():
            return str(candidate)
    return ""


def _infer_title(exe_path: Path, root_dir: Path) -> str:
    """Infer a readable game title from the immediate subfolder or executable name."""
    try:
        rel = exe_path.relative_to(root_dir)
        if len(rel.parts) >= 2:
            return rel.parts[0].replace("_", " ").strip()
    except ValueError:
        pass
    return exe_path.stem.replace("_", " ").strip()


def scan_directory(root_dir: Path, max_depth: int = 2) -> list[DiscoveredGame]:
    """Scan root_dir up to max_depth levels for likely game executables."""
    root = Path(root_dir)
    if not root.is_dir():
        return []

    discovered: list[DiscoveredGame] = []
    seen_folders: set[Path] = set()

    def _walk(current: Path, depth: int) -> None:
        if depth > max_depth:
            return
        try:
            entries = sorted(current.iterdir(), key=lambda p: (not p.is_file(), p.name.lower()))
        except OSError:
            return

        files = [e for e in entries if e.is_file()]
        dirs = [e for e in entries if e.is_dir() and not e.name.startswith(".")]

        for f in files:
            runner = _is_executable_candidate(f)
            if runner is not None:
                folder = f.parent
                if folder in seen_folders and len(files) > 1:
                    continue
                seen_folders.add(folder)
                discovered.append(
                    DiscoveredGame(
                        title=_infer_title(f, root),
                        executable=str(f),
                        working_dir=str(folder),
                        runner=runner.value,
                        cover_image=_find_cover_image(folder),
                    )
                )

        if depth < max_depth:
            for d in dirs:
                _walk(d, depth + 1)

    _walk(root, 0)
    return discovered
