@echo off
setlocal
cd /d "%~dp0"
call BUILD_WINDOWS.bat || goto fail
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0prepare-installer.ps1" || goto fail
echo Installer ready in installer-output
pause
exit /b 0
:fail
echo Installer build failed. See errors above.
pause
exit /b 1
