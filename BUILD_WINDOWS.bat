@echo off
setlocal
cd /d "%~dp0"
if exist .buildenv rmdir /s /q .buildenv
py -3.13 -m venv .buildenv || py -3.12 -m venv .buildenv || goto fail
.buildenv\Scripts\python.exe -m pip install -r build-requirements.txt || goto fail
if exist web\licenses rmdir /s /q web\licenses
.buildenv\Scripts\python.exe collect_notices.py web\licenses || goto fail
.buildenv\Scripts\python.exe release_tool.py key || goto fail
.buildenv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --windowed --name RocksmithLifetimeTracker --icon rlt.ico --add-data "web;web" --add-data "rlt.ico;." --collect-all webview --collect-all clr_loader --hidden-import clr core\desktop.py || goto fail
.buildenv\Scripts\python.exe audit_distribution.py dist\RocksmithLifetimeTracker distribution-inventory.json || goto fail
echo Build complete: dist\RocksmithLifetimeTracker\RocksmithLifetimeTracker.exe
pause
exit /b 0
:fail
echo Build failed. Python 3.12 or 3.13 and internet access are required on the build PC.
pause
exit /b 1
