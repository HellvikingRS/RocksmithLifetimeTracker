@echo off
setlocal
cd /d "%~dp0"
if not exist "%LOCALAPPDATA%\RLT-release-signing.key" goto fail
if not exist .buildenv\Scripts\python.exe goto fail
.buildenv\Scripts\python.exe release_tool.py sign --version 0.12.6 --notes "Third-party notices and distribution review documentation." || goto fail
echo Upload the three files from installer-output to GitHub release v0.12.6.
pause
exit /b 0
:fail
echo Signing failed. Use the original signing key and build the installer first.
pause
exit /b 1
