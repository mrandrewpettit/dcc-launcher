"""Write and consume the Steam launch environment for the wrapper."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from dcc_launcher.constants import (
    STEAM_SESSION_DIRNAME,
    STEAM_SESSION_FILENAME,
    STEAM_SESSION_MAX_AGE_SECONDS,
    STEAM_WRAPPER_FILENAME,
)


def launcher_root() -> Path:
    """Return the DCC Launcher install root that holds tmp/ and the wrapper."""
    return Path(__file__).resolve().parents[3]


def steam_session_path() -> Path:
    """Return the machine-local Steam session file path."""
    return launcher_root() / STEAM_SESSION_DIRNAME / STEAM_SESSION_FILENAME


def steam_wrapper_path() -> Path:
    """Return the Steam launch-option wrapper path."""
    return launcher_root() / STEAM_WRAPPER_FILENAME


def steam_wrapper_launch_option() -> str:
    """Return the one-time Steam launch option that runs the wrapper."""
    return f'"{steam_wrapper_path()}" %command%'


def write_steam_session(environment: Dict[str, str]) -> Path:
    """Write the resolved Steam environment and return the session file path."""
    session_path = steam_session_path()
    session_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "written_at": datetime.now(timezone.utc).isoformat(),
        "environment": dict(environment),
    }
    session_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return session_path


def consume_steam_session(
    session_path: Optional[Path] = None,
    now: Optional[datetime] = None,
) -> Optional[Dict[str, str]]:
    """Return a fresh session environment, or None when Painter should start clean.

    Missing, corrupt, and stale files all produce a clean start. Any existing
    session file is deleted so a later Steam-only launch cannot reuse it.
    """
    path = session_path or steam_session_path()
    if not path.is_file():
        return None

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        written_at = _parse_written_at(payload.get("written_at"))
        environment = payload.get("environment")
        if not isinstance(environment, dict):
            raise ValueError("environment must be an object")
        resolved = {
            str(key): str(value)
            for key, value in environment.items()
        }
        current_time = now or datetime.now(timezone.utc)
        age_seconds = (current_time - written_at).total_seconds()
        if age_seconds > STEAM_SESSION_MAX_AGE_SECONDS or age_seconds < 0:
            return None
        return resolved
    except (OSError, TypeError, ValueError, json.JSONDecodeError):
        return None
    finally:
        _delete_session_file(path)


def run_steam_wrapper(command: Sequence[str]) -> int:
    """Apply a fresh Steam session if present, then run and wait for the app."""
    if not command:
        return 1

    launch_env = os.environ.copy()
    session_environment = consume_steam_session()
    if session_environment:
        launch_env.update(session_environment)

    completed = subprocess.run(list(command), env=launch_env, check=False)
    return int(completed.returncode)


def _parse_written_at(raw_value: object) -> datetime:
    """Parse the session timestamp as an aware UTC datetime."""
    if not isinstance(raw_value, str) or not raw_value:
        raise ValueError("written_at is missing")
    written_at = datetime.fromisoformat(raw_value)
    if written_at.tzinfo is None:
        written_at = written_at.replace(tzinfo=timezone.utc)
    return written_at.astimezone(timezone.utc)


def _delete_session_file(path: Path) -> None:
    """Delete the session file when it still exists."""
    try:
        path.unlink()
    except FileNotFoundError:
        return
