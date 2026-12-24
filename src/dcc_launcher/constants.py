"""Constants for the DCC Launcher application."""

import os
from pathlib import Path

# Configuration file names
LAUNCHER_CONFIG_FILENAME = "config.json"
CLIENT_CONFIG_FILENAME = "client.json"

# Environment variables
ENV_CONFIG_PATH = "DCC_LAUNCHER_CONFIG"
ENV_TOOLS_DIR = "DCC_TOOLS_DIR"
ENV_USDKIT_DIR = "USDKIT_DIR"
ENV_PXR_AR_DEFAULT_SEARCH_PATH = "PXR_AR_DEFAULT_SEARCH_PATH"
ENV_GLYPH_DIR = "GLYPH_DIR"
ENV_PROJECT_DIR = "PROJECT_DIR"

# Global tools folder (sibling of src/ in the launcher root)
TOOLS_FOLDER_NAME = "tools"

def get_tools_dir() -> Path:
    """Get path to the global tools directory shipped with the launcher."""
    return Path(__file__).resolve().parents[2] / TOOLS_FOLDER_NAME

# Default config locations (search order)
def get_config_search_paths() -> list:
    """Get ordered list of paths to search for config file."""
    paths = []
    
    # 1. Environment variable path
    if ENV_CONFIG_PATH in os.environ:
        env_path = Path(os.environ[ENV_CONFIG_PATH])
        if env_path.is_dir():
            paths.append(env_path / LAUNCHER_CONFIG_FILENAME)
        else:
            paths.append(env_path)
    
    # 2. Current working directory
    paths.append(Path.cwd() / LAUNCHER_CONFIG_FILENAME)
    
    # 3. Project root (one level up from cwd)
    paths.append(Path.cwd().parent / LAUNCHER_CONFIG_FILENAME)
    
    return paths

def get_template_config_path() -> Path:
    """Get path to bundled template config."""
    return Path(__file__).parent / "templates" / f"{LAUNCHER_CONFIG_FILENAME}.template"

def get_default_config_location() -> Path:
    """Get default location where config should be created."""
    return Path.cwd() / LAUNCHER_CONFIG_FILENAME

# Configuration keys
KEY_TOOLS = "tools"
KEY_DCC_TOOLS_ROOT = "dcc_tools"
KEY_USDKIT_ROOT = "usdkit"
KEY_LOOKDEV_STAGE_ROOT = "LookDevStage2.0"
KEY_GLYPH_ROOT = "Glyph"
KEY_CLIENTS = "clients"
KEY_GLOBAL_ENVIRONMENT = "global_environment"
KEY_SOFTWARE_GLOBAL_ENVIRONMENT = "software_global_environment"
KEY_SOFTWARE_EXECUTABLES = "software_executables"
KEY_AVAILABLE_SOFTWARE = "available_software"
KEY_VERSIONS = "versions"
KEY_ENVIRONMENT = "environment"
KEY_PROJECTS = "projects"
KEY_PROJECT_NAME = "name"

# Path resolution constants
PROJECTS_FOLDER_NAME = "projects"
KEY_ADDITIONAL_ENVIRONMENT = "additional_environment"
KEY_CLIENT_NAME = "name"
KEY_CLIENT_PATH = "path"

# Path variable templates
VAR_CLIENT_DIR = "${CLIENT_DIR}"
VAR_PROJECT_DIR = "${PROJECT_DIR}"
VAR_HOME = "${HOME}"
VAR_TOOLS_DIR = "${TOOLS_DIR}"
VAR_DCC_TOOLS_DIR = "${DCC_TOOLS_DIR}"
VAR_USDKIT_DIR = "${USDKIT_DIR}"

# Logging defaults
DEFAULT_LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
