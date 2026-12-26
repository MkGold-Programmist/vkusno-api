@echo off
title Vkusno API - port 8002
cd /d "%~dp0"

set "PY=python"
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"

if exist ".venv\Scripts\python.exe" goto install
echo [1/3] Creating virtual environment...
%PY% -m venv .venv
if errorlevel 1 goto nopython

:install
if exist ".venv\installed.txt" goto run
echo [2/3] Installing packages, first time only...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
echo ok> ".venv\installed.txt"

:run
echo [3/3] Server is starting. Swagger: http://localhost:8002/docs
echo To stop the server press Ctrl+C
start "" /min cmd /c "timeout /t 4 >nul & start http://localhost:8002/docs"
".venv\Scripts\python.exe" -m uvicorn app.main:app --reload --reload-dir app --port 8002
pause
exit /b

:nopython
echo Python was not found. Install Python 3.10 or newer from https://www.python.org/downloads/
echo and tick the box "Add python.exe to PATH".
pause
exit /b 1

:failed
echo Packages were not installed. Check the internet connection and run start.bat again.
pause
exit /b 1
