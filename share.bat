@echo off
rem Put the lock online for a demo (prints a public link and an access code).
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto start
echo The app is not set up yet. Run setup.bat first.
pause
exit /b 1

:start
".venv\Scripts\python.exe" share.py
pause
