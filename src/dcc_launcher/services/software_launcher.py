"""Service for launching external software applications."""

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, Optional


class SoftwareLauncher:
    """Service responsible for launching external software with environment configuration.
    
    Handles validation, environment setup, and process execution.
    """
    
    def __init__(self) -> None:
        """Initialize the software launcher service."""
        self._logger = logging.getLogger(__name__)
    
    def launch(
        self,
        executable_path: str,
        environment_vars: Optional[Dict[str, str]] = None
    ) -> Optional[subprocess.Popen]:
        """Launch software with specified executable and environment.
        
        Args:
            executable_path: Full path to the executable
            environment_vars: Optional dict of environment variables to set
            
        Returns:
            subprocess.Popen object if successful, None if failed
            
        Raises:
            FileNotFoundError: If executable doesn't exist
            PermissionError: If lacking permissions to execute
        """
        # Validate executable exists
        exe_path = Path(executable_path)
        if not exe_path.exists():
            self._logger.error("Executable not found at: %s", executable_path)
            raise FileNotFoundError(f"Executable not found: {executable_path}")
        
        # Prepare environment
        launch_env = os.environ.copy()
        if environment_vars:
            launch_env.update(environment_vars)
            self._logger.debug(
                "Applying %d environment variables: %s",
                len(environment_vars),
                list(environment_vars.keys())
            )
        
        # Launch process
        try:
            self._logger.info("Starting process: %s", executable_path)
            
            # For GUI applications, don't redirect stdout/stderr
            process = subprocess.Popen(
                [str(exe_path)],
                env=launch_env,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0
            )
            self._logger.info("Process started with PID: %d", process.pid)
            return process
            
        except PermissionError as e:
            self._logger.error("Permission denied launching: %s - %s", executable_path, e)
            raise
        except Exception as e:
            self._logger.error("Unexpected error launching software: %s", e)
            raise
