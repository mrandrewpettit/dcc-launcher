@echo off
REM DCC Launcher - Double-click to start
REM Usage: launch_dcc_launcher.bat [--debug]
cd /d "%~dp0"

REM Check if virtual environment exists
if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found at .venv
    echo Please run: python -m venv .venv
    echo Then run: .venv\Scripts\pip install -e .
    pause
    exit /b 1
)

REM Check for debug flag
set "USE_CONSOLE=0"
if /i "%~1"=="--debug" set "USE_CONSOLE=1"

REM Launch the DCC Launcher
if "%USE_CONSOLE%"=="1" (
    echo Starting DCC Launcher with console logging...
    call .venv\Scripts\python.exe -m dcc_launcher
    if errorlevel 1 (
        echo.
        echo An error occurred. Press any key to exit...
        pause >nul
    )
) else (
    REM Silent launch without terminal
    start "" .venv\Scripts\pythonw.exe -m dcc_launcher
)
