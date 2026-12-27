"""Steam launch-option wrapper for DCC Launcher session environments."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from dcc_launcher.services.steam_session import run_steam_wrapper


def main(argv: list[str] | None = None) -> int:
    """Apply a fresh launcher session, then run the Steam command."""
    command = list(sys.argv[1:] if argv is None else argv)
    return run_steam_wrapper(command)


if __name__ == "__main__":
    sys.exit(main())
