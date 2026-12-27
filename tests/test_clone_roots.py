"""Launcher seam: clone roots, launch env, and launch gates."""

import json
import os
import subprocess
from pathlib import Path

from dcc_launcher.constants import get_template_config_path
from dcc_launcher.models.launcher_model import LauncherModel
from dcc_launcher.utils.config_loader import ConfigLoader


def _write_client(client_dir: Path, software: str = "Maya") -> None:
    client_dir.mkdir(parents=True, exist_ok=True)
    (client_dir / "client.json").write_text(
        json.dumps(
            {
                "available_software": {software: {"versions": ["2026"]}},
                "additional_environment": {
                    "PYTHONPATH": "${DCC_TOOLS_DIR}/python;${CLIENT_DIR}/python"
                },
                "projects": {"prorigs": {"name": "prorigs"}},
            }
        ),
        encoding="utf-8",
    )


def _write_config(tmp_path: Path, tools: dict, client_id: str = "ProRigs", software: str = "Maya") -> Path:
    client_dir = tmp_path / "client"
    _write_client(client_dir, software=software)
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "tools": tools,
                "software_executables": {software: {"2026": str(tmp_path / "app.exe")}},
                "clients": {client_id: {"name": client_id, "path": str(client_dir)}},
            }
        ),
        encoding="utf-8",
    )
    return config_path


def _select(model: LauncherModel, software: str = "Maya") -> None:
    assert model.set_current_client(model.get_clients()[0])
    assert model.set_current_software(software)
    model.set_current_project("prorigs")


def test_config_template_includes_empty_clone_roots():
    data = json.loads(get_template_config_path().read_text(encoding="utf-8"))
    tools = data["tools"]
    assert tools["dcc_tools"] == ""
    assert tools["usdkit"] == ""
    assert tools["LookDevStage2.0"] == ""
    assert tools["Glyph"] == ""


def test_first_run_config_includes_empty_clone_roots(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DCC_LAUNCHER_CONFIG", raising=False)

    data = ConfigLoader().load_config()

    tools = data["tools"]
    assert tools["dcc_tools"] == ""
    assert tools["usdkit"] == ""
    assert tools["LookDevStage2.0"] == ""
    assert tools["Glyph"] == ""
    written = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert written["tools"] == tools


def test_first_run_config_can_construct_launcher_model(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DCC_LAUNCHER_CONFIG", raising=False)

    ConfigLoader().load_config()
    model = LauncherModel()

    assert "clients" in json.loads(get_template_config_path().read_text(encoding="utf-8"))
    assert "profiles" not in json.loads(get_template_config_path().read_text(encoding="utf-8"))
    assert model.get_clients()
    assert model.get_clone_roots()["dcc_tools"] is None
    assert model.get_clone_roots()["usdkit"] is None


def test_resolves_clone_roots_from_config(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    lookdev = tmp_path / "LookDevStage2.0"
    glyph = tmp_path / "Glyph"
    for path in (dcc_tools, usdkit, lookdev, glyph):
        path.mkdir()

    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(dcc_tools),
            "usdkit": str(usdkit),
            "LookDevStage2.0": str(lookdev),
            "Glyph": str(glyph),
        },
    )
    model = LauncherModel(str(config_path))

    roots = model.get_clone_roots()
    assert Path(roots["dcc_tools"]) == dcc_tools
    assert Path(roots["usdkit"]) == usdkit
    assert Path(roots["LookDevStage2.0"]) == lookdev
    assert Path(roots["Glyph"]) == glyph


def test_model_loads_when_clone_roots_are_missing(tmp_path):
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": "",
            "usdkit": str(tmp_path / "missing-usdkit"),
            "LookDevStage2.0": "",
            "Glyph": "",
        },
    )

    model = LauncherModel(str(config_path))

    assert model.get_clients() == ["ProRigs"]


def test_launch_refused_when_dcc_tools_root_is_missing(tmp_path):
    usdkit = tmp_path / "usdkit"
    usdkit.mkdir()
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(tmp_path / "missing-dcc-tools"),
            "usdkit": str(usdkit),
            "LookDevStage2.0": "",
            "Glyph": "",
        },
        client_id="RandyBishop",
    )
    model = LauncherModel(str(config_path))
    _select(model)

    assert model.launch_refusal_reason() is not None


def test_launch_allowed_when_both_tool_roots_exist(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(dcc_tools),
            "usdkit": str(usdkit),
            "LookDevStage2.0": "",
            "Glyph": "",
        },
        client_id="RandyBishop",
    )
    model = LauncherModel(str(config_path))
    _select(model)

    assert model.launch_refusal_reason() is None


def test_launch_refused_when_usdkit_root_is_missing_even_if_client_uses_one_tool(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    dcc_tools.mkdir()
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(dcc_tools),
            "usdkit": "",
            "LookDevStage2.0": "",
            "Glyph": "",
        },
        client_id="RandyBishop",
    )
    model = LauncherModel(str(config_path))
    _select(model)

    assert model.launch_refusal_reason() is not None


def test_prorigs_maya_launch_refused_when_lookdev_stage_root_is_missing(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(dcc_tools),
            "usdkit": str(usdkit),
            "LookDevStage2.0": "",
            "Glyph": "",
        },
        client_id="ProRigs",
        software="Maya",
    )
    model = LauncherModel(str(config_path))
    _select(model, software="Maya")

    assert model.launch_refusal_reason() is not None


def test_painter_launch_allowed_without_lookdev_stage_root(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(dcc_tools),
            "usdkit": str(usdkit),
            "LookDevStage2.0": "",
            "Glyph": "",
        },
        client_id="ProRigs",
        software="Substance 3D Painter",
    )
    model = LauncherModel(str(config_path))
    _select(model, software="Substance 3D Painter")

    assert model.launch_refusal_reason() is None


def test_missing_glyph_root_never_blocks_launch(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    lookdev = tmp_path / "LookDevStage2.0"
    dcc_tools.mkdir()
    usdkit.mkdir()
    lookdev.mkdir()
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(dcc_tools),
            "usdkit": str(usdkit),
            "LookDevStage2.0": str(lookdev),
            "Glyph": str(tmp_path / "missing-glyph"),
        },
        client_id="ProRigs",
        software="Maya",
    )
    model = LauncherModel(str(config_path))
    _select(model, software="Maya")

    assert model.launch_refusal_reason() is None


def test_launch_sets_tool_clone_root_env_vars(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(dcc_tools),
            "usdkit": str(usdkit),
            "LookDevStage2.0": "",
            "Glyph": "",
        },
    )
    model = LauncherModel(str(config_path))
    _select(model)

    env_vars = model.get_environment_variables()

    assert Path(env_vars["DCC_TOOLS_DIR"]) == dcc_tools
    assert Path(env_vars["USDKIT_DIR"]) == usdkit


def test_launcher_owned_clone_root_env_overwrites_project_values(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    lookdev = tmp_path / "LookDevStage2.0"
    glyph = tmp_path / "Glyph"
    for path in (dcc_tools, usdkit, lookdev, glyph):
        path.mkdir()
    client_dir = tmp_path / "client"
    client_dir.mkdir()
    (client_dir / "client.json").write_text(
        json.dumps(
            {
                "available_software": {"Maya": {"versions": ["2026"]}},
                "projects": {
                    "prorigs": {
                        "name": "prorigs",
                        "environment": {
                            "DCC_TOOLS_DIR": str(tmp_path / "project-dcc-tools"),
                            "USDKIT_DIR": str(tmp_path / "project-usdkit"),
                            "PXR_AR_DEFAULT_SEARCH_PATH": str(tmp_path / "project-lookdev"),
                            "GLYPH_DIR": str(tmp_path / "project-glyph"),
                        },
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "tools": {
                    "dcc_tools": str(dcc_tools),
                    "usdkit": str(usdkit),
                    "LookDevStage2.0": str(lookdev),
                    "Glyph": str(glyph),
                },
                "software_executables": {"Maya": {"2026": str(tmp_path / "app.exe")}},
                "clients": {"ProRigs": {"name": "ProRigs", "path": str(client_dir)}},
            }
        ),
        encoding="utf-8",
    )
    model = LauncherModel(str(config_path))
    _select(model)

    env_vars = model.get_environment_variables()

    assert Path(env_vars["DCC_TOOLS_DIR"]) == dcc_tools
    assert Path(env_vars["USDKIT_DIR"]) == usdkit
    assert Path(env_vars["PXR_AR_DEFAULT_SEARCH_PATH"]) == lookdev
    assert Path(env_vars["GLYPH_DIR"]) == glyph


def test_launch_sets_lookdev_and_glyph_env_when_roots_exist(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    lookdev = tmp_path / "LookDevStage2.0"
    glyph = tmp_path / "Glyph"
    for path in (dcc_tools, usdkit, lookdev, glyph):
        path.mkdir()
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(dcc_tools),
            "usdkit": str(usdkit),
            "LookDevStage2.0": str(lookdev),
            "Glyph": str(glyph),
        },
        client_id="AndrewPettit",
    )
    model = LauncherModel(str(config_path))
    _select(model)

    env_vars = model.get_environment_variables()

    assert Path(env_vars["PXR_AR_DEFAULT_SEARCH_PATH"]) == lookdev
    assert Path(env_vars["GLYPH_DIR"]) == glyph


def test_launch_omits_lookdev_and_glyph_env_when_roots_are_missing(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(dcc_tools),
            "usdkit": str(usdkit),
            "LookDevStage2.0": "",
            "Glyph": "",
        },
        client_id="ProRigs",
        software="Substance 3D Painter",
    )
    model = LauncherModel(str(config_path))
    _select(model, software="Substance 3D Painter")

    env_vars = model.get_environment_variables()

    assert "PXR_AR_DEFAULT_SEARCH_PATH" not in env_vars
    assert "GLYPH_DIR" not in env_vars


def test_randybishop_pythonpath_resolves_dcc_tools_dir(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    client_dir = tmp_path / "client"
    client_dir.mkdir()
    (client_dir / "client.json").write_text(
        json.dumps(
            {
                "available_software": {"Maya": {"versions": ["2026"]}},
                "additional_environment": {
                    "PYTHONPATH": "${DCC_TOOLS_DIR}/python"
                },
                "projects": {"prorigs": {"name": "prorigs"}},
            }
        ),
        encoding="utf-8",
    )
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "tools": {
                    "dcc_tools": str(dcc_tools),
                    "usdkit": str(usdkit),
                    "LookDevStage2.0": "",
                    "Glyph": "",
                },
                "software_executables": {"Maya": {"2026": str(tmp_path / "app.exe")}},
                "clients": {"RandyBishop": {"name": "RandyBishop", "path": str(client_dir)}},
            }
        ),
        encoding="utf-8",
    )
    model = LauncherModel(str(config_path))
    _select(model)

    pythonpath = model.get_environment_variables()["PYTHONPATH"]

    assert str(dcc_tools / "python") in pythonpath
    assert "${USDKIT_DIR}" not in pythonpath
    assert str(usdkit / "src") not in pythonpath


def test_andrewpettit_lookdev_maya_module_path_resolves_usdkit_dir(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    client_dir = tmp_path / "client"
    client_dir.mkdir()
    (client_dir / "client.json").write_text(
        json.dumps(
            {
                "available_software": {"Maya": {"versions": ["2026"]}},
                "projects": {
                    "LookDevStage2.0": {
                        "name": "Look Dev Stage 2.0",
                        "environment": {
                            "MAYA_MODULE_PATH": "${USDKIT_DIR}",
                            "MAYA_PROJECT": "${PROJECT_DIR}",
                        },
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "tools": {
                    "dcc_tools": str(dcc_tools),
                    "usdkit": str(usdkit),
                    "LookDevStage2.0": "",
                    "Glyph": "",
                },
                "software_executables": {"Maya": {"2026": str(tmp_path / "app.exe")}},
                "clients": {"AndrewPettit": {"name": "AndrewPettit", "path": str(client_dir)}},
            }
        ),
        encoding="utf-8",
    )
    model = LauncherModel(str(config_path))
    assert model.set_current_client("AndrewPettit")
    assert model.set_current_software("Maya")
    assert model.set_current_project("LookDevStage2.0")

    env_vars = model.get_environment_variables()

    assert Path(env_vars["MAYA_MODULE_PATH"]) == usdkit
    assert "PYTHONPATH" not in env_vars or str(usdkit / "src") not in env_vars.get("PYTHONPATH", "")


def test_tools_dir_variable_is_not_resolved(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    client_dir = tmp_path / "client"
    client_dir.mkdir()
    (client_dir / "client.json").write_text(
        json.dumps(
            {
                "available_software": {"Maya": {"versions": ["2026"]}},
                "additional_environment": {
                    "PYTHONPATH": "${TOOLS_DIR}/python"
                },
                "projects": {"prorigs": {"name": "prorigs"}},
            }
        ),
        encoding="utf-8",
    )
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "tools": {
                    "dcc_tools": str(dcc_tools),
                    "usdkit": str(usdkit),
                    "LookDevStage2.0": "",
                    "Glyph": "",
                },
                "software_executables": {"Maya": {"2026": str(tmp_path / "app.exe")}},
                "clients": {"RandyBishop": {"name": "RandyBishop", "path": str(client_dir)}},
            }
        ),
        encoding="utf-8",
    )
    model = LauncherModel(str(config_path))
    _select(model)

    pythonpath = model.get_environment_variables()["PYTHONPATH"]
    launcher_tools_python = str(Path(__file__).resolve().parents[1] / "tools" / "python")

    assert launcher_tools_python not in pythonpath
    assert str(dcc_tools / "python") not in pythonpath
    assert "TOOLS_DIR" in pythonpath


def test_andrewpettit_maya_launch_allowed_without_lookdev_stage_root(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    config_path = _write_config(
        tmp_path,
        {
            "dcc_tools": str(dcc_tools),
            "usdkit": str(usdkit),
            "LookDevStage2.0": "",
            "Glyph": "",
        },
        client_id="AndrewPettit",
        software="Maya",
    )
    model = LauncherModel(str(config_path))
    _select(model, software="Maya")

    assert model.launch_refusal_reason() is None


def test_client_paths_can_opt_in_with_clone_root_variables(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    client_dir = tmp_path / "client"
    client_dir.mkdir()
    (client_dir / "client.json").write_text(
        json.dumps(
            {
                "available_software": {"Maya": {"versions": ["2026"]}},
                "additional_environment": {
                    "PYTHONPATH": "${DCC_TOOLS_DIR}/python;${USDKIT_DIR}/src"
                },
                "projects": {"prorigs": {"name": "prorigs"}},
            }
        ),
        encoding="utf-8",
    )
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "tools": {
                    "dcc_tools": str(dcc_tools),
                    "usdkit": str(usdkit),
                    "LookDevStage2.0": "",
                    "Glyph": "",
                },
                "software_executables": {"Maya": {"2026": str(tmp_path / "app.exe")}},
                "clients": {"RandyBishop": {"name": "RandyBishop", "path": str(client_dir)}},
            }
        ),
        encoding="utf-8",
    )
    model = LauncherModel(str(config_path))
    _select(model)

    pythonpath = model.get_environment_variables()["PYTHONPATH"]

    assert str(dcc_tools / "python") in pythonpath
    assert str(usdkit / "src") in pythonpath


def _link_project(link: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        subprocess.check_call(["cmd", "/c", "mklink", "/J", str(link), str(target)])
        return
    link.symlink_to(target, target_is_directory=True)


def test_project_dir_resolves_shortcut_to_real_show_folder(tmp_path):
    dcc_tools = tmp_path / "dcc-tools"
    usdkit = tmp_path / "usdkit"
    dcc_tools.mkdir()
    usdkit.mkdir()
    client_dir = tmp_path / "client"
    _write_client(client_dir)
    real_show = tmp_path / "synology" / "prorigs"
    _link_project(tmp_path / "projects" / "prorigs", real_show)
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "tools": {
                    "dcc_tools": str(dcc_tools),
                    "usdkit": str(usdkit),
                    "LookDevStage2.0": "",
                    "Glyph": "",
                },
                "software_executables": {"Maya": {"2026": str(tmp_path / "app.exe")}},
                "clients": {"ProRigs": {"name": "ProRigs", "path": str(client_dir)}},
            }
        ),
        encoding="utf-8",
    )
    model = LauncherModel(str(config_path))
    _select(model)

    env_vars = model.get_environment_variables()

    assert Path(env_vars["PROJECT_DIR"]) == real_show.resolve()
