@echo off
where python.exe >nul 2>nul
if errorlevel 1 (
    echo Python 3.11+ with Tcl/Tk is required.
    pause
    exit /b 1
)
python.exe "%~dp0gui.py"
if errorlevel 1 pause
