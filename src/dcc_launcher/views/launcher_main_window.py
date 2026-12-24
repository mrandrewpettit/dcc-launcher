from pathlib import Path
from typing import List, Optional

from PySide2.QtCore import Signal, Qt
from PySide2.QtGui import QIcon
from PySide2.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                               QFormLayout, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
                               QPushButton, QSizePolicy, QSpacerItem, QTextEdit,
                               QVBoxLayout, QWidget)


class LauncherMainWindow(QMainWindow):
    """Main window for the DCC Launcher application.
    
    Provides UI for selecting clients, software and versions to launch.
    Emits signals when user interactions occur.
    """
    
    client_changed = Signal(str)
    software_changed = Signal(str)
    version_changed = Signal(str)
    project_changed = Signal(str)
    launch_clicked = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """Initialize the main window.
        
        Args:
            parent: Optional parent widget
        """
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Set up the user interface."""
        self.setWindowTitle('DCC Launcher')
        self.setMinimumSize(450, 200)
        self.resize(500, 220)
        
        # Set window icon if available
        icon_path = Path(__file__).parent.parent / 'resources' / 'app_icon.ico'
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        central_widget = QWidget()
        main_layout = QFormLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # Create dropdowns with consistent height
        self._client_combo_box = QComboBox()
        self._client_combo_box.setMinimumHeight(28)
        
        self._softwares_combo_box = QComboBox()
        self._softwares_combo_box.setMinimumHeight(28)
        
        self._versions_combo_box = QComboBox()
        self._versions_combo_box.setMinimumHeight(28)
        
        self._projects_combo_box = QComboBox()
        self._projects_combo_box.setMinimumHeight(28)
        
        self._hide_warnings_checkbox = QCheckBox('Hide warning messages')
        self._hide_warnings_checkbox.setChecked(True)
        self._launch_button = QPushButton('Launch')

        main_layout.addRow('Client:', self._client_combo_box)
        main_layout.addRow('Project:', self._projects_combo_box)
        main_layout.addRow('Software:', self._softwares_combo_box)
        main_layout.addRow('Version:', self._versions_combo_box)
        main_layout.addRow('', self._hide_warnings_checkbox)
        main_layout.addRow(self._launch_button)
        main_layout.addItem(QSpacerItem(10,
                                        10,
                                        QSizePolicy.Minimum,
                                        QSizePolicy.Expanding))

        self.setCentralWidget(central_widget)

        self._client_combo_box.currentTextChanged.connect(self.client_changed)
        self._softwares_combo_box.currentTextChanged.connect(self.software_changed)
        self._versions_combo_box.currentTextChanged.connect(self.version_changed)
        self._projects_combo_box.currentTextChanged.connect(self.project_changed)
        self._launch_button.clicked.connect(self.launch_clicked)

    @property
    def client_combo_box(self) -> QComboBox:
        """Read-only access to the client combo box."""
        return self._client_combo_box

    @property
    def softwares_combo_box(self) -> QComboBox:
        """Read-only access to the software combo box."""
        return self._softwares_combo_box

    @property
    def versions_combo_box(self) -> QComboBox:
        """Read-only access to the version combo box."""
        return self._versions_combo_box
    
    @property
    def projects_combo_box(self) -> QComboBox:
        """Read-only access to the projects combo box."""
        return self._projects_combo_box
    
    def show_steam_warning(self, software: str, env_vars: dict) -> bool:
        """Show warning dialog for Steam applications.
        
        Args:
            software: Name of the software being launched
            env_vars: Dict of environment variable names to values that won't work
        """
        # Create custom dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("Steam Application Detected")
        dialog.setMinimumSize(700, 400)
        
        layout = QVBoxLayout()
        
        # Build the Steam launch option command
        set_commands = " && ".join([f'set "{key}={value}"' for key, value in env_vars.items()])
        steam_launch_option = f'cmd /c "{set_commands} && %command%"'
        
        # Build the list of variables for display
        env_vars_text = "<br>".join([f"  • <b>{key}</b>={value}" for key, value in env_vars.items()])
        
        # Create message label (non-selectable)
        message_label = QLabel(
            f"<h3>⚠ WARNING: {software} is a Steam Application</h3>"
            f"<p>Environment variables cannot be set for Steam games when launched directly from the launcher.</p>"
            f"<h4>Environment Variables That Will Not Be Available:</h4>"
            f"<p>{env_vars_text}</p>"
            f"<h4>To Use These Variables:</h4>"
            f"<p>1. In Steam Library, right-click <b>{software}</b><br>"
            f"2. Select <i>Properties → General → Launch Options</i><br>"
            f"3. Copy and paste the command below into the Launch Options field:</p>"
        )
        message_label.setWordWrap(True)
        message_label.setTextFormat(Qt.RichText)
        
        layout.addWidget(message_label)
        
        # Create selectable text edit for the Steam command only
        command_label = QLabel("<b>Steam Launch Command (select and copy):</b>")
        layout.addWidget(command_label)
        
        command_edit = QTextEdit()
        command_edit.setReadOnly(True)
        command_edit.setPlainText(steam_launch_option)
        command_edit.setMaximumHeight(80)
        command_edit.setStyleSheet("QTextEdit { font-family: 'Consolas', 'Courier New', monospace; background-color: #f0f0f0; }")
        
        layout.addWidget(command_edit)
        
        # Add note
        note_label = QLabel(
            "<p><i>Note: After setting launch options, restart Steam and the application.</i></p>"
        )
        note_label.setWordWrap(True)
        layout.addWidget(note_label)
        
        # Add buttons
        button_box = QDialogButtonBox()
        
        copy_button = QPushButton("Copy to Clipboard")
        copy_button.clicked.connect(lambda: self._copy_to_clipboard(steam_launch_option, dialog))
        
        ok_button = button_box.addButton(QDialogButtonBox.Ok)
        cancel_button = button_box.addButton(QDialogButtonBox.Cancel)
        
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        
        button_layout = QHBoxLayout()
        button_layout.addWidget(copy_button)
        button_layout.addWidget(button_box)
        
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        
        result = dialog.exec_()
        return result == QDialog.Accepted
    
    def _copy_to_clipboard(self, text: str, parent: QWidget) -> None:
        """Copy text to clipboard and show confirmation.
        
        Args:
            text: Text to copy to clipboard
            parent: Parent widget for message box
        """
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        
        QMessageBox.information(
            parent,
            "Copied to Clipboard",
            "Steam launch options copied to clipboard!\n\nPaste this into:\nSteam > Right-click game > Properties > Launch Options"
        )

    @property
    def launch_button(self) -> QPushButton:
        """Read-only access to the launch button."""
        return self._launch_button
    
    def show_launch_refused(self, reason: str) -> None:
        """Show why Launch was refused so the user can edit config."""
        QMessageBox.warning(self, "Launch refused", reason)

    def should_hide_warnings(self) -> bool:
        """Check if warning messages should be hidden.
        
        Returns:
            True if the hide warnings checkbox is checked, False otherwise
        """
        return self._hide_warnings_checkbox.isChecked()
    
    def update_clients(self, client_ids: List[str], client_names: List[str]) -> None:
        """Update the client dropdown list.
        
        Args:
            client_ids: List of client identifiers
            client_names: List of client display names (must match length of client_ids)
        """
        self._client_combo_box.clear()
        for client_id, client_name in zip(client_ids, client_names):
            self._client_combo_box.addItem(client_name, client_id)
    
    def update_softwares(self, items: List[str]) -> None:
        """Update the software dropdown list.
        
        Args:
            items: List of software names to display
        """
        self._softwares_combo_box.clear()
        self._softwares_combo_box.addItems(items)

    def update_software_versions(self, items: List[str]) -> None:
        """Update the version dropdown list.
        
        Args:
            items: List of version strings to display
        """
        self._versions_combo_box.clear()
        self._versions_combo_box.addItems(items)
    
    def update_projects(self, project_keys: List[str], project_names: List[str]) -> None:
        """Update the projects dropdown list.
        
        Args:
            project_keys: List of project identifiers
            project_names: List of project display names (must match length of project_keys)
        """
        self._projects_combo_box.clear()
        if project_keys:
            # If projects exist, add them with keys as data and names as display
            for project_key, project_name in zip(project_keys, project_names):
                self._projects_combo_box.addItem(project_name, project_key)
        else:
            # If no projects, show "(None)" option
            self._projects_combo_box.addItem("(None)")
