import argparse
import logging
import sys
from pathlib import Path

from PySide2.QtCore import Qt
from PySide2.QtGui import QPixmap
from PySide2.QtWidgets import QApplication, QSplashScreen

from dcc_launcher.constants import DEFAULT_LOG_LEVEL, LOG_FORMAT, LOG_DATE_FORMAT
from dcc_launcher.controllers.launcher_controller import LauncherController
from dcc_launcher.models.launcher_model import LauncherModel
from dcc_launcher.views.launcher_main_window import LauncherMainWindow

# Windows-specific imports for taskbar icon
if sys.platform == 'win32':
    import ctypes


def set_windows_taskbar_icon():
    """Set the Windows taskbar icon to use the custom app icon instead of Python icon.
    
    This function sets the AppUserModelID for the application, which tells Windows
    to treat this application as separate from the Python interpreter, allowing
    the custom window icon to appear in the taskbar.
    
    Only works on Windows platforms.
    """
    if sys.platform != 'win32':
        return
    
    try:
        # Set App User Model ID to differentiate from Python
        app_id = 'DCCLauncher.Application.1.0'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception as e:
        logging.getLogger(__name__).warning(f"Failed to set Windows taskbar icon: {e}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='DCC Launcher')
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        default=DEFAULT_LOG_LEVEL,
        help=f'Set logging level (default: {DEFAULT_LOG_LEVEL})'
    )
    parser.add_argument(
        '--config',
        type=str,
        help='Path to custom software configuration JSON file'
    )
    
    args, qt_args = parser.parse_known_args(argv or sys.argv[1:])
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT
    )
    
    logger = logging.getLogger(__name__)
    
    # Start GUI
    logger.info("Starting DCC Launcher")
    logger.debug("Log level: %s", args.log_level)
    if args.config:
        logger.debug("Using custom config: %s", args.config)

    # Set Windows taskbar icon before creating QApplication
    set_windows_taskbar_icon()

    app = QApplication([sys.argv[0]] + qt_args)
    
    # Show splash screen while loading
    splash = None
    splash_path = Path(__file__).parent / 'resources' / 'splash_screen.png'
    if splash_path.exists():
        pixmap = QPixmap(str(splash_path))
        if not pixmap.isNull():
            splash = QSplashScreen(pixmap, Qt.WindowStaysOnTopHint)
            splash.show()
            app.processEvents()
    
    # Load model and create view
    view = LauncherMainWindow()
    model = LauncherModel(config_path=args.config)
    _ = LauncherController(view, model)

    view.show()
    
    # Close splash screen once main window is shown
    if splash:
        splash.finish(view)
    
    exit_code = app.exec_()
    logger.info("Application exited with code: %d", exit_code)
    return exit_code


if __name__ == '__main__':
    sys.exit(main())