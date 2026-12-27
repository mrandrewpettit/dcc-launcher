# DCC Launcher

Launch Maya, Substance 3D Painter, and other DCC apps with custom environment configurations per client/project.

[![Python](https://img.shields.io/badge/python-3.10+-blue)]()
[![License](https://img.shields.io/badge/license-MIT-blue)]()

## Features

- **Multi-Client** - Switch between studio/freelance configurations
- **Per-Project Environments** - Override variables per show/project
- **5-Tier Environment System** - Global → Software → Version → Client → Project
- **Path Variables** - `${CLIENT_DIR}`, `${PROJECT_DIR}`, `${DCC_TOOLS_DIR}`, `${USDKIT_DIR}`, `${HOME}`
- **Simple Configuration** - JSON files, no code changes needed

## Installation

```bash
git clone <repository-url>
cd dcc_launcher
python -m venv .venv
.venv\Scripts\activate
pip install -e .
```

## Quick Start

### 1. Run Launcher (First Time)

```bash
python -m dcc_launcher
```

This creates `config.json` automatically, including empty `tools` roots.

### 2. Configure Clients, clone roots, and Software

Edit `config.json`. Fill in the machine-local clone roots before launching:

```json
{
  "tools": {
    "dcc_tools": "",
    "usdkit": "",
    "LookDevStage2.0": "",
    "Glyph": ""
  }
}
```

Then configure clients and software:

```json
{
  "software_executables": {
    "Maya": {
      "2026": "C:\\Program Files\\Autodesk\\Maya2026\\bin\\maya.exe"
    },
    "Substance 3D Painter": {
      "2024": "C:\\Program Files\\Adobe\\Adobe Substance 3D Painter\\Adobe Substance 3D Painter.exe"
    }
  },
  
  "clients": {
    "my_studio": {
      "name": "My Studio",
      "path": "D:/work/my_studio/00_dcc_launcher_profile"
    }
  }
}
```

### 3. Create Client Directory

Create `D:/work/my_studio/00_dcc_launcher_profile/client.json`:

```json
{
  "available_software": {
    "Maya": {
      "versions": ["2026"],
      "environment": {
        "MAYA_APP_DIR": "${CLIENT_DIR}/maya",
        "MAYA_SCRIPT_PATH": "${CLIENT_DIR}/maya/scripts"
      }
    }
  },
  
  "projects": {
    "feature_film": {
      "name": "Feature Film 2026",
      "environment": {
        "PROJECT_ROOT": "${PROJECT_DIR}/feature_film",
        "MAYA_PROJECT": "${PROJECT_DIR}/maya"
      }
    }
  }
}
```

### 4. Launch!

Select client → project → software → version → click Launch

## Configuration Structure

```
dcc_launcher/                      # Launcher code
├── config.json                    # Global config (auto-created)
└── src/

work/my_studio/
├── 00_dcc_launcher_profile/
│   ├── client.json                # Client config
│   ├── maya/
│   │   ├── scripts/               # Maya scripts
│   │   └── shelves/               # Maya shelves
│   └── tools/
│       └── python/                # Custom tools
└── projects/
    └── feature_film/              # Project files
        └── maya/
```

## Environment Priority

Variables merge in order (later overrides earlier):

1. **Global** - `config.json` → `global_environment`
2. **Software Global** - `config.json` → `software_global_environment`
3. **Software Version** - Version-specific settings
4. **Client** - `client.json` → `available_software` → environment
5. **Project** - `client.json` → `projects` → environment (highest of the five tiers)

After that merge, launcher-owned clone-root values win. Every launch sets `DCC_TOOLS_DIR` and `USDKIT_DIR` from the `config.json` clone roots. When those roots exist, launch also sets `PXR_AR_DEFAULT_SEARCH_PATH` from LookDevStage2.0 and `GLYPH_DIR` from Glyph.

## Path Variables

- `${CLIENT_DIR}` - Client directory path
- `${PROJECT_DIR}` - resolved `<client_parent>/projects/<project_name>`
- `${DCC_TOOLS_DIR}` - `dcc_tools` clone root from `config.json`
- `${USDKIT_DIR}` - `usdkit` clone root from `config.json`
- `${HOME}` - User home directory
- `$ENV_VAR` - System environment variables

## Automatic Environment Variables

When launching software with a project selected, these environment variables are automatically set:

- `PROJECT_DIR` - Resolved path to the selected project directory. Shortcuts are followed, so a `projects/my_project` junction becomes the real show folder.

Every launch also sets:

- `DCC_TOOLS_DIR` - `dcc_tools` clone root from `config.json`
- `USDKIT_DIR` - `usdkit` clone root from `config.json`
- `PXR_AR_DEFAULT_SEARCH_PATH` - LookDevStage2.0 root, when that root exists
- `GLYPH_DIR` - Glyph root, when that root exists

Launch is refused until both tool clone roots exist on disk. ProRigs Maya also requires the LookDevStage2.0 root. Painter ignores that root. A missing Glyph root never blocks Launch. The launcher window still opens when a path is missing so `config.json` can be edited.

## Steam applications

Steam starts the app itself, so environment variables set by the launcher do not reach a Steam build such as Substance 3D Painter. Each Steam launch writes the current client and project environment to `tmp/steam_session.json`. Steam must run the wrapper once per installed Painter version:

```
"D:\dev\dcc-launcher\steam_launch.cmd" %command%
```

Set that command in Steam Library → right-click the app → Properties → General → Launch Options. Use the same wrapper for Painter 2024 and Painter 2026. The command stays the same when you switch client or project. Restart Steam after pasting it.

A Steam-only launch, with no fresh session file, starts Painter with no pipeline environment. If Painter is already open, quit it before launching again from the DCC Launcher.

### Opting Into Shared Tools

Clients opt into the shared tools by adding clone-root paths to their environment blocks:

```json
{
  "additional_environment": {
    "PYTHONPATH": "${DCC_TOOLS_DIR}/python;${CLIENT_DIR}/python"
  }
}
```

A usdkit Maya module client can set `"MAYA_MODULE_PATH": "${USDKIT_DIR}"`.

### Local client.json edits

Apply these two machine-local `client.json` edits yourself. Those client profiles stay out of this repo.

- [ ] RandyBishop Maya: set `PYTHONPATH` to `${DCC_TOOLS_DIR}/python`
- [ ] AndrewPettit LookDevStage2.0: set `MAYA_MODULE_PATH` to `${USDKIT_DIR}`

## Examples

### Global License Server

`config.json`:
```json
{
  "global_environment": {
    "COMPANY_LICENSE_SERVER": "license.company.com"
  }
}
```

### Software-Specific Global

`config.json`:
```json
{
  "software_global_environment": {
    "Maya": {
      "MAYA_DISABLE_CIP": "1",
      "MAYA_DISABLE_CER": "1"
    }
  }
}
```

### Client-Specific Paths

`client.json`:
```json
{
  "available_software": {
    "Maya": {
      "versions": ["2026"],
      "environment": {
        "MAYA_SCRIPT_PATH": "${CLIENT_DIR}/maya/scripts",
        "PYTHONPATH": "${CLIENT_DIR}/tools/python"
      }
    }
  }
}
```

### Project-Specific Override

`client.json`:
```json
{
  "projects": {
    "vfx_show": {
      "name": "VFX Show",
      "environment": {
        "PROJECT_ROOT": "${PROJECT_DIR}/vfx_show",
        "MAYA_PROJECT": "${PROJECT_DIR}/maya",
        "SHOT_PATH": "${PROJECT_DIR}/shots"
      }
    }
  }
}
```

## Version Formats

### Array Format (Simple)
```json
{
  "Maya": {
    "versions": ["2025", "2026"]
  }
}
```

### Dict Format (Advanced)
```json
{
  "Maya": {
    "versions": {
      "2026": {
        "environment": {
          "MAYA_2026_SPECIFIC": "value"
        }
      }
    }
  }
}
```

## Project Structure

```
dcc_launcher/
├── src/dcc_launcher/
│   ├── models/              # Data models
│   │   ├── launcher_model.py
│   │   └── profile_manager.py
│   ├── views/               # GUI
│   │   └── launcher_main_window.py
│   ├── controllers/         # Logic
│   │   └── launcher_controller.py
│   ├── services/            # External interactions
│   │   ├── software_launcher.py
│   │   └── steam_session.py
├── steam_launch.cmd                 # Steam launch-option wrapper
├── steam_launch.py
│   ├── utils/               # Configuration loading
│   │   └── config_loader.py
│   ├── templates/           # Config templates
│   │   └── config.json.template
│   ├── resources/           # Icons and images
│   ├── constants.py
│   └── __main__.py
├── docs/
│   ├── QUICK_START.md               # Quick start guide
│   └── STUDIO_CLIENT_TEMPLATE.md    # Full template
├── config.json                      # Auto-created on first run
└── pyproject.toml
```

## Shared Tools

Record the `dcc_tools` and `usdkit` clone roots in machine-local `config.json`. Clients opt in with `${DCC_TOOLS_DIR}` and `${USDKIT_DIR}`. Launch is refused until both clone roots exist on disk.

- [dcc-tools](https://github.com/mrandrewpettit/dcc-tools): pipeline-agnostic Python helpers (`dcc_tools`)
- [usdkit](https://github.com/mrandrewpettit/usdkit): USD asset toolkit packaged as a Maya module

## Documentation

- **Quick Start**: [docs/QUICK_START.md](docs/QUICK_START.md)
- **Full Template**: [docs/STUDIO_CLIENT_TEMPLATE.md](docs/STUDIO_CLIENT_TEMPLATE.md)

## Development

### Run Launcher

```bash
python -m dcc_launcher
```

### Log Levels

```bash
python -m dcc_launcher --log-level DEBUG
```

### Tests

```bash
.\.venv\Scripts\python.exe -m pytest tests
```

### Package Structure

- `models/` - Data and business logic
- `views/` - GUI (PySide2/Qt)
- `controllers/` - Connects models and views
- `services/` - External interactions (launching software)
- `utils/` - Configuration loading

## Troubleshooting

**Client not loading:**
- Check `path` in `config.json` points to correct directory
- Ensure `client.json` exists in that directory
- Verify JSON syntax (no trailing commas)

**Software not appearing:**
- Check `software_executables` in `config.json`
- Verify `versions` array exists in `client.json`
- Check software is in `available_software`

**Launch fails:**
- Verify executable path exists
- Check environment variable syntax
- Look for errors in console output

**Steam Painter has no plugin or old library path:**
- Confirm Launch Options are `"D:\dev\dcc-launcher\steam_launch.cmd" %command%`
- Launch Painter from the DCC Launcher, not from Steam alone
- Quit an already-open Painter before launching again

**Projects not showing:**
- Verify `projects` section in `client.json`
- Each project needs a `name` field
- Projects appear after selecting a client

## License

MIT License - see LICENSE file for details
