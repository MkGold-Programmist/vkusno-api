@echo off
cd /d "%~dp0"
echo This will delete all records and restore the data from the mockup.
choice /c YN /m "Continue"
if errorlevel 2 exit /b
".venv\Scripts\python.exe" -m app.seed --reset
pause
