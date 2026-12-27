@echo off
REM Steam launch-option wrapper. Steam passes the real app as %command%.
setlocal
set "ROOT=%~dp0"
if not exist "%ROOT%.venv\Scripts\python.exe" (
    echo ERROR: DCC Launcher virtual environment not found at "%ROOT%.venv"
    exit /b 1
)
"%ROOT%.venv\Scripts\python.exe" "%ROOT%steam_launch.py" %*
exit /b %ERRORLEVEL%
