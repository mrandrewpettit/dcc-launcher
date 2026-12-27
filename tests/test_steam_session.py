"""Steam session write, consume, expiry, and launcher handoff."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dcc_launcher.services.steam_session import (
    consume_steam_session,
    steam_wrapper_launch_option,
    write_steam_session,
)


def test_write_steam_session_records_timestamp_and_environment(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "dcc_launcher.services.steam_session.launcher_root",
        lambda: tmp_path,
    )

    session_path = write_steam_session(
        {"PROJECT_DIR": r"D:\dev\projects\prorigs", "OCIO": "ocio-test"}
    )

    payload = json.loads(session_path.read_text(encoding="utf-8"))
    assert session_path == tmp_path / "tmp" / "steam_session.json"
    assert payload["environment"]["PROJECT_DIR"] == r"D:\dev\projects\prorigs"
    assert payload["environment"]["OCIO"] == "ocio-test"
    written_at = datetime.fromisoformat(payload["written_at"])
    assert written_at.tzinfo is not None


def test_consume_fresh_session_returns_environment_and_deletes_file(tmp_path):
    session_path = tmp_path / "steam_session.json"
    written_at = datetime.now(timezone.utc)
    session_path.write_text(
        json.dumps(
            {
                "written_at": written_at.isoformat(),
                "environment": {"PROJECT_DIR": r"D:\dev\projects\prorigs"},
            }
        ),
        encoding="utf-8",
    )

    environment = consume_steam_session(session_path, now=written_at)

    assert environment == {"PROJECT_DIR": r"D:\dev\projects\prorigs"}
    assert not session_path.exists()


def test_consume_missing_session_returns_none(tmp_path):
    session_path = tmp_path / "steam_session.json"

    assert consume_steam_session(session_path) is None


def test_consume_stale_session_returns_none_and_deletes_file(tmp_path):
    session_path = tmp_path / "steam_session.json"
    written_at = datetime.now(timezone.utc) - timedelta(seconds=61)
    session_path.write_text(
        json.dumps(
            {
                "written_at": written_at.isoformat(),
                "environment": {"PROJECT_DIR": r"D:\dev\projects\prorigs"},
            }
        ),
        encoding="utf-8",
    )

    environment = consume_steam_session(
        session_path,
        now=datetime.now(timezone.utc),
    )

    assert environment is None
    assert not session_path.exists()


def test_consume_corrupt_session_returns_none_and_deletes_file(tmp_path):
    session_path = tmp_path / "steam_session.json"
    session_path.write_text("{not-json", encoding="utf-8")

    assert consume_steam_session(session_path) is None
    assert not session_path.exists()


def test_steam_wrapper_launch_option_points_at_wrapper():
    option = steam_wrapper_launch_option()

    assert option.endswith("steam_launch.cmd\" %command%")
    assert option.startswith('"')


def test_steam_launch_writes_session_before_starting_app(tmp_path, monkeypatch):
    from dcc_launcher.controllers.launcher_controller import LauncherController
    from dcc_launcher.models.launcher_model import LauncherModel
    from dcc_launcher.services.software_launcher import SoftwareLauncher

    client_dir = tmp_path / "client"
    client_dir.mkdir()
    (client_dir / "client.json").write_text(
        json.dumps(
            {
                "available_software": {
                    "Substance 3D Painter": {"versions": ["2026"]}
                },
                "projects": {"prorigs": {"name": "prorigs"}},
            }
        ),
        encoding="utf-8",
    )
    steam_exe = tmp_path / "Steam" / "Adobe Substance 3D Painter.exe"
    steam_exe.parent.mkdir()
    steam_exe.write_text("", encoding="utf-8")
    tools_root = tmp_path / "tools"
    tools_root.mkdir()
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "tools": {
                    "dcc_tools": str(tools_root),
                    "usdkit": str(tools_root),
                    "LookDevStage2.0": "",
                    "Glyph": "",
                },
                "software_executables": {
                    "Substance 3D Painter": {"2026": str(steam_exe)}
                },
                "clients": {
                    "ProRigs": {"name": "ProRigs", "path": str(client_dir)}
                },
            }
        ),
        encoding="utf-8",
    )

    written = []
    started = []

    def _capture_session(environment):
        written.append(dict(environment))
        return tmp_path / "steam_session.json"

    def _capture_launch(self, executable_path, environment_vars=None):
        started.append((executable_path, dict(environment_vars or {})))

    monkeypatch.setattr(
        "dcc_launcher.controllers.launcher_controller.write_steam_session",
        _capture_session,
    )
    monkeypatch.setattr(SoftwareLauncher, "launch", _capture_launch)

    class _Signal:
        def connect(self, _callback):
            return None

    class _Combo:
        def __init__(self):
            self._ids = []

        def itemData(self, index):
            return self._ids[index]

        def currentData(self):
            return self._ids[0] if self._ids else None

        def blockSignals(self, _blocked):
            return None

    class FakeView:
        def __init__(self):
            self.client_changed = _Signal()
            self.software_changed = _Signal()
            self.version_changed = _Signal()
            self.project_changed = _Signal()
            self.launch_clicked = _Signal()
            self.client_combo_box = _Combo()
            self.softwares_combo_box = _Combo()
            self.versions_combo_box = _Combo()
            self.projects_combo_box = _Combo()

        def update_clients(self, client_ids, _client_names):
            self.client_combo_box._ids = list(client_ids)

        def update_softwares(self, items):
            self.softwares_combo_box._ids = list(items)

        def update_software_versions(self, items):
            self.versions_combo_box._ids = list(items)

        def update_projects(self, project_keys, _project_names):
            self.projects_combo_box._ids = list(project_keys)

        def should_hide_warnings(self):
            return True

        def show_launch_refused(self, reason):
            raise AssertionError(reason)

    view = FakeView()
    model = LauncherModel(str(config_path))
    controller = LauncherController(view, model)

    controller.launch_software()

    assert written
    assert written[0]["PROJECT_DIR"]
    assert started
    assert "steam" in started[0][0].lower()
