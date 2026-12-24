"""Launch button refuses without starting a DCC."""

import json
from pathlib import Path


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
        self.refusal_reason = None
        self.launch_attempts = 0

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
        self.refusal_reason = reason


def _write_launch_fixture(tmp_path: Path, tools: dict) -> Path:
    client_dir = tmp_path / "client"
    client_dir.mkdir()
    (client_dir / "client.json").write_text(
        json.dumps(
            {
                "available_software": {"Maya": {"versions": ["2026"]}},
                "projects": {"prorigs": {"name": "prorigs"}},
            }
        ),
        encoding="utf-8",
    )
    exe = tmp_path / "maya.exe"
    exe.write_text("", encoding="utf-8")
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "tools": tools,
                "software_executables": {"Maya": {"2026": str(exe)}},
                "clients": {"ProRigs": {"name": "ProRigs", "path": str(client_dir)}},
            }
        ),
        encoding="utf-8",
    )
    return config_path


def test_launch_click_refuses_missing_roots_without_starting_dcc(tmp_path, monkeypatch):
    from dcc_launcher.controllers.launcher_controller import LauncherController
    from dcc_launcher.models.launcher_model import LauncherModel
    from dcc_launcher.services.software_launcher import SoftwareLauncher

    started = []

    def _fail_if_started(self, executable_path, environment_vars=None):
        started.append(executable_path)
        raise AssertionError("DCC process should not start")

    monkeypatch.setattr(SoftwareLauncher, "launch", _fail_if_started)

    config_path = _write_launch_fixture(
        tmp_path,
        {
            "dcc_tools": "",
            "usdkit": "",
            "LookDevStage2.0": "",
            "Glyph": "",
        },
    )
    view = FakeView()
    model = LauncherModel(str(config_path))
    controller = LauncherController(view, model)

    controller.launch_software()

    assert started == []
    assert view.refusal_reason
