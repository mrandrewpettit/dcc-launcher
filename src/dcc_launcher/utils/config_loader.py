"""Configuration file loading and initialization utilities."""

import json
import logging
import shutil
from pathlib import Path
from typing import Optional, Dict, Any

from dcc_launcher.constants import (
    get_config_search_paths,
    get_template_config_path,
    get_default_config_location,
)


class ConfigLoader:
    """Handles locating, loading, and initializing user configuration files."""
    
    def __init__(self):
        """Initialize the config loader."""
        self._logger = logging.getLogger(__name__)
    
    def find_config(self) -> Optional[Path]:
        """Find user config file in search paths.
        
        Returns:
            Path to config file if found, None otherwise
        """
        search_paths = get_config_search_paths()
        
        for path in search_paths:
            if path.exists():
                self._logger.info(f"Found config at: {path}")
                return path
            else:
                self._logger.debug(f"Config not found at: {path}")
        
        return None
    
    def load_config(self, config_path: Optional[Path] = None) -> Dict[str, Any]:
        """Load configuration from file or initialize from template.
        
        Args:
            config_path: Optional explicit config path. If not provided,
                        will search standard locations.
        
        Returns:
            Parsed configuration data
            
        Raises:
            FileNotFoundError: If no config found and template doesn't exist
            json.JSONDecodeError: If config file is invalid JSON
        """
        # Use explicit path or search for config
        if config_path:
            target_path = config_path
        else:
            found_path = self.find_config()
            if found_path:
                target_path = found_path
            else:
                # No config found - initialize from template
                target_path = self._initialize_config()
        
        # Load and parse config
        self._logger.info(f"Loading config from: {target_path}")
        with open(target_path, 'r') as f:
            return json.load(f)
    
    def _initialize_config(self) -> Path:
        """Initialize user config from template on first run.
        
        Returns:
            Path to newly created config file
            
        Raises:
            FileNotFoundError: If template doesn't exist
        """
        template_path = get_template_config_path()
        target_path = get_default_config_location()
        
        if not template_path.exists():
            raise FileNotFoundError(
                f"Template config not found at: {template_path}. "
                "Package installation may be corrupted."
            )
        
        self._logger.info(f"No config found. Initializing from template...")
        self._logger.info(f"Template: {template_path}")
        self._logger.info(f"Target: {target_path}")
        
        # Create target directory
        target_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Copy template to target
        shutil.copy2(template_path, target_path)
        
        self._logger.info(f"Config initialized at: {target_path}")
        self._logger.warning(
            "IMPORTANT: Please edit the configuration file to set up your clients:\n"
            f"  {target_path}\n"
            "The launcher will not work until clients are properly configured."
        )
        
        return target_path
