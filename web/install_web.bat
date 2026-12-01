@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo Installation complete. Run run_web.bat to start MagmaViscoLab Web.
pause
exit /b 0
:fail
echo Installation failed. Copy the error message above.
pause
exit /b 1
