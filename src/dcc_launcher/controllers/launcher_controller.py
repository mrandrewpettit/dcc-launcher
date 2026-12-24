import logging
import os

from dcc_launcher.models.launcher_model import LauncherModel
from dcc_launcher.services.software_launcher import SoftwareLauncher
from dcc_launcher.views.launcher_main_window import LauncherMainWindow


class LauncherController:
    """Controller for the launcher application following MVC pattern.
    
    Coordinates between the view (UI) and model (data) to handle user
    interactions and update the UI accordingly.
    """

    def __init__(self, view: LauncherMainWindow, model: LauncherModel) -> None:
        """Initialize the launcher controller.
        
        Args:
            view: The main window view
            model: The data model containing software configurations
        """
        self.view = view
        self.model = model
        self._launcher_service = SoftwareLauncher()

        self._logger = logging.getLogger(__name__)
        self._logger.info("Initializing launcher controller")

        self._init_view_data()

        self.view.client_changed.connect(self._update_client)
        self.view.software_changed.connect(self._update_software)
        self.view.version_changed.connect(self._update_software_version)
        self.view.project_changed.connect(self._update_project)
        self.view.launch_clicked.connect(self.launch_software)
        
        self._logger.debug("Controller initialized, signals connected")

    def _init_view_data(self) -> None:
        """Populate initial view data from model."""
        # Load clients first
        client_ids = self.model.get_clients()
        client_names = [self.model.get_client_name(cid) or cid for cid in client_ids]
        self._logger.debug("Populating view with %d client(s)", len(client_ids))
        self.view.update_clients(client_ids, client_names)
        
        # Set first client as default
        if client_ids:
            first_client_id = self.view.client_combo_box.itemData(0)
            if self.model.set_current_client(first_client_id):
                self._logger.debug("Default client set to: %s", first_client_id)
        
        self._populate_client_selections()
    
    def _populate_client_selections(self) -> None:
        """Fill software, version and project dropdowns for the current client, selecting the first of each."""
        softwares = self.model.get_softwares()
        self._logger.debug("Client has %d software options", len(softwares))
        self.view.update_softwares(softwares)
        if softwares:
            self.model.set_current_software(softwares[0])
            versions = self.model.get_software_versions()
            self.view.update_software_versions(versions)
            if versions:
                self.model.set_current_software_version(versions[0])
                self._logger.debug("Default version set to: %s", versions[0])
            self._logger.debug("Default software set to: %s", softwares[0])
        
        projects = self.model.get_projects()
        project_names = [self.model.get_project_display_name(p) for p in projects]
        self._logger.debug("Client has %d projects", len(projects))
        self.view.update_projects(projects, project_names)
        if projects:
            self.model.set_current_project(projects[0])
            self._logger.debug("Default project set to: %s", projects[0])
    
    def _update_client(self, client_name: str) -> None:
        """Handle client selection change.
        
        Args:
            client_name: The display name of the selected client
        """
        # Get client ID from combo box current item
        client_id = self.view.client_combo_box.currentData()
        if not client_id:
            self._logger.warning("No client ID found for: %s", client_name)
            return
        
        self._logger.info("Client changed to: %s (%s)", client_name, client_id)
        
        if not self.model.set_current_client(client_id):
            self._logger.error("Failed to set client: %s", client_id)
            return
        
        # Block signals while programmatically updating dropdowns to avoid race conditions
        self.view.softwares_combo_box.blockSignals(True)
        self.view.versions_combo_box.blockSignals(True)
        self.view.projects_combo_box.blockSignals(True)
        
        try:
            self._populate_client_selections()
        finally:
            # Always unblock signals
            self.view.softwares_combo_box.blockSignals(False)
            self.view.versions_combo_box.blockSignals(False)
            self.view.projects_combo_box.blockSignals(False)

    def _update_software(self, software: str) -> None:
        """Handle software selection change.
        
        Args:
            software: The selected software name
        """
        self._logger.debug("Software selection changed to: %s", software)
        if self.model.set_current_software(software):
            # Block signals while updating versions to avoid race conditions
            self.view.versions_combo_box.blockSignals(True)
            try:
                versions = self.model.get_software_versions()
                self.view.update_software_versions(versions)
                # Set first version as default
                if versions:
                    self.model.set_current_software_version(versions[0])
                    self._logger.debug("Default version set to: %s", versions[0])
                self._logger.debug("Updated versions: %s", versions)
            finally:
                self.view.versions_combo_box.blockSignals(False)
        else:
            self._logger.warning("Failed to set software: %s", software)

    def _update_software_version(self, version: str) -> None:
        """Handle version selection change.
        
        Args:
            version: The selected version string
        """
        self._logger.debug("Version selection changed to: %s", version)
        if not self.model.set_current_software_version(version):
            self._logger.warning("Failed to set version: %s", version)
    
    def _update_project(self, project_name: str) -> None:
        """Handle project selection change.
        
        Args:
            project_name: The selected project display name or "(None)"
        """
        # Get project key from combo box current item
        project_key = self.view.projects_combo_box.currentData()
        
        # Handle the "(None)" special case or empty string
        if project_name == "(None)" or not project_name or not project_key:
            self._logger.debug("Project selection cleared")
            self.model.set_current_project(None)
        else:
            self._logger.debug("Project selection changed to: %s (%s)", project_name, project_key)
            if not self.model.set_current_project(project_key):
                self._logger.warning("Failed to set project: %s", project_key)

    def _is_steam_application(self, exe_path: str) -> bool:
        """Check if executable is a Steam application.
        
        Args:
            exe_path: Path to the executable
            
        Returns:
            True if this appears to be a Steam application
        """
        return 'steam' in exe_path.lower()

    def launch_software(self) -> None:
        """Handle launch button click.
        
        Launches the selected software with configured environment variables.
        """
        software = self.model.get_current_software()
        version = self.model.get_current_software_version()
        
        if not software or not version:
            self._logger.error("Cannot launch: no software/version selected")
            return
        
        self._logger.info("Launching %s %s", software, version)

        refusal_reason = self.model.launch_refusal_reason()
        if refusal_reason:
            self._logger.error("%s", refusal_reason)
            if hasattr(self.view, "show_launch_refused"):
                self.view.show_launch_refused(refusal_reason)
            return
        
        # Get configuration from model
        exe_path = self.model.get_executable_path()
        if not exe_path:
            self._logger.error("Executable path not configured for %s %s", software, version)
            return
        
        env_vars = self.model.get_environment_variables()
        self._logger.debug("Launch environment: %s", env_vars)
        
        # Check if this is a Steam application and warn about environment variables
        if self._is_steam_application(exe_path) and env_vars:
            # Filter out only custom environment variables (not system ones)
            custom_vars = {
                key: env_vars[key] for key in env_vars.keys() 
                if key not in os.environ or os.environ.get(key) != env_vars[key]
            }
            
            if custom_vars:
                # Filter to only show software-specific environment variables (e.g., plugin paths)
                # Exclude generic studio variables like STUDIO_ROOT, STUDIO_ASSETS_PATH, etc.
                software_specific_vars = {
                    key: value for key, value in custom_vars.items()
                    if not key.startswith('STUDIO_') and not key.startswith('PRG_')
                }
                
                if software_specific_vars:
                    self._logger.warning(
                        "Steam application detected. Environment variables may not work: %s",
                        list(software_specific_vars.keys())
                    )
                    
                    # Show warning dialog with Steam launch option command (unless hidden)
                    if not self.view.should_hide_warnings():
                        proceed = self.view.show_steam_warning(software, software_specific_vars)
                        if not proceed:
                            self._logger.info("Launch cancelled by user")
                            return
        
        # Delegate to launcher service
        try:
            self._launcher_service.launch(exe_path, env_vars)
        except FileNotFoundError:
            self._logger.error("Cannot launch: executable not found")
        except PermissionError:
            self._logger.error("Cannot launch: permission denied")
        except Exception as e:
            self._logger.error("Launch failed: %s", e)
