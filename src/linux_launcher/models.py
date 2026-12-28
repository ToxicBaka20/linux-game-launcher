"""Core data models for the Linux Game Launcher."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
import uuid


class RunnerType(str, Enum):
    """Supported game execution backends."""

    NATIVE = "native"
    UMU_PROTON = "umu"
    WINE = "wine"

    @property
    def label(self) -> str:
        labels = {
            RunnerType.NATIVE: "Native Linux",
            RunnerType.UMU_PROTON: "Proton (umu-run)",
            RunnerType.WINE: "Wine",
        }
        return labels[self]


def utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class Game:
    """Represents a single game entry in the user's local library."""

    title: str
    executable: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    working_dir: str = ""
    runner: str = RunnerType.UMU_PROTON.value
    wine_prefix: str = ""
    proton_path: str = ""
    umu_id: str = "umu-default"
    wine_binary: str = "wine"
    launch_args: str = ""
    env_vars: dict[str, str] = field(default_factory=dict)
    use_gamemode: bool = False
    use_mangohud: bool = False
    cover_image: str = ""
    favorite: bool = False
    playtime_seconds: int = 0
    last_played: str = ""
    created_at: str = field(default_factory=utc_now_iso)

    def effective_working_dir(self) -> str:
        """Return explicit working_dir, or fall back to the executable's parent folder."""
        if self.working_dir.strip():
            return self.working_dir.strip()
        if self.executable.strip():
            return str(Path(self.executable).parent)
        return ""

    def runner_enum(self) -> RunnerType:
        """Return the RunnerType enum for this game, defaulting to UMU_PROTON."""
        try:
            return RunnerType(self.runner)
        except ValueError:
            return RunnerType.UMU_PROTON

    def formatted_playtime(self) -> str:
        """Format total playtime into a human-readable string."""
        if self.playtime_seconds <= 0:
            return "Never played"
        minutes = self.playtime_seconds // 60
        if minutes < 1:
            return "< 1m"
        hours, rem_minutes = divmod(minutes, 60)
        if hours == 0:
            return f"{rem_minutes}m"
        return f"{hours}h {rem_minutes}m"

    def to_dict(self) -> dict:
        """Serialize this game to a JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> Game:
        """Deserialize a Game from a dictionary, ignoring unknown keys."""
        known_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known_fields}
        if "env_vars" in filtered and not isinstance(filtered["env_vars"], dict):
            filtered["env_vars"] = {}
        return cls(**filtered)
