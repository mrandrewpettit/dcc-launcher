"""Client configuration management for studio-specific settings.

This module manages client configurations (formerly called profiles) including:
- Loading client.json files from configured studio locations
- Environment variable resolution with path variable substitution
- Project-specific environment overrides
- Software availability per client

Note: The class is named ProfileManager for backward compatibility, but it manages
'client' configurations throughout the application.
"""

import json
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Any

from dcc_launcher.constants import (
    CLIENT_CONFIG_FILENAME,
    KEY_CLIENTS,
    KEY_AVAILABLE_SOFTWARE,
    KEY_ADDITIONAL_ENVIRONMENT,
    KEY_CLIENT_PATH,
    KEY_PROJECTS,
    KEY_PROJECT_NAME,
    KEY_ENVIRONMENT,
    VAR_CLIENT_DIR,
    VAR_DCC_TOOLS_DIR,
    VAR_HOME,
    VAR_PROJECT_DIR,
    VAR_TOOLS_DIR,
    VAR_USDKIT_DIR,
    ENV_PROJECT_DIR,
    PROJECTS_FOLDER_NAME,
    get_tools_dir,
)


class ProfileManager:
    """Manages client configurations and environment variable resolution."""
    
    def __init__(self) -> None:
        """Initialize the client manager."""
        self._logger = logging.getLogger(__name__)
        self._clients: Dict[str, Dict[str, Any]] = {}
        self._current_client_id: Optional[str] = None
        self._client_data: Optional[Dict[str, Any]] = None
    
    def load_clients(self, config_data: Dict[str, Any]) -> None:
        """Load available clients from launcher config.
        
        Args:
            config_data: Launcher configuration containing clients section
            
        Raises:
            ValueError: If no clients are configured or no clients have paths
        """
        self._clients = config_data.get(KEY_CLIENTS, {})
        
        # Filter out comment fields
        self._clients = {k: v for k, v in self._clients.items() if not k.startswith('_')}
        
        if not self._clients:
            raise ValueError(
                "No clients configured. At least one client is required. "
                "Please add clients to config.json"
            )
        
        # Validate at least one client has a path
        clients_with_paths = [
            cid for cid, info in self._clients.items() 
            if info.get('path')
        ]
        
        if not clients_with_paths:
            raise ValueError(
                "No valid clients found. At least one client must have a 'path' configured. "
                "Clients without paths cannot be used."
            )
        
        self._logger.info("Loaded %d client(s): %s", 
                         len(self._clients), list(self._clients.keys()))
    
    def get_client_ids(self) -> List[str]:
        """Get list of available client IDs."""
        return list(self._clients.keys())
    
    def get_client_info(self, client_id: str) -> Optional[Dict[str, Any]]:
        """Get client information.
        
        Args:
            client_id: Client identifier
            
        Returns:
            Client info dict or None if not found
        """
        return self._clients.get(client_id)
    
    def set_current_client(self, client_id: str) -> bool:
        """Set the active client and load its configuration.
        
        Args:
            client_id: Client identifier to activate
            
        Returns:
            True if client was successfully set, False otherwise
        """
        if client_id not in self._clients:
            self._logger.error("Client not found: %s", client_id)
            return False
        
        self._current_client_id = client_id
        client_info = self._clients[client_id]
        
        # Clients must have a path
        if not client_info.get(KEY_CLIENT_PATH):
            self._logger.error("Client '%s' has no path configured", client_id)
            return False
        
        client_path = Path(client_info[KEY_CLIENT_PATH]) / CLIENT_CONFIG_FILENAME
        try:
            self._client_data = self._load_client_file(client_path)
            self._logger.info("Loaded client '%s' from: %s", 
                            client_id, client_path)
            return True
        except Exception as e:
            self._logger.error("Failed to load client %s: %s", client_id, e)
            self._client_data = None
            return False
    
    def _load_client_file(self, client_path: Path) -> Dict[str, Any]:
        """Load and parse client JSON file.
        
        Args:
            client_path: Path to client.json
            
        Returns:
            Parsed client data
            
        Raises:
            FileNotFoundError: If client file doesn't exist
            json.JSONDecodeError: If client file is invalid JSON
        """
        if not client_path.exists():
            raise FileNotFoundError(f"Client file not found: {client_path}")
        
        with open(client_path, 'r') as f:
            return json.load(f)
    
    def get_current_client_id(self) -> Optional[str]:
        """Get the currently active client ID."""
        return self._current_client_id
    
    def get_available_software(self) -> Dict[str, Any]:
        """Get available software configuration from current client.
        
        Returns:
            Dict of software configurations, empty dict if no client loaded
        """
        if not self._client_data:
            return {}
        
        return self._client_data.get(KEY_AVAILABLE_SOFTWARE, {})
    
    def get_client_environment(self, software: Optional[str] = None) -> Dict[str, str]:
        """Get unresolved environment variables for current client.
        
        Args:
            software: Optional software name for software-specific vars
            
        Returns:
            Dict of environment variable names to raw values
        """
        if not self._client_data:
            return {}
        
        env_vars = {}
        
        # Add software-specific environment from available_software section
        if software:
            available_software = self._client_data.get(KEY_AVAILABLE_SOFTWARE, {})
            software_config = available_software.get(software, {})
            env_vars.update(strip_comment_keys(software_config.get(KEY_ENVIRONMENT, {})))
        
        # Add global additional environment
        env_vars.update(strip_comment_keys(self._client_data.get(KEY_ADDITIONAL_ENVIRONMENT, {})))
        
        return env_vars
    
    def get_project_names(self) -> List[str]:
        """Get list of available project names from current client.
        
        Returns:
            List of project names, empty list if no client loaded or no projects
        """
        if not self._client_data:
            return []
        
        projects = self._client_data.get(KEY_PROJECTS, {})
        # Filter out comment fields
        return [k for k in projects.keys() if not k.startswith('_')]
    
    def get_project_display_name(self, project_key: str) -> Optional[str]:
        """Get the display name for a project.
        
        Args:
            project_key: The project key/ID
            
        Returns:
            Display name from the project config, or None if not found
        """
        if not self._client_data:
            return None
        
        projects = self._client_data.get(KEY_PROJECTS, {})
        project_config = projects.get(project_key, {})
        return project_config.get(KEY_PROJECT_NAME)
    
    def get_project_environment(self, project_name: str) -> Dict[str, str]:
        """Get unresolved environment variables for a specific project.
        
        Args:
            project_name: Name of the project
            
        Returns:
            Dict of environment variable names to raw values, empty dict if not found
        """
        if not self._client_data:
            return {}
        
        projects = self._client_data.get(KEY_PROJECTS, {})
        project_config = projects.get(project_name, {})
        return strip_comment_keys(project_config.get(KEY_ENVIRONMENT, {}))
    
    def resolve_path_variables(
        self,
        env_vars: Dict[str, str],
        project_name: Optional[str],
        dcc_tools_dir: Optional[Path] = None,
        usdkit_dir: Optional[Path] = None,
    ) -> Dict[str, str]:
        """Set PROJECT_DIR and resolve path variables in every value of a merged environment.
        
        Args:
            env_vars: Merged environment with raw values
            project_name: Selected project key, or None if no project is selected
            
        Returns:
            New dict with all values resolved
        """
        client_dir = self._get_client_directory()
        projects_dir = self._get_projects_directory()
        project_dir = projects_dir / project_name if projects_dir and project_name else None
        
        resolved = dict(env_vars)
        if project_dir:
            resolved[ENV_PROJECT_DIR] = str(project_dir)
        
        for key, value in resolved.items():
            resolved[key] = self._resolve_value(
                value, client_dir, project_dir, dcc_tools_dir, usdkit_dir
            )
        
        return resolved

    def _get_projects_directory(self) -> Optional[Path]:
        """Get the projects directory for the current client.
        
        Projects directory is one level up from client directory,
        then into 'projects' folder.
        
        Returns:
            Path to projects directory or None if no client set
        """
        client_dir = self._get_client_directory()
        if not client_dir:
            return None
        
        # Go up one level from client directory, then into projects
        return client_dir.parent / PROJECTS_FOLDER_NAME
    
    def _get_client_directory(self) -> Optional[Path]:
        """Get the directory path of the current client."""
        if not self._current_client_id:
            return None
        
        client_info = self._clients.get(self._current_client_id, {})
        client_path = client_info.get(KEY_CLIENT_PATH)
        
        return Path(client_path) if client_path else None
    
    def _resolve_value(
        self,
        value: str,
        client_dir: Optional[Path],
        project_dir: Optional[Path],
        dcc_tools_dir: Optional[Path] = None,
        usdkit_dir: Optional[Path] = None,
    ) -> str:
        """Resolve path variables in a single environment value.
        
        Supports:
        - ${PROJECT_DIR}: Selected project directory path
        - ${CLIENT_DIR}: Client directory path
        - ${TOOLS_DIR}: Global launcher tools directory
        - ${DCC_TOOLS_DIR}: dcc_tools clone root
        - ${USDKIT_DIR}: usdkit clone root
        - ${HOME}: User home directory
        - System environment variables (${VAR_NAME} or $VAR_NAME)
        
        Args:
            value: Raw environment value
            client_dir: Client directory for ${CLIENT_DIR} resolution
            project_dir: Project directory for ${PROJECT_DIR} resolution
            dcc_tools_dir: Configured dcc_tools clone root
            usdkit_dir: Configured usdkit clone root
            
        Returns:
            Resolved value, with path separators normalized if it looks like a path
        """
        if not isinstance(value, str):
            return value
        
        replacements = {
            VAR_PROJECT_DIR: project_dir,
            VAR_CLIENT_DIR: client_dir,
            VAR_TOOLS_DIR: get_tools_dir(),
            VAR_DCC_TOOLS_DIR: dcc_tools_dir,
            VAR_USDKIT_DIR: usdkit_dir,
            VAR_HOME: Path.home(),
        }
        result = value
        for variable, path in replacements.items():
            if path and variable in result:
                result = result.replace(variable, str(path))
        
        result = os.path.expandvars(result)
        
        # Only normalize path-like values; URLs, plain values and empty strings must pass through
        if '://' not in result and ('/' in result or '\\' in result):
            result = str(Path(result))
        
        return result


def strip_comment_keys(env: Dict[str, Any]) -> Dict[str, Any]:
    """Return env without '_'-prefixed comment keys."""
    return {key: value for key, value in env.items() if not key.startswith('_')}
