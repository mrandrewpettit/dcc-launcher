# DCC Launcher Documentation

## Quick Start

1. **Run the launcher** - It will create `config.json` automatically, including empty `tools` roots
2. **Edit config.json** - Fill in the `dcc_tools`, `usdkit`, LookDevStage2.0, and Glyph roots, then add clients and software paths
3. **Create a client directory** - See template below
4. **Launch!** - Select client, software, version and click Launch
5. **Steam Painter** - Set Launch Options to `"D:\dev\dcc-launcher\steam_launch.cmd" %command%` for each Steam Painter version. See the README Steam section.

## Main Configuration (config.json)

Created automatically at `./config.json`:

```json
{
  "tools": {
    "dcc_tools": "",
    "usdkit": "",
    "LookDevStage2.0": "",
    "Glyph": ""
  },

  "global_environment": {
    "COMPANY_ROOT": "C:/Shared"
  },
  
  "software_global_environment": {
    "Maya": {
      "MAYA_DISABLE_CIP": "1"
    }
  },
  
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

## Client Configuration (client.json)

Create a directory for each client with a `client.json` file:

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
  
  "additional_environment": {
    "STUDIO_ROOT": "${CLIENT_DIR}"
  },
  
  "projects": {
    "my_project": {
      "name": "My Project",
      "environment": {
        "PROJECT_ROOT": "${PROJECT_DIR}/my_project",
        "MAYA_PROJECT": "${PROJECT_DIR}/maya"
      }
    }
  }
}
```

## Path Variables

- `${CLIENT_DIR}` - The client directory path
- `${PROJECT_DIR}` - Resolved current project directory (when selected). Shortcuts are followed.
- `${DCC_TOOLS_DIR}` - `dcc_tools` clone root from `config.json`
- `${USDKIT_DIR}` - `usdkit` clone root from `config.json`
- `${HOME}` - User home directory
- `$ANY_VAR` - System environment variables

## Environment Priority

Variables merge in this order (later overrides earlier):

1. Global (config.json → global_environment)
2. Software Global (config.json → software_global_environment)
3. Software Version (if using dict format)
4. Client (client.json → environment)
5. Project (client.json → projects → environment) **← Highest of the five tiers**

After that merge, launcher-owned clone-root values win. Every launch sets `DCC_TOOLS_DIR` and `USDKIT_DIR` from the `config.json` clone roots. When those roots exist, launch also sets `PXR_AR_DEFAULT_SEARCH_PATH` from LookDevStage2.0 and `GLYPH_DIR` from Glyph.

## Client Directory Structure

```
00_dcc_launcher_profile/
├── client.json       # Required
├── projects/         # Optional - project folders
│   └── my_project/
├── maya/             # Optional - Maya files
│   ├── scripts/
│   └── shelves/
└── tools/            # Optional - custom tools
    └── python/
```

## Full Template

See [STUDIO_CLIENT_TEMPLATE.md](STUDIO_CLIENT_TEMPLATE.md) for complete details.
