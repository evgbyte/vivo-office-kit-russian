@echo off
chcp 65001 >nul
python.exe -c "import sys,tkinter;sys.exit(sys.version_info < (3,12))" >nul 2>nul
if errorlevel 1 (
    echo Это исходники для разработчиков. Для установки скачайте Windows-x64.zip из Releases.
    echo Распакуйте ZIP целиком и запустите "Vivo Russian Kit.exe".
    pause
    exit /b 1
)
python.exe "%~dp0gui.py"
if errorlevel 1 pause
