import logging
from pathlib import Path
from typing import Dict, List, Optional

from dcc_launcher.constants import (
    KEY_DCC_TOOLS_ROOT,
    KEY_ENVIRONMENT,
    KEY_GLYPH_ROOT,
    KEY_GLOBAL_ENVIRONMENT,
    KEY_LOOKDEV_STAGE_ROOT,
    KEY_SOFTWARE_GLOBAL_ENVIRONMENT,
    KEY_SOFTWARE_EXECUTABLES,
    KEY_TOOLS,
    KEY_USDKIT_ROOT,
    KEY_VERSIONS,
    ENV_DCC_TOOLS_DIR,
    ENV_GLYPH_DIR,
    ENV_PXR_AR_DEFAULT_SEARCH_PATH,
    ENV_USDKIT_DIR,
)
from dcc_launcher.models.profile_manager import ProfileManager, strip_comment_keys
from dcc_launcher.utils.config_loader import ConfigLoader


class LauncherModel:
    """Model for managing software configurations and selections.
    
    Handles loading, validation, and access to available software and versions.
    """
    
    def __init__(self, config_path: Optional[str] = None) -> None:
        """Initialize the launcher model.
        
        Args:
            config_path: Optional path to custom software config JSON file.
                        If not provided, will search standard locations and
                        initialize from template if needed.
        
        Raises:
            FileNotFoundError: If no valid config file is found.
            ValueError: If config has software with no versions.
        """
        self._logger = logging.getLogger(__name__)
        self._client_manager = ProfileManager()
        self._config_loader = ConfigLoader()
        
        # Load config from user location or initialize from template
        config_path_obj = Path(config_path) if config_path else None
        self._base_config = self._config_loader.load_config(config_path_obj)
        
        self._clone_roots = self._read_clone_roots(self._base_config)

        # Extract global environment variables
        self._global_environment = self._base_config.get(KEY_GLOBAL_ENVIRONMENT, {})
        self._software_global_environment = self._base_config.get(KEY_SOFTWARE_GLOBAL_ENVIRONMENT, {})
        self._software_executables = self._base_config.get(KEY_SOFTWARE_EXECUTABLES, {})
        
        # Load clients
        self._client_manager.load_clients(self._base_config)
        
        # Software config comes from the active client, not base config
        self._config_data = {}
        self._softwares = []
        self._curr_software = None
        self._software_versions = []
        self._curr_software_version = None
        
        # Project tracking
        self._projects = []
        self._curr_project = None
        
        self._logger.info("Model initialized")

    def get_clone_roots(self) -> Dict[str, Optional[Path]]:
        """Return configured clone and project roots from config.json."""
        return dict(self._clone_roots)

    def launch_refusal_reason(self) -> Optional[str]:
        """Return why Launch is refused, or None when Launch may proceed."""
        missing_tools = [
            name
            for name in (KEY_DCC_TOOLS_ROOT, KEY_USDKIT_ROOT)
            if not self._root_exists(self._clone_roots.get(name))
        ]
        if missing_tools:
            return (
                "Launch refused until both tool clone roots exist on disk: "
                + ", ".join(missing_tools)
            )
        if self._is_prorigs_maya() and not self._root_exists(
            self._clone_roots.get(KEY_LOOKDEV_STAGE_ROOT)
        ):
            return "Launch refused until the LookDevStage2.0 root exists on disk"
        return None

    def _is_prorigs_maya(self) -> bool:
        client_id = self._client_manager.get_current_client_id() or ""
        software = self._curr_software or ""
        return client_id.lower() == "prorigs" and software.lower() == "maya"

    @staticmethod
    def _root_exists(path: Optional[Path]) -> bool:
        return path is not None and path.is_dir()

    @staticmethod
    def _read_clone_roots(config_data: dict) -> Dict[str, Optional[Path]]:
        tools = config_data.get(KEY_TOOLS, {}) or {}
        roots = {}
        for key in (
            KEY_DCC_TOOLS_ROOT,
            KEY_USDKIT_ROOT,
            KEY_LOOKDEV_STAGE_ROOT,
            KEY_GLYPH_ROOT,
        ):
            value = tools.get(key, "")
            roots[key] = Path(value) if value else None
        return roots

    def get_softwares(self) -> List[str]:
        """Get list of all available software names."""
        return self._softwares

    def get_software_versions(self) -> List[str]:
        """Get list of versions for currently selected software."""
        return self._software_versions

    def get_current_software(self) -> Optional[str]:
        """Get the currently selected software name."""
        return self._curr_software

    def get_current_software_version(self) -> Optional[str]:
        """Get the currently selected software version."""
        return self._curr_software_version

    def get_executable_path(self) -> Optional[str]:
        """Get the executable path for the currently selected software and version.
        
        Looks up executable in this order:
        1. Profile-specific override (in profile.json versions dict)
        2. Global executables (in config.json software_executables)
        
        Returns:
            Executable path as string, or None if no selection or path not configured
        """
        if not self._curr_software or not self._curr_software_version:
            return None
        
        try:
            software_data = self._config_data[self._curr_software]
            versions = software_data.get('versions', {})
            
            # Check if versions is a dict (old format with possible overrides)
            if isinstance(versions, dict):
                version_data = versions.get(self._curr_software_version)
                # If version_data is a dict, check for executable override
                if isinstance(version_data, dict) and 'executable' in version_data:
                    return version_data['executable']
            
            # Look up in global software_executables (works for both list and dict formats)
            if self._curr_software in self._software_executables:
                software_exes = self._software_executables[self._curr_software]
                if self._curr_software_version in software_exes:
                    return software_exes[self._curr_software_version]
            
            self._logger.warning(
                "No executable found for %s %s", 
                self._curr_software, 
                self._curr_software_version
            )
            return None
            
        except (KeyError, TypeError) as e:
            self._logger.warning(
                "Error getting executable for %s %s: %s", 
                self._curr_software, 
                self._curr_software_version,
                e
            )
            return None

    def get_environment_variables(self) -> Dict[str, str]:
        """Get environment variables for the currently selected software and version.
        
        Merges environment variables in this order (later overrides earlier):
        1. Global environment (from config.json)
        2. Software-specific global environment (from config.json)
        3. Software version environment (from client.json)
        4. Client-specific environment (from client.json)
        5. Project-specific environment (from client.json, highest of the five tiers)

        After that merge, launcher-owned clone-root values win:
        every launch sets DCC_TOOLS_DIR and USDKIT_DIR from config clone roots;
        PXR_AR_DEFAULT_SEARCH_PATH and GLYPH_DIR come from those roots when they exist.
        
        Returns:
            Dict of environment variable names to values, empty dict if none configured
        """
        if not self._curr_software or not self._curr_software_version:
            return {}
        
        env_vars = {}
        dcc_tools_root = self._clone_roots.get(KEY_DCC_TOOLS_ROOT)
        usdkit_root = self._clone_roots.get(KEY_USDKIT_ROOT)
        if dcc_tools_root:
            env_vars[ENV_DCC_TOOLS_DIR] = str(dcc_tools_root)
        if usdkit_root:
            env_vars[ENV_USDKIT_DIR] = str(usdkit_root)
        
        # 1. Global environment (applies to all software)
        env_vars.update(strip_comment_keys(self._global_environment))
        
        # 2. Software-specific global environment (applies to this software across all clients)
        env_vars.update(strip_comment_keys(self._software_global_environment.get(self._curr_software, {})))
        
        # 3. Software version-specific environment (only for the dict versions format)
        versions = self._config_data.get(self._curr_software, {}).get(KEY_VERSIONS, {})
        if isinstance(versions, dict):
            version_config = versions.get(self._curr_software_version)
            if isinstance(version_config, dict):
                env_vars.update(strip_comment_keys(version_config.get(KEY_ENVIRONMENT, {})))
        
        # 4. Client environment
        env_vars.update(self._client_manager.get_client_environment(self._curr_software))
        
        # 5. Project environment (highest priority)
        if self._curr_project:
            env_vars.update(self._client_manager.get_project_environment(self._curr_project))

        env_vars = self._client_manager.resolve_path_variables(
            env_vars,
            self._curr_project,
            dcc_tools_dir=self._clone_roots.get(KEY_DCC_TOOLS_ROOT),
            usdkit_dir=self._clone_roots.get(KEY_USDKIT_ROOT),
        )
        env_vars.update(self._clone_root_environment())
        self._logger.debug("Resolved environment: %s", env_vars)
        
        return env_vars

    def _clone_root_environment(self) -> Dict[str, str]:
        """Launcher-owned env vars derived from configured clone roots."""
        env_vars = {}
        dcc_tools_root = self._clone_roots.get(KEY_DCC_TOOLS_ROOT)
        usdkit_root = self._clone_roots.get(KEY_USDKIT_ROOT)
        lookdev_root = self._clone_roots.get(KEY_LOOKDEV_STAGE_ROOT)
        glyph_root = self._clone_roots.get(KEY_GLYPH_ROOT)
        if dcc_tools_root:
            env_vars[ENV_DCC_TOOLS_DIR] = str(dcc_tools_root)
        if usdkit_root:
            env_vars[ENV_USDKIT_DIR] = str(usdkit_root)
        if self._root_exists(lookdev_root):
            env_vars[ENV_PXR_AR_DEFAULT_SEARCH_PATH] = str(lookdev_root)
        if self._root_exists(glyph_root):
            env_vars[ENV_GLYPH_DIR] = str(glyph_root)
        return env_vars

    def set_current_software(self, software: str) -> bool:
        """Set the current software selection.
        
        Supports two version formats in client.json:
        - Array: "versions": ["2024", "2025"]
        - Dict: "versions": {"2024": {"executable": "..."}, "2025": {}}
        
        Args:
            software: Name of the software to select
            
        Returns:
            True if software exists and was selected, False otherwise
        """
        if software in self._config_data:
            self._curr_software = software
            software_data = self._config_data[software]
            
            # Extract version numbers - support both array and dict formats
            if KEY_VERSIONS in software_data:
                versions = software_data[KEY_VERSIONS]
                
                if isinstance(versions, list):
                    # New format: simple array of version strings
                    self._software_versions = versions
                elif isinstance(versions, dict):
                    # Old format: dict with version keys
                    self._software_versions = list(versions.keys())
                else:
                    self._software_versions = []
            else:
                self._software_versions = []
            
            # Only set version if versions are available
            if self._software_versions:
                self._curr_software_version = self._software_versions[0]
            else:
                self._curr_software_version = None
            return True
        return False

    def set_current_software_version(self, version: str) -> bool:
        """Set the current version selection.
        
        Args:
            version: Version string to select
            
        Returns:
            True if version exists and was selected, False otherwise
        """
        if version in self._software_versions:
            self._curr_software_version = version
            return True
        return False
    
    # Project management methods
    
    def get_projects(self) -> List[str]:
        """Get list of available project names.
        
        Returns:
            List of project name strings
        """
        return self._projects
    
    def get_project_display_name(self, project_key: str) -> Optional[str]:
        """Get the display name for a project.
        
        Args:
            project_key: The project key/ID
            
        Returns:
            Display name for the project or the key if no display name found
        """
        display_name = self._client_manager.get_project_display_name(project_key)
        return display_name if display_name else project_key
    
    def get_current_project(self) -> Optional[str]:
        """Get the currently selected project.
        
        Returns:
            Current project name or None if no project selected
        """
        return self._curr_project
    
    def set_current_project(self, project: Optional[str]) -> bool:
        """Set the current project selection.
        
        Args:
            project: Project name to select, or None to deselect
            
        Returns:
            True if project was successfully set (or cleared), False if project doesn't exist
        """
        if project is None:
            self._curr_project = None
            return True
        
        if project in self._projects:
            self._curr_project = project
            self._logger.info("Project set to: %s", project)
            return True
        
        self._logger.warning("Project not found: %s", project)
        return False
    
    # Client management methods
    
    def get_clients(self) -> List[str]:
        """Get list of available client IDs.
        
        Returns:
            List of client identifier strings
        """
        return self._client_manager.get_client_ids()
    
    def get_client_name(self, client_id: str) -> Optional[str]:
        """Get display name for a client.
        
        Args:
            client_id: Client identifier
            
        Returns:
            Client display name or None if not found
        """
        client_info = self._client_manager.get_client_info(client_id)
        return client_info.get('name') if client_info else None
    
    def get_current_client(self) -> Optional[str]:
        """Get the currently active client ID.
        
        Returns:
            Current client ID or None if no client set
        """
        return self._client_manager.get_current_client_id()
    
    def set_current_client(self, client_id: str) -> bool:
        """Set the active client and reload software config.
        
        Args:
            client_id: Client identifier to activate
            
        Returns:
            True if client was successfully set, False otherwise
        """
        if self._client_manager.set_current_client(client_id):
            # Reload software config from the new client
            self._config_data = self._client_manager.get_available_software()
            
            # Validate the software config
            empty_software = []
            for name, software_data in self._config_data.items():
                # Skip comment fields
                if name.startswith('_'):
                    continue
                    
                if not isinstance(software_data, dict) or KEY_VERSIONS not in software_data:
                    empty_software.append(name)
                elif not software_data[KEY_VERSIONS] or len(software_data[KEY_VERSIONS]) == 0:
                    empty_software.append(name)
            
            if empty_software:
                self._logger.error("Client %s has software with no versions: %s", 
                                 client_id, empty_software)
                return False
            
            # Update software list (filter out comment fields)
            self._softwares = [k for k in self._config_data.keys() if not k.startswith('_')]
            self._curr_software = None
            self._software_versions = []
            self._curr_software_version = None
            
            # Load projects from client
            self._projects = self._client_manager.get_project_names()
            self._curr_project = None
            
            self._logger.info("Client '%s' loaded with %d software options and %d projects", 
                            client_id, len(self._softwares), len(self._projects))
            return True
        return False