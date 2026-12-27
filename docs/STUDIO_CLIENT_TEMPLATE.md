# Studio Client Template

This directory structure is a template for creating studio-specific client configurations for the DCC Launcher.

## Directory Structure

```
00_dcc_launcher_profile/
├── client.json           # Main configuration (required)
├── projects/             # Project-specific configurations (optional)
│   └── my_project/
│       └── maya/        # Project Maya files
├── maya/                 # Maya-specific files (optional)
│   ├── scripts/          # Maya startup scripts
│   │   └── userSetup.py  # Executed on Maya startup
│   ├── shelves/          # Custom Maya shelves
│   ├── plug-ins/         # Maya plugins
│   ├── prefs/            # Maya preferences
│   └── modules/          # Maya module files
└── tools/                # Studio tools (optional)
    └── python/           # Python tools and libraries
```

## Creating Your Studio Client

### 1. Create the Directory Structure

Create a new directory **outside** the launcher workspace for your studio client:

```bash
mkdir -p 00_dcc_launcher_profile/maya/scripts
mkdir -p 00_dcc_launcher_profile/maya/shelves
mkdir -p 00_dcc_launcher_profile/maya/plug-ins
mkdir -p 00_dcc_launcher_profile/maya/prefs
mkdir -p 00_dcc_launcher_profile/maya/modules
mkdir -p 00_dcc_launcher_profile/tools/python
mkdir -p 00_dcc_launcher_profile/projects
```

### 2. Create client.json

Create `client.json` with your studio's software configuration:

```json
{
  "_comment": "Your Studio Client Configuration",
  
  "available_software": {
    "Maya": {
      "versions": ["2025", "2026"],
      "environment": {
        "MAYA_APP_DIR": "${CLIENT_DIR}/maya",
        "MAYA_SCRIPT_PATH": "${CLIENT_DIR}/maya/scripts",
        "MAYA_SHELF_PATH": "${CLIENT_DIR}/maya/shelves",
        "MAYA_PLUG_IN_PATH": "${CLIENT_DIR}/maya/plug-ins",
        "MAYA_MODULE_PATH": "${CLIENT_DIR}/maya/modules",
        "PYTHONPATH": "${CLIENT_DIR}/tools/python"
      }
    },
    
    "Substance 3D Painter": {
      "versions": ["2024"],
      "environment": {}
    }
  },
  
  "additional_environment": {
    "_comment": "Global environment variables applied to all software",
    "STUDIO_ROOT": "${CLIENT_DIR}",
    "STUDIO_TOOLS": "${CLIENT_DIR}/tools"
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

### 3. Add Maya Startup Script (Optional)

Create `maya/scripts/userSetup.py` to run Python code when Maya starts:

```python
"""Studio-specific Maya initialization."""
import sys
import os

def setup_studio_environment():
    """Initialize studio tools and settings."""
    studio_tools = os.environ.get('STUDIO_TOOLS')
    if studio_tools:
        python_path = os.path.join(studio_tools, 'python')
        if python_path not in sys.path:
            sys.path.insert(0, python_path)
    
    print("Studio Maya environment loaded")

# Run setup
setup_studio_environment()
```

### 4. Register Client with Launcher

Edit the launcher's `config.json` to add your client:

```json
{
  "clients": {
    "your_studio": {
      "name": "Your Studio Name",
      "path": "W:/studio_configs/00_dcc_launcher_profile"
    }
  },
  
  "software_executables": {
    "Maya": {
      "2025": "C:\\Program Files\\Autodesk\\Maya2025\\bin\\maya.exe",
      "2026": "C:\\Program Files\\Autodesk\\Maya2026\\bin\\maya.exe"
    },
    "Substance 3D Painter": {
      "2024": "C:\\Program Files\\Adobe\\Adobe Substance 3D Painter\\Adobe Substance 3D Painter.exe"
    }
  }
}
```

## Path Variables

The following variables are supported in environment paths:

- `${CLIENT_DIR}` - Resolves to the client directory path
- `${PROJECT_DIR}` - Resolves to the current project directory (only available when project is selected). Shortcuts are followed to the real folder.
- `${DCC_TOOLS_DIR}` - Resolves to the `dcc_tools` clone root from `config.json`
- `${USDKIT_DIR}` - Resolves to the `usdkit` clone root from `config.json`
- `${HOME}` - Resolves to the user's home directory
- `$ENV_VAR` or `${ENV_VAR}` - Resolves to system environment variables

**Example:**
```json
{
  "environment": {
    "MAYA_APP_DIR": "${CLIENT_DIR}/maya",
    "PROJECT_PATH": "${HOME}/Documents/projects",
    "SHARED_DRIVE": "$STUDIO_SHARED_DRIVE/assets"
  }
}
```

## Environment Variable Priority

Environment variables are merged in this order (later overrides earlier):

1. **Global** - From `config.json` → `global_environment`
2. **Software Global** - From `config.json` → `software_global_environment` → `[Software Name]`
3. **Software Version** - From software version-specific settings (if using dict format)
4. **Client** - From `client.json` → `available_software` → `[Software]` → `environment`
5. **Project** - From `client.json` → `projects` → `[project]` → `environment` (highest of the five tiers)

After that merge, launcher-owned clone-root values win. Every launch sets `DCC_TOOLS_DIR` and `USDKIT_DIR` from the `config.json` clone roots. When those roots exist, launch also sets `PXR_AR_DEFAULT_SEARCH_PATH` from LookDevStage2.0 and `GLYPH_DIR` from Glyph.

## Projects

Projects allow you to override environment variables per project:

```json
{
  "projects": {
    "feature_film": {
      "name": "Feature Film 2026",
      "environment": {
        "PROJECT_ROOT": "${PROJECT_DIR}/feature_film",
        "MAYA_PROJECT": "${PROJECT_DIR}/maya",
        "ASSETS_PATH": "${PROJECT_DIR}/assets"
      }
    },
    "commercial": {
      "name": "Commercial Work",
      "environment": {
        "PROJECT_ROOT": "${PROJECT_DIR}/commercial",
        "MAYA_PROJECT": "${PROJECT_DIR}/maya"
      }
    }
  }
}
```

## Version Control

It's recommended to version control your studio client separately from the launcher:

```bash
cd 00_dcc_launcher_profile
git init
git add .
git commit -m "Initial studio client configuration"
```

This allows:
- Studio-specific configuration to evolve independently
- Different teams to maintain their own clients
- Easy rollback of configuration changes
- Sharing clients across multiple launcher installations

## Tips

1. **Separate Concerns**: Keep launcher code in one repo, studio clients in another
2. **Multiple Clients**: Create different clients for different studios or departments
3. **Shared Configs**: Store clients on shared network drives for team access
4. **Custom Tools**: Add studio-specific Python tools in `tools/python/`
5. **Maya Modules**: Place `.mod` files in `maya/modules/` for automatic loading
6. **Projects**: Use projects for per-show environment overrides

## Troubleshooting

**Client not loading:**
- Check that `path` in config.json points to the correct directory
- Ensure `client.json` exists in that directory
- Verify JSON syntax is valid (no trailing commas, proper quotes)

**Software not appearing:**
- Check `available_software` section exists in client.json
- Verify each software has a `versions` array
- Check that software executables are defined in `config.json` → `software_executables`
- Check launcher logs for validation errors

**Environment variables not working:**
- Ensure paths use forward slashes `/` or escaped backslashes `\\`
- Check variable syntax: `${CLIENT_DIR}` not `$CLIENT_DIR`
- Verify environment variable names are correct for your DCC application
- Remember environment priority: project overrides client overrides software global overrides global

**Projects not showing:**
- Verify `projects` section exists in client.json
- Each project must have a `name` field for display
- Projects dropdown appears after Client dropdown in GUI
