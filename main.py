"""Entry point for the Linux Game Launcher."""

import sys
from pathlib import Path

# Allow running directly via `python main.py` without editable install
SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from linux_launcher.app import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
